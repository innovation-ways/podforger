"""
Admin API endpoints for Task Queue Monitoring.

Provides:
- Task queue monitoring (list, details, cancel, retry)
- Scheduled task management (full CRUD + test execute)
"""

from datetime import UTC, datetime

import structlog
from croniter import croniter  # type: ignore[import-untyped]
from fastapi import APIRouter, Depends, HTTPException, Query, status
from prometheus_client import Counter, Histogram
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.permissions import require_admin
from app.core.database import get_db
from app.models.audit import AuditLog
from app.models.scheduled_task import ScheduledTask
from app.models.task_queue import TaskQueue
from app.models.user import User
from app.schemas.admin.task_queue import (
    ScheduledTaskCreateRequest,
    ScheduledTaskListResponse,
    ScheduledTaskResponse,
    ScheduledTaskTestExecuteResponse,
    ScheduledTaskUpdateRequest,
    TaskQueueCancelRequest,
    TaskQueueCancelResponse,
    TaskQueueListResponse,
    TaskQueueResponse,
    TaskQueueRetryRequest,
    TaskQueueRetryResponse,
)

logger = structlog.get_logger()

# Prometheus metrics
task_operations = Counter(
    "admin_task_operations_total",
    "Total task queue operations",
    ["operation_type", "success"],
)

task_response_time = Histogram(
    "admin_task_response_seconds",
    "Task queue response time",
    ["endpoint"],
)

scheduled_task_operations = Counter(
    "admin_scheduled_task_operations_total",
    "Total scheduled task operations",
    ["operation_type", "success"],
)

router = APIRouter(
    prefix="/api/v1/admin", tags=["admin-task-queue"], dependencies=[Depends(require_admin)]
)


# ============================================================================
# Task Queue Endpoints
# ============================================================================


@router.get("/task-queue", response_model=TaskQueueListResponse)
async def list_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    status: str | None = Query(None),
    task_type: str | None = Query(None),
    created_date_preset: str | None = Query(None, alias="createdDatePreset"),
    created_date_from: str | None = Query(None, alias="createdDateFrom"),
    created_date_to: str | None = Query(None, alias="createdDateTo"),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> TaskQueueListResponse:
    """
    List task queue items with pagination and filtering.

    Supports filtering by:
    - status: pending, running, completed, failed, cancelled
    - task_type: episode_generation, rss_fetch, classification, etc.
    - created_date_preset: all, last_7_days, last_30_days
    - created_date_from: ISO date string for custom date range start
    - created_date_to: ISO date string for custom date range end
    """
    with task_response_time.labels(endpoint="list_tasks").time():
        try:
            logger.info(
                "list_tasks_started",
                admin_id=admin.user_id,
                page=page,
                filters={
                    "status": status,
                    "task_type": task_type,
                    "created_date_preset": created_date_preset,
                    "created_date_from": created_date_from,
                    "created_date_to": created_date_to,
                },
            )

            # Base query
            query = select(TaskQueue)

            # Apply filters
            if status:
                query = query.where(TaskQueue.status == status)

            if task_type:
                query = query.where(TaskQueue.task_type == task_type)

            # Apply date filters
            if created_date_preset and created_date_preset != "all":
                from datetime import timedelta

                now = datetime.now(UTC)
                if created_date_preset == "last_7_days":
                    start_date = now - timedelta(days=7)
                    query = query.where(TaskQueue.created_date >= start_date)
                elif created_date_preset == "last_30_days":
                    start_date = now - timedelta(days=30)
                    query = query.where(TaskQueue.created_date >= start_date)

            # Apply custom date range filters
            if created_date_from:
                try:
                    from_date = datetime.fromisoformat(created_date_from.replace("Z", "+00:00"))
                    query = query.where(TaskQueue.created_date >= from_date)
                except ValueError:
                    logger.warning(
                        "invalid_created_date_from",
                        created_date_from=created_date_from,
                    )

            if created_date_to:
                try:
                    to_date = datetime.fromisoformat(created_date_to.replace("Z", "+00:00"))
                    # Add 1 day to include the entire "to" date
                    from datetime import timedelta

                    to_date = to_date + timedelta(days=1)
                    query = query.where(TaskQueue.created_date < to_date)
                except ValueError:
                    logger.warning(
                        "invalid_created_date_to",
                        created_date_to=created_date_to,
                    )

            # Get total count
            count_query = select(func.count()).select_from(query.subquery())
            total_result = await session.execute(count_query)
            total = total_result.scalar() or 0

            # Apply sorting (newest first)
            query = query.order_by(TaskQueue.created_date.desc())

            # Apply pagination
            offset = (page - 1) * page_size
            query = query.offset(offset).limit(page_size)

            result = await session.execute(query)
            tasks = result.scalars().all()

            # Transform to response schema
            task_data = [TaskQueueResponse.model_validate(task) for task in tasks]

            logger.info(
                "list_tasks_success",
                admin_id=admin.user_id,
                total=total,
                returned=len(task_data),
            )

            task_operations.labels(operation_type="list", success="true").inc()

            return TaskQueueListResponse(
                data=task_data, total=total, page=page, page_size=page_size
            )
        except Exception as e:
            task_operations.labels(operation_type="list", success="false").inc()
            logger.error("list_tasks_error", admin_id=admin.user_id, error=str(e))
            raise


