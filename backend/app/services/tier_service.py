"""
TierService: Tier determination and feature access checking.

Handles:
- User tier determination from active subscriptions
- Feature access validation
- Tier configuration retrieval
"""

from datetime import datetime
from typing import Any, cast

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import Subscription, TierConfiguration


class TierService:
    """Service for tier determination and feature access checking."""

    def __init__(self, db: AsyncSession):
        """
        Initialize TierService.

        Args:
            db: Async database session
        """
        self.db = db

    async def get_user_tier(self, user_id: int) -> str:
        """
        Determine user's current tier based on active subscription.

        Logic:
        1. Query subscriptions for user_id
        2. Find subscription with status='active' AND current_period_end > now()
        3. Return subscription.tier if found, else 'free'

        Args:
            user_id: User ID to check

        Returns:
            Tier name: 'free', 'pro', or 'creator'

        Performance:
            - Query time: ~10ms (indexed on user_id + status)
            - Result cached at request level
        """
        stmt = (
            select(Subscription)
            .where(
                Subscription.user_id == user_id,
                Subscription.status == "active",
                Subscription.current_period_end > datetime.utcnow(),
            )
            .limit(1)
        )

        result = await self.db.execute(stmt)
        subscription = result.scalar_one_or_none()

        if subscription:
            return cast(str, subscription.tier)  # 'pro' or 'creator'
        else:
            return "free"  # Default tier

    async def get_tier_config(self, tier_name: str) -> TierConfiguration | None:
        """
        Fetch tier configuration for a given tier.

        Args:
            tier_name: Tier name ('free', 'pro', 'creator')

        Returns:
            TierConfiguration object or None if not found
        """
        stmt = select(TierConfiguration).where(
            TierConfiguration.tier_name == tier_name, TierConfiguration.is_active
        )

        result = await self.db.execute(stmt)
        return cast(TierConfiguration | None, result.scalar_one_or_none())

    async def get_user_tier_config(self, user_id: int) -> TierConfiguration:
        """
        Get user's current tier configuration.

        Args:
            user_id: User ID

        Returns:
            TierConfiguration object

        Raises:
            ValueError: If tier configuration not found (should never happen)
        """
        tier_name = await self.get_user_tier(user_id)
        tier_config = await self.get_tier_config(tier_name)

        if not tier_config:
            raise ValueError(f"Tier configuration not found for tier: {tier_name}")

        return tier_config

    async def check_feature_access(self, user_id: int, feature: str) -> bool:
        """
        Check if user has access to a specific feature.

        Args:
            user_id: User ID
            feature: Feature name (e.g., 'can_publish_publicly', 'has_analytics')

        Returns:
            True if user has access, False otherwise

        Example:
            has_access = await tier_service.check_feature_access(
                user_id=123,
                feature='can_publish_publicly'
            )
        """
        tier_config = await self.get_user_tier_config(user_id)
        return getattr(tier_config, feature, False)

    async def get_all_tiers(self) -> list[TierConfiguration]:
        """
        Get all active tier configurations for pricing page.

        Returns:
            List of TierConfiguration objects ordered by sort_order
        """
        stmt = (
            select(TierConfiguration)
            .where(TierConfiguration.is_active)
            .order_by(TierConfiguration.sort_order)
        )

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_tier_comparison(self) -> dict[str, Any]:
        """
        Get tier comparison data for pricing page.

        Returns:
            Dictionary with tier details and feature matrix

        Example Response:
        {
            "tiers": [
                {
                    "tier_name": "free",
                    "display_name": "Free Tier",
                    "monthly_minutes_quota": 30,
                    "features": {
                        "can_publish_publicly": false,
                        "has_analytics": false
                    }
                },
                ...
            ]
        }
        """
        tiers = await self.get_all_tiers()

        tier_data = []
        for tier in tiers:
            tier_data.append(
                {
                    "tier_name": tier.tier_name,
                    "display_name": tier.display_name,
                    "description": tier.description,
                    "monthly_minutes_quota": tier.monthly_minutes_quota,
                    "max_podcasts": tier.max_podcasts,
                    "max_episode_duration_minutes": tier.max_episode_duration_minutes,
                    "retention_days": tier.retention_days,
                    "features": {
                        "can_publish_publicly": tier.can_publish_publicly,
                        "has_analytics": tier.has_analytics,
                        "has_youtube_integration": tier.has_youtube_integration,
                        "has_rss_feeds": tier.has_rss_feeds,
                    },
                }
            )

        return {"tiers": tier_data}
