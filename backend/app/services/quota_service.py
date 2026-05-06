"""
QuotaService: Quota enforcement and consumption tracking.

Handles:
- Podcast creation quota validation
- Episode generation quota validation
- A la carte minute consumption logic
- Monthly usage tracking
"""

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.billing import Subscription
from app.models.episode import Episode
from app.models.podcast import Podcast
from app.services.tier_service import TierService


class QuotaService:
    """Service for quota enforcement and consumption tracking."""

    def __init__(self, db: AsyncSession, tier_service: TierService):
        """
        Initialize QuotaService.

        Args:
            db: Async database session
            tier_service: TierService instance for tier determination
        """
        self.db = db
        self.tier_service = tier_service
        # Import here to avoid circular dependency
        from app.services.usage_service import UsageService

        self.usage_service = UsageService(db, tier_service)

    async def can_create_podcast(self, user_id: int) -> dict[str, Any]:
        """
        Check if user can create a new podcast.

        Logic:
        1. Get user's tier configuration (max_podcasts)
        2. Count user's existing podcasts
        3. Allow if max_podcasts is NULL (unlimited) or count < max_podcasts

        Args:
            user_id: User ID

        Returns:
            {
                "allowed": bool,
                "reason": str,  # If not allowed
                "current_count": int,
                "max_allowed": int | None
            }
        """
        tier_config = await self.tier_service.get_user_tier_config(user_id)

        # Count existing podcasts
        stmt = select(func.count(Podcast.podcast_id)).where(Podcast.user_id == user_id)
        result = await self.db.execute(stmt)
        current_count = result.scalar_one()

        # Check limit
        if tier_config.max_podcasts is None:
            # Unlimited
            return {"allowed": True, "current_count": current_count, "max_allowed": None}

        if current_count >= tier_config.max_podcasts:
            return {
                "allowed": False,
                "reason": f"You have reached the maximum of {tier_config.max_podcasts} podcasts for your tier. Upgrade to Pro for unlimited podcasts.",
                "current_count": current_count,
                "max_allowed": tier_config.max_podcasts,
            }

        return {
            "allowed": True,
            "current_count": current_count,
            "max_allowed": tier_config.max_podcasts,
        }

    async def can_generate_episode(
        self, user_id: int, requested_duration_minutes: int
    ) -> dict[str, Any]:
        """
        Check if user can generate an episode of requested duration.

        Logic:
        1. Get user's tier configuration (max_episode_duration, monthly_minutes_quota)
        2. Check a la carte minutes balance
        3. If user has a la carte minutes:
           - Allow ANY duration (override tier limit)
           - Consume a la carte first, then monthly quota
        4. If no a la carte minutes:
           - Enforce tier's max_episode_duration
           - Check if monthly quota allows generation

        Args:
            user_id: User ID
            requested_duration_minutes: Requested episode duration

        Returns:
            {
                "allowed": bool,
                "reason": str,  # If not allowed
                "will_use_alacarte": bool,
                "remaining_monthly_minutes": int,
                "remaining_alacarte_minutes": int
            }
        """
        tier_config = await self.tier_service.get_user_tier_config(user_id)

        # Get a la carte balance
        alacarte_minutes = await self._get_alacarte_balance(user_id)

        # Get monthly usage
        monthly_used = await self._get_monthly_usage(user_id)
        monthly_remaining = tier_config.monthly_minutes_quota - monthly_used

        # Decision logic
        if alacarte_minutes > 0:
            # User has a la carte minutes - OVERRIDE duration limit
            total_available = alacarte_minutes + monthly_remaining

            if requested_duration_minutes > total_available:
                return {
                    "allowed": False,
                    "reason": f"Insufficient minutes. You have {total_available} minutes available ({alacarte_minutes} a la carte + {monthly_remaining} monthly). Requested: {requested_duration_minutes} minutes.",
                    "will_use_alacarte": True,
                    "remaining_monthly_minutes": monthly_remaining,
                    "remaining_alacarte_minutes": alacarte_minutes,
                }

            return {
                "allowed": True,
                "will_use_alacarte": True,
                "remaining_monthly_minutes": monthly_remaining,
                "remaining_alacarte_minutes": alacarte_minutes,
            }

        else:
            # No a la carte - enforce tier limits
            if requested_duration_minutes > tier_config.max_episode_duration_minutes:
                return {
                    "allowed": False,
                    "reason": f"Episode duration ({requested_duration_minutes} min) exceeds your tier limit ({tier_config.max_episode_duration_minutes} min). Purchase a la carte minutes or upgrade to Pro.",
                    "will_use_alacarte": False,
                    "remaining_monthly_minutes": monthly_remaining,
                    "remaining_alacarte_minutes": 0,
                }

            if requested_duration_minutes > monthly_remaining:
                return {
                    "allowed": False,
                    "reason": f"Insufficient monthly minutes. You have {monthly_remaining} minutes remaining this month. Requested: {requested_duration_minutes} minutes.",
                    "will_use_alacarte": False,
                    "remaining_monthly_minutes": monthly_remaining,
                    "remaining_alacarte_minutes": 0,
                }

            return {
                "allowed": True,
                "will_use_alacarte": False,
                "remaining_monthly_minutes": monthly_remaining,
                "remaining_alacarte_minutes": 0,
            }

    async def _get_alacarte_balance(self, user_id: int) -> int:
        """
        Get user's current a la carte minute balance.

        Delegates to UsageService for single source of truth.

        Returns:
            Current a la carte balance (excluding expired minutes)

        Note:
            - Consumption is tracked via negative UsageRecord.minutes
            - Balance reflects net of purchases/grants minus consumption
        """
        return await self.usage_service.get_alacarte_balance(user_id)

    async def _get_monthly_usage(self, user_id: int) -> int:
        """
        Calculate user's monthly audio generation usage.

        Delegates to UsageService for single source of truth.

        Returns:
            Total minutes consumed this billing period

        Note:
            - UsageService tracks consumption via usage_records table
            - Ensures consistency between quota enforcement and usage dashboard
        """
        return await self.usage_service.get_monthly_usage(user_id)

    async def check_single_episode_limit(self, user_id: int) -> dict[str, Any]:
        """
        Check if user can start a new episode generation (single episode limit).

        Args:
            user_id: User ID

        Returns:
            {
                "allowed": True/False,
                "reason": "Error message" (if not allowed),
                "processing_count": 1
            }

        Business Logic:
            - User can only have ONE episode in 'processing' status at a time
            - Prevents concurrent generation bypass
            - Episodes stuck in processing for more than EPISODE_PROCESSING_TIMEOUT_HOURS
              are considered stale and excluded from this check
            - Check: SELECT COUNT(*) FROM episodes WHERE user_id = ? AND status = 'processing'
                     AND updated_at > (now - timeout)

        Performance:
            - Query time: <5ms (indexed on podcast_id, status)
        """
        # Check for any "in-progress" episode statuses
        processing_statuses = [
            "script_generation",
            "audio_generation",
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
        ]

        # Calculate timeout threshold - episodes updated before this time are stale
        timeout_hours = settings.EPISODE_PROCESSING_TIMEOUT_HOURS
        stale_threshold = datetime.now(UTC) - timedelta(hours=timeout_hours)

        # Only count non-stale processing episodes
        stmt = (
            select(func.count(Episode.episode_id))
            .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
            .where(
                Podcast.user_id == user_id,
                Episode.status.in_(processing_statuses),
                Episode.updated_at > stale_threshold,  # Exclude stale episodes
            )
        )
        result = await self.db.execute(stmt)
        processing_count = result.scalar_one()

        if processing_count >= 1:
            return {
                "allowed": False,
                "reason": (
                    "You can only generate one episode at a time. "
                    "Please wait for your current episode to finish processing."
                ),
                "processing_count": processing_count,
            }

        return {
            "allowed": True,
            "processing_count": processing_count,
        }

    async def get_quota_summary(self, user_id: int) -> dict[str, Any]:
        """
        Get user's current quota usage summary.

        Returns:
            {
                "tier": str,
                "podcasts": {
                    "current": int,
                    "max": int | None
                },
                "monthly_minutes": {
                    "used": int,
                    "quota": int,
                    "remaining": int,
                    "percentage_used": float
                },
                "alacarte_minutes": int,
                "billing_period": {
                    "start": datetime,
                    "end": datetime
                }
            }
        """
        tier_name = await self.tier_service.get_user_tier(user_id)
        tier_config = await self.tier_service.get_user_tier_config(user_id)

        # Podcast count
        podcast_check = await self.can_create_podcast(user_id)

        # Monthly usage
        monthly_used = await self._get_monthly_usage(user_id)
        monthly_remaining = tier_config.monthly_minutes_quota - monthly_used
        percentage_used = (
            (monthly_used / tier_config.monthly_minutes_quota) * 100
            if tier_config.monthly_minutes_quota > 0
            else 0
        )

        # A la carte balance
        alacarte_minutes = await self._get_alacarte_balance(user_id)

        # Billing period
        if tier_name == "free":
            now = datetime.now(UTC)
            period_start = datetime(now.year, now.month, 1)
            period_end = (period_start + timedelta(days=32)).replace(day=1)
        else:
            stmt = select(Subscription).where(
                Subscription.user_id == user_id, Subscription.status == "active"
            )
            result = await self.db.execute(stmt)
            subscription = result.scalar_one_or_none()
            period_start = subscription.current_period_start if subscription else datetime.now(UTC)
            period_end = subscription.current_period_end if subscription else datetime.now(UTC)

        return {
            "tier": tier_name,
            "podcasts": {
                "current": podcast_check["current_count"],
                "max": podcast_check["max_allowed"],
            },
            "monthly_minutes": {
                "used": monthly_used,
                "quota": tier_config.monthly_minutes_quota,
                "remaining": monthly_remaining,
                "percentage_used": round(percentage_used, 1),
            },
            "alacarte_minutes": alacarte_minutes,
            "billing_period": {"start": period_start, "end": period_end},
        }
