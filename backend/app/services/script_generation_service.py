"""
Script Generation Service

LLM-based script generation for all episode segment types with multi-caster dialogue.
"""

import structlog
from typing import Optional, Any
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.episode import Episode, EpisodeSegment, SegmentType
from app.models.caster import Caster
from app.models.topic import Topic
from app.models.classification import RSSArticleClassification
from app.models.rss import RSSArticle
from app.models.llm import LLMConfiguration
from app.core.langfuse_client import langfuse_client
from app.services.llm_config_selector import LLMConfigSelector
from app.services.llm_clients.ollama_client import OllamaClient
from app.services.llm_clients.openai_client import OpenAIClient
from app.services.llm_clients.anthropic_client import AnthropicClient

logger = structlog.get_logger(__name__)


class ScriptGenerationService:
    """Service for generating episode scripts with LLM."""

    def __init__(self, db_session: AsyncSession):
        self.db = db_session
        self.llm_selector = LLMConfigSelector(db_session)
        self._segment_order = 0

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

        prompt = self._build_intro_prompt(episode, casters)
        script_data = await self._call_llm_for_script(prompt, casters)

        casters_used = script_data.get("casters_used", len(casters))
        segment = EpisodeSegment(
            episode_id=episode_id,
            segment_type=SegmentType.INTRO,
            segment_order=self._segment_order,
            script_text=script_data["script"],
            participating_casters=[c.caster_id for c in casters[:casters_used]],
            status="completed",  # Script generation complete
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

        prompt = self._build_news_prompt(articles, casters, target_duration_minutes)
        script_data = await self._call_llm_for_script(prompt, casters)

        casters_used = script_data.get("casters_used", len(casters))
        segment = EpisodeSegment(
            episode_id=episode_id,
            segment_type=SegmentType.NEWS,
            segment_order=self._segment_order,
            script_text=script_data["script"],
            participating_casters=[c.caster_id for c in casters[:casters_used]],
            status="completed",  # Script generation complete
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

        prompt = self._build_topic_prompt(topic, articles, casters, target_duration_minutes)
        script_data = await self._call_llm_for_script(
            prompt, casters, context={"topic_title": topic.topic_title}
        )

        casters_used = script_data.get("casters_used", len(casters))
        segment = EpisodeSegment(
            episode_id=episode_id,
            segment_type=SegmentType.TOPIC,
            segment_order=self._segment_order,
            topic_id=topic.topic_id,
            script_text=script_data["script"],
            participating_casters=[c.caster_id for c in casters[:casters_used]],
            status="completed",  # Script generation complete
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

        prompt = self._build_transition_prompt(
            transition_type, from_segment_type, to_segment_type, casters
        )
        script_data = await self._call_llm_for_script(prompt, casters[:1])  # Single caster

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
            status="completed",  # Script generation complete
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
        prompt = self._build_outro_prompt(episode, casters)
        script_data = await self._call_llm_for_script(prompt, casters)

        casters_used = script_data.get("casters_used", len(casters))
        segment = EpisodeSegment(
            episode_id=episode_id,
            segment_type=SegmentType.OUTRO,
            segment_order=self._segment_order,
            script_text=script_data["script"],
            participating_casters=[c.caster_id for c in casters[:casters_used]],
            status="completed",  # Script generation complete
            llm_cost=script_data.get("cost", 0.0),
            llm_config_id=script_data.get("llm_config_id"),
        )

        self.db.add(segment)
        await self.db.flush()

        return segment

    def _build_intro_prompt(self, episode: Episode, casters: list[Caster]) -> str:
        """Build prompt for intro segment."""
        caster_info = self._format_casters_for_prompt(casters)

        return f"""Generate a podcast intro for "{episode.title}".

Casters:
{caster_info}

Create a warm, welcoming intro (30-45 seconds) where the casters:
- Welcome the audience
- Briefly preview today's topics
- Set an engaging tone

CRITICAL: Format as multi-speaker dialogue using EXACTLY this format:
CASTER_1: [First caster's line]
CASTER_2: [Second caster's response]

IMPORTANT:
- Use "CASTER_1:", "CASTER_2:", "CASTER_3:" format
- No stage directions, no sound effects, no parentheticals
- Pure dialogue only
- Keep it natural and conversational"""

    def _build_news_prompt(
        self,
        articles: list[tuple[RSSArticle, RSSArticleClassification]],
        casters: list[Caster],
        target_duration: int,
    ) -> str:
        """Build prompt for news segment."""
        caster_info = self._format_casters_for_prompt(casters)

        articles_text = "\n\n".join(
            [f"- {article.title}: {article.content[:300]}" for article, _ in articles[:5]]
        )

        target_words = target_duration * 150  # 150 words per minute

        return f"""Generate a news summary segment ({target_duration} minutes, ~{target_words} words).

Casters:
{caster_info}

News Articles:
{articles_text}

Create engaging dialogue where casters:
- Discuss 3-5 top news stories
- Provide context and analysis
- Have natural back-and-forth conversation

CRITICAL: Format using EXACTLY this format:
CASTER_1: [Discussion of first story]
CASTER_2: [Response or additional insight]
CASTER_1: [Next story]

IMPORTANT:
- Use "CASTER_1:", "CASTER_2:", "CASTER_3:" format
- No stage directions, no sound effects
- Pure dialogue only
- Keep factual to the articles. Natural conversation style."""

    def _build_topic_prompt(
        self,
        topic: Topic,
        articles: list[tuple[RSSArticle, RSSArticleClassification]],
        casters: list[Caster],
        target_duration: int,
    ) -> str:
        """Build prompt for topic deep-dive."""
        caster_info = self._format_casters_for_prompt(casters)

        articles_text = "\n\n".join(
            [f"- {article.title}: {article.content[:500]}" for article, _ in articles[:3]]
        )

        target_words = target_duration * 150

        return f"""Generate a deep-dive discussion about: "{topic.topic_title}"

Topic Description: {topic.topic_description or 'No description provided'}

Casters:
{caster_info}

Related Articles:
{articles_text}

Create engaging dialogue (~{target_words} words) where casters:
- Explore the topic in depth
- Discuss implications and perspectives
- Share insights and analysis
- Reference article facts

CRITICAL: Format using EXACTLY this format:
CASTER_1: [Opens topic discussion]
CASTER_2: [Adds perspective]
CASTER_1: [Further analysis]

IMPORTANT:
- Use "CASTER_1:", "CASTER_2:", "CASTER_3:" format
- No stage directions, no sound effects
- Pure dialogue only
- Make it informative but conversational."""

    def _build_transition_prompt(
        self, transition_type: str, from_type: str, to_type: str, casters: list[Caster]
    ) -> str:
        """Build prompt for transition."""
        caster_info = self._format_casters_for_prompt(casters[:1])

        if transition_type == "main_transition":
            return f"""Generate a transition from {from_type} to {to_type} segment.

Caster:
{caster_info}

Create a brief, smooth transition (10-15 seconds) that:
- Concludes the previous segment
- Introduces what's coming next
- Maintains energy and flow

CRITICAL: Format using EXACTLY this format:
CASTER_1: [Transition line]

IMPORTANT:
- Use "CASTER_1:" format
- No stage directions, no sound effects
- Pure dialogue only
- Keep it brief and natural."""
        else:  # quick_transition
            return f"""Generate a quick transition between topics.

Caster:
{caster_info}

Create a very brief segue (5-8 seconds).

CRITICAL: Format using EXACTLY this format:
CASTER_1: [Quick transition]

IMPORTANT:
- Use "CASTER_1:" format
- No stage directions, no sound effects
- Pure dialogue only
- Examples: "Next up...", "Moving on...", "Let's talk about..."
"""

    def _build_outro_prompt(self, episode: Episode, casters: list[Caster]) -> str:
        """Build prompt for outro segment."""
        caster_info = self._format_casters_for_prompt(casters)

        return f"""Generate a podcast outro for "{episode.title}".

Casters:
{caster_info}

Create a warm closing (20-30 seconds) where casters:
- Recap key points briefly
- Thank listeners
- Sign off with personality

CRITICAL: Format using EXACTLY this format:
CASTER_1: [Recap]
CASTER_2: [Thanks/sign-off]
CASTER_1: [Final farewell]

IMPORTANT:
- Use "CASTER_1:", "CASTER_2:", "CASTER_3:" format
- No stage directions, no sound effects
- Pure dialogue only
- Natural and friendly tone."""

    def _format_casters_for_prompt(self, casters: list[Caster]) -> str:
        """Format caster information for prompts."""
        lines = []
        for i, caster in enumerate(casters, 1):
            # Try to get traits from dict format first
            traits = caster.personality_traits_dict.get("traits", [])
            if traits:
                traits_str = ", ".join(traits)
            elif caster.personality_traits:
                # Fall back to plain text description if available
                # Truncate to first 100 chars for prompt brevity
                traits_str = caster.personality_traits[:100]
            else:
                traits_str = "friendly"
            lines.append(f"CASTER_{i} ({caster.caster_name}): {caster.role}, {traits_str}")
        return "\n".join(lines)

    async def _call_llm_for_script(
        self, prompt: str, casters: list[Caster], context: dict = None
    ) -> dict:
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
                    fallback_script = f"CASTER_1: Today we're diving into {topic_title}. This is a fascinating subject that has been making waves in recent months. Let's explore what makes this topic so important and why you should care about it. We'll break down the key concepts and share practical insights you can apply right away."
                else:
                    fallback_script = f"CASTER_1: Welcome to today's episode! We have some fascinating topics to discuss with you. Let's dive right in and explore what's been happening in the world of technology and innovation. Stay tuned as we unpack the latest developments and share our insights on the trends shaping our future."
            else:
                if topic_title:
                    fallback_script = f"CASTER_1: Welcome everyone! Today we're exploring {topic_title}. CASTER_2: This is such an important topic! I'm excited to dive into the details with you. CASTER_1: Absolutely! Let's break down what makes this significant and share some key insights. CASTER_2: And we'll make sure to cover the practical implications too."
                else:
                    fallback_script = f"CASTER_1: Welcome everyone to today's show! CASTER_2: Thanks for joining us! We're excited to share some incredible stories and insights with you today. CASTER_1: Absolutely! We've got a packed episode covering the latest developments in our field. CASTER_2: Let's get started and see what's been making waves recently."

            return {
                "script": fallback_script,
                "casters_used": min(len(casters), 2),
                "llm_config_id": None,
                "cost": 0.0,
            }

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

            # Count casters used in script (extract numbers from "CASTER_N:" patterns)
            import re
            caster_numbers = []
            for line in script.split("\n"):
                # Match CASTER_N: pattern
                if "CASTER_" in line:
                    match = re.search(r'CASTER_(\d+)\s*:', line)
                    if match:
                        caster_numbers.append(int(match.group(1)))

            # For "CASTER_N" format, max number is the count (1-indexed)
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

            return {
                "script": script,
                "casters_used": min(casters_used, len(casters)),
                "llm_config_id": llm_config.llm_config_id,
                "cost": cost,
            }

        except Exception as e:
            logger.error("LLM call failed for script generation", error=str(e))
            # Fallback script
            fallback_script = "CASTER_1: Welcome to the show! " + (
                "CASTER_2: Great to be here!" if len(casters) > 1 else ""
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
