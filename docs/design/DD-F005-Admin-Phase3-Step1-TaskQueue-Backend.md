# DD-F005 Phase 3 Step 1: Task Queue Monitoring - Backend

**Module**: Task Queue Monitoring (DEV04) | **Component**: Backend
**Document Version**: 1.0
**Last Updated**: 2025-11-07
**Status**: Ready for Implementation

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Database Schema](#database-schema)
4. [Pydantic Schemas](#pydantic-schemas)
5. [API Endpoints](#api-endpoints)
6. [Service Layer](#service-layer)
7. [Worker Integration](#worker-integration)
8. [Observability](#observability)
9. [TDD Implementation Plan](#tdd-implementation-plan)
10. [Integration Guide](#integration-guide)
11. [Success Criteria](#success-criteria)

---

## Overview

### Purpose

The Task Queue Monitoring Backend provides administrative API endpoints for:
- **Task Queue Management**: Monitor and control background tasks (RSS fetch, classification, episode generation)
- **Scheduled Tasks Management**: CRUD operations for cron-based recurring tasks
- **Worker Operations**: Cancel, retry, and track task execution status

### Key Features

- ✅ Real-time task queue monitoring with filtering
- ✅ Task cancellation with worker signaling
- ✅ Failed task retry mechanism
- ✅ Cron-based scheduled task management
- ✅ Test execution for scheduled tasks (immediate run)
- ✅ Progress tracking for long-running tasks
- ✅ Comprehensive audit logging
- ✅ Prometheus metrics for task operations

### Endpoints Summary

**Task Queue Endpoints** (4):
1. `GET /admin/task-queue` - List tasks with filters (status, type, pagination)
2. `GET /admin/task-queue/{id}` - Get task details
3. `POST /admin/task-queue/{id}/cancel` - Cancel pending/running task
4. `POST /admin/task-queue/{id}/retry` - Retry failed task

**Scheduled Tasks Endpoints** (6):
5. `GET /admin/scheduled-tasks` - List scheduled tasks with filters
6. `POST /admin/scheduled-tasks` - Create new scheduled task
7. `GET /admin/scheduled-tasks/{id}` - Get scheduled task details
8. `PUT /admin/scheduled-tasks/{id}` - Update scheduled task
9. `DELETE /admin/scheduled-tasks/{id}` - Delete scheduled task
10. `POST /admin/scheduled-tasks/{id}/test` - Test execute scheduled task immediately

---

## Architecture

### Component Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    Admin Panel Frontend                          │
│              (React-Admin Task Queue Views)                      │
└───────────────────────────┬─────────────────────────────────────┘
                            │ HTTP/JSON
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                   FastAPI Backend API                            │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  Router: /admin/task-queue                              │   │
│  │  - List tasks (GET)                                     │   │
│  │  - Get task (GET /{id})                                 │   │
│  │  - Cancel task (POST /{id}/cancel)                      │   │
│  │  - Retry task (POST /{id}/retry)                        │   │
│  └─────────────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  Router: /admin/scheduled-tasks                         │   │
│  │  - List schedules (GET)                                 │   │
│  │  - Create schedule (POST)                               │   │
│  │  - Get schedule (GET /{id})                             │   │
│  │  - Update schedule (PUT /{id})                          │   │
│  │  - Delete schedule (DELETE /{id})                       │   │
│  │  - Test execute (POST /{id}/test)                       │   │
│  └─────────────────────────────────────────────────────────┘   │
│                            │                                     │
│                            ▼                                     │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │         Service Layer                                   │   │
│  │  - TaskQueueService (query, cancel, retry)              │   │
│  │  - ScheduledTaskService (CRUD, validation)              │   │
│  │  - CronValidationService (cron expression parsing)      │   │
│  │  - WorkerSignalService (cancel signal mechanism)        │   │
│  └─────────────────────────────────────────────────────────┘   │
└───────────────────────────┬─────────────────────────────────────┘
                            │ SQLAlchemy ORM
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                      PostgreSQL Database                         │
│  - task_queue table                                             │
│  - scheduled_tasks table                                        │
│  - audit_logs table                                             │
└─────────────────────────────────────────────────────────────────┘
                            ▲
                            │
┌───────────────────────────┴─────────────────────────────────────┐
│                   Background Worker Process                      │
│  - Polls task_queue for pending tasks                           │
│  - Executes tasks (RSS fetch, classification, episode gen)      │
│  - Updates task status and progress                             │
│  - Checks for cancellation signals                              │
└─────────────────────────────────────────────────────────────────┘
```

### Task Types

The system supports the following background task types:

1. **`rss_fetch`**: Fetch RSS feed articles from configured sources
2. **`classification`**: Classify article relevance using LLM
3. **`episode_generation`**: Generate complete podcast episode (topics → script → audio)
4. **`audio_processing`**: Post-process and normalize audio files
5. **`topic_discovery`**: Extract topics from classified articles

### Task States

```
┌─────────┐     ┌─────────┐     ┌───────────┐     ┌───────────┐
│ pending │────▶│ running │────▶│ completed │     │  failed   │
└─────────┘     └─────────┘     └───────────┘     └───────────┘
     │               │                                    │
     │               │                                    │
     └───────────────┴──────▶ cancelled ◀─────────────────┘
                              (terminal)
                                   ▲
                                   │
                             (retry from failed)
```

**Status Values**:
- `pending`: Task queued, waiting for worker
- `running`: Task currently being executed by worker
- `completed`: Task finished successfully
- `failed`: Task encountered error, can be retried
- `cancelled`: Task cancelled by admin (terminal state)

---

## Database Schema

### task_queue Table

```sql
CREATE TABLE task_queue (
    id SERIAL PRIMARY KEY,
    task_type VARCHAR(50) NOT NULL,  -- rss_fetch, classification, episode_generation
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    payload JSONB NOT NULL,  -- Task-specific parameters
    progress_percent INTEGER CHECK (progress_percent >= 0 AND progress_percent <= 100),
    error_message TEXT,
    result JSONB,  -- Task result data
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,

    CONSTRAINT valid_status CHECK (status IN ('pending', 'running', 'completed', 'failed', 'cancelled'))
);

CREATE INDEX idx_task_queue_status ON task_queue(status);
CREATE INDEX idx_task_queue_task_type ON task_queue(task_type);
CREATE INDEX idx_task_queue_created_at ON task_queue(created_at DESC);
```

**Payload Examples**:

```json
// RSS Fetch Task
{
  "rss_source_id": 123,
  "fetch_since": "2025-11-01T00:00:00Z"
}

// Classification Task
{
  "article_ids": [456, 457, 458],
  "podcast_id": 789
}

// Episode Generation Task
{
  "podcast_id": 789,
  "episode_date": "2025-11-07"
}
```

### scheduled_tasks Table

```sql
CREATE TABLE scheduled_tasks (
    id SERIAL PRIMARY KEY,
    task_type VARCHAR(50) NOT NULL,
    cron_expression VARCHAR(100) NOT NULL,  -- Standard cron format: "minute hour day month weekday"
    payload JSONB NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    last_run_at TIMESTAMP,
    next_run_at TIMESTAMP,  -- Calculated from cron expression
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_scheduled_tasks_is_active ON scheduled_tasks(is_active);
CREATE INDEX idx_scheduled_tasks_next_run ON scheduled_tasks(next_run_at) WHERE is_active = TRUE;
```

**Cron Expression Examples**:

```
"0 9 * * *"       # Daily at 9:00 AM
"0 */6 * * *"     # Every 6 hours
"0 0 * * 0"       # Weekly on Sunday at midnight
"0 0 1 * *"       # Monthly on 1st day at midnight
"*/15 * * * *"    # Every 15 minutes
```

---

## Pydantic Schemas

### File: `backend/app/schemas/task_queue.py`

```python
"""
Pydantic schemas for Task Queue API endpoints.

Provides request/response models with validation for:
- Task queue monitoring and control
- Scheduled task management
- Cron expression validation
"""

from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, field_validator
from croniter import croniter


# ============================================================================
# Task Queue Schemas
# ============================================================================

class TaskQueueResponse(BaseModel):
    """Response schema for task queue entry"""

    id: int = Field(..., description="Task ID")
    task_type: str = Field(..., description="Task type identifier")
    status: str = Field(..., description="Current task status")
    payload: Dict[str, Any] = Field(..., description="Task parameters")
    progress_percent: Optional[int] = Field(None, description="Task progress (0-100)")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    result: Optional[Dict[str, Any]] = Field(None, description="Task result data")
    created_at: datetime = Field(..., description="Task creation timestamp")
    started_at: Optional[datetime] = Field(None, description="Task start timestamp")
    completed_at: Optional[datetime] = Field(None, description="Task completion timestamp")

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": 123,
                "task_type": "episode_generation",
                "status": "running",
                "payload": {
                    "podcast_id": 789,
                    "episode_date": "2025-11-07"
                },
                "progress_percent": 45,
                "error_message": None,
                "result": None,
                "created_at": "2025-11-07T10:00:00Z",
                "started_at": "2025-11-07T10:01:00Z",
                "completed_at": None
            }
        }
    }


class TaskQueueListResponse(BaseModel):
    """Response schema for task queue list with pagination"""

    data: List[TaskQueueResponse] = Field(..., description="List of tasks")
    total: int = Field(..., description="Total count of tasks matching filters")
    page: int = Field(..., description="Current page number (1-indexed)")
    page_size: int = Field(..., description="Items per page")

    model_config = {
        "json_schema_extra": {
            "example": {
                "data": [],
                "total": 150,
                "page": 1,
                "page_size": 25
            }
        }
    }


class TaskCancelResponse(BaseModel):
    """Response schema for task cancellation"""

    success: bool = Field(..., description="Whether cancellation was successful")
    task_id: int = Field(..., description="Cancelled task ID")
    previous_status: str = Field(..., description="Task status before cancellation")
    message: str = Field(..., description="Cancellation result message")

    model_config = {
        "json_schema_extra": {
            "example": {
                "success": True,
                "task_id": 123,
                "previous_status": "running",
                "message": "Task cancelled successfully. Worker has been signaled to stop."
            }
        }
    }


class TaskRetryRequest(BaseModel):
    """Request schema for retrying failed task"""

    reason: Optional[str] = Field(
        None,
        description="Reason for retry (for audit log)",
        max_length=500
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "reason": "Temporary API error resolved, retrying task"
            }
        }
    }


class TaskRetryResponse(BaseModel):
    """Response schema for task retry"""

    success: bool = Field(..., description="Whether retry was successful")
    original_task_id: int = Field(..., description="Original failed task ID")
    new_task_id: int = Field(..., description="New task queue entry ID")
    message: str = Field(..., description="Retry result message")

    model_config = {
        "json_schema_extra": {
            "example": {
                "success": True,
                "original_task_id": 123,
                "new_task_id": 456,
                "message": "Task queued for retry with new ID 456"
            }
        }
    }


# ============================================================================
# Scheduled Task Schemas
# ============================================================================

class ScheduledTaskRequest(BaseModel):
    """Request schema for creating/updating scheduled task"""

    task_type: str = Field(
        ...,
        description="Task type to schedule",
        min_length=1,
        max_length=50
    )
    cron_expression: str = Field(
        ...,
        description="Cron expression (standard 5-field format)",
        min_length=9,
        max_length=100
    )
    payload: Dict[str, Any] = Field(
        ...,
        description="Task parameters (JSON)"
    )
    is_active: bool = Field(
        default=True,
        description="Whether schedule is active"
    )

    @field_validator('cron_expression')
    @classmethod
    def validate_cron_expression(cls, v: str) -> str:
        """Validate cron expression format"""
        try:
            # croniter validates the expression
            croniter(v)
        except (ValueError, KeyError) as e:
            raise ValueError(f"Invalid cron expression: {str(e)}")
        return v

    @field_validator('task_type')
    @classmethod
    def validate_task_type(cls, v: str) -> str:
        """Validate task type is in allowed list"""
        allowed_types = [
            'rss_fetch',
            'classification',
            'episode_generation',
            'audio_processing',
            'topic_discovery'
        ]
        if v not in allowed_types:
            raise ValueError(
                f"Invalid task_type. Must be one of: {', '.join(allowed_types)}"
            )
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "task_type": "rss_fetch",
                "cron_expression": "0 */6 * * *",
                "payload": {
                    "rss_source_id": 123
                },
                "is_active": True
            }
        }
    }


class ScheduledTaskResponse(BaseModel):
    """Response schema for scheduled task"""

    id: int = Field(..., description="Scheduled task ID")
    task_type: str = Field(..., description="Task type identifier")
    cron_expression: str = Field(..., description="Cron expression")
    payload: Dict[str, Any] = Field(..., description="Task parameters")
    is_active: bool = Field(..., description="Whether schedule is active")
    last_run_at: Optional[datetime] = Field(None, description="Last execution timestamp")
    next_run_at: Optional[datetime] = Field(None, description="Next scheduled execution")
    created_at: datetime = Field(..., description="Schedule creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": 456,
                "task_type": "rss_fetch",
                "cron_expression": "0 */6 * * *",
                "payload": {
                    "rss_source_id": 123
                },
                "is_active": True,
                "last_run_at": "2025-11-07T06:00:00Z",
                "next_run_at": "2025-11-07T12:00:00Z",
                "created_at": "2025-11-01T00:00:00Z",
                "updated_at": "2025-11-07T06:00:05Z"
            }
        }
    }


