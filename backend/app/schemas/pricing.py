"""
Pydantic schemas for pricing API (F051 - Dynamic Pricing System).

Provides combined tier configuration and subscription pricing data.
All schemas use camelCase serialization for frontend compatibility.

F082: Added AnnualPricingInfo for annual subscription variants.
"""


from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class PricingInfo(BaseModel):
    """
    Subscription pricing information from subscription_plans table.

    Contains pricing details including Stripe integration IDs.
    F082: Added plan_group_id for monthly/annual variant linking.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True
    )

    price_cents: int
    currency: str = "USD"
    billing_interval: str = "month"  # 'month' or 'year'
    stripe_price_id: str | None = None
    plan_group_id: int | None = None  # F082: Groups monthly/annual variants


class AnnualPricingInfo(BaseModel):
    """
    Annual pricing variant with savings calculation (F082).

    Contains annual pricing details with calculated savings vs monthly.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True
    )

    price_cents: int
    currency: str = "USD"
    billing_interval: str = "year"
    stripe_price_id: str | None = None
    plan_group_id: int
    monthly_cost_cents: int  # price_cents / 12 (rounded)
    savings_percent: int  # e.g., 17 for 17% savings
    savings_cents: int  # e.g., 2000 for $20 savings


class TierFeatures(BaseModel):
    """
    Tier feature flags from tier_configurations table.

    Boolean flags indicating which features are available for each tier.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True
    )

    can_publish_publicly: bool
    has_analytics: bool
    has_youtube_integration: bool
    has_rss_feeds: bool


class PricingTier(BaseModel):
    """
    Combined tier configuration with pricing information.

    Merges data from tier_configurations and subscription_plans tables.
    F082: Added annual_pricing for annual subscription variants.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True
    )

    tier_name: str
    display_name: str
    description: str | None = None
    monthly_minutes_quota: int
    max_podcasts: int | None = None  # None = unlimited
    max_episode_duration_minutes: int
    retention_days: int
    features: TierFeatures
    pricing: PricingInfo | None = None  # None for tiers without paid plans
    annual_pricing: AnnualPricingInfo | None = None  # F082: Annual variant
    is_highlighted: bool = False
    cta_text: str
    sort_order: int


class PricingResponse(BaseModel):
    """
    API response for GET /api/v1/pricing endpoint.

    Contains all active tiers with their pricing and optional user context.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True
    )

    tiers: list[PricingTier]
    current_user_tier: str | None = None  # None if unauthenticated


# ===================================================================
# F089: Upgrade Options Schemas
# ===================================================================


class UpgradePricingInfo(BaseModel):
    """
    Pricing information for a plan variant (F089).

    Used in upgrade options to show monthly/annual pricing.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True
    )

    plan_id: int
    price_cents: int
    billing_interval: str  # 'month' or 'year'
    monthly_cost_cents: int | None = None  # For annual: price_cents / 12
    savings_percent: int | None = None  # For annual: % savings vs monthly


class UpgradeFeatures(BaseModel):
    """
    Feature set for a tier (F089).

    Subset of tier configuration focused on upgrade comparison.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True
    )

    monthly_minutes_quota: int
    max_podcasts: int | None = None  # None = unlimited
    max_episode_duration_minutes: int
    retention_days: int
    can_publish_publicly: bool
    has_analytics: bool


class EligiblePlan(BaseModel):
    """
    An eligible upgrade plan with pricing and features (F089).

    Represents a tier that the user can upgrade to.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True
    )

    tier_name: str
    display_name: str
    sort_order: int
    monthly_pricing: UpgradePricingInfo
    annual_pricing: UpgradePricingInfo | None = None
    features: UpgradeFeatures


class UpgradeOptionsResponse(BaseModel):
    """
    API response for GET /api/v1/pricing/upgrade-options endpoint (F089).

    Contains current tier info and list of eligible upgrade plans.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True
    )

    current_tier: str
    current_sort_order: int
    eligible_plans: list[EligiblePlan]
