"""
Pydantic schemas for Task Queue Admin API.

Schemas for:
- Task queue monitoring (list, get, cancel, retry)
- Scheduled task management (full CRUD + test execute)
"""

from datetime import datetime
from typing import Any

from croniter import croniter
from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel

# ============================================================================
# Task Queue Schemas
# ============================================================================


class TaskQueueBase(BaseModel):
    """Base schema for task queue"""

    task_type: str
    task_payload: dict[str, Any] | None = None
    priority: int = 0
    scheduled_for: datetime | None = None


class TaskQueueResponse(BaseModel):
    """Response schema for task queue item"""

    id: int = Field(..., alias="task_id")
    task_type: str
    status: str
    progress_percent: int = Field(default=0, alias="progress_percentage")
    task_payload: dict[str, Any] | None = None
    result: dict[str, Any] | None = None
    error_message: str | None = None
    retry_count: int = 0
    max_retries: int = 3
    priority: int = 0
    scheduled_for: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_date: datetime

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        # Serialize using field names (id, progress_percent) instead of aliases (task_id, progress_percentage)
        ser_json_by_alias=False
    )


class TaskQueueListResponse(BaseModel):
    """Paginated list response for task queue"""

    data: list[TaskQueueResponse]
    total: int
    page: int
    page_size: int


class TaskQueueCancelRequest(BaseModel):
    """Request schema for canceling a task"""

    reason: str | None = None


class TaskQueueCancelResponse(BaseModel):
    """Response schema for task cancellation"""

    success: bool
    task_id: int
    previous_status: str
    message: str

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel
    )


class TaskQueueRetryRequest(BaseModel):
    """Request schema for retrying a failed task"""

    reason: str | None = None


class TaskQueueRetryResponse(BaseModel):
    """Response schema for task retry"""

    success: bool
    original_task_id: int
    new_task_id: int
    message: str

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel
    )


# ============================================================================
# Scheduled Tasks Schemas
# ============================================================================


class ScheduledTaskBase(BaseModel):
    """Base schema for scheduled task"""

    task_type: str = Field(..., description="Type of task to enqueue")
    cron_expression: str = Field(..., description="Cron expression (e.g., '0 */6 * * *')")
    payload: dict[str, Any] = Field(default_factory=dict, alias="payload_template")
    is_active: bool = Field(default=True, description="Whether schedule is active")
    description: str | None = Field(None, description="Human-readable description")

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_expression(cls, v: str) -> str:
        """Validate cron expression format"""
        try:
            croniter(v)
        except Exception as e:
            raise ValueError(f"Invalid cron expression: {str(e)}") from e
        return v


class ScheduledTaskCreateRequest(ScheduledTaskBase):
    """Request schema for creating scheduled task"""

    pass


class ScheduledTaskUpdateRequest(ScheduledTaskBase):
    """Request schema for updating scheduled task"""

    pass


class ScheduledTaskResponse(BaseModel):
    """Response schema for scheduled task"""

    id: int = Field(..., alias="schedule_id")
    task_type: str
    cron_expression: str
    payload: dict[str, Any] = Field(alias="payload_template")
    is_active: bool
    description: str | None = None
    next_run_at: datetime | None = Field(None, alias="next_run")
    last_run_at: datetime | None = Field(None, alias="last_run")
    run_count: int = 0
    last_task_id: int | None = None
    created_date: datetime
    updated_date: datetime

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        # Serialize using field names (id, payload, next_run_at, last_run_at)
        # instead of aliases (schedule_id, payload_template, next_run, last_run)
        ser_json_by_alias=False
    )


class ScheduledTaskListResponse(BaseModel):
    """Paginated list response for scheduled tasks"""

    data: list[ScheduledTaskResponse]
    total: int
    page: int
    page_size: int


class ScheduledTaskTestExecuteResponse(BaseModel):
    """Response schema for test execution"""

    success: bool
    queued_task_id: int
    message: str
    task_type: str
    payload: dict[str, Any]

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel
    )
