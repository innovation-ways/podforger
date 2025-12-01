"""
Pydantic schemas for pricing API (F051 - Dynamic Pricing System).

Provides combined tier configuration and subscription pricing data.
All schemas use camelCase serialization for frontend compatibility.
"""


from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class PricingInfo(BaseModel):
    """
    Subscription pricing information from subscription_plans table.

    Contains pricing details including Stripe integration IDs.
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
