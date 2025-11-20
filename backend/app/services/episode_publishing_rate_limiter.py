"""
Rate limiting service for episode publishing operations.

This module provides rate limiting for episode publish/unpublish operations
to prevent abuse and ensure system stability.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

import structlog
from sqlalchemy import and_, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import SecurityIncident

logger = structlog.get_logger()


class EpisodePublishingRateLimiter:
    """Service for managing episode publishing rate limits."""

    def __init__(self, db: AsyncSession):
        """
        Initialize the rate limiter service.

        Args:
            db: Database session for database operations
        """
        self.db = db
        # Rate limit: 10 requests per minute per user
        self.rate_limit = 10
        self.time_window_minutes = 1

    async def check_publishing_rate_limit(
        self,
        user_id: int,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> bool:
        """
        Check if user is within episode publishing rate limit.

        Args:
            user_id: User ID to check rate limit for
            ip_address: Optional IP address for security incident logging
            user_agent: Optional user agent for security incident logging

        Returns:
            bool: True if under limit, False if exceeded

        Logs to security_incidents table if rate limit is exceeded.
        """
        # Calculate time window (last minute)
        time_window = datetime.now(timezone.utc) - timedelta(minutes=self.time_window_minutes)

        # Count publishing actions in the time window using audit_logs table
        # We count both publish and unpublish actions
        query = text("""
            SELECT COUNT(*)
            FROM audit_logs
            WHERE user_id = :user_id
            AND action_type IN ('episode_published', 'episode_unpublished')
            AND created_date >= :time_window
        """)

        result = await self.db.execute(
            query,
            {"user_id": user_id, "time_window": time_window}
        )
        count = result.scalar() or 0

        logger.info(
            "episode_publishing_rate_check",
            user_id=user_id,
            count=count,
            limit=self.rate_limit,
            within_limit=count < self.rate_limit,
        )

        # Check if rate limit exceeded
        if count >= self.rate_limit:
            # Log security incident
            incident = SecurityIncident(
                incident_type="episode_publishing_rate_limit_exceeded",
                severity="medium",
                user_id=user_id,
                ip_address=ip_address,
                user_agent=user_agent,
                details={
                    "attempts_in_1m": count,
                    "rate_limit": self.rate_limit,
                    "action": "episode_publishing_blocked",
                },
                action_taken="Request blocked due to rate limit",
            )
            self.db.add(incident)
            await self.db.commit()

            logger.warning(
                "episode_publishing_rate_limit_exceeded",
                user_id=user_id,
                count=count,
                limit=self.rate_limit,
            )
            return False

        return True
