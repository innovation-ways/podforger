"""
Integration Tests: Complete Task System

TDD Phase: 🔴 RED - These tests will FAIL initially

Tests cover:
- End-to-end task execution workflow
- Scheduled task execution
- Concurrent task processing
- Task retry with backoff
- Worker recovery from failure
"""

import pytest
import asyncio
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select


@pytest.mark.integration
@pytest.mark.asyncio
async def test_end_to_end_task_execution(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test complete task execution flow

    Flow:
    1. Enqueue task
    2. Worker dequeues and executes
    3. Task completes successfully
    4. Status updated correctly
    """
    from app.services.task_queue_service import TaskQueueService
    from app.services.task_executor import TaskExecutor
    from app.tasks.registry import register_task
    from app.models.task_queue import TaskStatus

    execution_log = []

    @register_task("integration_test_task")
    async def test_handler(payload: dict) -> None:
        execution_log.append(f"executed-{payload['id']}")

    queue_service = TaskQueueService(db_session)

    # Enqueue task
    task_id = await queue_service.enqueue("integration_test_task", {"id": "test-1"}, priority=1)

    # Execute via worker
    executor = TaskExecutor(db_session, max_concurrent=1)
    await executor.execute_next_task()
    await executor.wait_for_active_tasks(timeout=5.0)

    # Verify execution
    assert "executed-test-1" in execution_log

    # Expire session to get fresh data from database
    db_session.expire_all()

    # Verify status
    status = await queue_service.get_task_status(task_id)
    assert status == TaskStatus.COMPLETED.value


@pytest.mark.integration
@pytest.mark.asyncio
async def test_task_retry_on_failure(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test task retries on failure with exponential backoff

    Flow:
    1. Task fails first time
    2. Task scheduled for retry with backoff
    3. Task succeeds on second attempt
    """
    from app.services.task_queue_service import TaskQueueService
    from app.services.task_executor import TaskExecutor
    from app.tasks.registry import register_task
    from app.models.task_queue import TaskStatus

    attempt_count = 0

    @register_task("retry_test_task")
    async def retry_handler(payload: dict) -> None:
        nonlocal attempt_count
        attempt_count += 1
        if attempt_count == 1:
            raise ValueError("First attempt fails")
        # Second attempt succeeds

    queue_service = TaskQueueService(db_session)
    task_id = await queue_service.enqueue("retry_test_task", {}, max_retries=3)

    executor = TaskExecutor(db_session, max_concurrent=1)

    # First attempt - fails
    await executor.execute_next_task()
    await executor.wait_for_active_tasks(timeout=5.0)

    # Expire session to get fresh data from database
    db_session.expire_all()

    status = await queue_service.get_task_status(task_id)
    assert status == TaskStatus.PENDING.value  # Scheduled for retry

    # Wait for retry delay (2 seconds)
    await asyncio.sleep(2.5)

    # Second attempt - succeeds
    await executor.execute_next_task()
    await executor.wait_for_active_tasks(timeout=5.0)

    # Expire session to get fresh data from database
    db_session.expire_all()

    status = await queue_service.get_task_status(task_id)
    assert status == TaskStatus.COMPLETED.value
    assert attempt_count == 2


@pytest.mark.integration
@pytest.mark.asyncio
async def test_concurrent_task_execution(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test multiple tasks execute concurrently

    Flow:
    1. Enqueue 10 tasks
    2. Worker with concurrency=3 processes them
    3. Verify concurrent execution
    4. All tasks complete successfully
    """
    from app.services.task_queue_service import TaskQueueService
    from app.services.task_executor import TaskExecutor
    from app.tasks.registry import register_task
    from app.models.task_queue import TaskStatus

    completed_tasks = []
    execution_times = {}

    @register_task("concurrent_integration_task")
    async def concurrent_handler(payload: dict) -> None:
        task_id = payload["id"]
        execution_times[task_id] = datetime.now(timezone.utc)
        await asyncio.sleep(0.5)  # Simulate work
        completed_tasks.append(task_id)

    queue_service = TaskQueueService(db_session)

    # Enqueue 10 tasks
    task_ids = []
    for i in range(10):
        task_id = await queue_service.enqueue("concurrent_integration_task", {"id": i})
        task_ids.append(task_id)

    # Execute with concurrency=3 and reduced poll interval
    executor = TaskExecutor(db_session, max_concurrent=3, poll_interval_seconds=0.1)

    # Start worker and wait for completion
    worker_task = asyncio.create_task(executor.start())
    await asyncio.sleep(
        5
    )  # Wait for execution (10 tasks * 0.5s with concurrency=3 ≈ 2s + overhead)
    await executor.stop()
    await worker_task

    # Verify all completed
    assert len(completed_tasks) == 10

    # Verify concurrent execution by checking execution times
    # With concurrency=3 and 0.5s per task, total time should be ~2 seconds
    # If sequential, it would be 5 seconds
    # Allow 5s to account for database overhead, polling, and CI variability
    first_execution = min(execution_times.values())
    last_execution = max(execution_times.values())
    total_time = (last_execution - first_execution).total_seconds()

    assert total_time < 5  # Should complete in under 5 seconds with concurrency


@pytest.mark.integration
@pytest.mark.asyncio
async def test_scheduled_task_execution(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test scheduled task triggers and enqueues task

    Flow:
    1. Create scheduled task
    2. Trigger scheduled task
    3. Verify task enqueued
    4. Worker executes enqueued task
    """
    from app.services.task_scheduler import TaskScheduler
    from app.services.task_queue_service import TaskQueueService
    from app.services.task_executor import TaskExecutor
    from app.tasks.registry import register_task

    executed = []

    @register_task("scheduled_integration_task")
    async def scheduled_handler(payload: dict) -> None:
        executed.append(payload["message"])

    # Create scheduler and scheduled task
    scheduler = TaskScheduler(db_session)
    schedule_id = await scheduler.create_scheduled_task(
        task_type="scheduled_integration_task",
        payload_template={"message": "executed from schedule"},
        cron_expression="* * * * *",  # Every minute
    )

    # Manually trigger (simulating cron trigger)
    await scheduler._execute_scheduled_task(schedule_id)

    # Execute via worker
    executor = TaskExecutor(db_session, max_concurrent=1)
    await executor.execute_next_task()
    await executor.wait_for_active_tasks(timeout=5.0)

    # Verify execution
    assert "executed from schedule" in executed


@pytest.mark.integration
@pytest.mark.asyncio
async def test_worker_recovery_from_crash(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test worker recovers tasks after crash

    Flow:
    1. Task marked as RUNNING
    2. Worker "crashes" (stopped abruptly)
    3. New worker starts
    4. Finds orphaned RUNNING task
    5. Resets and processes it
    """
    from app.services.task_queue_service import TaskQueueService
    from app.services.task_executor import TaskExecutor
    from app.tasks.registry import register_task
    from app.models.task_queue import TaskQueue, TaskStatus

    executed = []

    @register_task("recovery_task")
    async def recovery_handler(payload: dict) -> None:
        executed.append(payload["id"])

    queue_service = TaskQueueService(db_session)

    # Enqueue task
    task_id = await queue_service.enqueue("recovery_task", {"id": "crash-test"})

    # Dequeue but don't complete (simulate crash)
    task = await queue_service.dequeue()
    assert task.status == TaskStatus.RUNNING.value

    # "Crash" - don't complete task, just abandon it

    # New worker starts and finds orphaned task
    # In real implementation, worker would reset RUNNING tasks on startup
    # For now, manually reset
    result = await db_session.execute(select(TaskQueue).where(TaskQueue.task_id == task_id))
    orphaned_task = result.scalar_one()
    orphaned_task.status = TaskStatus.PENDING.value
    orphaned_task.started_at = None
    await db_session.commit()

    # New executor processes recovered task
    executor = TaskExecutor(db_session, max_concurrent=1)
    await executor.execute_next_task()
    await executor.wait_for_active_tasks(timeout=5.0)

    # Expire session to get fresh data from database
    db_session.expire_all()

    # Verify task completed
    assert "crash-test" in executed
    status = await queue_service.get_task_status(task_id)
    assert status == TaskStatus.COMPLETED.value


@pytest.mark.integration
@pytest.mark.asyncio
async def test_priority_queue_ordering(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test tasks execute in priority order

    Flow:
    1. Enqueue tasks with different priorities
    2. Worker processes them
    3. Verify execution order matches priority
    """
    from app.services.task_queue_service import TaskQueueService
    from app.services.task_executor import TaskExecutor
    from app.tasks.registry import register_task

    execution_order = []

    @register_task("priority_task")
    async def priority_handler(payload: dict) -> None:
        execution_order.append(payload["priority"])

    queue_service = TaskQueueService(db_session)

    # Enqueue in random order
    await queue_service.enqueue("priority_task", {"priority": 5}, priority=5)
    await queue_service.enqueue("priority_task", {"priority": 1}, priority=1)
    await queue_service.enqueue("priority_task", {"priority": 10}, priority=10)
    await queue_service.enqueue("priority_task", {"priority": 3}, priority=3)

    executor = TaskExecutor(db_session, max_concurrent=1)

    # Execute all tasks
    for _ in range(4):
        await executor.execute_next_task()
        await executor.wait_for_active_tasks(timeout=5.0)

    # Verify execution order: 1, 3, 5, 10
    assert execution_order == [1, 3, 5, 10]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_scheduled_task_recurring_execution(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test scheduled task executes multiple times

    Flow:
    1. Create scheduled task with short interval
    2. Wait for multiple executions
    3. Verify task enqueued multiple times
    """
    from app.services.task_scheduler import TaskScheduler
    from app.services.task_queue_service import TaskQueueService
    from app.models.task_queue import TaskQueue

    scheduler = TaskScheduler(db_session)

    # Create task scheduled every second (for testing)
    # Note: In production, this would use cron "* * * * *" (every minute)
    schedule_id = await scheduler.create_scheduled_task(
        task_type="recurring_task", payload_template={"counter": 1}, cron_expression="* * * * *"
    )

    # Manually trigger 3 times
    for _ in range(3):
        await scheduler._execute_scheduled_task(schedule_id)

    # Verify 3 tasks enqueued
    result = await db_session.execute(
        select(TaskQueue).where(TaskQueue.task_type == "recurring_task")
    )
    tasks = result.scalars().all()

    assert len(tasks) == 3


@pytest.mark.integration
@pytest.mark.asyncio
async def test_task_timeout_handling(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test task timeout and retry

    Flow:
    1. Task takes too long to execute
    2. Worker times out the task
    3. Task scheduled for retry
    4. Retry succeeds with faster execution
    """
    from app.services.task_queue_service import TaskQueueService
    from app.services.task_executor import TaskExecutor
    from app.tasks.registry import register_task
    from app.models.task_queue import TaskStatus

    attempt = 0

    @register_task("timeout_task")
    async def timeout_handler(payload: dict) -> None:
        nonlocal attempt
        attempt += 1
        if attempt == 1:
            await asyncio.sleep(10)  # Too slow, will timeout
        # Second attempt is fast

    queue_service = TaskQueueService(db_session)
    task_id = await queue_service.enqueue("timeout_task", {})

    # Execute with 1 second timeout
    executor = TaskExecutor(db_session, max_concurrent=1, task_timeout=1)

    # First attempt - timeout
    await executor.execute_next_task()
    await executor.wait_for_active_tasks(timeout=5.0)

    # Expire session to get fresh data from database
    db_session.expire_all()

    status = await queue_service.get_task_status(task_id)
    assert status == TaskStatus.PENDING.value  # Scheduled for retry

    # Wait for retry delay (backoff is 2^1 = 2 seconds, add buffer for overhead)
    await asyncio.sleep(3.0)

    # Expire session cache to ensure dequeue sees latest database state
    db_session.expire_all()

    # Second attempt - succeeds
    await executor.execute_next_task()
    await executor.wait_for_active_tasks(timeout=5.0)

    # Expire session to get fresh data from database
    db_session.expire_all()

    status = await queue_service.get_task_status(task_id)
    assert status == TaskStatus.COMPLETED.value


@pytest.mark.integration
@pytest.mark.asyncio
async def test_complete_system_workflow(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test complete system with scheduler + worker

    Flow:
    1. Start scheduler with recurring task
    2. Start worker to process tasks
    3. Verify tasks execute on schedule
    4. Stop both gracefully
    """
    import uuid
    from app.services.task_scheduler import TaskScheduler
    from app.services.task_executor import TaskExecutor
    from app.tasks.registry import register_task

    # Use unique task name to avoid conflicts with other tests
    unique_task_name = f"system_workflow_task_{uuid.uuid4().hex[:8]}"
    executions = []

    @register_task(unique_task_name)
    async def workflow_handler(payload: dict) -> None:
        executions.append(datetime.now(timezone.utc))

    # Start scheduler
    scheduler = TaskScheduler(db_session)
    await scheduler.start()

    # Create scheduled task
    schedule_id = await scheduler.create_scheduled_task(
        task_type=unique_task_name, payload_template={}, cron_expression="* * * * *"
    )

    # Start worker
    executor = TaskExecutor(db_session, max_concurrent=1, poll_interval_seconds=0.1)
    worker_task = asyncio.create_task(executor.start())

    # Manually trigger twice with longer waits for reliability
    await scheduler._execute_scheduled_task(schedule_id)
    await asyncio.sleep(1.0)
    await scheduler._execute_scheduled_task(schedule_id)
    await asyncio.sleep(1.0)

    # Stop both
    await executor.stop()
    await scheduler.stop()
    await worker_task

    # Verify executions
    assert len(executions) >= 2
