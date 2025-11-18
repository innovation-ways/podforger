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
