"""
Pydantic schemas for billing and subscription API endpoints.

Request and response models for F047 Stripe integration.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.constants import (
    MAX_ACTION_LENGTH,
    MAX_CURRENCY_LENGTH,
    MAX_DESCRIPTION_LENGTH,
    MAX_REASON_LENGTH,
    MAX_STATUS_LENGTH,
    MAX_STRIPE_ID_LENGTH,
    MAX_TIER_LENGTH,
    MAX_TITLE_LENGTH,
    MAX_TYPE_LENGTH,
    MAX_URL_LENGTH,
)

# ===================================================================
# Subscription Plan Schemas
# ===================================================================


class SubscriptionPlanResponse(BaseModel):
    """Subscription plan details (public endpoint)."""

    plan_id: int
    name: str = Field(..., max_length=MAX_TITLE_LENGTH)
    display_name: str = Field(..., max_length=MAX_TITLE_LENGTH)
    description: str | None = Field(None, max_length=MAX_DESCRIPTION_LENGTH)
    price_cents: int
    currency: str = Field(..., max_length=MAX_CURRENCY_LENGTH)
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

    tier_name: str = Field(
        ..., min_length=1, max_length=MAX_TIER_LENGTH, description="Tier identifier (e.g., 'free', 'pro')"
    )
    display_name: str = Field(
        ..., min_length=1, max_length=MAX_TITLE_LENGTH, description="Human-readable tier name"
    )
    description: str | None = Field(None, max_length=MAX_DESCRIPTION_LENGTH, description="Tier description for marketing")
    monthly_minutes_quota: int = Field(..., ge=0, description="Monthly audio generation minutes")
    max_podcasts: int | None = Field(None, ge=1, description="Max podcasts (NULL = unlimited)")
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

    tier_name: str | None = Field(None, min_length=1, max_length=MAX_TIER_LENGTH)
    display_name: str | None = Field(None, min_length=1, max_length=MAX_TITLE_LENGTH)
    description: str | None = Field(None, max_length=MAX_DESCRIPTION_LENGTH)
    monthly_minutes_quota: int | None = Field(None, ge=0)
    max_podcasts: int | None = Field(None, ge=1)
    max_episode_duration_minutes: int | None = Field(None, ge=1)
    retention_days: int | None = Field(None, ge=1)
    can_publish_publicly: bool | None = None
    has_analytics: bool | None = None
    has_youtube_integration: bool | None = None
    has_rss_feeds: bool | None = None
    is_active: bool | None = None
    sort_order: int | None = Field(None, ge=0)

    @field_validator("tier_name")
    @classmethod
    def tier_name_lowercase(cls, v: str | None) -> str | None:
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
    max_podcasts: int | None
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
        description="Feature access map (e.g., {'can_publish_publicly': true, 'has_analytics': true})",
    )
    quotas: dict[str, int | None] = Field(
        ..., description="Quota limits (e.g., {'monthly_minutes': 240, 'max_podcasts': null})"
    )


# ===================================================================
# Subscription Schemas
# ===================================================================


class SubscriptionResponse(BaseModel):
    """User subscription details with plan information."""

    subscription_id: int
    user_id: int
    plan: SubscriptionPlanResponse
    status: str = Field(..., max_length=MAX_STATUS_LENGTH)
    tier: str = Field(..., max_length=MAX_TIER_LENGTH)
    current_period_start: datetime
    current_period_end: datetime
    cancel_at_period_end: bool
    canceled_at: datetime | None = None
    effective_price_cents: int
    stripe_subscription_id: str | None = Field(None, max_length=MAX_STRIPE_ID_LENGTH)
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SubscriptionCreateRequest(BaseModel):
    """Request to create new subscription."""

    plan_id: int
    payment_method_id: str = Field(..., max_length=MAX_STRIPE_ID_LENGTH, description="Stripe payment method ID (pm_xxxxx)")

    @field_validator("payment_method_id")
    @classmethod
    def validate_stripe_pm(cls, v: str) -> str:
        if not v.startswith("pm_"):
            raise ValueError("Invalid Stripe payment method ID format")
        return v


class SubscriptionCreateResponse(BaseModel):
    """Response after creating subscription."""

    subscription_id: int
    status: str = Field(..., max_length=MAX_STATUS_LENGTH)
    tier: str = Field(..., max_length=MAX_TIER_LENGTH)
    current_period_start: datetime
    current_period_end: datetime
    stripe_subscription_id: str | None = Field(None, max_length=MAX_STRIPE_ID_LENGTH)

    model_config = ConfigDict(from_attributes=True)


class SubscriptionCancelRequest(BaseModel):
    """Request to cancel subscription."""

    reason: str | None = Field(None, max_length=MAX_REASON_LENGTH, description="Cancellation reason (optional)")


class SubscriptionCancelResponse(BaseModel):
    """Response after canceling subscription."""

    subscription_id: int
    status: str = Field(..., max_length=MAX_STATUS_LENGTH)
    cancel_at_period_end: bool
    canceled_at: datetime
    access_until: datetime


class SubscriptionReactivateResponse(BaseModel):
    """Response after reactivating canceled subscription."""

    subscription_id: int
    status: str = Field(..., max_length=MAX_STATUS_LENGTH)
    cancel_at_period_end: bool
    current_period_end: datetime


# F082: Switch Interval Schemas
class SwitchIntervalRequest(BaseModel):
    """Request to switch billing interval (F082)."""

    target_interval: str = Field(..., description="Target billing interval: 'month' or 'year'")

    @field_validator("target_interval")
    @classmethod
    def validate_interval(cls, v: str) -> str:
        if v not in ("month", "year"):
            raise ValueError("Invalid interval. Must be 'month' or 'year'")
        return v


class SwitchIntervalResponse(BaseModel):
    """
    Response for interval switch (F082).

    IMPORTANT: The `database_updated` and `webhook_pending` fields indicate
    that the switch has been initiated via Stripe API but the database
    has NOT been updated yet. The webhook will complete the database update
    after payment is confirmed.
    """

    success: bool
    message: str
    # For immediate switches (monthly→annual)
    stripe_status: str | None = Field(None, description="Stripe subscription status")
    payment_status: str | None = Field(None, description="Payment/invoice status")
    invoice_id: str | None = Field(None, description="Stripe invoice ID if created")
    amount_due_cents: int | None = Field(None, description="Amount due for upgrade")
    # For scheduled switches (annual→monthly)
    effective_date: datetime | None = Field(None, description="When the switch takes effect")
    schedule_id: str | None = Field(None, description="Stripe schedule ID for scheduled switches")
    # Common fields
    new_price_cents: int
    new_interval: str
    # Status flags - CRITICAL for frontend
    database_updated: bool = Field(
        False, description="Whether database was updated (False = waiting for webhook)"
    )
    webhook_pending: bool = Field(
        True, description="Whether webhook is expected to complete the update"
    )


# ===================================================================
# Payment Method Schemas
# ===================================================================


class PaymentMethodResponse(BaseModel):
    """Payment method details (safe for display)."""

    payment_method_id: int
    payment_type: str = Field(..., max_length=MAX_TYPE_LENGTH)
    card_brand: str | None = Field(None, max_length=MAX_TYPE_LENGTH)
    card_last4: str | None = Field(None, max_length=4)
    card_exp_month: int | None = None
    card_exp_year: int | None = None
    is_default: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PaymentMethodListResponse(BaseModel):
    """List of user's payment methods."""

    payment_methods: list[PaymentMethodResponse]


