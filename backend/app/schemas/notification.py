"""
User Notification Schemas (DD-F060).

Pydantic schemas for notification API requests and responses.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.constants import (
    MAX_ERROR_MESSAGE_LENGTH,
    MAX_MESSAGE_LENGTH,
    MAX_TITLE_LENGTH,
    MAX_TYPE_LENGTH,
    MAX_URL_LENGTH,
)

# DD-F060: Literal types for schedule run status
RunStatusType = Literal["success", "failed", "skipped_quota", "skipped_paused"]

# ============================================================================
# Response Schemas
# ============================================================================


class NotificationRead(BaseModel):
    """Schema for notification response."""

    notification_id: int = Field(..., description="Unique notification identifier")
    user_id: int = Field(..., description="User ID")
    notification_type: str = Field(
        ..., max_length=MAX_TYPE_LENGTH, description="Type of notification"
    )
    title: str = Field(..., max_length=MAX_TITLE_LENGTH, description="Notification title")
    message: str = Field(
        ..., max_length=MAX_MESSAGE_LENGTH, description="Notification message body"
    )
    related_entity_type: str | None = Field(
        None, max_length=MAX_TYPE_LENGTH, description="Related entity type"
    )
    related_entity_id: int | None = Field(None, description="Related entity ID")
    is_read: bool = Field(..., description="Whether notification has been read")
    action_url: str | None = Field(
        None, max_length=MAX_URL_LENGTH, description="URL for notification action"
    )
    created_date: datetime | None = Field(None, description="When notification was created")

    model_config = {"from_attributes": True}


class NotificationListResponse(BaseModel):
    """Schema for paginated notification list response."""

    notifications: list[NotificationRead] = Field(..., description="List of notifications")
    total: int = Field(..., description="Total count of notifications")
    unread_count: int = Field(..., description="Count of unread notifications")
    offset: int = Field(..., description="Current offset")
    limit: int = Field(..., description="Page size limit")


class NotificationCountResponse(BaseModel):
    """Schema for notification count response."""

    unread_count: int = Field(..., description="Count of unread notifications")


class NotificationMarkReadResponse(BaseModel):
    """Schema for mark as read response."""

    success: bool = Field(..., description="Whether operation was successful")
    message: str = Field(..., description="Result message")


class NotificationMarkAllReadResponse(BaseModel):
    """Schema for mark all as read response."""

    success: bool = Field(..., description="Whether operation was successful")
    marked_count: int = Field(..., description="Number of notifications marked as read")


class NotificationDeleteResponse(BaseModel):
    """Schema for delete notification response."""

    success: bool = Field(..., description="Whether deletion was successful")
    message: str = Field(..., description="Result message")


# ============================================================================
# Request Schemas
# ============================================================================


class NotificationQueryParams(BaseModel):
    """Schema for notification query parameters."""

    unread_only: bool = Field(False, description="Only return unread notifications")
    notification_type: str | None = Field(
        None, max_length=MAX_TYPE_LENGTH, description="Filter by notification type"
    )
    limit: int = Field(50, ge=1, le=100, description="Maximum notifications to return")
    offset: int = Field(0, ge=0, description="Number of notifications to skip")


class BulkMarkReadRequest(BaseModel):
    """Schema for bulk mark-read request (DD-F060 Section 5.1)."""

    notification_ids: list[int] | None = Field(
        None,
        description="List of notification IDs to mark as read. Empty or null = mark all as read",
    )


class BulkMarkReadResponse(BaseModel):
    """Schema for bulk mark-read response."""

    success: bool = Field(..., description="Whether operation was successful")
    marked_count: int = Field(..., description="Number of notifications marked as read")


# ============================================================================
# Schedule Run History Schemas
# ============================================================================


class ScheduleRunHistoryRead(BaseModel):
    """Schema for schedule run history response."""

    run_id: int = Field(..., description="Unique run identifier")
    schedule_id: int = Field(..., description="Schedule ID")
    podcast_id: int | None = Field(None, description="Podcast ID")
    episode_id: int | None = Field(None, description="Created episode ID")
    run_status: RunStatusType = Field(
        ..., description="Run status: success, failed, skipped_quota, skipped_paused"
    )
    started_at: datetime | None = Field(None, description="Run start time")
    completed_at: datetime | None = Field(None, description="Run completion time")
    duration_ms: int | None = Field(None, description="Duration in milliseconds")
    error_message: str | None = Field(
        None, max_length=MAX_ERROR_MESSAGE_LENGTH, description="Error message if failed"
    )
    quota_info: dict | None = Field(None, description="Quota information")
    created_date: datetime | None = Field(None, description="Record creation time")

    # Optional podcast info from join
    podcast_title: str | None = Field(
        None, max_length=MAX_TITLE_LENGTH, description="Podcast title"
    )

    model_config = {"from_attributes": True}


class ScheduleRunHistoryListResponse(BaseModel):
    """Schema for paginated run history list response."""

    runs: list[ScheduleRunHistoryRead] = Field(..., description="List of run history records")
    total: int = Field(..., description="Total count of records")
    offset: int = Field(..., description="Current offset")
    limit: int = Field(..., description="Page size limit")


class ScheduleStatsResponse(BaseModel):
    """Schema for schedule statistics response."""

    schedule_id: int = Field(..., description="Schedule ID")
    period_days: int = Field(..., description="Analysis period in days")
    total_runs: int = Field(..., description="Total number of runs")
    successful_runs: int = Field(..., description="Number of successful runs")
    failed_runs: int = Field(..., description="Number of failed runs")
    skipped_quota: int = Field(..., description="Runs skipped due to quota")
    skipped_paused: int = Field(..., description="Runs skipped while paused")
    success_rate: float = Field(..., description="Success rate percentage")
    avg_duration_ms: int = Field(..., description="Average duration in milliseconds")
    status_breakdown: dict = Field(..., description="Count by status")


class PodcastStatsResponse(BaseModel):
    """Schema for podcast schedule statistics response."""

    podcast_id: int = Field(..., description="Podcast ID")
    period_days: int = Field(..., description="Analysis period in days")
    total_runs: int = Field(..., description="Total number of runs")
    successful_runs: int = Field(..., description="Number of successful runs")
    success_rate: float = Field(..., description="Success rate percentage")
    last_successful_run: datetime | None = Field(None, description="Last successful run time")
    status_breakdown: dict = Field(..., description="Count by status")
