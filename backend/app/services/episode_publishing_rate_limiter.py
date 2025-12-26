"""
Rate limiting service for episode publishing operations.

This module provides tier-based daily quota limiting for episode publishing
to prevent abuse and ensure fair usage across subscription tiers.
"""

from datetime import UTC, datetime

import structlog
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog

logger = structlog.get_logger()


class EpisodePublishingRateLimiter:
    """Service for managing tier-based episode publishing quotas."""

    # Tier-based daily publishing limits
    TIER_LIMITS = {
        "free": 3,
        "pro": 10,
        "enterprise": 100,  # Effectively unlimited for enterprise
    }
    DEFAULT_TIER = "free"

    def __init__(self, db: AsyncSession):
        """
        Initialize the rate limiter service.

        Args:
            db: Database session for database operations
        """
        self.db = db

    def get_daily_limit_for_tier(self, tier: str) -> int:
        """
        Get the daily publishing limit for a given tier.

        Args:
            tier: Subscription tier name (free, pro, enterprise, etc.)

        Returns:
            int: Daily episode publishing limit for the tier
        """
        return self.TIER_LIMITS.get(tier, self.TIER_LIMITS[self.DEFAULT_TIER])

    async def get_daily_publish_count(
        self,
        user_id: int,
        podcast_id: int,
    ) -> int:
        """
        Get the count of episodes published today for a user's podcast.

        Args:
            user_id: User ID to check
            podcast_id: Podcast ID to check

        Returns:
            int: Number of episodes published today
        """
        # Get start of today in UTC
        today_start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)

        # Count audit log entries for episode publishes today
        query = (
            select(func.count(AuditLog.log_id))
            .where(
                AuditLog.user_id == user_id,
                AuditLog.resource_id == podcast_id,
                AuditLog.action_type == "episode_published",
                AuditLog.created_date >= today_start,
            )
        )

        result = await self.db.execute(query)
        count = result.scalar() or 0

        logger.debug(
            "daily_publish_count",
            user_id=user_id,
            podcast_id=podcast_id,
            count=count,
            today_start=today_start,
        )

        return count

    async def check_rate_limit(
        self,
        user_id: int,
        podcast_id: int,
        tier: str | None = None,
    ) -> bool:
        """
        Check if user is within their daily episode publishing quota.

        Args:
            user_id: User ID to check rate limit for
            podcast_id: Podcast ID to check
            tier: Optional subscription tier (defaults to free if not provided)

        Returns:
            bool: True if under limit, False if exceeded
        """
        # Default to free tier if not specified
        if tier is None:
            tier = self.DEFAULT_TIER

        # Get daily limit for tier
        daily_limit = self.get_daily_limit_for_tier(tier)

        # Get current publish count
        current_count = await self.get_daily_publish_count(user_id, podcast_id)

        # Check if under limit
        is_allowed = current_count < daily_limit

        logger.info(
            "episode_publishing_quota_check",
            user_id=user_id,
            podcast_id=podcast_id,
            tier=tier,
            current_count=current_count,
            daily_limit=daily_limit,
            is_allowed=is_allowed,
        )

        return is_allowed

    async def record_publish(
        self,
        user_id: int,
        podcast_id: int,
    ) -> None:
        """
        Record an episode publish event in the audit log.

        Creates an audit log entry to track the publish event for quota enforcement.

        Args:
            user_id: User ID recording the publish
            podcast_id: Podcast ID for the publish
        """
        # Create audit log entry
        audit_entry = AuditLog(
            user_id=user_id,
            action_type="episode_published",
            resource_type="podcast",
            resource_id=podcast_id,
            success=1,
        )
        self.db.add(audit_entry)

        logger.info(
            "episode_publish_recorded",
            user_id=user_id,
            podcast_id=podcast_id,
        )

    async def get_remaining_publishes(
        self,
        user_id: int,
        podcast_id: int,
        tier: str,
    ) -> int:
        """
        Get remaining episode publishes available for today.

        Args:
            user_id: User ID to check
            podcast_id: Podcast ID to check
            tier: Subscription tier

        Returns:
            int: Number of remaining publishes for today (0 if quota exceeded)
        """
        daily_limit = self.get_daily_limit_for_tier(tier)
        current_count = await self.get_daily_publish_count(user_id, podcast_id)
        remaining = max(0, daily_limit - current_count)

        logger.debug(
            "remaining_publishes",
            user_id=user_id,
            podcast_id=podcast_id,
            tier=tier,
            daily_limit=daily_limit,
            current_count=current_count,
            remaining=remaining,
        )

        return remaining
