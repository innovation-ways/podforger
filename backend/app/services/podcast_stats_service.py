"""
PodcastStatsService for F083: Public Library Subscriptions.

Handles podcast statistics retrieval for owners including
subscriber counts, play counts, and growth metrics.
"""

from datetime import UTC, datetime, timedelta
from typing import Any, cast

import structlog
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user_podcast_subscription import UserPodcastSubscription

logger = structlog.get_logger(__name__)


class PodcastStatsService:
    """Service for retrieving podcast statistics (owner-only)."""

    def __init__(self, db: AsyncSession):
        """Initialize the service with a database session."""
        self.db = db

    async def get_podcast_stats(self, podcast_id: int, user_id: int) -> dict[str, Any]:
        """
        Get statistics for a podcast.

        Owner-only endpoint that returns subscriber count, play counts,
        and episode statistics.

        Args:
            podcast_id: ID of the podcast
            user_id: ID of the requesting user (must be owner)

        Returns:
            Dict with podcast statistics

        Raises:
            ValueError: If podcast not found or user is not owner
        """
        logger.info("get_podcast_stats", podcast_id=podcast_id, user_id=user_id)

        # Get podcast and verify ownership
        podcast = await self._get_podcast_with_owner_check(podcast_id, user_id)

        # Get episode count
        episode_count_query = (
            select(func.count())
            .select_from(Episode)
            .where(
                and_(
                    Episode.podcast_id == podcast_id,
                    Episode.status == "completed",
                    Episode.is_active,
                )
            )
        )
        episode_count_result = await self.db.execute(episode_count_query)
        episode_count = episode_count_result.scalar_one()

        # Calculate average plays per episode
        average_plays = podcast.total_play_count / episode_count if episode_count > 0 else 0.0

        return {
            "podcast_id": podcast_id,
            "subscriber_count": podcast.subscriber_count,
            "total_play_count": podcast.total_play_count,
            "episode_count": episode_count,
            "average_plays_per_episode": round(average_plays, 2),
        }

    async def get_my_public_podcasts_stats(self, user_id: int) -> dict[str, Any]:
        """
        Get statistics for all public podcasts owned by user.

        Pro tier feature that shows aggregate stats across all
        user's public podcasts.

        Args:
            user_id: ID of the user

        Returns:
            Dict with items (podcast stats), total_subscribers, total_plays
        """
        logger.info("get_my_public_podcasts_stats", user_id=user_id)

        # Get all public podcasts owned by user (exclude deleted)
        query = (
            select(Podcast)
            .where(
                and_(
                    Podcast.user_id == user_id,
                    Podcast.is_public,
                    Podcast.is_active,
                    Podcast.status != "deleted",
                )
            )
            .order_by(Podcast.subscriber_count.desc())
        )
        result = await self.db.execute(query)
        podcasts = result.scalars().all()

        items = []
        total_subscribers = 0
        total_plays = 0

        for podcast in podcasts:
            # Get episode count for each podcast (only public episodes)
            episode_count_query = (
                select(func.count())
                .select_from(Episode)
                .where(
                    and_(
                        Episode.podcast_id == podcast.podcast_id,
                        Episode.status == "completed",
                        Episode.is_active,
                        Episode.is_public,
                    )
                )
            )
            episode_count_result = await self.db.execute(episode_count_query)
            episode_count = episode_count_result.scalar_one()

            items.append(
                {
                    "podcast_id": podcast.podcast_id,
                    "title": podcast.title,
                    "subscriber_count": podcast.subscriber_count,
                    "total_play_count": podcast.total_play_count,
                    "episode_count": episode_count,
                }
            )

            total_subscribers += podcast.subscriber_count
            total_plays += podcast.total_play_count

        return {
            "items": items,
            "total_subscribers": total_subscribers,
            "total_plays": total_plays,
        }

    async def get_episode_stats(self, podcast_id: int, user_id: int) -> dict[str, Any]:
        """
        Get play statistics for all episodes in a podcast.

        Args:
            podcast_id: ID of the podcast
            user_id: ID of the requesting user (must be owner)

        Returns:
            Dict with episodes list and their play counts

        Raises:
            ValueError: If podcast not found or user is not owner
        """
        logger.info("get_episode_stats", podcast_id=podcast_id, user_id=user_id)

        # Verify ownership
        await self._get_podcast_with_owner_check(podcast_id, user_id)

        # Get episodes with play counts
        query = (
            select(Episode)
            .where(
                and_(
                    Episode.podcast_id == podcast_id,
                    Episode.status == "completed",
                    Episode.is_active,
                )
            )
            .order_by(Episode.episode_number.desc())
        )
        result = await self.db.execute(query)
        episodes = result.scalars().all()

        episode_stats = []
        for episode in episodes:
            episode_stats.append(
                {
                    "episode_id": episode.episode_id,
                    "episode_number": episode.episode_number,
                    "title": episode.title,
                    "play_count": episode.play_count,
                    "public_published_date": episode.public_published_date,
                    "audio_duration_seconds": episode.audio_duration_seconds,
                }
            )

        return {
            "podcast_id": podcast_id,
            "episodes": episode_stats,
        }

    async def get_subscriber_growth(
        self, podcast_id: int, user_id: int, days: int = 30
    ) -> dict[str, Any]:
        """
        Get subscriber growth data over time.

        Args:
            podcast_id: ID of the podcast
            user_id: ID of the requesting user (must be owner)
            days: Number of days to look back (default 30)

        Returns:
            Dict with growth data points

        Raises:
            ValueError: If podcast not found or user is not owner
        """
        logger.info(
            "get_subscriber_growth",
            podcast_id=podcast_id,
            user_id=user_id,
            days=days,
        )

        # Verify ownership
        await self._get_podcast_with_owner_check(podcast_id, user_id)

        # Calculate date range
        end_date = datetime.now(UTC)
        start_date = end_date - timedelta(days=days)

        # Get daily subscription counts
        # Group by date and count new subscriptions
        query = (
            select(
                func.date(UserPodcastSubscription.subscribed_at).label("date"),
                func.count().label("count"),
            )
            .where(
                and_(
                    UserPodcastSubscription.podcast_id == podcast_id,
                    UserPodcastSubscription.subscribed_at >= start_date,
                    UserPodcastSubscription.subscribed_at <= end_date,
                )
            )
            .group_by(func.date(UserPodcastSubscription.subscribed_at))
            .order_by(func.date(UserPodcastSubscription.subscribed_at))
        )
        result = await self.db.execute(query)
        growth_data = result.all()

        data = []
        for row in growth_data:
            data.append(
                {
                    "date": row.date.isoformat()
                    if hasattr(row.date, "isoformat")
                    else str(row.date),
                    "new_subscribers": row.count,
                }
            )

        return {
            "podcast_id": podcast_id,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "days": days,
            "data": data,
        }

    async def get_top_episodes(
        self, podcast_id: int, user_id: int, limit: int = 10
    ) -> dict[str, Any]:
        """
        Get top episodes by play count.

        Args:
            podcast_id: ID of the podcast
            user_id: ID of the requesting user (must be owner)
            limit: Number of episodes to return (default 10)

        Returns:
            Dict with top episodes list

        Raises:
            ValueError: If podcast not found or user is not owner
        """
        logger.info(
            "get_top_episodes",
            podcast_id=podcast_id,
            user_id=user_id,
            limit=limit,
        )

        # Verify ownership
        await self._get_podcast_with_owner_check(podcast_id, user_id)

        # Get top episodes by play count
        query = (
            select(Episode)
            .where(
                and_(
                    Episode.podcast_id == podcast_id,
                    Episode.status == "completed",
                    Episode.is_active,
                )
            )
            .order_by(Episode.play_count.desc())
            .limit(limit)
        )
        result = await self.db.execute(query)
        episodes = result.scalars().all()

        top_episodes = []
        for episode in episodes:
            top_episodes.append(
                {
                    "episode_id": episode.episode_id,
                    "episode_number": episode.episode_number,
                    "title": episode.title,
                    "play_count": episode.play_count,
                    "public_published_date": episode.public_published_date,
                }
            )

        return {
            "podcast_id": podcast_id,
            "episodes": top_episodes,
        }

    # Private helper methods

    async def _get_podcast_with_owner_check(self, podcast_id: int, user_id: int) -> Podcast:
        """
        Get a podcast and verify the user is the owner.

        Args:
            podcast_id: ID of the podcast
            user_id: ID of the user to verify

        Returns:
            Podcast object

        Raises:
            ValueError: If podcast not found or user is not owner
        """
        query = select(Podcast).where(Podcast.podcast_id == podcast_id, Podcast.status != "deleted")
        result = await self.db.execute(query)
        podcast = result.scalar_one_or_none()

        if not podcast:
            raise ValueError("Podcast not found")

        if podcast.user_id != user_id:
            raise ValueError("Access denied: You must be the podcast owner")

        return cast(Podcast, podcast)
