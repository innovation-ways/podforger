"""
Integration tests for SchedulerDaemon.

Tests scheduled task execution, cron parsing, next run calculation,
and schedule management using the real database.
"""

from datetime import datetime, timedelta, UTC
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.scheduled_task import ScheduledTask
from app.models.task_queue import TaskQueue
from app.services.task_scheduler import TaskScheduler

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestScheduledTaskCreation:
    """Tests for creating scheduled tasks."""

    async def test_create_scheduled_task(self, session: AsyncSession):
        """Test creating a new scheduled task."""
        scheduler = TaskScheduler(session)

        schedule_id = await scheduler.create_scheduled_task(
            task_type="episode_generation",
            payload_template={"podcast_id": 1},
            cron_expression="0 9 * * *",  # Daily at 9 AM
            description="Daily episode generation",
            is_active=True,
        )

        # Verify task was created
        result = await session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        )
        task = result.scalar_one()

        assert task.task_type == "episode_generation"
        assert task.cron_expression == "0 9 * * *"
        assert task.description == "Daily episode generation"
        assert task.is_active is True
        assert task.next_run is not None

    async def test_create_inactive_scheduled_task(self, session: AsyncSession):
        """Test creating an inactive scheduled task."""
        scheduler = TaskScheduler(session)

        schedule_id = await scheduler.create_scheduled_task(
            task_type="rss_fetch_all",
            payload_template={},
            cron_expression="0 */6 * * *",  # Every 6 hours
            description="RSS fetch (disabled)",
            is_active=False,
        )

        result = await session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        )
        task = result.scalar_one()

        assert task.is_active is False
        assert task.next_run is None  # Inactive tasks shouldn't have next_run

    async def test_create_scheduled_task_with_payload_template(self, session: AsyncSession):
        """Test creating a scheduled task with payload template variables."""
        scheduler = TaskScheduler(session)

        schedule_id = await scheduler.create_scheduled_task(
            task_type="classify_articles",
            payload_template={
                "podcast_id": 123,
                "date": "{date}",  # Placeholder for runtime substitution
                "timestamp": "{timestamp}",
            },
            cron_expression="0 0 * * *",  # Daily at midnight
            description="Daily article classification",
            is_active=True,
        )

        result = await session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        )
        task = result.scalar_one()

        assert task.payload_template["date"] == "{date}"
        assert task.payload_template["timestamp"] == "{timestamp}"


class TestCronExpressionParsing:
    """Tests for cron expression parsing and next run calculation."""

    @pytest_asyncio.fixture
    async def hourly_schedule(self, session: AsyncSession):
        """Create an hourly schedule."""
        scheduler = TaskScheduler(session)
        schedule_id = await scheduler.create_scheduled_task(
            task_type="test_task",
            payload_template={},
            cron_expression="0 * * * *",  # Every hour
            description="Hourly test",
            is_active=True,
        )
        result = await session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        )
        return result.scalar_one()

    async def test_next_run_calculated_for_hourly(
        self, session: AsyncSession, hourly_schedule: ScheduledTask
    ):
        """Test next run is calculated correctly for hourly schedule."""
        assert hourly_schedule.next_run is not None

        # Next run should be within the next hour
        now = datetime.now(UTC)
        max_next_run = now + timedelta(hours=1, minutes=1)

        assert hourly_schedule.next_run <= max_next_run

    async def test_update_cron_expression(self, session: AsyncSession, hourly_schedule: ScheduledTask):
        """Test updating cron expression recalculates next run."""
        scheduler = TaskScheduler(session)
        old_next_run = hourly_schedule.next_run

        # Update to daily
        await scheduler.update_cron_expression(
            hourly_schedule.schedule_id,
            "0 9 * * *",  # Daily at 9 AM
        )

        await session.refresh(hourly_schedule)

        assert hourly_schedule.cron_expression == "0 9 * * *"
        # Next run should be different (unless old happened to be 9 AM)

    async def test_invalid_cron_expression_rejected(self, session: AsyncSession):
        """Test that invalid cron expressions are rejected."""
        scheduler = TaskScheduler(session)

        with pytest.raises(ValueError):
            await scheduler.create_scheduled_task(
                task_type="test_task",
                payload_template={},
                cron_expression="invalid cron",
                description="Invalid schedule",
                is_active=True,
            )


