"""
Script Generation Service

LLM-based script generation for all episode segment types with multi-caster dialogue.
"""

import json
import random
from datetime import date, datetime
from typing import Any

import structlog
from langfuse import Langfuse
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.caster import Caster
from app.models.classification import RSSArticleClassification
from app.models.podforger_config import PodforgerConfig
from app.models.episode import Episode, EpisodeSegment, SegmentType
from app.models.episode_sub_segment import EpisodeSubSegment, SubSegmentType
from app.models.llm import LLMConfiguration
from app.models.rss import RSSArticle
from app.models.topic import EpisodeArticle, Topic
from app.services.llm_client_factory import create_llm_client
from app.services.llm_config_selector import LLMConfigSelector
from app.services.prompt_template_service import PromptTemplateService
from app.services.topic_research_service import TopicResearchService

logger = structlog.get_logger(__name__)


# F104: Transition style instructions for LLM prompts
TRANSITION_STYLE_INSTRUCTIONS = {
    "contrast": "Use a contrasting transition (e.g., 'But in completely different news...')",
    "connection": "Connect to the previous story (e.g., 'Speaking of technology...')",
    "breaking": "Treat as breaking/urgent news (e.g., 'This just in...')",
    "deep_dive": "Transition to a deeper analysis (e.g., 'Let's take a closer look at...')",
    "lighter_note": "Shift to a lighter tone (e.g., 'On a lighter note...')",
    "geographic": "Use geographic transition (e.g., 'Meanwhile, across the Atlantic...')",
    "timeline": "Use temporal transition (e.g., 'Earlier this week...')",
    "expert_angle": "Introduce expert perspective (e.g., 'Experts are saying...')",
}


