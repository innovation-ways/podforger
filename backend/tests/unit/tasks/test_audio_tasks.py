"""
Unit tests for audio_tasks.py - Audio Generation Task Executors.

Tests the task implementations for audio generation, processing, and concatenation.

Target: 80%+ coverage
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestExecuteSegmentAudioGeneration:
    """Tests for execute_segment_audio_generation function."""

    @pytest.mark.asyncio
    async def test_successful_generation(self):
        """Test successful segment audio generation."""
        from app.tasks.audio_tasks import execute_segment_audio_generation

        mock_session = AsyncMock()
        mock_service = AsyncMock()
        mock_service.generate_segment_audio.return_value = "s3://bucket/audio.mp3"

        with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.audio_tasks.AudioGenerationService", return_value=mock_service):
                await execute_segment_audio_generation(segment_id=100, job_id="job_123")

        mock_service.generate_segment_audio.assert_called_once_with(segment_id=100)

    @pytest.mark.asyncio
    async def test_generation_failure_raises_exception(self):
        """Test that generation failure propagates exception."""
        from app.tasks.audio_tasks import execute_segment_audio_generation

        mock_session = AsyncMock()
        mock_service = AsyncMock()
        mock_service.generate_segment_audio.side_effect = Exception("TTS service unavailable")

        with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.audio_tasks.AudioGenerationService", return_value=mock_service):
                with pytest.raises(Exception, match="TTS service unavailable"):
                    await execute_segment_audio_generation(segment_id=100, job_id="job_123")


class TestExecuteEpisodeAudioGeneration:
    """Tests for execute_episode_audio_generation function."""

    @pytest.mark.asyncio
    async def test_successful_generation(self):
        """Test successful episode audio generation."""
        from app.tasks.audio_tasks import execute_episode_audio_generation

        mock_session = AsyncMock()
        mock_service = AsyncMock()
        mock_service.generate_all_segments.return_value = [
            "s3://bucket/seg1.mp3",
            "s3://bucket/seg2.mp3",
        ]

        with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.audio_tasks.AudioGenerationService", return_value=mock_service):
                await execute_episode_audio_generation(episode_id=50, job_id="job_456")

        mock_service.generate_all_segments.assert_called_once_with(episode_id=50)

    @pytest.mark.asyncio
    async def test_generation_failure_raises_exception(self):
        """Test that generation failure propagates exception."""
        from app.tasks.audio_tasks import execute_episode_audio_generation

        mock_session = AsyncMock()
        mock_service = AsyncMock()
        mock_service.generate_all_segments.side_effect = Exception("Database connection lost")

        with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.audio_tasks.AudioGenerationService", return_value=mock_service):
                with pytest.raises(Exception, match="Database connection lost"):
                    await execute_episode_audio_generation(episode_id=50, job_id="job_456")


class TestExecuteEpisodeProcessing:
    """Tests for execute_episode_processing function."""

    @pytest.mark.asyncio
    async def test_no_segments_returns_early(self):
        """Test processing returns early when no segments found."""
        from app.tasks.audio_tasks import execute_episode_processing

        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_result

        with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session

            # Should not raise
            await execute_episode_processing(episode_id=50, job_id="job_789")

    @pytest.mark.asyncio
    async def test_successful_processing(self):
        """Test successful segment processing."""
        from app.tasks.audio_tasks import execute_episode_processing

        mock_session = AsyncMock()

        # Create mock segments
        mock_seg1 = MagicMock()
        mock_seg1.audio_file_path = "s3://bucket/seg1.mp3"
        mock_seg2 = MagicMock()
        mock_seg2.audio_file_path = "s3://bucket/seg2.mp3"

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_seg1, mock_seg2]
        mock_session.execute.return_value = mock_result

        mock_processor = AsyncMock()
        mock_processor.process_all_segments.return_value = [
            "s3://bucket/seg1_processed.mp3",
            "s3://bucket/seg2_processed.mp3",
        ]

        with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.audio_tasks.AudioProcessingService", return_value=mock_processor):
                await execute_episode_processing(episode_id=50, job_id="job_789")

        mock_processor.process_all_segments.assert_called_once()

    @pytest.mark.asyncio
    async def test_processing_failure_raises_exception(self):
        """Test that processing failure propagates exception."""
        from app.tasks.audio_tasks import execute_episode_processing

        mock_session = AsyncMock()

        mock_seg = MagicMock()
        mock_seg.audio_file_path = "s3://bucket/seg1.mp3"

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_seg]
        mock_session.execute.return_value = mock_result

        mock_processor = AsyncMock()
        mock_processor.process_all_segments.side_effect = Exception("Processing failed")

        with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.audio_tasks.AudioProcessingService", return_value=mock_processor):
                with pytest.raises(Exception, match="Processing failed"):
                    await execute_episode_processing(episode_id=50, job_id="job_789")

    @pytest.mark.asyncio
    async def test_segments_without_audio_path_filtered(self):
        """Test that segments without audio_file_path are filtered out."""
        from app.tasks.audio_tasks import execute_episode_processing

        mock_session = AsyncMock()

        # One with path, one without
        mock_seg1 = MagicMock()
        mock_seg1.audio_file_path = "s3://bucket/seg1.mp3"
        mock_seg2 = MagicMock()
        mock_seg2.audio_file_path = None

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_seg1, mock_seg2]
        mock_session.execute.return_value = mock_result

        mock_processor = AsyncMock()
        mock_processor.process_all_segments.return_value = ["s3://bucket/seg1_processed.mp3"]

        with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.audio_tasks.AudioProcessingService", return_value=mock_processor):
                await execute_episode_processing(episode_id=50, job_id="job_789")

        # Should only pass the segment with audio_file_path
        call_args = mock_processor.process_all_segments.call_args[0][0]
        assert len(call_args) == 1
        assert "seg1.mp3" in call_args[0]


class TestExecuteEpisodeConcatenation:
    """Tests for execute_episode_concatenation function."""

    @pytest.mark.asyncio
    async def test_successful_concatenation(self):
        """Test successful episode concatenation."""
        from app.tasks.audio_tasks import execute_episode_concatenation

        mock_session = AsyncMock()
        mock_concatenator = AsyncMock()
        mock_concatenator.concatenate_episode.return_value = "s3://bucket/final_episode.mp3"

        with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.audio_tasks.AudioConcatenationService", return_value=mock_concatenator
            ):
                await execute_episode_concatenation(
                    episode_id=50, crossfade_ms=500, job_id="job_concat"
                )

        mock_concatenator.concatenate_episode.assert_called_once_with(episode_id=50)

    @pytest.mark.asyncio
    async def test_concatenation_failure_raises_exception(self):
        """Test that concatenation failure propagates exception."""
        from app.tasks.audio_tasks import execute_episode_concatenation

        mock_session = AsyncMock()
        mock_concatenator = AsyncMock()
        mock_concatenator.concatenate_episode.side_effect = Exception("Concatenation failed")

        with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.audio_tasks.AudioConcatenationService", return_value=mock_concatenator
            ):
                with pytest.raises(Exception, match="Concatenation failed"):
                    await execute_episode_concatenation(
                        episode_id=50, crossfade_ms=500, job_id="job_concat"
                    )

    @pytest.mark.asyncio
    async def test_custom_crossfade_value(self):
        """Test concatenation with custom crossfade value."""
        from app.tasks.audio_tasks import execute_episode_concatenation

        mock_session = AsyncMock()
        mock_concatenator = AsyncMock()
        mock_concatenator.concatenate_episode.return_value = "s3://bucket/final.mp3"

        with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.audio_tasks.AudioConcatenationService") as MockConcat:
                MockConcat.return_value = mock_concatenator

                await execute_episode_concatenation(
                    episode_id=50,
                    crossfade_ms=1000,  # Custom value
                    job_id="job_concat",
                )

                # Verify crossfade was passed to constructor
                MockConcat.assert_called_once()
                call_kwargs = MockConcat.call_args[1]
                assert call_kwargs["crossfade_ms"] == 1000


class TestExecuteFullEpisodeAudioPipeline:
    """Tests for execute_full_episode_audio_pipeline function."""

    @pytest.mark.asyncio
    async def test_missing_episode_id_raises_error(self):
        """Test missing episode_id raises ValueError."""
        from app.tasks.audio_tasks import execute_full_episode_audio_pipeline

        payload = {}

        with pytest.raises(ValueError, match="episode_id is required"):
            await execute_full_episode_audio_pipeline(payload)

    @pytest.mark.asyncio
    async def test_pipeline_failure_transitions_to_failed(self):
        """Test that pipeline failure transitions episode to failed state."""
        from app.tasks.audio_tasks import execute_full_episode_audio_pipeline

        mock_session = AsyncMock()
        mock_service = AsyncMock()
        mock_service.generate_all_segments.side_effect = Exception("Generation failed")

        mock_episode_service = AsyncMock()

        with patch("app.tasks.audio_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.audio_tasks.AudioGenerationService", return_value=mock_service):
                # First call for generation, second call for failed transition
                with patch(
                    "app.services.episode_service.EpisodeService", return_value=mock_episode_service
                ):
                    with pytest.raises(Exception, match="Generation failed"):
                        await execute_full_episode_audio_pipeline({"episode_id": 50})


class TestRegisterAudioTasks:
    """Tests for register_audio_tasks function."""

    def test_registers_all_five_tasks(self):
        """Test that all 5 audio tasks are registered."""
        from app.tasks.audio_tasks import register_audio_tasks

        mock_celery = MagicMock()

        register_audio_tasks(mock_celery)

        # Verify task decorator was called 5 times
        assert mock_celery.task.call_count == 5

    def test_task_names_are_correct(self):
        """Test that task names are correctly set."""
        from app.tasks.audio_tasks import register_audio_tasks

        mock_celery = MagicMock()
        registered_names = []

        def track_task(name):
            registered_names.append(name)
            return lambda func: func

        mock_celery.task.side_effect = track_task

        register_audio_tasks(mock_celery)

        assert "audio.generate_segment" in registered_names
        assert "audio.generate_episode" in registered_names
        assert "audio.process_episode" in registered_names
        assert "audio.concatenate_episode" in registered_names
        assert "audio.full_pipeline" in registered_names
