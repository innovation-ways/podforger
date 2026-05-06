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

from app.tasks.episode_tasks import (
    scheduled_episode_creation_task,
    _log_run_history,
    _send_quota_insufficient_email,
    _send_schedule_paused_email,
)
from app.models.schedule_run_history import ScheduleRunHistory


class TestScheduledEpisodeCreationTask:
    """Tests for scheduled_episode_creation_task."""

    @pytest.fixture
    def mock_podcast(self):
        """Create a mock podcast."""
        podcast = MagicMock()
        podcast.podcast_id = 1
        podcast.title = "Test Podcast"
        podcast.target_duration_minutes = 15
        podcast.get_calculated_duration_minutes = MagicMock(return_value=15)
        podcast.status = "active"
        podcast.read_only = False
        return podcast

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.commit = AsyncMock()
        return session

    @pytest.fixture
    def mock_user_podcast(self):
        """Create a mock user-podcast association."""
        user_podcast = MagicMock()
        user_podcast.user_id = 10
        user_podcast.role = "owner"
        return user_podcast

    @pytest.fixture
    def base_payload(self):
        """Base payload for scheduled_episode_creation task."""
        return {
            "podcast_id": 1,
            "schedule_id": 100,
            "scheduled_time": "09:00",
            "trigger": "scheduled",
            "user_timezone": "UTC",
        }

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
    async def test_podcast_not_found_raises(self, mock_session, base_payload):
        """Podcast not found raises so the queue worker records a real failure.

        Regression: previously returned {"status": "error"} which the worker treats
        as success, hiding 14 consecutive days of failures in prod.
        """
        mock_session.get.return_value = None

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.email_alerting") as mock_alerting:
                mock_alerting.send_alert = AsyncMock()
                with pytest.raises(RuntimeError, match="not found"):
                    await scheduled_episode_creation_task(base_payload)

    @pytest.mark.asyncio
    async def test_inactive_podcast_skipped(self, mock_podcast, mock_session, base_payload):
        """Test inactive (archived) podcast is skipped."""
        mock_podcast.status = "archived"
        mock_session.get.return_value = mock_podcast

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session

            result = await scheduled_episode_creation_task(base_payload)

        assert result["status"] == "skipped"
        assert "archived" in result["message"]

    @pytest.mark.asyncio
    async def test_readonly_podcast_skipped(self, mock_podcast, mock_session, base_payload):
        """Test read-only podcast is skipped."""
        mock_podcast.read_only = True
        mock_session.get.return_value = mock_podcast

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session

            result = await scheduled_episode_creation_task(base_payload)

        assert result["status"] == "skipped"
        assert "read-only" in result["message"]

    # =========================================================================
    # Owner Lookup Tests
    # =========================================================================

    @pytest.mark.asyncio
    async def test_podcast_with_no_owner_raises(self, mock_podcast, mock_session, base_payload):
        """Podcast with no owner raises so the failure is visible to the queue."""
        mock_session.get.return_value = mock_podcast

        # No owner found
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.email_alerting") as mock_alerting:
                mock_alerting.send_alert = AsyncMock()
                with pytest.raises(RuntimeError, match="no owner"):
                    await scheduled_episode_creation_task(base_payload)

    # =========================================================================
    # Quota Tests
    # =========================================================================

    @pytest.mark.asyncio
    async def test_insufficient_quota_returns_skipped(
        self, mock_podcast, mock_session, mock_user_podcast, base_payload
    ):
        """Test insufficient quota returns skipped status."""
        mock_session.get.return_value = mock_podcast

        # Mock owner lookup
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user_podcast
        mock_session.execute.return_value = mock_result

        # Mock quota check to return not allowed
        mock_quota_service = AsyncMock()
        mock_quota_service.can_generate_episode.return_value = {
            "allowed": False,
            "available_minutes": 5,
            "reason": "Insufficient quota",
        }

        mock_tier_service = AsyncMock()

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.services.quota_service.QuotaService", return_value=mock_quota_service):
                with patch("app.services.tier_service.TierService", return_value=mock_tier_service):
                    with patch("app.tasks.episode_tasks.UserNotification"):
                        with patch("app.tasks.episode_tasks._send_quota_insufficient_email"):
                            result = await scheduled_episode_creation_task(base_payload)

        assert result["status"] == "skipped"
        assert result["reason"] == "insufficient_quota"
        assert result["required_minutes"] == 15
        assert result["available_minutes"] == 5

    @pytest.mark.asyncio
    async def test_insufficient_quota_creates_notification(
        self, mock_podcast, mock_session, mock_user_podcast, base_payload
    ):
        """Test insufficient quota creates user notification."""
        mock_session.get.return_value = mock_podcast

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user_podcast
        mock_session.execute.return_value = mock_result

        mock_quota_service = AsyncMock()
        mock_quota_service.can_generate_episode.return_value = {
            "allowed": False,
            "available_minutes": 5,
            "reason": "Insufficient quota",
        }

        mock_tier_service = AsyncMock()
        mock_notification = MagicMock()

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.services.quota_service.QuotaService", return_value=mock_quota_service):
                with patch("app.services.tier_service.TierService", return_value=mock_tier_service):
                    with patch("app.tasks.episode_tasks.UserNotification") as mock_notif_class:
                        mock_notif_class.create_quota_insufficient.return_value = mock_notification
                        with patch("app.tasks.episode_tasks._send_quota_insufficient_email"):
                            await scheduled_episode_creation_task(base_payload)

        # Verify notification was created
        mock_notif_class.create_quota_insufficient.assert_called_once()
        mock_session.add.assert_called()

    # =========================================================================
    # Note: Complex integration tests for episode creation, success tracking,
    # and failure handling are in integration tests as they require more
    # complete database/service mocking. Unit tests focus on validation
    # and helper function behavior.
    # =========================================================================