def format_date_conversational(d: date | datetime | None = None) -> str:
    """
    Format a date in conversational style for podcast intros.

    Args:
        d: Date to format (defaults to today if None)

    Returns:
        Formatted string like "Saturday, January 18th"
    """
    if d is None:
        d = date.today()
    elif isinstance(d, datetime):
        d = d.date()

    # Get ordinal suffix for day
    day = d.day
    if 11 <= day <= 13:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")

    # Format: "Saturday, January 18th"
    return d.strftime(f"%A, %B {day}{suffix}")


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
        Generate news segment script using multi-LLM call architecture.

        F104 Refactor:
        - Replaces single LLM call with intro + N articles + outro
        - Dynamic article count based on segment duration
        - Configurable durations from podforger_config
        - Transition variety between articles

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
            "f104_news_segment_generation",
            episode_id=episode_id,
            articles_count=len(articles),
            target_duration=target_duration_minutes,
        )

        # 1. Load configuration
        news_config = await self._get_news_config()

        # 2. Calculate article count
        segment_duration_seconds = target_duration_minutes * 60
        intro_duration = news_config["news_intro_duration"]
        outro_duration = news_config["news_outro_duration"]
        article_duration = news_config["news_article_duration"]

        available_time = segment_duration_seconds - intro_duration - outro_duration
        # Convert to int - floor division with floats returns float in Python
        calculated_article_count = int(max(0, available_time // article_duration))

        # 3. Determine articles to use
        actual_article_count = min(calculated_article_count, len(articles))
        selected_articles = articles[:actual_article_count]

        # 4. Check for headlines-only mode (too short for full articles)
        if calculated_article_count == 0:
            logger.info(
                "f104_headlines_mode",
                episode_id=episode_id,
                segment_duration=segment_duration_seconds,
            )
            return await self._generate_headlines_only_segment(
                episode_id=episode_id,
                articles=articles[:5],  # Top 5 headlines max
                casters=casters,
                target_duration_seconds=segment_duration_seconds,
            )

        # 5. Get podcast context
        episode = await self.db.get(Episode, episode_id)
        podcast_llm_instructions = "N/A"

        if episode:
            if hasattr(episode, "podcast") and episode.podcast:
                podcast_llm_instructions = episode.podcast.description_llm or "N/A"

        caster_info = self._format_casters_for_prompt(casters)

        # 6. Generate intro (now focused on news headlines only)
        preview_count = min(news_config["news_intro_preview_count"], len(selected_articles))
        intro_script = await self._generate_news_intro(
            preview_articles=selected_articles[:preview_count],
            caster_info=caster_info,
            podcast_llm_instructions=podcast_llm_instructions,
            target_duration_seconds=intro_duration,
        )

        # 7. Generate individual article scripts
        # F111: Track scripts with article references for sub-segment creation
        article_scripts: list[str] = []
        article_script_data: list[tuple[str, int | None]] = []  # (script, article_id)
        covered_titles: list[str] = []
        transition_styles = self._select_transition_styles(
            len(selected_articles), news_config["news_transition_styles"]
        )

        total_cost = 0.0

        for idx, (article, classification) in enumerate(selected_articles):
            is_first = idx == 0
            transition_style = transition_styles[idx] if not is_first else None
            previous_title = covered_titles[-1] if covered_titles else None

            try:
                article_script, cost = await self._generate_news_article_script(
                    article=article,
                    classification=classification,
                    caster_info=caster_info,
                    podcast_llm_instructions=podcast_llm_instructions,
                    previous_article_title=previous_title,
                    previous_articles_list=covered_titles.copy(),
                    transition_style=transition_style,
                    is_first_article=is_first,
                    target_duration_seconds=article_duration,
                )
                article_scripts.append(article_script)
                article_script_data.append((article_script, article.article_id))
                covered_titles.append(article.title)
                total_cost += cost

                # Update presentation order in database
                await self._update_article_presentation_order(
                    episode_id=episode_id, article_id=article.article_id, presentation_order=idx + 1
                )

            except Exception as e:
                # Retry once
                logger.warning(
                    "f104_article_llm_failure_retry",
                    article_id=article.article_id,
                    error=str(e),
                )
                try:
                    article_script, cost = await self._generate_news_article_script(
                        article=article,
                        classification=classification,
                        caster_info=caster_info,
                        podcast_llm_instructions=podcast_llm_instructions,
                        previous_article_title=previous_title,
                        previous_articles_list=covered_titles.copy(),
                        transition_style=transition_style,
                        is_first_article=is_first,
                        target_duration_seconds=article_duration,
                    )
                    article_scripts.append(article_script)
                    article_script_data.append((article_script, article.article_id))
                    covered_titles.append(article.title)
                    total_cost += cost

                    await self._update_article_presentation_order(
                        episode_id=episode_id,
                        article_id=article.article_id,
                        presentation_order=idx + 1,
                    )
                except Exception as retry_error:
                    # Skip this article after retry failure
                    logger.error(
                        "f104_article_skipped",
                        article_id=article.article_id,
                        error=str(retry_error),
                    )
                    continue

        # 8. Generate outro
        outro_script = await self._generate_news_outro(
            covered_articles=covered_titles,
            caster_info=caster_info,
            podcast_llm_instructions=podcast_llm_instructions,
            target_duration_seconds=outro_duration,
        )

        # 9. Assemble final script
        full_script = self._assemble_news_segment_script(
            intro_script=intro_script, article_scripts=article_scripts, outro_script=outro_script
        )

        # 10. Count actual speakers used in assembled script and validate/fix if needed
        speakers_in_script = self._count_speakers_in_script(full_script)
        # If LLM generated more speakers than we have casters, remap speakers to fit
        if speakers_in_script > len(casters):
            logger.warning(
                "news_segment_speaker_mismatch",
                episode_id=episode_id,
                speakers_in_script=speakers_in_script,
                available_casters=len(casters),
                message="LLM generated more speakers than available casters. Remapping speakers.",
            )
            full_script = self._remap_speakers_in_script(full_script, len(casters))
            speakers_in_script = len(casters)  # After remapping, we use all available casters
        casters_used = min(speakers_in_script, len(casters)) if speakers_in_script > 0 else len(casters)

        # 11. Create and save segment
        segment = EpisodeSegment(
            episode_id=episode_id,
            segment_order=self._segment_order,
            segment_type=SegmentType.NEWS,
            script_text=full_script,
            participating_casters=[c.caster_id for c in casters[:casters_used]],
            status="pending",
            llm_cost=total_cost,
            llm_config_id=None,  # Multiple LLM calls, not tracking individual config
        )

        self.db.add(segment)
        await self.db.flush()

        # 12. F111: Create sub-segments for parallel TTS processing
        # Each LLM-generated script becomes a sub-segment with its own TTS job
        await self._create_news_sub_segments(
            segment_id=segment.segment_id,
            intro_script=intro_script,
            article_script_data=article_script_data,
            outro_script=outro_script,
        )

        logger.info(
            "f104_news_segment_complete",
            episode_id=episode_id,
            articles_used=len(article_scripts),
            total_cost=total_cost,
            sub_segments_created=1 + len(article_script_data) + (1 if outro_script else 0),
        )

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
        previous_topic_title: str = "",
        next_topic_title: str = "",
    ) -> EpisodeSegment:
        """
        Generate transition segment.

        Args:
            episode_id: Episode ID
            transition_type: 'main_transition' or 'quick_transition'
            from_segment_type: Previous segment type
            to_segment_type: Next segment type
            casters: List of casters (usually 1 for transitions)
            previous_topic_title: Title of the topic just discussed
            next_topic_title: Title of the upcoming topic

        Returns:
            EpisodeSegment with transition script
        """

        self._segment_order += 1

        logger.info(
            "Generating transition segment",
            episode_id=episode_id,
            transition_type=transition_type,
            previous_topic=previous_topic_title,
            next_topic=next_topic_title,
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
            previous_topic_title=previous_topic_title,
            next_topic_title=next_topic_title,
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

    async def _build_intro_prompt(
        self,
        episode: Episode,
        casters: list[Caster],
        topics_preview: str = "",
        target_duration_seconds: int = 45,
    ) -> str:
        """
        Build prompt for intro segment from database template (DD-18).

        Args:
            episode: Episode object
            casters: List of casters
            topics_preview: Brief preview of topics to be discussed
            target_duration_seconds: Target duration for intro segment
        """
        caster_info = self._format_casters_for_prompt(casters)

        # F095: Get podcast LLM instructions and podcast info
        podcast_llm_instructions = "N/A"
        podcast_name = "The Podcast"
        podcast_description = ""
        if hasattr(episode, "podcast") and episode.podcast:
            podcast_llm_instructions = episode.podcast.description_llm or "N/A"
            podcast_name = episode.podcast.title or "The Podcast"
            podcast_description = episode.podcast.description or ""

        # Get current date in conversational format
        current_date = format_date_conversational()

        # Calculate target words (150 words per minute)
        target_words = int((target_duration_seconds / 60) * 150)

        return await self.prompt_service.get_prompt(
            template_name="script_intro",
            variables={
                "target_duration": target_duration_seconds,
                "target_words": target_words,
                "podcast_name": podcast_name,
                "current_date": current_date,
                "podcast_description": podcast_description,
                "episode_title": episode.title or "Today's Episode",
                "caster_info": caster_info,
                "topics_preview": topics_preview or "Various interesting topics",
                "podcast_llm_instructions": podcast_llm_instructions,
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
        podcast_llm_instructions: str = "N/A",
        previous_topic_title: str = "",
        next_topic_title: str = "",
    ) -> str:
        """
        Build prompt for transition from database template (DD-18).

        Args:
            transition_type: 'main_transition' or 'quick_transition'
            from_type: Previous segment type
            to_type: Next segment type
            casters: List of casters
            podcast_llm_instructions: LLM generation instructions
            previous_topic_title: Title of the topic just discussed
            next_topic_title: Title of the upcoming topic
        """
        caster_info = self._format_casters_for_prompt(casters[:1])

        if transition_type == "main_transition":
            return await self.prompt_service.get_prompt(
                template_name="script_main_transition",
                variables={
                    "from_type": from_type,
                    "to_type": to_type,
                    "previous_topic_title": previous_topic_title or f"the {from_type} segment",
                    "next_topic_title": next_topic_title or f"the {to_type} segment",
                    "caster_info": caster_info,
                    "podcast_llm_instructions": podcast_llm_instructions,
                },
            )
        else:  # quick_transition
            return await self.prompt_service.get_prompt(
                template_name="script_quick_transition",
                variables={
                    "previous_topic_title": previous_topic_title or "the previous topic",
                    "next_topic_title": next_topic_title or "our next topic",
                    "caster_info": caster_info,
                    "podcast_llm_instructions": podcast_llm_instructions,
                },
            )

    async def _build_outro_prompt(
        self,
        episode: Episode,
        casters: list[Caster],
        topics_discussed: str = "",
        target_duration_seconds: int = 30,
    ) -> str:
        """
        Build prompt for outro segment from database template (DD-18).

        Args:
            episode: Episode object
            casters: List of casters
            topics_discussed: Summary of topics that were discussed in the episode
            target_duration_seconds: Target duration for outro segment
        """
        caster_info = self._format_casters_for_prompt(casters)

        # F095: Get podcast LLM instructions and podcast name
        podcast_llm_instructions = "N/A"
        podcast_name = "The Podcast"
        if hasattr(episode, "podcast") and episode.podcast:
            podcast_llm_instructions = episode.podcast.description_llm or "N/A"
            podcast_name = episode.podcast.title or "The Podcast"

        # Calculate target words (150 words per minute)
        target_words = int((target_duration_seconds / 60) * 150)

        return await self.prompt_service.get_prompt(
            template_name="script_outro",
            variables={
                "target_duration": target_duration_seconds,
                "target_words": target_words,
                "episode_title": episode.title or "Today's Episode",
                "podcast_name": podcast_name,
                "caster_info": caster_info,
                "topics_discussed": topics_discussed or "various interesting topics",
                "podcast_llm_instructions": podcast_llm_instructions,
            },
        )

    def _format_casters_for_prompt(self, casters: list[Caster]) -> str:
        """
        Format caster information for prompts in natural English.

        Example output:
        "IMPORTANT: Use ONLY Speaker 1 and Speaker 2. Do NOT introduce additional speakers.
        John Smith identified as Speaker 1 has the role of host, his traits are enthusiastic, energetic"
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

        # Add explicit constraint about speaker count to prevent LLM from inventing additional speakers
        speaker_labels = " and ".join([f"Speaker {i}" for i in range(1, len(casters) + 1)])
        constraint = f"IMPORTANT: Use ONLY {speaker_labels}. Do NOT introduce or mention any additional speakers, hosts, or guests."

        return constraint + "\n\n" + "\n".join(lines)

    def _count_speakers_in_script(self, script: str) -> int:
        """
        Count the number of unique speakers used in a script.

        Parses "Speaker N:" patterns and returns the maximum speaker number found.
        Uses findall to capture all speaker numbers per line (not just the first).
        """
        import re

        speaker_numbers = []
        for line in script.split("\n"):
            # Use findall to get ALL speaker numbers on each line, not just the first
            matches = re.findall(r"Speaker\s+(\d+)\s*:", line)
            for match in matches:
                speaker_numbers.append(int(match))

        return max(speaker_numbers) if speaker_numbers else 0

    def _remap_speakers_in_script(self, script: str, max_speakers: int) -> str:
        """
        Remap speaker numbers in script to fit within available speakers.

        If the script has more speakers than max_speakers, remaps higher speaker
        numbers to cycle through available speakers (e.g., Speaker 3 -> Speaker 1
        when max_speakers=2).

        Args:
            script: The script text with "Speaker N:" patterns
            max_speakers: Maximum number of speakers allowed

        Returns:
            Script with remapped speaker numbers
        """
        import re

        if max_speakers <= 0:
            return script

        def remap_speaker(match: re.Match) -> str:
            speaker_num = int(match.group(1))
            # Remap to 1-based index within available speakers
            # Speaker 3 with max_speakers=2 becomes Speaker 1 (3 % 2 = 1, but we want 1-indexed)
            remapped = ((speaker_num - 1) % max_speakers) + 1
            return f"Speaker {remapped}:"

        return re.sub(r"Speaker\s+(\d+)\s*:", remap_speaker, script)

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

    # ============================================================================
    # F104: News Segment Helper Methods
    # ============================================================================

    async def _get_news_config(self) -> dict:
        """Load news configuration from podforger_config table."""
        result = await self.db.execute(
            select(PodforgerConfig).where(PodforgerConfig.module == "news")
        )
        configs = result.scalars().all()

        config_dict = {}
        for config in configs:
            if config.value_type == "integer":
                config_dict[config.config_key] = int(config.config_value)
            elif config.value_type == "json":
                config_dict[config.config_key] = json.loads(config.config_value)
            else:
                config_dict[config.config_key] = config.config_value

        # Return with defaults
        return {
            "news_article_duration": config_dict.get("news_article_duration", 90),
            "news_intro_duration": config_dict.get("news_intro_duration", 30),
            "news_outro_duration": config_dict.get("news_outro_duration", 20),
            "news_intro_preview_count": config_dict.get("news_intro_preview_count", 5),
            "news_transition_styles": config_dict.get(
                "news_transition_styles",
                [
                    "contrast",
                    "connection",
                    "breaking",
                    "deep_dive",
                    "lighter_note",
                    "geographic",
                    "timeline",
                    "expert_angle",
                ],
            ),
        }

    def _select_transition_styles(
        self, article_count: int, available_styles: list[str]
    ) -> list[str | None]:
        """
        Select transition styles for each article with variety.
        First article doesn't need transition (comes after intro).
        """
        if article_count <= 1:
            return [None]

        # Shuffle available styles and cycle through them
        styles = available_styles.copy()
        random.shuffle(styles)

        # Ensure we have enough styles (cycle if needed)
        selected: list[str | None] = [None]  # First article has no transition
        style_index = 0
        for _ in range(1, article_count):
            selected.append(styles[style_index % len(styles)])
            style_index += 1

        return selected

    async def _create_news_sub_segments(
        self,
        segment_id: int,
        intro_script: str,
        article_script_data: list[tuple[str, int | None]],
        outro_script: str,
    ) -> list[EpisodeSubSegment]:
        """
        Create sub-segments for parallel TTS processing (F111).

        Creates EpisodeSubSegment records for each component of the news segment:
        - news_intro: The intro script
        - article: Each article's script (with article_id reference)
        - news_outro: The outro script

        This enables parallel TTS processing where each sub-segment gets its own
        TTS job, and the resulting audio files are concatenated in order.

        Args:
            segment_id: Parent segment ID
            intro_script: Generated intro script text
            article_script_data: List of (script_text, article_id) tuples
            outro_script: Generated outro script text

        Returns:
            List of created EpisodeSubSegment instances
        """
        sub_segments: list[EpisodeSubSegment] = []
        sub_segment_order = 0

        # Create intro sub-segment
        if intro_script:
            intro_sub = EpisodeSubSegment(
                segment_id=segment_id,
                sub_segment_order=sub_segment_order,
                sub_segment_type=SubSegmentType.NEWS_INTRO.value,
                script_text=intro_script,
                status="pending",
            )
            sub_segments.append(intro_sub)
            sub_segment_order += 1

        # Create article sub-segments
        for script_text, article_id in article_script_data:
            article_sub = EpisodeSubSegment(
                segment_id=segment_id,
                sub_segment_order=sub_segment_order,
                sub_segment_type=SubSegmentType.ARTICLE.value,
                script_text=script_text,
                article_id=article_id,
                status="pending",
            )
            sub_segments.append(article_sub)
            sub_segment_order += 1

        # Create outro sub-segment
        if outro_script:
            outro_sub = EpisodeSubSegment(
                segment_id=segment_id,
                sub_segment_order=sub_segment_order,
                sub_segment_type=SubSegmentType.NEWS_OUTRO.value,
                script_text=outro_script,
                status="pending",
            )
            sub_segments.append(outro_sub)

        # Persist to database
        if sub_segments:
            self.db.add_all(sub_segments)
            await self.db.flush()

            logger.info(
                "f111_news_sub_segments_created",
                segment_id=segment_id,
                sub_segment_count=len(sub_segments),
                intro_created=bool(intro_script),
                article_count=len(article_script_data),
                outro_created=bool(outro_script),
            )

        return sub_segments

    async def _generate_news_intro(
        self,
        preview_articles: list[tuple[RSSArticle, RSSArticleClassification]],
        caster_info: str,
        podcast_llm_instructions: str,
        target_duration_seconds: int,
    ) -> str:
        """
        Generate news segment intro focusing on top headlines and brief caster reference.

        Note: Podcast introduction, guest introductions, and episode title reveal
        are now handled in script_intro. This news intro focuses on:
        - Welcoming to the news segment
        - Teasing top headlines
        - Brief caster reference

        Args:
            preview_articles: List of (article, classification) tuples to preview
            caster_info: Formatted string with caster/speaker information
            podcast_llm_instructions: LLM generation instructions from podcast config
            target_duration_seconds: Target duration for the intro segment

        Returns:
            Generated intro script string
        """
        # Format preview articles (titles + brief RSS summary)
        preview_text = "\n".join(
            [
                f"- {article.title}: {article.summary[:150] if article.summary else ''}..."
                for article, _ in preview_articles
            ]
        )

        target_words = (target_duration_seconds / 60) * 150  # 150 words/minute

        # Use the prompt service get_prompt method to get formatted prompt
        prompt = await self.prompt_service.get_prompt(
            template_name="script_news_intro",
            variables={
                "target_duration": target_duration_seconds,
                "target_words": int(target_words),
                "caster_info": caster_info,
                "preview_articles": preview_text,
                "podcast_llm_instructions": podcast_llm_instructions or "Keep it professional and engaging.",
            },
        )

        script_data = await self._call_llm_for_script(
            prompt=prompt,
            casters=[],  # Caster info already in prompt
            context={"segment_type": "news_intro"},
        )

        return str(script_data["script"])

    async def _generate_news_article_script(
        self,
        article: RSSArticle,
        classification: RSSArticleClassification,
        caster_info: str,
        podcast_llm_instructions: str,
        previous_article_title: str | None,
        previous_articles_list: list[str],
        transition_style: str | None,
        is_first_article: bool,
        target_duration_seconds: int,
    ) -> tuple[str, float]:
        """Generate script for individual news article with transition. Returns (script, cost)."""
        # Build transition instruction
        if is_first_article:
            transition_instruction = "This is the FIRST story - start fresh after the intro."
            transition_style_hint = "Start"
        else:
            transition_instruction = f"Previous story was about: {previous_article_title}"
            transition_style_hint = TRANSITION_STYLE_INSTRUCTIONS.get(
                transition_style or "", "Use a natural transition"
            )

        # Format previous articles for context
        if previous_articles_list:
            previous_text = "\n".join([f"- {title}" for title in previous_articles_list])
        else:
            previous_text = "(This is the first story)"

        target_words = (target_duration_seconds / 60) * 150

        # Get source name
        source_name = "Unknown Source"
        if hasattr(article, "source") and article.source:
            source_name = article.source.rss_name
        elif hasattr(article, "rss_source") and article.rss_source:
            source_name = article.rss_source.source_name

        prompt = await self.prompt_service.get_prompt(
            template_name="script_news_article",
            variables={
                "target_duration": target_duration_seconds,
                "target_words": int(target_words),
                "caster_info": caster_info,
                "transition_instruction": transition_instruction,
                "transition_style_hint": transition_style_hint,
                "transition_style_instruction": transition_style_hint,
                "article_title": article.title,
                "article_source": source_name,
                "article_summary": classification.article_summary or (article.content[:1000] if article.content else ""),
                "previous_articles": previous_text,
                "podcast_llm_instructions": podcast_llm_instructions or "Keep it professional and engaging.",
            },
        )

        script_data = await self._call_llm_for_script(
            prompt=prompt,
            casters=[],
            context={"segment_type": "news_article", "article_id": article.article_id},
        )

        return str(script_data["script"]), script_data.get("cost", 0.0)

    async def _generate_news_outro(
        self,
        covered_articles: list[str],
        caster_info: str,
        podcast_llm_instructions: str,
        target_duration_seconds: int,
    ) -> str:
        """Generate news segment outro."""
        covered_text = "\n".join([f"- {title}" for title in covered_articles])
        target_words = (target_duration_seconds / 60) * 150

        prompt = await self.prompt_service.get_prompt(
            template_name="script_news_outro",
            variables={
                "target_duration": target_duration_seconds,
                "target_words": int(target_words),
                "caster_info": caster_info,
                "covered_articles": covered_text,
                "podcast_llm_instructions": podcast_llm_instructions or "Keep it professional and engaging.",
            },
        )

        script_data = await self._call_llm_for_script(
            prompt=prompt,
            casters=[],
            context={"segment_type": "news_outro"},
        )

        return str(script_data["script"])

    async def _generate_headlines_only_segment(
        self,
        episode_id: int,
        articles: list[tuple[RSSArticle, RSSArticleClassification]],
        casters: list[Caster],
        target_duration_seconds: int,
    ) -> EpisodeSegment:
        """Generate headlines-only segment when duration is too short."""
        episode = await self.db.get(Episode, episode_id)
        podcast_llm_instructions = "N/A"
        if episode and hasattr(episode, "podcast") and episode.podcast:
            podcast_llm_instructions = episode.podcast.description_llm or "N/A"

        caster_info = self._format_casters_for_prompt(casters)

        headlines_text = "\n".join([f"- {article.title}" for article, _ in articles])

        target_words = (target_duration_seconds / 60) * 150

        prompt = await self.prompt_service.get_prompt(
            template_name="script_news_headlines",
            variables={
                "target_duration": target_duration_seconds,
                "target_words": int(target_words),
                "caster_info": caster_info,
                "headlines": headlines_text,
                "podcast_llm_instructions": podcast_llm_instructions or "Keep it professional and engaging.",
            },
        )

        script_data = await self._call_llm_for_script(
            prompt=prompt,
            casters=casters,
            context={"segment_type": "news_headlines", "episode_id": episode_id},
        )

        segment = EpisodeSegment(
            episode_id=episode_id,
            segment_order=self._segment_order,
            segment_type=SegmentType.NEWS,
            script_text=script_data["script"],
            participating_casters=[c.caster_id for c in casters[: min(len(casters), 2)]],
            status="pending",
            llm_cost=script_data.get("cost", 0.0),
            llm_config_id=script_data.get("llm_config_id"),
        )

        self.db.add(segment)
        await self.db.flush()

        return segment

    def _assemble_news_segment_script(
        self, intro_script: str, article_scripts: list[str], outro_script: str
    ) -> str:
        """Assemble all script parts into single news segment script."""
        parts = [intro_script]
        parts.extend(article_scripts)
        parts.append(outro_script)

        # Join with clear section markers (for debugging/reference)
        return "\n\n".join(parts)

    async def _update_article_presentation_order(
        self, episode_id: int, article_id: int, presentation_order: int
    ) -> None:
        """Update the presentation_order for an episode_article."""
        await self.db.execute(
            update(EpisodeArticle)
            .where(
                EpisodeArticle.episode_id == episode_id,
                EpisodeArticle.article_id == article_id,
            )
            .values(presentation_order=presentation_order, used_in_segment="news")
        )
        await self.db.commit()

    async def _get_next_segment_order(self, episode_id: int) -> int:
        """Get the next segment order number for an episode."""
        # This is a placeholder - in real implementation, would query existing segments
        return self._segment_order

    # ============================================================================
    # End F104 Methods
    # ============================================================================

    def _create_llm_client(self, config: LLMConfiguration) -> Any:
        """Create LLM client based on provider using centralized factory."""
        return create_llm_client(config)
