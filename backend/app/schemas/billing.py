"""
Pydantic schemas for billing and subscription API endpoints.

Request and response models for F047 Stripe integration.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, ConfigDict


# ===================================================================
# Subscription Plan Schemas
# ===================================================================

class SubscriptionPlanResponse(BaseModel):
    """Subscription plan details (public endpoint)."""
    plan_id: UUID
    name: str
    display_name: str
    description: Optional[str] = None
    price_cents: int
    currency: str
    monthly_minutes: int
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class SubscriptionPlanListResponse(BaseModel):
    """List of available subscription plans."""
    plans: list[SubscriptionPlanResponse]


# ===================================================================
# Tier Configuration Schemas (F048)
# ===================================================================

class TierConfigurationBase(BaseModel):
    """Base tier configuration schema with shared fields."""
    tier_name: str = Field(..., min_length=1, max_length=50, description="Tier identifier (e.g., 'free', 'pro')")
    display_name: str = Field(..., min_length=1, max_length=100, description="Human-readable tier name")
    description: Optional[str] = Field(None, description="Tier description for marketing")
    monthly_minutes_quota: int = Field(..., ge=0, description="Monthly audio generation minutes")
    max_podcasts: Optional[int] = Field(None, ge=1, description="Max podcasts (NULL = unlimited)")
    max_episode_duration_minutes: int = Field(..., ge=1, description="Max single episode duration")
    retention_days: int = Field(..., ge=1, description="Episode retention period")
    can_publish_publicly: bool = Field(default=False, description="Feature gate: Public publishing")
    has_analytics: bool = Field(default=False, description="Feature gate: Analytics")
    has_youtube_integration: bool = Field(default=False, description="Feature gate: YouTube")
    has_rss_feeds: bool = Field(default=False, description="Feature gate: RSS feeds")
    is_active: bool = Field(default=True, description="Tier is active")
    sort_order: int = Field(default=0, ge=0, description="Display order")

    @field_validator("tier_name")
    @classmethod
    def tier_name_lowercase(cls, v: str) -> str:
        """Ensure tier name is lowercase."""
        return v.lower()


class TierConfigurationCreate(TierConfigurationBase):
    """Schema for creating tier configuration (admin only)."""
    pass


class TierConfigurationUpdate(BaseModel):
    """Schema for updating tier configuration (admin only)."""
    tier_name: Optional[str] = Field(None, min_length=1, max_length=50)
    display_name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    monthly_minutes_quota: Optional[int] = Field(None, ge=0)
    max_podcasts: Optional[int] = Field(None, ge=1)
    max_episode_duration_minutes: Optional[int] = Field(None, ge=1)
    retention_days: Optional[int] = Field(None, ge=1)
    can_publish_publicly: Optional[bool] = None
    has_analytics: Optional[bool] = None
    has_youtube_integration: Optional[bool] = None
    has_rss_feeds: Optional[bool] = None
    is_active: Optional[bool] = None
    sort_order: Optional[int] = Field(None, ge=0)

    @field_validator("tier_name")
    @classmethod
    def tier_name_lowercase(cls, v: Optional[str]) -> Optional[str]:
        """Ensure tier name is lowercase."""
        return v.lower() if v else None


class TierConfigurationResponse(TierConfigurationBase):
    """Schema for tier configuration response."""
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TierConfigurationListResponse(BaseModel):
    """List of tier configurations."""
    tiers: list[TierConfigurationResponse]


class UserTierResponse(BaseModel):
    """User's current tier with feature access details."""
    tier_name: str
    display_name: str
    monthly_minutes_quota: int
    max_podcasts: Optional[int]
    max_episode_duration_minutes: int
    retention_days: int
    can_publish_publicly: bool
    has_analytics: bool
    has_youtube_integration: bool
    has_rss_feeds: bool


class UserTierFeaturesResponse(BaseModel):
    """User's available features based on current tier."""
    tier: str
    features: dict[str, bool] = Field(
        ...,
        description="Feature access map (e.g., {'can_publish_publicly': true, 'has_analytics': true})"
    )
    quotas: dict[str, Optional[int]] = Field(
        ...,
        description="Quota limits (e.g., {'monthly_minutes': 240, 'max_podcasts': null})"
    )


# ===================================================================
# Subscription Schemas
# ===================================================================

class SubscriptionResponse(BaseModel):
    """User subscription details with plan information."""
    subscription_id: UUID
    user_id: UUID
    plan: SubscriptionPlanResponse
    status: str
    tier: str
    current_period_start: datetime
    current_period_end: datetime
    cancel_at_period_end: bool
    canceled_at: Optional[datetime] = None
    effective_price_cents: int
    stripe_subscription_id: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SubscriptionCreateRequest(BaseModel):
    """Request to create new subscription."""
    plan_id: UUID
    payment_method_id: str = Field(..., description="Stripe payment method ID (pm_xxxxx)")

    @field_validator('payment_method_id')
    @classmethod
    def validate_stripe_pm(cls, v: str) -> str:
        if not v.startswith('pm_'):
            raise ValueError('Invalid Stripe payment method ID format')
        return v


class SubscriptionCreateResponse(BaseModel):
    """Response after creating subscription."""
    subscription_id: UUID
    status: str
    tier: str
    current_period_start: datetime
    current_period_end: datetime
    stripe_subscription_id: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class SubscriptionCancelRequest(BaseModel):
    """Request to cancel subscription."""
    reason: Optional[str] = Field(None, description="Cancellation reason (optional)")


