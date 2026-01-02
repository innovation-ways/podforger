"""
Script Generation Service

LLM-based script generation for all episode segment types with multi-caster dialogue.
"""

from typing import Any

import structlog
from langfuse import Langfuse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.caster import Caster
from app.models.classification import RSSArticleClassification
from app.models.episode import Episode, EpisodeSegment, SegmentType
from app.models.llm import LLMConfiguration
from app.models.rss import RSSArticle
from app.models.topic import Topic
from app.services.llm_clients.anthropic_client import AnthropicClient
from app.services.llm_clients.ollama_client import OllamaClient
from app.services.llm_clients.openai_client import OpenAIClient
from app.services.llm_config_selector import LLMConfigSelector
from app.services.prompt_template_service import PromptTemplateService
from app.services.topic_research_service import TopicResearchService

logger = structlog.get_logger(__name__)


class ScriptGenerationService:
    """Service for generating episode scripts with LLM."""

    def __init__(self, db_session: AsyncSession):
        self.db = db_session
        self.llm_selector = LLMConfigSelector(db_session)
        self._segment_order = 0
        # DD-18: Initialize PromptTemplateService for database-driven prompts
        self.prompt_service = PromptTemplateService(db_session)
        # F103: Initialize TopicResearchService for Tavily integration
        self.topic_research_service = TopicResearchService(db_session)

        # Initialize Langfuse for LLM observability
        self.langfuse: Langfuse | None = None
        if settings.LANGFUSE_PUBLIC_KEY and settings.LANGFUSE_SECRET_KEY:
            try:
                self.langfuse = Langfuse(
                    public_key=settings.LANGFUSE_PUBLIC_KEY,
                    secret_key=settings.LANGFUSE_SECRET_KEY,
                    host=settings.LANGFUSE_URL,
                )
                logger.info("langfuse_initialized_for_script_generation")
            except Exception as e:
                logger.warning("langfuse_initialization_failed", error=str(e))
                self.langfuse = None

    async def generate_intro_segment(
        self, episode_id: int, casters: list[Caster]
    ) -> EpisodeSegment:
        """
        Generate intro segment script.

        Args:
            episode_id: Episode ID
            casters: List of casters for this episode

        Returns:
            EpisodeSegment with generated intro script
        """

        self._segment_order += 1

        logger.info("Generating intro segment", episode_id=episode_id, casters_count=len(casters))

        # Get episode details
        episode = await self.db.get(Episode, episode_id)

        prompt = await self._build_intro_prompt(episode, casters)
        script_data = await self._call_llm_for_script(
            prompt, casters, context={"segment_type": "intro", "episode_id": episode_id}
        )

        casters_used = script_data.get("casters_used", len(casters))
        segment = EpisodeSegment(
            episode_id=episode_id,
            segment_type=SegmentType.INTRO,
            segment_order=self._segment_order,
            script_text=script_data["script"],
            participating_casters=[c.caster_id for c in casters[:casters_used]],
            status="pending",  # Ready for audio generation
            llm_cost=script_data.get("cost", 0.0),
            llm_config_id=script_data.get("llm_config_id"),
        )

        self.db.add(segment)
        await self.db.flush()

        return segment

    async def generate_news_segment(
        self,
        episode_id: int,
        articles: list[tuple[RSSArticle, RSSArticleClassification]],
        casters: list[Caster],
        target_duration_minutes: int = 2,
    ) -> EpisodeSegment:
        """
        Generate news summary segment.

        Args:
            episode_id: Episode ID
            articles: List of (article, classification) tuples
            casters: List of casters
            target_duration_minutes: Target duration in minutes

        Returns:
            EpisodeSegment with news summary script
        """

        self._segment_order += 1

        logger.info(
            "Generating news segment",
            episode_id=episode_id,
            articles_count=len(articles),
            target_duration=target_duration_minutes,
        )

        # F095: Get podcast LLM instructions from episode's podcast
        podcast_llm_instructions = "N/A"
        episode = await self.db.get(Episode, episode_id)
        if episode and hasattr(episode, "podcast") and episode.podcast:
            podcast_llm_instructions = episode.podcast.description_llm or "N/A"

        prompt = await self._build_news_prompt(
            articles,
            casters,
            target_duration_minutes,
            podcast_llm_instructions=podcast_llm_instructions,
        )
        script_data = await self._call_llm_for_script(
            prompt, casters, context={"segment_type": "news", "episode_id": episode_id}
        )

        casters_used = script_data.get("casters_used", len(casters))
        segment = EpisodeSegment(
            episode_id=episode_id,
            segment_type=SegmentType.NEWS,
            segment_order=self._segment_order,
            script_text=script_data["script"],
            participating_casters=[c.caster_id for c in casters[:casters_used]],
            status="pending",  # Ready for audio generation
            llm_cost=script_data.get("cost", 0.0),
            llm_config_id=script_data.get("llm_config_id"),
        )

        self.db.add(segment)
        await self.db.flush()

        return segment

    async def generate_topic_segment(
        self,
        episode_id: int,
        topic: Topic,
        articles: list[tuple[RSSArticle, RSSArticleClassification]],
        casters: list[Caster],
        target_duration_minutes: int = 5,
    ) -> EpisodeSegment:
        """
        Generate topic deep-dive segment.

        Args:
            episode_id: Episode ID
            topic: Topic to discuss
            articles: Related articles
            casters: List of casters
            target_duration_minutes: Target duration

        Returns:
            EpisodeSegment with topic discussion script
        """

        self._segment_order += 1

        logger.info(
            "Generating topic segment",
            episode_id=episode_id,
            topic_id=topic.topic_id,
            topic_title=topic.topic_title,
        )

        prompt = await self._build_topic_prompt(topic, articles, casters, target_duration_minutes)
        script_data = await self._call_llm_for_script(
            prompt,
            casters,
            context={
                "segment_type": "topic",
                "topic_title": topic.topic_title,
                "episode_id": episode_id,
            },
        )

        casters_used = script_data.get("casters_used", len(casters))
        segment = EpisodeSegment(
            episode_id=episode_id,
            segment_type=SegmentType.TOPIC,
            segment_order=self._segment_order,
            topic_id=topic.topic_id,
            script_text=script_data["script"],
            participating_casters=[c.caster_id for c in casters[:casters_used]],
            status="pending",  # Ready for audio generation
            llm_cost=script_data.get("cost", 0.0),
            llm_config_id=script_data.get("llm_config_id"),
        )

        self.db.add(segment)
        await self.db.flush()

        return segment

    async def generate_transition_segment(
        self,
        episode_id: int,
        transition_type: str,
        from_segment_type: str,
        to_segment_type: str,
        casters: list[Caster],
    ) -> EpisodeSegment:
        """
        Generate transition segment.

        Args:
            episode_id: Episode ID
            transition_type: 'main_transition' or 'quick_transition'
            from_segment_type: Previous segment type
            to_segment_type: Next segment type
            casters: List of casters (usually 1 for transitions)

        Returns:
            EpisodeSegment with transition script
        """

        self._segment_order += 1

        logger.info(
            "Generating transition segment",
            episode_id=episode_id,
            transition_type=transition_type,
        )

        # F095: Get podcast LLM instructions from episode's podcast
        podcast_llm_instructions = "N/A"
        episode = await self.db.get(Episode, episode_id)
        if episode and hasattr(episode, "podcast") and episode.podcast:
            podcast_llm_instructions = episode.podcast.description_llm or "N/A"

        prompt = await self._build_transition_prompt(
            transition_type,
            from_segment_type,
            to_segment_type,
            casters,
            podcast_llm_instructions=podcast_llm_instructions,
        )
        script_data = await self._call_llm_for_script(
            prompt,
            casters[:1],  # Single caster
            context={"segment_type": transition_type, "episode_id": episode_id},
        )

        segment_type = (
            SegmentType.MAIN_TRANSITION
            if transition_type == "main_transition"
            else SegmentType.QUICK_TRANSITION
        )

        segment = EpisodeSegment(
            episode_id=episode_id,
            segment_type=segment_type,
            segment_order=self._segment_order,
            script_text=script_data["script"],
            participating_casters=[casters[0].caster_id],
            status="pending",  # Ready for audio generation
            llm_cost=script_data.get("cost", 0.0),
            llm_config_id=script_data.get("llm_config_id"),
        )

        self.db.add(segment)
        await self.db.flush()

        return segment

    async def generate_outro_segment(
        self, episode_id: int, casters: list[Caster]
    ) -> EpisodeSegment:
        """
        Generate outro segment script.

        Args:
            episode_id: Episode ID
            casters: List of casters

        Returns:
            EpisodeSegment with outro script
        """

        self._segment_order += 1

        logger.info("Generating outro segment", episode_id=episode_id)

        episode = await self.db.get(Episode, episode_id)
        prompt = await self._build_outro_prompt(episode, casters)
        script_data = await self._call_llm_for_script(
            prompt, casters, context={"segment_type": "outro", "episode_id": episode_id}
        )

        casters_used = script_data.get("casters_used", len(casters))
        segment = EpisodeSegment(
            episode_id=episode_id,
            segment_type=SegmentType.OUTRO,
            segment_order=self._segment_order,
            script_text=script_data["script"],
            participating_casters=[c.caster_id for c in casters[:casters_used]],
            status="pending",  # Ready for audio generation
            llm_cost=script_data.get("cost", 0.0),
            llm_config_id=script_data.get("llm_config_id"),
        )

        self.db.add(segment)
        await self.db.flush()

        return segment

    async def _build_intro_prompt(self, episode: Episode, casters: list[Caster]) -> str:
        """Build prompt for intro segment from database template (DD-18)."""
        caster_info = self._format_casters_for_prompt(casters)

        # F095: Get podcast LLM instructions
        podcast_llm_instructions = "N/A"
        if hasattr(episode, "podcast") and episode.podcast:
            podcast_llm_instructions = episode.podcast.description_llm or "N/A"

        return await self.prompt_service.get_prompt(
            template_name="script_intro",
            variables={
                "episode_title": episode.title,
                "caster_info": caster_info,
                "podcast_llm_instructions": podcast_llm_instructions,  # F095
            },
        )

    async def _build_news_prompt(
        self,
        articles: list[tuple[RSSArticle, RSSArticleClassification]],
        casters: list[Caster],
        target_duration: int,
        podcast_llm_instructions: str = "N/A",  # F095
    ) -> str:
        """Build prompt for news segment from database template (DD-18)."""
        caster_info = self._format_casters_for_prompt(casters)

        # F103: Use article summaries if available, fallback to truncated content
        # Include ALL articles (no limit) with source attribution
        articles_text = "\n\n".join(
            [
                f"- {article.title} (Source: {getattr(article.source, 'rss_name', 'Unknown')}): "
                f"{classification.article_summary or (article.content[:500] if article.content else '')}"
                for article, classification in articles
            ]
        )

        target_words = target_duration * 150  # 150 words per minute

        return await self.prompt_service.get_prompt(
            template_name="script_news",
            variables={
                "target_duration": target_duration,
                "target_words": target_words,
                "caster_info": caster_info,
                "articles_text": articles_text,
                "podcast_llm_instructions": podcast_llm_instructions,  # F095
            },
        )

    async def _build_topic_prompt(
        self,
        topic: Topic,
        articles: list[tuple[RSSArticle, RSSArticleClassification]],
        casters: list[Caster],
        target_duration: int,
    ) -> str:
        """Build prompt for topic deep-dive from database template (DD-18)."""
        caster_info = self._format_casters_for_prompt(casters)

        # F103: Use article summaries if available, fallback to truncated content
        articles_text = "\n\n".join(
            [
                f"- {article.title}: {classification.article_summary or article.content[:500]}"
                for article, classification in articles[:3]
            ]
        )

        target_words = target_duration * 150

        # F095: Get podcast LLM instructions from topic's podcast
        podcast_llm_instructions = "N/A"
        if hasattr(topic, "podcast") and topic.podcast:
            podcast_llm_instructions = topic.podcast.description_llm or "N/A"

        # F103: Get Tavily research for topic to enrich script content
        research_text = ""
        try:
            research_results = await self.topic_research_service.get_research_for_script(
                topic.topic_id
            )
            if research_results:
                research_items = []
                for r in research_results[:3]:  # Top 3 research results
                    research_items.append(
                        f"- Source: {r.get('title', 'Unknown')} ({r.get('url', 'N/A')})\n"
                        f"  Summary: {r.get('summary', '')}"
                    )
                research_text = "\n\n".join(research_items)
                logger.debug(
                    "topic_research_included",
                    topic_id=topic.topic_id,
                    research_count=len(research_results),
                )
        except Exception as e:
            logger.warning(
                "topic_research_lookup_failed",
                topic_id=topic.topic_id,
                error=str(e),
            )
            # Continue without research - not critical

        return await self.prompt_service.get_prompt(
            template_name="script_topic",
            variables={
                "topic_title": topic.topic_title,
                "topic_description": topic.topic_description or "No description provided",
                "caster_info": caster_info,
                "articles_text": articles_text,
                "target_words": target_words,
                "podcast_llm_instructions": podcast_llm_instructions,  # F095
                "research_text": research_text,  # F103: Tavily web research
            },
        )

    async def _build_transition_prompt(
        self,
        transition_type: str,
        from_type: str,
        to_type: str,
        casters: list[Caster],
        podcast_llm_instructions: str = "N/A",  # F095
    ) -> str:
        """Build prompt for transition from database template (DD-18)."""
        caster_info = self._format_casters_for_prompt(casters[:1])

        if transition_type == "main_transition":
            return await self.prompt_service.get_prompt(
                template_name="script_main_transition",
                variables={
                    "from_type": from_type,
                    "to_type": to_type,
                    "caster_info": caster_info,
                    "podcast_llm_instructions": podcast_llm_instructions,  # F095
                },
            )
        else:  # quick_transition
            return await self.prompt_service.get_prompt(
                template_name="script_quick_transition",
                variables={
                    "caster_info": caster_info,
                    "podcast_llm_instructions": podcast_llm_instructions,  # F095
                },
            )

    async def _build_outro_prompt(self, episode: Episode, casters: list[Caster]) -> str:
        """Build prompt for outro segment from database template (DD-18)."""
        caster_info = self._format_casters_for_prompt(casters)

        # F095: Get podcast LLM instructions
        podcast_llm_instructions = "N/A"
        if hasattr(episode, "podcast") and episode.podcast:
            podcast_llm_instructions = episode.podcast.description_llm or "N/A"

        return await self.prompt_service.get_prompt(
            template_name="script_outro",
            variables={
                "episode_title": episode.title,
                "caster_info": caster_info,
                "podcast_llm_instructions": podcast_llm_instructions,  # F095
            },
        )

    def _format_casters_for_prompt(self, casters: list[Caster]) -> str:
        """
        Format caster information for prompts in natural English.

        Example output:
        "John Smith identified as Speaker 1 has the role of host, his traits are enthusiastic, energetic"
        """
        lines = []
        for i, caster in enumerate(casters, 1):
            # Try to get traits from dict format first
            traits = caster.personality_traits_dict.get("traits", [])
            if traits:
                traits_str = ", ".join(traits)
            elif caster.personality_traits:
                # Handle JSONB personality_traits (dict) vs legacy string format
                if isinstance(caster.personality_traits, dict):
                    # Try description field from migration format {"description": "..."}
                    if "description" in caster.personality_traits:
                        desc = caster.personality_traits["description"]
                        traits_str = desc[:100] if isinstance(desc, str) else str(desc)[:100]
                    else:
                        # Convert entire dict to string representation
                        traits_str = str(caster.personality_traits)[:100]
                elif isinstance(caster.personality_traits, str):
                    # Legacy string format - truncate to first 100 chars
                    traits_str = caster.personality_traits[:100]
                else:
                    # Unexpected type, convert to string
                    traits_str = str(caster.personality_traits)[:100]
            else:
                traits_str = "friendly"

            # Format in natural English without caster names in the script
            lines.append(
                f"{caster.caster_name} identified as Speaker {i} has the role of {caster.role}, "
                f"their traits are {traits_str}"
            )
        return "\n".join(lines)

    async def _call_llm_for_script(
        self, prompt: str, casters: list[Caster], context: dict[Any, Any] | None = None
    ) -> dict[str, Any]:
        """
        Call LLM to generate script.

        Args:
            prompt: Script generation prompt
            casters: List of casters
            context: Optional context dict with 'topic_title', 'segment_type', etc.

        Returns:
            Dictionary with script, casters_used, llm_config_id, cost
        """
        # Get LLM config
        llm_config = await self.llm_selector.select_config(usage_context="script_generation")

        if not llm_config:
            logger.warning("No LLM config found for script generation, using fallback")
            # Generate realistic fallback based on context and casters
            context = context or {}
            topic_title = context.get("topic_title", "")

            if len(casters) == 1:
                if topic_title:
                    fallback_script = f"Speaker 1: Today we're diving into {topic_title}. This is a fascinating subject that has been making waves in recent months. Let's explore what makes this topic so important and why you should care about it. We'll break down the key concepts and share practical insights you can apply right away."
                else:
                    fallback_script = "Speaker 1: Welcome to today's episode! We have some fascinating topics to discuss with you. Let's dive right in and explore what's been happening in the world of technology and innovation. Stay tuned as we unpack the latest developments and share our insights on the trends shaping our future."
            else:
                if topic_title:
                    fallback_script = f"Speaker 1: Welcome everyone! Today we're exploring {topic_title}. Speaker 2: This is such an important topic! I'm excited to dive into the details with you. Speaker 1: Absolutely! Let's break down what makes this significant and share some key insights. Speaker 2: And we'll make sure to cover the practical implications too."
                else:
                    fallback_script = "Speaker 1: Welcome everyone to today's show! Speaker 2: Thanks for joining us! We're excited to share some incredible stories and insights with you today. Speaker 1: Absolutely! We've got a packed episode covering the latest developments in our field. Speaker 2: Let's get started and see what's been making waves recently."

            return {
                "script": fallback_script,
                "casters_used": min(len(casters), 2),
                "llm_config_id": None,
                "cost": 0.0,
            }

        # Create Langfuse trace if available
        context = context or {}
        segment_type = context.get("segment_type", "unknown")
        topic_title = context.get("topic_title", "")

        trace = None
        generation = None
        if self.langfuse:
            try:
                trace = self.langfuse.trace(
                    name="script_generation",
                    metadata={
                        "segment_type": segment_type,
                        "topic_title": topic_title,
                        "casters_count": len(casters),
                        "llm_config_id": llm_config.llm_config_id,
                        "provider": llm_config.provider_name,
                        "model": llm_config.model_name,
                    },
                    tags=["script_generation", f"segment_{segment_type}"],
                )

                generation = trace.generation(
                    name="script_llm_call",
                    model=llm_config.model_name,
                    input=prompt,
                    metadata={
                        "temperature": llm_config.temperature or 0.8,
                        "max_tokens": llm_config.max_tokens or 2000,
                    },
                )
            except Exception as e:
                logger.warning("langfuse_trace_creation_failed", error=str(e))
                trace = None
                generation = None

        # Get LLM client
        llm_client = self._create_llm_client(llm_config)

        try:
            # Call LLM (using chat_completion for all clients)
            response = await llm_client.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                temperature=llm_config.temperature or 0.8,
                max_tokens=llm_config.max_tokens or 2000,
                response_format="text",  # Script generation returns plain text, not JSON
            )

            script = response["content"].strip()

            # Count casters used in script (extract numbers from "Speaker N:" patterns only)
            import re

            caster_numbers = []
            for line in script.split("\n"):
                # Match ONLY "Speaker N:" pattern (not CASTER_N which is deprecated)
                match = re.search(r"Speaker\s+(\d+)\s*:", line)
                if match:
                    caster_numbers.append(int(match.group(1)))

            # For "Speaker N" format, max number is the count (1-indexed)
            if caster_numbers:
                casters_used = max(caster_numbers)
            else:
                casters_used = len(casters)

            # Calculate cost
            tokens_input = response.get("tokens_input", 0)
            tokens_output = response.get("tokens_output", 0)

            cost = (
                tokens_input * (llm_config.cost_per_1k_input_tokens or 0) / 1000
                + tokens_output * (llm_config.cost_per_1k_output_tokens or 0) / 1000
            )

            # Update Langfuse generation if available
            if generation:
                try:
                    generation.end(
                        output=script,
                        metadata={
                            "tokens_input": tokens_input,
                            "tokens_output": tokens_output,
                            "cost_eur": cost,
                            "casters_used": min(casters_used, len(casters)),
                            "script_length": len(script),
                        },
                    )
                except Exception as e:
                    logger.warning("langfuse_generation_end_failed", error=str(e))

            return {
                "script": script,
                "casters_used": min(casters_used, len(casters)),
                "llm_config_id": llm_config.llm_config_id,
                "cost": cost,
            }

        except Exception as e:
            logger.error("LLM call failed for script generation", error=str(e))
            # Fallback script
            fallback_script = "Speaker 1: Welcome to the show! " + (
                "Speaker 2: Great to be here!" if len(casters) > 1 else ""
            )
            return {
                "script": fallback_script,
                "casters_used": min(len(casters), 2),
                "llm_config_id": llm_config.llm_config_id if llm_config else None,
                "cost": 0.0,
            }

    def _create_llm_client(self, config: LLMConfiguration) -> Any:
        """Create LLM client based on provider (same pattern as classification service)."""
        if config.provider_name == "ollama":
            return OllamaClient(
                model_name=config.model_name,
                api_endpoint="http://iw-dev-01:11434",
            )
        elif config.provider_name == "openai":
            return OpenAIClient(
                model_name=config.model_name,
                api_key_env_var="OPENAI_API_KEY",
            )
        elif config.provider_name == "anthropic":
            return AnthropicClient(
                model_name=config.model_name,
                api_key_env_var="ANTHROPIC_API_KEY",
            )
        else:
            raise ValueError(f"Unsupported provider: {config.provider_name}")
