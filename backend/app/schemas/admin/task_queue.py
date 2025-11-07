"""
Pydantic schemas for Task Queue Admin API.

Schemas for:
- Task queue monitoring (list, get, cancel, retry)
- Scheduled task management (full CRUD + test execute)
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator
from croniter import croniter


# ============================================================================
# Task Queue Schemas
# ============================================================================

class TaskQueueBase(BaseModel):
    """Base schema for task queue"""
    task_type: str
    task_payload: Optional[Dict[str, Any]] = None
    priority: int = 0
    scheduled_for: Optional[datetime] = None


class TaskQueueResponse(BaseModel):
    """Response schema for task queue item"""
    id: int = Field(..., alias="task_id")
    task_type: str
    status: str
    progress_percent: int = Field(default=0, alias="progress_percentage")
    task_payload: Optional[Dict[str, Any]] = None
    result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
    priority: int = 0
    scheduled_for: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_date: datetime

    class Config:
        from_attributes = True
        populate_by_name = True


class TaskQueueListResponse(BaseModel):
    """Paginated list response for task queue"""
    data: List[TaskQueueResponse]
    total: int
    page: int
    page_size: int


class TaskQueueCancelRequest(BaseModel):
    """Request schema for canceling a task"""
    reason: Optional[str] = None


class TaskQueueCancelResponse(BaseModel):
    """Response schema for task cancellation"""
    success: bool
    task_id: int
    previous_status: str
    message: str


class TaskQueueRetryRequest(BaseModel):
    """Request schema for retrying a failed task"""
    reason: Optional[str] = None


class TaskQueueRetryResponse(BaseModel):
    """Response schema for task retry"""
    success: bool
    original_task_id: int
    new_task_id: int
    message: str


# ============================================================================
# Scheduled Tasks Schemas
# ============================================================================

class ScheduledTaskBase(BaseModel):
    """Base schema for scheduled task"""
    task_type: str = Field(..., description="Type of task to enqueue")
    cron_expression: str = Field(..., description="Cron expression (e.g., '0 */6 * * *')")
    payload: Dict[str, Any] = Field(default_factory=dict, alias="payload_template")
    is_active: bool = Field(default=True, description="Whether schedule is active")
    description: Optional[str] = Field(None, description="Human-readable description")

    @field_validator("cron_expression")
    @classmethod
    def validate_cron_expression(cls, v: str) -> str:
        """Validate cron expression format"""
        try:
            croniter(v)
        except Exception as e:
            raise ValueError(f"Invalid cron expression: {str(e)}")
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
    payload: Dict[str, Any] = Field(alias="payload_template")
    is_active: bool
    description: Optional[str] = None
    next_run_at: Optional[datetime] = Field(None, alias="next_run")
    last_run_at: Optional[datetime] = Field(None, alias="last_run")
    run_count: int = 0
    last_task_id: Optional[int] = None
    created_date: datetime
    updated_date: datetime

    class Config:
        from_attributes = True
        populate_by_name = True


class ScheduledTaskListResponse(BaseModel):
    """Paginated list response for scheduled tasks"""
    data: List[ScheduledTaskResponse]
    total: int
    page: int
    page_size: int


class ScheduledTaskTestExecuteResponse(BaseModel):
    """Response schema for test execution"""
    success: bool
    queued_task_id: int
    message: str
    task_type: str
    payload: Dict[str, Any]
