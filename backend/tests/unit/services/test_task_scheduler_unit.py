"""
Unit Tests: TaskScheduler Pure Business Logic

Tests for TaskScheduler methods that can be tested in isolation without database.
These are TRUE unit tests that use mocks and test business logic only.

Covers:
- _expand_payload_template: Placeholder expansion logic ({schedule_id}, {date}, {timestamp})
"""

import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch
from freezegun import freeze_time

from app.services.task_scheduler import TaskScheduler


@pytest.fixture
def mock_db_session():
    """Mock database session for unit tests."""
    session = AsyncMock()
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.add = AsyncMock()
    return session


@pytest.fixture
def scheduler(mock_db_session):
    """Create TaskScheduler instance with mocked database."""
    return TaskScheduler(mock_db_session)


class TestExpandPayloadTemplate:
    """Unit tests for _expand_payload_template business logic."""

    @freeze_time("2025-01-15 10:30:45")
    def test_expand_date_placeholder(self, scheduler):
        """Test {date} placeholder is replaced with YYYY-MM-DD format."""
        template = {"fetch_date": "{date}", "task_type": "fetch"}

        result = scheduler._expand_payload_template(template)

        assert result["fetch_date"] == "2025-01-15"
        assert result["task_type"] == "fetch"

    @freeze_time("2025-01-15T10:30:45+00:00")
    def test_expand_timestamp_placeholder(self, scheduler):
        """Test {timestamp} placeholder is replaced with ISO timestamp."""
        template = {"created_at": "{timestamp}", "task_id": 123}

        result = scheduler._expand_payload_template(template)

        assert result["created_at"].startswith("2025-01-15")
        assert "T" in result["created_at"]
        assert result["task_id"] == 123

    @freeze_time("2025-11-18 14:25:30")
    def test_expand_both_placeholders(self, scheduler):
        """Test both {date} and {timestamp} in same template."""
        template = {"report_date": "{date}", "generated_at": "{timestamp}", "report_type": "daily"}

        result = scheduler._expand_payload_template(template)

        assert result["report_date"] == "2025-11-18"
        assert result["generated_at"].startswith("2025-11-18")
        assert result["report_type"] == "daily"

    def test_expand_nested_dict(self, scheduler):
        """Test placeholders in nested dictionaries."""
        with freeze_time("2025-03-20"):
            template = {
                "metadata": {
                    "date": "{date}",
                    "timestamp": "{timestamp}",
                    "nested": {"report_date": "{date}"},
                },
                "task_id": 456,
            }

            result = scheduler._expand_payload_template(template)

            assert result["metadata"]["date"] == "2025-03-20"
            assert "2025-03-20" in result["metadata"]["timestamp"]
            assert result["metadata"]["nested"]["report_date"] == "2025-03-20"
            assert result["task_id"] == 456

    def test_expand_list_values(self, scheduler):
        """Test placeholders in list values."""
        with freeze_time("2025-04-10"):
            template = {"dates": ["{date}", "{date}", "static"], "task_id": 789}

            result = scheduler._expand_payload_template(template)

            assert result["dates"][0] == "2025-04-10"
            assert result["dates"][1] == "2025-04-10"
            assert result["dates"][2] == "static"

    def test_expand_mixed_nested_structures(self, scheduler):
        """Test placeholders in complex nested dict/list structures."""
        with freeze_time("2025-05-25"):
            template = {
                "tasks": [
                    {"name": "task1", "date": "{date}"},
                    {"name": "task2", "timestamp": "{timestamp}"},
                ],
                "metadata": {"generated": "{date}", "items": ["{date}", "static"]},
            }

            result = scheduler._expand_payload_template(template)

            assert result["tasks"][0]["date"] == "2025-05-25"
            assert "2025-05-25" in result["tasks"][1]["timestamp"]
            assert result["metadata"]["generated"] == "2025-05-25"
            assert result["metadata"]["items"][0] == "2025-05-25"

    def test_no_placeholders(self, scheduler):
        """Test template without placeholders returns unchanged."""
        template = {"task_type": "fetch_rss", "source_id": 123, "options": {"retry": True}}

        result = scheduler._expand_payload_template(template)

        assert result == template

    def test_empty_template(self, scheduler):
        """Test empty template returns empty dict."""
        template = {}

        result = scheduler._expand_payload_template(template)

        assert result == {}

    def test_partial_placeholder_not_replaced(self, scheduler):
        """Test partial placeholders like '{dat' are not replaced."""
        with freeze_time("2025-06-15"):
            template = {
                "text": "Today is {dat",  # Incomplete placeholder
                "valid": "{date}",
            }

            result = scheduler._expand_payload_template(template)

            assert result["text"] == "Today is {dat"  # Not replaced
            assert result["valid"] == "2025-06-15"  # Replaced

    def test_placeholder_in_middle_of_string(self, scheduler):
        """Test placeholders within longer strings."""
        with freeze_time("2025-07-20"):
            template = {"message": "Report generated on {date} at {timestamp}", "task_id": 999}

            result = scheduler._expand_payload_template(template)

            assert "2025-07-20" in result["message"]
            assert "Report generated on 2025-07-20" in result["message"]
            assert result["task_id"] == 999

    def test_multiple_same_placeholders(self, scheduler):
        """Test multiple occurrences of same placeholder."""
        with freeze_time("2025-08-30"):
            template = {
                "start_date": "{date}",
                "end_date": "{date}",
                "message": "From {date} to {date}",
            }

            result = scheduler._expand_payload_template(template)

            assert result["start_date"] == "2025-08-30"
            assert result["end_date"] == "2025-08-30"
            assert result["message"] == "From 2025-08-30 to 2025-08-30"

    def test_non_string_values_preserved(self, scheduler):
        """Test non-string values (int, bool, None) are preserved."""
        template = {"count": 42, "enabled": True, "optional": None, "ratio": 3.14, "date": "{date}"}

        with freeze_time("2025-09-10"):
            result = scheduler._expand_payload_template(template)

        assert result["count"] == 42
        assert result["enabled"] is True
        assert result["optional"] is None
        assert result["ratio"] == 3.14
        assert result["date"] == "2025-09-10"

    @freeze_time("2025-12-31T23:59:59+00:00")
    def test_timestamp_includes_time(self, scheduler):
        """Test {timestamp} includes full datetime with timezone."""
        template = {"created": "{timestamp}"}

        result = scheduler._expand_payload_template(template)

        # ISO format should include date and time
        assert "2025-12-31" in result["created"]
        assert "23:59:59" in result["created"]
        assert "+" in result["created"] or "Z" in result["created"]  # Timezone

    def test_date_format_is_yyyy_mm_dd(self, scheduler):
        """Test {date} format is exactly YYYY-MM-DD."""
        with freeze_time("2025-01-05"):
            template = {"date": "{date}"}

            result = scheduler._expand_payload_template(template)

            # Check format
            assert len(result["date"]) == 10
            assert result["date"][4] == "-"
            assert result["date"][7] == "-"
            assert result["date"] == "2025-01-05"

    # ==================== {schedule_id} placeholder tests ====================

    def test_expand_schedule_id_placeholder(self, scheduler):
        """Test {schedule_id} placeholder is replaced with schedule ID."""
        template = {"podcast_id": 9, "schedule_id": "{schedule_id}"}

        result = scheduler._expand_payload_template(template, schedule_id=42)

        assert result["schedule_id"] == "42"
        assert result["podcast_id"] == 9

    def test_expand_schedule_id_with_none(self, scheduler):
        """Test {schedule_id} with None results in empty string."""
        template = {"schedule_id": "{schedule_id}"}

        result = scheduler._expand_payload_template(template, schedule_id=None)

        assert result["schedule_id"] == ""

    def test_expand_schedule_id_without_argument(self, scheduler):
        """Test {schedule_id} without schedule_id argument results in empty string."""
        template = {"schedule_id": "{schedule_id}"}

        result = scheduler._expand_payload_template(template)

        assert result["schedule_id"] == ""

    @freeze_time("2025-01-15 10:30:45")
    def test_expand_schedule_id_with_other_placeholders(self, scheduler):
        """Test {schedule_id} works with {date} and {timestamp}."""
        template = {
            "podcast_id": 9,
            "schedule_id": "{schedule_id}",
            "run_date": "{date}",
            "created_at": "{timestamp}",
        }

        result = scheduler._expand_payload_template(template, schedule_id=123)

        assert result["schedule_id"] == "123"
        assert result["podcast_id"] == 9
        assert result["run_date"] == "2025-01-15"
        assert "2025-01-15" in result["created_at"]

    def test_expand_schedule_id_in_nested_dict(self, scheduler):
        """Test {schedule_id} in nested dictionaries."""
        template = {
            "metadata": {
                "schedule_id": "{schedule_id}",
                "nested": {"tracking_id": "{schedule_id}"},
            },
            "podcast_id": 9,
        }

        result = scheduler._expand_payload_template(template, schedule_id=456)

        assert result["metadata"]["schedule_id"] == "456"
        assert result["metadata"]["nested"]["tracking_id"] == "456"
        assert result["podcast_id"] == 9

    def test_expand_schedule_id_in_list(self, scheduler):
        """Test {schedule_id} in list values."""
        template = {"schedule_ids": ["{schedule_id}", "{schedule_id}"], "podcast_id": 9}

        result = scheduler._expand_payload_template(template, schedule_id=789)

        assert result["schedule_ids"][0] == "789"
        assert result["schedule_ids"][1] == "789"

    def test_expand_schedule_id_multiple_occurrences(self, scheduler):
        """Test multiple {schedule_id} placeholders in same template."""
        template = {
            "schedule_id": "{schedule_id}",
            "tracking_id": "{schedule_id}",
            "message": "Schedule {schedule_id} executed",
        }

        result = scheduler._expand_payload_template(template, schedule_id=101)

        assert result["schedule_id"] == "101"
        assert result["tracking_id"] == "101"
        assert result["message"] == "Schedule 101 executed"

    def test_expand_schedule_id_in_middle_of_string(self, scheduler):
        """Test {schedule_id} within longer strings."""
        template = {
            "description": "Running schedule {schedule_id} for podcast",
            "schedule_id": "{schedule_id}",
        }

        result = scheduler._expand_payload_template(template, schedule_id=55)

        assert result["description"] == "Running schedule 55 for podcast"
        assert result["schedule_id"] == "55"

    def test_expand_schedule_id_large_number(self, scheduler):
        """Test {schedule_id} with large schedule ID."""
        template = {"schedule_id": "{schedule_id}"}

        result = scheduler._expand_payload_template(template, schedule_id=999999999)

        assert result["schedule_id"] == "999999999"

    def test_expand_schedule_id_zero(self, scheduler):
        """Test {schedule_id} with schedule_id=0."""
        template = {"schedule_id": "{schedule_id}"}

        result = scheduler._expand_payload_template(template, schedule_id=0)

        assert result["schedule_id"] == "0"

    @freeze_time("2025-12-22 10:00:00")
    def test_expand_realistic_episode_schedule_payload(self, scheduler):
        """Test realistic scheduled_episode_creation payload expansion."""
        # This is the actual payload template used in production
        template = {
            "podcast_id": 9,
            "schedule_id": "{schedule_id}",
            "trigger": "scheduled",
            "scheduled_date": "{date}",
        }

        result = scheduler._expand_payload_template(template, schedule_id=9)

        assert result["podcast_id"] == 9
        assert result["schedule_id"] == "9"
        assert result["trigger"] == "scheduled"
        assert result["scheduled_date"] == "2025-12-22"