class ScheduledTaskListResponse(BaseModel):
    """Response schema for scheduled tasks list with pagination"""

    data: List[ScheduledTaskResponse] = Field(..., description="List of scheduled tasks")
    total: int = Field(..., description="Total count matching filters")
    page: int = Field(..., description="Current page number (1-indexed)")
    page_size: int = Field(..., description="Items per page")

    model_config = {
        "json_schema_extra": {
            "example": {
                "data": [],
                "total": 15,
                "page": 1,
                "page_size": 25
            }
        }
    }


class ScheduledTaskTestExecuteResponse(BaseModel):
    """Response schema for test execution of scheduled task"""

    success: bool = Field(..., description="Whether test execution was queued")
    scheduled_task_id: int = Field(..., description="Scheduled task ID")
    queued_task_id: int = Field(..., description="New task queue entry ID")
    message: str = Field(..., description="Test execution result message")

    model_config = {
        "json_schema_extra": {
            "example": {
                "success": True,
                "scheduled_task_id": 456,
                "queued_task_id": 789,
                "message": "Scheduled task queued for immediate execution with task ID 789"
            }
        }
    }
```

---

## API Endpoints

### File: `backend/app/api/v1/admin/task_queue.py`

```python
"""
Task Queue Monitoring API endpoints.

Provides admin endpoints for:
- Monitoring background task execution
- Cancelling and retrying tasks
- Managing scheduled tasks (cron-based)
"""

from datetime import datetime
from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from croniter import croniter
import structlog

from app.core.database import get_db
from app.core.auth import require_admin
from app.models.user import User
from app.models.task_queue import TaskQueue, ScheduledTask
from app.models.audit_log import AuditLog
from app.schemas.task_queue import (
    TaskQueueResponse,
    TaskQueueListResponse,
    TaskCancelResponse,
    TaskRetryRequest,
    TaskRetryResponse,
    ScheduledTaskRequest,
    ScheduledTaskResponse,
    ScheduledTaskListResponse,
    ScheduledTaskTestExecuteResponse,
)
from app.services.worker_signal_service import WorkerSignalService
from prometheus_client import Counter, Histogram

logger = structlog.get_logger()

# Prometheus metrics
task_operations = Counter(
    "admin_task_operations_total",
    "Total task queue operations",
    ["operation_type", "success"]
)

task_response_time = Histogram(
    "admin_task_response_seconds",
    "Task queue response time",
    ["endpoint"]
)

scheduled_task_operations = Counter(
    "admin_scheduled_task_operations_total",
    "Total scheduled task operations",
    ["operation_type", "success"]
)

router = APIRouter(prefix="/admin", tags=["Task Queue Admin"])


# ============================================================================
# Task Queue Endpoints
# ============================================================================

