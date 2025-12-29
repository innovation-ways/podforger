"""
Unit tests for ScheduleExecutionService (DD-F060).

Tests schedule execution, quota checking, failure handling, and notifications.
Target: 80%+ coverage.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone

from app.services.schedule_execution_service import ScheduleExecutionService
from app.models.scheduled_task import ScheduledTask
from app.models.schedule_run_history import ScheduleRunHistory
from app.models.user_notification import UserNotification


class TestScheduleExecutionServiceInit:
    """Tests for ScheduleExecutionService initialization."""

    def test_init_creates_services(self):
        """Test service initialization creates required services."""
        mock_session = AsyncMock()

        with (
            patch(
                "app.services.schedule_execution_service.ScheduleRunHistoryService"
            ) as MockHistory,
            patch(
                "app.services.schedule_execution_service.UserNotificationService"
            ) as MockNotification,
            patch("app.services.schedule_execution_service.TaskQueueService") as MockQueue,
        ):
            service = ScheduleExecutionService(mock_session)

            assert service.session == mock_session
            MockHistory.assert_called_once_with(mock_session)
            MockNotification.assert_called_once_with(mock_session)
            MockQueue.assert_called_once_with(mock_session)

    def test_auto_pause_threshold_is_3(self):
        """Test AUTO_PAUSE_THRESHOLD is set to 3."""
        assert ScheduleExecutionService.AUTO_PAUSE_THRESHOLD == 3


class TestExecuteSchedule:
    """Tests for execute_schedule method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mocked dependencies."""
        with (
            patch("app.services.schedule_execution_service.ScheduleRunHistoryService"),
            patch("app.services.schedule_execution_service.UserNotificationService"),
            patch("app.services.schedule_execution_service.TaskQueueService"),
        ):
            return ScheduleExecutionService(mock_session)

    @pytest.fixture
    def mock_schedule(self):
        """Create a mock ScheduledTask."""
        schedule = MagicMock(spec=ScheduledTask)
        schedule.schedule_id = 100
        schedule.task_type = "episode_generation"
        schedule.last_run = None
        schedule.run_count = 0
        schedule.last_task_id = None
        schedule.consecutive_failures = 0
        return schedule

    @pytest.fixture
    def mock_run(self):
        """Create a mock ScheduleRunHistory."""
        run = MagicMock(spec=ScheduleRunHistory)
        run.run_id = 1
        return run

    @pytest.fixture
    def mock_podcast(self):
        """Create a mock Podcast."""
        podcast = MagicMock()
        podcast.podcast_id = 10
        podcast.user_id = 5
        podcast.title = "Test Podcast"
        podcast.target_duration_minutes = 15
        return podcast

    @pytest.mark.asyncio
    async def test_execute_schedule_success(
        self, service, mock_session, mock_schedule, mock_run, mock_podcast
    ):
        """Test successful schedule execution."""
        service.history_service.start_run = AsyncMock(return_value=mock_run)
        service.history_service.complete_run = AsyncMock(
            return_value={"run_id": 1, "run_status": "success"}
        )
        service.queue_service.enqueue = AsyncMock(return_value=999)
        service._get_podcast = AsyncMock(return_value=mock_podcast)
        service._check_quota = AsyncMock(
            return_value={"has_quota": True, "required": 15, "available": 100}
        )

        payload = {"podcast_id": 10}
        result = await service.execute_schedule(mock_schedule, payload)

        assert result["status"] == "success"
        assert result["task_id"] == 999
        assert result["run_id"] == 1
        mock_schedule.record_success.assert_called_once()
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_execute_schedule_without_podcast_id(
        self, service, mock_session, mock_schedule, mock_run
    ):
        """Test execution without podcast_id in payload."""
        service.history_service.start_run = AsyncMock(return_value=mock_run)
        service.history_service.complete_run = AsyncMock(
            return_value={"run_id": 1, "run_status": "success"}
        )
        service.queue_service.enqueue = AsyncMock(return_value=999)

        mock_schedule.task_type = "other_task"  # Non-episode task
        payload = {}
        result = await service.execute_schedule(mock_schedule, payload)

        assert result["status"] == "success"
        # When podcast_id is None, _get_podcast returns None immediately
        # without making a DB call (guard clause in the method)

    @pytest.mark.asyncio
    async def test_execute_schedule_quota_skip(
        self, service, mock_session, mock_schedule, mock_run, mock_podcast
    ):
        """Test schedule skipped due to insufficient quota."""
        service.history_service.start_run = AsyncMock(return_value=mock_run)
        service.history_service.complete_run = AsyncMock()
        service._get_podcast = AsyncMock(return_value=mock_podcast)
        service._check_quota = AsyncMock(
            return_value={"has_quota": False, "required": 15, "available": 5}
        )
        service.notification_service.create_notification = AsyncMock()

        payload = {"podcast_id": 10}
        result = await service.execute_schedule(mock_schedule, payload)

        assert result["status"] == "skipped_quota"
        service.history_service.complete_run.assert_called_once()
        service.notification_service.create_notification.assert_called_once()

    @pytest.mark.asyncio
    async def test_execute_schedule_failure(
        self, service, mock_session, mock_schedule, mock_run, mock_podcast
    ):
        """Test schedule execution failure."""
        service.history_service.start_run = AsyncMock(return_value=mock_run)
        service.history_service.complete_run = AsyncMock()
        service.queue_service.enqueue = AsyncMock(side_effect=Exception("Queue error"))
        service._get_podcast = AsyncMock(return_value=mock_podcast)
        service._check_quota = AsyncMock(
            return_value={"has_quota": True, "required": 15, "available": 100}
        )
        mock_schedule.record_failure = MagicMock(return_value=False)

        payload = {"podcast_id": 10}
        result = await service.execute_schedule(mock_schedule, payload)

        assert result["status"] == "failed"
        assert "Queue error" in result["error"]
        mock_schedule.record_failure.assert_called_once()

    @pytest.mark.asyncio
    async def test_execute_schedule_auto_pause(
        self, service, mock_session, mock_schedule, mock_run, mock_podcast
    ):
        """Test schedule auto-paused after repeated failures."""
        service.history_service.start_run = AsyncMock(return_value=mock_run)
        service.history_service.complete_run = AsyncMock()
        service.queue_service.enqueue = AsyncMock(side_effect=Exception("Queue error"))
        service._get_podcast = AsyncMock(return_value=mock_podcast)
        service._check_quota = AsyncMock(
            return_value={"has_quota": True, "required": 15, "available": 100}
        )
        # record_failure returns True to trigger auto-pause
        mock_schedule.record_failure = MagicMock(return_value=True)
        mock_schedule.consecutive_failures = 3
        service.notification_service.create_notification = AsyncMock()

        payload = {"podcast_id": 10}
        result = await service.execute_schedule(mock_schedule, payload)

        assert result["status"] == "failed"
        assert result["auto_paused"] is True
        mock_schedule.pause.assert_called_once()
        service.notification_service.create_notification.assert_called_once()


class TestHandleQuotaSkip:
    """Tests for _handle_quota_skip method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        with (
            patch("app.services.schedule_execution_service.ScheduleRunHistoryService"),
            patch("app.services.schedule_execution_service.UserNotificationService"),
            patch("app.services.schedule_execution_service.TaskQueueService"),
        ):
            return ScheduleExecutionService(mock_session)

    @pytest.mark.asyncio
    async def test_quota_skip_completes_run(self, service):
        """Test quota skip completes run with skipped_quota status."""
        mock_schedule = MagicMock(spec=ScheduledTask)
        mock_schedule.schedule_id = 100
        mock_run = MagicMock(spec=ScheduleRunHistory)
        mock_run.run_id = 1
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 10
        mock_podcast.user_id = 5
        mock_podcast.title = "Test"

        service.history_service.complete_run = AsyncMock()
        service.notification_service.create_notification = AsyncMock()

        quota_info = {"has_quota": False, "required": 15, "available": 5}

        result = await service._handle_quota_skip(mock_schedule, mock_run, mock_podcast, quota_info)

        assert result["status"] == "skipped_quota"
        service.history_service.complete_run.assert_called_once_with(
            run=mock_run,
            status=ScheduleRunHistory.STATUS_SKIPPED_QUOTA,
            quota_info=quota_info,
        )

    @pytest.mark.asyncio
    async def test_quota_skip_no_notification_without_podcast(self, service):
        """Test no notification sent when podcast is None."""
        mock_schedule = MagicMock(spec=ScheduledTask)
        mock_schedule.schedule_id = 100
        mock_run = MagicMock(spec=ScheduleRunHistory)
        mock_run.run_id = 1

        service.history_service.complete_run = AsyncMock()
        service.notification_service.create_notification = AsyncMock()

        quota_info = {"has_quota": False, "required": 15, "available": 5}

        await service._handle_quota_skip(mock_schedule, mock_run, None, quota_info)

        service.notification_service.create_notification.assert_not_called()


