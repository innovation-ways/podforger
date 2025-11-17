"""
Test Suite: Task Queue Service

TDD Phase: 🔴 RED - These tests will FAIL initially

Tests cover:
- Task enqueueing with different priorities
- Task dequeueing with priority ordering
- Task status updates (completed, failed)
- Retry logic with exponential backoff
- Scheduled task handling
"""

import pytest
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select


@pytest.mark.unit
@pytest.mark.asyncio
async def test_enqueue_task_creates_record(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test task enqueue creates database record

    Acceptance Criteria:
    - Task is created with PENDING status
    - Task has correct task_type and payload
    - Task is scheduled for immediate execution
    - Task ID is returned
    """
    from app.services.task_queue_service import TaskQueueService
    from app.models.task_queue import TaskQueue, TaskStatus

    # 🔴 RED: This will FAIL - service doesn't exist yet
    queue_service = TaskQueueService(db_session)

    task_id = await queue_service.enqueue(
        task_type="test_task",
        payload={"key": "value", "number": 42},
        priority=5
    )

    assert task_id is not None
    assert isinstance(task_id, int)

    # Verify task in database
    result = await db_session.execute(
        select(TaskQueue).where(TaskQueue.task_id == task_id)
    )
    task = result.scalar_one()

    assert task.task_type == "test_task"
    assert task.payload == {"key": "value", "number": 42}
    assert task.status == TaskStatus.PENDING.value
    assert task.priority == 5
    assert task.retry_count == 0
    assert task.max_retries == 3
    assert task.scheduled_at is not None
    assert task.started_at is None
    assert task.completed_at is None


@pytest.mark.unit
@pytest.mark.asyncio
async def test_enqueue_scheduled_task(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test task can be scheduled for future execution

    Acceptance Criteria:
    - Task scheduled_at is set to future time
    - Task is not immediately available for processing
    """
    from app.services.task_queue_service import TaskQueueService
    from app.models.task_queue import TaskQueue

    queue_service = TaskQueueService(db_session)
    future_time = datetime.now(timezone.utc) + timedelta(hours=1)

    task_id = await queue_service.enqueue(
        task_type="scheduled_task",
        payload={"data": "test"},
        scheduled_at=future_time
    )

    result = await db_session.execute(
        select(TaskQueue).where(TaskQueue.task_id == task_id)
    )
    task = result.scalar_one()

    assert task.scheduled_at >= future_time
    # Allow 1 second tolerance for execution time
    assert (task.scheduled_at - future_time).total_seconds() < 1


@pytest.mark.unit
@pytest.mark.asyncio
async def test_enqueue_with_custom_retries(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test task can be enqueued with custom max_retries

    Acceptance Criteria:
    - Task max_retries is set correctly
    """
    from app.services.task_queue_service import TaskQueueService
    from app.models.task_queue import TaskQueue

    queue_service = TaskQueueService(db_session)

    task_id = await queue_service.enqueue(
        task_type="custom_retry_task",
        payload={},
        max_retries=5
    )

    result = await db_session.execute(
        select(TaskQueue).where(TaskQueue.task_id == task_id)
    )
    task = result.scalar_one()

    assert task.max_retries == 5


@pytest.mark.unit
@pytest.mark.asyncio
async def test_enqueue_with_priority(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test tasks respect priority ordering

    Acceptance Criteria:
    - High priority tasks (1) dequeued before low priority (10)
    """
    from app.services.task_queue_service import TaskQueueService

    queue_service = TaskQueueService(db_session)

    # Enqueue tasks in reverse priority order
    low_priority_id = await queue_service.enqueue(
        task_type="task", payload={"order": "low"}, priority=10
    )
    high_priority_id = await queue_service.enqueue(
        task_type="task", payload={"order": "high"}, priority=1
    )

    # Dequeue should return high priority first
    next_task = await queue_service.dequeue()

    assert next_task is not None
    assert next_task.task_id == high_priority_id
    assert next_task.payload["order"] == "high"


@pytest.mark.unit
@pytest.mark.asyncio
async def test_enqueue_validates_priority_range(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test priority validation (1-10)

    Acceptance Criteria:
    - Priority < 1 raises ValueError
    - Priority > 10 raises ValueError
    """
    from app.services.task_queue_service import TaskQueueService

    queue_service = TaskQueueService(db_session)

    # Test priority too low
    with pytest.raises(ValueError, match="Priority must be between 1 and 10"):
        await queue_service.enqueue(
            task_type="task", payload={}, priority=0
        )

    # Test priority too high
    with pytest.raises(ValueError, match="Priority must be between 1 and 10"):
        await queue_service.enqueue(
            task_type="task", payload={}, priority=11
        )


@pytest.mark.unit
@pytest.mark.asyncio
async def test_dequeue_returns_pending_task(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test dequeue returns oldest pending task

    Acceptance Criteria:
    - Only PENDING tasks are returned
    - Task status changes to RUNNING
    - started_at timestamp is set
    """
    from app.services.task_queue_service import TaskQueueService
    from app.models.task_queue import TaskStatus

    queue_service = TaskQueueService(db_session)

    # Enqueue test task
    task_id = await queue_service.enqueue(task_type="test", payload={"data": "test"})

    # Dequeue task
    task = await queue_service.dequeue()

    assert task is not None
    assert task.task_id == task_id
    assert task.status == TaskStatus.RUNNING.value
    assert task.started_at is not None
    assert (datetime.now(timezone.utc) - task.started_at).total_seconds() < 2


@pytest.mark.unit
@pytest.mark.asyncio
async def test_dequeue_respects_scheduled_at(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test dequeue only returns tasks scheduled for execution

    Acceptance Criteria:
    - Future scheduled tasks not returned
    - Past scheduled tasks are returned
    """
    from app.services.task_queue_service import TaskQueueService

    queue_service = TaskQueueService(db_session)

    # Enqueue future task
    future_time = datetime.now(timezone.utc) + timedelta(hours=1)
    future_task_id = await queue_service.enqueue(
        task_type="future", payload={}, scheduled_at=future_time
    )

    # Enqueue ready task
    ready_task_id = await queue_service.enqueue(
        task_type="ready", payload={}
    )

    # Dequeue should return ready task, not future
    task = await queue_service.dequeue()

    assert task is not None
    assert task.task_id == ready_task_id


@pytest.mark.unit
@pytest.mark.asyncio
async def test_dequeue_empty_queue(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test dequeue returns None when queue empty

    Acceptance Criteria:
    - Returns None when no tasks available
    """
    from app.services.task_queue_service import TaskQueueService

    queue_service = TaskQueueService(db_session)

    task = await queue_service.dequeue()

    assert task is None


@pytest.mark.unit
@pytest.mark.asyncio
async def test_dequeue_priority_ordering(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test dequeue returns tasks in priority order

    Acceptance Criteria:
    - Priority 1 tasks before priority 10
    - Within same priority, FIFO order (scheduled_at)
    """
    from app.services.task_queue_service import TaskQueueService

    queue_service = TaskQueueService(db_session)

    # Enqueue tasks with different priorities
    task1_id = await queue_service.enqueue("task", {"order": 1}, priority=5)
    task2_id = await queue_service.enqueue("task", {"order": 2}, priority=3)
    task3_id = await queue_service.enqueue("task", {"order": 3}, priority=8)

    # Dequeue should return priority 3 first, then 5, then 8
    task1 = await queue_service.dequeue()
    task2 = await queue_service.dequeue()
    task3 = await queue_service.dequeue()

    assert task1.task_id == task2_id  # priority 3
    assert task2.task_id == task1_id  # priority 5
    assert task3.task_id == task3_id  # priority 8


@pytest.mark.unit
@pytest.mark.asyncio
async def test_dequeue_skips_running_tasks(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test dequeue skips tasks already RUNNING

    Acceptance Criteria:
    - Running tasks not returned
    - Next pending task is returned
    """
    from app.services.task_queue_service import TaskQueueService
    from app.models.task_queue import TaskQueue, TaskStatus

    queue_service = TaskQueueService(db_session)

    # Enqueue two tasks
    task1_id = await queue_service.enqueue("task", {"order": 1})
    task2_id = await queue_service.enqueue("task", {"order": 2})

    # Manually set first task to RUNNING
    result = await db_session.execute(
        select(TaskQueue).where(TaskQueue.task_id == task1_id)
    )
    task1 = result.scalar_one()
    task1.status = TaskStatus.RUNNING.value
    await db_session.commit()

    # Dequeue should skip running task and return task2
    task = await queue_service.dequeue()

    assert task is not None
    assert task.task_id == task2_id


@pytest.mark.unit
@pytest.mark.asyncio
async def test_complete_task(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test marking task as completed

    Acceptance Criteria:
    - Task status changes to COMPLETED
    - completed_at timestamp is set
    """
    from app.services.task_queue_service import TaskQueueService
    from app.models.task_queue import TaskQueue, TaskStatus

    queue_service = TaskQueueService(db_session)

    task_id = await queue_service.enqueue("task", {})
    await queue_service.dequeue()  # Mark as running

    await queue_service.complete_task(task_id)

    result = await db_session.execute(
        select(TaskQueue).where(TaskQueue.task_id == task_id)
    )
    task = result.scalar_one()

    assert task.status == TaskStatus.COMPLETED.value
    assert task.completed_at is not None
    assert (datetime.now(timezone.utc) - task.completed_at).total_seconds() < 2


@pytest.mark.unit
@pytest.mark.asyncio
async def test_fail_task_schedules_retry(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test failing task schedules retry with exponential backoff

    Acceptance Criteria:
    - retry_count increments
    - Task status returns to PENDING
    - scheduled_at is updated with backoff delay
    - error_message is stored
    """
    from app.services.task_queue_service import TaskQueueService
    from app.models.task_queue import TaskQueue, TaskStatus

    queue_service = TaskQueueService(db_session)

    task_id = await queue_service.enqueue("task", {}, max_retries=3)
    await queue_service.dequeue()  # Mark as running

    error_msg = "Test error occurred"
    await queue_service.fail_task(task_id, error_msg)

    result = await db_session.execute(
        select(TaskQueue).where(TaskQueue.task_id == task_id)
    )
    task = result.scalar_one()

    assert task.retry_count == 1
    assert task.status == TaskStatus.PENDING.value
    assert task.error_message == error_msg
    assert task.scheduled_at > datetime.now(timezone.utc)
    # Exponential backoff: 2^1 = 2 seconds
    delay = (task.scheduled_at - datetime.now(timezone.utc)).total_seconds()
    assert 1 < delay < 5  # Allow some tolerance


@pytest.mark.unit
@pytest.mark.asyncio
async def test_fail_task_max_retries_reached(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test task fails permanently after max retries

    Acceptance Criteria:
    - Task status becomes FAILED
    - completed_at is set
    - error_message is preserved
    """
    from app.services.task_queue_service import TaskQueueService
    from app.models.task_queue import TaskQueue, TaskStatus

    queue_service = TaskQueueService(db_session)

    task_id = await queue_service.enqueue("task", {}, max_retries=1)

    # Fail task twice (reaching max_retries)
    await queue_service.dequeue()
    await queue_service.fail_task(task_id, "First failure")

    await queue_service.dequeue()
    await queue_service.fail_task(task_id, "Second failure")

    result = await db_session.execute(
        select(TaskQueue).where(TaskQueue.task_id == task_id)
    )
    task = result.scalar_one()

    assert task.retry_count == 2
    assert task.status == TaskStatus.FAILED.value
    assert task.completed_at is not None
    assert task.error_message == "Second failure"


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_task_status(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test retrieving task status

    Acceptance Criteria:
    - Returns correct status string
    - Returns None for non-existent task
    """
    from app.services.task_queue_service import TaskQueueService
    from app.models.task_queue import TaskStatus

    queue_service = TaskQueueService(db_session)

    task_id = await queue_service.enqueue("task", {})

    status = await queue_service.get_task_status(task_id)

    assert status == TaskStatus.PENDING.value

    # Test non-existent task
    status = await queue_service.get_task_status(9999999)
    assert status is None


@pytest.mark.unit
@pytest.mark.asyncio
async def test_cancel_task(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test cancelling pending task

    Acceptance Criteria:
    - Pending task status changes to CANCELLED
    - Cannot cancel running/completed tasks
    """
    from app.services.task_queue_service import TaskQueueService
    from app.models.task_queue import TaskStatus

    queue_service = TaskQueueService(db_session)

    task_id = await queue_service.enqueue("task", {})

    # Cancel pending task
    result = await queue_service.cancel_task(task_id)
    assert result is True

    status = await queue_service.get_task_status(task_id)
    assert status == TaskStatus.CANCELLED.value

    # Try to cancel completed task - should fail
    task_id2 = await queue_service.enqueue("task", {})
    await queue_service.dequeue()
    await queue_service.complete_task(task_id2)

    result = await queue_service.cancel_task(task_id2)
    assert result is False


@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_queue_stats(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test getting queue statistics

    Acceptance Criteria:
    - Returns count by status
    - Returns pending by priority
    """
    from app.services.task_queue_service import TaskQueueService

    queue_service = TaskQueueService(db_session)

    # Enqueue tasks with different states
    await queue_service.enqueue("task", {}, priority=1)
    await queue_service.enqueue("task", {}, priority=5)
    await queue_service.enqueue("task", {}, priority=10)

    task_id = await queue_service.enqueue("task", {})
    await queue_service.dequeue()  # Make one running

    stats = await queue_service.get_queue_stats()

    assert stats["pending"] == 3
    assert stats["running"] == 1
    assert stats["completed"] == 0
    assert stats["failed"] == 0
    assert stats["total"] == 4
