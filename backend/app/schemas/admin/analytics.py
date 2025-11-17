"""
Pydantic schemas for admin analytics endpoints (DD-F005 Phase 5).

These schemas define request and response structures for:
- LLM cost analytics
- Episode statistics
- RSS health monitoring
- User activity analytics
"""

from datetime import date as Date, datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field, field_validator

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

    model_config = {
        "json_schema_extra": {
            "example": {
                "provider": "openai",
                "request_count": 150,
                "total_input_tokens": 300000,
                "total_output_tokens": 45000,
                "total_tokens": 345000,
                "total_cost": "11.70",
                "average_cost_per_request": "0.078",
            }
        }
    }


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

    model_config = {
        "json_schema_extra": {
            "example": {
                "costs_by_provider": [
                    {"provider": "ollama", "request_count": 500, "total_cost": "0.00"}
                ],
                "total_cost": "23.45",
                "total_requests": 1000,
                "total_tokens": 1500000,
                "date_range": "30days",
                "period_start": "2025-10-08",
                "period_end": "2025-11-07",
            }
        }
    }


# ============================================================================
# Episode Statistics Schemas
# ============================================================================


class EpisodeStatusCount(BaseModel):
    """Episode count by status."""

    status: str = Field(..., description="Episode status")
    count: int = Field(..., description="Number of episodes with this status")
    percentage: float = Field(..., description="Percentage of total episodes")

    model_config = {
        "json_schema_extra": {"example": {"status": "completed", "count": 850, "percentage": 85.0}}
    }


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

    model_config = {
        "json_schema_extra": {
            "example": {
                "total_episodes": 1000,
                "status_breakdown": [
                    {"status": "completed", "count": 850, "percentage": 85.0},
                    {"status": "failed", "count": 50, "percentage": 5.0},
                    {"status": "pending", "count": 100, "percentage": 10.0},
                ],
                "success_rate": 94.4,
                "average_generation_time_minutes": 12.5,
                "date_range": "30days",
            }
        }
    }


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

    model_config = {
        "json_schema_extra": {
            "example": {
                "source_id": 1,
                "source_name": "Tech News",
                "source_url": "https://example.com/feed.xml",
                "is_stale": False,
                "last_fetch": "2025-11-07T10:00:00Z",
                "total_fetch_jobs": 100,
                "successful_fetches": 98,
                "failed_fetches": 2,
                "fetch_success_rate": 98.0,
                "total_articles_fetched": 980,
                "average_articles_per_fetch": 9.8,
            }
        }
    }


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

    model_config = {
        "json_schema_extra": {
            "example": {
                "total_sources": 50,
                "active_sources": 48,
                "stale_sources": 2,
                "overall_fetch_success_rate": 96.5,
                "source_stats": [],
                "date_range": "30days",
            }
        }
    }


# ============================================================================
# User Activity Analytics Schemas
# ============================================================================


class UserGrowthDataPoint(BaseModel):
    """Single data point in user growth time series."""

    date: Date = Field(..., description="Date of data point")
    count: int = Field(..., description="Cumulative user count at this date")

    model_config = {"json_schema_extra": {"example": {"date": "2025-11-07", "count": 1250}}}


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

    model_config = {
        "json_schema_extra": {
            "example": {
                "total_users": 1250,
                "active_users_today": 87,
                "active_users_7days": 234,
                "active_users_30days": 567,
                "new_users_today": 12,
                "new_users_7days": 45,
                "new_users_30days": 123,
                "user_growth_data": [
                    {"date": "2025-11-01", "count": 1180},
                    {"date": "2025-11-07", "count": 1250},
                ],
                "date_range": "30days",
            }
        }
    }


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
