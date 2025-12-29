"""
Integration Test Suite: Schedule Execution Service (DD-F060)

Tests cover the orchestration of schedule execution with:
- Run history tracking via ScheduleRunHistoryService
- User notifications for schedule events
- Failure tracking and auto-pause logic
- Quota validation before execution
"""

from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.associations import UserPodcast
from app.models.podcast import Podcast
from app.models.schedule_run_history import ScheduleRunHistory
from app.models.scheduled_task import ScheduledTask
from app.models.task_queue import TaskQueue
from app.models.user import User
from app.models.user_notification import UserNotification


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_execute_schedule_success(session: AsyncSession) -> None:
    """
    Test successful schedule execution creates run history.

    Acceptance Criteria:
    - Task enqueued successfully
    - Run history created with SUCCESS status
    - Schedule run_count incremented
    - consecutive_failures reset to 0
    """
    from app.services.schedule_execution_service import ScheduleExecutionService
    from app.services.task_scheduler import TaskScheduler

    # Create test user
    user = User(
        email="test@example.com",
        hashed_password="test",
        first_name="Test",
        last_name="User",
        is_active=True,
    )
    session.add(user)
    await session.flush()

    # Create test podcast
    podcast = Podcast(
        title="Test Podcast", user_id=user.user_id, target_duration_minutes=15, status="active"
    )
    session.add(podcast)
    await session.flush()

    # Create user-podcast ownership
    user_podcast = UserPodcast(user_id=user.user_id, podcast_id=podcast.podcast_id, role="owner")
    session.add(user_podcast)
    await session.flush()

    # Create scheduled task
    scheduler = TaskScheduler(session)
    schedule_id = await scheduler.create_scheduled_task(
        task_type="episode_generation",
        payload_template={"podcast_id": podcast.podcast_id},
        cron_expression="0 9 * * *",
        description="Daily episode",
    )

    # Get the schedule
    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    schedule = result.scalar_one()

    # Execute schedule
    execution_service = ScheduleExecutionService(session)
    current_time = datetime.now(UTC)
    payload = {"podcast_id": podcast.podcast_id}

    result = await execution_service.execute_schedule(
        schedule=schedule, payload=payload, current_time=current_time
    )

    # Verify success
    assert result["status"] == "success"
    assert "task_id" in result
    assert "run_id" in result

    # Verify run history created
    history_result = await session.execute(
        select(ScheduleRunHistory).where(ScheduleRunHistory.schedule_id == schedule_id)
    )
    run_history = history_result.scalar_one()
    assert run_history.run_status == ScheduleRunHistory.STATUS_SUCCESS
    assert run_history.podcast_id == podcast.podcast_id

    # Verify schedule updated
    await session.refresh(schedule)
    assert schedule.run_count == 1
    assert schedule.consecutive_failures == 0


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_execute_schedule_quota_insufficient(session: AsyncSession) -> None:
    """
    Test schedule skipped due to insufficient quota.

    Acceptance Criteria:
    - Task NOT enqueued when quota insufficient
    - Run history created with SKIPPED_QUOTA status
    - User notification created
    - Schedule not marked as failed
    """
    from app.services.schedule_execution_service import ScheduleExecutionService
    from app.services.task_scheduler import TaskScheduler

    # Create test user
    user = User(
        email="quota_test@example.com",
        hashed_password="test",
        first_name="Quota",
        last_name="User",
        is_active=True,
    )
    session.add(user)
    await session.flush()

    # Create test podcast with large target duration
    podcast = Podcast(
        title="Quota Test Podcast",
        user_id=user.user_id,
        target_duration_minutes=60,  # Large duration
        status="active",
    )
    session.add(podcast)
    await session.flush()

    # Create user-podcast ownership
    user_podcast = UserPodcast(user_id=user.user_id, podcast_id=podcast.podcast_id, role="owner")
    session.add(user_podcast)
    await session.flush()

    # Create scheduled task
    scheduler = TaskScheduler(session)
    schedule_id = await scheduler.create_scheduled_task(
        task_type="episode_generation",
        payload_template={"podcast_id": podcast.podcast_id},
        cron_expression="0 9 * * *",
    )

    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    schedule = result.scalar_one()

    # Mock quota service to return insufficient quota
    with patch(
        "app.services.schedule_execution_service.ScheduleExecutionService._check_quota"
    ) as mock_quota:
        mock_quota.return_value = {"has_quota": False, "required": 60, "available": 10}

        execution_service = ScheduleExecutionService(session)
        result = await execution_service.execute_schedule(
            schedule=schedule, payload={"podcast_id": podcast.podcast_id}
        )

    # Verify skipped
    assert result["status"] == "skipped_quota"
    assert "quota_info" in result

    # Verify run history created with quota status
    history_result = await session.execute(
        select(ScheduleRunHistory).where(ScheduleRunHistory.schedule_id == schedule_id)
    )
    run_history = history_result.scalar_one()
    assert run_history.run_status == ScheduleRunHistory.STATUS_SKIPPED_QUOTA

    # Verify notification created
    notification_result = await session.execute(
        select(UserNotification).where(
            UserNotification.user_id == user.user_id,
            UserNotification.notification_type == UserNotification.TYPE_QUOTA_INSUFFICIENT,
        )
    )
    notification = notification_result.scalar_one_or_none()
    assert notification is not None


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_execute_schedule_failure_tracking(session: AsyncSession) -> None:
    """
    Test execution failure increments consecutive_failures.

    Acceptance Criteria:
    - consecutive_failures incremented on failure
    - last_error_message recorded
    - Run history created with FAILED status
    """
    from app.services.schedule_execution_service import ScheduleExecutionService
    from app.services.task_scheduler import TaskScheduler

    # Create test user
    user = User(
        email="failure_test@example.com",
        hashed_password="test",
        first_name="Failure",
        last_name="User",
        is_active=True,
    )
    session.add(user)
    await session.flush()

    # Create test podcast
    podcast = Podcast(
        title="Failure Test Podcast",
        user_id=user.user_id,
        target_duration_minutes=15,
        status="active",
    )
    session.add(podcast)
    await session.flush()

    # Create user-podcast ownership
    user_podcast = UserPodcast(user_id=user.user_id, podcast_id=podcast.podcast_id, role="owner")
    session.add(user_podcast)
    await session.flush()

    # Create scheduled task
    scheduler = TaskScheduler(session)
    schedule_id = await scheduler.create_scheduled_task(
        task_type="episode_generation",
        payload_template={"podcast_id": podcast.podcast_id},
        cron_expression="0 9 * * *",
    )

    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    schedule = result.scalar_one()

    # Mock task queue to fail
    with patch("app.services.schedule_execution_service.TaskQueueService.enqueue") as mock_enqueue:
        mock_enqueue.side_effect = Exception("Simulated enqueue failure")

        execution_service = ScheduleExecutionService(session)
        result = await execution_service.execute_schedule(
            schedule=schedule, payload={"podcast_id": podcast.podcast_id}
        )

    # Verify failure result
    assert result["status"] == "failed"
    assert "error" in result

    # Verify consecutive_failures incremented
    await session.refresh(schedule)
    assert schedule.consecutive_failures == 1
    assert schedule.last_error_message is not None
    assert "Simulated enqueue failure" in schedule.last_error_message

    # Verify run history created with FAILED status
    history_result = await session.execute(
        select(ScheduleRunHistory).where(ScheduleRunHistory.schedule_id == schedule_id)
    )
    run_history = history_result.scalar_one()
    assert run_history.run_status == ScheduleRunHistory.STATUS_FAILED


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_execute_schedule_auto_pause_after_three_failures(session: AsyncSession) -> None:
    """
    Test schedule auto-paused after 3 consecutive failures.

    Acceptance Criteria:
    - Schedule paused after 3 failures
    - pause_reason set to 'failure'
    - User notification sent for pause
    - is_active set to False
    """
    from app.services.schedule_execution_service import ScheduleExecutionService
    from app.services.task_scheduler import TaskScheduler

    # Create test user
    user = User(
        email="autopause_test@example.com",
        hashed_password="test",
        first_name="AutoPause",
        last_name="User",
        is_active=True,
    )
    session.add(user)
    await session.flush()

    # Create test podcast
    podcast = Podcast(
        title="AutoPause Test Podcast",
        user_id=user.user_id,
        target_duration_minutes=15,
        status="active",
    )
    session.add(podcast)
    await session.flush()

    # Create user-podcast ownership
    user_podcast = UserPodcast(user_id=user.user_id, podcast_id=podcast.podcast_id, role="owner")
    session.add(user_podcast)
    await session.flush()

    # Create scheduled task with 2 existing failures
    scheduler = TaskScheduler(session)
    schedule_id = await scheduler.create_scheduled_task(
        task_type="episode_generation",
        payload_template={"podcast_id": podcast.podcast_id},
        cron_expression="0 9 * * *",
    )

    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    schedule = result.scalar_one()

    # Set existing failures to 2 (next failure will trigger pause)
    schedule.consecutive_failures = 2
    await session.commit()

    # Mock task queue to fail
    with patch("app.services.schedule_execution_service.TaskQueueService.enqueue") as mock_enqueue:
        mock_enqueue.side_effect = Exception("Third failure")

        execution_service = ScheduleExecutionService(session)
        result = await execution_service.execute_schedule(
            schedule=schedule, payload={"podcast_id": podcast.podcast_id}
        )

    # Verify auto-paused
    assert result["status"] == "failed"
    assert result["auto_paused"] is True

    # Verify schedule paused
    await session.refresh(schedule)
    assert schedule.is_active is False
    assert schedule.pause_reason == ScheduledTask.PAUSE_FAILURE
    assert schedule.consecutive_failures == 3

    # Verify pause notification created
    notification_result = await session.execute(
        select(UserNotification).where(
            UserNotification.user_id == user.user_id,
            UserNotification.notification_type == UserNotification.TYPE_SCHEDULE_PAUSED,
        )
    )
    notification = notification_result.scalar_one_or_none()
    assert notification is not None


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_execute_schedule_success_resets_failures(session: AsyncSession) -> None:
    """
    Test successful execution resets consecutive_failures.

    Acceptance Criteria:
    - consecutive_failures reset to 0 on success
    - last_error_message cleared
    """
    from app.services.schedule_execution_service import ScheduleExecutionService
    from app.services.task_scheduler import TaskScheduler

    # Create test user
    user = User(
        email="reset_test@example.com",
        hashed_password="test",
        first_name="Reset",
        last_name="User",
        is_active=True,
    )
    session.add(user)
    await session.flush()

    # Create test podcast
    podcast = Podcast(
        title="Reset Test Podcast",
        user_id=user.user_id,
        target_duration_minutes=15,
        status="active",
    )
    session.add(podcast)
    await session.flush()

    # Create user-podcast ownership
    user_podcast = UserPodcast(user_id=user.user_id, podcast_id=podcast.podcast_id, role="owner")
    session.add(user_podcast)
    await session.flush()

    # Create scheduled task with existing failures
    scheduler = TaskScheduler(session)
    schedule_id = await scheduler.create_scheduled_task(
        task_type="episode_generation",
        payload_template={"podcast_id": podcast.podcast_id},
        cron_expression="0 9 * * *",
    )

    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    schedule = result.scalar_one()

    # Set existing failures
    schedule.consecutive_failures = 2
    schedule.last_error_message = "Previous error"
    await session.commit()

    # Execute successfully
    execution_service = ScheduleExecutionService(session)
    result = await execution_service.execute_schedule(
        schedule=schedule, payload={"podcast_id": podcast.podcast_id}
    )

    # Verify success
    assert result["status"] == "success"

    # Verify failures reset
    await session.refresh(schedule)
    assert schedule.consecutive_failures == 0


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_process_due_schedules_with_execution_service(session: AsyncSession) -> None:
    """
    Test TaskScheduler.process_due_schedules uses ScheduleExecutionService.

    Acceptance Criteria:
    - Run history created for processed schedules
    - Notifications sent as appropriate
    - Uses ScheduleExecutionService when use_execution_service=True
    """
    from app.models.scheduled_task import ScheduledTask
    from app.services.task_scheduler import TaskScheduler

    # Create test user
    user = User(
        email="integration_test@example.com",
        hashed_password="test",
        first_name="Integration",
        last_name="User",
        is_active=True,
    )
    session.add(user)
    await session.flush()

    # Create test podcast
    podcast = Podcast(
        title="Integration Test Podcast",
        user_id=user.user_id,
        target_duration_minutes=15,
        status="active",
    )
    session.add(podcast)
    await session.flush()

    # Create user-podcast ownership
    user_podcast = UserPodcast(user_id=user.user_id, podcast_id=podcast.podcast_id, role="owner")
    session.add(user_podcast)
    await session.flush()

    # Create scheduled task
    scheduler = TaskScheduler(session)
    schedule_id = await scheduler.create_scheduled_task(
        task_type="episode_generation",
        payload_template={"podcast_id": podcast.podcast_id},
        cron_expression="0 9 * * *",
    )

    # Set next_run to past
    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    schedule = result.scalar_one()
    schedule.next_run = datetime.now(UTC) - timedelta(minutes=5)
    await session.commit()

    # Process due schedules with execution service
    current_time = datetime.now(UTC)
    count = await scheduler.process_due_schedules(
        current_time=current_time, use_execution_service=True
    )

    # Verify processed
    assert count == 1

    # Verify run history created
    history_result = await session.execute(
        select(ScheduleRunHistory).where(ScheduleRunHistory.schedule_id == schedule_id)
    )
    run_history = history_result.scalar_one()
    assert run_history is not None

    # Verify task enqueued
    task_result = await session.execute(
        select(TaskQueue).where(TaskQueue.task_type == "episode_generation")
    )
    task = task_result.scalar_one()
    assert task.payload["podcast_id"] == podcast.podcast_id


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_process_due_schedules_expands_schedule_id_placeholder(session: AsyncSession) -> None:
    """
    Test {schedule_id} placeholder is expanded in payload.

    This is a regression test for the bug where {schedule_id} was not
    replaced with the actual schedule ID, causing scheduled_episode_creation
    tasks to fail.

    Acceptance Criteria:
    - {schedule_id} in payload_template is replaced with actual schedule_id
    - Task payload contains integer schedule_id as string
    - Other placeholders ({date}, {timestamp}) also work
    """
    from app.models.scheduled_task import ScheduledTask
    from app.services.task_scheduler import TaskScheduler

    # Create test user
    user = User(
        email="schedule_id_test@example.com",
        hashed_password="test",
        first_name="ScheduleId",
        last_name="User",
        is_active=True,
    )
    session.add(user)
    await session.flush()

    # Create test podcast
    podcast = Podcast(
        title="Schedule ID Test Podcast",
        user_id=user.user_id,
        target_duration_minutes=15,
        status="active",
    )
    session.add(podcast)
    await session.flush()

    # Create user-podcast ownership
    user_podcast = UserPodcast(user_id=user.user_id, podcast_id=podcast.podcast_id, role="owner")
    session.add(user_podcast)
    await session.flush()

    # Create scheduled task with {schedule_id} placeholder (mimics real scenario)
    scheduler = TaskScheduler(session)
    schedule_id = await scheduler.create_scheduled_task(
        task_type="scheduled_episode_creation",
        payload_template={
            "podcast_id": podcast.podcast_id,
            "schedule_id": "{schedule_id}",  # This should be expanded
            "trigger": "scheduled",
            "scheduled_date": "{date}",  # This should also be expanded
        },
        cron_expression="0 10 * * *",
    )

    # Set next_run to past to make it due
    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    schedule = result.scalar_one()
    schedule.next_run = datetime.now(UTC) - timedelta(minutes=5)
    await session.commit()

    # Process due schedules
    current_time = datetime.now(UTC)
    count = await scheduler.process_due_schedules(
        current_time=current_time, use_execution_service=True
    )

    # Verify processed
    assert count == 1

    # Verify task enqueued with expanded placeholders
    task_result = await session.execute(
        select(TaskQueue).where(TaskQueue.task_type == "scheduled_episode_creation")
    )
    task = task_result.scalar_one()

    # Key assertion: {schedule_id} was expanded to the actual schedule ID
    assert task.task_payload["schedule_id"] == str(schedule_id)
    assert task.task_payload["podcast_id"] == podcast.podcast_id
    assert task.task_payload["trigger"] == "scheduled"
    # {date} should be expanded to YYYY-MM-DD format
    assert len(task.task_payload["scheduled_date"]) == 10
    assert "-" in task.task_payload["scheduled_date"]


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_execute_task_directly_expands_schedule_id(session: AsyncSession) -> None:
    """
    Test execute_task method also expands {schedule_id} placeholder.

    This tests the _execute_task method used by APScheduler callback.

    Acceptance Criteria:
    - {schedule_id} is expanded when executing via _execute_task
    - Task payload contains correct schedule_id value
    """
    from app.models.scheduled_task import ScheduledTask
    from app.services.task_scheduler import TaskScheduler

    # Create test user
    user = User(
        email="direct_exec_test@example.com",
        hashed_password="test",
        first_name="DirectExec",
        last_name="User",
        is_active=True,
    )
    session.add(user)
    await session.flush()

    # Create test podcast
    podcast = Podcast(
        title="Direct Exec Test Podcast",
        user_id=user.user_id,
        target_duration_minutes=15,
        status="active",
    )
    session.add(podcast)
    await session.flush()

    # Create scheduled task with {schedule_id} placeholder
    scheduler = TaskScheduler(session)
    schedule_id = await scheduler.create_scheduled_task(
        task_type="rss_fetch",
        payload_template={
            "source_id": 123,
            "schedule_id": "{schedule_id}",
        },
        cron_expression="0 * * * *",
    )

    # Execute task directly
    await scheduler._execute_scheduled_task(schedule_id)

    # Verify task enqueued with expanded schedule_id
    task_result = await session.execute(select(TaskQueue).where(TaskQueue.task_type == "rss_fetch"))
    task = task_result.scalar_one()

    # Key assertion: {schedule_id} was expanded
    assert task.task_payload["schedule_id"] == str(schedule_id)
    assert task.task_payload["source_id"] == 123


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_execute_schedule_without_podcast_id_system_task(session: AsyncSession) -> None:
    """
    Test executing a system schedule without podcast_id in payload.

    This is a regression test for the bug where system tasks like rss_fetch_all
    caused foreign key violations because podcast_id=0 was used instead of NULL.

    Acceptance Criteria:
    - System tasks (without podcast_id) execute successfully
    - Run history created with NULL podcast_id (not 0)
    - Task enqueued successfully
    - No foreign key constraint violations
    """
    from app.services.schedule_execution_service import ScheduleExecutionService
    from app.services.task_scheduler import TaskScheduler

    # Create scheduled task WITHOUT podcast_id (like rss_fetch_all)
    scheduler = TaskScheduler(session)
    schedule_id = await scheduler.create_scheduled_task(
        task_type="rss_fetch_all",
        payload_template={},  # Empty payload - no podcast_id
        cron_expression="0 */6 * * *",
        description="Fetch all RSS feeds",
    )

    # Get the schedule
    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    schedule = result.scalar_one()

    # Execute schedule with empty payload
    execution_service = ScheduleExecutionService(session)
    current_time = datetime.now(UTC)
    payload = {}  # No podcast_id

    result = await execution_service.execute_schedule(
        schedule=schedule, payload=payload, current_time=current_time
    )

    # Verify success
    assert result["status"] == "success"
    assert "task_id" in result
    assert "run_id" in result

    # Verify run history created with NULL podcast_id (not 0)
    history_result = await session.execute(
        select(ScheduleRunHistory).where(ScheduleRunHistory.schedule_id == schedule_id)
    )
    run_history = history_result.scalar_one()
    assert run_history.run_status == ScheduleRunHistory.STATUS_SUCCESS
    assert run_history.podcast_id is None  # Must be NULL, not 0

    # Verify task enqueued
    task_result = await session.execute(
        select(TaskQueue).where(TaskQueue.task_type == "rss_fetch_all")
    )
    task = task_result.scalar_one()
    assert task is not None


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_process_due_schedules_with_system_task(session: AsyncSession) -> None:
    """
    Test process_due_schedules handles system tasks without podcast_id.

    This tests the full flow through TaskScheduler.process_due_schedules
    with a system task that has no podcast_id in its payload.

    Acceptance Criteria:
    - System tasks are processed successfully
    - Run history created with NULL podcast_id
    - No database errors or foreign key violations
    """
    from app.services.task_scheduler import TaskScheduler

    # Create system scheduled task
    scheduler = TaskScheduler(session)
    schedule_id = await scheduler.create_scheduled_task(
        task_type="cleanup_old_articles",
        payload_template={"retention_days": 30},  # No podcast_id
        cron_expression="0 3 * * *",
        description="Cleanup old articles",
    )

    # Set next_run to past to make it due
    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    schedule = result.scalar_one()
    schedule.next_run = datetime.now(UTC) - timedelta(minutes=5)
    await session.commit()

    # Process due schedules
    current_time = datetime.now(UTC)
    count = await scheduler.process_due_schedules(
        current_time=current_time, use_execution_service=True
    )

    # Verify processed
    assert count == 1

    # Verify run history created with NULL podcast_id
    history_result = await session.execute(
        select(ScheduleRunHistory).where(ScheduleRunHistory.schedule_id == schedule_id)
    )
    run_history = history_result.scalar_one()
    assert run_history is not None
    assert run_history.podcast_id is None  # Critical: must be NULL, not 0

    # Verify task enqueued
    task_result = await session.execute(
        select(TaskQueue).where(TaskQueue.task_type == "cleanup_old_articles")
    )
    task = task_result.scalar_one()
    assert task.payload["retention_days"] == 30
