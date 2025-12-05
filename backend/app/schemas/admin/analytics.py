"""
Pydantic schemas for admin analytics endpoints (DD-F005 Phase 5).

These schemas define request and response structures for:
- LLM cost analytics
- Episode statistics
- RSS health monitoring
- User activity analytics
"""

from datetime import date as Date
from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel

# ============================================================================
# Enums
# ============================================================================


class DateRangeFilter(str, Enum):
    """Date range filter options for analytics."""

    TODAY = "today"
    THREE_DAYS = "3days"
    SEVEN_DAYS = "7days"
    THIRTY_DAYS = "30days"
    CUSTOM = "custom"


# ============================================================================
# LLM Cost Analytics Schemas
# ============================================================================


class ProviderCostBreakdown(BaseModel):
    """Cost breakdown for a single LLM provider."""

    provider: str = Field(..., description="Provider name (ollama/openai/anthropic)")
    request_count: int = Field(..., description="Number of requests")
    total_input_tokens: int = Field(..., description="Total input tokens")
    total_output_tokens: int = Field(..., description="Total output tokens")
    total_tokens: int = Field(..., description="Total tokens (input + output)")
    total_cost: Decimal = Field(..., description="Total cost in USD")
    average_cost_per_request: Decimal = Field(..., description="Average cost per request")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "provider": "openai",
                "requestCount": 150,
                "totalInputTokens": 300000,
                "totalOutputTokens": 45000,
                "totalTokens": 345000,
                "totalCost": "11.70",
                "averageCostPerRequest": "0.078",
            }
        },
    )


class LLMCostsResponse(BaseModel):
    """Response schema for LLM costs analytics."""

    costs_by_provider: list[ProviderCostBreakdown] = Field(
        ..., description="Cost breakdown by provider"
    )
    total_cost: Decimal = Field(..., description="Total cost across all providers")
    total_requests: int = Field(..., description="Total number of requests")
    total_tokens: int = Field(..., description="Total tokens used")
    date_range: str = Field(..., description="Date range filter applied")
    period_start: Date | None = Field(None, description="Start date of analysis period")
    period_end: Date | None = Field(None, description="End date of analysis period")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "costsByProvider": [
                    {"provider": "ollama", "requestCount": 500, "totalCost": "0.00"}
                ],
                "totalCost": "23.45",
                "totalRequests": 1000,
                "totalTokens": 1500000,
                "dateRange": "30days",
                "periodStart": "2025-10-08",
                "periodEnd": "2025-11-07",
            }
        },
    )


# ============================================================================
# Episode Statistics Schemas
# ============================================================================


class EpisodeStatusCount(BaseModel):
    """Episode count by status."""

    status: str = Field(..., description="Episode status")
    count: int = Field(..., description="Number of episodes with this status")
    percentage: float = Field(..., description="Percentage of total episodes")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={"example": {"status": "completed", "count": 850, "percentage": 85.0}},
    )


class EpisodeStatisticsResponse(BaseModel):
    """Response schema for episode statistics."""

    total_episodes: int = Field(..., description="Total number of episodes")
    status_breakdown: list[EpisodeStatusCount] = Field(..., description="Episodes by status")
    success_rate: float = Field(..., description="Percentage of successfully completed episodes")
    average_generation_time_minutes: float = Field(
        ..., description="Average generation time in minutes"
    )
    date_range: str = Field(..., description="Date range filter applied")
    period_start: Date | None = Field(None, description="Start date of analysis period")
    period_end: Date | None = Field(None, description="End date of analysis period")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "totalEpisodes": 1000,
                "statusBreakdown": [
                    {"status": "completed", "count": 850, "percentage": 85.0},
                    {"status": "failed", "count": 50, "percentage": 5.0},
                    {"status": "pending", "count": 100, "percentage": 10.0},
                ],
                "successRate": 94.4,
                "averageGenerationTimeMinutes": 12.5,
                "dateRange": "30days",
            }
        },
    )


# ============================================================================
# RSS Health Monitoring Schemas
# ============================================================================