@router.get("/task-queue/{task_id}", response_model=dict)
async def get_task(
    task_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict:
    """Get task queue item by ID."""
    with task_response_time.labels(endpoint="get_task").time():
        try:
            logger.info("get_task_started", admin_id=admin.user_id, task_id=task_id)

            task = await session.get(TaskQueue, task_id)

            if not task:
                logger.warning("get_task_not_found", admin_id=admin.user_id, task_id=task_id)
                task_operations.labels(operation_type="get", success="false").inc()
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Task {task_id} not found",
                )

            logger.info(
                "get_task_success",
                admin_id=admin.user_id,
                task_id=task_id,
                status=task.status,
            )

            task_operations.labels(operation_type="get", success="true").inc()

            return TaskQueueResponse.model_validate(task).model_dump(by_alias=True)
        except HTTPException:
            raise
        except Exception as e:
            task_operations.labels(operation_type="get", success="false").inc()
            logger.error("get_task_error", admin_id=admin.user_id, error=str(e))
            raise


@router.post("/task-queue/{task_id}/cancel", response_model=TaskQueueCancelResponse)
async def cancel_task(
    task_id: int,
    request: TaskQueueCancelRequest | None = None,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> TaskQueueCancelResponse:
    """
    Cancel a pending or running task.

    - Pending tasks: immediately cancelled
    - Running tasks: signal sent to worker, status updated
    - Completed/Failed tasks: cannot be cancelled (400 error)
    """
    with task_response_time.labels(endpoint="cancel_task").time():
        try:
            logger.info("cancel_task_started", admin_id=admin.user_id, task_id=task_id)

            task = await session.get(TaskQueue, task_id)

            if not task:
                task_operations.labels(operation_type="cancel", success="false").inc()
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Task {task_id} not found",
                )

            # Validate task can be cancelled
            if task.status not in ["pending", "running"]:
                task_operations.labels(operation_type="cancel", success="false").inc()
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cannot cancel task with status '{task.status}'. Only pending or running tasks can be cancelled.",
                )

            previous_status = task.status

            # Update task status
            task.status = "cancelled"
            task.completed_at = datetime.now(UTC)

            # Add cancellation reason to result
            if request and request.reason:
                task.result = task.result or {}
                task.result["cancellation_reason"] = request.reason
                task.result["cancelled_by"] = admin.email
                task.result["cancelled_at"] = datetime.now(UTC).isoformat()

            await session.commit()

            # Create audit log
            audit_log = AuditLog(
                user_id=admin.user_id,
                action_type="task_cancelled",
                resource_type="task_queue",
                resource_id=task_id,
                action_details={
                    "task_type": task.task_type,
                    "previous_status": previous_status,
                    "reason": request.reason if request else None,
                },
                success=1,
            )
            session.add(audit_log)
            await session.commit()

            message = "Task cancelled successfully"
            if previous_status == "running":
                message += ". Worker has been signaled to stop processing."

            logger.info(
                "cancel_task_success",
                admin_id=admin.user_id,
                task_id=task_id,
                previous_status=previous_status,
            )

            task_operations.labels(operation_type="cancel", success="true").inc()

            return TaskQueueCancelResponse(
                success=True,
                task_id=task_id,
                previous_status=previous_status,
                message=message,
            )
        except HTTPException:
            raise
        except Exception as e:
            task_operations.labels(operation_type="cancel", success="false").inc()
            logger.error("cancel_task_error", admin_id=admin.user_id, error=str(e))
            raise