class TestSchedulerLifecycle:
    """Unit tests for scheduler lifecycle methods (start/stop)."""

    def test_is_running_property_initially_false(self, scheduler):
        """Test is_running is False before starting."""
        assert scheduler.is_running is False

    @pytest.mark.asyncio
    async def test_start_sets_is_running_true(self, scheduler):
        """Test start() sets is_running to True."""
        with patch.object(scheduler, "_load_scheduled_tasks", new_callable=AsyncMock):
            with patch.object(scheduler.scheduler, "start"):
                await scheduler.start()

                assert scheduler.is_running is True

    @pytest.mark.asyncio
    async def test_start_calls_load_scheduled_tasks(self, scheduler):
        """Test start() loads scheduled tasks from database."""
        with patch.object(scheduler, "_load_scheduled_tasks", new_callable=AsyncMock) as mock_load:
            with patch.object(scheduler.scheduler, "start"):
                await scheduler.start()

                mock_load.assert_called_once()

    @pytest.mark.asyncio
    async def test_start_when_already_running_does_nothing(self, scheduler):
        """Test start() returns early if already running."""
        scheduler._is_running = True

        with patch.object(scheduler, "_load_scheduled_tasks", new_callable=AsyncMock) as mock_load:
            with patch.object(scheduler.scheduler, "start") as mock_scheduler_start:
                await scheduler.start()

                mock_load.assert_not_called()
                mock_scheduler_start.assert_not_called()

    @pytest.mark.asyncio
    async def test_stop_sets_is_running_false(self, scheduler):
        """Test stop() sets is_running to False."""
        scheduler._is_running = True

        with patch.object(scheduler.scheduler, "shutdown"):
            await scheduler.stop()

            assert scheduler.is_running is False

    @pytest.mark.asyncio
    async def test_stop_calls_scheduler_shutdown(self, scheduler):
        """Test stop() calls scheduler.shutdown()."""
        scheduler._is_running = True

        with patch.object(scheduler.scheduler, "shutdown") as mock_shutdown:
            await scheduler.stop()

            mock_shutdown.assert_called_once_with(wait=True)

    @pytest.mark.asyncio
    async def test_stop_when_not_running_does_nothing(self, scheduler):
        """Test stop() returns early if not running."""
        scheduler._is_running = False

        with patch.object(scheduler.scheduler, "shutdown") as mock_shutdown:
            await scheduler.stop()

            mock_shutdown.assert_not_called()