class TestLogRunHistory:
    """Tests for _log_run_history helper function."""

    @pytest.mark.asyncio
    async def test_log_run_history_with_schedule_id(self):
        """Test logging run history when schedule_id is provided."""
        mock_session = AsyncMock()
        mock_session.add = MagicMock()

        await _log_run_history(
            session=mock_session,
            schedule_id=100,
            podcast_id=1,
            episode_id=500,
            status=ScheduleRunHistory.STATUS_SUCCESS,
            started_at=datetime.now(timezone.utc),
        )

        mock_session.add.assert_called_once()

    @pytest.mark.asyncio
    async def test_log_run_history_without_schedule_id_does_nothing(self):
        """Test logging skipped when schedule_id is None."""
        mock_session = AsyncMock()
        mock_session.add = MagicMock()

        await _log_run_history(
            session=mock_session,
            schedule_id=None,
            podcast_id=1,
            episode_id=500,
            status=ScheduleRunHistory.STATUS_SUCCESS,
            started_at=datetime.now(timezone.utc),
        )

        mock_session.add.assert_not_called()

    @pytest.mark.asyncio
    async def test_log_run_history_with_error_message(self):
        """Test logging run history with error message."""
        mock_session = AsyncMock()
        mock_session.add = MagicMock()

        await _log_run_history(
            session=mock_session,
            schedule_id=100,
            podcast_id=1,
            episode_id=None,
            status=ScheduleRunHistory.STATUS_FAILED,
            started_at=datetime.now(timezone.utc),
            error_message="Connection timeout",
        )

        mock_session.add.assert_called_once()
        # Verify the run history was created with error_message
        call_args = mock_session.add.call_args[0][0]
        assert call_args.error_message == "Connection timeout"

    @pytest.mark.asyncio
    async def test_log_run_history_with_quota_info(self):
        """Test logging run history with quota info."""
        mock_session = AsyncMock()
        mock_session.add = MagicMock()

        await _log_run_history(
            session=mock_session,
            schedule_id=100,
            podcast_id=1,
            episode_id=None,
            status=ScheduleRunHistory.STATUS_SKIPPED_QUOTA,
            started_at=datetime.now(timezone.utc),
            quota_info={"required_minutes": 15, "available_minutes": 5},
        )

        mock_session.add.assert_called_once()
        call_args = mock_session.add.call_args[0][0]
        assert call_args.quota_info == {"required_minutes": 15, "available_minutes": 5}


