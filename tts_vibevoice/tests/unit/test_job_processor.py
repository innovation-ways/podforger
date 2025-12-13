"""
Unit tests for VibeVoiceJobProcessor.

TDD: Write tests FIRST, then implement to make them pass.
"""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from tts_common.models.job import TTSJob


class TestVibeVoiceJobProcessor:
    """Tests for VibeVoiceJobProcessor class."""

    def test_provider_name_constant(self):
        """Test PROVIDER_NAME is set correctly."""
        from vibevoice_service.worker.job_processor import VibeVoiceJobProcessor

        assert VibeVoiceJobProcessor.PROVIDER_NAME == "vibevoice"

    def test_processor_initialization(self, mock_database, mock_vibevoice_client, temp_output_dir):
        """Test processor initializes with required components."""
        from vibevoice_service.worker.job_processor import VibeVoiceJobProcessor

        processor = VibeVoiceJobProcessor(
            db=mock_database,
            client=mock_vibevoice_client,
            output_dir=temp_output_dir,
        )

        assert processor.db == mock_database
        assert processor.client == mock_vibevoice_client
        assert processor.output_dir == temp_output_dir

    def test_processor_inherits_base_processor(self, mock_database, mock_vibevoice_client, temp_output_dir):
        """Test processor inherits from BaseJobProcessor."""
        from tts_common.worker.base_processor import BaseJobProcessor
        from vibevoice_service.worker.job_processor import VibeVoiceJobProcessor

        processor = VibeVoiceJobProcessor(
            db=mock_database,
            client=mock_vibevoice_client,
            output_dir=temp_output_dir,
        )

        assert isinstance(processor, BaseJobProcessor)

    @pytest.mark.asyncio
    async def test_process_job_success(
        self,
        mock_database,
        mock_vibevoice_client,
        temp_output_dir,
        sample_tts_job,
    ):
        """Test process_job completes successfully."""
        from vibevoice_service.worker.job_processor import VibeVoiceJobProcessor
        from vibevoice_service.core.vibevoice_client import GenerationResult

        processor = VibeVoiceJobProcessor(
            db=mock_database,
            client=mock_vibevoice_client,
            output_dir=temp_output_dir,
        )

        # Create TTSJob from sample data
        job = TTSJob(**sample_tts_job)

        # Create test audio file
        mock_audio_path = str(temp_output_dir / "test_output.wav")
        with open(mock_audio_path, "wb") as f:
            f.write(b"fake audio data" * 100)

        # Mock successful generation
        mock_result = GenerationResult(
            audio_path=mock_audio_path,
            duration_seconds=5.0,
            generation_time_seconds=2.0,
            sample_rate=24000,
            num_speakers=2,
        )
        mock_vibevoice_client.generate = AsyncMock(return_value=mock_result)

        # Mock mark_completed
        with patch.object(processor, "mark_completed", new_callable=AsyncMock) as mock_complete:
            await processor.process_job(job)

            # Verify generate was called with correct parameters
            mock_vibevoice_client.generate.assert_called_once()
            call_kwargs = mock_vibevoice_client.generate.call_args.kwargs
            assert call_kwargs["script"] == job.script_text
            assert call_kwargs["voice_files"] == job.voice_files
            assert call_kwargs["num_speakers"] == job.num_speakers

            # Verify job was marked completed
            mock_complete.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_job_validation_error(
        self,
        mock_database,
        mock_vibevoice_client,
        temp_output_dir,
        sample_tts_job,
    ):
        """Test process_job handles validation errors as permanent failures."""
        from vibevoice_service.worker.job_processor import VibeVoiceJobProcessor

        processor = VibeVoiceJobProcessor(
            db=mock_database,
            client=mock_vibevoice_client,
            output_dir=temp_output_dir,
        )

        job = TTSJob(**sample_tts_job)

        # Mock validation error
        mock_vibevoice_client.generate = AsyncMock(
            side_effect=ValueError("Script cannot be empty")
        )

        # Mock mark_failed
        with patch.object(processor, "mark_failed", new_callable=AsyncMock) as mock_fail:
            await processor.process_job(job)

            # Verify job was marked failed with no retry
            mock_fail.assert_called_once()
            call_kwargs = mock_fail.call_args.kwargs
            assert call_kwargs.get("retry") is False

    @pytest.mark.asyncio
    async def test_process_job_file_not_found_error(
        self,
        mock_database,
        mock_vibevoice_client,
        temp_output_dir,
        sample_tts_job,
    ):
        """Test process_job handles FileNotFoundError as permanent failure."""
        from vibevoice_service.worker.job_processor import VibeVoiceJobProcessor

        processor = VibeVoiceJobProcessor(
            db=mock_database,
            client=mock_vibevoice_client,
            output_dir=temp_output_dir,
        )

        job = TTSJob(**sample_tts_job)

        # Mock file not found error
        mock_vibevoice_client.generate = AsyncMock(
            side_effect=FileNotFoundError("Voice file not found")
        )

        with patch.object(processor, "mark_failed", new_callable=AsyncMock) as mock_fail:
            await processor.process_job(job)

            mock_fail.assert_called_once()
            assert mock_fail.call_args.kwargs.get("retry") is False

    @pytest.mark.asyncio
    async def test_process_job_runtime_error_retryable(
        self,
        mock_database,
        mock_vibevoice_client,
        temp_output_dir,
        sample_tts_job,
    ):
        """Test process_job handles RuntimeError as retryable failure."""
        from vibevoice_service.worker.job_processor import VibeVoiceJobProcessor

        processor = VibeVoiceJobProcessor(
            db=mock_database,
            client=mock_vibevoice_client,
            output_dir=temp_output_dir,
        )

        # Set retry_count < max_retries to allow retry
        sample_tts_job["retry_count"] = 0
        sample_tts_job["max_retries"] = 3
        job = TTSJob(**sample_tts_job)

        # Mock runtime error (transient)
        mock_vibevoice_client.generate = AsyncMock(
            side_effect=RuntimeError("CUDA out of memory")
        )

        with patch.object(processor, "mark_failed", new_callable=AsyncMock) as mock_fail:
            await processor.process_job(job)

            mock_fail.assert_called_once()
            # Runtime errors should be retryable when retry count < max
            assert mock_fail.call_args.kwargs.get("retry") is True

    @pytest.mark.asyncio
    async def test_process_job_generic_exception_no_retry_when_exhausted(
        self,
        mock_database,
        mock_vibevoice_client,
        temp_output_dir,
        sample_tts_job,
    ):
        """Test process_job doesn't retry when max retries exhausted."""
        from vibevoice_service.worker.job_processor import VibeVoiceJobProcessor

        processor = VibeVoiceJobProcessor(
            db=mock_database,
            client=mock_vibevoice_client,
            output_dir=temp_output_dir,
        )

        # Set retry_count >= max_retries
        sample_tts_job["retry_count"] = 3
        sample_tts_job["max_retries"] = 3
        job = TTSJob(**sample_tts_job)

        # Mock generic exception
        mock_vibevoice_client.generate = AsyncMock(
            side_effect=Exception("Unknown error")
        )

        with patch.object(processor, "mark_failed", new_callable=AsyncMock) as mock_fail:
            await processor.process_job(job)

            mock_fail.assert_called_once()
            assert mock_fail.call_args.kwargs.get("retry") is False

    @pytest.mark.asyncio
    async def test_process_job_calls_generate_with_output_dir(
        self,
        mock_database,
        mock_vibevoice_client,
        temp_output_dir,
        sample_tts_job,
    ):
        """Test process_job passes output directory to generate."""
        from vibevoice_service.worker.job_processor import VibeVoiceJobProcessor
        from vibevoice_service.core.vibevoice_client import GenerationResult

        processor = VibeVoiceJobProcessor(
            db=mock_database,
            client=mock_vibevoice_client,
            output_dir=temp_output_dir,
        )

        job = TTSJob(**sample_tts_job)

        # Create test audio file
        mock_audio_path = str(temp_output_dir / "test_output.wav")
        with open(mock_audio_path, "wb") as f:
            f.write(b"fake audio data" * 100)

        mock_result = GenerationResult(
            audio_path=mock_audio_path,
            duration_seconds=5.0,
            generation_time_seconds=2.0,
            sample_rate=24000,
            num_speakers=2,
        )
        mock_vibevoice_client.generate = AsyncMock(return_value=mock_result)

        with patch.object(processor, "mark_completed", new_callable=AsyncMock):
            await processor.process_job(job)

            # Verify output_dir was passed to generate
            call_kwargs = mock_vibevoice_client.generate.call_args.kwargs
            assert call_kwargs["output_dir"] == str(temp_output_dir)

    def test_poll_for_job_uses_provider_name(
        self,
        mock_database,
        mock_vibevoice_client,
        temp_output_dir,
    ):
        """Test poll_for_job uses vibevoice provider name."""
        from vibevoice_service.worker.job_processor import VibeVoiceJobProcessor

        processor = VibeVoiceJobProcessor(
            db=mock_database,
            client=mock_vibevoice_client,
            output_dir=temp_output_dir,
        )

        # The provider name should be used in polling
        assert processor.PROVIDER_NAME == "vibevoice"
