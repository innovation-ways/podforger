"""
Scheduled Task Schemas for API requests/responses.

DD-15: User-level podcast scheduling and admin-level system scheduling.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class PodcastScheduleCreateRequest(BaseModel):
    """
    User request to create podcast episode schedule.

    Users can only schedule episode_generation tasks for their own podcasts.
    """
    cron_expression: str = Field(
        ...,
        description="Cron expression (e.g., '0 9 * * *' for daily at 9 AM)",
        examples=["0 9 * * *", "0 */6 * * *", "0 0 * * 1"]
    )
    description: Optional[str] = Field(
        None,
        description="Human-readable schedule description",
        max_length=200,
        examples=["Daily episode at 9 AM", "Weekly podcast every Monday"]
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


class PodcastScheduleUpdateRequest(BaseModel):
    """
    User request to update podcast episode schedule.
    """
    cron_expression: Optional[str] = Field(
        None,
        description="New cron expression",
        examples=["0 9 * * *"]
    )
    description: Optional[str] = Field(
        None,
        description="New description",
        max_length=200
    )

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_format(cls, v: Optional[str]) -> Optional[str]:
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
    """
    schedule_id: int
    podcast_id: int
    task_type: str
    cron_expression: str
    description: Optional[str]
    is_active: bool
    next_run: Optional[datetime]
    last_run: Optional[datetime]
    run_count: int
    created_at: datetime = Field(..., alias="created_date")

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
        ...,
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
    description: Optional[str] = Field(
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
            "classify_articles"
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
    cron_expression: Optional[str] = Field(
        None,
        description="New cron expression"
    )
    description: Optional[str] = Field(
        None,
        description="New description",
        max_length=200
    )
    payload_template: Optional[dict] = Field(
        None,
        description="New payload template"
    )

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_format(cls, v: Optional[str]) -> Optional[str]:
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
    """
    schedule_id: int
    task_type: str
    payload_template: dict
    cron_expression: str
    description: Optional[str]
    is_active: bool
    next_run: Optional[datetime]
    last_run: Optional[datetime]
    run_count: int
    last_task_id: Optional[int]
    created_at: datetime = Field(..., alias="created_date")

    model_config = {"from_attributes": True, "populate_by_name": True}