class RSSSourceHealth(BaseModel):
    """Health metrics for a single RSS source."""

    source_id: int = Field(..., description="RSS source ID")
    source_name: str = Field(..., description="RSS source name")
    source_url: str = Field(..., description="RSS feed URL")
    is_stale: bool = Field(..., description="True if not fetched in 48+ hours")
    last_fetch: datetime | None = Field(None, description="Last successful fetch timestamp")
    total_fetch_jobs: int = Field(..., description="Total number of fetch jobs")
    successful_fetches: int = Field(..., description="Number of successful fetches")
    failed_fetches: int = Field(..., description="Number of failed fetches")
    fetch_success_rate: float = Field(..., description="Success rate percentage")
    total_articles_fetched: int = Field(..., description="Total articles fetched")
    average_articles_per_fetch: float = Field(..., description="Average articles per fetch")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "sourceId": 1,
                "sourceName": "Tech News",
                "sourceUrl": "https://example.com/feed.xml",
                "isStale": False,
                "lastFetch": "2025-11-07T10:00:00Z",
                "totalFetchJobs": 100,
                "successfulFetches": 98,
                "failedFetches": 2,
                "fetchSuccessRate": 98.0,
                "totalArticlesFetched": 980,
                "averageArticlesPerFetch": 9.8,
            }
        },
    )


class RSSHealthResponse(BaseModel):
    """Response schema for RSS health monitoring."""

    total_sources: int = Field(..., description="Total number of RSS sources")
    active_sources: int = Field(..., description="Number of recently active sources")
    stale_sources: int = Field(
        ..., description="Number of stale sources (not fetched in 48+ hours)"
    )
    overall_fetch_success_rate: float = Field(
        ..., description="Overall fetch success rate percentage"
    )
    source_stats: list[RSSSourceHealth] = Field(..., description="Per-source health statistics")
    date_range: str = Field(..., description="Date range filter applied")
    period_start: Date | None = Field(None, description="Start date of analysis period")
    period_end: Date | None = Field(None, description="End date of analysis period")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "totalSources": 50,
                "activeSources": 48,
                "staleSources": 2,
                "overallFetchSuccessRate": 96.5,
                "sourceStats": [],
                "dateRange": "30days",
            }
        },
    )


# ============================================================================
# User Activity Analytics Schemas
# ============================================================================


class UserGrowthDataPoint(BaseModel):
    """Single data point in user growth time series."""

    date: Date = Field(..., description="Date of data point")
    count: int = Field(..., description="Cumulative user count at this date")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={"example": {"date": "2025-11-07", "count": 1250}},
    )


class UserActivityResponse(BaseModel):
    """Response schema for user activity analytics."""

    total_users: int = Field(..., description="Total number of registered users")
    active_users_today: int = Field(..., description="Users active in last 24 hours")
    active_users_7days: int = Field(..., description="Users active in last 7 days")
    active_users_30days: int = Field(..., description="Users active in last 30 days")
    new_users_today: int = Field(..., description="New users registered today")
    new_users_7days: int = Field(..., description="New users in last 7 days")
    new_users_30days: int = Field(..., description="New users in last 30 days")
    user_growth_data: list[UserGrowthDataPoint] = Field(..., description="User growth time series")
    date_range: str = Field(..., description="Date range filter applied")
    period_start: Date | None = Field(None, description="Start date of analysis period")
    period_end: Date | None = Field(None, description="End date of analysis period")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "totalUsers": 1250,
                "activeUsersToday": 87,
                "activeUsers7days": 234,
                "activeUsers30days": 567,
                "newUsersToday": 12,
                "newUsers7days": 45,
                "newUsers30days": 123,
                "userGrowthData": [
                    {"date": "2025-11-01", "count": 1180},
                    {"date": "2025-11-07", "count": 1250},
                ],
                "dateRange": "30days",
            }
        },
    )


# ============================================================================
# CSV Export Request Schema
# ============================================================================


class CSVExportRequest(BaseModel):
    """Request schema for CSV export functionality."""

    export: str = Field(..., description="Export format (csv)")

    @field_validator("export")
    @classmethod
    def validate_export_format(cls, v: str) -> str:
        """Validate export format is 'csv'."""
        if v != "csv":
            raise ValueError("Only 'csv' export format is supported")
        return v