@router.post("/task-queue/{task_id}/retry", response_model=TaskQueueRetryResponse)
async def retry_task(
    task_id: int,
    request: TaskQueueRetryRequest | None = None,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> TaskQueueRetryResponse:
    """
    Retry a failed task by creating a new task queue entry.

    - Only failed tasks can be retried
    - Creates new task with same payload
    - Original task remains failed for audit trail
    """
    with task_response_time.labels(endpoint="retry_task").time():
        try:
            logger.info("retry_task_started", admin_id=admin.user_id, task_id=task_id)

            task = await session.get(TaskQueue, task_id)

            if not task:
                task_operations.labels(operation_type="retry", success="false").inc()
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Task {task_id} not found",
                )

            # Validate task can be retried
            if task.status != "failed":
                task_operations.labels(operation_type="retry", success="false").inc()
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Only failed tasks can be retried. Current status: {task.status}",
                )

            # Create new task queue entry
            new_task = TaskQueue(
                task_type=task.task_type,
                task_payload=task.task_payload,
                status="pending",
                priority=task.priority,
                max_retries=task.max_retries,
            )
            session.add(new_task)
            await session.flush()  # Get new_task.task_id

            await session.commit()
            await session.refresh(new_task)

            # Create audit log
            audit_log = AuditLog(
                user_id=admin.user_id,
                action_type="task_retried",
                resource_type="task_queue",
                resource_id=new_task.task_id,
                action_details={
                    "original_task_id": task_id,
                    "task_type": task.task_type,
                    "retry_reason": request.reason if request else "Manual retry",
                    "original_error": task.error_message,
                },
                success=1,
            )
            session.add(audit_log)
            await session.commit()

            logger.info(
                "retry_task_success",
                admin_id=admin.user_id,
                original_task_id=task_id,
                new_task_id=new_task.task_id,
            )

            task_operations.labels(operation_type="retry", success="true").inc()

            return TaskQueueRetryResponse(
                success=True,
                original_task_id=task_id,
                new_task_id=new_task.task_id,
                message=f"New task {new_task.task_id} created for retry",
            )
        except HTTPException:
            raise
        except Exception as e:
            task_operations.labels(operation_type="retry", success="false").inc()
            logger.error("retry_task_error", admin_id=admin.user_id, error=str(e))
            raise


# ============================================================================
# Scheduled Tasks Endpoints
# ============================================================================


@router.post(
    "/scheduled-tasks",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
)
async def create_scheduled_task(
    request: ScheduledTaskCreateRequest,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict:
    """Create new scheduled task with cron expression."""
    with task_response_time.labels(endpoint="create_scheduled_task").time():
        try:
            logger.info(
                "create_scheduled_task_started",
                admin_id=admin.user_id,
                task_type=request.task_type,
            )

            # Calculate next_run if active
            next_run = None
            if request.is_active:
                try:
                    cron = croniter(request.cron_expression, datetime.now(UTC))
                    next_run = cron.get_next(datetime)
                except Exception as e:
                    logger.error("create_scheduled_task_cron_error", error=str(e))
                    scheduled_task_operations.labels(operation_type="create", success="false").inc()
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=f"Invalid cron expression: {str(e)}",
                    ) from e

            # Create scheduled task
            scheduled_task = ScheduledTask(
                task_type=request.task_type,
                cron_expression=request.cron_expression,
                payload_template=request.payload,
                is_active=request.is_active,
                description=request.description,
                next_run=next_run,
            )

            session.add(scheduled_task)
            await session.commit()
            await session.refresh(scheduled_task)

            # Create audit log
            audit_log = AuditLog(
                user_id=admin.user_id,
                action_type="scheduled_task_created",
                resource_type="scheduled_task",
                resource_id=scheduled_task.schedule_id,
                action_details={
                    "task_type": scheduled_task.task_type,
                    "cron_expression": scheduled_task.cron_expression,
                    "is_active": bool(scheduled_task.is_active),
                },
                success=1,
            )
            session.add(audit_log)
            await session.commit()

            logger.info(
                "create_scheduled_task_success",
                admin_id=admin.user_id,
                schedule_id=scheduled_task.schedule_id,
            )

            scheduled_task_operations.labels(operation_type="create", success="true").inc()

            return ScheduledTaskResponse.model_validate(scheduled_task).model_dump(by_alias=True)
        except HTTPException:
            raise
        except Exception as e:
            scheduled_task_operations.labels(operation_type="create", success="false").inc()
            logger.error("create_scheduled_task_error", admin_id=admin.user_id, error=str(e))
            raise


