"""
PricingService for F051 - Dynamic Pricing System.

Provides combined tier configuration and subscription pricing data
with server-side caching for performance optimization.
"""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import SubscriptionPlan, TierConfiguration
from app.schemas.pricing import (
    PricingInfo,
    PricingResponse,
    PricingTier,
    TierFeatures,
)

# Cache configuration
CACHE_TTL_MINUTES = 5


class PricingService:
    """
    Service for fetching combined tier and pricing data with caching.

    Provides a single source of truth for pricing information across
    the application by combining tier_configurations and subscription_plans.

    Cache Strategy:
    - Server-side in-memory cache with 5-minute TTL
    - Cache stores tier data only (not user context)
    - User tier is added per-request based on authentication

    Usage:
        service = PricingService()
        response = await service.get_pricing(db, current_user_tier="free")
    """

    def __init__(self) -> None:
        """Initialize PricingService with empty cache."""
        self._cache: PricingResponse | None = None
        self._cache_expires: datetime | None = None

    async def get_pricing(
        self,
        db: AsyncSession,
        current_user_tier: str | None = None
    ) -> PricingResponse:
        """
        Get combined tier and pricing data with caching.

        Args:
            db: Database session
            current_user_tier: Current user's tier name (None if unauthenticated)

        Returns:
            PricingResponse with all tiers and optional user context
        """
        # Check cache
        if self._is_cache_valid():
            return self._get_cached_response(current_user_tier)

        # Fetch fresh data
        tiers = await self._fetch_pricing_from_db(db)

        # Update cache
        self._update_cache(tiers)

        return PricingResponse(
            tiers=tiers,
            current_user_tier=current_user_tier
        )

    def invalidate_cache(self) -> None:
        """
        Manually invalidate pricing cache.

        Call this after admin updates to tier configurations or
        subscription plans to ensure fresh data is returned.
        """
        self._cache = None
        self._cache_expires = None

    def _is_cache_valid(self) -> bool:
        """
        Check if cache is valid and not expired.

        Returns:
            True if cache exists and hasn't expired, False otherwise
        """
        if self._cache is None or self._cache_expires is None:
            return False
        return datetime.now(UTC) < self._cache_expires

    def _get_cached_response(
        self,
        current_user_tier: str | None
    ) -> PricingResponse:
        """
        Return cached tiers with current user context.

        Args:
            current_user_tier: User's tier to include in response

        Returns:
            PricingResponse with cached tiers and user context
        """
        return PricingResponse(
            tiers=self._cache.tiers if self._cache else [],
            current_user_tier=current_user_tier
        )

    def _update_cache(self, tiers: list[PricingTier]) -> None:
        """
        Update cache with new tiers data.

        Args:
            tiers: List of pricing tiers to cache
        """
        self._cache = PricingResponse(tiers=tiers, current_user_tier=None)
        self._cache_expires = datetime.now(UTC) + timedelta(
            minutes=CACHE_TTL_MINUTES
        )

    async def _fetch_pricing_from_db(
        self,
        db: AsyncSession
    ) -> list[PricingTier]:
        """
        Fetch tier configurations with pricing from database.

        Performs two efficient queries:
        1. All active tier configurations
        2. All active subscription plans

        Then combines them in memory to avoid N+1 queries.

        Args:
            db: Database session

        Returns:
            List of PricingTier objects sorted by sort_order
        """
        # Query tier configurations
        tier_query = (
            select(TierConfiguration)
            .where(TierConfiguration.is_active == True)  # noqa: E712
            .order_by(TierConfiguration.sort_order)
        )
        tier_result = await db.execute(tier_query)
        tier_configs = tier_result.scalars().all()

        # Query subscription plans
        plan_query = (
            select(SubscriptionPlan)
            .where(SubscriptionPlan.is_active == True)  # noqa: E712
        )
        plan_result = await db.execute(plan_query)
        # Map plans by name (which matches tier_name in tier_configurations)
        plans_by_tier = {p.name: p for p in plan_result.scalars().all()}

        # Combine tier configs with pricing
        pricing_tiers = []
        for config in tier_configs:
            plan = plans_by_tier.get(config.tier_name)

            pricing_info = None
            if plan:
                pricing_info = PricingInfo(
                    price_cents=plan.price_cents,
                    currency=plan.currency,
                    billing_interval=plan.billing_interval,
                    stripe_price_id=plan.stripe_price_id
                )

            tier = PricingTier(
                tier_name=config.tier_name,
                display_name=config.display_name,
                description=config.description,
                monthly_minutes_quota=config.monthly_minutes_quota,
                max_podcasts=config.max_podcasts,
                max_episode_duration_minutes=config.max_episode_duration_minutes,
                retention_days=config.retention_days,
                features=TierFeatures(
                    can_publish_publicly=config.can_publish_publicly,
                    has_analytics=config.has_analytics,
                    has_youtube_integration=config.has_youtube_integration,
                    has_rss_feeds=config.has_rss_feeds
                ),
                pricing=pricing_info,
                is_highlighted=config.tier_name == "pro",  # Highlight Pro tier
                cta_text=self._get_cta_text(str(config.tier_name)),
                sort_order=config.sort_order
            )
            pricing_tiers.append(tier)

        return pricing_tiers

    def _get_cta_text(self, tier_name: str) -> str:
        """
        Get call-to-action text for tier.

        Args:
            tier_name: Internal tier identifier

        Returns:
            Appropriate CTA text for the tier
        """
        cta_map = {
            "free": "Get Started Free",
            "pro": "Upgrade to Pro",
            "creator": "Contact Sales",
        }
        return cta_map.get(tier_name, "Get Started")


# Singleton instance for use across the application
pricing_service = PricingService()