@router.get(
    "/task-queue",
    response_model=TaskQueueListResponse,
    summary="List task queue with filters",
    description="""
    Retrieve paginated list of task queue entries with optional filters.

    **Filters**:
    - status: Filter by task status (pending, running, completed, failed, cancelled)
    - task_type: Filter by task type (rss_fetch, classification, episode_generation)
    - created_after: Filter tasks created after this timestamp (ISO 8601)
    - created_before: Filter tasks created before this timestamp (ISO 8601)

    **Pagination**:
    - page: Page number (1-indexed, default: 1)
    - page_size: Items per page (default: 25, max: 100)

    **Sorting**: Always sorted by created_at DESC (newest first)
    """
)
async def list_tasks(
    status: Optional[str] = Query(None, description="Filter by status"),
    task_type: Optional[str] = Query(None, description="Filter by task type"),
    created_after: Optional[datetime] = Query(None, description="Filter created after"),
    created_before: Optional[datetime] = Query(None, description="Filter created before"),
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(25, ge=1, le=100, description="Items per page"),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> TaskQueueListResponse:
    """List task queue entries with filters and pagination"""

    with task_response_time.labels(endpoint="list_tasks").time():
        try:
            # Build query with filters
            query = select(TaskQueue)
            count_query = select(func.count(TaskQueue.id))

            filters = []

            if status:
                valid_statuses = ['pending', 'running', 'completed', 'failed', 'cancelled']
                if status not in valid_statuses:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
                    )
                filters.append(TaskQueue.status == status)

            if task_type:
                valid_types = ['rss_fetch', 'classification', 'episode_generation', 'audio_processing', 'topic_discovery']
                if task_type not in valid_types:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Invalid task_type. Must be one of: {', '.join(valid_types)}"
                    )
                filters.append(TaskQueue.task_type == task_type)

            if created_after:
                filters.append(TaskQueue.created_at >= created_after)

            if created_before:
                filters.append(TaskQueue.created_at <= created_before)

            # Apply filters
            if filters:
                query = query.where(and_(*filters))
                count_query = count_query.where(and_(*filters))

            # Get total count
            count_result = await session.execute(count_query)
            total = count_result.scalar() or 0

            # Apply pagination and sorting
            offset = (page - 1) * page_size
            query = query.order_by(TaskQueue.created_at.desc()).offset(offset).limit(page_size)

            # Execute query
            result = await session.execute(query)
            tasks = result.scalars().all()

            logger.info(
                "task_queue_list_success",
                admin_id=admin.id,
                filters={"status": status, "task_type": task_type},
                total=total,
                returned=len(tasks)
            )

            task_operations.labels(operation_type="list", success=True).inc()

            return TaskQueueListResponse(
                data=[TaskQueueResponse.model_validate(t) for t in tasks],
                total=total,
                page=page,
                page_size=page_size
            )

        except HTTPException:
            raise
        except Exception as e:
            logger.error(
                "task_queue_list_error",
                admin_id=admin.id,
                error=str(e)
            )
            task_operations.labels(operation_type="list", success=False).inc()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to retrieve task queue"
            )


@router.get(
    "/task-queue/{task_id}",
    response_model=TaskQueueResponse,
    summary="Get task details",
    description="Retrieve detailed information about a specific task queue entry"
)
async def get_task(
    task_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> TaskQueueResponse:
    """Get task queue entry by ID"""

    with task_response_time.labels(endpoint="get_task").time():
        try:
            task = await session.get(TaskQueue, task_id)

            if not task:
                logger.warning(
                    "task_not_found",
                    task_id=task_id,
                    admin_id=admin.id
                )
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Task with ID {task_id} not found"
                )

            logger.info(
                "task_get_success",
                task_id=task_id,
                admin_id=admin.id,
                task_status=task.status
            )

            task_operations.labels(operation_type="get", success=True).inc()

            return TaskQueueResponse.model_validate(task)

        except HTTPException:
            raise
        except Exception as e:
            logger.error(
                "task_get_error",
                task_id=task_id,
                admin_id=admin.id,
                error=str(e)
            )
            task_operations.labels(operation_type="get", success=False).inc()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to retrieve task"
            )


@router.post(
    "/task-queue/{task_id}/cancel",
    response_model=TaskCancelResponse,
    summary="Cancel task",
    description="""
    Cancel a pending or running task.

    **Behavior**:
    - Only pending or running tasks can be cancelled
    - Completed, failed, or already cancelled tasks cannot be cancelled
    - Worker process is signaled to stop execution (if running)
    - Task status is updated to 'cancelled'
    - Audit log entry is created

    **Note**: Cancellation is best-effort. Running tasks may complete before receiving signal.
    """
)
async def cancel_task(
    task_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> TaskCancelResponse:
    """Cancel pending or running task"""

    with task_response_time.labels(endpoint="cancel_task").time():
        try:
            task = await session.get(TaskQueue, task_id)

            if not task:
                logger.warning(
                    "cancel_task_not_found",
                    task_id=task_id,
                    admin_id=admin.id
                )
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Task with ID {task_id} not found"
                )

            # Validate task can be cancelled
            if task.status not in ['pending', 'running']:
                logger.warning(
                    "cancel_task_invalid_status",
                    task_id=task_id,
                    current_status=task.status,
                    admin_id=admin.id
                )
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cannot cancel task with status '{task.status}'. Only pending or running tasks can be cancelled."
                )

            previous_status = task.status

            # Update task status
            task.status = 'cancelled'
            task.completed_at = datetime.utcnow()

            # Signal worker to stop (if running)
            if previous_status == 'running':
                try:
                    await WorkerSignalService.signal_cancel(task_id)
                except Exception as signal_error:
                    logger.warning(
                        "cancel_signal_failed",
                        task_id=task_id,
                        error=str(signal_error)
                    )
                    # Continue with cancellation even if signal fails

            # Create audit log
            audit_log = AuditLog(
                user_id=admin.id,
                action_type="task_cancelled",
                resource_type="task_queue",
                resource_id=task.id,
                details={
                    "previous_status": previous_status,
                    "task_type": task.task_type,
                    "cancelled_at": task.completed_at.isoformat()
                }
            )
            session.add(audit_log)

            await session.commit()

            logger.info(
                "task_cancelled",
                task_id=task_id,
                previous_status=previous_status,
                admin_id=admin.id
            )

            task_operations.labels(operation_type="cancel", success=True).inc()

            return TaskCancelResponse(
                success=True,
                task_id=task_id,
                previous_status=previous_status,
                message="Task cancelled successfully. Worker has been signaled to stop." if previous_status == 'running' else "Task cancelled successfully."
            )

        except HTTPException:
            raise
        except Exception as e:
            logger.error(
                "cancel_task_error",
                task_id=task_id,
                admin_id=admin.id,
                error=str(e)
            )
            task_operations.labels(operation_type="cancel", success=False).inc()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to cancel task"
            )


@router.post(
    "/task-queue/{task_id}/retry",
    response_model=TaskRetryResponse,
    summary="Retry failed task",
    description="""
    Retry a failed task by creating a new task queue entry.

    **Behavior**:
    - Only failed tasks can be retried
    - Creates new task queue entry with same payload
    - Original task remains in 'failed' state for audit trail
    - New task has fresh ID and 'pending' status
    - Audit log tracks retry operation

    **Use Case**: Retry tasks that failed due to temporary issues (API errors, network issues)
    """
)
async def retry_task(
    task_id: int,
    request: TaskRetryRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> TaskRetryResponse:
    """Retry a failed task"""

    with task_response_time.labels(endpoint="retry_task").time():
        try:
            task = await session.get(TaskQueue, task_id)

            if not task:
                logger.warning(
                    "retry_task_not_found",
                    task_id=task_id,
                    admin_id=admin.id
                )
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Task with ID {task_id} not found"
                )

            # Validate task can be retried
            if task.status != 'failed':
                logger.warning(
                    "retry_task_invalid_status",
                    task_id=task_id,
                    current_status=task.status,
                    admin_id=admin.id
                )
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cannot retry task with status '{task.status}'. Only failed tasks can be retried."
                )

            # Create new task queue entry
            new_task = TaskQueue(
                task_type=task.task_type,
                status='pending',
                payload=task.payload,
                progress_percent=0,
                error_message=None,
                result=None
            )
            session.add(new_task)
            await session.flush()  # Get new task ID

            # Create audit log
            audit_log = AuditLog(
                user_id=admin.id,
                action_type="task_retried",
                resource_type="task_queue",
                resource_id=new_task.id,
                details={
                    "original_task_id": task_id,
                    "task_type": task.task_type,
                    "retry_reason": request.reason,
                    "original_error": task.error_message
                }
            )
            session.add(audit_log)

            await session.commit()

            logger.info(
                "task_retried",
                original_task_id=task_id,
                new_task_id=new_task.id,
                admin_id=admin.id,
                retry_reason=request.reason
            )

            task_operations.labels(operation_type="retry", success=True).inc()

            return TaskRetryResponse(
                success=True,
                original_task_id=task_id,
                new_task_id=new_task.id,
                message=f"Task queued for retry with new ID {new_task.id}"
            )

        except HTTPException:
            raise
        except Exception as e:
            logger.error(
                "retry_task_error",
                task_id=task_id,
                admin_id=admin.id,
                error=str(e)
            )
            task_operations.labels(operation_type="retry", success=False).inc()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to retry task"
            )


