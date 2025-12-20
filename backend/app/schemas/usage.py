"""
Pydantic schemas for Usage History API (F094).

Provides schemas for displaying user usage history including:
- Timeline of usage events (purchases, consumption, grants, expirations)
- Running balance after each event
- Summary of current month activity
- Expiring soon notifications

All schemas use camelCase serialization for frontend compatibility.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

# =============================================================================
# Event Metadata Schemas
# =============================================================================


class UsageEventMetadata(BaseModel):
    """
    Optional metadata for usage events.

    Contains context-specific information depending on event type:
    - consumption: episode_id, episode_title
    - purchase: package_name, invoice_id
    - monthly_quota: tier
    - manual_grant: (uses description field)
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )

    episode_id: int | None = None
    episode_title: str | None = None
    package_name: str | None = None
    invoice_id: int | None = None
    tier: str | None = None


# =============================================================================
# Usage Event Schemas
# =============================================================================


class UsageHistoryEvent(BaseModel):
    """
    Single usage history event in the timeline.

    Represents one entry in the usage history with:
    - Event type and direction (positive/negative minutes)
    - Historical running balance at that point in time
    - Human-readable description
    - Optional metadata for event-specific context
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )

    id: int = Field(..., description="Unique event ID (usage_record_id)")
    type: Literal[
        "monthly_quota", "purchase", "consumption", "expired", "manual_grant"
    ] = Field(..., description="Type of usage event")
    minutes: int = Field(
        ..., description="Minutes change (positive for credits, negative for consumption)"
    )
    balance_after: int = Field(
        ..., description="Running balance after this event (historical)"
    )
    description: str = Field(..., description="Human-readable event description")
    created_at: datetime = Field(..., description="When the event occurred")
    metadata: UsageEventMetadata | None = Field(
        None, description="Event-specific context data"
    )


# =============================================================================
# Summary Schemas
# =============================================================================


class ThisMonthSummary(BaseModel):
    """
    Summary of current billing period activity.

    Shows episodes generated and total minutes consumed this month.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )

    episodes_generated: int = Field(
        ..., description="Number of episodes created this billing period"
    )
    minutes_used: int = Field(
        ..., description="Total minutes consumed this billing period"
    )


class ExpiringSoonSummary(BaseModel):
    """
    Information about soonest expiring minutes.

    Displayed as a warning card when package minutes are expiring within 30 days.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )

    minutes: int = Field(..., description="Remaining minutes in expiring package")
    package_name: str = Field(..., description="Name of the expiring package")
    days_until_expiry: int = Field(..., description="Days until expiration")
    expires_at: datetime = Field(..., description="Exact expiration timestamp")


class UsageSummary(BaseModel):
    """
    Combined usage summary section.

    Contains this month's activity stats and optional expiring soon warning.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )

    this_month: ThisMonthSummary = Field(
        ..., description="Current billing period statistics"
    )
    expiring_soon: ExpiringSoonSummary | None = Field(
        None, description="Soonest expiring package (if any within 30 days)"
    )


# =============================================================================
# Pagination Schema
# =============================================================================


class UsagePagination(BaseModel):
    """
    Cursor-based pagination info for infinite scroll.

    Uses usage_record_id as cursor for efficient keyset pagination.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )

    has_more: bool = Field(..., description="Whether more events exist after this page")
    next_cursor: str | None = Field(
        None, description="Cursor for next page (usage_record_id)"
    )


# =============================================================================
# Response Schema
# =============================================================================


class UsageHistoryResponse(BaseModel):
    """
    Complete response for GET /api/v1/usage/history endpoint.

    Contains:
    - events: Paginated list of usage events (newest first)
    - summary: This month stats and expiring soon warning
    - pagination: Cursor info for infinite scroll
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )

    events: list[UsageHistoryEvent] = Field(
        ..., description="Usage events in descending chronological order"
    )
    summary: UsageSummary = Field(
        ..., description="Summary cards data (this month + expiring soon)"
    )
    pagination: UsagePagination = Field(
        ..., description="Pagination info for infinite scroll"
    )
