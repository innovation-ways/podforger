"""
Unit tests for consumption tracking in audio_tasks.py.

These tests verify that consumption records are created when episodes
complete successfully, ensuring proper usage tracking for billing.

Target: 100% coverage for consumption tracking logic in audio pipeline.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.tasks.audio_tasks import execute_full_episode_audio_pipeline


class TestPipelineConsumptionTracking:
    """Tests for consumption tracking in execute_full_episode_audio_pipeline.

    These tests verify that consumption records are created when episodes
    complete successfully, ensuring proper usage tracking for billing.
    """

    @pytest.mark.asyncio
    async def test_consumption_tracked_on_successful_completion(self):
        """Test consumption is tracked when pipeline completes successfully."""
        # Arrange
        mock_session = AsyncMock()
        mock_episode_service = AsyncMock()
        mock_tier_service = AsyncMock()
        mock_usage_service = AsyncMock()

        # Mock episode with duration and podcast
        mock_podcast = MagicMock()
        mock_podcast.user_id = 64

        mock_episode = MagicMock()
        mock_episode.episode_id = 123
        mock_episode.audio_duration_seconds = 600  # 10 minutes
        mock_episode.podcast = mock_podcast
        mock_episode.episode_number = 1
        mock_episode.title = "Test Episode"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode

        # Configure execute to return episode on query
        mock_session.execute.return_value = mock_result

        payload = {"episode_id": 123}

        with patch("app.tasks.audio_tasks.execute_episode_audio_generation"):
            with patch("app.tasks.audio_tasks.execute_episode_processing"):
                with patch("app.tasks.audio_tasks.execute_episode_concatenation"):
                    with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
                        mock_maker.return_value.__aenter__.return_value = mock_session
                        with patch(
                            "app.services.episode_service.EpisodeService",
                            return_value=mock_episode_service,
                        ):
                            with patch(
                                "app.services.tier_service.TierService",
                                return_value=mock_tier_service,
                            ):
                                with patch(
                                    "app.services.usage_service.UsageService",
                                    return_value=mock_usage_service,
                                ):
                                    # Act
                                    await execute_full_episode_audio_pipeline(payload)

        # Assert - consumption tracked
        mock_usage_service.track_consumption.assert_called_once_with(
            user_id=64,
            episode_id=123,
            minutes=10.0,  # 600 seconds / 60
            description="Episode 1: Test Episode",
            episode_number=1,
        )

    @pytest.mark.asyncio
    async def test_consumption_not_tracked_without_duration(self):
        """Test consumption is NOT tracked when episode has no duration."""
        # Arrange
        mock_session = AsyncMock()
        mock_episode_service = AsyncMock()

        # Mock episode WITHOUT duration
        mock_podcast = MagicMock()
        mock_podcast.user_id = 64

        mock_episode = MagicMock()
        mock_episode.episode_id = 123
        mock_episode.audio_duration_seconds = None  # No duration
        mock_episode.podcast = mock_podcast

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        mock_usage_service = AsyncMock()
        payload = {"episode_id": 123}

        with patch("app.tasks.audio_tasks.execute_episode_audio_generation"):
            with patch("app.tasks.audio_tasks.execute_episode_processing"):
                with patch("app.tasks.audio_tasks.execute_episode_concatenation"):
                    with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
                        mock_maker.return_value.__aenter__.return_value = mock_session
                        with patch(
                            "app.services.episode_service.EpisodeService",
                            return_value=mock_episode_service,
                        ):
                            with patch(
                                "app.services.usage_service.UsageService",
                                return_value=mock_usage_service,
                            ):
                                # Act
                                await execute_full_episode_audio_pipeline(payload)

        # Assert - consumption NOT tracked
        mock_usage_service.track_consumption.assert_not_called()

    @pytest.mark.asyncio
    async def test_consumption_not_tracked_without_podcast(self):
        """Test consumption is NOT tracked when episode has no podcast relationship."""
        # Arrange
        mock_session = AsyncMock()
        mock_episode_service = AsyncMock()

        # Mock episode WITHOUT podcast
        mock_episode = MagicMock()
        mock_episode.episode_id = 123
        mock_episode.audio_duration_seconds = 600
        mock_episode.podcast = None  # No podcast

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        mock_usage_service = AsyncMock()
        payload = {"episode_id": 123}

        with patch("app.tasks.audio_tasks.execute_episode_audio_generation"):
            with patch("app.tasks.audio_tasks.execute_episode_processing"):
                with patch("app.tasks.audio_tasks.execute_episode_concatenation"):
                    with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
                        mock_maker.return_value.__aenter__.return_value = mock_session
                        with patch(
                            "app.services.episode_service.EpisodeService",
                            return_value=mock_episode_service,
                        ):
                            with patch(
                                "app.services.usage_service.UsageService",
                                return_value=mock_usage_service,
                            ):
                                # Act
                                await execute_full_episode_audio_pipeline(payload)

        # Assert - consumption NOT tracked
        mock_usage_service.track_consumption.assert_not_called()

    @pytest.mark.asyncio
    async def test_consumption_logs_warning_when_skipped(self):
        """Test warning is logged when consumption tracking is skipped."""
        # Arrange
        mock_session = AsyncMock()
        mock_episode_service = AsyncMock()
        mock_logger = MagicMock()

        # Mock episode without duration (consumption will be skipped)
        mock_episode = MagicMock()
        mock_episode.episode_id = 123
        mock_episode.audio_duration_seconds = None
        mock_episode.podcast = None

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        payload = {"episode_id": 123}

        with patch("app.tasks.audio_tasks.execute_episode_audio_generation"):
            with patch("app.tasks.audio_tasks.execute_episode_processing"):
                with patch("app.tasks.audio_tasks.execute_episode_concatenation"):
                    with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
                        mock_maker.return_value.__aenter__.return_value = mock_session
                        with patch(
                            "app.services.episode_service.EpisodeService",
                            return_value=mock_episode_service,
                        ):
                            with patch("app.tasks.audio_tasks.logger", mock_logger):
                                # Act
                                await execute_full_episode_audio_pipeline(payload)

        # Assert - warning logged
        warning_calls = [
            c
            for c in mock_logger.warning.call_args_list
            if "consumption_tracking_skipped" in str(c)
        ]
        assert len(warning_calls) > 0

    @pytest.mark.asyncio
    async def test_consumption_tracking_logs_success(self):
        """Test success is logged when consumption tracking succeeds."""
        # Arrange
        mock_session = AsyncMock()
        mock_episode_service = AsyncMock()
        mock_tier_service = AsyncMock()
        mock_usage_service = AsyncMock()
        mock_logger = MagicMock()

        mock_podcast = MagicMock()
        mock_podcast.user_id = 64

        mock_episode = MagicMock()
        mock_episode.episode_id = 123
        mock_episode.audio_duration_seconds = 1200  # 20 minutes
        mock_episode.podcast = mock_podcast
        mock_episode.episode_number = 5
        mock_episode.title = "Great Episode"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        payload = {"episode_id": 123}

        with patch("app.tasks.audio_tasks.execute_episode_audio_generation"):
            with patch("app.tasks.audio_tasks.execute_episode_processing"):
                with patch("app.tasks.audio_tasks.execute_episode_concatenation"):
                    with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
                        mock_maker.return_value.__aenter__.return_value = mock_session
                        with patch(
                            "app.services.episode_service.EpisodeService",
                            return_value=mock_episode_service,
                        ):
                            with patch(
                                "app.services.tier_service.TierService",
                                return_value=mock_tier_service,
                            ):
                                with patch(
                                    "app.services.usage_service.UsageService",
                                    return_value=mock_usage_service,
                                ):
                                    with patch("app.tasks.audio_tasks.logger", mock_logger):
                                        # Act
                                        await execute_full_episode_audio_pipeline(payload)

        # Assert - consumption logged
        consumption_logs = [
            c for c in mock_logger.info.call_args_list if "consumption_tracked" in str(c)
        ]
        assert len(consumption_logs) > 0

    @pytest.mark.asyncio
    async def test_consumption_calculates_minutes_correctly(self):
        """Test minutes are correctly calculated from seconds."""
        # Arrange
        mock_session = AsyncMock()
        mock_episode_service = AsyncMock()
        mock_tier_service = AsyncMock()
        mock_usage_service = AsyncMock()

        mock_podcast = MagicMock()
        mock_podcast.user_id = 64

        # 1234 seconds = 20.566... minutes
        mock_episode = MagicMock()
        mock_episode.episode_id = 123
        mock_episode.audio_duration_seconds = 1234
        mock_episode.podcast = mock_podcast
        mock_episode.episode_number = 1
        mock_episode.title = "Test"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        payload = {"episode_id": 123}

        with patch("app.tasks.audio_tasks.execute_episode_audio_generation"):
            with patch("app.tasks.audio_tasks.execute_episode_processing"):
                with patch("app.tasks.audio_tasks.execute_episode_concatenation"):
                    with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
                        mock_maker.return_value.__aenter__.return_value = mock_session
                        with patch(
                            "app.services.episode_service.EpisodeService",
                            return_value=mock_episode_service,
                        ):
                            with patch(
                                "app.services.tier_service.TierService",
                                return_value=mock_tier_service,
                            ):
                                with patch(
                                    "app.services.usage_service.UsageService",
                                    return_value=mock_usage_service,
                                ):
                                    # Act
                                    await execute_full_episode_audio_pipeline(payload)

        # Assert - minutes correctly calculated
        call_kwargs = mock_usage_service.track_consumption.call_args[1]
        expected_minutes = 1234 / 60.0  # ~20.567
        assert abs(call_kwargs["minutes"] - expected_minutes) < 0.001

    @pytest.mark.asyncio
    async def test_consumption_idempotent_on_repeat_call(self):
        """Test that consumption tracking is idempotent (UsageService handles this)."""
        # Arrange
        mock_session = AsyncMock()
        mock_episode_service = AsyncMock()
        mock_tier_service = AsyncMock()
        mock_usage_service = AsyncMock()

        # Mock existing usage record returned by track_consumption (idempotent)
        existing_record = MagicMock()
        existing_record.usage_record_id = 999
        mock_usage_service.track_consumption.return_value = existing_record

        mock_podcast = MagicMock()
        mock_podcast.user_id = 64

        mock_episode = MagicMock()
        mock_episode.episode_id = 123
        mock_episode.audio_duration_seconds = 600
        mock_episode.podcast = mock_podcast
        mock_episode.episode_number = 1
        mock_episode.title = "Test"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        payload = {"episode_id": 123}

        with patch("app.tasks.audio_tasks.execute_episode_audio_generation"):
            with patch("app.tasks.audio_tasks.execute_episode_processing"):
                with patch("app.tasks.audio_tasks.execute_episode_concatenation"):
                    with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
                        mock_maker.return_value.__aenter__.return_value = mock_session
                        with patch(
                            "app.services.episode_service.EpisodeService",
                            return_value=mock_episode_service,
                        ):
                            with patch(
                                "app.services.tier_service.TierService",
                                return_value=mock_tier_service,
                            ):
                                with patch(
                                    "app.services.usage_service.UsageService",
                                    return_value=mock_usage_service,
                                ):
                                    # Act - call twice
                                    await execute_full_episode_audio_pipeline(payload)
                                    await execute_full_episode_audio_pipeline(payload)

        # Assert - track_consumption called twice, but UsageService handles idempotency
        assert mock_usage_service.track_consumption.call_count == 2

    @pytest.mark.asyncio
    async def test_consumption_truncates_long_title(self):
        """Test that long titles are truncated in description."""
        # Arrange
        mock_session = AsyncMock()
        mock_episode_service = AsyncMock()
        mock_tier_service = AsyncMock()
        mock_usage_service = AsyncMock()

        mock_podcast = MagicMock()
        mock_podcast.user_id = 64

        # Long title (> 50 chars)
        long_title = "A" * 100  # 100 characters

        mock_episode = MagicMock()
        mock_episode.episode_id = 123
        mock_episode.audio_duration_seconds = 600
        mock_episode.podcast = mock_podcast
        mock_episode.episode_number = 1
        mock_episode.title = long_title

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        payload = {"episode_id": 123}

        with patch("app.tasks.audio_tasks.execute_episode_audio_generation"):
            with patch("app.tasks.audio_tasks.execute_episode_processing"):
                with patch("app.tasks.audio_tasks.execute_episode_concatenation"):
                    with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
                        mock_maker.return_value.__aenter__.return_value = mock_session
                        with patch(
                            "app.services.episode_service.EpisodeService",
                            return_value=mock_episode_service,
                        ):
                            with patch(
                                "app.services.tier_service.TierService",
                                return_value=mock_tier_service,
                            ):
                                with patch(
                                    "app.services.usage_service.UsageService",
                                    return_value=mock_usage_service,
                                ):
                                    # Act
                                    await execute_full_episode_audio_pipeline(payload)

        # Assert - description should have truncated title
        call_kwargs = mock_usage_service.track_consumption.call_args[1]
        # Title should be truncated to 50 chars: "A" * 50
        assert call_kwargs["description"] == f"Episode 1: {'A' * 50}"

    @pytest.mark.asyncio
    async def test_consumption_handles_untitled_episode(self):
        """Test that Untitled episodes are handled correctly."""
        # Arrange
        mock_session = AsyncMock()
        mock_episode_service = AsyncMock()
        mock_tier_service = AsyncMock()
        mock_usage_service = AsyncMock()

        mock_podcast = MagicMock()
        mock_podcast.user_id = 64

        mock_episode = MagicMock()
        mock_episode.episode_id = 123
        mock_episode.audio_duration_seconds = 600
        mock_episode.podcast = mock_podcast
        mock_episode.episode_number = 1
        mock_episode.title = None  # No title

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        payload = {"episode_id": 123}

        with patch("app.tasks.audio_tasks.execute_episode_audio_generation"):
            with patch("app.tasks.audio_tasks.execute_episode_processing"):
                with patch("app.tasks.audio_tasks.execute_episode_concatenation"):
                    with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
                        mock_maker.return_value.__aenter__.return_value = mock_session
                        with patch(
                            "app.services.episode_service.EpisodeService",
                            return_value=mock_episode_service,
                        ):
                            with patch(
                                "app.services.tier_service.TierService",
                                return_value=mock_tier_service,
                            ):
                                with patch(
                                    "app.services.usage_service.UsageService",
                                    return_value=mock_usage_service,
                                ):
                                    # Act
                                    await execute_full_episode_audio_pipeline(payload)

        # Assert - description should use "Untitled"
        call_kwargs = mock_usage_service.track_consumption.call_args[1]
        assert call_kwargs["description"] == "Episode 1: Untitled"