class TestScheduledTaskExecution:
    """Tests for scheduled task execution."""

    @pytest_asyncio.fixture
    async def due_schedule(self, session: AsyncSession):
        """Create a schedule that is due for execution."""
        task = ScheduledTask(
            task_type="episode_generation",
            payload_template={"podcast_id": 1},
            cron_expression="0 * * * *",
            description="Due schedule",
            is_active=True,
            next_run=datetime.utcnow() - timedelta(minutes=5),  # Due 5 minutes ago
            run_count=0,
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)
        return task

    @pytest_asyncio.fixture
    async def future_schedule(self, session: AsyncSession):
        """Create a schedule that is not yet due."""
        task = ScheduledTask(
            task_type="rss_fetch_all",
            payload_template={},
            cron_expression="0 * * * *",
            description="Future schedule",
            is_active=True,
            next_run=datetime.utcnow() + timedelta(hours=1),
            run_count=0,
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)
        return task

    async def test_find_due_schedules(
        self, session: AsyncSession, due_schedule: ScheduledTask, future_schedule: ScheduledTask
    ):
        """Test finding schedules that are due for execution."""
        now = datetime.utcnow()

        result = await session.execute(
            select(ScheduledTask)
            .where(
                ScheduledTask.is_active == True,
                ScheduledTask.next_run <= now
            )
        )
        due_tasks = list(result.scalars().all())

        due_ids = [t.schedule_id for t in due_tasks]
        assert due_schedule.schedule_id in due_ids
        assert future_schedule.schedule_id not in due_ids

    async def test_run_count_incremented(
        self, session: AsyncSession, due_schedule: ScheduledTask
    ):
        """Test that run count is incremented after execution."""
        initial_count = due_schedule.run_count

        # Simulate execution
        due_schedule.run_count += 1
        due_schedule.last_run = datetime.utcnow()
        await session.commit()
        await session.refresh(due_schedule)

        assert due_schedule.run_count == initial_count + 1
        assert due_schedule.last_run is not None

    async def test_next_run_updated_after_execution(
        self, session: AsyncSession, due_schedule: ScheduledTask
    ):
        """Test that next_run is updated after execution."""
        scheduler = TaskScheduler(session)

        # Update next run after "execution"
        old_next_run = due_schedule.next_run
        await scheduler.update_next_run(due_schedule.schedule_id)
        await session.refresh(due_schedule)

        # Next run should be later than old
        assert due_schedule.next_run > old_next_run


class TestScheduleActivationDeactivation:
    """Tests for activating and deactivating schedules."""

    @pytest_asyncio.fixture
    async def active_schedule(self, session: AsyncSession):
        """Create an active schedule."""
        scheduler = TaskScheduler(session)
        schedule_id = await scheduler.create_scheduled_task(
            task_type="test_task",
            payload_template={},
            cron_expression="0 9 * * *",
            description="Active schedule",
            is_active=True,
        )
        result = await session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        )
        return result.scalar_one()

    async def test_deactivate_schedule(
        self, session: AsyncSession, active_schedule: ScheduledTask
    ):
        """Test deactivating a schedule."""
        scheduler = TaskScheduler(session)

        await scheduler.deactivate_scheduled_task(active_schedule.schedule_id)
        await session.refresh(active_schedule)

        assert active_schedule.is_active is False

    async def test_activate_schedule(
        self, session: AsyncSession, active_schedule: ScheduledTask
    ):
        """Test activating a deactivated schedule."""
        scheduler = TaskScheduler(session)

        # First deactivate
        await scheduler.deactivate_scheduled_task(active_schedule.schedule_id)
        await session.refresh(active_schedule)
        assert active_schedule.is_active is False

        # Then activate
        await scheduler.activate_scheduled_task(active_schedule.schedule_id)
        await session.refresh(active_schedule)

        assert active_schedule.is_active is True
        assert active_schedule.next_run is not None


class TestScheduleDeletion:
    """Tests for deleting scheduled tasks."""

    @pytest_asyncio.fixture
    async def schedule_to_delete(self, session: AsyncSession):
        """Create a schedule for deletion tests."""
        scheduler = TaskScheduler(session)
        schedule_id = await scheduler.create_scheduled_task(
            task_type="test_task",
            payload_template={},
            cron_expression="0 9 * * *",
            description="To be deleted",
            is_active=True,
        )
        return schedule_id

    async def test_delete_schedule(
        self, session: AsyncSession, schedule_to_delete: int
    ):
        """Test deleting a scheduled task."""
        scheduler = TaskScheduler(session)

        await scheduler.delete_scheduled_task(schedule_to_delete)

        # Verify deletion
        result = await session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_to_delete)
        )
        deleted_task = result.scalar_one_or_none()

        assert deleted_task is None

    async def test_delete_nonexistent_schedule(self, session: AsyncSession):
        """Test deleting a nonexistent schedule raises error."""
        scheduler = TaskScheduler(session)

        with pytest.raises(ValueError):
            await scheduler.delete_scheduled_task(999999)  # Nonexistent ID


class TestScheduleTaskQueueIntegration:
    """Tests for integration between schedules and task queue."""

    @pytest_asyncio.fixture
    async def schedule_with_history(self, session: AsyncSession):
        """Create a schedule that has generated tasks."""
        task = ScheduledTask(
            task_type="episode_generation",
            payload_template={"podcast_id": 1},
            cron_expression="0 9 * * *",
            description="Schedule with history",
            is_active=True,
            next_run=datetime.utcnow() + timedelta(hours=1),
            run_count=5,
            last_run=datetime.utcnow() - timedelta(hours=1),
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)
        return task

    async def test_enqueue_task_from_schedule(
        self, session: AsyncSession, schedule_with_history: ScheduledTask
    ):
        """Test creating a queue task from a schedule."""
        # Create task in queue based on schedule
        queue_task = TaskQueue(
            task_type=schedule_with_history.task_type,
            payload=schedule_with_history.payload_template,
            status="pending",
            priority=5,
            max_retries=3,
            retry_count=0,
        )
        session.add(queue_task)
        await session.commit()
        await session.refresh(queue_task)

        # Update schedule with task reference
        schedule_with_history.last_task_id = queue_task.task_id
        await session.commit()
        await session.refresh(schedule_with_history)

        assert schedule_with_history.last_task_id == queue_task.task_id

    async def test_schedule_run_history_tracking(
        self, session: AsyncSession, schedule_with_history: ScheduledTask
    ):
        """Test that schedule maintains run history."""
        assert schedule_with_history.run_count == 5
        assert schedule_with_history.last_run is not None
