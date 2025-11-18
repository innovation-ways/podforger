"""
Pydantic schemas for tier-related API endpoints.

Includes request/response models for tier comparison, user tier info,
and downgrade previews.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class TierFeatures(BaseModel):
    """Tier feature flags."""
    can_publish_publicly: bool
    has_analytics: bool
    has_youtube_integration: bool
    has_rss_feeds: bool


class TierDetails(BaseModel):
    """Tier configuration details."""
    tier_name: str
    display_name: str
    description: Optional[str] = None
    monthly_minutes_quota: int
    max_podcasts: Optional[int] = None
    max_episode_duration_minutes: int
    retention_days: int
    features: TierFeatures

    class Config:
        from_attributes = True


class TierComparisonResponse(BaseModel):
    """Response for tier comparison endpoint."""
    tiers: List[TierDetails]


class PodcastQuota(BaseModel):
    """Podcast quota information."""
    current: int
    max: Optional[int] = None


class MonthlyMinutesQuota(BaseModel):
    """Monthly minutes quota information."""
    used: int
    quota: int
    remaining: int
    percentage_used: float


class BillingPeriod(BaseModel):
    """Billing period information."""
    start: datetime
    end: datetime


class UserTierResponse(BaseModel):
    """Response for user tier endpoint."""
    tier: str
    tier_display_name: str
    podcasts: PodcastQuota
    monthly_minutes: MonthlyMinutesQuota
    alacarte_minutes: int
    billing_period: BillingPeriod
    features: TierFeatures


class AffectedPodcast(BaseModel):
    """Podcast affected by downgrade."""
    id: int
    name: str
    created_at: datetime
    is_public: bool
    will_be_readonly: bool
    will_be_unpublished: bool

    class Config:
        from_attributes = True


class DowngradePreviewResponse(BaseModel):
    """Response for downgrade preview endpoint."""
    current_tier: str
    target_tier: str
    affected_podcasts: List[AffectedPodcast]
    total_affected: int