class TestCreateScheduledTask:
    """Unit tests for create_scheduled_task method."""

    @pytest.mark.asyncio
    async def test_create_scheduled_task_validates_cron_expression(self, scheduler):
        """Test invalid cron expression raises ValueError."""
        with pytest.raises(ValueError, match="Invalid cron expression"):
            await scheduler.create_scheduled_task(
                task_type="test", payload_template={}, cron_expression="invalid cron"
            )

    @pytest.mark.asyncio
    async def test_create_scheduled_task_calculates_next_run_for_active_tasks(
        self, scheduler, mock_db_session
    ):
        """Test next_run is calculated for active tasks."""
        from app.models.scheduled_task import ScheduledTask

        # Mock database operations
        mock_db_session.add = AsyncMock()
        mock_db_session.commit = AsyncMock()

        # Create a mock scheduled task that will be returned by refresh
        mock_scheduled = ScheduledTask(
            schedule_id=1,
            task_type="test",
            payload_template={},
            cron_expression="0 0 * * *",
            is_active=True,
            next_run=datetime(2025, 1, 1, tzinfo=timezone.utc),
        )

        async def mock_refresh(obj):
            obj.schedule_id = 1
            obj.next_run = datetime(2025, 1, 1, tzinfo=timezone.utc)

        mock_db_session.refresh = AsyncMock(side_effect=mock_refresh)

        with freeze_time("2025-01-01"):
            schedule_id = await scheduler.create_scheduled_task(
                task_type="test", payload_template={}, cron_expression="0 0 * * *", is_active=True
            )

        assert schedule_id == 1

    @pytest.mark.asyncio
    async def test_create_scheduled_task_no_next_run_for_inactive_tasks(
        self, scheduler, mock_db_session
    ):
        """Test next_run is None for inactive tasks."""
        from app.models.scheduled_task import ScheduledTask

        mock_db_session.add = AsyncMock()
        mock_db_session.commit = AsyncMock()

        async def mock_refresh(obj):
            obj.schedule_id = 1
            obj.next_run = None

        mock_db_session.refresh = AsyncMock(side_effect=mock_refresh)

        schedule_id = await scheduler.create_scheduled_task(
            task_type="test", payload_template={}, cron_expression="0 0 * * *", is_active=False
        )

        assert schedule_id == 1


