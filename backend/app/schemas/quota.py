"""
Pydantic schemas for quota API endpoints (F049).

Defines request/response models for quota checking, usage tracking,
and admin quota management.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class QuotaCheckResponse(BaseModel):
    """Response for quota pre-check endpoint."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )

    allowed: bool = Field(..., description="Whether generation is allowed")
    will_use_alacarte: bool = Field(..., description="Whether a la carte minutes will be used")
    remaining_monthly_minutes: int = Field(..., description="Remaining monthly quota minutes")
    remaining_alacarte_minutes: int = Field(..., description="Remaining a la carte minutes")
    reason: str | None = Field(None, description="Error reason if not allowed")


class BillingPeriodInfo(BaseModel):
    """Billing period information."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )

    start: datetime = Field(..., description="Billing period start date")
    end: datetime = Field(..., description="Billing period end date")


class UsageSummaryResponse(BaseModel):
    """Response for user usage summary endpoint."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "tier": "pro",
                "monthly_quota": 240,
                "monthly_used": 120,
                "monthly_remaining": 120,
                "alacarte_balance": 60,
                "total_available": 180,
                "billing_period": {
                    "start": "2025-11-01T00:00:00Z",
                    "end": "2025-12-01T00:00:00Z"
                },
                "percentage_used": 50.0
            }
        }
    )

    tier: str = Field(..., description="User's current tier")
    monthly_quota: int = Field(..., description="Total monthly minutes quota")
    monthly_used: int = Field(..., description="Minutes used this billing period")
    monthly_remaining: int = Field(..., description="Minutes remaining this period")
    alacarte_balance: int = Field(..., description="A la carte minutes balance")
    total_available: int = Field(..., description="Total available minutes")
    billing_period: BillingPeriodInfo = Field(..., description="Current billing period")
    percentage_used: float = Field(..., description="Percentage of monthly quota used")


class ManualGrantRequest(BaseModel):
    """Request for manual minute grant (admin only)."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "minutes": 60,
                "reason": "Compensation for TTS downtime on 2025-11-15",
                "expires_at": None
            }
        }
    )

    minutes: int = Field(..., ge=1, le=10000, description="Minutes to grant")
    reason: str = Field(..., min_length=10, max_length=500, description="Admin reason for grant")
    expires_at: datetime | None = Field(None, description="Expiration date (null = monthly quota type)")


class ManualGrantResponse(BaseModel):
    """Response for manual minute grant."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "usage_record_id": 12345,
                "user_id": 789,
                "minutes": 60,
                "record_type": "manual_grant",
                "expires_at": None,
                "granted_by": "admin@podforger.com",
                "reason": "Compensation for TTS downtime"
            }
        }
    )

    usage_record_id: int = Field(..., description="Created usage record ID")
    user_id: int = Field(..., description="User ID")
    minutes: int = Field(..., description="Minutes granted")
    record_type: str = Field(..., description="Record type (manual_grant)")
    expires_at: datetime | None = Field(..., description="Expiration date")
    granted_by: str = Field(..., description="Admin email who granted")
    reason: str = Field(..., description="Admin reason")


class TopConsumer(BaseModel):
    """Top consumer analytics data."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )

    user_id: str = Field(..., description="User ID")
    email: str = Field(..., description="User email")
    total_consumed_minutes: int = Field(..., description="Total minutes consumed this month")
    episodes_generated: int = Field(..., description="Number of episodes generated")


class UsageAnalyticsResponse(BaseModel):
    """Response for admin usage analytics."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "topConsumers": [
                    {
                        "userId": "user-123",
                        "email": "user@example.com",
                        "totalConsumedMinutes": 500,
                        "episodesGenerated": 20
                    }
                ],
                "quotaExhaustionRate": 15.5,
                "totalTtsCostEstimateCents": 10000,
                "alacartePurchaseCount": 50,
                "alacarteRevenueCents": 2500
            }
        }
    )

    top_consumers: list[TopConsumer] = Field(..., description="Top 10 consumers this month")
    quota_exhaustion_rate: float = Field(..., description="% of users who hit 100% quota")
    total_tts_cost_estimate_cents: int = Field(..., description="Total TTS cost estimate in cents")
    alacarte_purchase_count: int = Field(..., description="A la carte purchase count this month")
    alacarte_revenue_cents: int = Field(..., description="A la carte revenue in cents")


class ConsumptionHistoryRecord(BaseModel):
    """Single consumption history record."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )

    usage_record_id: int
    episode_id: int | None
    minutes: int
    description: str
    created_at: datetime


class ConsumptionHistoryResponse(BaseModel):
    """Response for consumption history endpoint."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )

    records: list[ConsumptionHistoryRecord] = Field(..., description="Consumption history records")
    total_count: int = Field(..., description="Total records available")
    offset: int = Field(..., description="Current offset")
    limit: int = Field(..., description="Current limit")


class QuotaBalanceResponse(BaseModel):
    """Response for quota balance endpoint."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "monthly_quota": 240,
                "monthly_used": 120,
                "monthly_remaining": 120,
                "alacarte_balance": 60,
                "total_available": 180,
                "billing_period_start": "2025-11-01T00:00:00Z",
                "billing_period_end": "2025-12-01T00:00:00Z"
            }
        }
    )

    monthly_quota: int = Field(..., description="Total monthly minutes quota")
    monthly_used: int = Field(..., description="Minutes used this billing period")
    monthly_remaining: int = Field(..., description="Minutes remaining this period")
    alacarte_balance: int = Field(..., description="A la carte minutes balance")
    total_available: int = Field(..., description="Total available minutes (monthly + a la carte)")
    billing_period_start: datetime = Field(..., description="Current billing period start")
    billing_period_end: datetime = Field(..., description="Current billing period end")


class ExpiringMinute(BaseModel):
    """Single expiring minute record."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )

    usage_record_id: int = Field(..., description="Usage record ID")
    minutes: int = Field(..., description="Minutes that will expire")
    expires_at: datetime = Field(..., description="Expiration date")
    days_until_expiry: int = Field(..., description="Days until expiration")
    description: str = Field(..., description="Description of the grant/purchase")


class ExpiringMinutesResponse(BaseModel):
    """Response for expiring minutes endpoint."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "expiring_soon": [
                    {
                        "usage_record_id": 123,
                        "minutes": 60,
                        "expires_at": "2025-12-01T00:00:00Z",
                        "days_until_expiry": 5,
                        "description": "Purchased 60 minutes"
                    }
                ],
                "total_expiring_minutes": 60
            }
        }
    )

    expiring_soon: list[ExpiringMinute] = Field(..., description="Minutes expiring within 30 days")
    total_expiring_minutes: int = Field(..., description="Total minutes expiring soon")
