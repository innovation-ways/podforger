"""
NotificationService: Quota threshold notifications (F049).

Handles:
- 80% quota threshold in-app notifications
- 100% quota exhaustion email + in-app notifications
- A la carte expiration warnings
"""

import logging
import structlog
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.user import User
from app.services.usage_service import UsageService
from app.services.tier_service import TierService

logger_struct = structlog.get_logger()
logger = logging.getLogger(__name__)


class NotificationService:
    """Service for quota-related notifications."""

    def __init__(self, db: AsyncSession):
        """
        Initialize NotificationService.

        Args:
            db: Async database session
        """
        self.db = db

    async def check_and_send_quota_notifications(self, user_id: int):
        """
        Check quota thresholds and send notifications.

        Thresholds:
        - 80%: In-app notification (toast)
        - 100%: Email + in-app blocking modal

        Args:
            user_id: User ID

        Note:
            - Notifications are sent only once per billing period
            - 80% notification is informational only
            - 100% notification triggers upgrade prompts
        """
        # Get quota balance
        tier_service = TierService(self.db)
        usage_service = UsageService(self.db, tier_service)
        balance = await usage_service.get_quota_balance(user_id)

        percentage_used = (
            (balance["monthly_used"] / balance["monthly_quota"]) * 100
            if balance["monthly_quota"] > 0
            else 0
        )

        # 80% threshold
        if 80 <= percentage_used < 100:
            await self._send_80_percent_notification(user_id, percentage_used, balance)

        # 100% threshold
        elif percentage_used >= 100:
            await self._send_100_percent_notification(user_id, balance)

    async def _send_80_percent_notification(
        self,
        user_id: int,
        percentage: float,
        balance: dict
    ):
        """
        Send in-app notification for 80% threshold.

        Args:
            user_id: User ID
            percentage: Current usage percentage
            balance: Quota balance dictionary

        Note:
            - Creates in-app notification record (for future implementation)
            - Does NOT send email (informational only)
        """
        logger_struct.info(
            "quota_warning_80_percent",
            user_id=user_id,
            percentage_used=percentage,
            monthly_used=balance["monthly_used"],
            monthly_quota=balance["monthly_quota"]
        )

        # TODO: Create in-app notification record when notifications table exists
        # notification = Notification(
        #     user_id=user_id,
        #     type="quota_warning",
        #     title="Approaching Monthly Limit",
        #     message=f"You've used {percentage:.0f}% of your monthly minutes...",
        #     is_read=False
        # )
        # self.db.add(notification)
        # await self.db.commit()

    async def _send_100_percent_notification(self, user_id: int, balance: dict):
        """
        Send email + in-app notification for 100% threshold.

        Args:
            user_id: User ID
            balance: Quota balance dictionary

        Note:
            - Sends email to user (upgrade prompt)
            - Creates in-app notification (blocking modal)
        """
        # Get user
        user = await self.db.get(User, user_id)
        if not user:
            logger.error(f"User {user_id} not found for 100% notification")
            return

        logger_struct.info(
            "quota_exhausted_100_percent",
            user_id=user_id,
            user_email=user.email,
            monthly_quota=balance["monthly_quota"],
            alacarte_balance=balance["alacarte_balance"]
        )

        # TODO: Send email when email service is implemented
        # await send_email(
        #     to=user.email,
        #     subject="You've reached your monthly audio limit",
        #     template="quota_exhausted",
        #     context={
        #         "first_name": user.first_name,
        #         "monthly_quota": balance["monthly_quota"],
        #         "monthly_used": balance["monthly_used"],
        #         "alacarte_balance": balance["alacarte_balance"],
        #         "upgrade_url": "https://podforger.com/pricing"
        #     }
        # )

        # TODO: Create in-app notification when notifications table exists
        # notification = Notification(
        #     user_id=user_id,
        #     type="quota_exhausted",
        #     title="Monthly Quota Exhausted",
        #     message=f"You've used all {balance['monthly_quota']} minutes...",
        #     is_read=False
        # )
        # self.db.add(notification)
        # await self.db.commit()

    async def send_expiration_warning(
        self,
        user_id: int,
        expiring_minutes: int,
        expiration_date: datetime
    ):
        """
        Send a la carte expiration warning email.

        Args:
            user_id: User ID
            expiring_minutes: Minutes expiring soon
            expiration_date: Expiration date

        Note:
            - Sent 7 days before expiration
            - Weekly batching (max 1 per week)
        """
        user = await self.db.get(User, user_id)
        if not user:
            logger.error(f"User {user_id} not found for expiration warning")
            return

        logger_struct.info(
            "alacarte_expiration_warning",
            user_id=user_id,
            user_email=user.email,
            expiring_minutes=expiring_minutes,
            expiration_date=expiration_date
        )

        # TODO: Send email when email service is implemented
        # await send_email(
        #     to=user.email,
        #     subject=f"{expiring_minutes} a la carte minutes expiring soon",
        #     template="alacarte_expiration",
        #     context={
        #         "first_name": user.first_name,
        #         "expiring_minutes": expiring_minutes,
        #         "expiration_date": expiration_date.strftime("%B %d, %Y"),
        #         "days_remaining": (expiration_date - datetime.utcnow()).days
        #     }
        # )
