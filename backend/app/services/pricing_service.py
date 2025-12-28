"""
PricingService for F051 - Dynamic Pricing System.

Provides combined tier configuration and subscription pricing data
with server-side caching for performance optimization.

F082: Added plan grouping for monthly/annual variants and savings calculation.
"""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import SubscriptionPlan, TierConfiguration
from app.schemas.pricing import (
    AnnualPricingInfo,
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
        F082: Groups plans by plan_group_id for monthly/annual variants.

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
        plans = list(plan_result.scalars().all())

        # F082: Group plans by plan_group_id and billing_interval
        plan_groups = self._group_plans_by_group_id(plans)

        # Also create a lookup by tier name for backward compatibility
        # Try to find monthly plans by tier name or by matching _monthly suffix
        plans_by_tier: dict[str, SubscriptionPlan] = {}
        for plan in plans:
            if plan.billing_interval == "month":
                # Map both the raw name and the tier name (without _monthly suffix)
                plans_by_tier[plan.name] = plan
                if plan.name.endswith("_monthly"):
                    base_name = plan.name.rsplit("_monthly", 1)[0]
                    plans_by_tier[base_name] = plan

        # Combine tier configs with pricing
        pricing_tiers = []
        for config in tier_configs:
            # Find the monthly plan for this tier
            plan = plans_by_tier.get(config.tier_name)

            pricing_info = None
            annual_pricing_info = None

            if plan:
                pricing_info = PricingInfo(
                    price_cents=plan.price_cents,
                    currency=plan.currency,
                    billing_interval=plan.billing_interval,
                    stripe_price_id=plan.stripe_price_id,
                    plan_group_id=plan.plan_group_id,
                )

                # F082: Find annual variant via plan_group_id
                if plan.plan_group_id is not None:
                    annual_pricing_info = self._get_annual_pricing(
                        plan, plan_groups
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
                annual_pricing=annual_pricing_info,
                is_highlighted=config.tier_name == "pro",  # Highlight Pro tier
                cta_text=self._get_cta_text(str(config.tier_name)),
                sort_order=config.sort_order
            )
            pricing_tiers.append(tier)

        return pricing_tiers

    def _group_plans_by_group_id(
        self,
        plans: list[SubscriptionPlan]
    ) -> dict[int, dict[str, SubscriptionPlan]]:
        """
        Group plans by plan_group_id with billing_interval as key.

        F082: Creates a lookup structure for finding monthly/annual variants.

        Args:
            plans: List of subscription plans

        Returns:
            Dict mapping plan_group_id -> {billing_interval: plan}
        """
        groups: dict[int, dict[str, SubscriptionPlan]] = {}

        for plan in plans:
            if plan.plan_group_id is not None:
                if plan.plan_group_id not in groups:
                    groups[plan.plan_group_id] = {}
                groups[plan.plan_group_id][plan.billing_interval] = plan

        return groups

    def _get_annual_pricing(
        self,
        monthly_plan: SubscriptionPlan,
        plan_groups: dict[int, dict[str, SubscriptionPlan]]
    ) -> AnnualPricingInfo | None:
        """
        Get annual pricing info for a monthly plan if it exists.

        F082: Finds the annual variant and calculates savings.

        Args:
            monthly_plan: The monthly subscription plan
            plan_groups: Grouped plans by plan_group_id

        Returns:
            AnnualPricingInfo if annual variant exists, None otherwise
        """
        if monthly_plan.plan_group_id is None:
            return None

        group = plan_groups.get(monthly_plan.plan_group_id, {})
        annual_plan = group.get("year")

        if annual_plan is None:
            return None

        # Calculate savings
        savings_percent, savings_cents = self._calculate_annual_savings(
            monthly_plan.price_cents,
            annual_plan.price_cents
        )

        # Calculate monthly equivalent cost
        monthly_cost_cents = annual_plan.price_cents // 12

        return AnnualPricingInfo(
            price_cents=annual_plan.price_cents,
            currency=annual_plan.currency,
            billing_interval="year",
            stripe_price_id=annual_plan.stripe_price_id,
            plan_group_id=annual_plan.plan_group_id,
            monthly_cost_cents=monthly_cost_cents,
            savings_percent=savings_percent,
            savings_cents=savings_cents,
        )

    def _calculate_annual_savings(
        self,
        monthly_price: int,
        annual_price: int
    ) -> tuple[int, int]:
        """
        Calculate savings for annual vs monthly billing.

        F082: Returns percentage and absolute savings.

        Args:
            monthly_price: Monthly plan price in cents
            annual_price: Annual plan price in cents

        Returns:
            Tuple of (savings_percent, savings_cents)
        """
        yearly_if_monthly = monthly_price * 12
        savings_cents = yearly_if_monthly - annual_price

        if yearly_if_monthly > 0:
            savings_percent = int((savings_cents / yearly_if_monthly) * 100)
        else:
            savings_percent = 0

        return savings_percent, savings_cents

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

    async def apply_discount(
        self,
        original_cents: int,
        discount_type: str,
        discount_value: int | float,
    ) -> int:
        """
        Apply discount to original price.

        Args:
            original_cents: Original price in cents
            discount_type: "percentage" or "fixed"
            discount_value: Discount amount (percent or cents)

        Returns:
            Discounted price in cents (minimum 0)
        """
        if discount_type == "percentage":
            # Convert percentage to decimal (20 -> 0.20)
            discount_decimal = float(discount_value) / 100
            discounted = int(original_cents * (1 - discount_decimal))
        elif discount_type == "fixed":
            discounted = original_cents - int(discount_value)
        else:
            discounted = original_cents

        # Ensure result is not negative
        return max(0, discounted)

    async def get_annual_discount(
        self,
        monthly_plan: SubscriptionPlan,
        annual_plan: SubscriptionPlan,
    ) -> dict[str, int | float]:
        """
        Calculate annual billing discount compared to monthly.

        Args:
            monthly_plan: Monthly subscription plan
            annual_plan: Annual subscription plan

        Returns:
            Dict with savings_cents (int) and savings_percent (float)
        """
        yearly_if_monthly = monthly_plan.price_cents * 12
        savings_cents = yearly_if_monthly - annual_plan.price_cents

        if yearly_if_monthly > 0:
            savings_percent = (savings_cents / yearly_if_monthly) * 100
        else:
            savings_percent = 0.0

        return {
            "savings_cents": savings_cents,
            "savings_percent": savings_percent,
        }

    async def calculate_proration(
        self,
        price_cents: int,
        days_in_period: int,
        days_remaining: int,
    ) -> int:
        """
        Calculate prorated price based on remaining days.

        Args:
            price_cents: Full period price in cents
            days_in_period: Total days in billing period
            days_remaining: Days remaining in period

        Returns:
            Prorated price in cents
        """
        if days_in_period <= 0:
            return 0

        proration_ratio = days_remaining / days_in_period
        return int(price_cents * proration_ratio)

    async def calculate_upgrade_proration(
        self,
        current_plan: SubscriptionPlan,
        new_plan: SubscriptionPlan,
        days_remaining: int,
        days_in_period: int,
    ) -> dict[str, int]:
        """
        Calculate proration for plan upgrade.

        Args:
            current_plan: Current subscription plan
            new_plan: Target subscription plan
            days_remaining: Days remaining in current period
            days_in_period: Total days in billing period

        Returns:
            Dict with credit_cents, charge_cents, and net_cents
        """
        # Credit for unused portion of current plan
        credit_cents = await self.calculate_proration(
            current_plan.price_cents,
            days_in_period,
            days_remaining,
        )

        # Charge for new plan (prorated)
        charge_cents = await self.calculate_proration(
            new_plan.price_cents,
            days_in_period,
            days_remaining,
        )

        net_cents = charge_cents - credit_cents

        return {
            "credit_cents": credit_cents,
            "charge_cents": charge_cents,
            "net_cents": net_cents,
        }

    async def compare_plans(
        self,
        current_plan: SubscriptionPlan,
        target_plan: SubscriptionPlan,
    ) -> dict:
        """
        Compare two subscription plans.

        Args:
            current_plan: Current subscription plan
            target_plan: Target subscription plan

        Returns:
            Dict with comparison details
        """
        price_difference_cents = target_plan.price_cents - current_plan.price_cents
        minutes_difference = (
            target_plan.monthly_minutes - current_plan.monthly_minutes
        )

        is_upgrade = price_difference_cents > 0
        interval_change = (
            current_plan.billing_interval != target_plan.billing_interval
        )

        result = {
            "is_upgrade": is_upgrade,
            "price_difference_cents": price_difference_cents,
            "minutes_difference": minutes_difference,
            "interval_change": interval_change,
            "current_interval": current_plan.billing_interval,
            "target_interval": target_plan.billing_interval,
        }

        # Calculate annual savings if comparing monthly to annual
        if (
            current_plan.billing_interval == "month"
            and target_plan.billing_interval == "year"
        ):
            yearly_if_monthly = current_plan.price_cents * 12
            savings = yearly_if_monthly - target_plan.price_cents
            result["annual_savings_cents"] = savings

        return result

    async def validate_price(
        self,
        price_cents: int,
        allow_zero: bool = True
    ) -> bool:
        """
        Validate that a price value is acceptable.

        Args:
            price_cents: Price in cents to validate
            allow_zero: Whether zero is considered valid (default True for free tier)

        Returns:
            True if price is valid, False otherwise
        """
        if allow_zero:
            return price_cents >= 0
        else:
            return price_cents > 0

    async def validate_discount(
        self,
        discount_type: str,
        discount_value: int | float
    ) -> bool:
        """
        Validate discount value is within acceptable bounds.

        Args:
            discount_type: Type of discount ("percentage" or "fixed")
            discount_value: Discount value to validate

        Returns:
            True if discount is valid, False otherwise
        """
        if discount_type == "percentage":
            return 0 <= discount_value <= 100
        elif discount_type == "fixed":
            return discount_value >= 0
        else:
            return False

    async def format_price(self, price_cents: int) -> str:
        """
        Format price in cents as a dollar string.

        Args:
            price_cents: Price in cents

        Returns:
            Formatted price string (e.g., "$29.99" or "Free")
        """
        if price_cents == 0:
            return "Free"

        dollars = price_cents / 100
        return f"${dollars:.2f}"

    async def format_savings(
        self,
        savings_cents: int,
        original_cents: int
    ) -> str:
        """
        Format savings as a percentage string.

        Args:
            savings_cents: Amount saved in cents
            original_cents: Original price in cents

        Returns:
            Formatted savings string (e.g., "Save 17%")
        """
        if original_cents == 0:
            return "Save 0%"

        percentage = int((savings_cents / original_cents) * 100)
        return f"Save {percentage}%"

    async def get_tier_pricing(self, db: AsyncSession) -> list[dict]:
        """
        Get all subscription plans as list of dicts with pricing information.

        Args:
            db: Database session

        Returns:
            List of dicts with plan info including name, billing_interval, price_display
        """
        # Query all active subscription plans
        plan_query = (
            select(SubscriptionPlan)
            .where(SubscriptionPlan.is_active == True)  # noqa: E712
        )
        plan_result = await db.execute(plan_query)
        plans = list(plan_result.scalars().all())

        # Convert plans to dict format
        pricing_list = []
        for plan in plans:
            price_display = await self.format_price(plan.price_cents)
            pricing_list.append({
                "name": plan.name,
                "display_name": plan.display_name,
                "price_cents": plan.price_cents,
                "monthly_minutes": plan.monthly_minutes,
                "billing_interval": plan.billing_interval,
                "price_display": price_display,
            })

        return pricing_list

    async def calculate_price_per_minute(self, plan: SubscriptionPlan) -> float:
        """
        Calculate price per minute for a subscription plan.

        Args:
            plan: Subscription plan

        Returns:
            Price per minute as float (0 for free tier)
        """
        if plan.price_cents == 0 or plan.monthly_minutes == 0:
            return 0.0
        return plan.price_cents / plan.monthly_minutes

    async def calculate_annual_equivalent(self, monthly_plan: SubscriptionPlan) -> int:
        """
        Calculate annual equivalent price for a monthly plan.

        Args:
            monthly_plan: Monthly subscription plan

        Returns:
            Annual price in cents (monthly * 12)
        """
        return monthly_plan.price_cents * 12

    async def calculate_monthly_equivalent(self, annual_plan: SubscriptionPlan) -> int:
        """
        Calculate monthly equivalent price for an annual plan.

        Args:
            annual_plan: Annual subscription plan

        Returns:
            Monthly price in cents (annual // 12)
        """
        return annual_plan.price_cents // 12


# Singleton instance for use across the application
pricing_service = PricingService()