class TestSendQuotaInsufficientEmail:
    """Tests for _send_quota_insufficient_email helper function."""

    @pytest.mark.asyncio
    async def test_send_email_when_user_exists_and_opted_in(self):
        """Test email is sent when user exists and has preference enabled."""
        mock_session = AsyncMock()

        mock_user = MagicMock()
        mock_user.email = "user@example.com"
        mock_session.get.return_value = mock_user

        # User preferences allow email
        mock_prefs = MagicMock()
        mock_prefs.email_on_quota_insufficient = True
        mock_prefs_result = MagicMock()
        mock_prefs_result.scalar_one_or_none.return_value = mock_prefs
        mock_session.execute.return_value = mock_prefs_result

        with patch("app.tasks.episode_tasks.email_alerting") as mock_alerting:
            mock_alerting.send_alert = AsyncMock()

            await _send_quota_insufficient_email(
                session=mock_session,
                user_id=10,
                podcast_title="My Podcast",
                required_minutes=15,
                available_minutes=5,
            )

            mock_alerting.send_alert.assert_called_once()

    @pytest.mark.asyncio
    async def test_no_email_when_user_not_found(self):
        """Test no email sent when user is not found."""
        mock_session = AsyncMock()
        mock_session.get.return_value = None

        with patch("app.tasks.episode_tasks.email_alerting") as mock_alerting:
            mock_alerting.send_alert = AsyncMock()

            await _send_quota_insufficient_email(
                session=mock_session,
                user_id=10,
                podcast_title="My Podcast",
                required_minutes=15,
                available_minutes=5,
            )

            mock_alerting.send_alert.assert_not_called()

    @pytest.mark.asyncio
    async def test_no_email_when_user_opted_out(self):
        """Test no email sent when user has opted out."""
        mock_session = AsyncMock()

        mock_user = MagicMock()
        mock_user.email = "user@example.com"
        mock_session.get.return_value = mock_user

        # User preferences disallow email
        mock_prefs = MagicMock()
        mock_prefs.email_on_quota_insufficient = False
        mock_prefs_result = MagicMock()
        mock_prefs_result.scalar_one_or_none.return_value = mock_prefs
        mock_session.execute.return_value = mock_prefs_result

        with patch("app.tasks.episode_tasks.email_alerting") as mock_alerting:
            mock_alerting.send_alert = AsyncMock()

            await _send_quota_insufficient_email(
                session=mock_session,
                user_id=10,
                podcast_title="My Podcast",
                required_minutes=15,
                available_minutes=5,
            )

            mock_alerting.send_alert.assert_not_called()


class TestSendSchedulePausedEmail:
    """Tests for _send_schedule_paused_email helper function."""

    @pytest.mark.asyncio
    async def test_no_email_when_user_id_is_none(self):
        """Test no email sent when user_id is None."""
        mock_session = AsyncMock()

        with patch("app.tasks.episode_tasks.email_alerting") as mock_alerting:
            mock_alerting.send_alert = AsyncMock()

            await _send_schedule_paused_email(
                session=mock_session,
                user_id=None,
                podcast_title="My Podcast",
                error_message="Error occurred",
                podcast_id=1,
            )

            mock_alerting.send_alert.assert_not_called()

    @pytest.mark.asyncio
    async def test_send_email_when_user_opted_in(self):
        """Test email is sent when user has preference enabled."""
        mock_session = AsyncMock()

        mock_user = MagicMock()
        mock_user.email = "user@example.com"
        mock_session.get.return_value = mock_user

        mock_prefs = MagicMock()
        mock_prefs.email_on_schedule_paused = True
        mock_prefs_result = MagicMock()
        mock_prefs_result.scalar_one_or_none.return_value = mock_prefs
        mock_session.execute.return_value = mock_prefs_result

        with patch("app.tasks.episode_tasks.email_alerting") as mock_alerting:
            mock_alerting.send_alert = AsyncMock()

            await _send_schedule_paused_email(
                session=mock_session,
                user_id=10,
                podcast_title="My Podcast",
                error_message="Persistent database error",
                podcast_id=1,
            )

            mock_alerting.send_alert.assert_called_once()

    @pytest.mark.asyncio
    async def test_no_email_when_user_not_found(self):
        """Test no email sent when user is not found."""
        mock_session = AsyncMock()
        mock_session.get.return_value = None

        with patch("app.tasks.episode_tasks.email_alerting") as mock_alerting:
            mock_alerting.send_alert = AsyncMock()

            await _send_schedule_paused_email(
                session=mock_session,
                user_id=10,
                podcast_title="My Podcast",
                error_message="Error",
                podcast_id=1,
            )

            mock_alerting.send_alert.assert_not_called()

    @pytest.mark.asyncio
    async def test_no_email_when_user_opted_out(self):
        """Test no email sent when user has opted out."""
        mock_session = AsyncMock()

        mock_user = MagicMock()
        mock_session.get.return_value = mock_user

        mock_prefs = MagicMock()
        mock_prefs.email_on_schedule_paused = False
        mock_prefs_result = MagicMock()
        mock_prefs_result.scalar_one_or_none.return_value = mock_prefs
        mock_session.execute.return_value = mock_prefs_result

        with patch("app.tasks.episode_tasks.email_alerting") as mock_alerting:
            mock_alerting.send_alert = AsyncMock()

            await _send_schedule_paused_email(
                session=mock_session,
                user_id=10,
                podcast_title="My Podcast",
                error_message="Error",
                podcast_id=1,
            )

            mock_alerting.send_alert.assert_not_called()


