"""
Task Queue Service

Service for managing task queue operations: enqueue, dequeue, status updates.
Implements priority-based task scheduling with exponential backoff for retries.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func
from sqlalchemy.dialects.postgresql import insert

from app.models.task_queue import TaskQueue, TaskStatus
import structlog

logger = structlog.get_logger(__name__)


class TaskQueueService:
    """
    Service for managing task queue operations.

    Features:
    - Priority-based task scheduling (1=highest, 10=lowest)
    - Exponential backoff for failed tasks
    - FOR UPDATE SKIP LOCKED for concurrent worker safety
    - Task cancellation and status tracking
    """

    def __init__(self, session: AsyncSession) -> None:
        """
        Initialize task queue service.

        Args:
            session: Async SQLAlchemy session
        """
        self.session = session

    async def enqueue(
        self,
        task_type: str,
        payload: dict,
        priority: int = 5,
        max_retries: int = 3,
        scheduled_at: Optional[datetime] = None,
    ) -> int:
        """
        Enqueue a task for execution.

        Args:
            task_type: Type of task executor to run
            payload: Task parameters as dictionary
            priority: Priority (1=highest, 10=lowest)
            max_retries: Maximum retry attempts
            scheduled_at: When to execute (None = immediate)

        Returns:
            task_id: ID of created task

        Raises:
            ValueError: If priority is out of range (1-10)
        """
        # Validate priority
        if not 1 <= priority <= 10:
            raise ValueError("Priority must be between 1 and 10")

        # Set default scheduled_at to now if not provided
        if scheduled_at is None:
            scheduled_at = datetime.now(timezone.utc)

        # Create task
        task = TaskQueue(
            task_type=task_type,
            task_payload=payload,
            status=TaskStatus.PENDING.value,
            priority=priority,
            max_retries=max_retries,
            retry_count=0,
            scheduled_for=scheduled_at,
        )

        self.session.add(task)
        await self.session.commit()
        await self.session.refresh(task)

        logger.info(
            "task_enqueued",
            task_id=task.task_id,
            task_type=task_type,
            priority=priority,
            scheduled_for=scheduled_at.isoformat() if scheduled_at else None,
        )

        return task.task_id

    async def dequeue(self) -> Optional[TaskQueue]:
        """
        Dequeue the next pending task for execution.

        Selects tasks in priority order (lowest priority number first),
        then FIFO order within same priority.

        Uses FOR UPDATE SKIP LOCKED for concurrent worker safety.

        Returns:
            TaskQueue instance or None if no tasks available
        """
        # Query for next pending task
        # Priority: 1 (highest) to 10 (lowest)
        # Within same priority: oldest scheduled_for first (FIFO)
        query = (
            select(TaskQueue)
            .where(TaskQueue.status == TaskStatus.PENDING.value)
            .where(
                (TaskQueue.scheduled_for.is_(None)) |
                (TaskQueue.scheduled_for <= datetime.now(timezone.utc))
            )
            .order_by(TaskQueue.priority.asc(), TaskQueue.scheduled_for.asc())
            .limit(1)
            .with_for_update(skip_locked=True)
        )

        result = await self.session.execute(query)
        task = result.scalar_one_or_none()

        if task is None:
            return None

        # Mark as running
        task.status = TaskStatus.RUNNING.value
        task.started_at = datetime.now(timezone.utc)

        await self.session.commit()
        await self.session.refresh(task)

        logger.info(
            "task_dequeued",
            task_id=task.task_id,
            task_type=task.task_type,
            priority=task.priority,
        )

        return task

    async def complete_task(self, task_id: int) -> None:
        """
        Mark task as completed successfully.

        Args:
            task_id: ID of task to complete
        """
        await self.session.execute(
            update(TaskQueue)
            .where(TaskQueue.task_id == task_id)
            .values(
                status=TaskStatus.COMPLETED.value,
                completed_at=datetime.now(timezone.utc),
            )
        )
        await self.session.commit()

        logger.info("task_completed", task_id=task_id)

    async def fail_task(self, task_id: int, error_message: str) -> None:
        """
        Mark task as failed and schedule retry if attempts remain.

        Implements exponential backoff: delay = 2^retry_count seconds

        Args:
            task_id: ID of task that failed
            error_message: Error description
        """
        # Fetch current task state
        result = await self.session.execute(
            select(TaskQueue).where(TaskQueue.task_id == task_id)
        )
        task = result.scalar_one()

        # Increment retry count
        task.retry_count += 1
        task.error_message = error_message

        # Check if retries exhausted
        if task.retry_count >= task.max_retries:
            # Permanent failure
            task.status = TaskStatus.FAILED.value
            task.completed_at = datetime.now(timezone.utc)

            logger.error(
                "task_failed_permanently",
                task_id=task_id,
                retry_count=task.retry_count,
                max_retries=task.max_retries,
                error_message=error_message,
            )
        else:
            # Schedule retry with exponential backoff
            backoff_seconds = 2 ** task.retry_count
            task.status = TaskStatus.PENDING.value
            task.scheduled_for = datetime.now(timezone.utc) + timedelta(seconds=backoff_seconds)
            task.started_at = None  # Reset started_at for retry

            logger.warning(
                "task_failed_retrying",
                task_id=task_id,
                retry_count=task.retry_count,
                max_retries=task.max_retries,
                backoff_seconds=backoff_seconds,
                retry_at=task.scheduled_for.isoformat(),
                error_message=error_message,
            )

        await self.session.commit()

    async def cancel_task(self, task_id: int) -> bool:
        """
        Cancel a pending task.

        Can only cancel tasks in PENDING status.

        Args:
            task_id: ID of task to cancel

        Returns:
            True if cancelled, False if task not pending
        """
        result = await self.session.execute(
            select(TaskQueue).where(TaskQueue.task_id == task_id)
        )
        task = result.scalar_one_or_none()

        if task is None or task.status != TaskStatus.PENDING.value:
            return False

        task.status = TaskStatus.CANCELLED.value
        task.completed_at = datetime.now(timezone.utc)
        await self.session.commit()

        logger.info("task_cancelled", task_id=task_id)
        return True

    async def get_task_status(self, task_id: int) -> Optional[str]:
        """
        Get current status of a task.

        Args:
            task_id: ID of task

        Returns:
            Status string or None if task not found
        """
        result = await self.session.execute(
            select(TaskQueue.status).where(TaskQueue.task_id == task_id)
        )
        status = result.scalar_one_or_none()
        return status

    async def get_queue_stats(self) -> dict:
        """
        Get task queue statistics.

        Returns:
            Dictionary with counts by status and totals
        """
        # Count by status
        result = await self.session.execute(
            select(
                TaskQueue.status,
                func.count(TaskQueue.task_id).label("count")
            )
            .group_by(TaskQueue.status)
        )

        status_counts = {row.status: row.count for row in result}

        # Calculate totals
        total = sum(status_counts.values())

        return {
            "pending": status_counts.get(TaskStatus.PENDING.value, 0),
            "running": status_counts.get(TaskStatus.RUNNING.value, 0),
            "completed": status_counts.get(TaskStatus.COMPLETED.value, 0),
            "failed": status_counts.get(TaskStatus.FAILED.value, 0),
            "cancelled": status_counts.get(TaskStatus.CANCELLED.value, 0),
            "total": total,
        }

    async def reset_stale_tasks(self, stale_timeout_minutes: int = 30) -> int:
        """
        Reset tasks stuck in RUNNING status (worker crash recovery).

        Args:
            stale_timeout_minutes: Minutes before task considered stale

        Returns:
            Number of tasks reset
        """
        stale_threshold = datetime.now(timezone.utc) - timedelta(minutes=stale_timeout_minutes)

        result = await self.session.execute(
            update(TaskQueue)
            .where(TaskQueue.status == TaskStatus.RUNNING.value)
            .where(TaskQueue.started_at < stale_threshold)
            .values(
                status=TaskStatus.PENDING.value,
                started_at=None,
                scheduled_for=datetime.now(timezone.utc),
            )
            .returning(TaskQueue.task_id)
        )

        reset_tasks = result.scalars().all()
        count = len(reset_tasks)

        if count > 0:
            await self.session.commit()
            logger.warning(
                "stale_tasks_reset",
                count=count,
                stale_timeout_minutes=stale_timeout_minutes,
                task_ids=reset_tasks,
            )

        return count
