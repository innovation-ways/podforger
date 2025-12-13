"""
Pydantic schemas for tier-related API endpoints.

Includes request/response models for tier comparison, user tier info,
and downgrade previews.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class TierFeatures(BaseModel):
    """Tier feature flags."""
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True
    )

    can_publish_publicly: bool
    has_analytics: bool
    has_youtube_integration: bool
    has_rss_feeds: bool


class TierDetails(BaseModel):
    """Tier configuration details."""
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True
    )

    tier_name: str
    display_name: str
    description: str | None = None
    monthly_minutes_quota: int
    max_podcasts: int | None = None
    max_episode_duration_minutes: int
    retention_days: int
    features: TierFeatures


class TierComparisonResponse(BaseModel):
    """Response for tier comparison endpoint."""
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True
    )

    tiers: list[TierDetails]


class PodcastQuota(BaseModel):
    """Podcast quota information."""
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True
    )

    current: int
    max: int | None = None


class MonthlyMinutesQuota(BaseModel):
    """Monthly minutes quota information."""
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True
    )

    used: int
    quota: int
    remaining: int
    percentage_used: float


class BillingPeriod(BaseModel):
    """Billing period information."""
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True
    )

    start: datetime
    end: datetime


class UserTierResponse(BaseModel):
    """Response for user tier endpoint."""
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True
    )

    tier: str
    tier_display_name: str
    podcasts: PodcastQuota
    monthly_minutes: MonthlyMinutesQuota
    alacarte_minutes: int
    billing_period: BillingPeriod
    billing_interval: str  # F082: 'month' or 'year'
    features: TierFeatures


class AffectedPodcast(BaseModel):
    """Podcast affected by downgrade."""
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True
    )

    id: int
    name: str
    created_at: datetime
    is_public: bool
    will_be_readonly: bool
    will_be_unpublished: bool


class DowngradePreviewResponse(BaseModel):
    """Response for downgrade preview endpoint."""
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True
    )

    current_tier: str
    target_tier: str
    affected_podcasts: list[AffectedPodcast]
    total_affected: int