class TestGenerateEpisodeContentTask:
    """Tests for generate_episode_content_task."""

    @pytest.mark.asyncio
    async def test_missing_episode_id_raises_error(self):
        """Test missing episode_id in payload raises ValueError."""
        from app.tasks.episode_tasks import generate_episode_content_task

        payload = {}

        with pytest.raises(ValueError, match="episode_id is required"):
            await generate_episode_content_task(payload)

    @pytest.mark.asyncio
    async def test_episode_not_found_raises(self):
        """Missing episode raises so the queue worker logs a real failure."""
        from app.tasks.episode_tasks import generate_episode_content_task

        mock_session = AsyncMock()
        # Mock session.execute to return result with None from scalar_one_or_none
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_result)

        mock_service = AsyncMock()

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.EpisodeService", return_value=mock_service):
                with pytest.raises(RuntimeError, match="not found"):
                    await generate_episode_content_task({"episode_id": 999})

    @pytest.mark.asyncio
    async def test_successful_content_generation(self):
        """Test successful episode content generation."""
        from app.tasks.episode_tasks import generate_episode_content_task

        mock_session = AsyncMock()

        mock_episode = MagicMock()
        mock_episode.episode_id = 500
        mock_episode.podcast_id = 1
        mock_episode.status = "generating_content"
        mock_episode.podcast = MagicMock(title="Test Podcast", content_areas=[])

        # Mock session.execute to return episode
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute = AsyncMock(return_value=mock_result)

        mock_service = AsyncMock()
        mock_service.transition_state.return_value = mock_episode
        mock_service.select_and_associate_articles.return_value = {"selected_count": 10}
        mock_service.get_llm_config_for_classification = AsyncMock(return_value=1)
        mock_service.ensure_classified_articles = AsyncMock(return_value={"status": "completed"})

        mock_task_service = AsyncMock()
        mock_task_service.enqueue.return_value = "task-123"

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.EpisodeService", return_value=mock_service):
                with patch("app.tasks.episode_tasks.episode_context"):
                    with patch("app.tasks.episode_tasks.track_stage"):
                        with patch(
                            "app.services.task_queue_service.TaskQueueService",
                            return_value=mock_task_service,
                        ):
                            result = await generate_episode_content_task({"episode_id": 500})

        assert result["status"] == "success"
        assert result["episode_id"] == 500

    @pytest.mark.asyncio
    async def test_invalid_transition_propagates(self):
        """InvalidTransitionError propagates so the queue worker can fail the task."""
        from app.tasks.episode_tasks import generate_episode_content_task
        from app.services.episode_state_machine import InvalidTransitionError

        mock_session = AsyncMock()

        mock_episode = MagicMock()
        mock_episode.episode_id = 500
        mock_episode.podcast_id = 1
        mock_episode.podcast = MagicMock(title="Test Podcast", content_areas=[])

        # Mock session.execute to return episode
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute = AsyncMock(return_value=mock_result)

        mock_service = AsyncMock()
        mock_service.transition_state.side_effect = InvalidTransitionError(
            "pending", "generating_audio", "Cannot skip states"
        )

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.EpisodeService", return_value=mock_service):
                with patch("app.tasks.episode_tasks.episode_context"):
                    with patch("app.tasks.episode_tasks.track_stage"):
                        with pytest.raises(InvalidTransitionError):
                            await generate_episode_content_task({"episode_id": 500})

    @pytest.mark.asyncio
    async def test_exception_sends_alert_and_raises(self):
        """Generic exception sends alert AND raises so the queue records the error."""
        from app.tasks.episode_tasks import generate_episode_content_task

        mock_session = AsyncMock()

        mock_episode = MagicMock()
        mock_episode.episode_id = 500
        mock_episode.podcast_id = 1
        mock_episode.podcast = MagicMock(title="Test Podcast", content_areas=[])

        # Mock session.execute to return episode
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute = AsyncMock(return_value=mock_result)

        mock_service = AsyncMock()
        mock_service.transition_state.side_effect = Exception("Database error")

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.EpisodeService", return_value=mock_service):
                with patch("app.tasks.episode_tasks.episode_context"):
                    with patch("app.tasks.episode_tasks.track_stage"):
                        with patch("app.tasks.episode_tasks.email_alerting") as mock_alerting:
                            mock_alerting.send_alert = AsyncMock()
                            with pytest.raises(Exception, match="Database error"):
                                await generate_episode_content_task({"episode_id": 500})

        mock_alerting.send_alert.assert_called_once()


