"""
Unit tests for scheduled_episode_creation task (DD-F060).

Tests the scheduled episode creation wrapper task that:
- Verifies podcast exists and is active
- Checks quota before episode creation
- Creates episode and enqueues episode_generation task
- Logs run history
- Handles failure tracking and auto-pause

Target: 90%+ coverage
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone

from app.tasks.episode_tasks import scheduled_episode_creation_task
from app.models.podcast import Podcast
from app.models.scheduled_task import ScheduledTask


class TestScheduledEpisodeCreationTask:
    """Tests for scheduled_episode_creation_task."""

    @pytest.fixture
    def mock_podcast(self):
        """Create a mock podcast."""
        podcast = MagicMock(spec=Podcast)
        podcast.podcast_id = 1
        podcast.user_id = 10
        podcast.title = "Test Podcast"
        podcast.target_duration_minutes = 15
        podcast.status = "active"
        podcast.read_only = False
        return podcast

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def base_payload(self):
        """Base payload for scheduled_episode_creation task."""
        return {
            "podcast_id": 1,
            "schedule_id": 100,
            "scheduled_date": "2025-01-15",
            "scheduled_time": "09:00",
            "trigger": "scheduled"
        }

    # =========================================================================
    # Happy Path Tests
    # =========================================================================

    @pytest.mark.asyncio
    async def test_successful_episode_creation_with_quota(
        self, mock_podcast, mock_session, base_payload
    ):
        """Test successful episode creation when quota is available."""
        # Arrange
        mock_session.get.return_value = mock_podcast
        mock_session.execute.return_value.scalar_one_or_none.return_value = MagicMock(
            consecutive_failures=0
        )

        mock_episode = MagicMock()
        mock_episode.episode_id = 500
        mock_episode.scheduled_date = "2025-01-15"

        mock_podcast_service = AsyncMock()
        mock_podcast_service.create_episode.return_value = mock_episode

        mock_quota_service = AsyncMock()
        mock_quota_service.check_quota_for_duration.return_value = (True, {"available_minutes": 100})

        mock_task_service = AsyncMock()
        mock_task_service.enqueue.return_value = 1001

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.UserPodcastService", return_value=mock_podcast_service):
                with patch("app.tasks.episode_tasks.QuotaService", return_value=mock_quota_service):
                    with patch("app.tasks.episode_tasks.TaskQueueService", return_value=mock_task_service):
                        # Act
                        result = await scheduled_episode_creation_task(base_payload)

        # Assert
        assert result["status"] == "success"
        assert result["episode_id"] == 500
        assert result["task_id"] == 1001
        mock_podcast_service.create_episode.assert_called_once()
        mock_task_service.enqueue.assert_called_once()

    # =========================================================================
    # Validation Tests
    # =========================================================================

    @pytest.mark.asyncio
    async def test_missing_podcast_id_raises_error(self):
        """Test missing podcast_id in payload raises ValueError."""
        payload = {"schedule_id": 100}

        with pytest.raises(ValueError, match="podcast_id is required"):
            await scheduled_episode_creation_task(payload)

    @pytest.mark.asyncio
    async def test_podcast_not_found_returns_error(
        self, mock_session, base_payload
    ):
        """Test podcast not found returns error response."""
        mock_session.get.return_value = None

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session

            result = await scheduled_episode_creation_task(base_payload)

        assert result["status"] == "error"
        assert "Podcast 1 not found" in result["error"]

    @pytest.mark.asyncio
    async def test_archived_podcast_skipped(
        self, mock_podcast, mock_session, base_payload
    ):
        """Test archived podcast is skipped."""
        mock_podcast.status = "archived"
        mock_session.get.return_value = mock_podcast

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session

            result = await scheduled_episode_creation_task(base_payload)

        assert result["status"] == "skipped"
        assert "archived" in result["reason"]

    @pytest.mark.asyncio
    async def test_readonly_podcast_skipped(
        self, mock_podcast, mock_session, base_payload
    ):
        """Test read-only podcast is skipped."""
        mock_podcast.read_only = True
        mock_session.get.return_value = mock_podcast

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session

            result = await scheduled_episode_creation_task(base_payload)

        assert result["status"] == "skipped"
        assert "read-only" in result["reason"]

    # =========================================================================
    # Quota Tests
    # =========================================================================

    @pytest.mark.asyncio
    async def test_insufficient_quota_skipped_and_logged(
        self, mock_podcast, mock_session, base_payload
    ):
        """Test insufficient quota skips episode and logs to history."""
        mock_session.get.return_value = mock_podcast
        mock_session.execute.return_value.scalar_one_or_none.return_value = None

        mock_quota_service = AsyncMock()
        mock_quota_service.check_quota_for_duration.return_value = (
            False,
            {"available_minutes": 5, "required_minutes": 15}
        )

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.QuotaService", return_value=mock_quota_service):
                with patch("app.tasks.episode_tasks._log_run_history") as mock_log:
                    with patch("app.tasks.episode_tasks._send_quota_insufficient_email") as mock_email:
                        result = await scheduled_episode_creation_task(base_payload)

        assert result["status"] == "skipped"
        assert result["reason"] == "quota_insufficient"
        mock_log.assert_called_once()
        mock_email.assert_called_once()

    # =========================================================================
    # Failure Tracking Tests
    # =========================================================================

    @pytest.mark.asyncio
    async def test_failure_increments_consecutive_failures(
        self, mock_podcast, mock_session, base_payload
    ):
        """Test that failures increment consecutive_failures counter."""
        mock_session.get.return_value = mock_podcast

        mock_schedule = MagicMock(spec=ScheduledTask)
        mock_schedule.consecutive_failures = 1
        mock_schedule.record_failure.return_value = False  # Not yet at 3
        mock_session.execute.return_value.scalar_one_or_none.return_value = mock_schedule

        mock_quota_service = AsyncMock()
        mock_quota_service.check_quota_for_duration.return_value = (True, {})

        mock_podcast_service = AsyncMock()
        mock_podcast_service.create_episode.side_effect = Exception("Database error")

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.QuotaService", return_value=mock_quota_service):
                with patch("app.tasks.episode_tasks.UserPodcastService", return_value=mock_podcast_service):
                    with patch("app.tasks.episode_tasks._log_run_history"):
                        result = await scheduled_episode_creation_task(base_payload)

        assert result["status"] == "error"
        mock_schedule.record_failure.assert_called_once()

    @pytest.mark.asyncio
    async def test_auto_pause_after_three_failures(
        self, mock_podcast, mock_session, base_payload
    ):
        """Test schedule auto-pauses after 3 consecutive failures."""
        mock_session.get.return_value = mock_podcast

        mock_schedule = MagicMock(spec=ScheduledTask)
        mock_schedule.consecutive_failures = 2
        mock_schedule.record_failure.return_value = True  # Hit 3 failures
        mock_session.execute.return_value.scalar_one_or_none.return_value = mock_schedule

        mock_quota_service = AsyncMock()
        mock_quota_service.check_quota_for_duration.return_value = (True, {})

        mock_podcast_service = AsyncMock()
        mock_podcast_service.create_episode.side_effect = Exception("Persistent error")

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.QuotaService", return_value=mock_quota_service):
                with patch("app.tasks.episode_tasks.UserPodcastService", return_value=mock_podcast_service):
                    with patch("app.tasks.episode_tasks._log_run_history"):
                        with patch("app.tasks.episode_tasks._send_schedule_paused_email") as mock_email:
                            result = await scheduled_episode_creation_task(base_payload)

        assert result["status"] == "error"
        mock_schedule.pause.assert_called_once_with(
            ScheduledTask.PAUSE_FAILURE,
            error_message="Persistent error"
        )
        mock_email.assert_called_once()

    @pytest.mark.asyncio
    async def test_success_resets_failure_counter(
        self, mock_podcast, mock_session, base_payload
    ):
        """Test successful run resets consecutive_failures counter."""
        mock_session.get.return_value = mock_podcast

        mock_schedule = MagicMock(spec=ScheduledTask)
        mock_schedule.consecutive_failures = 2
        mock_session.execute.return_value.scalar_one_or_none.return_value = mock_schedule

        mock_episode = MagicMock()
        mock_episode.episode_id = 500

        mock_podcast_service = AsyncMock()
        mock_podcast_service.create_episode.return_value = mock_episode

        mock_quota_service = AsyncMock()
        mock_quota_service.check_quota_for_duration.return_value = (True, {})

        mock_task_service = AsyncMock()
        mock_task_service.enqueue.return_value = 1001

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.UserPodcastService", return_value=mock_podcast_service):
                with patch("app.tasks.episode_tasks.QuotaService", return_value=mock_quota_service):
                    with patch("app.tasks.episode_tasks.TaskQueueService", return_value=mock_task_service):
                        with patch("app.tasks.episode_tasks._log_run_history"):
                            result = await scheduled_episode_creation_task(base_payload)

        assert result["status"] == "success"
        mock_schedule.record_success.assert_called_once()


class TestScheduleRunHistoryLogging:
    """Tests for _log_run_history helper function."""

    @pytest.mark.asyncio
    async def test_log_success_run(self):
        """Test logging successful run to history."""
        from app.tasks.episode_tasks import _log_run_history

        mock_session = AsyncMock()

        with patch("app.tasks.episode_tasks.ScheduleRunHistory") as MockHistory:
            mock_instance = MagicMock()
            MockHistory.return_value = mock_instance

            await _log_run_history(
                session=mock_session,
                schedule_id=100,
                podcast_id=1,
                episode_id=500,
                run_status="success",
                started_at=datetime.now(timezone.utc),
                duration_ms=5000,
                quota_info={"available_minutes": 100}
            )

        mock_session.add.assert_called_once_with(mock_instance)
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_log_failed_run_with_error(self):
        """Test logging failed run with error message."""
        from app.tasks.episode_tasks import _log_run_history

        mock_session = AsyncMock()

        with patch("app.tasks.episode_tasks.ScheduleRunHistory") as MockHistory:
            mock_instance = MagicMock()
            MockHistory.return_value = mock_instance

            await _log_run_history(
                session=mock_session,
                schedule_id=100,
                podcast_id=1,
                episode_id=None,
                run_status="failed",
                started_at=datetime.now(timezone.utc),
                duration_ms=1000,
                error_message="Database connection failed"
            )

        mock_session.add.assert_called_once()
        mock_session.commit.assert_called_once()


class TestEmailNotifications:
    """Tests for email notification helpers."""

    @pytest.mark.asyncio
    async def test_send_quota_insufficient_email(self):
        """Test sending quota insufficient email notification."""
        from app.tasks.episode_tasks import _send_quota_insufficient_email

        mock_session = AsyncMock()
        mock_user = MagicMock()
        mock_user.email = "user@example.com"
        mock_user.preferences = MagicMock()
        mock_user.preferences.email_on_quota_insufficient = True
        mock_session.get.return_value = mock_user

        with patch("app.tasks.episode_tasks.EmailService") as MockEmail:
            mock_email_service = AsyncMock()
            MockEmail.return_value = mock_email_service

            await _send_quota_insufficient_email(
                session=mock_session,
                user_id=10,
                podcast_title="My Podcast",
                required_minutes=15,
                available_minutes=5
            )

        mock_email_service.send_email.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_schedule_paused_email(self):
        """Test sending schedule paused email notification."""
        from app.tasks.episode_tasks import _send_schedule_paused_email

        mock_session = AsyncMock()
        mock_user = MagicMock()
        mock_user.email = "user@example.com"
        mock_user.preferences = MagicMock()
        mock_user.preferences.email_on_schedule_paused = True
        mock_session.get.return_value = mock_user

        with patch("app.tasks.episode_tasks.EmailService") as MockEmail:
            mock_email_service = AsyncMock()
            MockEmail.return_value = mock_email_service

            await _send_schedule_paused_email(
                session=mock_session,
                user_id=10,
                podcast_title="My Podcast",
                error_message="Persistent database error"
            )

        mock_email_service.send_email.assert_called_once()

    @pytest.mark.asyncio
    async def test_email_not_sent_when_preference_disabled(self):
        """Test email not sent when user preference is disabled."""
        from app.tasks.episode_tasks import _send_quota_insufficient_email

        mock_session = AsyncMock()
        mock_user = MagicMock()
        mock_user.email = "user@example.com"
        mock_user.preferences = MagicMock()
        mock_user.preferences.email_on_quota_insufficient = False
        mock_session.get.return_value = mock_user

        with patch("app.tasks.episode_tasks.EmailService") as MockEmail:
            mock_email_service = AsyncMock()
            MockEmail.return_value = mock_email_service

            await _send_quota_insufficient_email(
                session=mock_session,
                user_id=10,
                podcast_title="My Podcast",
                required_minutes=15,
                available_minutes=5
            )

        mock_email_service.send_email.assert_not_called()