class TestHandleExecutionFailure:
    """Tests for _handle_execution_failure method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        with (
            patch("app.services.schedule_execution_service.ScheduleRunHistoryService"),
            patch("app.services.schedule_execution_service.UserNotificationService"),
            patch("app.services.schedule_execution_service.TaskQueueService"),
        ):
            return ScheduleExecutionService(mock_session)

    @pytest.mark.asyncio
    async def test_failure_records_and_completes(self, service, mock_session):
        """Test failure records error and completes run."""
        mock_schedule = MagicMock(spec=ScheduledTask)
        mock_schedule.schedule_id = 100
        mock_schedule.record_failure = MagicMock(return_value=False)
        mock_run = MagicMock(spec=ScheduleRunHistory)
        mock_run.run_id = 1
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 10
        mock_podcast.user_id = 5

        service.history_service.complete_run = AsyncMock()
        service.notification_service.create_notification = AsyncMock()

        result = await service._handle_execution_failure(
            mock_schedule, mock_run, mock_podcast, "Database error"
        )

        assert result["status"] == "failed"
        assert result["error"] == "Database error"
        mock_schedule.record_failure.assert_called_once_with("Database error")
        service.history_service.complete_run.assert_called_once_with(
            run=mock_run,
            status=ScheduleRunHistory.STATUS_FAILED,
            error_message="Database error",
        )

    @pytest.mark.asyncio
    async def test_failure_auto_pause_sends_notification(self, service, mock_session):
        """Test auto-pause sends notification to user."""
        mock_schedule = MagicMock(spec=ScheduledTask)
        mock_schedule.schedule_id = 100
        mock_schedule.consecutive_failures = 3
        mock_schedule.record_failure = MagicMock(return_value=True)
        mock_run = MagicMock(spec=ScheduleRunHistory)
        mock_run.run_id = 1
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 10
        mock_podcast.user_id = 5
        mock_podcast.title = "Test Podcast"

        service.history_service.complete_run = AsyncMock()
        service.notification_service.create_notification = AsyncMock()

        result = await service._handle_execution_failure(
            mock_schedule, mock_run, mock_podcast, "Error"
        )

        assert result["auto_paused"] is True
        mock_schedule.pause.assert_called_once()
        service.notification_service.create_notification.assert_called_once()


class TestGetPodcast:
    """Tests for _get_podcast method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        with (
            patch("app.services.schedule_execution_service.ScheduleRunHistoryService"),
            patch("app.services.schedule_execution_service.UserNotificationService"),
            patch("app.services.schedule_execution_service.TaskQueueService"),
        ):
            return ScheduleExecutionService(mock_session)

    @pytest.mark.asyncio
    async def test_get_podcast_returns_none_for_none_id(self, service):
        """Test _get_podcast returns None for None podcast_id."""
        result = await service._get_podcast(None)
        assert result is None

    @pytest.mark.asyncio
    async def test_get_podcast_found(self, service, mock_session):
        """Test _get_podcast returns podcast when found."""
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 10
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_session.execute.return_value = mock_result

        result = await service._get_podcast(10)

        assert result == mock_podcast

    @pytest.mark.asyncio
    async def test_get_podcast_not_found(self, service, mock_session):
        """Test _get_podcast returns None when not found."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        result = await service._get_podcast(999)

        assert result is None


class TestCheckQuota:
    """Tests for _check_quota method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        with (
            patch("app.services.schedule_execution_service.ScheduleRunHistoryService"),
            patch("app.services.schedule_execution_service.UserNotificationService"),
            patch("app.services.schedule_execution_service.TaskQueueService"),
        ):
            return ScheduleExecutionService(mock_session)

    @pytest.mark.asyncio
    async def test_check_quota_returns_true_no_podcast(self, service):
        """Test quota check returns has_quota=True when no podcast."""
        result = await service._check_quota(None, None)

        assert result["has_quota"] is True

    @pytest.mark.asyncio
    async def test_check_quota_returns_true_no_user(self, service):
        """Test quota check returns has_quota=True when podcast has no user."""
        mock_podcast = MagicMock()
        mock_podcast.user_id = None

        result = await service._check_quota(10, mock_podcast)

        assert result["has_quota"] is True

    @pytest.mark.asyncio
    async def test_check_quota_sufficient(self, service, mock_session):
        """Test quota check with sufficient quota."""
        mock_podcast = MagicMock()
        mock_podcast.user_id = 5
        mock_podcast.get_calculated_duration_minutes = MagicMock(return_value=15)

        with (
            patch("app.services.quota_service.QuotaService") as MockQuota,
            patch("app.services.tier_service.TierService"),
            patch("app.core.config.settings") as mock_settings,
        ):
            mock_settings.RTF_SCHEDULE_VALUE = 1.0
            mock_quota_instance = MockQuota.return_value
            mock_quota_instance.get_quota_summary = AsyncMock(
                return_value={
                    "monthly_minutes": {"remaining": 80},
                    "alacarte_minutes": 20,
                }
            )

            result = await service._check_quota(10, mock_podcast)

            assert result["has_quota"] is True
            assert result["required"] == 15
            assert result["available"] == 100

    @pytest.mark.asyncio
    async def test_check_quota_insufficient(self, service, mock_session):
        """Test quota check with insufficient quota."""
        mock_podcast = MagicMock()
        mock_podcast.user_id = 5
        mock_podcast.get_calculated_duration_minutes = MagicMock(return_value=20)

        with (
            patch("app.services.quota_service.QuotaService") as MockQuota,
            patch("app.services.tier_service.TierService"),
            patch("app.core.config.settings") as mock_settings,
        ):
            mock_settings.RTF_SCHEDULE_VALUE = 1.5
            mock_quota_instance = MockQuota.return_value
            mock_quota_instance.get_quota_summary = AsyncMock(
                return_value={
                    "monthly_minutes": {"remaining": 5},
                    "alacarte_minutes": 5,
                }
            )

            result = await service._check_quota(10, mock_podcast)

            # Required = 20 * 1.5 = 30
            assert result["has_quota"] is False
            assert result["required"] == 30
            assert result["available"] == 10

    @pytest.mark.asyncio
    async def test_check_quota_fails_open(self, service, mock_session):
        """Test quota check fails open (allows execution) on error."""
        mock_podcast = MagicMock()
        mock_podcast.user_id = 5
        mock_podcast.get_calculated_duration_minutes = MagicMock(return_value=15)

        with (
            patch("app.services.quota_service.QuotaService") as MockQuota,
            patch("app.services.tier_service.TierService"),
            patch("app.core.config.settings"),
        ):
            mock_quota_instance = MockQuota.return_value
            mock_quota_instance.get_quota_summary = AsyncMock(
                side_effect=Exception("Quota service error")
            )

            result = await service._check_quota(10, mock_podcast)

            assert result["has_quota"] is True
            assert "error" in result


