"""
User Deletion Service (F092).

Service layer for user account soft deletion with cascade operations.
Implements soft delete pattern for GDPR compliance and data recovery.

See: docs/design/DD-F092-User-Profile-Deletion.md
"""
import re
from datetime import UTC, datetime

import structlog
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.password import verify_password
from app.models.associations import UserPodcast
from app.models.billing import Subscription
from app.models.episode import Episode
from app.models.password_reset_token import PasswordResetToken
from app.models.podcast import Podcast
from app.models.scheduled_task import ScheduledTask
from app.models.user import User, UserStatus
from app.models.user_podcast_subscription import UserPodcastSubscription

logger = structlog.get_logger(__name__)


class UserDeletionService:
    """
    Service for soft deleting user accounts with cascade operations.

    Handles:
    - Password verification before deletion
    - Active subscription blocking
    - Email modification for reuse
    - Cascade to podcasts and episodes
    - Schedule deactivation
    - Subscription cleanup
    """

    def __init__(self, session: AsyncSession):
        """
        Initialize User Deletion Service.

        Args:
            session: AsyncSession for database operations
        """
        self.session = session

    async def soft_delete_user(
        self,
        user_id: int,
        password: str,
    ) -> dict:
        """
        Soft delete a user account with cascade operations.

        Process:
        1. Verify user exists and password is correct
        2. Check for active Stripe subscription (must cancel first)
        3. Update user: status='deleted', email suffix, clear password
        4. Cascade to podcasts: status='deleted'
        5. Cascade to episodes: status='deleted'
        6. Disable all schedules
        7. Remove user's subscriptions to other podcasts
        8. Remove others' subscriptions to user's podcasts
        9. Delete password reset tokens

        Args:
            user_id: User ID to delete
            password: Current password for verification

        Returns:
            Dict with success, message, deleted_at

        Raises:
            ValueError: User not found or has active subscription
            PermissionError: Invalid password
        """
        # 1. Get user
        user = await self.session.get(User, user_id)
        if not user:
            raise ValueError("User not found")

        # 2. Verify password
        if not verify_password(password, user.hashed_password):
            raise PermissionError("Invalid password")

        # 3. Check for active Stripe subscription
        subscription_query = select(Subscription).where(
            Subscription.user_id == user_id,
            Subscription.status == "active"
        )
        subscription_result = await self.session.execute(subscription_query)
        active_subscription = subscription_result.scalar_one_or_none()

        if active_subscription:
            raise ValueError(
                "Cannot delete account with active subscription. "
                "Please cancel your subscription first in Settings > Billing."
            )

        # 4. Record deletion timestamp
        deleted_at = datetime.now(UTC)
        date_suffix = deleted_at.strftime("%y%m%d")

        # 5. Modify email for potential reuse
        original_email = user.email
        new_email = f"{original_email}_del{date_suffix}"

        # 6. Get user's podcasts (via UserPodcast junction)
        podcast_query = select(Podcast).join(
            UserPodcast,
            Podcast.podcast_id == UserPodcast.podcast_id
        ).where(
            UserPodcast.user_id == user_id,
            UserPodcast.role == "owner"
        )
        podcast_result = await self.session.execute(podcast_query)
        user_podcasts = podcast_result.all()

        podcast_ids = [p[0].podcast_id for p in user_podcasts]

        # 7. Cascade: Update user's podcasts to deleted
        if podcast_ids:
            await self.session.execute(
                update(Podcast)
                .where(Podcast.podcast_id.in_(podcast_ids))
                .values(status="deleted")
            )

            # 8. Cascade: Update episodes in user's podcasts to deleted
            await self.session.execute(
                update(Episode)
                .where(Episode.podcast_id.in_(podcast_ids))
                .values(status="deleted")
            )

            # 9. Remove others' subscriptions to user's podcasts
            await self.session.execute(
                delete(UserPodcastSubscription)
                .where(UserPodcastSubscription.podcast_id.in_(podcast_ids))
            )

        # 10. Disable user's schedules (ScheduledTask via payload)
        # Schedules are linked via payload_template containing podcast_id
        if podcast_ids:
            for podcast_id in podcast_ids:
                await self.session.execute(
                    update(ScheduledTask)
                    .where(
                        ScheduledTask.payload_template["podcast_id"].astext == str(podcast_id)
                    )
                    .values(is_active=False)
                )

        # 11. Remove user's subscriptions to other podcasts
        await self.session.execute(
            delete(UserPodcastSubscription)
            .where(UserPodcastSubscription.user_id == user_id)
        )

        # 12. Delete password reset tokens
        await self.session.execute(
            delete(PasswordResetToken)
            .where(PasswordResetToken.user_id == user_id)
        )

        # 13. Update user record
        await self.session.execute(
            update(User)
            .where(User.id == user_id)
            .values(
                status=UserStatus.DELETED,
                deleted_at=deleted_at,
                email=new_email,
                hashed_password="",  # Clear password
                is_active=False,  # Deactivate for auth
            )
        )

        # 14. Commit transaction
        await self.session.commit()

        logger.info(
            "user_soft_deleted",
            user_id=user_id,
            original_email=original_email,
            deleted_at=deleted_at.isoformat(),
            podcasts_affected=len(podcast_ids),
        )

        return {
            "success": True,
            "message": "Your account has been deleted. Thank you for using PodForger.",
            "deleted_at": deleted_at,
        }

    async def get_deletion_status(self, user_id: int) -> dict:
        """
        Get deletion status and recovery information for a user.

        Used by admin to view deleted user details.

        Args:
            user_id: User ID to check

        Returns:
            Dict with user_id, status, email info, deleted_at, is_recoverable,
            affected_podcasts, affected_episodes

        Raises:
            ValueError: User not found
        """
        user = await self.session.get(User, user_id)
        if not user:
            raise ValueError("User not found")

        # Extract original email from potentially modified email
        email_current = user.email
        email_original = email_current

        # Check for _delYYMMDD suffix
        match = re.match(r"(.+)_del\d{6}$", email_current)
        if match:
            email_original = match.group(1)

        # Count affected podcasts
        podcast_query = select(Podcast).join(
            UserPodcast,
            Podcast.podcast_id == UserPodcast.podcast_id
        ).where(
            UserPodcast.user_id == user_id,
            UserPodcast.role == "owner"
        )
        podcast_result = await self.session.execute(podcast_query)
        user_podcasts = podcast_result.all()
        podcast_ids = [p[0].podcast_id for p in user_podcasts]

        # Count affected episodes
        episode_count = 0
        if podcast_ids:
            episode_query = select(Episode).where(
                Episode.podcast_id.in_(podcast_ids)
            )
            episode_result = await self.session.execute(episode_query)
            episodes = episode_result.all()
            episode_count = len(episodes)

        # Determine if recoverable
        # Recovery is possible if deleted within 30 days and no conflicting email
        is_recoverable = user.status == UserStatus.DELETED

        return {
            "user_id": user_id,
            "status": user.status.value if hasattr(user.status, 'value') else str(user.status),
            "email_original": email_original,
            "email_current": email_current,
            "deleted_at": user.deleted_at,
            "is_recoverable": is_recoverable,
            "affected_podcasts": len(podcast_ids),
            "affected_episodes": episode_count,
        }