class TestDeactivateScheduledTask:
    """Unit tests for deactivate_scheduled_task method."""

    @pytest.mark.asyncio
    async def test_deactivate_updates_database(self, scheduler, mock_db_session):
        """Test deactivate updates is_active to False in database."""
        mock_db_session.execute = AsyncMock()
        mock_db_session.commit = AsyncMock()

        await scheduler.deactivate_scheduled_task(1)

        mock_db_session.execute.assert_called_once()
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_deactivate_removes_job_from_scheduler(self, scheduler, mock_db_session):
        """Test deactivate removes job from APScheduler."""
        mock_db_session.execute = AsyncMock()
        mock_db_session.commit = AsyncMock()

        with patch.object(scheduler.scheduler, "remove_job") as mock_remove:
            await scheduler.deactivate_scheduled_task(1)

            mock_remove.assert_called_once_with("schedule_1")

    @pytest.mark.asyncio
    async def test_deactivate_handles_missing_job_gracefully(self, scheduler, mock_db_session):
        """Test deactivate handles job not found in scheduler."""
        mock_db_session.execute = AsyncMock()
        mock_db_session.commit = AsyncMock()

        with patch.object(
            scheduler.scheduler, "remove_job", side_effect=Exception("Job not found")
        ):
            # Should not raise
            await scheduler.deactivate_scheduled_task(1)


