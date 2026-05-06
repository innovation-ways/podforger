"""
Integration tests for ScheduleRunHistoryService (DD-F060).

Tests schedule run history tracking, statistics, and cleanup.
"""

import pytest
from datetime import datetime, timezone, timedelta

from app.models.schedule_run_history import ScheduleRunHistory
from app.services.schedule_run_history_service import ScheduleRunHistoryService

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


@pytest.fixture
async def scheduled_task(session, test_podcast, factory):
    """Create a scheduled task for testing."""
    from app.models.scheduled_task import ScheduledTask

    task = ScheduledTask(
        task_type="episode_generation",
        payload_template={"podcast_id": test_podcast.podcast_id},
        cron_expression="0 8 * * *",
        is_active=True,
        user_timezone="UTC",
    )
    session.add(task)
    await session.commit()
    await session.refresh(task)
    return task


class TestStartAndCompleteRun:
    """Tests for starting and completing runs."""

    async def test_start_run(self, session, scheduled_task, test_podcast):
        """Test starting a new run."""
        service = ScheduleRunHistoryService(session)

        run = await service.start_run(
            schedule_id=scheduled_task.schedule_id, podcast_id=test_podcast.podcast_id
        )

        assert run.run_id is not None
        assert run.schedule_id == scheduled_task.schedule_id
        assert run.podcast_id == test_podcast.podcast_id
        assert run.run_status == "running"
        assert run.started_at is not None

    async def test_complete_run_success(self, session, scheduled_task, test_podcast, test_episode):
        """Test completing a run with success status."""
        service = ScheduleRunHistoryService(session)

        run = await service.start_run(
            schedule_id=scheduled_task.schedule_id, podcast_id=test_podcast.podcast_id
        )

        result = await service.complete_run(
            run=run, status=ScheduleRunHistory.STATUS_SUCCESS, episode_id=test_episode.episode_id
        )

        assert result["run_status"] == "success"
        assert result["episode_id"] == test_episode.episode_id
        assert result["duration_ms"] is not None

    async def test_complete_run_failed(self, session, scheduled_task, test_podcast):
        """Test completing a run with failed status."""
        service = ScheduleRunHistoryService(session)

        run = await service.start_run(
            schedule_id=scheduled_task.schedule_id, podcast_id=test_podcast.podcast_id
        )

        result = await service.complete_run(
            run=run, status=ScheduleRunHistory.STATUS_FAILED, error_message="Connection timeout"
        )

        assert result["run_status"] == "failed"
        assert result["error_message"] == "Connection timeout"

    async def test_complete_run_skipped_quota(self, session, scheduled_task, test_podcast):
        """Test completing a run with skipped_quota status."""
        service = ScheduleRunHistoryService(session)

        run = await service.start_run(
            schedule_id=scheduled_task.schedule_id, podcast_id=test_podcast.podcast_id
        )

        quota_info = {"required_minutes": 30, "available_minutes": 10}

        result = await service.complete_run(
            run=run, status=ScheduleRunHistory.STATUS_SKIPPED_QUOTA, quota_info=quota_info
        )

        assert result["run_status"] == "skipped_quota"
        assert result["quota_info"] == quota_info


class TestLogRun:
    """Tests for logging complete runs in one call."""

    async def test_log_run_success(self, session, scheduled_task, test_podcast, test_episode):
        """Test logging a complete successful run."""
        service = ScheduleRunHistoryService(session)

        started_at = datetime.now(timezone.utc) - timedelta(minutes=5)

        result = await service.log_run(
            schedule_id=scheduled_task.schedule_id,
            podcast_id=test_podcast.podcast_id,
            run_status=ScheduleRunHistory.STATUS_SUCCESS,
            started_at=started_at,
            duration_ms=300000,  # 5 minutes
            episode_id=test_episode.episode_id,
        )

        assert result["run_id"] is not None
        assert result["run_status"] == "success"
        assert result["episode_id"] == test_episode.episode_id
        assert result["duration_ms"] == 300000

    async def test_log_run_failed_with_error(self, session, scheduled_task, test_podcast):
        """Test logging a failed run with error message."""
        service = ScheduleRunHistoryService(session)

        result = await service.log_run(
            schedule_id=scheduled_task.schedule_id,
            podcast_id=test_podcast.podcast_id,
            run_status=ScheduleRunHistory.STATUS_FAILED,
            started_at=datetime.now(timezone.utc),
            error_message="API rate limit exceeded",
        )

        assert result["run_status"] == "failed"
        assert result["error_message"] == "API rate limit exceeded"


