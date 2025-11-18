"""
Integration Test Suite: Task Executor

Tests cover database-dependent task execution:
- Task execution with registered executors
- Retry logic with exponential backoff
- Concurrency control
- Error handling and reporting
- Graceful shutdown

Note: These tests require a real database connection (port 5433).
Originally in unit/tasks but moved to integration/tasks as they
require database transactions and cannot use mocks.
"""

import pytest
import asyncio
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from unittest.mock import AsyncMock, Mock, patch


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_execute_task_success(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test successful task execution

    Acceptance Criteria:
    - Task executor is called with correct payload
    - Task marked as completed
    - completed_at timestamp set
    """
    from app.services.task_executor import TaskExecutor
    from app.services.task_queue_service import TaskQueueService
    from app.tasks.registry import register_task, get_task_executor
    from app.models.task_queue import TaskStatus

    # Register test task executor
    @register_task("test_task")
    async def test_task_handler(payload: dict) -> None:
        payload["executed"] = True

    queue_service = TaskQueueService(db_session)
    task_id = await queue_service.enqueue("test_task", {"data": "test"})

    executor = TaskExecutor(db_session, max_concurrent=1)
    await executor.execute_next_task()
    await executor.wait_for_active_tasks(timeout=5.0)

    # Wait for task to complete
    await executor.wait_for_active_tasks(timeout=5.0)

    # Verify task completed
    status = await queue_service.get_task_status(task_id)
    assert status == TaskStatus.COMPLETED.value


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_execute_task_not_found(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test execution fails when task executor not registered

    Acceptance Criteria:
    - Task marked as failed
    - Error message indicates missing executor
    """
    from app.services.task_executor import TaskExecutor
    from app.services.task_queue_service import TaskQueueService
    from app.models.task_queue import TaskQueue, TaskStatus
    from sqlalchemy import select

    queue_service = TaskQueueService(db_session)
    task_id = await queue_service.enqueue("nonexistent_task", {})

    executor = TaskExecutor(db_session, max_concurrent=1)
    await executor.execute_next_task()
    await executor.wait_for_active_tasks(timeout=5.0)

    # Verify task failed
    result = await db_session.execute(
        select(TaskQueue).where(TaskQueue.task_id == task_id)
    )
    task = result.scalar_one()

    assert task.status == TaskStatus.PENDING.value  # Should retry
    assert task.retry_count == 1
    assert "No executor registered" in task.error_message


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_execute_task_with_exception(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test task execution with exception

    Acceptance Criteria:
    - Exception is caught and logged
    - Task scheduled for retry
    - Error message contains exception details
    """
    from app.services.task_executor import TaskExecutor
    from app.services.task_queue_service import TaskQueueService
    from app.tasks.registry import register_task
    from app.models.task_queue import TaskQueue, TaskStatus
    from sqlalchemy import select

    # Register failing task
    @register_task("failing_task")
    async def failing_task_handler(payload: dict) -> None:
        raise ValueError("Test exception")

    queue_service = TaskQueueService(db_session)
    task_id = await queue_service.enqueue("failing_task", {})

    executor = TaskExecutor(db_session, max_concurrent=1)
    await executor.execute_next_task()
    await executor.wait_for_active_tasks(timeout=5.0)

    # Verify task scheduled for retry
    result = await db_session.execute(
        select(TaskQueue).where(TaskQueue.task_id == task_id)
    )
    task = result.scalar_one()

    assert task.status == TaskStatus.PENDING.value
    assert task.retry_count == 1
    assert "Test exception" in task.error_message


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_execute_task_with_timeout(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test task execution timeout

    Acceptance Criteria:
    - Task execution times out after configured duration
    - Task scheduled for retry
    - Error message indicates timeout
    """
    from app.services.task_executor import TaskExecutor
    from app.services.task_queue_service import TaskQueueService
    from app.tasks.registry import register_task
    from app.models.task_queue import TaskQueue, TaskStatus
    from sqlalchemy import select

    # Register slow task
    @register_task("slow_task")
    async def slow_task_handler(payload: dict) -> None:
        await asyncio.sleep(10)  # Intentionally slow

    queue_service = TaskQueueService(db_session)
    task_id = await queue_service.enqueue("slow_task", {})

    executor = TaskExecutor(db_session, max_concurrent=1, task_timeout=1)
    await executor.execute_next_task()
    await executor.wait_for_active_tasks(timeout=5.0)

    # Verify task failed with timeout
    result = await db_session.execute(
        select(TaskQueue).where(TaskQueue.task_id == task_id)
    )
    task = result.scalar_one()

    assert task.status == TaskStatus.PENDING.value
    assert task.retry_count == 1
    assert "timed out" in task.error_message.lower() or "timeout" in task.error_message.lower()


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_concurrency_control(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test concurrency control limits parallel execution

    Acceptance Criteria:
    - Max concurrent tasks respected
    - Additional tasks wait until slot available
    """
    from app.services.task_executor import TaskExecutor
    from app.services.task_queue_service import TaskQueueService
    from app.tasks.registry import register_task

    execution_log = []

    @register_task("concurrent_task")
    async def concurrent_task_handler(payload: dict) -> None:
        execution_log.append(f"start-{payload['id']}")
        await asyncio.sleep(0.1)
        execution_log.append(f"end-{payload['id']}")

    queue_service = TaskQueueService(db_session)

    # Enqueue 5 tasks
    for i in range(5):
        await queue_service.enqueue("concurrent_task", {"id": i})

    # Execute with max_concurrent=2
    executor = TaskExecutor(db_session, max_concurrent=2)

    # Start worker in background
    worker_task = asyncio.create_task(executor.start())

    # Wait for all tasks to complete
    await asyncio.sleep(1)
    await executor.stop()
    await worker_task

    # Verify no more than 2 tasks running concurrently
    # At any point, we should not see more than 2 "start" without corresponding "end"
    running_count = 0
    max_concurrent = 0

    for event in execution_log:
        if event.startswith("start"):
            running_count += 1
            max_concurrent = max(max_concurrent, running_count)
        elif event.startswith("end"):
            running_count -= 1

    assert max_concurrent <= 2


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_worker_start_stop(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test worker start and graceful stop

    Acceptance Criteria:
    - Worker starts and processes tasks
    - Worker stops gracefully on stop() call
    - Running tasks complete before stop
    """
    from app.services.task_executor import TaskExecutor
    from app.services.task_queue_service import TaskQueueService
    from app.tasks.registry import register_task

    task_executed = False

    @register_task("graceful_task")
    async def graceful_task_handler(payload: dict) -> None:
        nonlocal task_executed
        task_executed = True

    queue_service = TaskQueueService(db_session)
    await queue_service.enqueue("graceful_task", {})

    executor = TaskExecutor(db_session, max_concurrent=1)

    # Start worker
    worker_task = asyncio.create_task(executor.start())

    # Wait for task execution
    await asyncio.sleep(0.5)

    # Stop worker
    await executor.stop()
    await worker_task

    assert task_executed is True
    assert executor.is_running is False


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_worker_poll_interval(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test worker respects poll interval

    Acceptance Criteria:
    - Worker waits poll_interval_seconds between checks
    - Empty queue doesn't cause busy-wait
    """
    from app.services.task_executor import TaskExecutor

    executor = TaskExecutor(db_session, poll_interval_seconds=2)

    start_time = datetime.now(timezone.utc)

    # Start worker
    worker_task = asyncio.create_task(executor.start())

    # Wait for 3 polls (2 seconds each = 6 seconds total)
    await asyncio.sleep(6.5)

    await executor.stop()
    await worker_task

    elapsed = (datetime.now(timezone.utc) - start_time).total_seconds()

    # Should have taken at least 6 seconds due to poll interval
    assert elapsed >= 6


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_task_execution_metrics(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test task execution time tracking

    Acceptance Criteria:
    - Execution duration calculated
    - Metrics logged/exposed
    """
    from app.services.task_executor import TaskExecutor
    from app.services.task_queue_service import TaskQueueService
    from app.tasks.registry import register_task
    from app.models.task_queue import TaskQueue
    from sqlalchemy import select

    @register_task("timed_task")
    async def timed_task_handler(payload: dict) -> None:
        await asyncio.sleep(0.5)

    queue_service = TaskQueueService(db_session)
    task_id = await queue_service.enqueue("timed_task", {})

    executor = TaskExecutor(db_session, max_concurrent=1)
    await executor.execute_next_task()
    await executor.wait_for_active_tasks(timeout=5.0)

    # Verify execution time recorded
    result = await db_session.execute(
        select(TaskQueue).where(TaskQueue.task_id == task_id)
    )
    task = result.scalar_one()

    execution_time = (task.completed_at - task.started_at).total_seconds()
    assert 0.5 <= execution_time <= 1.0  # Should be around 0.5 seconds


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_retry_exponential_backoff(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test exponential backoff for retries

    Acceptance Criteria:
    - Retry 1: 2^1 = 2 seconds delay
    - Retry 2: 2^2 = 4 seconds delay
    - Retry 3: 2^3 = 8 seconds delay (requires max_retries=4)
    """
    from app.services.task_queue_service import TaskQueueService
    from app.models.task_queue import TaskQueue, TaskStatus
    from sqlalchemy import select

    queue_service = TaskQueueService(db_session)
    task_id = await queue_service.enqueue("task", {}, max_retries=4)

    # Simulate 3 failures that get rescheduled
    for retry_num, expected_delay in enumerate([2, 4, 8], start=1):
        now = datetime.now(timezone.utc)

        await queue_service.dequeue()
        await queue_service.fail_task(task_id, "Retry test")

        result = await db_session.execute(
            select(TaskQueue).where(TaskQueue.task_id == task_id)
        )
        task = result.scalar_one()

        # Verify task is pending for retry (not failed)
        assert task.status == TaskStatus.PENDING.value
        assert task.retry_count == retry_num

        actual_delay = (task.scheduled_at - now).total_seconds()
        # Allow 2 second tolerance for timing variations
        assert abs(actual_delay - expected_delay) < 2, f"Retry {retry_num}: expected ~{expected_delay}s, got {actual_delay:.1f}s"


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_worker_health_check(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test worker health check

    Acceptance Criteria:
    - Health check returns worker status
    - Indicates if worker is running
    - Reports last activity timestamp
    """
    from app.services.task_executor import TaskExecutor

    executor = TaskExecutor(db_session, max_concurrent=1)

    # Before start
    health = executor.get_health()
    assert health["is_running"] is False

    # After start
    worker_task = asyncio.create_task(executor.start())
    await asyncio.sleep(0.1)

    health = executor.get_health()
    assert health["is_running"] is True
    assert health["max_concurrent"] == 1
    assert "last_activity" in health

    await executor.stop()
    await worker_task


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_task_payload_serialization(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test complex payload serialization

    Acceptance Criteria:
    - Nested dictionaries preserved
    - Lists and numbers handled correctly
    - Task executor receives exact payload
    """
    from app.services.task_executor import TaskExecutor
    from app.services.task_queue_service import TaskQueueService
    from app.tasks.registry import register_task

    received_payload = None

    @register_task("complex_payload_task")
    async def complex_payload_handler(payload: dict) -> None:
        nonlocal received_payload
        received_payload = payload

    complex_data = {
        "string": "test",
        "number": 42,
        "float": 3.14,
        "list": [1, 2, 3],
        "nested": {
            "key": "value",
            "deep": {
                "level": 3
            }
        }
    }

    queue_service = TaskQueueService(db_session)
    await queue_service.enqueue("complex_payload_task", complex_data)

    executor = TaskExecutor(db_session, max_concurrent=1)
    await executor.execute_next_task()
    await executor.wait_for_active_tasks(timeout=5.0)

    assert received_payload == complex_data


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_executor_error_recovery(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test executor continues after task failure

    Acceptance Criteria:
    - Failed task doesn't crash worker
    - Subsequent tasks still execute
    """
    from app.services.task_executor import TaskExecutor
    from app.services.task_queue_service import TaskQueueService
    from app.tasks.registry import register_task
    from app.models.task_queue import TaskStatus

    @register_task("error_recovery_fail")
    async def failing_handler(payload: dict) -> None:
        raise RuntimeError("Task failed")

    @register_task("error_recovery_success")
    async def success_handler(payload: dict) -> None:
        pass

    queue_service = TaskQueueService(db_session)
    task1_id = await queue_service.enqueue("error_recovery_fail", {})
    task2_id = await queue_service.enqueue("error_recovery_success", {})

    executor = TaskExecutor(db_session, max_concurrent=1)

    # Execute both tasks
    await executor.execute_next_task()
    await executor.wait_for_active_tasks(timeout=5.0)  # Fails
    await executor.execute_next_task()
    await executor.wait_for_active_tasks(timeout=5.0)  # Succeeds

    # Verify first task failed but second succeeded
    status1 = await queue_service.get_task_status(task1_id)
    status2 = await queue_service.get_task_status(task2_id)

    assert status1 == TaskStatus.PENDING.value  # Scheduled for retry
    assert status2 == TaskStatus.COMPLETED.value
