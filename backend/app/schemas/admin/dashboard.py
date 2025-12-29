"""
Pydantic schemas for Admin Dashboard API endpoints.

Defines request and response models for dashboard statistics,
recent activity feed, quick actions, and chart data endpoints.

Created for DD-F005 Phase 1 - Admin Dashboard implementation.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

# Dashboard Stats Schemas


class TaskQueueStats(BaseModel):
    """Task queue statistics breakdown by status."""

    pending: int = Field(..., description="Number of pending tasks")
    running: int = Field(..., description="Number of running tasks")
    completed: int = Field(..., description="Number of completed tasks")
    failed: int = Field(..., description="Number of failed tasks")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, alias_generator=to_camel)


class EpisodeStats(BaseModel):
    """Episode statistics breakdown by status."""

    pending: int = Field(..., description="Number of pending episodes")
    generating: int = Field(
        ..., description="Number of episodes in generation (sum of all generating_* states)"
    )
    completed: int = Field(..., description="Number of completed episodes")
    failed: int = Field(..., description="Number of failed episodes")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, alias_generator=to_camel)


class FeedbackStats(BaseModel):
    """Feedback submission statistics for dashboard (F100)."""

    new: int = Field(..., description="Count of feedback with status='new'")
    in_review: int = Field(..., description="Count of feedback with status='in_review'")
    total: int = Field(..., description="Total feedback submissions count")
    actionable_count: int = Field(
        ..., description="Sum of new + in_review (for dashboard display)"
    )

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, alias_generator=to_camel)


class DashboardStatsResponse(BaseModel):
    """Dashboard statistics overview response."""

    active_podcasts: int = Field(..., description="Count of non-archived podcasts")
    total_users: int = Field(..., description="Total user count")
    active_users: int = Field(..., description="Count of active users (is_active=true)")
    task_queue_stats: TaskQueueStats = Field(..., description="Task queue breakdown")
    episode_stats: EpisodeStats = Field(..., description="Episode breakdown")
    recent_activity_count: int = Field(..., description="Number of audit log entries in last 24h")
    feedback_stats: FeedbackStats = Field(..., description="Feedback submission statistics (F100)")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, alias_generator=to_camel)


# Recent Activity Schemas


class ActivityEntry(BaseModel):
    """Single audit log entry for activity feed."""

    id: int = Field(..., description="Audit log ID")
    user_email: str = Field(..., description="User email")
    user_name: str = Field(..., description="User full name")
    action_type: str = Field(..., description="Action type performed")
    resource_type: str | None = Field(None, description="Resource type affected")
    resource_id: int | None = Field(None, description="Resource ID")
    details: dict | None = Field(None, description="Additional action details")
    ip_address: str | None = Field(None, description="IP address")
    created_at: datetime = Field(..., description="Timestamp of action")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, alias_generator=to_camel)


class RecentActivityResponse(BaseModel):
    """Recent activity feed response with pagination."""

    activities: list[ActivityEntry] = Field(..., description="List of activity entries")
    total: int = Field(..., description="Total count of audit logs")
    limit: int = Field(..., description="Page size limit")
    offset: int = Field(..., description="Page offset")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, alias_generator=to_camel)


# Quick Actions Schemas


class QuickActionResponse(BaseModel):
    """Quick action execution response."""

    success: bool = Field(..., description="Whether action was successful")
    task_id: int | None = Field(None, description="Task queue ID for tracking (if applicable)")
    message: str = Field(..., description="Response message")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, alias_generator=to_camel)


# Chart Data Schemas


class EpisodeTrendData(BaseModel):
    """Single day data point for episode trends chart."""

    date: str = Field(..., description="Date in YYYY-MM-DD format")
    completed: int = Field(..., description="Number of completed episodes on this date")
    failed: int = Field(..., description="Number of failed episodes on this date")
    pending: int = Field(..., description="Number of pending episodes on this date")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, alias_generator=to_camel)


class EpisodeTrendsResponse(BaseModel):
    """Episode trends chart data response."""

    data: list[EpisodeTrendData] = Field(..., description="Daily episode counts")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, alias_generator=to_camel)


class TaskBreakdownData(BaseModel):
    """Single data point for task breakdown pie chart."""

    status: str = Field(..., description="Task status")
    count: int = Field(..., description="Number of tasks with this status")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, alias_generator=to_camel)


class TaskBreakdownResponse(BaseModel):
    """Task breakdown chart data response."""

    data: list[TaskBreakdownData] = Field(..., description="Task counts by status")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, alias_generator=to_camel)


class UserGrowthData(BaseModel):
    """Single day data point for user growth chart."""

    date: str = Field(..., description="Date in YYYY-MM-DD format")
    new_users: int = Field(..., description="Number of new users registered on this date")
    total_users: int = Field(..., description="Cumulative total users as of this date")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, alias_generator=to_camel)


class UserGrowthResponse(BaseModel):
    """User growth chart data response."""

    data: list[UserGrowthData] = Field(..., description="Daily user registration trends")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, alias_generator=to_camel)