class TestGetHistoryBySchedule:
    """Tests for getting run history by schedule."""

    async def test_get_history_by_schedule_empty(self, session, scheduled_task):
        """Test getting history when empty."""
        service = ScheduleRunHistoryService(session)

        result = await service.get_history_by_schedule(schedule_id=scheduled_task.schedule_id)

        assert result == []

    async def test_get_history_by_schedule_with_data(self, session, scheduled_task, test_podcast):
        """Test getting history with data."""
        service = ScheduleRunHistoryService(session)

        # Create multiple runs
        for i in range(5):
            await service.log_run(
                schedule_id=scheduled_task.schedule_id,
                podcast_id=test_podcast.podcast_id,
                run_status=ScheduleRunHistory.STATUS_SUCCESS,
                started_at=datetime.now(timezone.utc),
            )

        result = await service.get_history_by_schedule(schedule_id=scheduled_task.schedule_id)

        assert len(result) == 5

    async def test_get_history_by_schedule_pagination(self, session, scheduled_task, test_podcast):
        """Test history pagination."""
        service = ScheduleRunHistoryService(session)

        # Create 10 runs
        for i in range(10):
            await service.log_run(
                schedule_id=scheduled_task.schedule_id,
                podcast_id=test_podcast.podcast_id,
                run_status=ScheduleRunHistory.STATUS_SUCCESS,
                started_at=datetime.now(timezone.utc),
            )

        # Get first page
        page1 = await service.get_history_by_schedule(
            schedule_id=scheduled_task.schedule_id, limit=3, offset=0
        )

        assert len(page1) == 3

        # Get second page
        page2 = await service.get_history_by_schedule(
            schedule_id=scheduled_task.schedule_id, limit=3, offset=3
        )

        assert len(page2) == 3

    async def test_get_history_by_schedule_filter_by_status(
        self, session, scheduled_task, test_podcast
    ):
        """Test filtering history by status."""
        service = ScheduleRunHistoryService(session)

        # Create runs with different statuses
        for status in ["success", "success", "failed", "skipped_quota"]:
            await service.log_run(
                schedule_id=scheduled_task.schedule_id,
                podcast_id=test_podcast.podcast_id,
                run_status=status,
                started_at=datetime.now(timezone.utc),
            )

        result = await service.get_history_by_schedule(
            schedule_id=scheduled_task.schedule_id, status_filter="success"
        )

        assert len(result) == 2
        for run in result:
            assert run["run_status"] == "success"


class TestCountHistoryBySchedule:
    """Tests for counting history by schedule."""

    async def test_count_history_by_schedule(self, session, scheduled_task, test_podcast):
        """Test counting history records."""
        service = ScheduleRunHistoryService(session)

        for i in range(5):
            await service.log_run(
                schedule_id=scheduled_task.schedule_id,
                podcast_id=test_podcast.podcast_id,
                run_status=ScheduleRunHistory.STATUS_SUCCESS,
                started_at=datetime.now(timezone.utc),
            )

        count = await service.count_history_by_schedule(schedule_id=scheduled_task.schedule_id)

        assert count == 5

    async def test_count_history_by_schedule_with_filter(
        self, session, scheduled_task, test_podcast
    ):
        """Test counting with status filter."""
        service = ScheduleRunHistoryService(session)

        for status in ["success", "success", "failed"]:
            await service.log_run(
                schedule_id=scheduled_task.schedule_id,
                podcast_id=test_podcast.podcast_id,
                run_status=status,
                started_at=datetime.now(timezone.utc),
            )

        count = await service.count_history_by_schedule(
            schedule_id=scheduled_task.schedule_id, status_filter="success"
        )

        assert count == 2


class TestGetHistoryByPodcast:
    """Tests for getting run history by podcast."""

    async def test_get_history_by_podcast(self, session, scheduled_task, test_podcast):
        """Test getting history by podcast."""
        service = ScheduleRunHistoryService(session)

        for i in range(3):
            await service.log_run(
                schedule_id=scheduled_task.schedule_id,
                podcast_id=test_podcast.podcast_id,
                run_status=ScheduleRunHistory.STATUS_SUCCESS,
                started_at=datetime.now(timezone.utc),
            )

        result = await service.get_history_by_podcast(podcast_id=test_podcast.podcast_id)

        assert len(result) == 3

    async def test_get_history_by_podcast_respects_days_filter(
        self, session, scheduled_task, test_podcast
    ):
        """Test that days filter is respected."""
        service = ScheduleRunHistoryService(session)

        # Create a recent run
        await service.log_run(
            schedule_id=scheduled_task.schedule_id,
            podcast_id=test_podcast.podcast_id,
            run_status=ScheduleRunHistory.STATUS_SUCCESS,
            started_at=datetime.now(timezone.utc),
        )

        result = await service.get_history_by_podcast(podcast_id=test_podcast.podcast_id, days=30)

        assert len(result) == 1


