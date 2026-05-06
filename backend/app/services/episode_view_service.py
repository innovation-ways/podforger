"""
EpisodeViewService for F083: Public Library Subscriptions.

Handles episode view and play tracking including playback position
for resume functionality.
"""

from datetime import UTC, datetime
from typing import Any

import structlog
from sqlalchemy import and_, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user_episode_view import UserEpisodeView

logger = structlog.get_logger(__name__)


class EpisodeViewService:
    """Service for managing episode views and plays."""

    def __init__(self, db: AsyncSession):
        """Initialize the service with a database session."""
        self.db = db

    async def record_view(self, user_id: int, episode_id: int) -> UserEpisodeView:
        """
        Record an episode view.

        Creates a new view record or increments existing view count.
        Does NOT increment play counts (use record_play for that).

        Args:
            user_id: ID of the user viewing
            episode_id: ID of the episode being viewed

        Returns:
            UserEpisodeView: The view record

        Raises:
            ValueError: If episode not found
        """
        logger.info("record_view_request", user_id=user_id, episode_id=episode_id)

        # Get episode to find podcast_id
        episode = await self._get_episode(episode_id)
        if not episode:
            raise ValueError("Episode not found")

        # Check for existing view
        existing_view = await self._get_view(user_id, episode_id)

        if existing_view:
            # Increment view count
            existing_view.view_count += 1
            existing_view.last_viewed_at = datetime.now(UTC)
            await self.db.commit()
            await self.db.refresh(existing_view)
            logger.info(
                "view_incremented",
                user_id=user_id,
                episode_id=episode_id,
                view_count=existing_view.view_count,
            )
            return existing_view

        # Create new view record
        now = datetime.now(UTC)
        view = UserEpisodeView(
            user_id=user_id,
            episode_id=episode_id,
            podcast_id=episode.podcast_id,
            first_viewed_at=now,
            last_viewed_at=now,
        )
        self.db.add(view)
        await self.db.commit()
        await self.db.refresh(view)

        logger.info("view_created", user_id=user_id, episode_id=episode_id)
        return view

    async def record_play(self, user_id: int, episode_id: int) -> UserEpisodeView:
        """
        Record an episode play.

        Creates or updates view record AND atomically increments
        play counts on episode and podcast.

        Args:
            user_id: ID of the user playing
            episode_id: ID of the episode being played

        Returns:
            UserEpisodeView: The view record

        Raises:
            ValueError: If episode not found
        """
        logger.info("record_play_request", user_id=user_id, episode_id=episode_id)

        # Get episode to find podcast_id
        episode = await self._get_episode(episode_id)
        if not episode:
            raise ValueError("Episode not found")

        # Record the view
        view = await self.record_view(user_id, episode_id)

        # Atomically increment play counts
        await self._atomic_increment_play_counts(episode_id, episode.podcast_id)

        await self.db.commit()

        logger.info(
            "play_recorded",
            user_id=user_id,
            episode_id=episode_id,
            podcast_id=episode.podcast_id,
        )
        return view

    async def update_playback_position(
        self, user_id: int, episode_id: int, position_seconds: int
    ) -> bool:
        """
        Update playback position for an episode.

        Args:
            user_id: ID of the user
            episode_id: ID of the episode
            position_seconds: Current playback position in seconds

        Returns:
            bool: True if updated, False if no view record exists
        """
        view = await self._get_view(user_id, episode_id)

        if not view:
            logger.info(
                "update_position_no_view",
                user_id=user_id,
                episode_id=episode_id,
            )
            return False

        view.playback_position_seconds = position_seconds
        view.last_viewed_at = datetime.now(UTC)
        await self.db.commit()

        logger.info(
            "playback_position_updated",
            user_id=user_id,
            episode_id=episode_id,
            position_seconds=position_seconds,
        )
        return True

    async def mark_completed(self, user_id: int, episode_id: int) -> bool:
        """
        Mark an episode as completed.

        Args:
            user_id: ID of the user
            episode_id: ID of the episode

        Returns:
            bool: True if marked, False if no view record exists
        """
        view = await self._get_view(user_id, episode_id)

        if not view:
            return False

        view.completed = True
        view.last_viewed_at = datetime.now(UTC)
        await self.db.commit()

        logger.info(
            "episode_marked_completed",
            user_id=user_id,
            episode_id=episode_id,
        )
        return True

    async def get_view_history(
        self, user_id: int, page: int = 1, per_page: int = 20
    ) -> dict[str, Any]:
        """
        Get user's episode view history.

        Args:
            user_id: ID of the user
            page: Page number (1-based)
            per_page: Items per page

        Returns:
            Dict with items, total, page, per_page, pages
        """
        # Count total views
        count_query = (
            select(func.count())
            .select_from(UserEpisodeView)
            .where(UserEpisodeView.user_id == user_id)
        )
        count_result = await self.db.execute(count_query)
        total = count_result.scalar_one()

        # Fetch views with episode and podcast info
        offset = (page - 1) * per_page
        items_query = (
            select(UserEpisodeView)
            .where(UserEpisodeView.user_id == user_id)
            .options(
                selectinload(UserEpisodeView.episode),
                selectinload(UserEpisodeView.podcast),
            )
            .order_by(UserEpisodeView.last_viewed_at.desc())
            .offset(offset)
            .limit(per_page)
        )
        items_result = await self.db.execute(items_query)
        views = items_result.unique().scalars().all()

        pages = (total + per_page - 1) // per_page if total > 0 else 0

        items = []
        for view in views:
            items.append(
                {
                    "view_id": view.view_id,
                    "episode_id": view.episode_id,
                    "podcast_id": view.podcast_id,
                    "episode_title": view.episode.title if view.episode else None,
                    "episode_number": view.episode.episode_number if view.episode else None,
                    "podcast_title": view.podcast.title if view.podcast else None,
                    "first_viewed_at": view.first_viewed_at,
                    "last_viewed_at": view.last_viewed_at,
                    "view_count": view.view_count,
                    "playback_position_seconds": view.playback_position_seconds,
                    "completed": view.completed,
                }
            )

        return {
            "items": items,
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": pages,
        }

    async def get_view_for_episode(self, user_id: int, episode_id: int) -> UserEpisodeView | None:
        """
        Get view record for a specific episode.

        Args:
            user_id: ID of the user
            episode_id: ID of the episode

        Returns:
            UserEpisodeView or None if not found
        """
        return await self._get_view(user_id, episode_id)

    async def get_continue_watching(self, user_id: int, limit: int = 10) -> list[dict[str, Any]]:
        """
        Get episodes the user has started but not completed.

        Args:
            user_id: ID of the user
            limit: Maximum number of episodes to return

        Returns:
            List of in-progress episode dicts
        """
        query = (
            select(UserEpisodeView)
            .where(
                and_(
                    UserEpisodeView.user_id == user_id,
                    UserEpisodeView.completed == False,  # noqa: E712 - SQLAlchemy requires == for boolean comparison
                    UserEpisodeView.playback_position_seconds.isnot(None),
                    UserEpisodeView.playback_position_seconds > 0,
                )
            )
            .options(
                selectinload(UserEpisodeView.episode),
                selectinload(UserEpisodeView.podcast),
            )
            .order_by(UserEpisodeView.last_viewed_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(query)
        views = result.unique().scalars().all()

        items = []
        for view in views:
            if (
                view.episode
                and view.episode.audio_duration_seconds
                and view.playback_position_seconds is not None
            ):
                progress = (
                    view.playback_position_seconds / view.episode.audio_duration_seconds
                ) * 100
            else:
                progress = 0

            items.append(
                {
                    "episode_id": view.episode_id,
                    "podcast_id": view.podcast_id,
                    "episode_title": view.episode.title if view.episode else None,
                    "episode_number": view.episode.episode_number if view.episode else None,
                    "podcast_title": view.podcast.title if view.podcast else None,
                    "podcast_cover_url": f"/api/v1/podcasts/{view.podcast_id}/cover"
                    if view.podcast and view.podcast.cover_image
                    else None,
                    "playback_position_seconds": view.playback_position_seconds,
                    "audio_duration_seconds": view.episode.audio_duration_seconds
                    if view.episode
                    else None,
                    "progress_percent": round(progress, 1),
                    "last_viewed_at": view.last_viewed_at,
                }
            )

        return items

    # Private helper methods

    async def _get_episode(self, episode_id: int) -> Episode | None:
        """Get an episode by ID."""
        query = select(Episode).where(Episode.episode_id == episode_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def _get_view(self, user_id: int, episode_id: int) -> UserEpisodeView | None:
        """Get a view record by user and episode ID."""
        query = select(UserEpisodeView).where(
            and_(
                UserEpisodeView.user_id == user_id,
                UserEpisodeView.episode_id == episode_id,
            )
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def _atomic_increment_play_counts(self, episode_id: int, podcast_id: int) -> None:
        """Atomically increment play counts on episode and podcast."""
        # Increment episode play count
        episode_stmt = (
            update(Episode)
            .where(Episode.episode_id == episode_id)
            .values(play_count=Episode.play_count + 1)
        )
        await self.db.execute(episode_stmt)

        # Increment podcast total play count
        podcast_stmt = (
            update(Podcast)
            .where(Podcast.podcast_id == podcast_id)
            .values(total_play_count=Podcast.total_play_count + 1)
        )
        await self.db.execute(podcast_stmt)
