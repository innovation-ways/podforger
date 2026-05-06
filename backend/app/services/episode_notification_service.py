"""
Episode Notification Service

Handles notification logic when episodes complete generation.
- Creates in-app notifications for all users
- Sends email notifications for paid subscribers (with preference enabled)
- Enforces rate limiting on email notifications
"""

from datetime import UTC, datetime
from typing import TypedDict

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.email_verification_event import EmailVerificationEvent
from app.models.podforger_config import PodforgerConfig
from app.models.user import User
from app.models.user_preference import UserPreference
from app.services.brevo_email_service import BrevoEmailService
from app.services.tier_service import TierService
from app.services.user_notification_service import UserNotificationService


class NotificationResult(TypedDict):
    """Result of episode notification attempt."""

    notification_created: bool
    email_sent: bool
    email_skipped_reason: str | None


class EpisodeNotificationService:
    """Service for handling episode completion notifications"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.notification_service = UserNotificationService(db)
        self.brevo_service = BrevoEmailService()
        self.tier_service = TierService(db)

    async def notify_episode_completed(
        self,
        user_id: int,
        podcast_id: int,
        podcast_title: str,
        episode_id: int,
        episode_title: str,
    ) -> NotificationResult:
        """
        Notify user that their episode has completed generation.

        1. Always creates in-app notification
        2. Sends email if:
           - User has paid subscription (pro, creator)
           - User preference email_on_episode_complete is True
           - User is under daily email rate limit

        Args:
            user_id: Owner of the podcast
            podcast_id: ID of the podcast
            podcast_title: Title of the podcast (for notification text)
            episode_id: ID of the completed episode
            episode_title: Title of the episode (for notification text)

        Returns:
            dict with keys:
                - notification_created: bool
                - email_sent: bool
                - email_skipped_reason: str | None (if email not sent)
        """
        result: NotificationResult = {
            "notification_created": False,
            "email_sent": False,
            "email_skipped_reason": None,
        }

        # 1. Always create in-app notification
        await self.notification_service.create_episode_completed_notification(
            user_id=user_id,
            podcast_id=podcast_id,
            podcast_title=podcast_title,
            episode_id=episode_id,
            episode_title=episode_title,
        )
        result["notification_created"] = True

        # 2. Check if user qualifies for email notification

        # 2a. Check if user has paid subscription
        tier = await self.tier_service.get_user_tier(user_id)
        if tier == "free":
            result["email_skipped_reason"] = "free_tier"
            return result

        # 2b. Check user preference
        # User existence already validated by tier check above
        # Query only preferences to check email_on_episode_complete setting
        prefs_stmt = select(UserPreference).where(UserPreference.user_id == user_id)
        prefs_result = await self.db.execute(prefs_stmt)
        prefs = prefs_result.scalar_one_or_none()

        if not prefs:
            result["email_skipped_reason"] = "no_preferences"
            return result

        if not prefs.email_on_episode_complete:
            result["email_skipped_reason"] = "preference_disabled"
            return result

        # 2c. Check rate limit
        daily_limit = await self._get_email_daily_limit()
        emails_sent_today = await self._count_emails_sent_today(user_id)

        if emails_sent_today >= daily_limit:
            result["email_skipped_reason"] = "rate_limited"
            return result

        # 3. Get user info for email
        user = await self._get_user_with_preferences(user_id)
        if not user:
            result["email_skipped_reason"] = "user_not_found"
            return result

        # 4. Send email
        email_sent = await self.brevo_service.send_episode_completed_email(
            user_id=user_id,
            to_email=user.email,
            first_name=user.first_name or "Podcaster",
            podcast_title=podcast_title,
            episode_title=episode_title,
            podcast_id=podcast_id,
            episode_id=episode_id,
            db=self.db,
        )

        result["email_sent"] = email_sent
        return result

    async def _get_user_with_preferences(self, user_id: int) -> User | None:
        """Get user with preferences eagerly loaded using joinedload"""
        # Note: User.id is the SQLAlchemy column (mapped to database 'user_id')
        # User.user_id is a Python property that cannot be used in SQLAlchemy queries
        stmt = select(User).options(joinedload(User.preferences)).where(User.id == user_id)
        result = await self.db.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def _get_email_daily_limit(self) -> int:
        """Get daily email limit from config, default to 5"""
        stmt = select(PodforgerConfig).where(
            PodforgerConfig.module == "notifications",
            PodforgerConfig.config_key == "episode_complete_email_daily_limit",
        )
        result = await self.db.execute(stmt)
        config = result.scalar_one_or_none()

        if config:
            value = config.typed_value
            if isinstance(value, int | float | str):
                return int(value)
        return 5  # Default fallback

    async def _count_emails_sent_today(self, user_id: int) -> int:
        """Count episode completion emails sent to user today"""
        today_start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)

        stmt = select(func.count()).where(
            EmailVerificationEvent.user_id == user_id,
            EmailVerificationEvent.event_type == "episode_completed_email_sent",
            EmailVerificationEvent.created_at >= today_start,
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0
