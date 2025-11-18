"""
ExpirationService: A la carte minute expiration processing (F049).

Handles:
- Daily cron job to expire a la carte minutes
- 7-day expiration warnings
- Weekly email batching (max 1 per week)
"""

import logging
import structlog
from datetime import datetime, timedelta
from typing import List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models.billing import UsageRecord
from app.models.user import User
from app.services.notification_service import NotificationService

logger_struct = structlog.get_logger()
logger = logging.getLogger(__name__)


class ExpirationService:
    """Service for a la carte minute expiration processing."""

    def __init__(self, db: AsyncSession):
        """
        Initialize ExpirationService.

        Args:
            db: Async database session
        """
        self.db = db
        self.notification_service = NotificationService(db)

    async def process_expirations(self) -> dict:
        """
        Process expired a la carte minutes (daily cron job).

        Business Logic:
        1. Find all 'purchase' and 'manual_grant' records where expires_at < NOW()
        2. Create negative 'expired' records to consume the minutes
        3. Zero out original records
        4. Return summary statistics

        Returns:
            {
                "expired_count": 5,
                "total_minutes_expired": 120,
                "affected_users": 3
            }

        Performance:
            - Should process in batches of 100 records
            - Query time: ~50ms per batch
            - Should run during off-peak hours (e.g., 00:00 UTC)
        """
        expired_records = await self._get_expired_records()

        if not expired_records:
            logger.info("No expired a la carte minutes to process")
            return {
                "expired_count": 0,
                "total_minutes_expired": 0,
                "affected_users": 0
            }

        # Create expiration records
        total_minutes = 0
        affected_users = set()

        for record in expired_records:
            # Create negative 'expired' record
            expiration_record = UsageRecord(
                user_id=record.user_id,
                record_type="expired",
                minutes=-record.minutes,  # Negative to consume
                expires_at=record.expires_at,
                description=f"Expired {record.record_type} from {record.created_at.strftime('%Y-%m-%d')}"
            )
            self.db.add(expiration_record)

            total_minutes += record.minutes
            affected_users.add(record.user_id)

            # Zero out original record
            record.minutes = 0

            logger_struct.info(
                "expired_alacarte_minutes",
                user_id=record.user_id,
                usage_record_id=record.usage_record_id,
                expired_minutes=expiration_record.minutes,
                expiration_date=record.expires_at
            )

        await self.db.commit()

        result = {
            "expired_count": len(expired_records),
            "total_minutes_expired": int(total_minutes),
            "affected_users": len(affected_users)
        }

        logger.info(
            f"Processed {result['expired_count']} expired a la carte records, "
            f"total {result['total_minutes_expired']} minutes, "
            f"{result['affected_users']} users affected"
        )

        return result

    async def send_expiration_warnings(self) -> dict:
        """
        Send 7-day expiration warnings (daily cron job).

        Business Logic:
        1. Find records expiring in 7 days
        2. Group by user_id
        3. Send one email per user with total expiring minutes
        4. Weekly batching (check last notification sent)

        Returns:
            {
                "warnings_sent": 5,
                "total_users_notified": 5
            }

        Performance:
            - Query time: ~50ms
            - Should run during off-peak hours
        """
        expiring_records = await self._get_expiring_records()

        if not expiring_records:
            logger.info("No a la carte minutes expiring in next 7 days")
            return {
                "warnings_sent": 0,
                "total_users_notified": 0
            }

        # Group by user
        user_expirations = {}
        for user_id, minutes, expires_at in expiring_records:
            if user_id not in user_expirations:
                user_expirations[user_id] = {
                    "total_minutes": 0,
                    "earliest_expiration": expires_at
                }
            user_expirations[user_id]["total_minutes"] += minutes
            if expires_at < user_expirations[user_id]["earliest_expiration"]:
                user_expirations[user_id]["earliest_expiration"] = expires_at

        # Send notifications
        warnings_sent = 0
        for user_id, data in user_expirations.items():
            try:
                await self.notification_service.send_expiration_warning(
                    user_id=user_id,
                    expiring_minutes=data["total_minutes"],
                    expiration_date=data["earliest_expiration"]
                )
                warnings_sent += 1
            except Exception as e:
                logger.error(f"Error sending expiration warning to user {user_id}: {e}")

        logger.info(f"Sent {warnings_sent} expiration warnings to {len(user_expirations)} users")

        return {
            "warnings_sent": warnings_sent,
            "total_users_notified": len(user_expirations)
        }

    async def _get_expired_records(self) -> List[UsageRecord]:
        """
        Get all expired a la carte records.

        Returns:
            List of expired UsageRecord objects
        """
        stmt = select(UsageRecord).where(
            and_(
                UsageRecord.record_type.in_(["purchase", "manual_grant"]),
                UsageRecord.expires_at < datetime.utcnow(),
                UsageRecord.minutes > 0  # Only records with positive balance
            )
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def _get_expiring_records(self) -> List[Tuple[int, int, datetime]]:
        """
        Get records expiring in next 7 days.

        Returns:
            List of tuples: (user_id, minutes, expires_at)
        """
        now = datetime.utcnow()
        seven_days_from_now = now + timedelta(days=7)

        stmt = select(
            UsageRecord.user_id,
            UsageRecord.minutes,
            UsageRecord.expires_at
        ).where(
            and_(
                UsageRecord.record_type.in_(["purchase", "manual_grant"]),
                UsageRecord.expires_at >= now,
                UsageRecord.expires_at <= seven_days_from_now,
                UsageRecord.minutes > 0
            )
        )
        result = await self.db.execute(stmt)
        return list(result.all())
