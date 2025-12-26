"""
Scheduled Task Schemas for API requests/responses.

DD-15: User-level podcast scheduling and admin-level system scheduling.
"""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class PodcastScheduleCreateRequest(BaseModel):
    """
    User request to create podcast episode schedule.

    Users can only schedule episode_generation tasks for their own podcasts.
    DD-F060: Includes user_timezone for localized time display.
    """
    cron_expression: str = Field(
        ...,
        description="Cron expression (e.g., '0 9 * * *' for daily at 9 AM)",
        examples=["0 9 * * *", "0 */6 * * *", "0 0 * * 1"]
    )
    description: str | None = Field(
        None,
        description="Human-readable schedule description",
        max_length=200,
        examples=["Daily episode at 9 AM", "Weekly podcast every Monday"]
    )
    is_active: bool = Field(
        True,
        description="Whether schedule is active"
    )
    user_timezone: str | None = Field(
        None,
        description="IANA timezone identifier (e.g., America/New_York)",
        examples=["America/New_York", "Europe/London", "Asia/Tokyo"]
    )

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_format(cls, v: str) -> str:
        """Validate cron expression has 5 fields."""
        fields = v.strip().split()
        if len(fields) != 5:
            raise ValueError(
                "Cron expression must have 5 fields: minute hour day month weekday"
            )
        return v


class PodcastScheduleUpdateRequest(BaseModel):
    """
    User request to update podcast episode schedule.

    DD-F060: Includes user_timezone for localized time display.
    """
    cron_expression: str | None = Field(
        None,
        description="New cron expression",
        examples=["0 9 * * *"]
    )
    description: str | None = Field(
        None,
        description="New description",
        max_length=200
    )
    user_timezone: str | None = Field(
        None,
        description="IANA timezone identifier (e.g., America/New_York)",
        examples=["America/New_York", "Europe/London", "Asia/Tokyo"]
    )

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_format(cls, v: str | None) -> str | None:
        """Validate cron expression if provided."""
        if v is not None:
            fields = v.strip().split()
            if len(fields) != 5:
                raise ValueError(
                    "Cron expression must have 5 fields: minute hour day month weekday"
                )
        return v


class PodcastScheduleResponse(BaseModel):
    """
    Podcast schedule details returned to user.

    DD-F060: Enhanced with pause tracking, failure info, and timezone.
    """
    schedule_id: int
    podcast_id: int
    task_type: str
    cron_expression: str
    description: str | None
    is_active: bool
    next_run: datetime | None
    last_run: datetime | None
    run_count: int
    created_at: datetime = Field(..., alias="created_date")

    # DD-F060: Failure tracking and pause state
    pause_reason: str | None = Field(
        None,
        description="Reason for pause: manual, failure, quota_exhausted"
    )
    last_error_message: str | None = Field(
        None,
        description="Last error message if schedule failed"
    )
    consecutive_failures: int = Field(
        0,
        description="Count of consecutive failed executions"
    )
    user_timezone: str | None = Field(
        None,
        description="User's timezone for display (e.g., America/New_York)"
    )

    # Computed status for UI
    @property
    def status(self) -> str:
        """Get human-readable status for UI display."""
        if not self.is_active:
            if self.pause_reason:
                return f"paused_{self.pause_reason}"
            return "inactive"
        return "active"

    model_config = {"from_attributes": True, "populate_by_name": True}


class AdminScheduleCreateRequest(BaseModel):
    """
    Admin request to create system schedule.

    Admins can schedule any task type (RSS, classification, episodes).
    """
    task_type: str = Field(
        ...,
        description="Task type to schedule",
        examples=["rss_fetch_single", "rss_fetch_all", "classify_articles", "episode_generation"]
    )
    payload_template: dict = Field(
        default_factory=dict,
        description="Payload template (supports {date}, {timestamp} placeholders)",
        examples=[
            {"source_id": 1},
            {"podcast_id": 123, "date": "{date}"}
        ]
    )
    cron_expression: str = Field(
        ...,
        description="Cron expression",
        examples=["0 */6 * * *"]
    )
    description: str | None = Field(
        None,
        description="Human-readable description",
        max_length=200
    )
    is_active: bool = Field(
        True,
        description="Whether schedule is active"
    )

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_format(cls, v: str) -> str:
        """Validate cron expression has 5 fields."""
        fields = v.strip().split()
        if len(fields) != 5:
            raise ValueError(
                "Cron expression must have 5 fields: minute hour day month weekday"
            )
        return v

    @field_validator("task_type")
    @classmethod
    def validate_task_type(cls, v: str) -> str:
        """Validate task type is allowed."""
        allowed_types = [
            "episode_generation",
            "rss_fetch_single",
            "rss_fetch_all",
            "classify_articles",
            "notification_cleanup",  # DD-F060: 30-day retention cleanup
        ]
        if v not in allowed_types:
            raise ValueError(
                f"Invalid task type. Must be one of: {', '.join(allowed_types)}"
            )
        return v


class AdminScheduleUpdateRequest(BaseModel):
    """
    Admin request to update system schedule.
    """
    cron_expression: str | None = Field(
        None,
        description="New cron expression"
    )
    description: str | None = Field(
        None,
        description="New description",
        max_length=200
    )
    payload_template: dict | None = Field(
        None,
        description="New payload template"
    )

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_format(cls, v: str | None) -> str | None:
        """Validate cron expression if provided."""
        if v is not None:
            fields = v.strip().split()
            if len(fields) != 5:
                raise ValueError(
                    "Cron expression must have 5 fields: minute hour day month weekday"
                )
        return v


class AdminScheduleResponse(BaseModel):
    """
    System schedule details returned to admin.

    DD-F060: Enhanced with pause tracking, failure info, and timezone.
    """
    schedule_id: int
    task_type: str
    payload_template: dict
    cron_expression: str
    description: str | None
    is_active: bool
    next_run: datetime | None
    last_run: datetime | None
    run_count: int
    last_task_id: int | None
    created_at: datetime = Field(..., alias="created_date")

    # DD-F060: Failure tracking and pause state
    pause_reason: str | None = Field(
        None,
        description="Reason for pause: manual, failure, quota_exhausted"
    )
    last_error_message: str | None = Field(
        None,
        description="Last error message if schedule failed"
    )
    consecutive_failures: int = Field(
        0,
        description="Count of consecutive failed executions"
    )
    user_timezone: str | None = Field(
        None,
        description="User's timezone for display (e.g., America/New_York)"
    )

    model_config = {"from_attributes": True, "populate_by_name": True}


class UserScheduleWithPodcastResponse(BaseModel):
    """
    User schedule with associated podcast info (DD-F060).

    Returned by /users/me/schedules endpoint for centralized schedule listing.
    Eliminates N+1 query pattern by joining schedule data with podcast info.
    """
    schedule_id: int
    task_type: str
    cron_expression: str
    description: str | None
    is_active: bool
    next_run: datetime | None
    last_run: datetime | None
    run_count: int
    created_at: datetime = Field(..., alias="created_date")

    # DD-F060: Failure tracking and pause state
    pause_reason: str | None = None
    last_error_message: str | None = None
    consecutive_failures: int = 0
    user_timezone: str | None = None

    # Associated podcast info
    podcast_id: int
    podcast_title: str
    podcast_cover_url: str | None = None

    model_config = {"from_attributes": True, "populate_by_name": True}


class UserScheduleListResponse(BaseModel):
    """
    Response for /users/me/schedules endpoint (DD-F060).

    Returns all schedules across all user's podcasts in a single query.
    """
    schedules: list[UserScheduleWithPodcastResponse]
    total: int