class TestNotifications:
    """Tests for notification methods."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        with (
            patch("app.services.schedule_execution_service.ScheduleRunHistoryService"),
            patch("app.services.schedule_execution_service.UserNotificationService"),
            patch("app.services.schedule_execution_service.TaskQueueService"),
        ):
            return ScheduleExecutionService(mock_session)

    @pytest.mark.asyncio
    async def test_notify_episode_completed(self, service):
        """Test episode completed notification."""
        service.notification_service.create_notification = AsyncMock()

        await service.notify_episode_completed(
            user_id=5,
            podcast_id=10,
            episode_id=100,
            podcast_title="Test Podcast",
            episode_title="Episode 1",
        )

        service.notification_service.create_notification.assert_called_once()
        call_kwargs = service.notification_service.create_notification.call_args.kwargs
        assert call_kwargs["user_id"] == 5
        assert call_kwargs["notification_type"] == UserNotification.TYPE_EPISODE_COMPLETED
        assert call_kwargs["related_entity_id"] == 100

    @pytest.mark.asyncio
    async def test_notify_episode_failed(self, service):
        """Test episode failed notification."""
        service.notification_service.create_notification = AsyncMock()

        await service.notify_episode_failed(
            user_id=5,
            podcast_id=10,
            episode_id=100,
            podcast_title="Test Podcast",
            error_message="Generation failed",
        )

        service.notification_service.create_notification.assert_called_once()
        call_kwargs = service.notification_service.create_notification.call_args.kwargs
        assert call_kwargs["user_id"] == 5
        assert call_kwargs["notification_type"] == UserNotification.TYPE_EPISODE_FAILED
        assert "failed" in call_kwargs["message"].lower()


class TestCurrentTimeHandling:
    """Tests for current_time parameter handling."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        with (
            patch("app.services.schedule_execution_service.ScheduleRunHistoryService"),
            patch("app.services.schedule_execution_service.UserNotificationService"),
            patch("app.services.schedule_execution_service.TaskQueueService"),
        ):
            return ScheduleExecutionService(mock_session)

    @pytest.mark.asyncio
    async def test_execute_with_custom_current_time(self, service, mock_session):
        """Test execute_schedule uses provided current_time."""
        mock_schedule = MagicMock(spec=ScheduledTask)
        mock_schedule.schedule_id = 100
        mock_schedule.task_type = "other_task"
        mock_schedule.run_count = 0

        mock_run = MagicMock(spec=ScheduleRunHistory)
        mock_run.run_id = 1

        service.history_service.start_run = AsyncMock(return_value=mock_run)
        service.history_service.complete_run = AsyncMock()
        service.queue_service.enqueue = AsyncMock(return_value=999)
        service._get_podcast = AsyncMock(return_value=None)

        custom_time = datetime(2025, 1, 15, 10, 30, 0, tzinfo=timezone.utc)
        await service.execute_schedule(mock_schedule, {}, current_time=custom_time)

        assert mock_schedule.last_run == custom_time