class PaymentMethodAddRequest(BaseModel):
    """Request to add payment method."""

    stripe_payment_method_id: str = Field(..., max_length=MAX_STRIPE_ID_LENGTH, description="Stripe payment method ID (pm_xxxxx)")

    @field_validator("stripe_payment_method_id")
    @classmethod
    def validate_stripe_pm(cls, v: str) -> str:
        if not v.startswith("pm_"):
            raise ValueError("Invalid Stripe payment method ID format")
        return v


class PaymentMethodAddResponse(BaseModel):
    """Response after adding payment method."""

    payment_method_id: int
    stripe_payment_method_id: str = Field(..., max_length=MAX_STRIPE_ID_LENGTH)
    card_brand: str | None = Field(None, max_length=MAX_TYPE_LENGTH)
    card_last4: str | None = Field(None, max_length=4)


class PaymentMethodSetDefaultResponse(BaseModel):
    """Response after setting default payment method."""

    payment_method_id: int
    is_default: bool


# ===================================================================
# Invoice Schemas
# ===================================================================


class InvoiceResponse(BaseModel):
    """Invoice details."""

    invoice_id: int
    stripe_invoice_id: str = Field(..., max_length=MAX_STRIPE_ID_LENGTH)
    invoice_type: str = Field(..., max_length=MAX_TYPE_LENGTH)
    amount_total_cents: int
    amount_subtotal_cents: int
    amount_tax_cents: int
    currency: str = Field(..., max_length=MAX_CURRENCY_LENGTH)
    status: str = Field(..., max_length=MAX_STATUS_LENGTH)
    period_start: datetime | None = None
    period_end: datetime | None = None
    paid_at: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InvoiceListResponse(BaseModel):
    """Paginated list of invoices."""

    invoices: list[InvoiceResponse]
    total: int
    limit: int
    offset: int