class TestTransitionEpisodeStateTask:
    """Tests for transition_episode_state_task."""

    @pytest.mark.asyncio
    async def test_successful_transition(self):
        """Test successful state transition."""
        from app.tasks.episode_tasks import transition_episode_state_task

        mock_session = AsyncMock()

        mock_episode = MagicMock()
        mock_episode.episode_id = 500
        mock_episode.status = "generating_audio"

        mock_service = AsyncMock()
        mock_service.transition_state.return_value = mock_episode

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.EpisodeService", return_value=mock_service):
                result = await transition_episode_state_task(
                    episode_id=500, new_state="generating_audio"
                )

        assert result["status"] == "success"
        assert result["episode_id"] == 500
        assert result["current_state"] == "generating_audio"

    @pytest.mark.asyncio
    async def test_invalid_transition_returns_error(self):
        """Test invalid state transition returns error."""
        from app.tasks.episode_tasks import transition_episode_state_task
        from app.services.episode_state_machine import InvalidTransitionError

        mock_session = AsyncMock()

        mock_service = AsyncMock()
        mock_service.transition_state.side_effect = InvalidTransitionError(
            "pending", "completed", "Cannot skip states"
        )

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.EpisodeService", return_value=mock_service):
                result = await transition_episode_state_task(episode_id=500, new_state="completed")

        assert result["status"] == "error"

    @pytest.mark.asyncio
    async def test_exception_returns_error(self):
        """Test exception returns error response."""
        from app.tasks.episode_tasks import transition_episode_state_task

        mock_session = AsyncMock()

        mock_service = AsyncMock()
        mock_service.transition_state.side_effect = Exception("Database error")

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.EpisodeService", return_value=mock_service):
                result = await transition_episode_state_task(
                    episode_id=500, new_state="generating_audio"
                )

        assert result["status"] == "error"
        assert "Database error" in result["message"]


class TestDiscoverTopicsTask:
    """Tests for discover_topics_task."""

    @pytest.mark.asyncio
    async def test_missing_podcast_id_raises_error(self):
        """Test missing podcast_id raises ValueError."""
        from app.tasks.episode_tasks import discover_topics_task

        payload = {"episode_id": 500}

        with pytest.raises(ValueError, match="podcast_id and episode_id are required"):
            await discover_topics_task(payload)

    @pytest.mark.asyncio
    async def test_missing_episode_id_raises_error(self):
        """Test missing episode_id raises ValueError."""
        from app.tasks.episode_tasks import discover_topics_task

        payload = {"podcast_id": 1}

        with pytest.raises(ValueError, match="podcast_id and episode_id are required"):
            await discover_topics_task(payload)

    @pytest.mark.asyncio
    async def test_episode_not_found_raises_error(self):
        """Test episode not found raises ValueError."""
        from app.tasks.episode_tasks import discover_topics_task

        mock_session = AsyncMock()
        # Mock session.execute to return result with None from scalar_one_or_none
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_result)

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session

            with pytest.raises(ValueError, match="Episode 999 not found"):
                await discover_topics_task({"podcast_id": 1, "episode_id": 999})


class TestGenerateEpisodeScriptsTask:
    """Tests for generate_episode_scripts_task."""

    @pytest.mark.asyncio
    async def test_missing_episode_id_raises_error(self):
        """Test missing episode_id raises ValueError."""
        from app.tasks.episode_tasks import generate_episode_scripts_task

        payload = {}

        with pytest.raises(ValueError, match="episode_id is required"):
            await generate_episode_scripts_task(payload)