class TestGetRunById:
    """Tests for getting a specific run by ID."""

    async def test_get_run_by_id_exists(self, session, scheduled_task, test_podcast):
        """Test getting existing run by ID."""
        service = ScheduleRunHistoryService(session)

        logged = await service.log_run(
            schedule_id=scheduled_task.schedule_id,
            podcast_id=test_podcast.podcast_id,
            run_status=ScheduleRunHistory.STATUS_SUCCESS,
            started_at=datetime.now(timezone.utc),
        )

        result = await service.get_run_by_id(run_id=logged["run_id"])

        assert result is not None
        assert result["run_id"] == logged["run_id"]

    async def test_get_run_by_id_not_exists(self, session):
        """Test getting non-existent run returns None."""
        service = ScheduleRunHistoryService(session)

        result = await service.get_run_by_id(run_id=99999)

        assert result is None


class TestGetRecentRuns:
    """Tests for getting recent runs for a user."""

    async def test_get_recent_runs(self, session, scheduled_task, test_podcast, test_user):
        """Test getting recent runs for user."""
        service = ScheduleRunHistoryService(session)

        for i in range(3):
            await service.log_run(
                schedule_id=scheduled_task.schedule_id,
                podcast_id=test_podcast.podcast_id,
                run_status=ScheduleRunHistory.STATUS_SUCCESS,
                started_at=datetime.now(timezone.utc),
            )

        result = await service.get_recent_runs(user_id=test_user.user_id)

        assert len(result) == 3

    async def test_get_recent_runs_includes_podcast_title(
        self, session, scheduled_task, test_podcast, test_user
    ):
        """Test that recent runs include podcast title."""
        service = ScheduleRunHistoryService(session)

        await service.log_run(
            schedule_id=scheduled_task.schedule_id,
            podcast_id=test_podcast.podcast_id,
            run_status=ScheduleRunHistory.STATUS_SUCCESS,
            started_at=datetime.now(timezone.utc),
        )

        result = await service.get_recent_runs(user_id=test_user.user_id)

        assert len(result) == 1
        assert "podcast_title" in result[0]


class TestGetScheduleStats:
    """Tests for schedule statistics."""

    async def test_get_schedule_stats_empty(self, session, scheduled_task):
        """Test getting stats when no runs exist."""
        service = ScheduleRunHistoryService(session)

        stats = await service.get_schedule_stats(schedule_id=scheduled_task.schedule_id)

        assert stats["total_runs"] == 0
        assert stats["successful_runs"] == 0
        assert stats["success_rate"] == 0

    async def test_get_schedule_stats_with_data(self, session, scheduled_task, test_podcast):
        """Test getting stats with run data."""
        service = ScheduleRunHistoryService(session)

        # Create runs with different statuses
        statuses = ["success", "success", "success", "failed", "skipped_quota"]
        for status in statuses:
            await service.log_run(
                schedule_id=scheduled_task.schedule_id,
                podcast_id=test_podcast.podcast_id,
                run_status=status,
                started_at=datetime.now(timezone.utc),
                duration_ms=60000 if status == "success" else None,
            )

        stats = await service.get_schedule_stats(schedule_id=scheduled_task.schedule_id)

        assert stats["total_runs"] == 5
        assert stats["successful_runs"] == 3
        assert stats["failed_runs"] == 1
        assert stats["skipped_quota"] == 1
        assert stats["success_rate"] == 60.0


class TestGetPodcastStats:
    """Tests for podcast-level statistics."""

    async def test_get_podcast_stats(self, session, scheduled_task, test_podcast):
        """Test getting podcast stats."""
        service = ScheduleRunHistoryService(session)

        # Create some runs
        for status in ["success", "success", "failed"]:
            await service.log_run(
                schedule_id=scheduled_task.schedule_id,
                podcast_id=test_podcast.podcast_id,
                run_status=status,
                started_at=datetime.now(timezone.utc),
            )

        stats = await service.get_podcast_stats(podcast_id=test_podcast.podcast_id)

        assert stats["total_runs"] == 3
        assert stats["successful_runs"] == 2
        assert stats["success_rate"] == pytest.approx(66.67, rel=0.1)


