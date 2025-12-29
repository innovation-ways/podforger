"""Admin API schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class GrantProRequest(BaseModel):
    """Request to grant free Pro access."""

    duration_months: int = Field(..., ge=1, le=12, description="Duration in months (1-12)")
    reason: str = Field(..., min_length=1, max_length=500, description="Reason for granting access")


class GrantProResponse(BaseModel):
    """Response after granting Pro access."""

    subscription_id: int
    user_id: int
    tier: str
    granted_until: datetime
    reason: str

    model_config = ConfigDict(from_attributes=True)


class ExtendSubscriptionRequest(BaseModel):
    """Request to extend subscription."""

    extend_months: int = Field(..., ge=1, le=12, description="Months to extend (1-12)")


class ExtendSubscriptionResponse(BaseModel):
    """Response after extending subscription."""

    subscription_id: int
    new_period_end: datetime
    extended_months: int

    model_config = ConfigDict(from_attributes=True)


__all__ = [
    "GrantProRequest",
    "GrantProResponse",
    "ExtendSubscriptionRequest",
    "ExtendSubscriptionResponse",
]
