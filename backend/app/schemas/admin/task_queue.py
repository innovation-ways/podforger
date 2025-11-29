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

    id: int = Field(..., validation_alias="task_id")
    task_type: str
    status: str
    progress_percent: int = Field(default=0, validation_alias="progress_percentage")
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
        alias_generator=to_camel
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
    payload: dict[str, Any] = Field(default_factory=dict, validation_alias="payload_template")
    is_active: bool = Field(default=True, description="Whether schedule is active")
    description: str | None = Field(None, description="Human-readable description")

    # Allow both field name 'payload' and alias 'payload_template' for input
    model_config = ConfigDict(populate_by_name=True)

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


class ScheduledTaskUpdateRequest(BaseModel):
    """Request schema for updating scheduled task.

    Note: task_type is optional since it cannot be changed after creation.
    The frontend's disabled field doesn't include the value in form submission.
    """

    task_type: str | None = Field(None, description="Task type (optional, cannot be changed)")
    cron_expression: str = Field(..., description="Cron expression (e.g., '0 */6 * * *')")
    payload: dict[str, Any] = Field(default_factory=dict, validation_alias="payload_template")
    is_active: bool = Field(default=True, description="Whether schedule is active")
    description: str | None = Field(None, description="Human-readable description")

    # Allow both field name 'payload' and alias 'payload_template' for input
    model_config = ConfigDict(populate_by_name=True)

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_expression(cls, v: str) -> str:
        """Validate cron expression format"""
        try:
            croniter(v)
        except Exception as e:
            raise ValueError(f"Invalid cron expression: {str(e)}") from e
        return v


class ScheduledTaskResponse(BaseModel):
    """Response schema for scheduled task"""

    id: int = Field(..., validation_alias="schedule_id")
    task_type: str = Field(serialization_alias="taskType")
    cron_expression: str = Field(serialization_alias="cronExpression")
    payload: dict[str, Any] = Field(validation_alias="payload_template")
    is_active: bool = Field(serialization_alias="isActive")
    description: str | None = None
    next_run_at: datetime | None = Field(None, validation_alias="next_run", serialization_alias="nextRunAt")
    last_run_at: datetime | None = Field(None, validation_alias="last_run", serialization_alias="lastRunAt")
    run_count: int = Field(default=0, serialization_alias="runCount")
    last_task_id: int | None = Field(None, serialization_alias="lastTaskId")
    created_date: datetime = Field(serialization_alias="createdDate")
    updated_date: datetime = Field(serialization_alias="updatedDate")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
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
