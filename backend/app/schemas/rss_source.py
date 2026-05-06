"""
Pydantic schemas for RSS Sources API.

Defines request/response models with camelCase aliases for RSS source operations.
Maps database field names (snake_case) to API field names (camelCase).

Database to API Field Mappings:
- rss_id → id
- rss_name → name
- feed_url → feedUrl
- fetch_interval_minutes → fetchIntervalMinutes
- is_active → isActive
- last_fetched_date → lastFetchedAt
- created_date → createdAt
- updated_at → updatedAt
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from app.schemas.constants import (
    MAX_CATEGORY_LENGTH,
    MAX_DESCRIPTION_LENGTH,
    MAX_ERROR_MESSAGE_LENGTH,
    MAX_RSS_NAME_LENGTH,
    MAX_STATUS_LENGTH,
)


class RssSourceCreateRequest(BaseModel):
    """Schema for creating RSS source.

    Accepts both camelCase (API) and snake_case (internal) field names.
    """

    name: str = Field(
        ...,
        min_length=1,
        max_length=MAX_RSS_NAME_LENGTH,
        description="RSS source name",
        examples=["TechCrunch"],
    )
    feed_url: HttpUrl = Field(
        ...,
        alias="feedUrl",
        description="RSS feed URL (http/https only)",
        examples=["https://techcrunch.com/feed/"],
    )
    description: str | None = Field(
        None,
        max_length=MAX_DESCRIPTION_LENGTH,
        description="RSS source description",
        examples=["Technology news and analysis"],
    )
    category: str | None = Field(
        None,
        max_length=MAX_CATEGORY_LENGTH,
        description="Content category",
        examples=["Technology"],
    )
    fetch_interval_minutes: int = Field(
        default=60,
        alias="fetchIntervalMinutes",
        ge=15,
        le=1440,
        description="Fetch interval in minutes (15-1440, default 60)",
        examples=[60],
    )
    is_active: bool = Field(
        default=True,
        alias="isActive",
        description="Whether source is active",
        examples=[True],
    )

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "name": "TechCrunch",
                "feedUrl": "https://techcrunch.com/feed/",
                "description": "Technology news and analysis",
                "category": "Technology",
                "fetchIntervalMinutes": 60,
                "isActive": True,
            }
        },
    )


class RssSourceUpdateRequest(BaseModel):
    """Schema for updating RSS source (partial update).

    All fields are optional. Accepts both camelCase and snake_case field names.
    """

    name: str | None = Field(
        None,
        min_length=1,
        max_length=MAX_RSS_NAME_LENGTH,
        description="RSS source name",
        examples=["TechCrunch Updated"],
    )
    feed_url: HttpUrl | None = Field(
        None,
        alias="feedUrl",
        description="RSS feed URL (http/https only)",
        examples=["https://techcrunch.com/feed/"],
    )
    description: str | None = Field(
        None,
        max_length=MAX_DESCRIPTION_LENGTH,
        description="RSS source description",
    )
    category: str | None = Field(
        None,
        max_length=MAX_CATEGORY_LENGTH,
        description="Content category",
    )
    fetch_interval_minutes: int | None = Field(
        None,
        alias="fetchIntervalMinutes",
        ge=15,
        le=1440,
        description="Fetch interval in minutes (15-1440)",
        examples=[120],
    )
    is_active: bool | None = Field(
        None,
        alias="isActive",
        description="Whether source is active",
    )

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "name": "TechCrunch Updated",
                "description": "Updated description",
                "fetchIntervalMinutes": 120,
            }
        },
    )


class RssSourceResponse(BaseModel):
    """Schema for RSS source response.

    Serializes to camelCase for API responses.
    Maps database fields to API field names via aliases.

    Database field names (from RSSSource model) are used as Pydantic field names,
    with aliases for API serialization in camelCase.
    """

    rss_id: int = Field(
        ...,
        serialization_alias="id",
        description="RSS source ID",
        examples=[123],
    )
    rss_name: str = Field(
        ...,
        serialization_alias="name",
        description="RSS source name",
        examples=["TechCrunch"],
    )
    feed_url: str = Field(
        ...,
        serialization_alias="feedUrl",
        description="RSS feed URL",
        examples=["https://techcrunch.com/feed/"],
    )
    description: str | None = Field(
        None,
        description="RSS source description",
        examples=["Technology news and analysis"],
    )
    category: str | None = Field(
        None,
        description="Content category",
        examples=["Technology"],
    )
    fetch_interval_minutes: int = Field(
        ...,
        serialization_alias="fetchIntervalMinutes",
        description="Fetch interval in minutes",
        examples=[60],
    )
    is_active: bool = Field(
        ...,
        serialization_alias="isActive",
        description="Whether source is active",
        examples=[True],
    )
    last_fetched_date: datetime | None = Field(
        None,
        serialization_alias="lastFetchedAt",
        description="Last fetch timestamp",
        examples=["2025-11-14T10:30:00Z"],
    )
    created_date: datetime = Field(
        ...,
        serialization_alias="createdAt",
        description="Creation timestamp",
        examples=["2025-11-01T08:00:00Z"],
    )
    updated_at: datetime = Field(
        ...,
        serialization_alias="updatedAt",
        description="Last update timestamp",
        examples=["2025-11-14T09:15:00Z"],
    )

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class RssSourceList(BaseModel):
    """Schema for paginated RSS source list response."""

    items: list[RssSourceResponse] = Field(
        ...,
        description="List of RSS sources",
    )
    total_count: int = Field(
        ...,
        serialization_alias="totalCount",
        description="Total number of RSS sources",
        examples=[45],
    )
    page: int = Field(
        ...,
        description="Current page number (1-indexed)",
        examples=[1],
    )
    page_size: int = Field(
        ...,
        serialization_alias="pageSize",
        description="Number of items per page",
        examples=[20],
    )

    model_config = ConfigDict(populate_by_name=True)


class AdminRssSourceList(BaseModel):
    """Schema for admin RSS source list response."""

    items: list[RssSourceResponse] = Field(
        ...,
        description="List of RSS sources",
    )
    total: int = Field(
        ...,
        description="Total number of RSS sources matching filters",
        examples=[45],
    )

    model_config = ConfigDict(populate_by_name=True)


class ManualFetchResponse(BaseModel):
    """Schema for manual fetch trigger response."""

    task_id: int = Field(
        ...,
        serialization_alias="taskId",
        description="Background task ID",
        examples=[789],
    )
    message: str = Field(
        ...,
        description="Success message",
        examples=["Manual fetch triggered for RSS source 123"],
    )

    model_config = ConfigDict(populate_by_name=True)


class FetchAllResponse(BaseModel):
    """Schema for fetch all sources response."""

    message: str = Field(
        ...,
        description="Summary message",
        examples=["Fetch triggered for 12 sources"],
    )
    results: list[dict] = Field(
        ...,
        description="Per-source fetch results",
    )
    total_sources: int = Field(
        ...,
        serialization_alias="totalSources",
        description="Total number of active sources",
        examples=[12],
    )

    model_config = ConfigDict(populate_by_name=True)


class FetchResultItem(BaseModel):
    """Schema for individual fetch result item."""

    rss_id: int = Field(
        ...,
        serialization_alias="rssId",
        description="RSS source ID",
    )
    rss_name: str = Field(
        ...,
        serialization_alias="rssName",
        max_length=MAX_RSS_NAME_LENGTH,
        description="RSS source name",
    )
    status: str = Field(
        ...,
        max_length=MAX_STATUS_LENGTH,
        description="Fetch trigger status",
        examples=["queued", "failed"],
    )
    task_id: int | None = Field(
        None,
        serialization_alias="taskId",
        description="Background task ID (if queued)",
    )
    error: str | None = Field(
        None,
        max_length=MAX_ERROR_MESSAGE_LENGTH,
        description="Error message (if failed)",
    )

    model_config = ConfigDict(populate_by_name=True)


# ==============================================================================
# F115: RSS Source Health Dashboard Schemas
# ==============================================================================


class RssSourceHealthData(BaseModel):
    """Health data for a single RSS source, derived from rss_fetch_jobs."""

    health_status: str = Field(
        ...,
        serialization_alias="healthStatus",
        description="Computed health: healthy, degraded, failing, stale, unknown",
        examples=["healthy"],
    )
    last_fetch_status: str | None = Field(
        None,
        serialization_alias="lastFetchStatus",
        max_length=MAX_STATUS_LENGTH,
        description="Status of the most recent fetch job",
        examples=["completed"],
    )
    last_fetch_error: str | None = Field(
        None,
        serialization_alias="lastFetchError",
        max_length=MAX_ERROR_MESSAGE_LENGTH,
        description="Error message from the most recent failed fetch",
    )
    last_fetch_at: datetime | None = Field(
        None,
        serialization_alias="lastFetchAt",
        description="Timestamp of the most recent fetch job",
    )
    new_articles_last_24h: int = Field(
        0,
        serialization_alias="newArticlesLast24h",
        ge=0,
        description="Number of new articles fetched in last 24 hours",
    )
    failed_fetches_last_24h: int = Field(
        0,
        serialization_alias="failedFetchesLast24h",
        ge=0,
        description="Number of failed fetches in last 24 hours",
    )
    successful_fetches_last_24h: int = Field(
        0,
        serialization_alias="successfulFetchesLast24h",
        ge=0,
        description="Number of successful fetches in last 24 hours",
    )

    model_config = ConfigDict(populate_by_name=True)


class RssHealthSummaryResponse(BaseModel):
    """Aggregate health summary across all RSS sources."""

    total_sources: int = Field(
        ...,
        serialization_alias="totalSources",
        description="Total number of RSS sources",
    )
    active_sources: int = Field(
        ...,
        serialization_alias="activeSources",
        description="Number of active RSS sources",
    )
    healthy: int = Field(0, description="Sources with all successful fetches in 24h")
    degraded: int = Field(0, description="Sources with mixed success/failure in 24h")
    failing: int = Field(0, description="Sources with all failed fetches in 24h")
    stale: int = Field(0, description="Sources with no fetch attempts in 24h+")
    unknown: int = Field(0, description="Sources with no fetch history")
    total_new_articles_last_24h: int = Field(
        0,
        serialization_alias="totalNewArticlesLast24h",
        description="Total new articles across all sources in 24h",
    )
    total_failed_fetches_last_24h: int = Field(
        0,
        serialization_alias="totalFailedFetchesLast24h",
        description="Total failed fetches across all sources in 24h",
    )

    model_config = ConfigDict(populate_by_name=True)