class TestCleanupOldRecords:
    """Tests for cleanup of old records."""

    async def test_cleanup_old_records(self, session, scheduled_task, test_podcast):
        """Test cleanup of old records."""
        service = ScheduleRunHistoryService(session)

        # Create a recent run
        await service.log_run(
            schedule_id=scheduled_task.schedule_id,
            podcast_id=test_podcast.podcast_id,
            run_status=ScheduleRunHistory.STATUS_SUCCESS,
            started_at=datetime.now(timezone.utc),
        )

        # Cleanup (recent should not be deleted)
        deleted = await service.cleanup_old_records(retention_days=30)

        # Verify recent run still exists
        result = await service.get_history_by_schedule(schedule_id=scheduled_task.schedule_id)

        assert len(result) == 1

    async def test_cleanup_old_records_returns_count(self, session):
        """Test cleanup returns deleted count."""
        service = ScheduleRunHistoryService(session)

        count = await service.cleanup_old_records(retention_days=30)

        assert isinstance(count, int)
        assert count >= 0


class TestNonPodcastScheduleRuns:
    """Tests for schedule runs without podcast_id (system tasks).

    Regression tests for the bug where system tasks like rss_fetch_all
    caused foreign key violations because podcast_id=0 was used instead of NULL.
    """

    @pytest.fixture
    async def system_scheduled_task(self, session):
        """Create a system scheduled task without podcast_id."""
        from app.models.scheduled_task import ScheduledTask

        task = ScheduledTask(
            task_type="rss_fetch_all",
            payload_template={},  # No podcast_id - system task
            cron_expression="0 */6 * * *",
            is_active=True,
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)
        return task

    async def test_start_run_with_null_podcast_id(self, session, system_scheduled_task):
        """Test starting a run record with podcast_id=None.

        This is a regression test for the bug where system tasks
        (like rss_fetch_all) failed with foreign key violation because
        podcast_id=0 was used instead of NULL.

        Acceptance Criteria:
        - start_run accepts podcast_id=None
        - Run record created successfully with NULL podcast_id
        - No foreign key violation
        """
        service = ScheduleRunHistoryService(session)

        run = await service.start_run(
            schedule_id=system_scheduled_task.schedule_id,
            podcast_id=None,  # System task - no podcast
        )

        assert run.run_id is not None
        assert run.schedule_id == system_scheduled_task.schedule_id
        assert run.podcast_id is None  # Must be NULL, not 0
        assert run.run_status == "running"
        assert run.started_at is not None

    async def test_complete_run_with_null_podcast_id(self, session, system_scheduled_task):
        """Test completing a run with null podcast_id."""
        service = ScheduleRunHistoryService(session)

        run = await service.start_run(
            schedule_id=system_scheduled_task.schedule_id,
            podcast_id=None,
        )

        result = await service.complete_run(
            run=run,
            status=ScheduleRunHistory.STATUS_SUCCESS,
        )

        assert result["run_status"] == "success"
        assert result["podcast_id"] is None
        assert result["duration_ms"] is not None

    async def test_log_run_with_null_podcast_id(self, session, system_scheduled_task):
        """Test logging a complete run with podcast_id=None."""
        service = ScheduleRunHistoryService(session)

        result = await service.log_run(
            schedule_id=system_scheduled_task.schedule_id,
            podcast_id=None,  # System task
            run_status=ScheduleRunHistory.STATUS_SUCCESS,
            started_at=datetime.now(timezone.utc),
            duration_ms=5000,
        )

        assert result["run_id"] is not None
        assert result["podcast_id"] is None
        assert result["run_status"] == "success"

    async def test_get_history_by_schedule_includes_null_podcast_runs(
        self, session, system_scheduled_task
    ):
        """Test that runs with null podcast_id are included in schedule history."""
        service = ScheduleRunHistoryService(session)

        # Create runs for system task
        for i in range(3):
            await service.log_run(
                schedule_id=system_scheduled_task.schedule_id,
                podcast_id=None,
                run_status=ScheduleRunHistory.STATUS_SUCCESS,
                started_at=datetime.now(timezone.utc),
            )

        result = await service.get_history_by_schedule(
            schedule_id=system_scheduled_task.schedule_id
        )

        assert len(result) == 3
        for run in result:
            assert run["podcast_id"] is None
