"""
PodcastSubscriptionService for F083: Public Library Subscriptions.

Handles user subscriptions to public podcasts including subscribe, unsubscribe,
subscription feed, and notification management.
"""

from datetime import datetime, timezone
from typing import Any

import structlog
from sqlalchemy import and_, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user_episode_view import UserEpisodeView
from app.models.user_podcast_subscription import UserPodcastSubscription

logger = structlog.get_logger(__name__)


class PodcastSubscriptionService:
    """Service for managing podcast subscriptions."""

    def __init__(self, db: AsyncSession):
        """Initialize the service with a database session."""
        self.db = db

    async def subscribe(
        self, user_id: int, podcast_id: int
    ) -> UserPodcastSubscription:
        """
        Subscribe a user to a public podcast.

        Args:
            user_id: ID of the user subscribing
            podcast_id: ID of the podcast to subscribe to

        Returns:
            UserPodcastSubscription: The subscription record

        Raises:
            ValueError: If podcast not found, not public, or user owns it
        """
        logger.info("subscribe_request", user_id=user_id, podcast_id=podcast_id)

        # Check podcast exists and is public
        podcast = await self._get_podcast(podcast_id)
        if not podcast:
            raise ValueError("Podcast not found")
        if not podcast.is_public:
            raise ValueError("Cannot subscribe to private podcast")
        if podcast.user_id == user_id:
            raise ValueError("Cannot subscribe to your own podcast")

        # Check for existing subscription
        existing = await self._get_subscription(user_id, podcast_id)

        if existing:
            if existing.is_active:
                logger.info("subscription_already_active", user_id=user_id, podcast_id=podcast_id)
                return existing
            else:
                # Reactivate inactive subscription
                existing.is_active = True
                existing.subscribed_at = datetime.now(timezone.utc)
                await self._atomic_increment_subscriber_count(podcast_id)
                await self.db.commit()
                await self.db.refresh(existing)
                logger.info("subscription_reactivated", user_id=user_id, podcast_id=podcast_id)
                return existing

        # Create new subscription
        subscription = UserPodcastSubscription(
            user_id=user_id,
            podcast_id=podcast_id,
        )
        self.db.add(subscription)

        # Atomically increment subscriber count
        await self._atomic_increment_subscriber_count(podcast_id)

        await self.db.commit()
        await self.db.refresh(subscription)

        logger.info("subscription_created", user_id=user_id, podcast_id=podcast_id)
        return subscription

    async def unsubscribe(self, user_id: int, podcast_id: int) -> bool:
        """
        Unsubscribe a user from a podcast.

        Args:
            user_id: ID of the user unsubscribing
            podcast_id: ID of the podcast to unsubscribe from

        Returns:
            bool: True if unsubscribed, False if no subscription found
        """
        logger.info("unsubscribe_request", user_id=user_id, podcast_id=podcast_id)

        subscription = await self._get_subscription(user_id, podcast_id)

        if not subscription:
            logger.info("subscription_not_found", user_id=user_id, podcast_id=podcast_id)
            return False

        if not subscription.is_active:
            logger.info("subscription_already_inactive", user_id=user_id, podcast_id=podcast_id)
            return True

        subscription.is_active = False

        # Atomically decrement subscriber count
        await self._atomic_decrement_subscriber_count(podcast_id)

        await self.db.commit()

        logger.info("subscription_deactivated", user_id=user_id, podcast_id=podcast_id)
        return True

    async def get_subscription(
        self, user_id: int, podcast_id: int
    ) -> UserPodcastSubscription | None:
        """
        Get a subscription by user and podcast ID.

        Args:
            user_id: ID of the user
            podcast_id: ID of the podcast

        Returns:
            UserPodcastSubscription if found, None otherwise
        """
        return await self._get_subscription(user_id, podcast_id)

    async def is_subscribed(self, user_id: int, podcast_id: int) -> bool:
        """
        Check if a user is subscribed to a podcast.

        Args:
            user_id: ID of the user
            podcast_id: ID of the podcast

        Returns:
            bool: True if subscribed and active
        """
        subscription = await self._get_subscription(user_id, podcast_id)
        return subscription is not None and subscription.is_active

    async def get_subscriptions(
        self, user_id: int, page: int = 1, per_page: int = 20
    ) -> dict[str, Any]:
        """
        Get paginated list of user's subscriptions.

        Args:
            user_id: ID of the user
            page: Page number (1-based)
            per_page: Items per page

        Returns:
            Dict with items, total, page, per_page, pages
        """
        # Count total subscriptions
        count_query = (
            select(func.count())
            .select_from(UserPodcastSubscription)
            .where(
                and_(
                    UserPodcastSubscription.user_id == user_id,
                    UserPodcastSubscription.is_active == True,
                )
            )
        )
        count_result = await self.db.execute(count_query)
        total = count_result.scalar_one()

        # Fetch subscriptions with podcast info
        offset = (page - 1) * per_page
        items_query = (
            select(UserPodcastSubscription)
            .where(
                and_(
                    UserPodcastSubscription.user_id == user_id,
                    UserPodcastSubscription.is_active == True,
                )
            )
            .options(selectinload(UserPodcastSubscription.podcast))
            .order_by(UserPodcastSubscription.subscribed_at.desc())
            .offset(offset)
            .limit(per_page)
        )
        items_result = await self.db.execute(items_query)
        subscriptions = items_result.unique().scalars().all()

        pages = (total + per_page - 1) // per_page if total > 0 else 0

        items = []
        for sub in subscriptions:
            # Get episode count for each podcast
            episode_count_query = (
                select(func.count())
                .select_from(Episode)
                .where(
                    and_(
                        Episode.podcast_id == sub.podcast_id,
                        Episode.status == "completed",
                        Episode.is_public == True,
                    )
                )
            )
            episode_count_result = await self.db.execute(episode_count_query)
            episode_count = episode_count_result.scalar_one()

            # Get latest episode date
            latest_query = (
                select(Episode.published_at)
                .where(
                    and_(
                        Episode.podcast_id == sub.podcast_id,
                        Episode.status == "completed",
                        Episode.is_public == True,
                    )
                )
                .order_by(Episode.published_at.desc())
                .limit(1)
            )
            latest_result = await self.db.execute(latest_query)
            latest_episode_date = latest_result.scalar_one_or_none()

            items.append({
                "subscription_id": sub.subscription_id,
                "podcast_id": sub.podcast_id,
                "title": sub.podcast.title,
                "description": sub.podcast.description,
                "cover_image_url": f"/api/v1/podcasts/{sub.podcast_id}/cover" if sub.podcast.cover_image else None,
                "subscriber_count": sub.podcast.subscriber_count,
                "episode_count": episode_count,
                "latest_episode_date": latest_episode_date,
                "subscribed_at": sub.subscribed_at,
                "is_active": sub.is_active,
                "notification_enabled": sub.notification_enabled,
            })

        return {
            "items": items,
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": pages,
        }

    async def get_subscription_feed(
        self, user_id: int, page: int = 1, per_page: int = 20
    ) -> dict[str, Any]:
        """
        Get subscription feed - recent episodes from subscribed podcasts.

        Args:
            user_id: ID of the user
            page: Page number (1-based)
            per_page: Items per page

        Returns:
            Dict with items, total, page, per_page, pages, has_new_episodes
        """
        # Get subscribed podcast IDs
        subscribed_podcasts_query = (
            select(UserPodcastSubscription.podcast_id, UserPodcastSubscription.last_viewed_at)
            .where(
                and_(
                    UserPodcastSubscription.user_id == user_id,
                    UserPodcastSubscription.is_active == True,
                )
            )
        )
        subscribed_result = await self.db.execute(subscribed_podcasts_query)
        subscriptions = subscribed_result.all()

        if not subscriptions:
            return {
                "items": [],
                "total": 0,
                "page": page,
                "per_page": per_page,
                "pages": 0,
                "has_new_episodes": False,
            }

        podcast_ids = [s.podcast_id for s in subscriptions]
        last_viewed_map = {s.podcast_id: s.last_viewed_at for s in subscriptions}

        # Count total episodes
        count_query = (
            select(func.count())
            .select_from(Episode)
            .where(
                and_(
                    Episode.podcast_id.in_(podcast_ids),
                    Episode.status == "completed",
                    Episode.is_public == True,
                    Episode.is_active == True,
                )
            )
        )
        count_result = await self.db.execute(count_query)
        total = count_result.scalar_one()

        # Fetch episodes
        offset = (page - 1) * per_page
        items_query = (
            select(Episode)
            .where(
                and_(
                    Episode.podcast_id.in_(podcast_ids),
                    Episode.status == "completed",
                    Episode.is_public == True,
                    Episode.is_active == True,
                )
            )
            .options(selectinload(Episode.podcast))
            .order_by(Episode.published_at.desc())
            .offset(offset)
            .limit(per_page)
        )
        items_result = await self.db.execute(items_query)
        episodes = items_result.unique().scalars().all()

        pages = (total + per_page - 1) // per_page if total > 0 else 0

        # Check for new episodes
        has_new_episodes = False
        for episode in episodes:
            last_viewed = last_viewed_map.get(episode.podcast_id)
            if last_viewed is None or (episode.published_at and episode.published_at > last_viewed):
                has_new_episodes = True
                break

        items = []
        for episode in episodes:
            items.append({
                "episode_id": episode.episode_id,
                "podcast_id": episode.podcast_id,
                "podcast_title": episode.podcast.title,
                "podcast_cover_url": f"/api/v1/podcasts/{episode.podcast_id}/cover" if episode.podcast.cover_image else None,
                "episode_number": episode.episode_number,
                "title": episode.title,
                "description": episode.description,
                "audio_duration_seconds": episode.audio_duration_seconds,
                "published_at": episode.published_at,
                "play_count": episode.play_count,
            })

        return {
            "items": items,
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": pages,
            "has_new_episodes": has_new_episodes,
        }

    async def update_notification_settings(
        self, user_id: int, podcast_id: int, enabled: bool
    ) -> bool:
        """
        Update notification settings for a subscription.

        Args:
            user_id: ID of the user
            podcast_id: ID of the podcast
            enabled: Whether notifications should be enabled

        Returns:
            bool: True if updated, False if subscription not found
        """
        subscription = await self._get_subscription(user_id, podcast_id)

        if not subscription or not subscription.is_active:
            return False

        subscription.notification_enabled = enabled
        await self.db.commit()

        logger.info(
            "notification_settings_updated",
            user_id=user_id,
            podcast_id=podcast_id,
            enabled=enabled,
        )
        return True

    async def mark_feed_as_viewed(self, user_id: int) -> None:
        """
        Mark all subscriptions as viewed (updates last_viewed_at).

        Args:
            user_id: ID of the user
        """
        stmt = (
            update(UserPodcastSubscription)
            .where(
                and_(
                    UserPodcastSubscription.user_id == user_id,
                    UserPodcastSubscription.is_active == True,
                )
            )
            .values(last_viewed_at=datetime.now(timezone.utc))
        )
        await self.db.execute(stmt)
        await self.db.commit()

    async def get_unread_count(self, user_id: int) -> int:
        """
        Get count of unread episodes from subscribed podcasts.

        An episode is considered "unread" if it was published after the
        subscription's last_viewed_at timestamp.

        Args:
            user_id: ID of the user

        Returns:
            Count of unread episodes
        """
        # Get subscribed podcast IDs with last_viewed_at
        subscribed_query = (
            select(UserPodcastSubscription.podcast_id, UserPodcastSubscription.last_viewed_at)
            .where(
                and_(
                    UserPodcastSubscription.user_id == user_id,
                    UserPodcastSubscription.is_active == True,
                )
            )
        )
        subscribed_result = await self.db.execute(subscribed_query)
        subscriptions = subscribed_result.all()

        if not subscriptions:
            return 0

        last_viewed_map = {s.podcast_id: s.last_viewed_at for s in subscriptions}

        # Count episodes newer than last_viewed_at for each subscription
        # We need to check each subscription's last_viewed_at individually
        total_unread = 0
        for podcast_id, last_viewed_at in last_viewed_map.items():
            conditions = [
                Episode.podcast_id == podcast_id,
                Episode.status == "completed",
                Episode.is_public == True,
                Episode.is_active == True,
            ]
            # If last_viewed_at is None, count all episodes as unread
            if last_viewed_at is not None:
                conditions.append(Episode.published_at > last_viewed_at)

            count_query = (
                select(func.count())
                .select_from(Episode)
                .where(and_(*conditions))
            )
            count_result = await self.db.execute(count_query)
            total_unread += count_result.scalar_one()

        return total_unread

    # Private helper methods

    async def _get_podcast(self, podcast_id: int) -> Podcast | None:
        """Get a podcast by ID (excludes deleted podcasts)."""
        query = select(Podcast).where(
            Podcast.podcast_id == podcast_id,
            Podcast.status != 'deleted'
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def _get_subscription(
        self, user_id: int, podcast_id: int
    ) -> UserPodcastSubscription | None:
        """Get a subscription by user and podcast ID."""
        query = select(UserPodcastSubscription).where(
            and_(
                UserPodcastSubscription.user_id == user_id,
                UserPodcastSubscription.podcast_id == podcast_id,
            )
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def _atomic_increment_subscriber_count(self, podcast_id: int) -> None:
        """Atomically increment subscriber count for a podcast."""
        stmt = (
            update(Podcast)
            .where(Podcast.podcast_id == podcast_id)
            .values(subscriber_count=Podcast.subscriber_count + 1)
        )
        await self.db.execute(stmt)

    async def _atomic_decrement_subscriber_count(self, podcast_id: int) -> None:
        """Atomically decrement subscriber count for a podcast."""
        stmt = (
            update(Podcast)
            .where(Podcast.podcast_id == podcast_id)
            .values(
                subscriber_count=func.greatest(Podcast.subscriber_count - 1, 0)
            )
        )
        await self.db.execute(stmt)