class TestScheduledEpisodeCreationSuccessPath:
    """Tests for scheduled_episode_creation_task success path."""

    @pytest.fixture
    def mock_podcast(self):
        """Create a mock podcast."""
        podcast = MagicMock()
        podcast.podcast_id = 1
        podcast.title = "Test Podcast"
        podcast.target_duration_minutes = 15
        podcast.get_calculated_duration_minutes = MagicMock(return_value=15)
        podcast.status = "active"
        podcast.read_only = False
        return podcast

    @pytest.fixture
    def mock_user_podcast(self):
        """Create a mock user-podcast association."""
        user_podcast = MagicMock()
        user_podcast.user_id = 10
        user_podcast.role = "owner"
        return user_podcast

    @pytest.fixture
    def base_payload(self):
        """Base payload for scheduled_episode_creation task."""
        return {
            "podcast_id": 1,
            "schedule_id": 100,
            "scheduled_time": "09:00",
            "trigger": "scheduled",
            "user_timezone": "UTC",
        }

    @pytest.mark.asyncio
    async def test_successful_episode_creation(self, mock_podcast, mock_user_podcast, base_payload):
        """Test successful episode creation returns success response."""
        mock_session = AsyncMock()
        mock_session.add = MagicMock()
        mock_session.commit = AsyncMock()

        # Setup session.get to return podcast or schedule based on what's requested
        def mock_get(model, id_val):
            if id_val == 1:  # podcast_id
                return mock_podcast
            elif id_val == 100:  # schedule_id
                mock_schedule = MagicMock()
                mock_schedule.record_success = MagicMock()
                return mock_schedule
            return None

        mock_session.get = AsyncMock(side_effect=mock_get)

        # Mock owner lookup
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user_podcast
        mock_session.execute.return_value = mock_result

        # Mock quota check to allow
        mock_quota_service = AsyncMock()
        mock_quota_service.can_generate_episode.return_value = {
            "allowed": True,
            "available_minutes": 100,
        }
        mock_tier_service = AsyncMock()

        # Mock episode service
        mock_episode_service = AsyncMock()
        mock_episode_service.trigger_episode_generation.return_value = {"episode_id": 500}

        # Mock task queue service
        mock_task_queue = AsyncMock()
        mock_task_queue.enqueue.return_value = "task-123"

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.services.quota_service.QuotaService", return_value=mock_quota_service):
                with patch("app.services.tier_service.TierService", return_value=mock_tier_service):
                    with patch(
                        "app.tasks.episode_tasks.EpisodeService", return_value=mock_episode_service
                    ):
                        with patch(
                            "app.services.task_queue_service.TaskQueueService",
                            return_value=mock_task_queue,
                        ):
                            result = await scheduled_episode_creation_task(base_payload)

        assert result["status"] == "success"
        assert result["episode_id"] == 500
        assert result["podcast_id"] == 1

    @pytest.mark.asyncio
    async def test_exception_handling_logs_failure_and_raises(
        self, mock_podcast, mock_user_podcast, base_payload
    ):
        """Exception during task logs failure, sends alert, and re-raises."""
        mock_session = AsyncMock()
        mock_session.add = MagicMock()
        mock_session.commit = AsyncMock()

        # Setup session.get to return podcast, then schedule for failure recording
        def mock_get(model, id_val):
            if id_val == 1:  # podcast_id
                return mock_podcast
            elif id_val == 100:  # schedule_id
                mock_schedule = MagicMock()
                mock_schedule.record_failure = MagicMock(return_value=False)
                mock_schedule.consecutive_failures = 1
                return mock_schedule
            return None

        mock_session.get = AsyncMock(side_effect=mock_get)

        # Mock owner lookup
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user_podcast
        mock_session.execute.return_value = mock_result

        # Mock quota check to allow
        mock_quota_service = AsyncMock()
        mock_quota_service.can_generate_episode.return_value = {
            "allowed": True,
            "available_minutes": 100,
        }
        mock_tier_service = AsyncMock()

        # Mock episode service to raise exception
        mock_episode_service = AsyncMock()
        mock_episode_service.trigger_episode_generation.side_effect = Exception("Database error")

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.services.quota_service.QuotaService", return_value=mock_quota_service):
                with patch("app.services.tier_service.TierService", return_value=mock_tier_service):
                    with patch(
                        "app.tasks.episode_tasks.EpisodeService", return_value=mock_episode_service
                    ):
                        with patch("app.tasks.episode_tasks.email_alerting") as mock_alerting:
                            mock_alerting.send_alert = AsyncMock()
                            with pytest.raises(Exception, match="Database error"):
                                await scheduled_episode_creation_task(base_payload)

        mock_alerting.send_alert.assert_called_once()

    @pytest.mark.asyncio
    async def test_auto_pause_on_consecutive_failures(
        self, mock_podcast, mock_user_podcast, base_payload
    ):
        """Test schedule auto-pauses after consecutive failures."""
        mock_session = AsyncMock()
        mock_session.add = MagicMock()
        mock_session.commit = AsyncMock()

        mock_schedule = MagicMock()
        mock_schedule.record_failure = MagicMock(return_value=True)  # Triggers pause
        mock_schedule.consecutive_failures = 3
        mock_schedule.pause = MagicMock()

        # Setup session.get to return podcast, then schedule
        def mock_get(model, id_val):
            if id_val == 1:  # podcast_id
                return mock_podcast
            elif id_val == 100:  # schedule_id
                return mock_schedule
            return None

        mock_session.get = AsyncMock(side_effect=mock_get)

        # Mock owner lookup
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user_podcast
        mock_session.execute.return_value = mock_result

        # Mock quota check to allow
        mock_quota_service = AsyncMock()
        mock_quota_service.can_generate_episode.return_value = {
            "allowed": True,
            "available_minutes": 100,
        }
        mock_tier_service = AsyncMock()

        # Mock episode service to raise exception
        mock_episode_service = AsyncMock()
        mock_episode_service.trigger_episode_generation.side_effect = Exception("Persistent error")

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.services.quota_service.QuotaService", return_value=mock_quota_service):
                with patch("app.services.tier_service.TierService", return_value=mock_tier_service):
                    with patch(
                        "app.tasks.episode_tasks.EpisodeService", return_value=mock_episode_service
                    ):
                        with patch("app.tasks.episode_tasks.email_alerting") as mock_alerting:
                            mock_alerting.send_alert = AsyncMock()
                            with patch("app.tasks.episode_tasks.UserNotification") as mock_notif:
                                mock_notification = MagicMock()
                                mock_notification.user_id = 10
                                mock_notif.create_schedule_paused.return_value = mock_notification
                                with patch("app.tasks.episode_tasks._send_schedule_paused_email"):
                                    with pytest.raises(Exception, match="Persistent error"):
                                        await scheduled_episode_creation_task(base_payload)

        mock_schedule.pause.assert_called_once()


