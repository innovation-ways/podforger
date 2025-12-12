"""
Pricing API endpoints for F051 - Dynamic Pricing System.

Provides public endpoint for combined tier configuration and pricing data.
F089: Added upgrade-options endpoint for authenticated users.
"""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_optional_current_user
from app.core.database import get_db
from datetime import datetime, timezone

from app.models.billing import Subscription, SubscriptionPlan, TierConfiguration
from app.models.user import User
from app.schemas.pricing import (
    EligiblePlan,
    PricingResponse,
    UpgradeFeatures,
    UpgradeOptionsResponse,
    UpgradePricingInfo,
)
from app.services.pricing_service import pricing_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/pricing", tags=["Pricing"])


@router.get(
    "",
    response_model=PricingResponse,
    summary="Get pricing information",
    description="""
    Returns combined tier configuration and pricing data.
    Public endpoint - authentication optional for user context.

    **Response includes:**
    - All active tiers with quotas and features
    - Subscription pricing from database
    - Current user's tier (if authenticated)

    **Caching:**
    - Server-side: 5 minute TTL
    - Client recommendation: 1 hour staleTime
    """,
    responses={
        200: {
            "description": "Pricing data",
            "model": PricingResponse,
        },
        500: {
            "description": "Internal server error",
        },
    },
)
async def get_pricing(
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user)
) -> PricingResponse:
    """
    Get pricing information for all tiers.

    Public endpoint - authentication optional for user context.
    Returns all active tiers with their quotas, features, and pricing.
    """
    user_tier = None
    if current_user:
        # Query subscription separately to avoid lazy-loading issues
        # This prevents MissingGreenlet errors when accessing relationships
        result = await db.execute(
            select(Subscription).where(Subscription.user_id == current_user.user_id)
        )
        subscription = result.scalar_one_or_none()

        # F089-FIX: Check subscription is active AND not expired
        now = datetime.now(timezone.utc)
        if (
            subscription
            and subscription.status == "active"
            and subscription.current_period_end > now
        ):
            user_tier = subscription.tier
        else:
            user_tier = "free"

    return await pricing_service.get_pricing(db, user_tier)


# ===================================================================
# F089: Upgrade Options Endpoint
# ===================================================================


@router.get(
    "/upgrade-options",
    response_model=UpgradeOptionsResponse,
    summary="Get upgrade-eligible plans",
    description="""
    Returns plans that the authenticated user can upgrade to.

    **Business Logic:**
    - Returns tiers with sort_order > current tier's sort_order
    - Includes both monthly and annual pricing variants
    - Calculates annual savings automatically

    **Response includes:**
    - Current tier info
    - List of eligible upgrade plans with features and pricing
    """,
    responses={
        200: {
            "description": "Upgrade options",
            "model": UpgradeOptionsResponse,
        },
        401: {
            "description": "Not authenticated",
        },
    },
)
async def get_upgrade_options(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UpgradeOptionsResponse:
    """
    Get upgrade-eligible plans for authenticated user.

    F089: Returns plans with higher sort_order than user's current tier.
    Includes monthly and annual pricing with savings calculation.

    Args:
        db: Database session
        current_user: Authenticated user

    Returns:
        UpgradeOptionsResponse with current tier and eligible plans
    """
    # Get user's current subscription and tier
    subscription_result = await db.execute(
        select(Subscription).where(Subscription.user_id == current_user.user_id)
    )
    subscription = subscription_result.scalar_one_or_none()

    # Check if subscription exists AND is active AND not expired
    # F089-FIX: An expired subscription should not grant tier benefits
    now = datetime.now(timezone.utc)
    if (
        subscription
        and subscription.status == "active"
        and subscription.current_period_end > now
    ):
        current_tier = subscription.tier
    else:
        current_tier = "free"

    # Get current tier configuration
    tier_config_result = await db.execute(
        select(TierConfiguration).where(
            TierConfiguration.tier_name == current_tier,
            TierConfiguration.is_active == True,  # noqa: E712
        )
    )
    current_tier_config = tier_config_result.scalar_one_or_none()

    if not current_tier_config:
        # Fallback for free tier without explicit config
        current_sort_order = 1
    else:
        current_sort_order = current_tier_config.sort_order

    # Get all active tier configurations with higher sort_order
    eligible_tiers_result = await db.execute(
        select(TierConfiguration)
        .where(
            TierConfiguration.is_active == True,  # noqa: E712
            TierConfiguration.sort_order > current_sort_order,
        )
        .order_by(TierConfiguration.sort_order)
    )
    eligible_tier_configs = eligible_tiers_result.scalars().all()

    # Get all active subscription plans
    plans_result = await db.execute(
        select(SubscriptionPlan).where(SubscriptionPlan.is_active == True)  # noqa: E712
    )
    all_plans = list(plans_result.scalars().all())

    # Group plans by tier name and billing interval
    plans_by_tier: dict[str, dict[str, SubscriptionPlan]] = {}
    for plan in all_plans:
        # Normalize tier name by removing _monthly/_annual suffixes
        tier_name = plan.name.replace("_monthly", "").replace("_annual", "").lower()
        if tier_name not in plans_by_tier:
            plans_by_tier[tier_name] = {}
        plans_by_tier[tier_name][plan.billing_interval] = plan

    # Build eligible plans list
    eligible_plans: list[EligiblePlan] = []

    for tier_config in eligible_tier_configs:
        tier_name_key = tier_config.tier_name.lower()
        tier_plans = plans_by_tier.get(tier_name_key, {})

        monthly_plan = tier_plans.get("month")
        annual_plan = tier_plans.get("year")

        # Skip tiers without any plans
        if not monthly_plan:
            logger.warning(f"No monthly plan found for tier: {tier_config.tier_name}")
            continue

        # Build monthly pricing info
        monthly_pricing = UpgradePricingInfo(
            plan_id=monthly_plan.plan_id,
            price_cents=monthly_plan.price_cents,
            billing_interval="month",
        )

        # Build annual pricing info with savings calculation
        annual_pricing = None
        if annual_plan:
            yearly_if_monthly = monthly_plan.price_cents * 12
            savings_cents = yearly_if_monthly - annual_plan.price_cents
            savings_percent = int((savings_cents / yearly_if_monthly) * 100) if yearly_if_monthly > 0 else 0
            monthly_cost_cents = annual_plan.price_cents // 12

            annual_pricing = UpgradePricingInfo(
                plan_id=annual_plan.plan_id,
                price_cents=annual_plan.price_cents,
                billing_interval="year",
                monthly_cost_cents=monthly_cost_cents,
                savings_percent=savings_percent,
            )

        # Build features
        features = UpgradeFeatures(
            monthly_minutes_quota=tier_config.monthly_minutes_quota,
            max_podcasts=tier_config.max_podcasts,
            max_episode_duration_minutes=tier_config.max_episode_duration_minutes,
            retention_days=tier_config.retention_days,
            can_publish_publicly=tier_config.can_publish_publicly,
            has_analytics=tier_config.has_analytics,
        )

        eligible_plans.append(
            EligiblePlan(
                tier_name=tier_config.tier_name,
                display_name=tier_config.display_name,
                sort_order=tier_config.sort_order,
                monthly_pricing=monthly_pricing,
                annual_pricing=annual_pricing,
                features=features,
            )
        )

    return UpgradeOptionsResponse(
        current_tier=current_tier,
        current_sort_order=current_sort_order,
        eligible_plans=eligible_plans,
    )
