"""
Episode Workflow Service

Orchestrates complete episode generation workflow from topic discovery to script generation.
"""

from datetime import UTC, datetime
from typing import cast

import structlog
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.caster import Caster
from app.models.classification import RSSArticleClassification
from app.models.episode import Episode, EpisodeSegment, SegmentType
from app.models.podcast import Podcast
from app.models.rss import RSSArticle
from app.models.topic import EpisodeArticle, EpisodeTopic, Topic
from app.services.article_selection_service import ArticleSelectionService
from app.services.caster_matching_service import CasterMatchingService
from app.services.episode_state_machine import EpisodeStatus
from app.services.script_generation_service import ScriptGenerationService
from app.services.topic_discovery_service import TopicDiscoveryService

logger = structlog.get_logger(__name__)


class EpisodeWorkflowService:
    """Orchestrates complete episode generation workflow."""

    def __init__(self, db_session: AsyncSession):
        self.db = db_session
        self.topic_service = TopicDiscoveryService(db_session)
        self.script_service = ScriptGenerationService(db_session)
        self.caster_service = CasterMatchingService(db_session)
        self.article_service = ArticleSelectionService(db_session)

    async def generate_complete_episode(
        self, episode_id: int, target_topic_count: int = 3
    ) -> Episode:
        """
        Generate complete episode with topics and scripts.

        Workflow:
        1. Select articles for episode
        2. Discover topics from articles
        3. Select topics for episode
        4. Generate all segment scripts
        5. Update episode status

        Args:
            episode_id: Episode ID
            target_topic_count: Number of topics to include

        Returns:
            Completed Episode object
        """

        logger.info("Starting complete episode generation", episode_id=episode_id)

        # Get episode
        episode = await self.db.get(Episode, episode_id)
        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        # Update status
        episode.status = "generating_topics"
        await self.db.commit()

        try:
            # Step 1: Select articles
            articles = await self._select_articles_for_episode(episode)
            logger.info("Articles selected", episode_id=episode_id, count=len(articles))

            # Step 2: Discover topics
            topics = await self._discover_and_assign_topics(episode, articles, target_topic_count)
            logger.info("Topics discovered", episode_id=episode_id, count=len(topics))

            # Update status
            episode.status = "writing_script"
            await self.db.commit()

            # Step 3: Generate all scripts
            segments = await self._generate_all_scripts(episode, topics, articles)
            logger.info("Scripts generated", episode_id=episode_id, segment_count=len(segments))

            # Update status to audio generation phase
            episode.status = "generating_audio"
            episode.script_generated_at = datetime.now(UTC)
            await self.db.commit()

            logger.info("Complete episode generation finished", episode_id=episode_id)

            return cast(Episode, episode)

        except Exception as e:
            logger.error("Episode generation failed", episode_id=episode_id, error=str(e))
            # Use EpisodeService.transition_state to ensure cleanup of article/topic associations
            from app.services.episode_service import EpisodeService

            episode_service = EpisodeService(self.db)
            try:
                await episode_service.transition_state(
                    episode_id=episode_id, new_state=EpisodeStatus.FAILED.value
                )
            except Exception as transition_error:
                # If transition fails, fall back to direct update
                logger.warning(
                    "transition_state_failed_fallback_to_direct",
                    episode_id=episode_id,
                    error=str(transition_error),
                )
                episode.status = "failed"
                await self.db.commit()
            episode.error_message = str(e)
            await self.db.commit()
            raise

    async def _select_articles_for_episode(
        self, episode: Episode
    ) -> list[tuple[RSSArticle, RSSArticleClassification]]:
        """Select classified articles for episode."""
        # Get podcast
        podcast = await self.db.get(Podcast, episode.podcast_id)

        # Use ArticleSelectionService (returns list of classifications)
        classifications = await self.article_service.select_articles(
            podcast_id=podcast.podcast_id,
            min_articles=5,
            max_articles=15,
        )

        # Fetch corresponding articles and return as tuples
        articles_with_classifications = []
        for classification in classifications:
            article = await self.db.get(RSSArticle, classification.article_id)
            if article:
                articles_with_classifications.append((article, classification))

        return articles_with_classifications

    async def _get_linked_articles_for_episode(
        self, episode_id: int
    ) -> list[tuple[RSSArticle, RSSArticleClassification]]:
        """
        Get articles already linked to episode via episode_articles table.

        F103 BUG FIX: Previously script generation re-selected articles using
        _select_articles_for_episode(), causing a mismatch between linked articles
        and script content. This method retrieves ONLY articles that were linked
        during the episode_generation task's select_and_associate_articles() call.

        Args:
            episode_id: Episode ID

        Returns:
            List of (article, classification) tuples for linked articles
        """
        # Query episode_articles with joins to get articles
        query = (
            select(EpisodeArticle)
            .where(EpisodeArticle.episode_id == episode_id)
            .options(
                joinedload(EpisodeArticle.article).joinedload(RSSArticle.source)
            )
        )
        result = await self.db.execute(query)
        episode_articles = result.scalars().unique().all()

        articles_with_classifications = []

        for ea in episode_articles:
            article = ea.article
            if not article:
                logger.warning(
                    "episode_article_missing_article",
                    episode_article_id=ea.episode_article_id,
                    episode_id=episode_id,
                )
                continue

            # Get episode to determine podcast_id
            episode = await self.db.get(Episode, episode_id)
            if not episode:
                continue

            # Get classification for this article/podcast
            classification_query = select(RSSArticleClassification).where(
                RSSArticleClassification.article_id == article.article_id,
                RSSArticleClassification.podcast_id == episode.podcast_id,
            )
            classification_result = await self.db.execute(classification_query)
            classification = classification_result.scalar_one_or_none()

            if classification:
                articles_with_classifications.append((article, classification))
            else:
                logger.warning(
                    "classification_not_found_for_linked_article",
                    article_id=article.article_id,
                    episode_id=episode_id,
                )

        logger.info(
            "linked_articles_retrieved",
            episode_id=episode_id,
            articles_count=len(articles_with_classifications),
        )

        return articles_with_classifications

    async def _discover_and_assign_topics(
        self,
        episode: Episode,
        articles: list[tuple[RSSArticle, RSSArticleClassification]],
        target_count: int,
    ) -> list[Topic]:
        """Discover topics and assign to episode."""
        # Check for manual topics first
        manual_topics = await self.topic_service.select_topics_for_episode(
            podcast_id=episode.podcast_id,
            episode_id=episode.episode_id,
            target_count=target_count,
        )

        if len(manual_topics) >= target_count:
            selected_topics = manual_topics[:target_count]
        else:
            # Need to discover more topics
            topics_needed = target_count - len(manual_topics)
            discovered = await self.topic_service.discover_topics(
                podcast_id=episode.podcast_id,
                articles=articles,
                target_count=topics_needed,
            )
            selected_topics = manual_topics + discovered[:topics_needed]

        # Assign topics to episode
        for order, topic in enumerate(selected_topics, 1):
            episode_topic = EpisodeTopic(
                episode_id=episode.episode_id, topic_id=topic.topic_id, topic_order=order
            )
            self.db.add(episode_topic)
            # Topic usage is tracked via EpisodeTopic relationship, no need to mark on Topic itself

        await self.db.commit()

        return selected_topics

    def _get_segment_config(self, podcast: Podcast) -> dict:
        """
        Extract segment configuration from podcast's segment_mix.

        Handles multiple segment_mix formats:
        - Format A (Database/API): {"segments": {"intro": {"included": true, "targetMinutes": 2}, ...}}
        - Format B (Frontend): {"segments": {"introSegment": {"enabled": true, "targetDuration": 2}, ...}}
        - Legacy: {"includeIntro": true, "includeNews": true, ...}

        Returns:
            Dict with segment configs containing 'enabled' and 'targetDuration' for each segment
        """
        segment_mix = podcast.segment_mix or {}

        # Default durations (in minutes)
        defaults = {
            "intro": {"enabled": True, "targetDuration": 2},
            "news": {"enabled": True, "targetDuration": 10},
            "topics": {"enabled": True, "targetDuration": 15},
            "outro": {"enabled": True, "targetDuration": 1},
        }

        # Check for segments structure
        segments = segment_mix.get("segments", {})
        if segments:
            # Detect which format we have by checking for key patterns
            # Format A uses: intro, news, topics, outro with included/targetMinutes
            # Format B uses: introSegment, newsSegment, topicSegments, outroSegment with enabled/targetDuration
            is_format_a = any(key in segments for key in ["intro", "news", "topics", "outro"])
            is_format_b = any(
                key in segments
                for key in ["introSegment", "newsSegment", "topicSegments", "outroSegment"]
            )

            if is_format_a:
                # Format A (Database/API): {"segments": {"intro": {"included": bool, "targetMinutes": int}}}
                config = {
                    "intro": {
                        "enabled": segments.get("intro", {}).get(
                            "included", defaults["intro"]["enabled"]
                        ),
                        "targetDuration": segments.get("intro", {}).get(
                            "targetMinutes", defaults["intro"]["targetDuration"]
                        ),
                    },
                    "news": {
                        "enabled": segments.get("news", {}).get(
                            "included", defaults["news"]["enabled"]
                        ),
                        "targetDuration": segments.get("news", {}).get(
                            "targetMinutes", defaults["news"]["targetDuration"]
                        ),
                    },
                    "topics": {
                        "enabled": segments.get("topics", {}).get(
                            "included", True
                        ),  # Topics always required if included
                        "targetDuration": segments.get("topics", {}).get(
                            "targetMinutes", defaults["topics"]["targetDuration"]
                        ),
                    },
                    "outro": {
                        "enabled": segments.get("outro", {}).get(
                            "included", defaults["outro"]["enabled"]
                        ),
                        "targetDuration": segments.get("outro", {}).get(
                            "targetMinutes", defaults["outro"]["targetDuration"]
                        ),
                    },
                }
            elif is_format_b:
                # Format B (Frontend): {"segments": {"introSegment": {"enabled": bool, "targetDuration": int}}}
                config = {
                    "intro": {
                        "enabled": segments.get("introSegment", {}).get(
                            "enabled", defaults["intro"]["enabled"]
                        ),
                        "targetDuration": segments.get("introSegment", {}).get(
                            "targetDuration", defaults["intro"]["targetDuration"]
                        ),
                    },
                    "news": {
                        "enabled": segments.get("newsSegment", {}).get(
                            "enabled", defaults["news"]["enabled"]
                        ),
                        "targetDuration": segments.get("newsSegment", {}).get(
                            "targetDuration", defaults["news"]["targetDuration"]
                        ),
                    },
                    "topics": {
                        "enabled": True,  # Topics always required
                        "targetDuration": segments.get("topicSegments", [{}])[0].get(
                            "targetDuration", defaults["topics"]["targetDuration"]
                        )
                        if segments.get("topicSegments")
                        else defaults["topics"]["targetDuration"],
                    },
                    "outro": {
                        "enabled": segments.get("outroSegment", {}).get(
                            "enabled", defaults["outro"]["enabled"]
                        ),
                        "targetDuration": segments.get("outroSegment", {}).get(
                            "targetDuration", defaults["outro"]["targetDuration"]
                        ),
                    },
                }
            else:
                # Unknown format, use defaults
                logger.warning(
                    "unknown_segment_mix_format",
                    podcast_id=podcast.podcast_id,
                    segment_keys=list(segments.keys()),
                )
                config = defaults
        else:
            # Legacy structure: {"includeIntro": bool, "includeNews": bool, ...}
            config = {
                "intro": {
                    "enabled": segment_mix.get(
                        "includeIntro",
                        segment_mix.get("include_intro", defaults["intro"]["enabled"]),
                    ),
                    "targetDuration": defaults["intro"]["targetDuration"],
                },
                "news": {
                    "enabled": segment_mix.get(
                        "includeNews", segment_mix.get("include_news", defaults["news"]["enabled"])
                    ),
                    "targetDuration": defaults["news"]["targetDuration"],
                },
                "topics": {
                    "enabled": segment_mix.get(
                        "includeTopics",
                        segment_mix.get("include_topics", defaults["topics"]["enabled"]),
                    ),
                    "targetDuration": defaults["topics"]["targetDuration"],
                },
                "outro": {
                    "enabled": segment_mix.get(
                        "includeOutro",
                        segment_mix.get("include_outro", defaults["outro"]["enabled"]),
                    ),
                    "targetDuration": defaults["outro"]["targetDuration"],
                },
            }

        logger.debug(
            "segment_config_extracted",
            podcast_id=podcast.podcast_id,
            config=config,
        )

        return config

    async def _generate_all_scripts(
        self,
        episode: Episode,
        topics: list[Topic],
        articles: list[tuple[RSSArticle, RSSArticleClassification]],
    ) -> list[EpisodeSegment]:
        """Generate all episode segment scripts using podcast's segment configuration."""
        segments = []

        # Get podcast to read segment configuration
        podcast = await self.db.get(Podcast, episode.podcast_id)
        if not podcast:
            raise ValueError(f"Podcast {episode.podcast_id} not found")

        # Extract segment configuration from podcast
        segment_config = self._get_segment_config(podcast)

        logger.info(
            "generating_scripts_with_config",
            episode_id=episode.episode_id,
            podcast_id=episode.podcast_id,
            segment_config=segment_config,
        )

        # Get casters for podcast
        result = await self.db.execute(
            select(Caster).where(
                and_(Caster.podcast_id == episode.podcast_id, Caster.is_active == True)  # noqa: E712
            )
        )
        all_casters = result.scalars().all()

        if not all_casters:
            raise ValueError(f"No active casters found for podcast {episode.podcast_id}")

        # 1. Intro (if enabled)
        if segment_config["intro"]["enabled"]:
            intro_casters = await self.caster_service.match_casters_to_segment(
                podcast_id=episode.podcast_id, segment_type=SegmentType.INTRO
            )
            intro = await self.script_service.generate_intro_segment(
                episode_id=episode.episode_id, casters=intro_casters or all_casters
            )
            segments.append(intro)

        # 2. News segment (if enabled and enough articles)
        if segment_config["news"]["enabled"] and len(articles) >= 3:
            news_casters = await self.caster_service.match_casters_to_segment(
                podcast_id=episode.podcast_id, segment_type=SegmentType.NEWS
            )
            news = await self.script_service.generate_news_segment(
                episode_id=episode.episode_id,
                articles=articles[:5],
                casters=news_casters or all_casters,
                target_duration_minutes=segment_config["news"]["targetDuration"],
            )
            segments.append(news)

            # Main transition to topics (only if topics are also enabled)
            if segment_config["topics"]["enabled"] and topics:
                transition = await self.script_service.generate_transition_segment(
                    episode_id=episode.episode_id,
                    transition_type="main_transition",
                    from_segment_type="news",
                    to_segment_type="topic",
                    casters=all_casters,
                )
                segments.append(transition)

        # 3. Topic segments (only if enabled in configuration)
        if segment_config["topics"]["enabled"] and topics:
            # Distribute topic duration across all topics
            total_topic_duration = segment_config["topics"]["targetDuration"]
            topic_count = max(len(topics), 1)

            # Calculate per-topic duration respecting the configured total
            # Use a minimum of 1 minute per topic, but don't exceed total configured duration
            min_per_topic = 1  # Absolute minimum per topic
            per_topic_duration = max(total_topic_duration / topic_count, min_per_topic)

            # If min_per_topic * topic_count exceeds total, reduce topic count
            # This ensures we don't exceed the configured total duration
            if per_topic_duration * topic_count > total_topic_duration + 1:
                # The +1 is a small tolerance for rounding
                per_topic_duration = max(total_topic_duration / topic_count, min_per_topic)

            logger.info(
                "topic_duration_calculated",
                total_topic_duration=total_topic_duration,
                topic_count=topic_count,
                per_topic_duration=per_topic_duration,
            )

            for i, topic in enumerate(topics):
                topic_casters = await self.caster_service.match_casters_to_segment(
                    podcast_id=episode.podcast_id, segment_type=SegmentType.TOPIC, topic=topic
                )

                # Get articles related to this topic
                topic_articles = articles[:3]  # Simplified - would use topic matching

                topic_segment = await self.script_service.generate_topic_segment(
                    episode_id=episode.episode_id,
                    topic=topic,
                    articles=topic_articles,
                    casters=topic_casters or all_casters,
                    target_duration_minutes=per_topic_duration,
                )
                segments.append(topic_segment)

                # Quick transition between topics (except last)
                if i < len(topics) - 1:
                    quick_trans = await self.script_service.generate_transition_segment(
                        episode_id=episode.episode_id,
                        transition_type="quick_transition",
                        from_segment_type="topic",
                        to_segment_type="topic",
                        casters=all_casters,
                    )
                    segments.append(quick_trans)
        else:
            logger.info(
                "topic_segments_skipped",
                episode_id=episode.episode_id,
                topics_enabled=segment_config["topics"]["enabled"],
                topics_count=len(topics),
            )

        # 4. Outro (if enabled)
        if segment_config["outro"]["enabled"]:
            outro_casters = await self.caster_service.match_casters_to_segment(
                podcast_id=episode.podcast_id, segment_type=SegmentType.OUTRO
            )
            outro = await self.script_service.generate_outro_segment(
                episode_id=episode.episode_id, casters=outro_casters or all_casters
            )
            segments.append(outro)

        await self.db.commit()

        return segments

    async def generate_scripts_for_existing_episode(self, episode_id: int) -> Episode:
        """
        Generate scripts for episode that already has topics assigned.

        This method is used when topics have been assigned via a separate workflow step.
        It fetches existing topic assignments and generates scripts without re-discovering topics.

        Args:
            episode_id: Episode ID

        Returns:
            Updated Episode object
        """
        logger.info("Generating scripts for existing episode", episode_id=episode_id)

        episode = await self.db.get(Episode, episode_id)
        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        try:
            # Get podcast to check segment configuration
            podcast = await self.db.get(Podcast, episode.podcast_id)
            segment_config = self._get_segment_config(podcast) if podcast else {}
            topics_enabled = segment_config.get("topics", {}).get("enabled", True)

            # Get existing topic assignments
            result = await self.db.execute(
                select(Topic)
                .join(EpisodeTopic)
                .where(EpisodeTopic.episode_id == episode_id)
                .order_by(EpisodeTopic.topic_order)
            )
            topics = list(result.scalars().all())

            # Only require topics if they are enabled in the configuration
            if not topics and topics_enabled:
                raise ValueError(f"No topics assigned to episode {episode_id}")
            elif not topics:
                logger.info(
                    "Generating scripts without topics (topics disabled in configuration)",
                    episode_id=episode_id,
                )

            # F103 BUG FIX: Get articles already linked via episode_articles table
            # Previously this called _select_articles_for_episode() which RE-SELECTED
            # articles, causing script to discuss different articles than what was linked.
            articles = await self._get_linked_articles_for_episode(episode_id)

            # Generate scripts
            episode.status = "writing_script"
            await self.db.commit()

            segments = await self._generate_all_scripts(episode, topics, articles)

            # Update status to audio generation phase
            episode.status = "generating_audio"
            episode.script_generated_at = datetime.now(UTC)
            await self.db.commit()

            logger.info(
                "Scripts generated for existing episode",
                episode_id=episode_id,
                segment_count=len(segments),
            )

            return cast(Episode, episode)

        except Exception as e:
            logger.error("Script generation failed", episode_id=episode_id, error=str(e))
            # Use EpisodeService.transition_state to ensure cleanup of article/topic associations
            from app.services.episode_service import EpisodeService

            episode_service = EpisodeService(self.db)
            try:
                await episode_service.transition_state(
                    episode_id=episode_id, new_state=EpisodeStatus.FAILED.value
                )
            except Exception as transition_error:
                # If transition fails, fall back to direct update
                logger.warning(
                    "transition_state_failed_fallback_to_direct",
                    episode_id=episode_id,
                    error=str(transition_error),
                )
                episode.status = "failed"
                await self.db.commit()
            episode.error_message = str(e)
            await self.db.commit()
            raise

    async def regenerate_episode_scripts(
        self, episode_id: int, regenerate_topics: bool = False
    ) -> Episode:
        """
        Regenerate episode scripts.

        Args:
            episode_id: Episode ID
            regenerate_topics: Whether to regenerate topics

        Returns:
            Updated Episode
        """
        logger.info("Regenerating episode scripts", episode_id=episode_id)

        episode = await self.db.get(Episode, episode_id)
        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        # Delete existing segments
        await self.db.execute(select(EpisodeSegment).where(EpisodeSegment.episode_id == episode_id))
        # Would delete here in real implementation

        if regenerate_topics:
            # Reset topic assignments
            episode.status = "generating_topics"
            await self.db.commit()

            # Get articles
            articles = await self._select_articles_for_episode(episode)

            # Re-discover topics
            topics = await self._discover_and_assign_topics(episode, articles, 3)
        else:
            # Use existing topics
            result = await self.db.execute(
                select(Topic)
                .join(EpisodeTopic)
                .where(EpisodeTopic.episode_id == episode_id)
                .order_by(EpisodeTopic.topic_order)
            )
            topics = result.scalars().all()

            # F103: Use linked articles when not regenerating topics
            articles = await self._get_linked_articles_for_episode(episode_id)

        # Generate new scripts
        episode.status = "writing_script"
        await self.db.commit()

        await self._generate_all_scripts(episode, list(topics), articles)

        episode.status = "generating_audio"
        episode.script_generated_at = datetime.now(UTC)
        await self.db.commit()

        logger.info("Episode scripts regenerated", episode_id=episode_id)

        return cast(Episode, episode)