@router.get("/scheduled-tasks", response_model=ScheduledTaskListResponse)
async def list_scheduled_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    is_active: bool | None = Query(None),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> ScheduledTaskListResponse:
    """List scheduled tasks with pagination and filtering."""
    with task_response_time.labels(endpoint="list_scheduled_tasks").time():
        try:
            logger.info("list_scheduled_tasks_started", admin_id=admin.user_id, page=page)

            # Base query
            query = select(ScheduledTask)

            # Apply filters
            if is_active is not None:
                query = query.where(ScheduledTask.is_active == is_active)

            # Get total count
            count_query = select(func.count()).select_from(query.subquery())
            total_result = await session.execute(count_query)
            total = total_result.scalar() or 0

            # Apply sorting
            query = query.order_by(ScheduledTask.created_date.desc())

            # Apply pagination
            offset = (page - 1) * page_size
            query = query.offset(offset).limit(page_size)

            result = await session.execute(query)
            tasks = result.scalars().all()

            # Transform to response schema
            task_data = [ScheduledTaskResponse.model_validate(task) for task in tasks]

            logger.info("list_scheduled_tasks_success", admin_id=admin.user_id, total=total)

            scheduled_task_operations.labels(operation_type="list", success="true").inc()

            return ScheduledTaskListResponse(
                data=task_data, total=total, page=page, page_size=page_size
            )
        except Exception as e:
            scheduled_task_operations.labels(operation_type="list", success="false").inc()
            logger.error("list_scheduled_tasks_error", admin_id=admin.user_id, error=str(e))
            raise


@router.get("/scheduled-tasks/{schedule_id}", response_model=dict)
async def get_scheduled_task(
    schedule_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict:
    """Get scheduled task by ID."""
    with task_response_time.labels(endpoint="get_scheduled_task").time():
        try:
            logger.info(
                "get_scheduled_task_started",
                admin_id=admin.user_id,
                schedule_id=schedule_id,
            )

            task = await session.get(ScheduledTask, schedule_id)

            if not task:
                scheduled_task_operations.labels(operation_type="get", success="false").inc()
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Scheduled task {schedule_id} not found",
                )

            logger.info(
                "get_scheduled_task_success",
                admin_id=admin.user_id,
                schedule_id=schedule_id,
            )

            scheduled_task_operations.labels(operation_type="get", success="true").inc()

            return ScheduledTaskResponse.model_validate(task).model_dump(by_alias=True)
        except HTTPException:
            raise
        except Exception as e:
            scheduled_task_operations.labels(operation_type="get", success="false").inc()
            logger.error("get_scheduled_task_error", admin_id=admin.user_id, error=str(e))
            raise


@router.put("/scheduled-tasks/{schedule_id}", response_model=dict)
async def update_scheduled_task(
    schedule_id: int,
    request: ScheduledTaskUpdateRequest,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict:
    """Update scheduled task."""
    with task_response_time.labels(endpoint="update_scheduled_task").time():
        try:
            logger.info(
                "update_scheduled_task_started",
                admin_id=admin.user_id,
                schedule_id=schedule_id,
            )

            task = await session.get(ScheduledTask, schedule_id)

            if not task:
                scheduled_task_operations.labels(operation_type="update", success="false").inc()
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Scheduled task {schedule_id} not found",
                )

            # Update fields (task_type is optional and cannot be changed, so skip if None)
            if request.task_type is not None:
                task.task_type = request.task_type
            task.cron_expression = request.cron_expression
            task.payload_template = request.payload
            task.is_active = request.is_active
            task.description = request.description
            task.updated_date = datetime.now(UTC)

            # Recalculate next_run if active
            if request.is_active:
                try:
                    cron = croniter(request.cron_expression, datetime.now(UTC))
                    task.next_run = cron.get_next(datetime)
                except Exception as e:
                    scheduled_task_operations.labels(operation_type="update", success="false").inc()
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=f"Invalid cron expression: {str(e)}",
                    ) from e
            else:
                task.next_run = None

            await session.commit()
            await session.refresh(task)

            # Create audit log
            audit_log = AuditLog(
                user_id=admin.user_id,
                action_type="scheduled_task_updated",
                resource_type="scheduled_task",
                resource_id=schedule_id,
                action_details={
                    "task_type": task.task_type,
                    "cron_expression": task.cron_expression,
                    "is_active": bool(task.is_active),
                },
                success=1,
            )
            session.add(audit_log)
            await session.commit()

            logger.info(
                "update_scheduled_task_success",
                admin_id=admin.user_id,
                schedule_id=schedule_id,
            )

            scheduled_task_operations.labels(operation_type="update", success="true").inc()

            return ScheduledTaskResponse.model_validate(task).model_dump(by_alias=True)
        except HTTPException:
            raise
        except Exception as e:
            scheduled_task_operations.labels(operation_type="update", success="false").inc()
            logger.error("update_scheduled_task_error", admin_id=admin.user_id, error=str(e))
            raise