# ============================================================================
# Scheduled Tasks Endpoints
# ============================================================================

@router.get(
    "/scheduled-tasks",
    response_model=ScheduledTaskListResponse,
    summary="List scheduled tasks",
    description="""
    Retrieve paginated list of scheduled tasks with optional filters.

    **Filters**:
    - is_active: Filter by active status (true/false)
    - task_type: Filter by task type

    **Pagination**:
    - page: Page number (1-indexed, default: 1)
    - page_size: Items per page (default: 25, max: 100)

    **Sorting**: Sorted by next_run_at ASC (soonest first) for active tasks
    """
)
async def list_scheduled_tasks(
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    task_type: Optional[str] = Query(None, description="Filter by task type"),
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(25, ge=1, le=100, description="Items per page"),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> ScheduledTaskListResponse:
    """List scheduled tasks with filters and pagination"""

    with task_response_time.labels(endpoint="list_scheduled_tasks").time():
        try:
            # Build query with filters
            query = select(ScheduledTask)
            count_query = select(func.count(ScheduledTask.id))

            filters = []

            if is_active is not None:
                filters.append(ScheduledTask.is_active == is_active)

            if task_type:
                filters.append(ScheduledTask.task_type == task_type)

            # Apply filters
            if filters:
                query = query.where(and_(*filters))
                count_query = count_query.where(and_(*filters))

            # Get total count
            count_result = await session.execute(count_query)
            total = count_result.scalar() or 0

            # Apply pagination and sorting
            offset = (page - 1) * page_size
            query = query.order_by(ScheduledTask.next_run_at.asc().nullslast()).offset(offset).limit(page_size)

            # Execute query
            result = await session.execute(query)
            scheduled_tasks = result.scalars().all()

            logger.info(
                "scheduled_tasks_list_success",
                admin_id=admin.id,
                filters={"is_active": is_active, "task_type": task_type},
                total=total,
                returned=len(scheduled_tasks)
            )

            scheduled_task_operations.labels(operation_type="list", success=True).inc()

            return ScheduledTaskListResponse(
                data=[ScheduledTaskResponse.model_validate(st) for st in scheduled_tasks],
                total=total,
                page=page,
                page_size=page_size
            )

        except HTTPException:
            raise
        except Exception as e:
            logger.error(
                "scheduled_tasks_list_error",
                admin_id=admin.id,
                error=str(e)
            )
            scheduled_task_operations.labels(operation_type="list", success=False).inc()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to retrieve scheduled tasks"
            )


@router.post(
    "/scheduled-tasks",
    response_model=ScheduledTaskResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create scheduled task",
    description="""
    Create a new scheduled task with cron expression.

    **Cron Expression Format** (5 fields):
    - Minute (0-59)
    - Hour (0-23)
    - Day of month (1-31)
    - Month (1-12)
    - Day of week (0-6, 0=Sunday)

    **Examples**:
    - `"0 9 * * *"` - Daily at 9:00 AM
    - `"0 */6 * * *"` - Every 6 hours
    - `"0 0 * * 0"` - Weekly on Sunday at midnight
    - `"*/15 * * * *"` - Every 15 minutes

    **Next Run Calculation**: System automatically calculates next_run_at based on cron expression
    """
)
async def create_scheduled_task(
    request: ScheduledTaskRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> ScheduledTaskResponse:
    """Create new scheduled task"""

    with task_response_time.labels(endpoint="create_scheduled_task").time():
        try:
            # Calculate next_run_at
            now = datetime.utcnow()
            cron = croniter(request.cron_expression, now)
            next_run = cron.get_next(datetime)

            # Create scheduled task
            scheduled_task = ScheduledTask(
                task_type=request.task_type,
                cron_expression=request.cron_expression,
                payload=request.payload,
                is_active=request.is_active,
                next_run_at=next_run if request.is_active else None
            )
            session.add(scheduled_task)
            await session.flush()  # Get scheduled task ID

            # Create audit log
            audit_log = AuditLog(
                user_id=admin.id,
                action_type="scheduled_task_created",
                resource_type="scheduled_task",
                resource_id=scheduled_task.id,
                details={
                    "task_type": request.task_type,
                    "cron_expression": request.cron_expression,
                    "is_active": request.is_active,
                    "next_run_at": next_run.isoformat() if request.is_active else None
                }
            )
            session.add(audit_log)

            await session.commit()
            await session.refresh(scheduled_task)

            logger.info(
                "scheduled_task_created",
                scheduled_task_id=scheduled_task.id,
                task_type=request.task_type,
                cron_expression=request.cron_expression,
                admin_id=admin.id
            )

            scheduled_task_operations.labels(operation_type="create", success=True).inc()

            return ScheduledTaskResponse.model_validate(scheduled_task)

        except HTTPException:
            raise
        except Exception as e:
            logger.error(
                "scheduled_task_create_error",
                admin_id=admin.id,
                error=str(e)
            )
            scheduled_task_operations.labels(operation_type="create", success=False).inc()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create scheduled task"
            )


@router.get(
    "/scheduled-tasks/{scheduled_task_id}",
    response_model=ScheduledTaskResponse,
    summary="Get scheduled task details",
    description="Retrieve detailed information about a specific scheduled task"
)
async def get_scheduled_task(
    scheduled_task_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> ScheduledTaskResponse:
    """Get scheduled task by ID"""

    with task_response_time.labels(endpoint="get_scheduled_task").time():
        try:
            scheduled_task = await session.get(ScheduledTask, scheduled_task_id)

            if not scheduled_task:
                logger.warning(
                    "scheduled_task_not_found",
                    scheduled_task_id=scheduled_task_id,
                    admin_id=admin.id
                )
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Scheduled task with ID {scheduled_task_id} not found"
                )

            logger.info(
                "scheduled_task_get_success",
                scheduled_task_id=scheduled_task_id,
                admin_id=admin.id
            )

            scheduled_task_operations.labels(operation_type="get", success=True).inc()

            return ScheduledTaskResponse.model_validate(scheduled_task)

        except HTTPException:
            raise
        except Exception as e:
            logger.error(
                "scheduled_task_get_error",
                scheduled_task_id=scheduled_task_id,
                admin_id=admin.id,
                error=str(e)
            )
            scheduled_task_operations.labels(operation_type="get", success=False).inc()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to retrieve scheduled task"
            )


