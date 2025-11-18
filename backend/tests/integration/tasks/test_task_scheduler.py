"""
Integration Test Suite: Task Scheduler

Tests cover database-dependent scheduler operations:
- Scheduled task creation with cron expressions
- Cron trigger execution
- Task cancellation
- Scheduler lifecycle (start/stop)

Note: These tests require a real database connection (port 5433).
Originally in unit/tasks but moved to integration/tasks as they
require database transactions and cannot use mocks.
"""

import pytest
import asyncio
from datetime import datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.scheduled_task import ScheduledTask
from app.models.task_queue import TaskQueue


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_create_scheduled_task(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test creating scheduled task

    Acceptance Criteria:
    - Scheduled task created in database
    - Cron expression validated
    - Task is active by default
    - next_run calculated from cron
    """
    from app.services.task_scheduler import TaskScheduler
    from app.models.scheduled_task import ScheduledTask

    scheduler = TaskScheduler(db_session)

    schedule_id = await scheduler.create_scheduled_task(
        task_type="fetch_rss",
        payload_template={"source_id": 1},
        cron_expression="0 */6 * * *",  # Every 6 hours
        description="Fetch RSS every 6 hours"
    )

    assert schedule_id is not None

    # Verify in database
    result = await db_session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    task = result.scalar_one()

    assert task.task_type == "fetch_rss"
    assert task.payload_template == {"source_id": 1}
    assert task.cron_expression == "0 */6 * * *"
    assert task.is_active is True
    assert task.next_run is not None
    assert task.description == "Fetch RSS every 6 hours"


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_invalid_cron_expression(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test invalid cron expression rejected

    Acceptance Criteria:
    - Invalid cron raises ValueError
    - Error message indicates cron format issue
    """
    from app.services.task_scheduler import TaskScheduler

    scheduler = TaskScheduler(db_session)

    with pytest.raises(ValueError, match="Invalid cron expression"):
        await scheduler.create_scheduled_task(
            task_type="test",
            payload_template={},
            cron_expression="invalid cron"
        )


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_scheduler_start_loads_tasks(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test scheduler loads active tasks on start

    Acceptance Criteria:
    - Active scheduled tasks loaded from database
    - Jobs registered with APScheduler
    - Inactive tasks not loaded
    """
    from app.services.task_scheduler import TaskScheduler

    # Create scheduled tasks
    scheduler1 = TaskScheduler(db_session)
    schedule_id1 = await scheduler1.create_scheduled_task(
        task_type="active_task",
        payload_template={},
        cron_expression="0 0 * * *"
    )

    schedule_id2 = await scheduler1.create_scheduled_task(
        task_type="inactive_task",
        payload_template={},
        cron_expression="0 0 * * *"
    )

    # Deactivate second task
    await scheduler1.deactivate_scheduled_task(schedule_id2)

    # Create new scheduler and start
    scheduler2 = TaskScheduler(db_session)
    await scheduler2.start()

    # Verify only active task loaded
    jobs = scheduler2.get_jobs()
    assert len(jobs) == 1
    assert jobs[0]["schedule_id"] == schedule_id1

    await scheduler2.stop()


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_scheduled_task_enqueus_task(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test scheduled task enqueues actual task

    Acceptance Criteria:
    - When triggered, enqueues task in task_queue
    - Payload template applied correctly
    - last_run updated after execution
    """
    from app.services.task_scheduler import TaskScheduler
    from app.services.task_queue_service import TaskQueueService
    from app.models.scheduled_task import ScheduledTask
    from app.models.task_queue import TaskQueue

    scheduler = TaskScheduler(db_session)
    schedule_id = await scheduler.create_scheduled_task(
        task_type="test_task",
        payload_template={"key": "value"},
        cron_expression="* * * * *"  # Every minute
    )

    # Manually trigger execution
    await scheduler._execute_scheduled_task(schedule_id)

    # Verify task enqueued
    queue_service = TaskQueueService(db_session)
    tasks = await db_session.execute(
        select(TaskQueue).where(TaskQueue.task_type == "test_task")
    )
    task = tasks.scalar_one()

    assert task.payload == {"key": "value"}
    assert task.priority == 4  # High priority for scheduled tasks

    # Verify last_run updated
    result = await db_session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    scheduled = result.scalar_one()
    assert scheduled.last_run is not None


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_deactivate_scheduled_task(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test deactivating scheduled task

    Acceptance Criteria:
    - Task marked as inactive
    - Job removed from APScheduler
    - Task no longer executes
    """
    from app.services.task_scheduler import TaskScheduler

    scheduler = TaskScheduler(db_session)
    await scheduler.start()

    schedule_id = await scheduler.create_scheduled_task(
        task_type="test",
        payload_template={},
        cron_expression="0 0 * * *"
    )

    # Verify job exists
    jobs_before = scheduler.get_jobs()
    assert len(jobs_before) == 1

    # Deactivate
    await scheduler.deactivate_scheduled_task(schedule_id)

    # Verify job removed
    jobs_after = scheduler.get_jobs()
    assert len(jobs_after) == 0

    await scheduler.stop()


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_activate_scheduled_task(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test reactivating scheduled task

    Acceptance Criteria:
    - Inactive task becomes active
    - Job added back to APScheduler
    """
    from app.services.task_scheduler import TaskScheduler

    scheduler = TaskScheduler(db_session)
    await scheduler.start()

    schedule_id = await scheduler.create_scheduled_task(
        task_type="test",
        payload_template={},
        cron_expression="0 0 * * *"
    )

    # Deactivate then reactivate
    await scheduler.deactivate_scheduled_task(schedule_id)
    await scheduler.activate_scheduled_task(schedule_id)

    # Verify job exists again
    jobs = scheduler.get_jobs()
    assert len(jobs) == 1
    assert jobs[0]["schedule_id"] == schedule_id

    await scheduler.stop()


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_update_scheduled_task_cron(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test updating cron expression

    Acceptance Criteria:
    - Cron expression updated in database
    - Job rescheduled with new trigger
    - next_run recalculated
    """
    from app.services.task_scheduler import TaskScheduler
    from app.models.scheduled_task import ScheduledTask

    scheduler = TaskScheduler(db_session)
    await scheduler.start()

    schedule_id = await scheduler.create_scheduled_task(
        task_type="test",
        payload_template={},
        cron_expression="0 0 * * *"  # Daily
    )

    # Update to hourly
    await scheduler.update_cron_expression(
        schedule_id,
        "0 * * * *"  # Hourly
    )

    # Verify updated in database
    result = await db_session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    task = result.scalar_one()

    assert task.cron_expression == "0 * * * *"

    await scheduler.stop()


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_delete_scheduled_task(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test deleting scheduled task

    Acceptance Criteria:
    - Task removed from database
    - Job removed from APScheduler
    """
    from app.services.task_scheduler import TaskScheduler
    from app.models.scheduled_task import ScheduledTask

    scheduler = TaskScheduler(db_session)
    await scheduler.start()

    schedule_id = await scheduler.create_scheduled_task(
        task_type="test",
        payload_template={},
        cron_expression="0 0 * * *"
    )

    # Delete
    await scheduler.delete_scheduled_task(schedule_id)

    # Verify not in database
    result = await db_session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    task = result.scalar_one_or_none()
    assert task is None

    # Verify job removed
    jobs = scheduler.get_jobs()
    assert len(jobs) == 0

    await scheduler.stop()


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_scheduler_graceful_shutdown(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test scheduler stops gracefully

    Acceptance Criteria:
    - Stop completes without hanging
    - Running jobs allowed to finish
    - No new jobs start after stop
    """
    from app.services.task_scheduler import TaskScheduler

    scheduler = TaskScheduler(db_session)
    await scheduler.start()

    assert scheduler.is_running is True

    await scheduler.stop()

    assert scheduler.is_running is False


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_cron_next_run_calculation(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test next_run calculated correctly from cron

    Acceptance Criteria:
    - next_run is in the future
    - next_run matches cron schedule
    """
    from app.services.task_scheduler import TaskScheduler
    from app.models.scheduled_task import ScheduledTask

    scheduler = TaskScheduler(db_session)

    # Create daily task at midnight
    schedule_id = await scheduler.create_scheduled_task(
        task_type="daily_task",
        payload_template={},
        cron_expression="0 0 * * *"
    )

    result = await db_session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    task = result.scalar_one()

    # Verify next_run is in future
    assert task.next_run > datetime.now(timezone.utc)

    # Verify next_run hour is midnight (0)
    assert task.next_run.hour == 0
    assert task.next_run.minute == 0


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_list_scheduled_tasks(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test listing scheduled tasks

    Acceptance Criteria:
    - Returns all scheduled tasks
    - Can filter by active/inactive
    - Returns task details
    """
    from app.services.task_scheduler import TaskScheduler

    scheduler = TaskScheduler(db_session)

    # Create tasks
    await scheduler.create_scheduled_task("task1", {}, "0 0 * * *")
    schedule_id2 = await scheduler.create_scheduled_task("task2", {}, "0 0 * * *")
    await scheduler.create_scheduled_task("task3", {}, "0 0 * * *")

    # Deactivate one
    await scheduler.deactivate_scheduled_task(schedule_id2)

    # List all
    all_tasks = await scheduler.list_scheduled_tasks()
    assert len(all_tasks) == 3

    # List active only
    active_tasks = await scheduler.list_scheduled_tasks(active_only=True)
    assert len(active_tasks) == 2

    # List inactive only
    inactive_tasks = await scheduler.list_scheduled_tasks(active_only=False)
    # This should include all, so we need a different filter
    inactive_count = sum(1 for t in all_tasks if not t["is_active"])
    assert inactive_count == 1


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_scheduled_task_with_dynamic_payload(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test payload template supports dynamic values

    Acceptance Criteria:
    - Payload template can include placeholders
    - Placeholders replaced at execution time (e.g., {date}, {timestamp})
    """
    from app.services.task_scheduler import TaskScheduler
    from app.services.task_queue_service import TaskQueueService
    from app.models.task_queue import TaskQueue

    scheduler = TaskScheduler(db_session)

    # Create task with placeholder
    schedule_id = await scheduler.create_scheduled_task(
        task_type="daily_report",
        payload_template={
            "report_type": "daily",
            "date": "{date}",  # Placeholder for current date
            "timestamp": "{timestamp}"
        },
        cron_expression="0 0 * * *"
    )

    # Trigger execution
    await scheduler._execute_scheduled_task(schedule_id)

    # Verify placeholders replaced
    result = await db_session.execute(
        select(TaskQueue).where(TaskQueue.task_type == "daily_report")
    )
    task = result.scalar_one()

    assert "{date}" not in str(task.payload)
    assert "{timestamp}" not in str(task.payload)
    assert "report_type" in task.payload
    assert task.payload["report_type"] == "daily"


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_scheduler_handles_execution_error(db_session: AsyncSession) -> None:
    """
    🔴 RED: Test scheduler continues after scheduled task execution error

    Acceptance Criteria:
    - Execution error logged but doesn't crash scheduler
    - Other scheduled tasks continue to execute
    - Failed executions tracked
    """
    from app.services.task_scheduler import TaskScheduler
    from unittest.mock import patch

    scheduler = TaskScheduler(db_session)

    schedule_id = await scheduler.create_scheduled_task(
        task_type="failing_scheduled",
        payload_template={},
        cron_expression="* * * * *"
    )

    # Mock task queue to fail
    with patch.object(scheduler, "_enqueue_task_from_schedule") as mock_enqueue:
        mock_enqueue.side_effect = Exception("Enqueue failed")

        # Try to execute - should not crash
        try:
            await scheduler._execute_scheduled_task(schedule_id)
        except Exception:
            pytest.fail("Scheduler should handle execution errors gracefully")

    # Scheduler should still be operational
    await scheduler.start()
    assert scheduler.is_running is True
    await scheduler.stop()


# DD-15: Tests for process_due_schedules() method used by scheduler daemon


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_process_due_schedules_with_no_due_tasks(db_session: AsyncSession) -> None:
    """
    Test process_due_schedules returns 0 when no tasks are due.

    Acceptance Criteria:
    - Returns 0 when no tasks exist
    - Returns 0 when all tasks have next_run in future
    - Logs "no_due_schedules" debug message
    """
    from app.services.task_scheduler import TaskScheduler
    from datetime import timedelta

    scheduler = TaskScheduler(db_session)

    # Create task with next_run in future
    future_time = datetime.now(timezone.utc) + timedelta(hours=1)
    await scheduler.create_scheduled_task(
        task_type="future_task",
        payload_template={"key": "value"},
        cron_expression="0 0 * * *"
    )

    # Process with current time - nothing should be due
    count = await scheduler.process_due_schedules()
    assert count == 0


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_process_due_schedules_with_single_due_task(db_session: AsyncSession) -> None:
    """
    Test process_due_schedules processes single due task.

    Acceptance Criteria:
    - Task enqueued when next_run <= current_time
    - last_run updated to current_time
    - run_count incremented by 1
    - next_run recalculated from cron
    - last_task_id set to enqueued task ID
    - Returns 1 (processed count)
    """
    from app.services.task_scheduler import TaskScheduler
    from app.models.scheduled_task import ScheduledTask
    from app.models.task_queue import TaskQueue
    from datetime import timedelta

    scheduler = TaskScheduler(db_session)

    # Create task with past next_run
    schedule_id = await scheduler.create_scheduled_task(
        task_type="due_task",
        payload_template={"podcast_id": 123},
        cron_expression="0 */6 * * *"  # Every 6 hours
    )

    # Manually set next_run to past
    result = await db_session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    scheduled = result.scalar_one()
    past_time = datetime.now(timezone.utc) - timedelta(minutes=5)
    scheduled.next_run = past_time
    await db_session.commit()

    # Process due schedules
    current_time = datetime.now(timezone.utc)
    count = await scheduler.process_due_schedules(current_time)

    assert count == 1

    # Verify task enqueued
    queue_result = await db_session.execute(
        select(TaskQueue).where(TaskQueue.task_type == "due_task")
    )
    queued_task = queue_result.scalar_one()
    assert queued_task.payload == {"podcast_id": 123}
    assert queued_task.priority == 4

    # Verify scheduled task updated
    await db_session.refresh(scheduled)
    assert scheduled.last_run == current_time
    assert scheduled.run_count == 1
    assert scheduled.last_task_id == queued_task.task_id
    assert scheduled.next_run > current_time  # Recalculated to future


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_process_due_schedules_with_multiple_due_tasks(db_session: AsyncSession) -> None:
    """
    Test process_due_schedules processes multiple due tasks.

    Acceptance Criteria:
    - All due tasks processed
    - Tasks processed in next_run order (oldest first)
    - Returns count of processed tasks
    """
    from app.services.task_scheduler import TaskScheduler
    from app.models.scheduled_task import ScheduledTask
    from datetime import timedelta

    scheduler = TaskScheduler(db_session)

    # Create 3 tasks with different past next_run times
    schedule_ids = []
    for i in range(3):
        schedule_id = await scheduler.create_scheduled_task(
            task_type=f"task_{i}",
            payload_template={"index": i},
            cron_expression="0 */6 * * *"
        )
        schedule_ids.append(schedule_id)

    # Set all to past (with different times)
    current_time = datetime.now(timezone.utc)
    for idx, schedule_id in enumerate(schedule_ids):
        result = await db_session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        )
        scheduled = result.scalar_one()
        # Oldest first: task_0 is -15min, task_1 is -10min, task_2 is -5min
        scheduled.next_run = current_time - timedelta(minutes=15 - (idx * 5))
        await db_session.commit()

    # Process all due schedules
    count = await scheduler.process_due_schedules(current_time)

    assert count == 3

    # Verify all tasks have run_count = 1
    for schedule_id in schedule_ids:
        result = await db_session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        )
        scheduled = result.scalar_one()
        assert scheduled.run_count == 1
        assert scheduled.last_run == current_time


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_process_due_schedules_skips_inactive_tasks(db_session: AsyncSession) -> None:
    """
    Test process_due_schedules ignores inactive tasks.

    Acceptance Criteria:
    - Inactive tasks with due next_run are NOT processed
    - Only active tasks processed
    - Returns count excluding inactive tasks
    """
    from app.services.task_scheduler import TaskScheduler
    from app.models.scheduled_task import ScheduledTask
    from datetime import timedelta

    scheduler = TaskScheduler(db_session)

    # Create active task
    active_id = await scheduler.create_scheduled_task(
        task_type="active_task",
        payload_template={},
        cron_expression="0 */6 * * *"
    )

    # Create inactive task
    inactive_id = await scheduler.create_scheduled_task(
        task_type="inactive_task",
        payload_template={},
        cron_expression="0 */6 * * *"
    )
    await scheduler.deactivate_scheduled_task(inactive_id)

    # Set both to past next_run
    current_time = datetime.now(timezone.utc)
    past_time = current_time - timedelta(minutes=5)

    for schedule_id in [active_id, inactive_id]:
        result = await db_session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        )
        scheduled = result.scalar_one()
        scheduled.next_run = past_time
        await db_session.commit()

    # Process - only active task should be processed
    count = await scheduler.process_due_schedules(current_time)

    assert count == 1

    # Verify only active task was executed
    result = await db_session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == active_id)
    )
    active_task = result.scalar_one()
    assert active_task.run_count == 1

    result = await db_session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == inactive_id)
    )
    inactive_task = result.scalar_one()
    assert inactive_task.run_count == 0  # Not executed


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_process_due_schedules_handles_execution_errors_gracefully(db_session: AsyncSession) -> None:
    """
    Test process_due_schedules continues processing after error.

    Acceptance Criteria:
    - If one task fails, others still process
    - Error logged but doesn't crash
    - Returns count of successfully processed tasks
    - Failed tasks excluded from count
    """
    from app.services.task_scheduler import TaskScheduler
    from app.models.scheduled_task import ScheduledTask
    from unittest.mock import patch, AsyncMock
    from datetime import timedelta

    scheduler = TaskScheduler(db_session)

    # Create 3 tasks
    schedule_ids = []
    for i in range(3):
        schedule_id = await scheduler.create_scheduled_task(
            task_type=f"task_{i}",
            payload_template={"index": i},
            cron_expression="0 */6 * * *"
        )
        schedule_ids.append(schedule_id)

    # Set all to past
    current_time = datetime.now(timezone.utc)
    past_time = current_time - timedelta(minutes=5)
    for schedule_id in schedule_ids:
        result = await db_session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        )
        scheduled = result.scalar_one()
        scheduled.next_run = past_time
        await db_session.commit()

    # Mock enqueue to fail for task_1 only
    original_enqueue = scheduler.queue_service.enqueue
    async def mock_enqueue(task_type, payload, priority):
        if task_type == "task_1":
            raise Exception("Simulated enqueue failure")
        return await original_enqueue(task_type, payload, priority)

    with patch.object(scheduler.queue_service, "enqueue", side_effect=mock_enqueue):
        count = await scheduler.process_due_schedules(current_time)

    # Should process 2 successfully (task_0 and task_2), fail on task_1
    assert count == 2

    # Verify task_0 and task_2 executed, task_1 did not
    for idx, schedule_id in enumerate(schedule_ids):
        result = await db_session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        )
        scheduled = result.scalar_one()
        if idx == 1:
            assert scheduled.run_count == 0  # Failed task
        else:
            assert scheduled.run_count == 1  # Successful tasks


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_process_due_schedules_expands_payload_placeholders(db_session: AsyncSession) -> None:
    """
    Test process_due_schedules expands {date} and {timestamp} placeholders.

    Acceptance Criteria:
    - {date} replaced with YYYY-MM-DD format
    - {timestamp} replaced with ISO format
    - Other payload values unchanged
    """
    from app.services.task_scheduler import TaskScheduler
    from app.models.task_queue import TaskQueue
    from datetime import timedelta

    scheduler = TaskScheduler(db_session)

    # Create task with placeholders
    schedule_id = await scheduler.create_scheduled_task(
        task_type="daily_episode",
        payload_template={
            "podcast_id": 456,
            "date": "{date}",
            "timestamp": "{timestamp}"
        },
        cron_expression="0 9 * * *"
    )

    # Set to past
    current_time = datetime.now(timezone.utc)
    past_time = current_time - timedelta(minutes=5)
    result = await db_session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    scheduled = result.scalar_one()
    scheduled.next_run = past_time
    await db_session.commit()

    # Process
    count = await scheduler.process_due_schedules(current_time)
    assert count == 1

    # Verify payload expanded
    queue_result = await db_session.execute(
        select(TaskQueue).where(TaskQueue.task_type == "daily_episode")
    )
    queued_task = queue_result.scalar_one()

    assert queued_task.payload["podcast_id"] == 456
    assert "{date}" not in queued_task.payload["date"]
    assert "{timestamp}" not in queued_task.payload["timestamp"]
    # Check format: date should be YYYY-MM-DD
    assert len(queued_task.payload["date"]) == 10  # "2025-10-30"
    assert queued_task.payload["date"].count("-") == 2


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_process_due_schedules_recalculates_next_run_correctly(db_session: AsyncSession) -> None:
    """
    Test process_due_schedules recalculates next_run based on cron.

    Acceptance Criteria:
    - next_run updated to next occurrence from cron
    - next_run is in the future after processing
    - Different cron expressions produce correct intervals
    """
    from app.services.task_scheduler import TaskScheduler
    from app.models.scheduled_task import ScheduledTask
    from datetime import timedelta

    scheduler = TaskScheduler(db_session)

    # Create hourly task
    schedule_id = await scheduler.create_scheduled_task(
        task_type="hourly_task",
        payload_template={},
        cron_expression="0 * * * *"  # Every hour at minute 0
    )

    # Set next_run to past
    current_time = datetime.now(timezone.utc)
    past_time = current_time - timedelta(hours=1)
    result = await db_session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    scheduled = result.scalar_one()
    original_next_run = scheduled.next_run
    scheduled.next_run = past_time
    await db_session.commit()

    # Process
    count = await scheduler.process_due_schedules(current_time)
    assert count == 1

    # Verify next_run recalculated
    await db_session.refresh(scheduled)
    assert scheduled.next_run > current_time
    # next_run should be recalculated from past_time, not remain at past_time
    assert scheduled.next_run != past_time
    # For hourly task, next_run should be within next 2 hours
    assert scheduled.next_run < current_time + timedelta(hours=2)


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_process_due_schedules_default_current_time(db_session: AsyncSession) -> None:
    """
    Test process_due_schedules uses current time when not provided.

    Acceptance Criteria:
    - current_time defaults to datetime.now(timezone.utc)
    - Processes tasks correctly with default time
    """
    from app.services.task_scheduler import TaskScheduler
    from app.models.scheduled_task import ScheduledTask
    from datetime import timedelta

    scheduler = TaskScheduler(db_session)

    # Create task with past next_run
    schedule_id = await scheduler.create_scheduled_task(
        task_type="default_time_task",
        payload_template={},
        cron_expression="0 */6 * * *"
    )

    # Set to past
    past_time = datetime.now(timezone.utc) - timedelta(minutes=5)
    result = await db_session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    scheduled = result.scalar_one()
    scheduled.next_run = past_time
    await db_session.commit()

    # Process WITHOUT providing current_time (tests default)
    count = await scheduler.process_due_schedules()

    assert count == 1

    # Verify last_run is recent (within last few seconds)
    await db_session.refresh(scheduled)
    time_diff = datetime.now(timezone.utc) - scheduled.last_run
    assert time_diff.total_seconds() < 5  # Should be nearly instant