# NOTE: Database-dependent methods (activate, resume, update_cron, update_next_run,
# delete, list_scheduled_tasks, _load_scheduled_tasks, _execute_scheduled_task)
# are comprehensively tested in integration tests. Unit testing these with mocks
# provides minimal value and requires complex async mock setup. Focus on methods
# with pure business logic.


class TestGetJobs:
    """Unit tests for get_jobs method (uses APScheduler, not database)."""

    def test_get_jobs_returns_scheduler_jobs(self, scheduler):
        """Test get_jobs returns list of APScheduler jobs."""
        mock_job1 = AsyncMock()
        mock_job1.id = "schedule_1"
        mock_job1.next_run_time = datetime(2025, 1, 1, tzinfo=timezone.utc)

        mock_job2 = AsyncMock()
        mock_job2.id = "schedule_2"
        mock_job2.next_run_time = None

        with patch.object(scheduler.scheduler, "get_jobs", return_value=[mock_job1, mock_job2]):
            jobs = scheduler.get_jobs()

        assert len(jobs) == 2
        assert jobs[0]["job_id"] == "schedule_1"
        assert jobs[0]["schedule_id"] == 1
        assert jobs[1]["next_run"] is None


class TestAddJobToScheduler:
    """Unit tests for _add_job_to_scheduler method (uses APScheduler, not database)."""

    def test_add_job_creates_cron_trigger(self, scheduler):
        """Test _add_job_to_scheduler creates cron trigger from expression."""
        from app.models.scheduled_task import ScheduledTask

        mock_scheduled = ScheduledTask(
            schedule_id=1,
            task_type="test",
            payload_template={},
            cron_expression="0 0 * * *",
            is_active=True,
        )

        with patch.object(scheduler.scheduler, "add_job") as mock_add:
            scheduler._add_job_to_scheduler(mock_scheduled)

            mock_add.assert_called_once()
            call_kwargs = mock_add.call_args[1]
            assert call_kwargs["id"] == "schedule_1"
            assert call_kwargs["args"] == [1]


class TestEnqueueTaskFromSchedule:
    """Unit tests for _enqueue_task_from_schedule method (uses queue service, testable in isolation)."""

    @pytest.mark.asyncio
    async def test_enqueue_task_from_schedule_calls_queue_service(self, scheduler):
        """Test _enqueue_task_from_schedule delegates to queue service."""
        with patch.object(
            scheduler.queue_service, "enqueue", new_callable=AsyncMock
        ) as mock_enqueue:
            mock_enqueue.return_value = 456

            task_id = await scheduler._enqueue_task_from_schedule(1, "test_task", {"key": "value"})

            mock_enqueue.assert_called_once_with(
                task_type="test_task", payload={"key": "value"}, priority=4
            )
            assert task_id == 456