class TestScheduledEpisodeCreationStringScheduleId:
    """
    Regression tests for schedule_id type handling.

    The schedule_id comes from template expansion in TaskScheduler which converts
    it to a string (e.g., "{schedule_id}" -> "9"). The task must handle this
    string value correctly when writing to schedule_run_history table.

    Bug: schedule_id was passed as string to ScheduleRunHistory which expects
    an integer, causing PendingRollbackError on database insert.
    """

    @pytest.fixture
    def mock_podcast(self):
        """Create a mock podcast."""
        podcast = MagicMock()
        podcast.podcast_id = 1
        podcast.title = "Test Podcast"
        podcast.target_duration_minutes = 15
        podcast.get_calculated_duration_minutes = MagicMock(return_value=15)
        podcast.status = "active"
        podcast.read_only = False
        return podcast

    @pytest.fixture
    def mock_user_podcast(self):
        """Create a mock user-podcast association."""
        user_podcast = MagicMock()
        user_podcast.user_id = 10
        user_podcast.role = "owner"
        return user_podcast

    @pytest.fixture
    def string_schedule_id_payload(self):
        """
        Payload with schedule_id as STRING, mimicking production behavior.

        In production, TaskScheduler._expand_payload_template converts
        schedule_id to string: str(schedule_id) if schedule_id is not None else ""
        """
        return {
            "podcast_id": 1,
            "schedule_id": "100",  # STRING, not int - this is how production payloads look
            "scheduled_time": "09:00",
            "trigger": "scheduled",
            "user_timezone": "UTC",
        }

    @pytest.mark.asyncio
    async def test_string_schedule_id_converted_to_int_for_run_history(
        self, mock_podcast, mock_user_podcast, string_schedule_id_payload
    ):
        """
        Test schedule_id string is converted to int before writing to run history.

        Regression test: Without conversion, writing to schedule_run_history
        with string schedule_id causes:
        asyncpg.exceptions.DataError: invalid input for query argument $1:
        '100' ('str' object cannot be interpreted as an integer)
        """
        mock_session = AsyncMock()
        mock_session.add = MagicMock()
        mock_session.commit = AsyncMock()

        mock_schedule = MagicMock()
        mock_schedule.record_success = MagicMock()

        # Setup session.get to return podcast or schedule based on what's requested
        def mock_get(model, id_val):
            if id_val == 1:  # podcast_id
                return mock_podcast
            elif id_val == 100:  # schedule_id (as int after conversion)
                return mock_schedule
            return None

        mock_session.get = AsyncMock(side_effect=mock_get)

        # Mock owner lookup
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user_podcast
        mock_session.execute.return_value = mock_result

        # Mock quota check to allow
        mock_quota_service = AsyncMock()
        mock_quota_service.can_generate_episode.return_value = {
            "allowed": True,
            "available_minutes": 100,
        }
        mock_tier_service = AsyncMock()

        # Mock episode service
        mock_episode_service = AsyncMock()
        mock_episode_service.trigger_episode_generation.return_value = {"episode_id": 500}

        # Mock task queue service
        mock_task_queue = AsyncMock()
        mock_task_queue.enqueue.return_value = "task-123"

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.services.quota_service.QuotaService", return_value=mock_quota_service):
                with patch("app.services.tier_service.TierService", return_value=mock_tier_service):
                    with patch(
                        "app.tasks.episode_tasks.EpisodeService", return_value=mock_episode_service
                    ):
                        with patch(
                            "app.services.task_queue_service.TaskQueueService",
                            return_value=mock_task_queue,
                        ):
                            # This should NOT raise a type error
                            result = await scheduled_episode_creation_task(
                                string_schedule_id_payload
                            )

        # Task should complete successfully with string schedule_id
        assert result["status"] == "success"
        assert result["episode_id"] == 500

        # Verify run history was logged (session.add was called with ScheduleRunHistory)
        assert mock_session.add.called
        # Find the ScheduleRunHistory call
        for call in mock_session.add.call_args_list:
            obj = call[0][0]
            if hasattr(obj, "schedule_id"):
                # The schedule_id should be an integer, not a string
                assert isinstance(obj.schedule_id, int), (
                    f"schedule_id should be int, got {type(obj.schedule_id)}"
                )
                assert obj.schedule_id == 100

    @pytest.mark.asyncio
    async def test_string_schedule_id_in_failure_path(
        self, mock_podcast, mock_user_podcast, string_schedule_id_payload
    ):
        """
        Test schedule_id string is converted to int even in failure path.

        When episode creation fails, run history is still logged with the
        schedule_id. This must also handle string->int conversion.
        """
        mock_session = AsyncMock()
        mock_session.add = MagicMock()
        mock_session.commit = AsyncMock()

        mock_schedule = MagicMock()
        mock_schedule.record_failure = MagicMock(return_value=False)
        mock_schedule.consecutive_failures = 1

        # Setup session.get to return podcast or schedule based on what's requested
        def mock_get(model, id_val):
            if id_val == 1:  # podcast_id
                return mock_podcast
            elif id_val == 100:  # schedule_id (as int after conversion)
                return mock_schedule
            return None

        mock_session.get = AsyncMock(side_effect=mock_get)

        # Mock owner lookup
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user_podcast
        mock_session.execute.return_value = mock_result

        # Mock quota check to allow
        mock_quota_service = AsyncMock()
        mock_quota_service.can_generate_episode.return_value = {
            "allowed": True,
            "available_minutes": 100,
        }
        mock_tier_service = AsyncMock()

        # Mock episode service to fail
        mock_episode_service = AsyncMock()
        mock_episode_service.trigger_episode_generation.side_effect = Exception("Test error")

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.services.quota_service.QuotaService", return_value=mock_quota_service):
                with patch("app.services.tier_service.TierService", return_value=mock_tier_service):
                    with patch(
                        "app.tasks.episode_tasks.EpisodeService", return_value=mock_episode_service
                    ):
                        with patch("app.tasks.episode_tasks.email_alerting") as mock_alerting:
                            mock_alerting.send_alert = AsyncMock()
                            # The task now raises on real failures, but the run-history
                            # insert must still have happened with an integer schedule_id.
                            with pytest.raises(Exception, match="Test error"):
                                await scheduled_episode_creation_task(string_schedule_id_payload)

        # Verify run history was logged with integer schedule_id
        assert mock_session.add.called
        for call in mock_session.add.call_args_list:
            obj = call[0][0]
            if hasattr(obj, "schedule_id"):
                assert isinstance(obj.schedule_id, int), (
                    f"schedule_id should be int in failure path, got {type(obj.schedule_id)}"
                )

    @pytest.mark.asyncio
    async def test_none_schedule_id_handled_gracefully(self, mock_podcast, mock_user_podcast):
        """Test None schedule_id doesn't cause errors."""
        payload = {
            "podcast_id": 1,
            "schedule_id": None,  # Can be None for manual triggers
            "scheduled_time": "09:00",
            "trigger": "manual",
            "user_timezone": "UTC",
        }

        mock_session = AsyncMock()
        mock_session.add = MagicMock()
        mock_session.commit = AsyncMock()

        mock_session.get = AsyncMock(return_value=mock_podcast)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user_podcast
        mock_session.execute.return_value = mock_result

        mock_quota_service = AsyncMock()
        mock_quota_service.can_generate_episode.return_value = {
            "allowed": True,
            "available_minutes": 100,
        }
        mock_tier_service = AsyncMock()

        mock_episode_service = AsyncMock()
        mock_episode_service.trigger_episode_generation.return_value = {"episode_id": 500}

        mock_task_queue = AsyncMock()
        mock_task_queue.enqueue.return_value = "task-123"

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.services.quota_service.QuotaService", return_value=mock_quota_service):
                with patch("app.services.tier_service.TierService", return_value=mock_tier_service):
                    with patch(
                        "app.tasks.episode_tasks.EpisodeService", return_value=mock_episode_service
                    ):
                        with patch(
                            "app.services.task_queue_service.TaskQueueService",
                            return_value=mock_task_queue,
                        ):
                            result = await scheduled_episode_creation_task(payload)

        assert result["status"] == "success"