@router.put(
    "/scheduled-tasks/{scheduled_task_id}",
    response_model=ScheduledTaskResponse,
    summary="Update scheduled task",
    description="""
    Update scheduled task configuration.

    **Updatable Fields**:
    - cron_expression: New schedule (automatically recalculates next_run_at)
    - payload: Updated task parameters
    - is_active: Enable/disable schedule

    **Note**: Changing cron_expression recalculates next_run_at immediately
    """
)
async def update_scheduled_task(
    scheduled_task_id: int,
    request: ScheduledTaskRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> ScheduledTaskResponse:
    """Update scheduled task"""

    with task_response_time.labels(endpoint="update_scheduled_task").time():
        try:
            scheduled_task = await session.get(ScheduledTask, scheduled_task_id)

            if not scheduled_task:
                logger.warning(
                    "scheduled_task_update_not_found",
                    scheduled_task_id=scheduled_task_id,
                    admin_id=admin.id
                )
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Scheduled task with ID {scheduled_task_id} not found"
                )

            # Track changes for audit log
            changes = {}

            if scheduled_task.task_type != request.task_type:
                changes['task_type'] = {"old": scheduled_task.task_type, "new": request.task_type}
                scheduled_task.task_type = request.task_type

            if scheduled_task.cron_expression != request.cron_expression:
                changes['cron_expression'] = {"old": scheduled_task.cron_expression, "new": request.cron_expression}
                scheduled_task.cron_expression = request.cron_expression

                # Recalculate next_run_at
                if request.is_active:
                    now = datetime.utcnow()
                    cron = croniter(request.cron_expression, now)
                    scheduled_task.next_run_at = cron.get_next(datetime)

            if scheduled_task.payload != request.payload:
                changes['payload'] = {"old": scheduled_task.payload, "new": request.payload}
                scheduled_task.payload = request.payload

            if scheduled_task.is_active != request.is_active:
                changes['is_active'] = {"old": scheduled_task.is_active, "new": request.is_active}
                scheduled_task.is_active = request.is_active

                # Update next_run_at based on active status
                if request.is_active and not scheduled_task.next_run_at:
                    now = datetime.utcnow()
                    cron = croniter(scheduled_task.cron_expression, now)
                    scheduled_task.next_run_at = cron.get_next(datetime)
                elif not request.is_active:
                    scheduled_task.next_run_at = None

            scheduled_task.updated_at = datetime.utcnow()

            # Create audit log
            audit_log = AuditLog(
                user_id=admin.id,
                action_type="scheduled_task_updated",
                resource_type="scheduled_task",
                resource_id=scheduled_task.id,
                details={"changes": changes}
            )
            session.add(audit_log)

            await session.commit()
            await session.refresh(scheduled_task)

            logger.info(
                "scheduled_task_updated",
                scheduled_task_id=scheduled_task_id,
                changes=changes,
                admin_id=admin.id
            )

            scheduled_task_operations.labels(operation_type="update", success=True).inc()

            return ScheduledTaskResponse.model_validate(scheduled_task)

        except HTTPException:
            raise
        except Exception as e:
            logger.error(
                "scheduled_task_update_error",
                scheduled_task_id=scheduled_task_id,
                admin_id=admin.id,
                error=str(e)
            )
            scheduled_task_operations.labels(operation_type="update", success=False).inc()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update scheduled task"
            )


@router.delete(
    "/scheduled-tasks/{scheduled_task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete scheduled task",
    description="""
    Permanently delete a scheduled task.

    **Warning**: This action cannot be undone. The schedule will be permanently removed.

    **Behavior**:
    - Scheduled task is deleted from database
    - Future executions will not occur
    - Past execution history (in task_queue) is preserved
    - Audit log entry is created
    """
)
async def delete_scheduled_task(
    scheduled_task_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> None:
    """Delete scheduled task"""

    with task_response_time.labels(endpoint="delete_scheduled_task").time():
        try:
            scheduled_task = await session.get(ScheduledTask, scheduled_task_id)

            if not scheduled_task:
                logger.warning(
                    "scheduled_task_delete_not_found",
                    scheduled_task_id=scheduled_task_id,
                    admin_id=admin.id
                )
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Scheduled task with ID {scheduled_task_id} not found"
                )

            # Create audit log before deletion
            audit_log = AuditLog(
                user_id=admin.id,
                action_type="scheduled_task_deleted",
                resource_type="scheduled_task",
                resource_id=scheduled_task.id,
                details={
                    "task_type": scheduled_task.task_type,
                    "cron_expression": scheduled_task.cron_expression,
                    "was_active": scheduled_task.is_active
                }
            )
            session.add(audit_log)

            # Delete scheduled task
            await session.delete(scheduled_task)
            await session.commit()

            logger.info(
                "scheduled_task_deleted",
                scheduled_task_id=scheduled_task_id,
                admin_id=admin.id
            )

            scheduled_task_operations.labels(operation_type="delete", success=True).inc()

        except HTTPException:
            raise
        except Exception as e:
            logger.error(
                "scheduled_task_delete_error",
                scheduled_task_id=scheduled_task_id,
                admin_id=admin.id,
                error=str(e)
            )
            scheduled_task_operations.labels(operation_type="delete", success=False).inc()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete scheduled task"
            )


@router.post(
    "/scheduled-tasks/{scheduled_task_id}/test",
    response_model=ScheduledTaskTestExecuteResponse,
    summary="Test execute scheduled task",
    description="""
    Execute a scheduled task immediately for testing purposes.

    **Behavior**:
    - Creates new task queue entry with same payload as scheduled task
    - Task is queued with 'pending' status
    - Returns new task queue entry ID for monitoring
    - Does NOT update last_run_at or next_run_at for scheduled task
    - Can be used even if scheduled task is inactive

    **Use Case**: Test scheduled task configuration before activating
    """
)
async def test_execute_scheduled_task(
    scheduled_task_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db)
) -> ScheduledTaskTestExecuteResponse:
    """Execute scheduled task immediately for testing"""

    with task_response_time.labels(endpoint="test_execute").time():
        try:
            scheduled_task = await session.get(ScheduledTask, scheduled_task_id)

            if not scheduled_task:
                logger.warning(
                    "scheduled_task_test_not_found",
                    scheduled_task_id=scheduled_task_id,
                    admin_id=admin.id
                )
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Scheduled task with ID {scheduled_task_id} not found"
                )

            # Create task queue entry
            task_queue_entry = TaskQueue(
                task_type=scheduled_task.task_type,
                status='pending',
                payload=scheduled_task.payload,
                progress_percent=0
            )
            session.add(task_queue_entry)
            await session.flush()  # Get task queue entry ID

            # Create audit log
            audit_log = AuditLog(
                user_id=admin.id,
                action_type="scheduled_task_test_executed",
                resource_type="scheduled_task",
                resource_id=scheduled_task.id,
                details={
                    "queued_task_id": task_queue_entry.id,
                    "task_type": scheduled_task.task_type
                }
            )
            session.add(audit_log)

            await session.commit()

            logger.info(
                "scheduled_task_test_executed",
                scheduled_task_id=scheduled_task_id,
                queued_task_id=task_queue_entry.id,
                admin_id=admin.id
            )

            scheduled_task_operations.labels(operation_type="test_execute", success=True).inc()

            return ScheduledTaskTestExecuteResponse(
                success=True,
                scheduled_task_id=scheduled_task_id,
                queued_task_id=task_queue_entry.id,
                message=f"Scheduled task queued for immediate execution with task ID {task_queue_entry.id}"
            )

        except HTTPException:
            raise
        except Exception as e:
            logger.error(
                "scheduled_task_test_error",
                scheduled_task_id=scheduled_task_id,
                admin_id=admin.id,
                error=str(e)
            )
            scheduled_task_operations.labels(operation_type="test_execute", success=False).inc()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to test execute scheduled task"
            )