# ===================================================================
# Minute Package Schemas (F084)
# ===================================================================


class MinutePackageResponse(BaseModel):
    """Minute package details for frontend display."""

    package_id: int
    name: str = Field(..., max_length=MAX_TITLE_LENGTH)
    display_name: str = Field(..., max_length=MAX_TITLE_LENGTH)
    description: str | None = Field(None, max_length=MAX_DESCRIPTION_LENGTH)
    minutes: int
    price_cents: int
    price_display: str = Field(..., max_length=MAX_TYPE_LENGTH)
    currency: str = Field(..., max_length=MAX_CURRENCY_LENGTH)
    savings_percent: int | None = None
    is_popular: bool
    expires_months: int
    sort_order: int

    model_config = ConfigDict(from_attributes=True)


class MinutePackageListResponse(BaseModel):
    """List of available minute packages."""

    packages: list[MinutePackageResponse]


class PackageCheckoutRequest(BaseModel):
    """Request to create checkout session for package purchase."""

    success_url: str = Field(..., max_length=MAX_URL_LENGTH, description="URL to redirect after successful payment")
    cancel_url: str = Field(..., max_length=MAX_URL_LENGTH, description="URL to redirect if payment cancelled")


class PackageCheckoutResponse(BaseModel):
    """Response with Stripe Checkout session URL."""

    checkout_url: str = Field(..., max_length=MAX_URL_LENGTH, description="Stripe Checkout session URL")
    session_id: str = Field(..., max_length=MAX_STRIPE_ID_LENGTH, description="Stripe session ID for tracking")


# ===================================================================
# A La Carte Minutes Schemas (DEPRECATED - use Minute Packages F084)
# ===================================================================


class MinutePurchaseRequest(BaseModel):
    """Request to purchase a la carte minutes."""

    minutes: int = Field(..., ge=10, description="Number of minutes to purchase (minimum 10)")
    payment_method_id: str = Field(..., max_length=MAX_STRIPE_ID_LENGTH, description="Stripe payment method ID (pm_xxxxx)")

    @field_validator("payment_method_id")
    @classmethod
    def validate_stripe_pm(cls, v: str) -> str:
        if not v.startswith("pm_"):
            raise ValueError("Invalid Stripe payment method ID format")
        return v


class MinutePurchaseResponse(BaseModel):
    """Response after purchasing minutes."""

    usage_record_id: int
    minutes: int
    amount_cents: int
    expires_at: datetime
    invoice_id: int
    stripe_invoice_id: str = Field(..., max_length=MAX_STRIPE_ID_LENGTH)

    model_config = ConfigDict(from_attributes=True)


# ===================================================================
# Usage Record Schemas
# ===================================================================


class UsageRecordResponse(BaseModel):
    """Usage record details."""

    usage_record_id: int
    record_type: str = Field(..., max_length=MAX_TYPE_LENGTH)
    minutes: int
    description: str | None = Field(None, max_length=MAX_DESCRIPTION_LENGTH)
    expires_at: datetime | None = None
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

    return_url: str = Field(..., max_length=MAX_URL_LENGTH, description="URL to redirect after portal session")


class PortalSessionResponse(BaseModel):
    """Response with portal session URL."""

    url: str = Field(..., max_length=MAX_URL_LENGTH, description="Stripe Customer Portal session URL")


