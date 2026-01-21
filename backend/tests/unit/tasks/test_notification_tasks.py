"""
Unit tests for notification_tasks.py - Notification Task Executors.

Tests the send_episode_notification_task implementation that sends
in-app and email notifications when episodes complete.

Target: 80%+ coverage
"""

import pytest
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

from app.tasks.notification_tasks import send_episode_notification_task


class TestSendEpisodeNotificationTask:
    """Tests for send_episode_notification_task."""

    @pytest.mark.asyncio
    async def test_successful_notification_with_all_arguments(self):
        """Test successful notification sends all required arguments to service."""
        payload = {
            "episode_id": 123,
            "user_id": 456,
            "podcast_id": 789,
        }

        # Mock episode
        mock_episode = MagicMock()
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 789
        mock_episode.status = "completed"
        mock_episode.title = "Test Episode Title"

        # Mock podcast
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 789
        mock_podcast.title = "Test Podcast Title"

        # Mock session
        mock_session = AsyncMock()
        mock_session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])

        # Mock notification service
        mock_service = AsyncMock()

        with patch("app.tasks.notification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.notification_tasks.EpisodeNotificationService",
                return_value=mock_service,
            ):
                result = await send_episode_notification_task(payload)

        # Verify service was called with all required arguments
        mock_service.notify_episode_completed.assert_called_once_with(
            user_id=456,
            podcast_id=789,
            podcast_title="Test Podcast Title",
            episode_id=123,
            episode_title="Test Episode Title",
        )

        assert result["status"] == "success"
        assert result["episode_id"] == 123
        assert result["user_id"] == 456

    @pytest.mark.asyncio
    async def test_episode_title_fallback_when_none(self):
        """Test episode title uses fallback when episode.title is None."""
        payload = {
            "episode_id": 100,
            "user_id": 200,
            "podcast_id": 300,
        }

        # Mock episode with no title
        mock_episode = MagicMock()
        mock_episode.episode_id = 100
        mock_episode.podcast_id = 300
        mock_episode.status = "completed"
        mock_episode.title = None  # No title

        # Mock podcast
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 300
        mock_podcast.title = "My Podcast"

        mock_session = AsyncMock()
        mock_session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])

        mock_service = AsyncMock()

        with patch("app.tasks.notification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.notification_tasks.EpisodeNotificationService",
                return_value=mock_service,
            ):
                result = await send_episode_notification_task(payload)

        # Verify fallback title is used
        mock_service.notify_episode_completed.assert_called_once()
        call_args = mock_service.notify_episode_completed.call_args
        assert call_args.kwargs["episode_title"] == "Episode 100"
        assert result["status"] == "success"

    @pytest.mark.asyncio
    async def test_missing_episode_id_raises_error(self):
        """Test missing episode_id raises ValueError."""
        payload = {
            "user_id": 456,
            "podcast_id": 789,
        }

        with pytest.raises(ValueError, match="episode_id and user_id are required"):
            await send_episode_notification_task(payload)

    @pytest.mark.asyncio
    async def test_missing_user_id_raises_error(self):
        """Test missing user_id raises ValueError."""
        payload = {
            "episode_id": 123,
            "podcast_id": 789,
        }

        with pytest.raises(ValueError, match="episode_id and user_id are required"):
            await send_episode_notification_task(payload)

    @pytest.mark.asyncio
    async def test_missing_both_ids_raises_error(self):
        """Test missing both episode_id and user_id raises ValueError."""
        payload = {"podcast_id": 789}

        with pytest.raises(ValueError, match="episode_id and user_id are required"):
            await send_episode_notification_task(payload)

    @pytest.mark.asyncio
    async def test_episode_not_found_returns_error(self):
        """Test returns error when episode doesn't exist."""
        payload = {
            "episode_id": 999,
            "user_id": 456,
        }

        mock_session = AsyncMock()
        mock_session.get = AsyncMock(return_value=None)  # Episode not found

        with patch("app.tasks.notification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            result = await send_episode_notification_task(payload)

        assert result["status"] == "error"
        assert result["message"] == "Episode not found"

    @pytest.mark.asyncio
    async def test_episode_not_completed_returns_skipped(self):
        """Test returns skipped when episode is not in completed status."""
        payload = {
            "episode_id": 123,
            "user_id": 456,
        }

        mock_episode = MagicMock()
        mock_episode.episode_id = 123
        mock_episode.status = "generating_audio"  # Not completed

        mock_session = AsyncMock()
        mock_session.get = AsyncMock(return_value=mock_episode)

        with patch("app.tasks.notification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            result = await send_episode_notification_task(payload)

        assert result["status"] == "skipped"
        assert result["message"] == "Episode not completed"

    @pytest.mark.asyncio
    async def test_podcast_not_found_returns_error(self):
        """Test returns error when podcast doesn't exist."""
        payload = {
            "episode_id": 123,
            "user_id": 456,
        }

        mock_episode = MagicMock()
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 999
        mock_episode.status = "completed"

        mock_session = AsyncMock()
        # First call returns episode, second returns None (podcast not found)
        mock_session.get = AsyncMock(side_effect=[mock_episode, None])

        with patch("app.tasks.notification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            result = await send_episode_notification_task(payload)

        assert result["status"] == "error"
        assert result["message"] == "Podcast not found"

    @pytest.mark.asyncio
    async def test_various_episode_statuses_skipped(self):
        """Test various non-completed statuses are skipped."""
        non_completed_statuses = [
            "pending",
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
            "failed",
        ]

        for status in non_completed_statuses:
            payload = {
                "episode_id": 123,
                "user_id": 456,
            }

            mock_episode = MagicMock()
            mock_episode.episode_id = 123
            mock_episode.status = status

            mock_session = AsyncMock()
            mock_session.get = AsyncMock(return_value=mock_episode)

            with patch("app.tasks.notification_tasks.async_session_maker") as mock_maker:
                mock_maker.return_value.__aenter__.return_value = mock_session
                result = await send_episode_notification_task(payload)

            assert result["status"] == "skipped", f"Status {status} should be skipped"
            assert result["message"] == "Episode not completed"

    @pytest.mark.asyncio
    async def test_result_contains_sent_at_timestamp(self):
        """Test successful result contains sent_at timestamp."""
        payload = {
            "episode_id": 123,
            "user_id": 456,
        }

        mock_episode = MagicMock()
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 789
        mock_episode.status = "completed"
        mock_episode.title = "Test Episode"

        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 789
        mock_podcast.title = "Test Podcast"

        mock_session = AsyncMock()
        mock_session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])

        mock_service = AsyncMock()

        with patch("app.tasks.notification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.notification_tasks.EpisodeNotificationService",
                return_value=mock_service,
            ):
                result = await send_episode_notification_task(payload)

        assert "sent_at" in result
        # Verify it's a valid ISO timestamp
        datetime.fromisoformat(result["sent_at"].replace("Z", "+00:00"))

    @pytest.mark.asyncio
    async def test_notification_service_receives_session(self):
        """Test notification service is initialized with database session."""
        payload = {
            "episode_id": 123,
            "user_id": 456,
        }

        mock_episode = MagicMock()
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 789
        mock_episode.status = "completed"
        mock_episode.title = "Test"

        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 789
        mock_podcast.title = "Test"

        mock_session = AsyncMock()
        mock_session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])

        with patch("app.tasks.notification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.notification_tasks.EpisodeNotificationService"
            ) as MockService:
                mock_service_instance = AsyncMock()
                MockService.return_value = mock_service_instance

                await send_episode_notification_task(payload)

                # Verify service was created with session
                MockService.assert_called_once_with(mock_session)

    @pytest.mark.asyncio
    async def test_podcast_id_in_payload_not_used_directly(self):
        """Test podcast_id from payload is not used - fetched from episode instead."""
        payload = {
            "episode_id": 123,
            "user_id": 456,
            "podcast_id": 999,  # Different from episode's podcast_id
        }

        mock_episode = MagicMock()
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 789  # Episode's actual podcast_id
        mock_episode.status = "completed"
        mock_episode.title = "Test Episode"

        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 789
        mock_podcast.title = "Correct Podcast"

        mock_session = AsyncMock()
        mock_session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])

        mock_service = AsyncMock()

        with patch("app.tasks.notification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.notification_tasks.EpisodeNotificationService",
                return_value=mock_service,
            ):
                await send_episode_notification_task(payload)

        # Verify podcast_id from episode is used, not from payload
        call_args = mock_service.notify_episode_completed.call_args
        assert call_args.kwargs["podcast_id"] == 789  # From episode, not 999 from payload