```

---

## Service Layer

### File: `backend/app/services/worker_signal_service.py`

```python
"""
Worker Signal Service for task cancellation.

Provides mechanism for admin API to signal background workers to cancel tasks.
Implementation uses database flag checked by worker process.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import structlog

from app.models.task_queue import TaskQueue

logger = structlog.get_logger()


class WorkerSignalService:
    """Service for signaling background workers"""

    @classmethod
    async def signal_cancel(cls, task_id: int) -> None:
        """
        Signal worker to cancel task.

        Current implementation uses database status flag.
        Worker process checks task status periodically and stops if cancelled.

        Future implementations could use:
        - Redis pub/sub
        - Message queue signals
        - Unix signals (if same host)

        Args:
            task_id: ID of task to cancel

        Raises:
            Exception: If signaling fails
        """
        logger.info(
            "worker_cancel_signal_sent",
            task_id=task_id,
            mechanism="database_flag"
        )

        # Database flag is already set by cancel_task endpoint
        # This method exists for future signal mechanism expansion
        pass
```

---

## Worker Integration

### Worker Process Requirements

Background worker processes MUST implement the following for proper integration:

#### 1. Task Status Updates

```python
# Worker pseudo-code
async def execute_task(task_id: int):
    task = await get_task(task_id)

    # Update to running
    task.status = 'running'
    task.started_at = datetime.utcnow()
    await session.commit()

    try:
        # Execute task with progress updates
        for step in task_steps:
            # Check for cancellation
            await session.refresh(task)
            if task.status == 'cancelled':
                logger.info("task_cancelled_by_admin", task_id=task_id)
                return

            # Update progress
            task.progress_percent = calculate_progress(step)
            await session.commit()

            # Execute step
            await execute_step(step)

        # Mark completed
        task.status = 'completed'
        task.completed_at = datetime.utcnow()
        task.progress_percent = 100
        await session.commit()

    except Exception as e:
        # Mark failed
        task.status = 'failed'
        task.error_message = str(e)
        task.completed_at = datetime.utcnow()
        await session.commit()
```

#### 2. Cancellation Check Pattern

Workers should check for cancellation:
- **Frequency**: Every 5-10 seconds during execution
- **Method**: Refresh task from database and check status
- **Action**: If `status == 'cancelled'`, stop execution gracefully

```python
async def check_cancellation(session: AsyncSession, task_id: int) -> bool:
    """Check if task has been cancelled by admin"""
    result = await session.execute(
        select(TaskQueue.status).where(TaskQueue.id == task_id)
    )
    status = result.scalar_one()
    return status == 'cancelled'
```

#### 3. Progress Tracking

Workers should update `progress_percent` field:

```python
# Calculate progress based on task structure
def calculate_progress(current_step: int, total_steps: int) -> int:
    return int((current_step / total_steps) * 100)

# Example for episode generation
progress_stages = {
    "fetching_articles": 10,
    "generating_topics": 30,
    "writing_script": 60,
    "generating_audio": 85,
    "finalizing": 100
}
```

---

## Observability

### Structured Logging

All endpoints implement structured logging with contextual information:

```python
import structlog

logger = structlog.get_logger()

# Success logging
logger.info(
    "task_cancelled",
    task_id=task_id,
    previous_status=previous_status,
    admin_id=admin.id
)

# Error logging
logger.error(
    "cancel_task_error",
    task_id=task_id,
    admin_id=admin.id,
    error=str(e)
)
```

### Prometheus Metrics

**Task Queue Metrics**:

```python
from prometheus_client import Counter, Histogram

# Operation counter
task_operations = Counter(
    "admin_task_operations_total",
    "Total task queue operations",
    ["operation_type", "success"]
)

# Response time histogram
task_response_time = Histogram(
    "admin_task_response_seconds",
    "Task queue response time",
    ["endpoint"]
)

# Usage
task_operations.labels(operation_type="cancel", success=True).inc()
```

**Scheduled Task Metrics**:

```python
scheduled_task_operations = Counter(
    "admin_scheduled_task_operations_total",
    "Total scheduled task operations",
    ["operation_type", "success"]
)
```

### Audit Logging

All operations create audit log entries:

```python
audit_log = AuditLog(
    user_id=admin.id,
    action_type="task_cancelled",
    resource_type="task_queue",
    resource_id=task.id,
    details={
        "previous_status": previous_status,
        "task_type": task.task_type,
        "cancelled_at": task.completed_at.isoformat()
    }
)
session.add(audit_log)
```

**Audit Log Actions**:
- `task_cancelled`
- `task_retried`
- `scheduled_task_created`
- `scheduled_task_updated`
- `scheduled_task_deleted`
- `scheduled_task_test_executed`

---

## TDD Implementation Plan

### Phase 1: Setup (30 minutes)

**RED**: Write test fixtures

```python
# tests/unit/api/admin/test_task_queue.py

import pytest
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession

@pytest.fixture
async def sample_task_pending(test_db: AsyncSession):
    """Create sample pending task"""
    task = TaskQueue(
        task_type="episode_generation",
        status="pending",
        payload={"podcast_id": 123, "episode_date": "2025-11-07"},
        progress_percent=0
    )
    test_db.add(task)
    await test_db.commit()
    await test_db.refresh(task)
    return task

@pytest.fixture
async def sample_task_running(test_db: AsyncSession):
    """Create sample running task"""
    task = TaskQueue(
        task_type="rss_fetch",
        status="running",
        payload={"rss_source_id": 456},
        progress_percent=45,
        started_at=datetime.utcnow()
    )
    test_db.add(task)
    await test_db.commit()
    await test_db.refresh(task)
    return task

@pytest.fixture
async def sample_task_failed(test_db: AsyncSession):
    """Create sample failed task"""
    task = TaskQueue(
        task_type="classification",
        status="failed",
        payload={"article_ids": [1, 2, 3]},
        error_message="LLM API timeout",
        started_at=datetime.utcnow() - timedelta(minutes=5),
        completed_at=datetime.utcnow()
    )
    test_db.add(task)
    await test_db.commit()
    await test_db.refresh(task)
    return task

@pytest.fixture
async def sample_scheduled_task(test_db: AsyncSession):
    """Create sample scheduled task"""
    task = ScheduledTask(
        task_type="rss_fetch",
        cron_expression="0 */6 * * *",
        payload={"rss_source_id": 789},
        is_active=True,
        next_run_at=datetime.utcnow() + timedelta(hours=2)
    )
    test_db.add(task)
    await test_db.commit()
    await test_db.refresh(task)
    return task
```

---

### Phase 2: Task Queue Tests (15 tests)

#### List Tasks (4 tests)

**RED-1**: Test list all tasks

```python
@pytest.mark.asyncio
async def test_list_tasks_all(client, admin_token, sample_task_pending, sample_task_running):
    """Should list all tasks with pagination"""
    response = await client.get(
        "/admin/task-queue",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "total" in data
    assert data["total"] >= 2
    assert len(data["data"]) >= 2
    assert all("id" in task for task in data["data"])
```

**GREEN-1**: Implement list endpoint → test passes

**RED-2**: Test filter by status

```python
@pytest.mark.asyncio
async def test_list_tasks_filter_by_status(
    client, admin_token, sample_task_pending, sample_task_running, sample_task_failed
):
    """Should filter tasks by status"""
    response = await client.get(
        "/admin/task-queue?status=failed",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert all(task["status"] == "failed" for task in data["data"])
```

**GREEN-2**: Implement status filter → test passes

**RED-3**: Test filter by task type

```python
@pytest.mark.asyncio
async def test_list_tasks_filter_by_type(client, admin_token):
    """Should filter tasks by task_type"""
    response = await client.get(
        "/admin/task-queue?task_type=episode_generation",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert all(task["task_type"] == "episode_generation" for task in data["data"])
```

**GREEN-3**: Implement task_type filter → test passes

**RED-4**: Test pagination

```python
@pytest.mark.asyncio
async def test_list_tasks_pagination(client, admin_token, test_db):
    """Should paginate task list"""
    # Create 30 tasks
    for i in range(30):
        task = TaskQueue(task_type="rss_fetch", status="pending", payload={})
        test_db.add(task)
    await test_db.commit()

    # Get first page
    response1 = await client.get(
        "/admin/task-queue?page=1&page_size=10",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response1.status_code == 200
    data1 = response1.json()
    assert len(data1["data"]) == 10
    assert data1["page"] == 1

    # Get second page
    response2 = await client.get(
        "/admin/task-queue?page=2&page_size=10",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    data2 = response2.json()
    assert len(data2["data"]) == 10
    assert data2["page"] == 2

    # Verify different tasks
    ids1 = {t["id"] for t in data1["data"]}
    ids2 = {t["id"] for t in data2["data"]}
    assert ids1.isdisjoint(ids2)
```

**GREEN-4**: Implement pagination → test passes

---

#### Get Task (2 tests)

**RED-5**: Test get task success

```python
@pytest.mark.asyncio
async def test_get_task_success(client, admin_token, sample_task_running):
    """Should get task details by ID"""
    response = await client.get(
        f"/admin/task-queue/{sample_task_running.id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == sample_task_running.id
    assert data["status"] == "running"
    assert data["progress_percent"] == 45
```

**GREEN-5**: Implement get endpoint → test passes

**RED-6**: Test get task not found

```python
@pytest.mark.asyncio
async def test_get_task_not_found(client, admin_token):
    """Should return 404 for non-existent task"""
    response = await client.get(
        "/admin/task-queue/99999",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()
```

**GREEN-6**: Add 404 error handling → test passes

---

#### Cancel Task (4 tests)

**RED-7**: Test cancel pending task

```python
@pytest.mark.asyncio
async def test_cancel_pending_task(client, admin_token, sample_task_pending, test_db):
    """Should cancel pending task successfully"""
    response = await client.post(
        f"/admin/task-queue/{sample_task_pending.id}/cancel",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["task_id"] == sample_task_pending.id
    assert data["previous_status"] == "pending"

    # Verify task status updated
    await test_db.refresh(sample_task_pending)
    assert sample_task_pending.status == "cancelled"
    assert sample_task_pending.completed_at is not None
```

**GREEN-7**: Implement cancel endpoint → test passes

**RED-8**: Test cancel running task

```python
@pytest.mark.asyncio
async def test_cancel_running_task(client, admin_token, sample_task_running, test_db):
    """Should cancel running task and signal worker"""
    response = await client.post(
        f"/admin/task-queue/{sample_task_running.id}/cancel",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "Worker has been signaled" in data["message"]

    # Verify task status
    await test_db.refresh(sample_task_running)
    assert sample_task_running.status == "cancelled"
```

**GREEN-8**: Add worker signaling → test passes

**RED-9**: Test reject cancel completed task

```python
@pytest.mark.asyncio
async def test_cancel_completed_task_rejected(client, admin_token, test_db):
    """Should reject cancellation of completed task"""
    task = TaskQueue(
        task_type="rss_fetch",
        status="completed",
        payload={},
        completed_at=datetime.utcnow()
    )
    test_db.add(task)
    await test_db.commit()

    response = await client.post(
        f"/admin/task-queue/{task.id}/cancel",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 400
    assert "Cannot cancel" in response.json()["detail"]
```

**GREEN-9**: Add status validation → test passes

**RED-10**: Test cancel requires admin

```python
@pytest.mark.asyncio
async def test_cancel_task_requires_admin(client, regular_user_token, sample_task_pending):
    """Should reject cancellation from non-admin user"""
    response = await client.post(
        f"/admin/task-queue/{sample_task_pending.id}/cancel",
        headers={"Authorization": f"Bearer {regular_user_token}"}
    )

    assert response.status_code == 403
```

**GREEN-10**: Verify require_admin dependency → test passes

---

#### Retry Task (3 tests)

**RED-11**: Test retry failed task

```python
@pytest.mark.asyncio
async def test_retry_failed_task(client, admin_token, sample_task_failed, test_db):
    """Should retry failed task by creating new task queue entry"""
    response = await client.post(
        f"/admin/task-queue/{sample_task_failed.id}/retry",
        json={"reason": "Temporary API error resolved"},
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["original_task_id"] == sample_task_failed.id
    assert data["new_task_id"] != sample_task_failed.id

    # Verify new task created
    new_task = await test_db.get(TaskQueue, data["new_task_id"])
    assert new_task is not None
    assert new_task.status == "pending"
    assert new_task.task_type == sample_task_failed.task_type
    assert new_task.payload == sample_task_failed.payload

    # Verify original task unchanged
    await test_db.refresh(sample_task_failed)
    assert sample_task_failed.status == "failed"
```

**GREEN-11**: Implement retry endpoint → test passes

**RED-12**: Test reject retry non-failed task

```python
@pytest.mark.asyncio
async def test_retry_non_failed_task_rejected(client, admin_token, sample_task_running):
    """Should reject retry of non-failed task"""
    response = await client.post(
        f"/admin/task-queue/{sample_task_running.id}/retry",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 400
    assert "Only failed tasks can be retried" in response.json()["detail"]
```

**GREEN-12**: Add status validation → test passes

**RED-13**: Test retry creates audit log

```python
@pytest.mark.asyncio
async def test_retry_creates_audit_log(client, admin_token, sample_task_failed, test_db):
    """Should create audit log for retry operation"""
    response = await client.post(
        f"/admin/task-queue/{sample_task_failed.id}/retry",
        json={"reason": "Manual retry after investigation"},
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    new_task_id = response.json()["new_task_id"]

    # Verify audit log
    result = await test_db.execute(
        select(AuditLog).where(
            AuditLog.action_type == "task_retried",
            AuditLog.resource_id == new_task_id
        )
    )
    audit_log = result.scalar_one_or_none()
    assert audit_log is not None
    assert audit_log.details["original_task_id"] == sample_task_failed.id
    assert audit_log.details["retry_reason"] == "Manual retry after investigation"
```

**GREEN-13**: Implement audit logging → test passes

---

#### Progress Tracking (2 tests)

**RED-14**: Test progress update

```python
@pytest.mark.asyncio
async def test_task_progress_tracking(test_db):
    """Should track task progress from 0 to 100"""
    task = TaskQueue(
        task_type="episode_generation",
        status="running",
        payload={},
        progress_percent=0,
        started_at=datetime.utcnow()
    )
    test_db.add(task)
    await test_db.commit()

    # Simulate progress updates
    for progress in [25, 50, 75, 100]:
        task.progress_percent = progress
        await test_db.commit()
        await test_db.refresh(task)
        assert task.progress_percent == progress
```

**GREEN-14**: Verify model supports progress tracking → test passes

**RED-15**: Test progress validation

```python
@pytest.mark.asyncio
async def test_progress_validation(test_db):
    """Should validate progress_percent is between 0 and 100"""
    task = TaskQueue(
        task_type="rss_fetch",
        status="running",
        payload={},
        progress_percent=150  # Invalid
    )

    with pytest.raises(Exception):  # Database constraint violation
        test_db.add(task)
        await test_db.commit()
```

**GREEN-15**: Add CHECK constraint in migration → test passes

---

### Phase 3: Scheduled Tasks Tests (15 tests)

#### Create Scheduled Task (5 tests)

**RED-16**: Test create valid scheduled task

```python
@pytest.mark.asyncio
async def test_create_scheduled_task_success(client, admin_token, test_db):
    """Should create scheduled task with valid cron expression"""
    request_data = {
        "task_type": "rss_fetch",
        "cron_expression": "0 */6 * * *",
        "payload": {"rss_source_id": 123},
        "is_active": True
    }

    response = await client.post(
        "/admin/scheduled-tasks",
        json=request_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 201
    data = response.json()
    assert data["task_type"] == "rss_fetch"
    assert data["cron_expression"] == "0 */6 * * *"
    assert data["is_active"] is True
    assert data["next_run_at"] is not None
```

**GREEN-16**: Implement create endpoint → test passes

**RED-17**: Test reject invalid cron expression

```python
@pytest.mark.asyncio
async def test_create_scheduled_task_invalid_cron(client, admin_token):
    """Should reject invalid cron expression"""
    request_data = {
        "task_type": "rss_fetch",
        "cron_expression": "invalid cron",
        "payload": {},
        "is_active": True
    }

    response = await client.post(
        "/admin/scheduled-tasks",
        json=request_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 422
    assert "cron_expression" in response.json()["detail"][0]["loc"]
```

**GREEN-17**: Add cron validation → test passes

**RED-18**: Test create audit log

```python
@pytest.mark.asyncio
async def test_create_scheduled_task_audit_log(client, admin_token, test_db):
    """Should create audit log for scheduled task creation"""
    request_data = {
        "task_type": "classification",
        "cron_expression": "0 0 * * *",
        "payload": {"podcast_id": 456},
        "is_active": True
    }

    response = await client.post(
        "/admin/scheduled-tasks",
        json=request_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 201
    scheduled_task_id = response.json()["id"]

    # Verify audit log
    result = await test_db.execute(
        select(AuditLog).where(
            AuditLog.action_type == "scheduled_task_created",
            AuditLog.resource_id == scheduled_task_id
        )
    )
    audit_log = result.scalar_one_or_none()
    assert audit_log is not None
```

**GREEN-18**: Implement audit logging → test passes

**RED-19**: Test validate payload

```python
@pytest.mark.asyncio
async def test_create_scheduled_task_validate_payload(client, admin_token):
    """Should validate payload is valid JSON"""
    request_data = {
        "task_type": "rss_fetch",
        "cron_expression": "0 0 * * *",
        "payload": {"nested": {"valid": "json"}},
        "is_active": True
    }

    response = await client.post(
        "/admin/scheduled-tasks",
        json=request_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 201
    data = response.json()
    assert data["payload"] == {"nested": {"valid": "json"}}
```

**GREEN-19**: Verify JSONB storage → test passes

**RED-20**: Test require admin

```python
@pytest.mark.asyncio
async def test_create_scheduled_task_requires_admin(client, regular_user_token):
    """Should reject scheduled task creation from non-admin"""
    request_data = {
        "task_type": "rss_fetch",
        "cron_expression": "0 0 * * *",
        "payload": {},
        "is_active": True
    }

    response = await client.post(
        "/admin/scheduled-tasks",
        json=request_data,
        headers={"Authorization": f"Bearer {regular_user_token}"}
    )

    assert response.status_code == 403
```

**GREEN-20**: Verify require_admin dependency → test passes

---

#### Update Scheduled Task (3 tests)

**RED-21**: Test update cron expression

```python
@pytest.mark.asyncio
async def test_update_scheduled_task_cron(client, admin_token, sample_scheduled_task, test_db):
    """Should update cron expression and recalculate next_run_at"""
    original_next_run = sample_scheduled_task.next_run_at

    request_data = {
        "task_type": sample_scheduled_task.task_type,
        "cron_expression": "0 0 * * *",  # Different from original
        "payload": sample_scheduled_task.payload,
        "is_active": True
    }

    response = await client.put(
        f"/admin/scheduled-tasks/{sample_scheduled_task.id}",
        json=request_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["cron_expression"] == "0 0 * * *"
    assert data["next_run_at"] != original_next_run.isoformat()
```

**GREEN-21**: Implement update with next_run recalculation → test passes

**RED-22**: Test update payload

```python
@pytest.mark.asyncio
async def test_update_scheduled_task_payload(client, admin_token, sample_scheduled_task):
    """Should update task payload"""
    new_payload = {"rss_source_id": 999, "fetch_limit": 100}

    request_data = {
        "task_type": sample_scheduled_task.task_type,
        "cron_expression": sample_scheduled_task.cron_expression,
        "payload": new_payload,
        "is_active": True
    }

    response = await client.put(
        f"/admin/scheduled-tasks/{sample_scheduled_task.id}",
        json=request_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["payload"] == new_payload
```

**GREEN-22**: Implement payload update → test passes

**RED-23**: Test deactivate scheduled task

```python
@pytest.mark.asyncio
async def test_deactivate_scheduled_task(client, admin_token, sample_scheduled_task, test_db):
    """Should deactivate scheduled task and clear next_run_at"""
    request_data = {
        "task_type": sample_scheduled_task.task_type,
        "cron_expression": sample_scheduled_task.cron_expression,
        "payload": sample_scheduled_task.payload,
        "is_active": False
    }

    response = await client.put(
        f"/admin/scheduled-tasks/{sample_scheduled_task.id}",
        json=request_data,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["is_active"] is False
    assert data["next_run_at"] is None
```

**GREEN-23**: Implement deactivation logic → test passes

---

#### Delete Scheduled Task (2 tests)

**RED-24**: Test delete scheduled task

```python
@pytest.mark.asyncio
async def test_delete_scheduled_task(client, admin_token, sample_scheduled_task, test_db):
    """Should delete scheduled task permanently"""
    task_id = sample_scheduled_task.id

    response = await client.delete(
        f"/admin/scheduled-tasks/{task_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 204

    # Verify task deleted
    deleted_task = await test_db.get(ScheduledTask, task_id)
    assert deleted_task is None
```

**GREEN-24**: Implement delete endpoint → test passes

**RED-25**: Test delete creates audit log

```python
@pytest.mark.asyncio
async def test_delete_scheduled_task_audit_log(client, admin_token, sample_scheduled_task, test_db):
    """Should create audit log before deletion"""
    task_id = sample_scheduled_task.id

    response = await client.delete(
        f"/admin/scheduled-tasks/{task_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 204

    # Verify audit log created (with task details)
    result = await test_db.execute(
        select(AuditLog).where(
            AuditLog.action_type == "scheduled_task_deleted",
            AuditLog.resource_id == task_id
        )
    )
    audit_log = result.scalar_one_or_none()
    assert audit_log is not None
    assert "task_type" in audit_log.details
    assert "cron_expression" in audit_log.details
```

**GREEN-25**: Implement audit logging before deletion → test passes

---

#### Test Execute (3 tests)

**RED-26**: Test execute enqueues task

```python
@pytest.mark.asyncio
async def test_test_execute_enqueues_task(client, admin_token, sample_scheduled_task, test_db):
    """Should enqueue task for immediate execution"""
    response = await client.post(
        f"/admin/scheduled-tasks/{sample_scheduled_task.id}/test",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "queued_task_id" in data

    # Verify task queue entry created
    task = await test_db.get(TaskQueue, data["queued_task_id"])
    assert task is not None
    assert task.status == "pending"
    assert task.task_type == sample_scheduled_task.task_type
```

**GREEN-26**: Implement test execute → test passes

**RED-27**: Test execute preserves payload

```python
@pytest.mark.asyncio
async def test_test_execute_preserves_payload(client, admin_token, sample_scheduled_task, test_db):
    """Should use same payload as scheduled task"""
    response = await client.post(
        f"/admin/scheduled-tasks/{sample_scheduled_task.id}/test",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    queued_task_id = response.json()["queued_task_id"]
    task = await test_db.get(TaskQueue, queued_task_id)

    assert task.payload == sample_scheduled_task.payload
```

**GREEN-27**: Verify payload copying → test passes

**RED-28**: Test execute requires admin

```python
@pytest.mark.asyncio
async def test_test_execute_requires_admin(client, regular_user_token, sample_scheduled_task):
    """Should reject test execution from non-admin"""
    response = await client.post(
        f"/admin/scheduled-tasks/{sample_scheduled_task.id}/test",
        headers={"Authorization": f"Bearer {regular_user_token}"}
    )

    assert response.status_code == 403
```

**GREEN-28**: Verify require_admin dependency → test passes

---

#### List Scheduled Tasks (2 tests)

**RED-29**: Test list all scheduled tasks

```python
@pytest.mark.asyncio
async def test_list_scheduled_tasks_all(client, admin_token, sample_scheduled_task):
    """Should list all scheduled tasks"""
    response = await client.get(
        "/admin/scheduled-tasks",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "total" in data
    assert data["total"] >= 1
```

**GREEN-29**: Implement list endpoint → test passes

**RED-30**: Test list filter by active

```python
@pytest.mark.asyncio
async def test_list_scheduled_tasks_active_only(client, admin_token, test_db):
    """Should filter by active status"""
    # Create inactive task
    inactive_task = ScheduledTask(
        task_type="rss_fetch",
        cron_expression="0 0 * * *",
        payload={},
        is_active=False
    )
    test_db.add(inactive_task)
    await test_db.commit()

    response = await client.get(
        "/admin/scheduled-tasks?is_active=true",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert all(task["is_active"] is True for task in data["data"])
```

**GREEN-30**: Implement is_active filter → test passes

---

## Integration Guide

### 1. Add Router to Main API

```python
# backend/app/api/v1/__init__.py

from app.api.v1.admin.task_queue import router as task_queue_router

# Add to FastAPI app
app.include_router(task_queue_router)
```

### 2. Database Migration

Create Alembic migration for task_queue and scheduled_tasks tables:

```bash
alembic revision -m "add_task_queue_and_scheduled_tasks"
alembic upgrade head
```

### 3. Worker Process Setup

Implement background worker with:
- Periodic task queue polling
- Cancellation checking
- Progress updates
- Error handling

### 4. Cron Scheduler Daemon

Implement daemon process to:
- Monitor `scheduled_tasks` table for `next_run_at`
- Create task queue entries when schedules trigger
- Update `last_run_at` and `next_run_at` after execution

---

## Success Criteria

### Implementation Complete When:

- ✅ **10 API endpoints** implemented and responding correctly
- ✅ **30 unit tests** passing with 80%+ code coverage
- ✅ **Cron validation** working with croniter library
- ✅ **Audit logging** on all operations (create, update, delete, cancel, retry)
- ✅ **Prometheus metrics** for all endpoints
- ✅ **Structured logging** with contextual information
- ✅ **Worker integration** documented and tested
- ✅ **No TODOs** in implementation code
- ✅ **No placeholders** - all functionality complete
- ✅ **Documentation** complete and accurate

### Quality Gates:

- All linting passes (ruff, black, mypy)
- All tests pass in CI/CD pipeline
- Manual testing confirms all operations work
- Load testing confirms performance under load
- Security review confirms no vulnerabilities

---

**END OF DOCUMENT**