# ===================================================================
# Webhook Schemas
# ===================================================================


class StripeWebhookEventResponse(BaseModel):
    """Webhook event details (for admin/debugging)."""

    webhook_event_id: int
    stripe_event_id: str = Field(..., max_length=MAX_STRIPE_ID_LENGTH)
    event_type: str = Field(..., max_length=MAX_TYPE_LENGTH)
    api_version: str | None = Field(None, max_length=MAX_TYPE_LENGTH)
    processed: bool
    processing_error: str | None = Field(None, max_length=MAX_DESCRIPTION_LENGTH)
    processed_at: datetime | None = None
    received_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ===================================================================
# Admin Schemas
# ===================================================================


class RefundRequest(BaseModel):
    """Admin request to process refund."""

    user_id: int
    invoice_id: int
    reason: str = Field(..., max_length=MAX_REASON_LENGTH, description="Refund reason")


class RefundResponse(BaseModel):
    """Response after processing refund."""

    refund_id: str = Field(..., max_length=MAX_STRIPE_ID_LENGTH)  # Stripe refund ID
    amount_cents: int
    status: str = Field(..., max_length=MAX_STATUS_LENGTH)


class SubscriptionAdjustmentRequest(BaseModel):
    """Admin request to manually adjust subscription."""

    user_id: int
    action: str = Field(..., max_length=MAX_ACTION_LENGTH, description="Action: 'upgrade', 'downgrade', 'cancel', 'extend'")
    plan_id: int | None = None
    reason: str = Field(..., max_length=MAX_REASON_LENGTH, description="Reason for adjustment")


class SubscriptionAdjustmentResponse(BaseModel):
    """Response after subscription adjustment."""

    subscription_id: int
    status: str = Field(..., max_length=MAX_STATUS_LENGTH)
    tier: str = Field(..., max_length=MAX_TIER_LENGTH)
    message: str = Field(..., max_length=MAX_DESCRIPTION_LENGTH)


# ===================================================================
# Error Response Schema
# ===================================================================


class StripeErrorResponse(BaseModel):
    """Standardized error response for Stripe-related errors."""

    detail: str = Field(..., max_length=MAX_DESCRIPTION_LENGTH)
    error_code: str | None = Field(None, max_length=MAX_TYPE_LENGTH)
    stripe_error: dict | None = None


# ===================================================================
# F089: Subscription Checkout Schemas
# ===================================================================


class SubscriptionCheckoutRequest(BaseModel):
    """
    Request for subscription checkout session (F089).

    Creates a Stripe Checkout session for subscription upgrade.
    Uses Stripe Checkout (not Elements) for consistent UX with minute packages.
    """

    plan_id: int = Field(..., gt=0, description="Plan ID to subscribe to")
    billing_interval: str = Field(
        default="month",
        description="Billing interval: 'month' or 'year'",
    )
    success_url: str = Field(..., max_length=MAX_URL_LENGTH, description="URL after successful payment")
    cancel_url: str = Field(..., max_length=MAX_URL_LENGTH, description="URL if checkout cancelled")

    @field_validator("billing_interval")
    @classmethod
    def validate_billing_interval(cls, v: str) -> str:
        """Validate billing interval is month or year."""
        if v not in ("month", "year"):
            raise ValueError("billing_interval must be 'month' or 'year'")
        return v

    @field_validator("success_url", "cancel_url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        """Validate URL format."""
        if not v.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "plan_id": 2,
                "billing_interval": "month",
                "success_url": "https://app.podforger.com/dashboard/settings/billing?success=true",
                "cancel_url": "https://app.podforger.com/dashboard/upgrade?cancelled=true",
            }
        }
    )


class SubscriptionCheckoutResponse(BaseModel):
    """
    Response with Stripe Checkout URL (F089).

    Contains the Stripe-hosted checkout page URL for redirect.
    """

    checkout_url: str = Field(..., max_length=MAX_URL_LENGTH, description="Stripe Checkout URL to redirect to")
    session_id: str = Field(..., max_length=MAX_STRIPE_ID_LENGTH, description="Stripe Checkout Session ID")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "checkout_url": "https://checkout.stripe.com/pay/cs_test_xxx",
                "session_id": "cs_test_xxx",
            }
        }
    )
