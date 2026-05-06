"""
Episode Service - Lifecycle Management

Manages episode creation, state transitions, and article associations.
Integrates with state machine and article selection services.

F088: Enhanced with ensure_classified_articles for integrated classification
during episode generation workflow.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, cast

import structlog
from sqlalchemy import func, or_, select
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import InsufficientArticlesError
from app.core.langfuse_client import langfuse_client
from app.models import Episode, EpisodeArticle, LLMConfiguration, Podcast
from app.models.topic import EpisodeTopic, Topic
from app.schemas.episode import (
    EpisodeSegmentDetailResponse,
    NewsArticleResponse,
    SegmentCasterInfo,
    TopicInfoResponse,
    TopicReferenceResponse,
)
from app.services.article_selection_service import ArticleSelectionService
from app.services.config_service import get_config_value
from app.services.episode_state_machine import (
    EpisodeStateMachine,
    EpisodeStatus,
    InvalidTransitionError,
)
from app.services.storage_factory import create_storage_service

logger = structlog.get_logger(__name__)


class EpisodeService:
    """
    Episode lifecycle management service

    Responsibilities:
    - Episode creation with auto-incrementing episode numbers
    - State transitions with validation
    - Article selection and association
    - Episode retrieval with related data
    """

    def __init__(self, session: AsyncSession):
        self.session = session
        self.state_machine = EpisodeStateMachine()
        self.article_selector = ArticleSelectionService(session)
        self.storage = create_storage_service()

    def _convert_audio_path_to_url(self, audio_path: str | None) -> str | None:
        """
        Convert audio file path to HTTP URL for browser playback.

        Handles:
        - file:// URIs (e.g., "file:///output/...")
        - Local absolute paths (e.g., "/output/...")
        - None values

        Returns:
        - HTTP URL if path exists and storage service is configured
        - Original path otherwise
        """
        if not audio_path:
            return audio_path

        # Convert local absolute path to file:// URI
        if audio_path.startswith("/") and not audio_path.startswith("file://"):
            audio_path = f"file://{audio_path}"

        # Convert file:// URI to HTTP URL
        if audio_path.startswith("file://"):
            return self.storage.generate_public_url(audio_path)

        return audio_path

    def _get_news_duration_from_segment_mix(self, podcast: Podcast) -> int:
        """
        Get news segment duration from segment_mix configuration.

        Handles multiple segment_mix formats:
        - Format A (Database/API): {"segments": {"news": {"included": true, "targetMinutes": 10}, ...}}
        - Format B (Frontend): {"segments": {"newsSegment": {"enabled": true, "targetDuration": 10}, ...}}

        Returns:
            News segment duration in minutes.
            Falls back to 66% of calculated total duration if news not configured.
        """
        if not podcast.segment_mix:
            # Fallback: 66% of total duration for news
            return int(podcast.get_calculated_duration_minutes() * 0.66)

        segments = podcast.segment_mix.get("segments", {})
        if not segments:
            return int(podcast.get_calculated_duration_minutes() * 0.66)

        # Format A (Database/API format)
        if "news" in segments:
            news_config = segments.get("news", {})
            if news_config.get("included", False):
                return int(news_config.get("targetMinutes", 10))
            else:
                # News disabled - return 0 (no articles needed)
                return 0

        # Format B (Frontend format)
        if "newsSegment" in segments:
            news_config = segments.get("newsSegment", {})
            if news_config.get("enabled", False):
                return int(news_config.get("targetDuration", 10))
            else:
                # News disabled - return 0
                return 0

        # Fallback
        return int(podcast.get_calculated_duration_minutes() * 0.66)

    async def create_episode(
        self,
        podcast_id: int,
        title: str | None = None,
        description: str | None = None,
        published_date: datetime | None = None,
    ) -> Episode:
        """
        Create new episode with auto-incremented episode number

        Args:
            podcast_id: Podcast ID
            title: Optional episode title
            description: Optional episode description
            published_date: F106 - When episode becomes visible.
                           None = immediate visibility (set to NOW()).
                           For scheduled episodes, set to scheduled launch time.

        Returns:
            Created Episode instance
        """
        # Get next episode number for podcast
        next_number = await self._get_next_episode_number(podcast_id)

        episode = Episode(
            podcast_id=podcast_id,
            episode_number=next_number,
            title=title,
            description=description,
            status=EpisodeStatus.PENDING.value,
            created_date=datetime.now(UTC),
            updated_at=datetime.now(UTC),
            # F106: Set visibility time - default to now if not specified
            published_date=published_date if published_date else datetime.now(UTC),
        )

        self.session.add(episode)
        await self.session.commit()
        await self.session.refresh(episode)

        logger.info(
            "episode_created",
            episode_id=episode.episode_id,
            podcast_id=podcast_id,
            episode_number=next_number,
            status=episode.status,
            published_date=episode.published_date.isoformat() if episode.published_date else None,
        )

        return episode

    async def get_episodes_for_user(
        self, podcast_id: int, include_future: bool = False
    ) -> list[Episode]:
        """
        Get episodes visible to user with F106 visibility filtering.

        Args:
            podcast_id: Podcast ID to get episodes for
            include_future: F106 - If True (admin), include episodes with future published_date.
                           If False (regular user), only return visible episodes.

        Returns:
            List of episodes, ordered by published_date DESC NULLS FIRST
        """
        query = select(Episode).where(
            Episode.podcast_id == podcast_id,
            Episode.is_active == True,  # noqa: E712
        )

        # F106: Apply visibility filter for non-admin users
        if not include_future:
            query = query.where(
                or_(
                    Episode.published_date.is_(None),
                    Episode.published_date <= datetime.now(UTC),
                )
            )

        # Order by published_date DESC, with NULL values first
        query = query.order_by(Episode.published_date.desc().nullsfirst())

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def _get_next_episode_number(self, podcast_id: int) -> int:
        """Get next episode number for podcast"""
        query = select(func.max(Episode.episode_number)).where(Episode.podcast_id == podcast_id)
        result = await self.session.execute(query)
        max_number = result.scalar()

        return (max_number or 0) + 1

    async def transition_state(self, episode_id: int, new_state: str) -> Episode:
        """
        Transition episode to new state with validation

        Args:
            episode_id: Episode ID
            new_state: Target state

        Returns:
            Updated Episode instance

        Raises:
            InvalidTransitionError: If transition is invalid
        """
        episode = await self.session.get(Episode, episode_id)
        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        current_state = episode.status

        # Validate transition via state machine
        try:
            self.state_machine.transition(current_state, new_state)
        except InvalidTransitionError as e:
            # Langfuse: Log failed transition
            langfuse_client.log_state_transition(
                episode_id=episode_id,
                from_state=current_state,
                to_state=new_state,
                podcast_id=episode.podcast_id,
                success=False,
                error=str(e),
            )

            raise

        # Update episode state
        episode.status = new_state
        episode.updated_at = datetime.now(UTC)

        # Set completed_date for completed state
        if new_state == EpisodeStatus.COMPLETED.value:
            episode.completed_date = datetime.now(UTC)
        elif new_state == EpisodeStatus.FAILED.value:
            # Clean up article and topic associations to allow reuse
            # This prevents failed episodes from locking resources
            await self._cleanup_failed_episode_associations(episode_id)

        await self.session.commit()
        await self.session.refresh(episode)

        # Langfuse: Log state transition
        trace_id = langfuse_client.log_state_transition(
            episode_id=episode_id,
            from_state=current_state,
            to_state=new_state,
            podcast_id=episode.podcast_id,
            success=True,
        )

        logger.info(
            "episode_state_transitioned",
            episode_id=episode_id,
            previous_state=current_state,
            new_state=new_state,
            langfuse_trace_id=trace_id,
        )

        return episode

    async def _cleanup_failed_episode_associations(self, episode_id: int) -> None:
        """
        Clean up article and topic associations for a failed episode.

        This allows articles and topics to be reused by future episodes,
        preventing failed episodes from permanently locking resources.

        Args:
            episode_id: Episode ID to clean up
        """
        from sqlalchemy import delete, update

        # Step 1: Delete episode-article associations
        article_delete = delete(EpisodeArticle).where(EpisodeArticle.episode_id == episode_id)
        article_result = await self.session.execute(article_delete)
        articles_deleted = cast(CursorResult, article_result).rowcount

        # Step 2: Get topic IDs that were assigned to this episode
        topic_query = select(EpisodeTopic.topic_id).where(EpisodeTopic.episode_id == episode_id)
        topic_result = await self.session.execute(topic_query)
        topic_ids = [row[0] for row in topic_result.fetchall()]

        # Step 3: Delete episode-topic associations
        topic_delete = delete(EpisodeTopic).where(EpisodeTopic.episode_id == episode_id)
        await self.session.execute(topic_delete)

        # Step 4: Reset topics to unused (only if not used by other episodes)
        if topic_ids:
            # Reset is_used flag for topics that aren't used by any other episode
            reset_topics = (
                update(Topic)
                .where(
                    Topic.topic_id.in_(topic_ids),
                    ~Topic.topic_id.in_(
                        select(EpisodeTopic.topic_id).where(EpisodeTopic.episode_id != episode_id)
                    ),
                )
                .values(is_used=False, used_in_episode_id=None)
            )
            await self.session.execute(reset_topics)

        logger.info(
            "failed_episode_associations_cleaned",
            episode_id=episode_id,
            articles_deleted=articles_deleted,
            topics_reset=len(topic_ids),
        )

    async def select_and_associate_articles(
        self, episode_id: int, target_count: int | None = None, min_confidence_score: int = 75
    ) -> dict:
        """
        Select articles and associate with episode

        Args:
            episode_id: Episode ID
            target_count: Optional article count (calculated if not provided)
            min_confidence_score: Minimum classification confidence

        Returns:
            Dict with selected_count and article_ids
        """
        episode = await self.session.get(Episode, episode_id)
        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        # Get podcast for target duration
        podcast = await self.session.get(Podcast, episode.podcast_id)
        if not podcast:
            raise ValueError(f"Podcast {episode.podcast_id} not found")

        # Calculate target count if not provided
        if target_count is None:
            # Get news segment duration from segment_mix if available
            news_segment_duration = self._get_news_duration_from_segment_mix(podcast)
            target_count = self.article_selector.calculate_target_article_count(
                target_duration_minutes=news_segment_duration
            )

        # Select articles
        selected_articles = await self.article_selector.select_articles_for_episode(
            podcast_id=podcast.podcast_id,
            target_article_count=target_count,
            min_confidence_score=min_confidence_score,
        )

        # Create associations
        article_ids = []
        for article in selected_articles:
            association = EpisodeArticle(
                episode_id=episode_id,
                article_id=article.article_id,
                assigned_date=datetime.now(UTC),
            )
            self.session.add(association)
            article_ids.append(article.article_id)

        await self.session.commit()

        logger.info(
            "articles_associated_with_episode",
            episode_id=episode_id,
            article_count=len(article_ids),
            article_ids=article_ids,
        )

        return {"selected_count": len(article_ids), "article_ids": article_ids}

    async def get_episode_with_articles(self, episode_id: int) -> dict | None:
        """
        Retrieve episode with associated articles

        Args:
            episode_id: Episode ID

        Returns:
            Dict with episode, articles, and article_count, or None if not found
        """
        episode = await self.session.get(Episode, episode_id)
        if not episode:
            return None

        # Get associated articles
        articles = await self.article_selector.get_episode_articles(episode_id)

        return {"episode": episode, "articles": articles, "article_count": len(articles)}

    async def get_episode_status(self, episode_id: int) -> str | None:
        """Get current episode status"""
        episode = await self.session.get(Episode, episode_id)
        return episode.status if episode else None

    async def can_transition_to(self, episode_id: int, new_state: str) -> bool:
        """Check if episode can transition to new state"""
        episode = await self.session.get(Episode, episode_id)
        if not episode:
            return False

        return self.state_machine.can_transition(episode.status, new_state)

    async def get_allowed_transitions(self, episode_id: int) -> list[str]:
        """Get list of allowed state transitions for episode"""
        episode = await self.session.get(Episode, episode_id)
        if not episode:
            return []

        return self.state_machine.get_allowed_transitions(episode.status)

    # DD-12: Additional methods for Episode Management API

    async def list_episodes(
        self,
        podcast_id: int,
        page: int = 1,
        per_page: int = 20,
        status_filter: str | None = None,
        is_public_filter: bool | None = None,
        created_after: datetime | None = None,
        created_before: datetime | None = None,
    ) -> dict:
        """
        List episodes for a podcast with filtering and pagination.

        Args:
            podcast_id: Podcast ID to list episodes for.
            page: Page number (1-indexed).
            per_page: Results per page (max 100).
            status_filter: Filter by episode status (optional).
            is_public_filter: Filter by public/private status (optional).
            created_after: Filter episodes created after date (optional).
            created_before: Filter episodes created before date (optional).

        Returns:
            Dictionary with total, page, per_page, and items.
        """
        logger.info(
            "listing_episodes",
            podcast_id=podcast_id,
            page=page,
            per_page=per_page,
            status_filter=status_filter,
            is_public_filter=is_public_filter,
        )

        # Build query
        query = select(Episode).where(Episode.podcast_id == podcast_id)

        # Apply filters
        if status_filter:
            query = query.where(Episode.status == status_filter)

        if is_public_filter is not None:
            query = query.where(Episode.is_public == is_public_filter)

        if created_after:
            query = query.where(Episode.created_date >= created_after)

        if created_before:
            query = query.where(Episode.created_date <= created_before)

        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar() or 0

        # Apply sorting (most recent first)
        from sqlalchemy import desc

        query = query.order_by(desc(Episode.episode_number))

        # Apply pagination
        per_page = min(per_page, 100)  # Max 100 per page
        offset = (page - 1) * per_page
        query = query.offset(offset).limit(per_page)

        # Execute
        result = await self.session.execute(query)
        episodes = result.scalars().all()

        # Convert to dictionaries with HTTP URLs for audio playback
        items = [
            {
                "episode_id": ep.episode_id,
                "podcast_id": ep.podcast_id,
                "episode_number": ep.episode_number,
                "title": ep.title,
                "description": ep.description,
                "status": ep.status,
                "audio_file_path": (
                    self.storage.generate_public_url(ep.audio_file_path)
                    if ep.audio_file_path and ep.audio_file_path.startswith("file://")
                    else ep.audio_file_path
                ),
                "audio_duration_seconds": ep.audio_duration_seconds,
                "total_cost_usd": float(ep.total_cost_usd) if ep.total_cost_usd else 0.0,
                "created_date": ep.created_date.isoformat() if ep.created_date else None,
                "completed_date": ep.completed_date.isoformat() if ep.completed_date else None,
                # F025: Public/Private Episode Publishing fields
                "is_public": ep.is_public,
                "published_date": ep.published_date,
                "public_published_date": ep.public_published_date,
            }
            for ep in episodes
        ]

        logger.info("episodes_listed", total=total, returned=len(items))

        return {"total": total, "page": page, "per_page": per_page, "items": items}

    async def get_episode_detail(self, episode_id: int) -> dict:
        """
        Get detailed episode information with all relationships.

        Args:
            episode_id: Episode ID to retrieve.

        Returns:
            Dictionary with episode details including segments, topics, and articles.

        Raises:
            ValueError: If episode not found.
        """
        logger.info("getting_episode_detail", episode_id=episode_id)

        # Query with relationships
        from app.models.episode import EpisodeSegment
        from app.models.podcast import Podcast
        from app.models.rss import RSSArticle, RSSSource
        from app.models.topic import EpisodeArticle, EpisodeTopic, Topic

        query = (
            select(Episode, Podcast.title, Podcast.cover_image)
            .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
            .where(Episode.episode_id == episode_id)
        )

        result = await self.session.execute(query)
        row = result.one_or_none()

        if not row:
            raise ValueError(f"Episode {episode_id} not found")

        episode, podcast_title, podcast_cover_image = row

        # Get segments separately
        segments_query = (
            select(EpisodeSegment)
            .where(EpisodeSegment.episode_id == episode_id)
            .order_by(EpisodeSegment.segment_order)
        )
        segments_result = await self.session.execute(segments_query)
        segments = segments_result.scalars().all()

        # NEW: Get topics via episode_topics junction table
        topics_query = (
            select(Topic)
            .join(EpisodeTopic, Topic.topic_id == EpisodeTopic.topic_id)
            .where(EpisodeTopic.episode_id == episode_id)
            .order_by(EpisodeTopic.topic_order)
        )
        topics_result = await self.session.execute(topics_query)
        topics = topics_result.scalars().all()

        # NEW: Get articles via episode_articles junction table with RSS source
        articles_query = (
            select(
                RSSArticle, RSSSource, EpisodeArticle.used_in_segment, EpisodeArticle.assigned_date
            )
            .join(EpisodeArticle, RSSArticle.article_id == EpisodeArticle.article_id)
            .join(RSSSource, RSSArticle.source_id == RSSSource.rss_id)
            .where(EpisodeArticle.episode_id == episode_id)
        )
        articles_result = await self.session.execute(articles_query)
        articles_rows = articles_result.all()

        # Build response
        # Convert file:// URLs to HTTP URLs for audio playback
        audio_file_path = self._convert_audio_path_to_url(episode.audio_file_path)

        response = {
            "episode_id": episode.episode_id,
            "podcast_id": episode.podcast_id,
            "podcast_title": podcast_title,
            "podcast_cover_url": f"/api/v1/podcasts/{episode.podcast_id}/cover",
            "episode_number": episode.episode_number,
            "title": episode.title,
            "description": episode.description,
            "status": episode.status,
            "script_content": episode.script_content,
            "audio_file_path": audio_file_path,
            "audio_stream_url": f"/api/v1/episodes/{episode.episode_id}/audio"
            if episode.audio_file_path
            else None,
            "audio_duration_seconds": episode.audio_duration_seconds,
            "audio_file_size_bytes": episode.audio_file_size_bytes,
            "total_cost_usd": float(episode.total_cost_usd) if episode.total_cost_usd else 0.0,
            "created_date": episode.created_date.isoformat() if episode.created_date else None,
            "completed_date": episode.completed_date.isoformat()
            if episode.completed_date
            else None,
            "published_date": episode.published_date.isoformat()
            if episode.published_date
            else None,
            # F025: Public/Private Episode Publishing fields
            "is_public": episode.is_public if episode.is_public is not None else False,
            "public_published_date": episode.public_published_date.isoformat()
            if episode.public_published_date
            else None,
            "segments": await self._build_enhanced_segments(list(segments), episode_id),
            "topics": [
                {
                    "topic_id": topic.topic_id,
                    "podcast_id": topic.podcast_id,
                    "title": topic.topic_title,
                    "description": topic.topic_description,
                    "topic_source": topic.topic_source,
                    "is_used": topic.is_used,
                    "used_in_episode_id": topic.used_in_episode_id,
                    "status": topic.status,
                    "relevance_score": topic.relevance_score,
                    "source_article_count": topic.source_article_count,
                    "created_date": topic.created_date.isoformat() if topic.created_date else None,
                    "research_sources": [],  # TODO: Implement research_sources if table exists
                }
                for topic in topics
            ],
            "articles": [
                {
                    "article_id": article.article_id,
                    "title": article.title,
                    "url": article.url,
                    "summary": article.summary or article.content[:500] if article.content else "",
                    "published_at": article.published_date.isoformat()
                    if article.published_date
                    else None,
                    "rss_source": {"source_id": source.rss_id, "source_name": source.rss_name},
                    "used_in_segment": used_in_segment,
                    "assigned_date": assigned_date.isoformat() if assigned_date else None,
                }
                for article, source, used_in_segment, assigned_date in articles_rows
            ],
        }

        logger.info(
            "episode_detail_retrieved",
            episode_id=episode_id,
            segments_count=len(segments),
            topics_count=len(topics),
            articles_count=len(articles_rows),
        )

        return response

    async def trigger_episode_generation(
        self, podcast_id: int, published_date: datetime | None = None
    ) -> dict:
        """
        Trigger asynchronous episode generation for a podcast.

        Prevents duplicate generation by checking for existing in-progress episodes.
        An episode is considered "in-progress" if its status is not terminal
        (i.e., not 'completed' or 'failed').

        Args:
            podcast_id: Podcast ID to generate episode for.
            published_date: F106 - Optional scheduled visibility time.

        Returns:
            Dictionary with episode_id, podcast_id, episode_number, and status.

        Raises:
            ValueError: If an episode is already being generated for this podcast.
        """
        logger.info("triggering_episode_generation", podcast_id=podcast_id)

        # Check for existing in-progress episodes to prevent duplicates
        # Terminal statuses are 'completed' and 'failed' - all others are in-progress
        in_progress_statuses = [
            "pending",
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
        ]

        result = await self.session.execute(
            select(Episode)
            .where(
                Episode.podcast_id == podcast_id,
                Episode.status.in_(in_progress_statuses),
            )
            .order_by(Episode.created_date.desc())
            .limit(1)
        )
        existing_episode = result.scalar_one_or_none()

        if existing_episode:
            logger.warning(
                "duplicate_episode_generation_prevented",
                podcast_id=podcast_id,
                existing_episode_id=existing_episode.episode_id,
                existing_status=existing_episode.status,
            )
            raise ValueError(
                f"Episode {existing_episode.episode_id} is already being generated "
                f"for this podcast (status: {existing_episode.status}). "
                "Please wait for it to complete or fail before starting a new one."
            )

        # Create episode using existing method (F106: Pass published_date)
        episode = await self.create_episode(podcast_id=podcast_id, published_date=published_date)

        logger.info("episode_generation_triggered", episode_id=episode.episode_id)

        return {
            "episode_id": episode.episode_id,
            "podcast_id": episode.podcast_id,
            "episode_number": episode.episode_number,
            "status": episode.status,
        }

    async def get_episode_status_detail(self, episode_id: int) -> dict:
        """
        Get episode generation status with progress tracking.

        Args:
            episode_id: Episode ID to check status for.

        Returns:
            Dictionary with status, progress, and segment completion info.

        Raises:
            ValueError: If episode not found.
        """
        logger.info("getting_episode_status", episode_id=episode_id)

        from app.models.episode import EpisodeSegment

        # Get episode with segments
        query = select(Episode).where(Episode.episode_id == episode_id)

        result = await self.session.execute(query)
        episode = result.scalar_one_or_none()

        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        # Get segments separately
        segments_query = select(EpisodeSegment).where(EpisodeSegment.episode_id == episode_id)
        segments_result = await self.session.execute(segments_query)
        segments = segments_result.scalars().all()

        # Calculate progress
        total_segments = len(segments)
        completed_segments = sum(1 for seg in segments if seg.status == "completed")

        progress_percent = 0
        if total_segments > 0:
            progress_percent = int((completed_segments / total_segments) * 100)

        return {
            "episode_id": episode.episode_id,
            "status": episode.status,
            "total_segments": total_segments,
            "completed_segments": completed_segments,
            "progress_percent": progress_percent,
        }

    async def retry_episode(self, episode_id: int) -> dict:
        """
        Retry failed episode generation.

        Args:
            episode_id: Episode ID to retry.

        Returns:
            Dictionary with episode_id and new status.

        Raises:
            ValueError: If episode not found or not in failed state.
        """
        logger.info("retrying_episode", episode_id=episode_id)

        # Get episode
        result = await self.session.execute(select(Episode).where(Episode.episode_id == episode_id))
        episode = result.scalar_one_or_none()

        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        if episode.status != "failed":
            raise ValueError("Only failed episodes can be retried")

        # Reset status to pending
        episode.status = "pending"
        episode.updated_at = datetime.now(UTC)
        await self.session.commit()

        logger.info("episode_retried", episode_id=episode_id)

        return {"episode_id": episode.episode_id, "status": episode.status}

    async def delete_episode(self, episode_id: int) -> None:
        """
        Soft delete episode (F058 - set is_active=false, archived_at=now).

        Args:
            episode_id: Episode ID to delete.

        Raises:
            ValueError: If episode not found.
        """
        from datetime import datetime

        logger.info("deleting_episode", episode_id=episode_id)

        # Get episode
        result = await self.session.execute(select(Episode).where(Episode.episode_id == episode_id))
        episode = result.scalar_one_or_none()

        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        # Soft delete (F058)
        episode.is_active = False
        episode.archived_at = datetime.now(UTC)

        await self.session.flush()  # Ensure changes are written before commit
        await self.session.commit()

        logger.info("episode_soft_deleted", episode_id=episode_id, archived_at=episode.archived_at)

    async def calculate_episode_statistics(self, episode_id: int) -> dict:
        """
        Calculate episode statistics from segments.

        Args:
            episode_id: Episode ID to calculate stats for.

        Returns:
            Dictionary with total_segments, total_duration_seconds, and total_cost_usd.

        Raises:
            ValueError: If episode not found.
        """
        logger.info("calculating_episode_statistics", episode_id=episode_id)

        from decimal import Decimal

        from app.models.episode import EpisodeSegment

        # Get segments
        result = await self.session.execute(
            select(EpisodeSegment).where(EpisodeSegment.episode_id == episode_id)
        )
        segments = result.scalars().all()

        if not segments:
            # Check if episode exists
            episode_result = await self.session.execute(
                select(Episode).where(Episode.episode_id == episode_id)
            )
            if not episode_result.scalar_one_or_none():
                raise ValueError(f"Episode {episode_id} not found")

        # Calculate totals
        total_segments = len(segments)
        total_duration = sum(seg.audio_duration_seconds or 0 for seg in segments)
        total_cost = sum(seg.llm_cost or Decimal("0.0") for seg in segments)

        stats = {
            "total_segments": total_segments,
            "total_duration_seconds": total_duration,
            "total_cost_usd": float(total_cost),
        }

        logger.info("episode_statistics_calculated", episode_id=episode_id, **stats)

        return stats

    async def get_next_episode_number(self, podcast_id: int) -> int:
        """
        Get next episode number for podcast (wrapper for _get_next_episode_number).

        Args:
            podcast_id: Podcast ID to get next episode number for.

        Returns:
            Next episode number (auto-incremented).
        """
        return await self._get_next_episode_number(podcast_id)

    async def check_podcast_access(
        self, user_id: int, podcast_id: int, required_role: str = "viewer"
    ) -> bool:
        """
        Check if user has access to podcast with required role.

        Args:
            user_id: User ID to check access for.
            podcast_id: Podcast ID to check access to.
            required_role: Minimum required role (owner, editor, viewer).

        Returns:
            True if user has access, False otherwise.
        """
        logger.debug(
            "checking_podcast_access",
            user_id=user_id,
            podcast_id=podcast_id,
            required_role=required_role,
        )

        from app.models.associations import UserPodcast

        # Get user-podcast relationship
        result = await self.session.execute(
            select(UserPodcast).where(
                UserPodcast.user_id == user_id, UserPodcast.podcast_id == podcast_id
            )
        )

        user_podcast = result.scalar_one_or_none()

        if not user_podcast:
            return False

        # Role hierarchy: owner > editor > viewer
        role_hierarchy = {"owner": 3, "editor": 2, "viewer": 1}

        user_role_level = role_hierarchy.get(user_podcast.role, 0)
        required_role_level = role_hierarchy.get(required_role, 0)

        return user_role_level >= required_role_level

    async def check_episode_access(self, user_id: int | None, episode_id: int) -> bool:
        """
        Check if user can access episode based on episode.is_public flag (F025).

        Rules (F025 Public/Private Episode Publishing Control - Updated for Landing Page):
        - If episode.is_public == True: Any user can access (authenticated or not)
        - If episode.is_public == False: Only podcast owner can access (requires authentication)

        Args:
            user_id: User ID from JWT token, or None for unauthenticated users
            episode_id: Episode ID to check

        Returns:
            True if user has access, False otherwise
        """
        from app.models.podcast import Podcast

        # F025: Get episode and podcast, including episode.is_public
        result = await self.session.execute(
            select(Episode, Podcast.user_id)
            .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
            .where(Episode.episode_id == episode_id)
        )

        row = result.one_or_none()

        if not row:
            logger.debug("episode_not_found_access_check", episode_id=episode_id)
            return False  # Episode not found

        episode, podcast_owner_id = row

        # F025: Public episode - Allow any user (authenticated or not)
        if episode.is_public:
            logger.debug(
                "episode_access_granted_public",
                episode_id=episode_id,
                user_id=user_id,
                is_public=True,
                authenticated=user_id is not None,
            )
            return True

        # F025: Private episode - Only allow owner (requires authentication)
        if user_id and podcast_owner_id == user_id:
            logger.debug(
                "episode_access_granted_owner",
                episode_id=episode_id,
                user_id=user_id,
                is_public=False,
            )
            return True

        logger.warning(
            "episode_access_denied",
            episode_id=episode_id,
            user_id=user_id,
            is_public=episode.is_public,
            podcast_owner_id=podcast_owner_id,
            authenticated=user_id is not None,
        )
        return False

    async def validate_episode_podcast(self, episode_id: int, podcast_id: int) -> bool:
        """
        Validate that episode belongs to specified podcast.

        Args:
            episode_id: Episode ID to validate.
            podcast_id: Expected podcast ID.

        Returns:
            True if episode belongs to podcast, False otherwise.
        """
        logger.debug("validating_episode_podcast", episode_id=episode_id, podcast_id=podcast_id)

        result = await self.session.execute(
            select(Episode).where(
                Episode.episode_id == episode_id, Episode.podcast_id == podcast_id
            )
        )

        episode = result.scalar_one_or_none()

        return episode is not None

    # F056: Recent Episodes Module methods

    async def get_recent_episodes(self, user_id: int, limit: int = 5) -> dict:
        """
        Get recent episodes for user across all their podcasts.

        This method uses a single query with JOINs to fetch episodes along with
        their podcast information and status mappings. Avoids N+1 queries.

        Args:
            user_id: User ID from JWT token
            limit: Maximum number of episodes to return (default: 5)

        Returns:
            Dict with:
                - total: Total episode count for user
                - items: List of episode dicts with podcast info and status mapping

        Example:
            >>> service = EpisodeService(session)
            >>> result = await service.get_recent_episodes(user_id=1, limit=5)
            >>> print(result['total'])
            42
            >>> print(len(result['items']))
            5
        """
        from app.models.episode_status_mapping import EpisodeStatusMapping

        logger.info("getting_recent_episodes", user_id=user_id, limit=limit)

        # Build query with JOINs (single query, no N+1)
        # Only show completed episodes to users (hide failed/in-progress)
        query = (
            select(
                Episode,
                Podcast.title.label("podcast_title"),
                Podcast.podcast_id,
                Podcast.cover_image,
                EpisodeStatusMapping.display_status,
                EpisodeStatusMapping.icon.label("status_icon"),
                EpisodeStatusMapping.color.label("status_color"),
            )
            .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
            .outerjoin(EpisodeStatusMapping, Episode.status == EpisodeStatusMapping.db_status)
            .where(Podcast.user_id == user_id)
            .where(Episode.status == EpisodeStatus.COMPLETED.value)
            .order_by(Episode.created_date.desc())
            .limit(limit)
        )

        result = await self.session.execute(query)
        rows = result.all()

        # Count total completed episodes for user
        count_query = (
            select(func.count(Episode.episode_id))
            .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
            .where(Podcast.user_id == user_id)
            .where(Episode.status == EpisodeStatus.COMPLETED.value)
        )
        total_result = await self.session.execute(count_query)
        total = total_result.scalar() or 0

        # Build response items
        items = []
        for row in rows:
            (episode, podcast_title, podcast_id, cover_image, display_status, icon, color) = row

            # Generate podcast cover URL (always available via default logo fallback)
            podcast_cover_url = f"/api/v1/podcasts/{podcast_id}/cover"

            items.append(
                {
                    "episode_id": episode.episode_id,
                    "podcast_id": podcast_id,
                    "podcast_title": podcast_title,
                    "podcast_cover_url": podcast_cover_url,
                    "episode_number": episode.episode_number,
                    "title": episode.title,
                    "description": episode.description,
                    "status": episode.status,
                    "display_status": display_status or episode.status,  # Fallback to db_status
                    "status_icon": icon,
                    "status_color": color,
                    "audio_file_path": (
                        self.storage.generate_public_url(episode.audio_file_path)
                        if episode.audio_file_path and episode.audio_file_path.startswith("file://")
                        else episode.audio_file_path
                    ),
                    "audio_duration_seconds": episode.audio_duration_seconds,
                    "total_cost_usd": float(episode.total_cost_usd)
                    if episode.total_cost_usd
                    else 0.0,
                    "created_date": episode.created_date.isoformat()
                    if episode.created_date
                    else None,
                    "completed_date": episode.completed_date.isoformat()
                    if episode.completed_date
                    else None,
                    "published_date": episode.published_date.isoformat()
                    if episode.published_date
                    else None,
                    # F025: Public/Private Episode Publishing fields
                    "is_public": getattr(episode, "is_public", False) or False,
                    "public_published_date": episode.public_published_date
                    if hasattr(episode, "public_published_date")
                    else None,
                }
            )

        logger.info("recent_episodes_retrieved", user_id=user_id, total=total, returned=len(items))

        return {"total": total, "items": items}

    async def get_all_episodes_filtered(
        self,
        user_id: int,
        page: int = 1,
        per_page: int = 20,
        podcast_id: int | None = None,
        status: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> dict:
        """
        Get all episodes for user with filtering and pagination.

        Args:
            user_id: User ID from JWT token
            page: Page number (1-indexed)
            per_page: Results per page (max 100)
            podcast_id: Optional filter by podcast ID
            status: Optional filter by episode status
            date_from: Optional filter by created_date >= this date (YYYY-MM-DD)
            date_to: Optional filter by created_date <= this date (YYYY-MM-DD)

        Returns:
            Dict with total, page, per_page, and items

        Raises:
            ValueError: If filters are invalid
        """
        from datetime import date as date_type

        from app.models.episode_status_mapping import EpisodeStatusMapping

        logger.info(
            "getting_filtered_episodes",
            user_id=user_id,
            page=page,
            per_page=per_page,
            podcast_id=podcast_id,
            status=status,
        )

        # Validate and convert dates
        date_from_dt = None
        date_to_dt = None
        if date_from:
            try:
                date_from_dt = date_type.fromisoformat(date_from)
            except ValueError:
                raise ValueError(f"Invalid date_from format: {date_from}. Use YYYY-MM-DD") from None

        if date_to:
            try:
                date_to_dt = date_type.fromisoformat(date_to)
            except ValueError:
                raise ValueError(f"Invalid date_to format: {date_to}. Use YYYY-MM-DD") from None

        # Build base query with JOINs
        query = (
            select(
                Episode,
                Podcast.title.label("podcast_title"),
                Podcast.podcast_id,
                Podcast.cover_image,
                EpisodeStatusMapping.display_status,
                EpisodeStatusMapping.icon.label("status_icon"),
                EpisodeStatusMapping.color.label("status_color"),
            )
            .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
            .outerjoin(EpisodeStatusMapping, Episode.status == EpisodeStatusMapping.db_status)
            .where(Podcast.user_id == user_id)
        )

        # Apply filters
        if podcast_id:
            query = query.where(Episode.podcast_id == podcast_id)

        if status:
            query = query.where(Episode.status == status)

        if date_from_dt:
            query = query.where(func.date(Episode.created_date) >= date_from_dt)

        if date_to_dt:
            query = query.where(func.date(Episode.created_date) <= date_to_dt)

        # Count total matching records
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar() or 0

        # Apply sorting and pagination
        per_page = min(per_page, 100)  # Max 100 per page
        offset = (page - 1) * per_page

        query = query.order_by(Episode.created_date.desc())
        query = query.offset(offset).limit(per_page)

        # Execute query
        result = await self.session.execute(query)
        rows = result.all()

        # Build response items
        items = []
        for row in rows:
            (episode, podcast_title, podcast_id_val, cover_image, display_status, icon, color) = row

            # Generate podcast cover URL (always available via default logo fallback)
            podcast_cover_url = f"/api/v1/podcasts/{podcast_id_val}/cover"

            items.append(
                {
                    "episode_id": episode.episode_id,
                    "podcast_id": podcast_id_val,
                    "podcast_title": podcast_title,
                    "podcast_cover_url": podcast_cover_url,
                    "episode_number": episode.episode_number,
                    "title": episode.title,
                    "description": episode.description,
                    "status": episode.status,
                    "display_status": display_status or episode.status,
                    "status_icon": icon,
                    "status_color": color,
                    "audio_file_path": (
                        self.storage.generate_public_url(episode.audio_file_path)
                        if episode.audio_file_path and episode.audio_file_path.startswith("file://")
                        else episode.audio_file_path
                    ),
                    "audio_duration_seconds": episode.audio_duration_seconds,
                    "total_cost_usd": float(episode.total_cost_usd)
                    if episode.total_cost_usd
                    else 0.0,
                    "created_date": episode.created_date.isoformat()
                    if episode.created_date
                    else None,
                    "completed_date": episode.completed_date.isoformat()
                    if episode.completed_date
                    else None,
                    "published_date": episode.published_date.isoformat()
                    if episode.published_date
                    else None,
                    # F025: Public/Private Episode Publishing fields
                    "is_public": episode.is_public,
                    "public_published_date": episode.public_published_date,
                }
            )

        logger.info(
            "filtered_episodes_retrieved",
            user_id=user_id,
            total=total,
            page=page,
            returned=len(items),
        )

        return {"total": total, "page": page, "per_page": per_page, "items": items}

    # ========== F058: Enhanced Podcast View API ==========

    async def get_episode_segments(self, episode_id: int) -> list[dict]:
        """
        Get all segments for an episode with audio paths (F058).

        Args:
            episode_id: Episode ID

        Returns:
            List of segment dicts with segment_id, segment_order, segment_type,
            script_text, audio_file_path, audio_duration_seconds

        Raises:
            ValueError: If episode not found
        """
        from app.models.episode import EpisodeSegment

        # Verify episode exists
        result = await self.session.execute(select(Episode).where(Episode.episode_id == episode_id))
        episode = result.scalar_one_or_none()
        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        # Get segments ordered by segment_order
        segments_result = await self.session.execute(
            select(EpisodeSegment)
            .where(EpisodeSegment.episode_id == episode_id)
            .order_by(EpisodeSegment.segment_order)
        )
        segments = segments_result.scalars().all()

        logger.debug("episode_segments_retrieved", episode_id=episode_id, count=len(segments))

        return [
            {
                "segment_id": seg.segment_id,
                "segment_order": seg.segment_order,
                "segment_type": seg.segment_type,
                "script_text": seg.script_text,
                "audio_file_path": (
                    self.storage.generate_public_url(seg.audio_file_path)
                    if seg.audio_file_path and seg.audio_file_path.startswith("file://")
                    else seg.audio_file_path
                ),
                "audio_duration_seconds": seg.audio_duration_seconds,
            }
            for seg in segments
        ]

    async def update_episode_metadata(
        self, episode_id: int, title: str | None = None, description: str | None = None
    ) -> Episode:
        """
        Update episode title and description (F058).

        Args:
            episode_id: Episode ID
            title: New title (optional)
            description: New description (optional)

        Returns:
            Updated Episode

        Raises:
            ValueError: If episode not found
        """
        # Get episode
        result = await self.session.execute(select(Episode).where(Episode.episode_id == episode_id))
        episode = result.scalar_one_or_none()

        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        # Update fields
        if title is not None:
            episode.title = title

        if description is not None:
            episode.description = description

        await self.session.commit()
        await self.session.refresh(episode)

        logger.info(
            "episode_metadata_updated", episode_id=episode_id, title=title, description=description
        )

        return episode

    async def generate_share_token(self, episode_id: int, expires_hours: int = 72) -> str:
        """
        Generate JWT share token for episode (F058).

        Args:
            episode_id: Episode ID
            expires_hours: Token expiry in hours (default 72)

        Returns:
            JWT token string

        Raises:
            ValueError: If episode not found
        """
        import os
        from datetime import datetime, timedelta

        import jwt

        # Verify episode exists
        result = await self.session.execute(select(Episode).where(Episode.episode_id == episode_id))
        episode = result.scalar_one_or_none()

        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        # Create JWT payload
        expiry = datetime.now(UTC) + timedelta(hours=expires_hours)
        payload = {
            "episode_id": episode_id,
            "type": "episode_share",
            "exp": expiry.timestamp(),
        }

        # Get secret key from environment
        secret_key = os.getenv("SECRET_KEY", "dev-secret-key")

        # Generate token
        token = jwt.encode(payload, secret_key, algorithm="HS256")

        logger.info("share_token_generated", episode_id=episode_id, expires_at=expiry.isoformat())

        return token

    # ==================== F088: Integrated Classification ====================

    async def get_llm_config_for_classification(self) -> int | None:
        """
        Get LLM configuration ID for article classification.

        F088: Retrieves the active LLM config with usage_context='classification'
        and highest priority.

        Returns:
            LLM config ID if found, None otherwise
        """
        query = (
            select(LLMConfiguration.llm_config_id)
            .where(
                LLMConfiguration.usage_context == "classification",
                LLMConfiguration.is_active == True,  # noqa: E712
            )
            .order_by(LLMConfiguration.priority.asc())  # Lower priority number = higher priority
            .limit(1)
        )

        result = await self.session.execute(query)
        config = result.scalar_one_or_none()

        return config

    async def ensure_classified_articles(
        self,
        podcast: Podcast,
        llm_config_id: int,
        min_relevant_articles: int | None = None,
    ) -> dict[str, Any]:
        """
        Ensure podcast has enough classified relevant articles for episode generation.

        F088: This method checks if the podcast needs news segments and if so,
        ensures there are enough classified relevant articles by:
        1. Checking if podcast.segment_mix.include_news is True
        2. Getting unclassified articles for podcast's content areas
        3. Running classification if needed
        4. Verifying minimum relevant article count

        Args:
            podcast: Podcast instance with content_areas loaded
            llm_config_id: LLM configuration ID for classification
            min_relevant_articles: Minimum relevant articles needed (default from config)

        Returns:
            Dict with status and classification results:
            - status: 'completed' or 'skipped'
            - reason: If skipped, the reason (e.g., 'news_disabled', 'no_content_areas')
            - classification_ran: Whether classification was executed
            - relevant_count: Count of relevant articles after classification

        Raises:
            InsufficientArticlesError: If not enough relevant articles after classification
        """
        from app.services.classification_job_service import ClassificationJobService

        # Capture podcast_id early to avoid MissingGreenlet errors.
        # The classification service commits internally, which expires
        # ORM attributes. Accessing podcast.podcast_id after that would
        # trigger a synchronous lazy load in an async context.
        podcast_id = podcast.podcast_id

        # Check if news is enabled for this podcast
        # segment_mix can have two structures:
        # 1. Legacy: {"include_news": bool}
        # 2. New: {"segments": {"news": {"included": bool}}}
        segment_mix = podcast.segment_mix or {}

        # Check new structure first (only if "segments" key exists and is non-empty)
        segments = segment_mix.get("segments", {})
        if segments:
            # New structure: {"segments": {"news": {"included": bool}}}
            news_segment = segments.get("news", {})
            if isinstance(news_segment, dict):
                include_news = news_segment.get("included", True)
            else:
                include_news = True  # Default to True if news_segment is not a dict
        else:
            # Fallback to legacy structure: {"include_news": bool}
            include_news = segment_mix.get("include_news", True)  # Default to True

        if not include_news:
            logger.info(
                "ensure_classified_articles_skipped",
                podcast_id=podcast_id,
                reason="news_disabled",
            )
            return {
                "status": "skipped",
                "reason": "news_disabled",
                "classification_ran": False,
                "relevant_count": 0,
            }

        # Check if podcast has content areas
        if not podcast.content_areas:
            logger.info(
                "ensure_classified_articles_skipped",
                podcast_id=podcast_id,
                reason="no_content_areas",
            )
            return {
                "status": "skipped",
                "reason": "no_content_areas",
                "classification_ran": False,
                "relevant_count": 0,
            }

        # Get configuration values
        if min_relevant_articles is None:
            min_relevant_articles = await get_config_value(
                self.session,
                "classification",
                "min_relevant_articles_for_news",
                default=3,
            )

        classification_limit = await get_config_value(
            self.session,
            "classification",
            "default_classification_limit",
            default=50,
        )

        max_article_age = await get_config_value(
            self.session,
            "classification",
            "max_article_age_days",
            default=7,
        )

        classification_service = ClassificationJobService(self.session)

        # Get unclassified articles for this podcast's content areas
        unclassified_ids = await classification_service.get_unclassified_articles_for_podcast(
            podcast_id=podcast_id,
            limit=classification_limit,
            max_age_days=max_article_age,
        )

        classification_ran = False

        # Run classification if there are unclassified articles
        if unclassified_ids:
            logger.info(
                "ensure_classified_articles_running",
                podcast_id=podcast_id,
                unclassified_count=len(unclassified_ids),
            )

            classification_result = await classification_service.classify_unclassified_for_podcast(
                podcast_id=podcast_id,
                llm_config_id=llm_config_id,
                limit=classification_limit,
                max_age_days=max_article_age,
            )

            classification_ran = True

            logger.info(
                "ensure_classified_articles_completed",
                podcast_id=podcast_id,
                status=classification_result["status"],
                relevant_count=classification_result.get("relevant_count", 0),
            )

        # Check if we have enough relevant articles now
        relevant_count = await classification_service.get_relevant_article_count(
            podcast_id=podcast_id,
            max_age_days=max_article_age,
        )

        if relevant_count < min_relevant_articles:
            logger.warning(
                "ensure_classified_articles_insufficient",
                podcast_id=podcast_id,
                required=min_relevant_articles,
                available=relevant_count,
            )
            raise InsufficientArticlesError(
                message=(
                    f"Insufficient relevant articles for episode generation. "
                    f"Required: {min_relevant_articles}, Available: {relevant_count}"
                ),
                required_count=min_relevant_articles,
                available_count=relevant_count,
                podcast_id=podcast_id,
            )

        return {
            "status": "completed",
            "classification_ran": classification_ran,
            "relevant_count": relevant_count,
        }

    # ==================== F093: Episode Segment Enhancement ====================

    async def _build_enhanced_segments(
        self, segments: list, episode_id: int
    ) -> list["EpisodeSegmentDetailResponse"]:
        """
        Build enhanced segment responses with topic info and news articles.

        F093: Constructs EpisodeSegmentDetailResponse objects with:
        - topic_info for topic segments (segment_type == 'topic')
        - news_articles for news segments (segment_type == 'news')
        - casters for all segments with participating_casters
        - start_time_seconds calculated with delays and crossfade adjustments

        The timing calculation accounts for:
        1. Silence delays added at the start of each segment during concatenation
        2. Crossfade overlap between consecutive segments

        Formula for segment N's content start time:
        - Segment 0: delay[0]
        - Segment N (N>0): sum(durations[0..N-1]) + sum(delays[0..N]) - N * crossfade

        Args:
            segments: List of EpisodeSegment model instances
            episode_id: Episode ID for news article lookup

        Returns:
            List of EpisodeSegmentDetailResponse
        """
        from app.schemas.episode import EpisodeSegmentDetailResponse

        # Get news articles once for the entire episode (used by news segments)
        news_articles = await self._get_news_articles(episode_id)

        # Fetch segment delay configs from podforger_config
        segment_delays = await self._get_segment_delay_configs()

        # Get crossfade value (default 0ms when missing)
        crossfade_ms = await get_config_value(self.session, "tts", "crossfade_ms", default=0)
        crossfade_seconds = int(crossfade_ms) / 1000.0

        enhanced_segments = []
        cumulative_duration: float = 0  # Sum of segment durations (without delays)
        cumulative_delay: float = 0  # Sum of delays

        for idx, seg in enumerate(segments):
            # Get delay for this segment type (in seconds)
            delay_ms = segment_delays.get(seg.segment_type, 0)
            delay_seconds = delay_ms / 1000.0

            # Calculate content start time
            # - First segment: content starts after its delay
            # - Subsequent segments: account for crossfade overlap
            if idx == 0:
                content_start_time = delay_seconds
            else:
                # Content starts after: all previous durations + all delays so far + this delay - crossfades
                content_start_time = (
                    cumulative_duration
                    + cumulative_delay
                    + delay_seconds
                    - (idx * crossfade_seconds)
                )

            # Round to avoid floating point precision issues
            content_start_time = round(content_start_time, 3)

            # Get topic info if this is a topic segment
            topic_info = None
            if seg.topic_id:
                topic_info = await self._get_topic_info(seg.topic_id)

            # Get casters for this segment
            casters = await self._get_casters_for_segment(seg.participating_casters or [])

            # Determine which news articles to include (only for news segments)
            segment_news_articles = []
            if seg.segment_type == "news":
                segment_news_articles = news_articles

            # Build enhanced segment response
            enhanced_segments.append(
                EpisodeSegmentDetailResponse(
                    segment_id=seg.segment_id,
                    episode_id=seg.episode_id,
                    topic_id=seg.topic_id,
                    segment_type=seg.segment_type,
                    segment_order=seg.segment_order,
                    script_text=seg.script_text,
                    participating_casters=seg.participating_casters or [],
                    audio_file_path=self._convert_audio_path_to_url(seg.audio_file_path),
                    audio_stream_url=(
                        f"/api/v1/episodes/{episode_id}/segments/{seg.segment_id}/audio"
                        if seg.audio_file_path
                        else None
                    ),
                    duration_seconds=seg.audio_duration_seconds,
                    start_time_seconds=content_start_time,
                    status=seg.status,
                    llm_config_id=seg.llm_config_id,
                    llm_cost=seg.llm_cost,
                    created_at=seg.created_date,
                    updated_at=seg.created_date,  # Use created_date as fallback
                    casters=casters,
                    topic_info=topic_info,
                    news_articles=segment_news_articles,
                )
            )

            # Update cumulative values for next segment
            cumulative_delay += delay_seconds
            if seg.audio_duration_seconds:
                cumulative_duration += seg.audio_duration_seconds

        return enhanced_segments

    async def _get_segment_delay_configs(self) -> dict[str, int]:
        """
        Fetch segment delay configs from podforger_config table.

        Returns:
            Dictionary mapping segment types to delay in milliseconds.
            Missing configs default to 0.
        """
        # Mapping of segment types to their delay config keys
        delay_config_map = {
            "intro": "intro_delay",
            "news": "news_delay",
            "main_transition": "main_trans_delay",
            "topic": "topics_delay",
            "quick_transition": "quick_trans_delay",
            "outro": "outro_delay",
        }

        delays = {}
        for segment_type, config_key in delay_config_map.items():
            delay_ms = await get_config_value(self.session, "tts", config_key, default=0)
            delays[segment_type] = int(delay_ms) if delay_ms else 0

        return delays

    async def _get_topic_info(self, topic_id: int) -> "TopicInfoResponse | None":
        """
        Get topic information with research references.

        F093: Fetches topic details and associated search results with
        relevance filtering.

        Args:
            topic_id: Topic ID to fetch

        Returns:
            TopicInfoResponse or None if topic not found
        """
        from app.models.topic import Topic
        from app.schemas.episode import TopicInfoResponse

        # Get topic
        result = await self.session.execute(select(Topic).where(Topic.topic_id == topic_id))
        topic = result.scalar_one_or_none()

        if not topic:
            return None

        # Get references with relevance filtering
        min_relevance = await get_config_value(
            self.session, "research", "research_min_relevance", default=75
        )

        references = await self._get_topic_references(topic_id, min_relevance)

        return TopicInfoResponse(
            topic_id=topic.topic_id,
            title=topic.topic_title,
            description=topic.topic_description,
            references=references,
        )

    async def _get_topic_references(
        self, topic_id: int, min_relevance: int
    ) -> list["TopicReferenceResponse"]:
        """
        Get filtered topic search results above relevance threshold.

        F093: Queries topic_search_results table and filters by relevance_score.
        Extracts summary from JSON result_summary field.

        Args:
            topic_id: Topic ID
            min_relevance: Minimum relevance score (0-100)

        Returns:
            List of TopicReferenceResponse
        """
        import json

        from app.core.utils import extract_domain_from_url
        from app.models.llm_extended import TopicSearchResult
        from app.schemas.episode import TopicReferenceResponse

        # Query search results above min_relevance
        result = await self.session.execute(
            select(TopicSearchResult)
            .where(
                TopicSearchResult.topic_id == topic_id,
                TopicSearchResult.relevance_score >= min_relevance,
            )
            .order_by(TopicSearchResult.relevance_score.desc())
        )
        search_results = result.scalars().all()

        references = []
        for sr in search_results:
            # Extract summary from JSON result_summary field
            # Format is: {"summary": "Summary text..."} or may contain error
            summary = None
            if sr.result_summary:
                try:
                    summary_data = json.loads(sr.result_summary)
                    if isinstance(summary_data, dict):
                        summary = summary_data.get("summary")
                except (json.JSONDecodeError, TypeError):
                    # If parsing fails, use result_snippet as fallback
                    summary = sr.result_snippet

            references.append(
                TopicReferenceResponse(
                    result_id=sr.result_id,
                    title=sr.result_title,
                    url=sr.result_url,
                    domain=extract_domain_from_url(sr.result_url),
                    summary=summary,
                    fetched_date=sr.fetched_date,
                    relevance_score=sr.relevance_score,
                )
            )

        return references

    async def _get_news_articles(self, episode_id: int) -> list["NewsArticleResponse"]:
        """
        Get news articles associated with an episode.

        F093: Queries episode_articles junction table and joins with rss_articles.
        Orders by assigned_date and assigns sequential article_order.
        Includes author and summary for display in popover.

        Args:
            episode_id: Episode ID

        Returns:
            List of NewsArticleResponse with sequential article_order
        """
        from app.core.utils import extract_domain_from_url
        from app.models.rss import RSSArticle
        from app.models.topic import EpisodeArticle
        from app.schemas.episode import NewsArticleResponse

        # Query episode articles joined with RSS articles
        result = await self.session.execute(
            select(RSSArticle)
            .join(EpisodeArticle, RSSArticle.article_id == EpisodeArticle.article_id)
            .where(EpisodeArticle.episode_id == episode_id)
            .order_by(EpisodeArticle.assigned_date)
        )
        articles = result.all()

        news_articles = []
        for idx, (article,) in enumerate(articles, start=1):
            news_articles.append(
                NewsArticleResponse(
                    article_id=article.article_id,
                    title=article.title,
                    url=article.url,
                    domain=extract_domain_from_url(article.url),
                    author=article.author,
                    summary=article.summary,
                    published_date=article.published_date,
                    article_order=idx,
                )
            )

        return news_articles

    async def _get_casters_for_segment(self, caster_ids: list[int]) -> list["SegmentCasterInfo"]:
        """
        Get caster information for segment participating casters.

        F093: Fetches caster details from casters table for display in segment.

        Args:
            caster_ids: List of caster IDs participating in segment

        Returns:
            List of SegmentCasterInfo
        """
        from app.models.caster import Caster
        from app.schemas.episode import SegmentCasterInfo

        if not caster_ids:
            return []

        result = await self.session.execute(select(Caster).where(Caster.caster_id.in_(caster_ids)))
        casters = result.scalars().all()

        return [
            SegmentCasterInfo(
                caster_id=c.caster_id,
                caster_name=c.caster_name,
                caster_bio=c.caster_bio,
                role=c.role or "guest",
                personality_traits=c.personality_traits,
                expertise_areas=c.expertise_areas,  # Already a list (ARRAY in DB)
                avatar_url=f"/api/v1/casters/{c.caster_id}/avatar" if c.has_profile_pic else None,
            )
            for c in casters
        ]

    # =========================================================================
    # F101: Episode-Driven Podcast Visibility
    # =========================================================================

    async def publish_episode_with_podcast_check(
        self,
        episode_id: int,
        user_id: int,
        make_podcast_public: bool = False,
    ) -> "EpisodePublishResult":
        """
        Publish an episode with automatic podcast visibility management.

        F101: Episode-Driven Podcast Visibility

        Behavior:
        1. If podcast is already public → publish episode normally
        2. If podcast is private AND make_podcast_public=True → set both to public
        3. If podcast is private AND make_podcast_public=False → return requires_podcast_public=True

        Args:
            episode_id: Episode ID to publish
            user_id: User ID making the request (must be podcast owner)
            make_podcast_public: If True, also make the podcast public

        Returns:
            EpisodePublishResult with success flag and visibility state

        Raises:
            ValueError: If episode not found
            PermissionError: If user is not podcast owner
        """
        from sqlalchemy.orm import selectinload

        logger.info(
            "publish_episode_with_podcast_check",
            episode_id=episode_id,
            user_id=user_id,
            make_podcast_public=make_podcast_public,
        )

        # Fetch episode with podcast eager loaded
        result = await self.session.execute(
            select(Episode)
            .options(selectinload(Episode.podcast))
            .where(Episode.episode_id == episode_id)
        )
        episode = result.scalar_one_or_none()

        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        # Validate ownership
        if episode.podcast.user_id != user_id:
            raise PermissionError("Only the podcast owner can publish episodes")

        # Validate episode is completed
        if episode.status != "completed":
            raise ValueError("Only completed episodes can be published")

        # If already public, return success
        if episode.is_public:
            logger.info(
                "episode_already_published",
                episode_id=episode_id,
            )
            return EpisodePublishResult(
                success=True,
                requires_podcast_public=False,
                podcast_visibility_changed=False,
                podcast_is_public=episode.podcast.is_public,
                episode=episode,
                message="Episode is already published",
            )

        # Check podcast visibility
        podcast_changed = False
        if not episode.podcast.is_public:
            if not make_podcast_public:
                # Podcast is private and user hasn't confirmed
                logger.info(
                    "publish_requires_podcast_public",
                    episode_id=episode_id,
                    podcast_id=episode.podcast_id,
                )
                return EpisodePublishResult(
                    success=False,
                    requires_podcast_public=True,
                    podcast_visibility_changed=False,
                    podcast_is_public=False,
                    episode=None,
                    message="Podcast is private. Confirm to make it public.",
                )

            # Make podcast public
            episode.podcast.is_public = True
            podcast_changed = True
            logger.info(
                "podcast_made_public",
                podcast_id=episode.podcast_id,
            )

        # Publish episode
        episode.is_public = True
        episode.public_published_date = datetime.now(UTC)

        # Store podcast is_public value before commit/refresh to avoid lazy load issues
        final_podcast_is_public = episode.podcast.is_public

        await self.session.commit()
        await self.session.refresh(episode)

        message = "Episode published successfully"
        if podcast_changed:
            message = "Episode and podcast published successfully"

        logger.info(
            "episode_published",
            episode_id=episode_id,
            podcast_visibility_changed=podcast_changed,
            podcast_is_public=final_podcast_is_public,
        )

        return EpisodePublishResult(
            success=True,
            requires_podcast_public=False,
            podcast_visibility_changed=podcast_changed,
            podcast_is_public=final_podcast_is_public,
            episode=episode,
            message=message,
        )

    async def unpublish_episode_with_podcast_check(
        self,
        episode_id: int,
        user_id: int,
        is_admin: bool = False,
    ) -> "EpisodePublishResult":
        """
        Unpublish an episode with automatic podcast visibility management.

        F101: Episode-Driven Podcast Visibility

        Behavior:
        1. Unpublish the episode
        2. Count remaining public episodes for this podcast
        3. If count = 0 → set podcast.is_public = False
        4. Return podcast_visibility_changed flag

        Args:
            episode_id: Episode ID to unpublish
            user_id: User ID making the request
            is_admin: If True, allows admin to unpublish any episode

        Returns:
            EpisodePublishResult with success flag and visibility state

        Raises:
            ValueError: If episode not found
            PermissionError: If user is not podcast owner and not admin
        """
        from sqlalchemy.orm import selectinload

        logger.info(
            "unpublish_episode_with_podcast_check",
            episode_id=episode_id,
            user_id=user_id,
            is_admin=is_admin,
        )

        # Fetch episode with podcast eager loaded
        result = await self.session.execute(
            select(Episode)
            .options(selectinload(Episode.podcast))
            .where(Episode.episode_id == episode_id)
        )
        episode = result.scalar_one_or_none()

        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        # Validate ownership or admin
        if episode.podcast.user_id != user_id and not is_admin:
            raise PermissionError("Only the podcast owner or admin can unpublish episodes")

        # If already private, return success
        if not episode.is_public:
            logger.info(
                "episode_already_unpublished",
                episode_id=episode_id,
            )
            return EpisodePublishResult(
                success=True,
                requires_podcast_public=False,
                podcast_visibility_changed=False,
                podcast_is_public=episode.podcast.is_public,
                episode=episode,
                message="Episode is already private",
            )

        # Unpublish episode
        episode.is_public = False
        episode.public_published_date = None

        # Count remaining public episodes (excluding this one)
        remaining_count_result = await self.session.execute(
            select(func.count(Episode.episode_id)).where(
                Episode.podcast_id == episode.podcast_id,
                Episode.is_public == True,  # noqa: E712
                Episode.episode_id != episode_id,
            )
        )
        remaining_public = remaining_count_result.scalar() or 0

        # If no remaining public episodes and podcast is public, make it private
        podcast_changed = False
        if remaining_public == 0 and episode.podcast.is_public:
            episode.podcast.is_public = False
            podcast_changed = True
            logger.info(
                "podcast_made_private",
                podcast_id=episode.podcast_id,
                reason="no_remaining_public_episodes",
            )

        # Store podcast is_public value before commit/refresh to avoid lazy load issues
        final_podcast_is_public = episode.podcast.is_public

        await self.session.commit()
        await self.session.refresh(episode)

        message = "Episode unpublished successfully"
        if podcast_changed:
            message = "Episode unpublished. Podcast is now private (no public episodes remaining)."

        logger.info(
            "episode_unpublished",
            episode_id=episode_id,
            remaining_public_episodes=remaining_public,
            podcast_visibility_changed=podcast_changed,
            podcast_is_public=final_podcast_is_public,
        )

        return EpisodePublishResult(
            success=True,
            requires_podcast_public=False,
            podcast_visibility_changed=podcast_changed,
            podcast_is_public=final_podcast_is_public,
            episode=episode,
            message=message,
        )


# F101: Result dataclass for publish/unpublish operations
@dataclass
class EpisodePublishResult:
    """Result of episode publish/unpublish operation (F101)."""

    success: bool
    requires_podcast_public: bool = False
    podcast_visibility_changed: bool = False
    podcast_is_public: bool = False
    episode: Episode | None = None
    message: str = ""