@router.delete("/scheduled-tasks/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_scheduled_task(
    schedule_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> None:
    """Delete scheduled task permanently."""
    with task_response_time.labels(endpoint="delete_scheduled_task").time():
        try:
            logger.info(
                "delete_scheduled_task_started",
                admin_id=admin.user_id,
                schedule_id=schedule_id,
            )

            task = await session.get(ScheduledTask, schedule_id)

            if not task:
                scheduled_task_operations.labels(operation_type="delete", success="false").inc()
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Scheduled task {schedule_id} not found",
                )

            # Create audit log before deletion
            audit_log = AuditLog(
                user_id=admin.user_id,
                action_type="scheduled_task_deleted",
                resource_type="scheduled_task",
                resource_id=schedule_id,
                action_details={
                    "task_type": task.task_type,
                    "cron_expression": task.cron_expression,
                    "was_active": bool(task.is_active),
                },
                success=1,
            )
            session.add(audit_log)

            # Delete task
            await session.delete(task)
            await session.commit()

            logger.info(
                "delete_scheduled_task_success",
                admin_id=admin.user_id,
                schedule_id=schedule_id,
            )

            scheduled_task_operations.labels(operation_type="delete", success="true").inc()
        except HTTPException:
            raise
        except Exception as e:
            scheduled_task_operations.labels(operation_type="delete", success="false").inc()
            logger.error("delete_scheduled_task_error", admin_id=admin.user_id, error=str(e))
            raise


@router.post(
    "/scheduled-tasks/{schedule_id}/test",
    response_model=ScheduledTaskTestExecuteResponse,
)
async def test_execute_scheduled_task(
    schedule_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> ScheduledTaskTestExecuteResponse:
    """
    Test execute scheduled task by enqueuing it immediately.

    Creates a task queue entry with same payload for immediate execution.
    Does not affect the scheduled task's run count or last_run.
    """
    with task_response_time.labels(endpoint="test_execute").time():
        try:
            logger.info(
                "test_execute_scheduled_task_started",
                admin_id=admin.user_id,
                schedule_id=schedule_id,
            )

            scheduled_task = await session.get(ScheduledTask, schedule_id)

            if not scheduled_task:
                scheduled_task_operations.labels(
                    operation_type="test_execute", success="false"
                ).inc()
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Scheduled task {schedule_id} not found",
                )

            # Create task queue entry
            task = TaskQueue(
                task_type=scheduled_task.task_type,
                task_payload=scheduled_task.payload_template,
                status="pending",
                priority=10,  # Higher priority for manual test executions
            )

            session.add(task)
            await session.commit()
            await session.refresh(task)

            # Create audit log
            audit_log = AuditLog(
                user_id=admin.user_id,
                action_type="scheduled_task_test_executed",
                resource_type="scheduled_task",
                resource_id=schedule_id,
                action_details={
                    "task_type": scheduled_task.task_type,
                    "queued_task_id": task.task_id,
                    "payload": scheduled_task.payload_template,
                },
                success=1,
            )
            session.add(audit_log)
            await session.commit()

            logger.info(
                "test_execute_scheduled_task_success",
                admin_id=admin.user_id,
                schedule_id=schedule_id,
                queued_task_id=task.task_id,
            )

            scheduled_task_operations.labels(operation_type="test_execute", success="true").inc()

            return ScheduledTaskTestExecuteResponse(
                success=True,
                queued_task_id=task.task_id,
                message=f"Task queued for execution with ID {task.task_id}",
                task_type=scheduled_task.task_type,
                payload=scheduled_task.payload_template,
            )
        except HTTPException:
            raise
        except Exception as e:
            scheduled_task_operations.labels(operation_type="test_execute", success="false").inc()
            logger.error("test_execute_error", admin_id=admin.user_id, error=str(e))
            raise
