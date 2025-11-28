"""
UserNotificationService (DD-F060).

Service layer for user notification management operations.
Handles in-app notifications for schedule events, errors, and completions.
"""

from datetime import UTC, datetime, timedelta

import structlog
from sqlalchemy import and_, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_notification import UserNotification

logger = structlog.get_logger(__name__)


class UserNotificationService:
    """Service for user notification management."""

    def __init__(self, session: AsyncSession):
        self.session = session

    # =========================================================================
    # Query Methods
    # =========================================================================

    async def get_notifications(
        self,
        user_id: int,
        unread_only: bool = False,
        notification_type: str | None = None,
        limit: int = 50,
        offset: int = 0
    ) -> list[dict]:
        """
        Get notifications for a user.

        Args:
            user_id: User ID
            unread_only: If True, only return unread notifications
            notification_type: Optional filter by notification type
            limit: Maximum number of notifications to return
            offset: Number of notifications to skip

        Returns:
            List of notification dictionaries
        """
        query = select(UserNotification).where(
            UserNotification.user_id == user_id
        )

        if unread_only:
            query = query.where(UserNotification.is_read == False)  # noqa: E712

        if notification_type:
            query = query.where(UserNotification.notification_type == notification_type)

        query = query.order_by(UserNotification.created_date.desc())
        query = query.offset(offset).limit(limit)

        result = await self.session.execute(query)
        notifications = result.scalars().all()

        return [self._notification_to_dict(n) for n in notifications]

    async def get_notification_by_id(
        self,
        notification_id: int,
        user_id: int
    ) -> dict | None:
        """
        Get a specific notification.

        Args:
            notification_id: Notification ID
            user_id: User ID (for ownership verification)

        Returns:
            Notification dictionary or None if not found
        """
        query = select(UserNotification).where(
            and_(
                UserNotification.notification_id == notification_id,
                UserNotification.user_id == user_id
            )
        )
        result = await self.session.execute(query)
        notification = result.scalar_one_or_none()

        if notification:
            return self._notification_to_dict(notification)
        return None

    async def get_unread_count(self, user_id: int) -> int:
        """
        Get count of unread notifications for a user.

        Args:
            user_id: User ID

        Returns:
            Count of unread notifications
        """
        query = select(func.count(UserNotification.notification_id)).where(
            and_(
                UserNotification.user_id == user_id,
                UserNotification.is_read == False  # noqa: E712
            )
        )
        result = await self.session.execute(query)
        return result.scalar() or 0

    async def get_total_count(
        self,
        user_id: int,
        unread_only: bool = False
    ) -> int:
        """
        Count total notifications for a user (efficient for pagination).

        Args:
            user_id: User ID
            unread_only: If True, only count unread notifications

        Returns:
            Total count of matching notifications
        """
        query = select(func.count(UserNotification.notification_id)).where(
            UserNotification.user_id == user_id
        )

        if unread_only:
            query = query.where(UserNotification.is_read == False)  # noqa: E712

        result = await self.session.execute(query)
        return result.scalar() or 0

    # =========================================================================
    # Create Methods
    # =========================================================================

    async def create_notification(
        self,
        user_id: int,
        notification_type: str,
        title: str,
        message: str,
        related_entity_type: str | None = None,
        related_entity_id: int | None = None,
        action_url: str | None = None
    ) -> dict:
        """
        Create a new notification.

        Args:
            user_id: User ID
            notification_type: Type of notification
            title: Notification title
            message: Notification message body
            related_entity_type: Related entity type (podcast, episode, schedule)
            related_entity_id: Related entity ID
            action_url: URL to navigate user to action

        Returns:
            Created notification dictionary
        """
        notification = UserNotification(
            user_id=user_id,
            notification_type=notification_type,
            title=title,
            message=message,
            related_entity_type=related_entity_type,
            related_entity_id=related_entity_id,
            action_url=action_url
        )

        self.session.add(notification)
        await self.session.commit()
        await self.session.refresh(notification)

        logger.info(
            "notification_created",
            notification_id=notification.notification_id,
            user_id=user_id,
            notification_type=notification_type
        )

        return self._notification_to_dict(notification)

    async def create_schedule_paused_notification(
        self,
        user_id: int,
        podcast_id: int,
        podcast_title: str,
        reason: str,
        error_message: str | None = None
    ) -> dict:
        """
        Create notification for paused schedule.

        Args:
            user_id: User ID
            podcast_id: Podcast ID
            podcast_title: Podcast title
            reason: Pause reason (manual, failure, quota_exhausted)
            error_message: Error message if paused due to failure

        Returns:
            Created notification dictionary
        """
        title = f"Schedule Paused: {podcast_title}"

        if reason == "failure":
            message = f"The schedule for '{podcast_title}' has been paused after 3 consecutive failures."
            if error_message:
                message += f" Last error: {error_message}"
        elif reason == "quota_exhausted":
            message = f"The schedule for '{podcast_title}' has been paused due to insufficient quota."
        else:
            message = f"The schedule for '{podcast_title}' has been manually paused."

        return await self.create_notification(
            user_id=user_id,
            notification_type=UserNotification.TYPE_SCHEDULE_PAUSED,
            title=title,
            message=message,
            related_entity_type="podcast",
            related_entity_id=podcast_id,
            action_url=f"/dashboard/podcasts/{podcast_id}/settings"
        )

    async def create_quota_insufficient_notification(
        self,
        user_id: int,
        podcast_id: int,
        podcast_title: str,
        required_minutes: int,
        available_minutes: int
    ) -> dict:
        """
        Create notification for insufficient quota.

        Args:
            user_id: User ID
            podcast_id: Podcast ID
            podcast_title: Podcast title
            required_minutes: Minutes required for episode
            available_minutes: Minutes currently available

        Returns:
            Created notification dictionary
        """
        title = f"Insufficient Quota: {podcast_title}"
        message = (
            f"Episode for '{podcast_title}' was skipped due to insufficient quota. "
            f"Required: {required_minutes} minutes, Available: {available_minutes} minutes. "
            "Consider upgrading your plan or purchasing additional minutes."
        )

        return await self.create_notification(
            user_id=user_id,
            notification_type=UserNotification.TYPE_QUOTA_INSUFFICIENT,
            title=title,
            message=message,
            related_entity_type="podcast",
            related_entity_id=podcast_id,
            action_url="/dashboard/usage"
        )

    async def create_episode_failed_notification(
        self,
        user_id: int,
        podcast_id: int,
        podcast_title: str,
        episode_id: int,
        error_message: str
    ) -> dict:
        """
        Create notification for failed episode generation.

        Args:
            user_id: User ID
            podcast_id: Podcast ID
            podcast_title: Podcast title
            episode_id: Episode ID
            error_message: Error message

        Returns:
            Created notification dictionary
        """
        title = f"Episode Failed: {podcast_title}"
        message = f"Episode generation for '{podcast_title}' failed. Error: {error_message}"

        return await self.create_notification(
            user_id=user_id,
            notification_type=UserNotification.TYPE_EPISODE_FAILED,
            title=title,
            message=message,
            related_entity_type="episode",
            related_entity_id=episode_id,
            action_url=f"/dashboard/podcasts/{podcast_id}/episodes/{episode_id}"
        )

    async def create_episode_completed_notification(
        self,
        user_id: int,
        podcast_id: int,
        podcast_title: str,
        episode_id: int,
        episode_title: str
    ) -> dict:
        """
        Create notification for completed episode.

        Args:
            user_id: User ID
            podcast_id: Podcast ID
            podcast_title: Podcast title
            episode_id: Episode ID
            episode_title: Episode title

        Returns:
            Created notification dictionary
        """
        title = f"Episode Ready: {podcast_title}"
        message = f"'{episode_title}' is ready for '{podcast_title}'."

        return await self.create_notification(
            user_id=user_id,
            notification_type=UserNotification.TYPE_EPISODE_COMPLETED,
            title=title,
            message=message,
            related_entity_type="episode",
            related_entity_id=episode_id,
            action_url=f"/dashboard/podcasts/{podcast_id}/episodes/{episode_id}"
        )

    # =========================================================================
    # Update Methods
    # =========================================================================

    async def mark_as_read(
        self,
        notification_id: int,
        user_id: int
    ) -> bool:
        """
        Mark a notification as read.

        Args:
            notification_id: Notification ID
            user_id: User ID (for ownership verification)

        Returns:
            True if notification was found and updated, False otherwise
        """
        query = select(UserNotification).where(
            and_(
                UserNotification.notification_id == notification_id,
                UserNotification.user_id == user_id
            )
        )
        result = await self.session.execute(query)
        notification = result.scalar_one_or_none()

        if not notification:
            return False

        notification.is_read = True
        await self.session.commit()

        logger.debug(
            "notification_marked_read",
            notification_id=notification_id,
            user_id=user_id
        )

        return True

    async def mark_all_as_read(self, user_id: int) -> int:
        """
        Mark all notifications as read for a user.

        Args:
            user_id: User ID

        Returns:
            Number of notifications marked as read
        """
        stmt = (
            update(UserNotification)
            .where(
                and_(
                    UserNotification.user_id == user_id,
                    UserNotification.is_read == False  # noqa: E712
                )
            )
            .values(is_read=True)
        )
        result = await self.session.execute(stmt)
        await self.session.commit()

        count = result.rowcount
        logger.info(
            "notifications_marked_all_read",
            user_id=user_id,
            count=count
        )

        return count

    async def mark_as_read_bulk(
        self,
        user_id: int,
        notification_ids: list[int]
    ) -> int:
        """
        Mark multiple notifications as read (DD-F060 Section 5.1).

        Args:
            user_id: User ID (for ownership verification)
            notification_ids: List of notification IDs to mark as read

        Returns:
            Number of notifications marked as read
        """
        if not notification_ids:
            return 0

        stmt = (
            update(UserNotification)
            .where(
                and_(
                    UserNotification.user_id == user_id,
                    UserNotification.notification_id.in_(notification_ids),
                    UserNotification.is_read == False  # noqa: E712
                )
            )
            .values(is_read=True)
        )
        result = await self.session.execute(stmt)
        await self.session.commit()

        count = result.rowcount
        logger.info(
            "notifications_marked_read_bulk",
            user_id=user_id,
            requested_ids=len(notification_ids),
            marked_count=count
        )

        return count

    # =========================================================================
    # Delete Methods
    # =========================================================================

    async def delete_notification(
        self,
        notification_id: int,
        user_id: int
    ) -> bool:
        """
        Delete a notification.

        Args:
            notification_id: Notification ID
            user_id: User ID (for ownership verification)

        Returns:
            True if notification was found and deleted, False otherwise
        """
        query = select(UserNotification).where(
            and_(
                UserNotification.notification_id == notification_id,
                UserNotification.user_id == user_id
            )
        )
        result = await self.session.execute(query)
        notification = result.scalar_one_or_none()

        if not notification:
            return False

        await self.session.delete(notification)
        await self.session.commit()

        logger.info(
            "notification_deleted",
            notification_id=notification_id,
            user_id=user_id
        )

        return True

    async def delete_old_notifications(
        self,
        days: int = 30
    ) -> int:
        """
        Delete notifications older than specified days (cleanup job).

        Args:
            days: Number of days to retain notifications

        Returns:
            Number of notifications deleted
        """
        from sqlalchemy import delete

        cutoff_date = datetime.now(UTC) - timedelta(days=days)

        # Use bulk DELETE for efficiency (avoids N+1 individual deletes)
        delete_stmt = delete(UserNotification).where(
            UserNotification.created_date < cutoff_date
        )
        result = await self.session.execute(delete_stmt)
        count = result.rowcount

        await self.session.commit()

        logger.info(
            "old_notifications_deleted",
            days=days,
            count=count
        )

        return count

    # =========================================================================
    # Helper Methods
    # =========================================================================

    def _notification_to_dict(self, notification: UserNotification) -> dict:
        """Convert notification model to dictionary."""
        return {
            "notification_id": notification.notification_id,
            "user_id": notification.user_id,
            "notification_type": notification.notification_type,
            "title": notification.title,
            "message": notification.message,
            "related_entity_type": notification.related_entity_type,
            "related_entity_id": notification.related_entity_id,
            "is_read": notification.is_read,
            "action_url": notification.action_url,
            "created_date": notification.created_date.isoformat() if notification.created_date else None
        }