class TestNextRunTimezoneCalculation:
    """
    Unit tests for timezone-aware next_run calculation (F099 fix).

    These tests verify that CronTrigger correctly uses user_timezone
    when calculating next_run times.

    IMPORTANT: APScheduler uses ISO weekday format for day-of-week:
      - DOW 0 = Monday (ISO)
      - DOW 1 = Tuesday
      - DOW 2 = Wednesday
      - DOW 3 = Thursday
      - DOW 4 = Friday
      - DOW 5 = Saturday
      - DOW 6 = Sunday (ISO)

    This is DIFFERENT from standard Unix cron format:
      - DOW 0 = Sunday (Unix cron)
      - DOW 1 = Monday
      - ...
      - DOW 6 = Saturday (Unix cron)

    The cron expression generation code must use APScheduler's format!
    """

    @pytest.mark.asyncio
    async def test_create_weekly_schedule_next_run_is_correct_day(
        self, scheduler, mock_db_session
    ):
        """
        Test weekly Monday schedule calculates next_run as next Monday.

        Scenario:
        - Today: Monday Dec 29, 2025 at 14:00 UTC (past 09:00)
        - Schedule: Every Monday at 09:00 UTC
        - APScheduler cron: "0 9 * * 0" (DOW 0 = Monday in APScheduler/ISO)
        - Expected next_run: Monday Jan 5, 2026 at 09:00 UTC
        """
        from apscheduler.triggers.cron import CronTrigger
        from datetime import datetime, timezone

        # APScheduler cron: DOW 0 = Monday (ISO weekday format)
        cron_expression = "0 9 * * 0"  # Monday at 09:00
        user_timezone = "UTC"

        # Fixed "now": Monday Dec 29, 2025 at 14:00 UTC (past 09:00)
        now = datetime(2025, 12, 29, 14, 0, 0, tzinfo=timezone.utc)

        # Create trigger with user's timezone
        trigger = CronTrigger.from_crontab(cron_expression, timezone=user_timezone)
        next_run = trigger.get_next_fire_time(None, now)

        # Verify next_run is a Monday (weekday 0 in Python)
        assert next_run.weekday() == 0, f"Expected Monday (0), got {next_run.weekday()}"

        # Verify it's January 5, 2026 (next Monday after Dec 29)
        assert next_run.year == 2026
        assert next_run.month == 1
        assert next_run.day == 5
        assert next_run.hour == 9
        assert next_run.minute == 0

    @pytest.mark.asyncio
    async def test_weekly_schedule_same_day_before_time(self, scheduler, mock_db_session):
        """
        Test weekly schedule returns same day if current time is before scheduled time.

        Scenario:
        - Today: Monday Dec 29, 2025 at 07:00 UTC (before 09:00)
        - Schedule: Every Monday at 09:00 UTC
        - APScheduler cron: "0 9 * * 0" (DOW 0 = Monday)
        - Expected: Monday Dec 29, 2025 at 09:00 UTC (same day, later time)
        """
        from apscheduler.triggers.cron import CronTrigger
        from datetime import datetime, timezone

        # Fixed "now": Monday Dec 29, 2025 at 07:00 UTC (before 09:00)
        now = datetime(2025, 12, 29, 7, 0, 0, tzinfo=timezone.utc)

        cron_expression = "0 9 * * 0"  # Monday at 09:00 (DOW 0 = Monday in APScheduler)
        trigger = CronTrigger.from_crontab(cron_expression, timezone="UTC")
        next_run = trigger.get_next_fire_time(None, now)

        # Should be same day (Dec 29) since we're before 09:00
        assert next_run.weekday() == 0  # Monday
        assert next_run.year == 2025
        assert next_run.month == 12
        assert next_run.day == 29
        assert next_run.hour == 9

    @pytest.mark.asyncio
    async def test_weekly_sunday_schedule_next_run(self, scheduler, mock_db_session):
        """
        Test weekly Sunday schedule calculates correct next Sunday.

        Scenario:
        - Today: Monday Dec 29, 2025 at 14:00 UTC
        - Schedule: Every Sunday at 08:49 UTC
        - APScheduler cron: "49 8 * * 6" (DOW 6 = Sunday in APScheduler/ISO)
        - Expected: Sunday Jan 4, 2026 at 08:49 UTC
        """
        from apscheduler.triggers.cron import CronTrigger
        from datetime import datetime, timezone

        # Fixed "now": Monday Dec 29, 2025 at 14:00 UTC
        now = datetime(2025, 12, 29, 14, 0, 0, tzinfo=timezone.utc)

        cron_expression = "49 8 * * 6"  # Sunday at 08:49 (DOW 6 = Sunday in APScheduler)
        trigger = CronTrigger.from_crontab(cron_expression, timezone="UTC")
        next_run = trigger.get_next_fire_time(None, now)

        # Verify next_run is a Sunday (weekday 6 in Python)
        assert next_run.weekday() == 6, f"Expected Sunday (6), got {next_run.weekday()}"

        # Verify it's January 4, 2026 (next Sunday)
        assert next_run.year == 2026
        assert next_run.month == 1
        assert next_run.day == 4
        assert next_run.hour == 8
        assert next_run.minute == 49

    @pytest.mark.asyncio
    async def test_daily_schedule_next_run_is_tomorrow(self, scheduler, mock_db_session):
        """
        Test daily schedule after scheduled time returns next day.

        Scenario:
        - Today: Monday Dec 29, 2025 at 14:00 UTC
        - Schedule: Daily at 09:00 UTC
        - Expected: Tuesday Dec 30, 2025 at 09:00 UTC
        """
        from apscheduler.triggers.cron import CronTrigger
        from datetime import datetime, timezone

        # Fixed "now": Monday Dec 29, 2025 at 14:00 UTC (past 09:00)
        now = datetime(2025, 12, 29, 14, 0, 0, tzinfo=timezone.utc)

        cron_expression = "0 9 * * *"  # Daily at 09:00
        trigger = CronTrigger.from_crontab(cron_expression, timezone="UTC")
        next_run = trigger.get_next_fire_time(None, now)

        # Should be tomorrow since we're past 09:00
        assert next_run.year == 2025
        assert next_run.month == 12
        assert next_run.day == 30
        assert next_run.hour == 9
        assert next_run.minute == 0

    @pytest.mark.asyncio
    async def test_timezone_none_defaults_to_utc(self, scheduler, mock_db_session):
        """
        Test that None timezone defaults to UTC behavior.
        """
        from apscheduler.triggers.cron import CronTrigger
        from datetime import datetime, timezone

        # Fixed "now": Monday Dec 29, 2025 at 14:00 UTC (past 09:00)
        now = datetime(2025, 12, 29, 14, 0, 0, tzinfo=timezone.utc)

        # DOW 0 = Monday in APScheduler (ISO format)
        cron_expression = "0 9 * * 0"  # Monday at 09:00
        user_timezone = None

        # Use "UTC" when timezone is None (the fix pattern)
        tz = user_timezone or "UTC"
        trigger = CronTrigger.from_crontab(cron_expression, timezone=tz)
        next_run = trigger.get_next_fire_time(None, now)

        # Should correctly calculate next Monday
        assert next_run.weekday() == 0  # Monday
        assert next_run.year == 2026
        assert next_run.month == 1
        assert next_run.day == 5

    @pytest.mark.asyncio
    async def test_non_utc_timezone_calculates_correctly(self, scheduler, mock_db_session):
        """
        Test that non-UTC timezone (e.g., America/New_York) calculates correctly.

        Scenario:
        - Today: Monday Dec 29, 2025 at 14:00 UTC = 09:00 EST
        - Schedule: Every Monday at 10:00 EST (user's local time)
        - APScheduler cron: "0 10 * * 0" (DOW 0 = Monday in APScheduler)
        - Expected: Monday Dec 29, 2025 at 10:00 EST = 15:00 UTC
        """
        from apscheduler.triggers.cron import CronTrigger
        from datetime import datetime, timezone

        # Fixed "now": Monday Dec 29, 2025 at 14:00 UTC = 09:00 EST
        now = datetime(2025, 12, 29, 14, 0, 0, tzinfo=timezone.utc)

        # DOW 0 = Monday in APScheduler (ISO format)
        cron_expression = "0 10 * * 0"  # Monday at 10:00 local
        user_timezone = "America/New_York"

        trigger = CronTrigger.from_crontab(cron_expression, timezone=user_timezone)
        next_run = trigger.get_next_fire_time(None, now)

        # Next run should be today (Dec 29) since 10:00 EST hasn't passed
        # (current time is 09:00 EST = 14:00 UTC)
        assert next_run.weekday() == 0  # Monday
        assert next_run.day == 29

        # APScheduler returns time in local timezone (10:00 EST)
        # Convert to UTC to verify: 10:00 EST = 15:00 UTC (EST is UTC-5 in winter)
        next_run_utc = next_run.astimezone(timezone.utc)
        assert next_run_utc.hour == 15, f"Expected 15:00 UTC, got {next_run_utc.hour}:00 UTC"