class SubscriptionCancelResponse(BaseModel):
    """Response after canceling subscription."""
    subscription_id: UUID
    status: str
    cancel_at_period_end: bool
    canceled_at: datetime
    access_until: datetime


class SubscriptionReactivateResponse(BaseModel):
    """Response after reactivating canceled subscription."""
    subscription_id: UUID
    status: str
    cancel_at_period_end: bool
    current_period_end: datetime


# ===================================================================
# Payment Method Schemas
# ===================================================================

class PaymentMethodResponse(BaseModel):
    """Payment method details (safe for display)."""
    payment_method_id: UUID
    payment_type: str
    card_brand: Optional[str] = None
    card_last4: Optional[str] = None
    card_exp_month: Optional[int] = None
    card_exp_year: Optional[int] = None
    is_default: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PaymentMethodListResponse(BaseModel):
    """List of user's payment methods."""
    payment_methods: list[PaymentMethodResponse]


class PaymentMethodAddRequest(BaseModel):
    """Request to add payment method."""
    stripe_payment_method_id: str = Field(..., description="Stripe payment method ID (pm_xxxxx)")

    @field_validator('stripe_payment_method_id')
    @classmethod
    def validate_stripe_pm(cls, v: str) -> str:
        if not v.startswith('pm_'):
            raise ValueError('Invalid Stripe payment method ID format')
        return v


class PaymentMethodAddResponse(BaseModel):
    """Response after adding payment method."""
    payment_method_id: UUID
    stripe_payment_method_id: str
    card_brand: Optional[str]
    card_last4: Optional[str]


class PaymentMethodSetDefaultResponse(BaseModel):
    """Response after setting default payment method."""
    payment_method_id: UUID
    is_default: bool


# ===================================================================
# Invoice Schemas
# ===================================================================

class InvoiceResponse(BaseModel):
    """Invoice details."""
    invoice_id: UUID
    stripe_invoice_id: str
    invoice_type: str
    amount_total_cents: int
    amount_subtotal_cents: int
    amount_tax_cents: int
    currency: str
    status: str
    period_start: Optional[datetime] = None
    period_end: Optional[datetime] = None
    paid_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InvoiceListResponse(BaseModel):
    """Paginated list of invoices."""
    invoices: list[InvoiceResponse]
    total: int
    limit: int
    offset: int


# ===================================================================
# A La Carte Minutes Schemas
# ===================================================================

class MinutePurchaseRequest(BaseModel):
    """Request to purchase a la carte minutes."""
    minutes: int = Field(..., ge=10, description="Number of minutes to purchase (minimum 10)")
    payment_method_id: str = Field(..., description="Stripe payment method ID (pm_xxxxx)")

    @field_validator('payment_method_id')
    @classmethod
    def validate_stripe_pm(cls, v: str) -> str:
        if not v.startswith('pm_'):
            raise ValueError('Invalid Stripe payment method ID format')
        return v


class MinutePurchaseResponse(BaseModel):
    """Response after purchasing minutes."""
    usage_record_id: UUID
    minutes: int
    amount_cents: int
    expires_at: datetime
    invoice_id: UUID
    stripe_invoice_id: str

    model_config = ConfigDict(from_attributes=True)


# ===================================================================
# Usage Record Schemas
# ===================================================================

class UsageRecordResponse(BaseModel):
    """Usage record details."""
    usage_record_id: UUID
    record_type: str
    minutes: int
    description: Optional[str] = None
    expires_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UsageSummaryResponse(BaseModel):
    """User's minute balance summary."""
    monthly_quota_minutes: int
    purchased_minutes: int
    consumed_minutes: int
    total_available_minutes: int
    current_period_start: datetime
    current_period_end: datetime


# ===================================================================
# Stripe Portal Schema
# ===================================================================

class PortalSessionRequest(BaseModel):
    """Request to create Stripe Customer Portal session."""
    return_url: str = Field(..., description="URL to redirect after portal session")


class PortalSessionResponse(BaseModel):
    """Response with portal session URL."""
    url: str = Field(..., description="Stripe Customer Portal session URL")


# ===================================================================
# Webhook Schemas
# ===================================================================

class StripeWebhookEventResponse(BaseModel):
    """Webhook event details (for admin/debugging)."""
    webhook_event_id: UUID
    stripe_event_id: str
    event_type: str
    api_version: Optional[str]
    processed: bool
    processing_error: Optional[str] = None
    processed_at: Optional[datetime] = None
    received_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ===================================================================
# Admin Schemas
# ===================================================================

class RefundRequest(BaseModel):
    """Admin request to process refund."""
    user_id: UUID
    invoice_id: UUID
    reason: str = Field(..., description="Refund reason")


class RefundResponse(BaseModel):
    """Response after processing refund."""
    refund_id: str  # Stripe refund ID
    amount_cents: int
    status: str


class SubscriptionAdjustmentRequest(BaseModel):
    """Admin request to manually adjust subscription."""
    user_id: UUID
    action: str = Field(..., description="Action: 'upgrade', 'downgrade', 'cancel', 'extend'")
    plan_id: Optional[UUID] = None
    reason: str = Field(..., description="Reason for adjustment")


class SubscriptionAdjustmentResponse(BaseModel):
    """Response after subscription adjustment."""
    subscription_id: UUID
    status: str
    tier: str
    message: str


# ===================================================================
# Error Response Schema
# ===================================================================

class StripeErrorResponse(BaseModel):
    """Standardized error response for Stripe-related errors."""
    detail: str
    error_code: Optional[str] = None
    stripe_error: Optional[dict] = None
