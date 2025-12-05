"""
Rate limiting service for email verification operations.

This module provides rate limiting for email verification and email change requests
to prevent abuse and ensure system stability.
"""

from datetime import UTC, datetime, timedelta

import structlog
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import SecurityIncident
from app.models.email_change_request import EmailChangeRequest
from app.models.email_verification_event import EmailVerificationEvent
from app.services.config_service import ConfigService

logger = structlog.get_logger()


class EmailVerificationRateLimiter:
    """Service for managing email verification rate limits."""

    def __init__(self, db: AsyncSession):
        """
        Initialize the rate limiter service.

        Args:
            db: Database session for database operations
        """
        self.db = db
        self.config_service = ConfigService(db)

    async def check_verification_rate_limit(self, user_id: int) -> bool:
        """
        Check if user is within email verification rate limit.

        Args:
            user_id: User ID to check rate limit for

        Returns:
            bool: True if under limit, False if exceeded

        Logs to security_incidents table if rate limit is exceeded.
        """
        # Get rate limit from config (default: 5 per day)
        limit_key = "email_verification_rate_limit_per_day"
        rate_limit = await self.config_service.get_config_value(
            module="security",
            config_key=limit_key,
            default=5
        )

        # Calculate time window (last 24 hours)
        time_window = datetime.now(UTC) - timedelta(hours=24)

        # Count verification events in the time window
        query = select(func.count(EmailVerificationEvent.event_id)).where(
            and_(
                EmailVerificationEvent.user_id == user_id,
                EmailVerificationEvent.created_at >= time_window,
            )
        )
        result = await self.db.execute(query)
        count = result.scalar() or 0

        logger.info(
            "email_verification_rate_check",
            user_id=user_id,
            count=count,
            limit=rate_limit,
            within_limit=count < rate_limit,
        )

        # Check if rate limit exceeded
        if count >= rate_limit:
            # Log security incident
            incident = SecurityIncident(
                incident_type="email_verification_rate_limit_exceeded",
                severity="medium",
                user_id=user_id,
                source_ip=None,  # Would be set by API endpoint if available
                description=f"Email verification rate limit exceeded: {count} attempts in 24h (limit: {rate_limit})",
            )
            self.db.add(incident)
            await self.db.commit()

            logger.warning(
                "email_verification_rate_limit_exceeded",
                user_id=user_id,
                count=count,
                limit=rate_limit,
            )
            return False

        return True

    async def check_email_change_rate_limit(self, user_id: int) -> bool:
        """
        Check if user is within email change request rate limit.

        Args:
            user_id: User ID to check rate limit for

        Returns:
            bool: True if under limit, False if exceeded

        Logs to security_incidents table if rate limit is exceeded.
        """
        # Get rate limit from config (default: 3 per week)
        limit_key = "email_change_rate_limit_per_week"
        rate_limit = await self.config_service.get_config_value(
            module="security",
            config_key=limit_key,
            default=3
        )

        # Calculate time window (last 7 days)
        time_window = datetime.now(UTC) - timedelta(days=7)

        # Count email change requests in the time window
        query = select(func.count(EmailChangeRequest.request_id)).where(
            and_(
                EmailChangeRequest.user_id == user_id,
                EmailChangeRequest.requested_at >= time_window,
            )
        )
        result = await self.db.execute(query)
        count = result.scalar() or 0

        logger.info(
            "email_change_rate_check",
            user_id=user_id,
            count=count,
            limit=rate_limit,
            within_limit=count < rate_limit,
        )

        # Check if rate limit exceeded
        if count >= rate_limit:
            # Log security incident
            incident = SecurityIncident(
                incident_type="email_change_rate_limit_exceeded",
                severity="medium",
                user_id=user_id,
                source_ip=None,  # Would be set by API endpoint if available
                description=f"Email change rate limit exceeded: {count} attempts in 7d (limit: {rate_limit})",
            )
            self.db.add(incident)
            await self.db.commit()

            logger.warning(
                "email_change_rate_limit_exceeded",
                user_id=user_id,
                count=count,
                limit=rate_limit,
            )
            return False

        return True
