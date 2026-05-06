"""
Integration tests for VibeVoice job processing.

Tests the full job processing flow with mocked external dependencies.
"""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tts_common.models.job import TTSJob


class TestJobProcessingIntegration:
    """Integration tests for job processing flow."""

    @pytest.mark.asyncio
    async def test_full_job_processing_flow(
        self,
        mock_database,
        mock_vibevoice_client,
        temp_output_dir,
        sample_tts_job,
    ):
        """Test complete job processing from poll to completion."""
        from vibevoice_service.core.vibevoice_client import GenerationResult
        from vibevoice_service.worker.job_processor import VibeVoiceJobProcessor

        processor = VibeVoiceJobProcessor(
            db=mock_database,
            client=mock_vibevoice_client,
            output_dir=temp_output_dir,
        )

        # Create job
        job = TTSJob(**sample_tts_job)

        # Create a test audio file
        output_path = temp_output_dir / "generated_audio.wav"
        output_path.write_bytes(b"fake audio" * 100)

        # Mock successful generation
        mock_result = GenerationResult(
            audio_path=str(output_path),
            duration_seconds=10.5,
            generation_time_seconds=3.2,
            sample_rate=24000,
            num_speakers=2,
        )
        mock_vibevoice_client.generate = AsyncMock(return_value=mock_result)

        # Track completion
        with patch.object(
            processor, "mark_completed", new_callable=AsyncMock
        ) as mock_complete:
            await processor.process_job(job)

            # Verify job was processed
            mock_vibevoice_client.generate.assert_called_once()
            mock_complete.assert_called_once()

    @pytest.mark.asyncio
    async def test_worker_lifecycle(self, tmp_path):
        """Test worker initialization and shutdown lifecycle."""
        from vibevoice_service.worker.job_worker import VibeVoiceJobWorker

        models_dir = tmp_path / "models"
        models_dir.mkdir()
        voices_dir = tmp_path / "voices"
        voices_dir.mkdir()
        output_dir = tmp_path / "output"
        output_dir.mkdir()

        worker = VibeVoiceJobWorker(
            database_url="postgresql://localhost/test",
            output_dir=str(output_dir),
            models_dir=str(models_dir),
            voices_dir=str(voices_dir),
            poll_interval=5.0,
            heartbeat_interval=30.0,
            inference_steps=8,
            device="cpu",
        )

        # Mock client
        with patch(
            "vibevoice_service.worker.job_worker.VibeVoiceClient"
        ) as mock_client_class:
            mock_client = MagicMock()
            mock_client.initialize = AsyncMock(return_value={"voice0": 1.5})
            mock_client.cleanup = AsyncMock()
            mock_client.is_ready = True
            mock_client.is_initialized = True
            mock_client.cached_voices = ["voice0"]
            mock_client_class.return_value = mock_client

            # Mock parent initialize and shutdown
            with patch.object(
                VibeVoiceJobWorker.__bases__[0],
                "initialize",
                new_callable=AsyncMock,
            ):
                await worker.initialize()

                assert worker.client is not None
                mock_client.initialize.assert_called_once()

            with patch.object(
                VibeVoiceJobWorker.__bases__[0],
                "shutdown",
                new_callable=AsyncMock,
            ):
                await worker.shutdown()
                mock_client.cleanup.assert_called_once()

    @pytest.mark.asyncio
    async def test_error_handling_in_processing(
        self,
        mock_database,
        mock_vibevoice_client,
        temp_output_dir,
        sample_tts_job,
    ):
        """Test error handling during job processing."""
        from vibevoice_service.worker.job_processor import VibeVoiceJobProcessor

        processor = VibeVoiceJobProcessor(
            db=mock_database,
            client=mock_vibevoice_client,
            output_dir=temp_output_dir,
        )

        # Test different error scenarios
        error_scenarios = [
            (ValueError("Invalid script"), False),  # No retry
            (FileNotFoundError("Voice not found"), False),  # No retry
        ]

        for error, expected_retry in error_scenarios:
            sample_tts_job["retry_count"] = 0
            sample_tts_job["max_retries"] = 3
            job = TTSJob(**sample_tts_job)

            mock_vibevoice_client.generate = AsyncMock(side_effect=error)

            with patch.object(
                processor, "mark_failed", new_callable=AsyncMock
            ) as mock_fail:
                await processor.process_job(job)
                assert mock_fail.call_args.kwargs.get("retry") == expected_retry


class TestClientIntegration:
    """Integration tests for VibeVoice client."""

    def test_client_voice_cache_persistence(self, temp_voices_dir, temp_models_dir):
        """Test voice cache persists across operations."""
        import numpy as np

        from vibevoice_service.core.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(
            models_dir=temp_models_dir,
            voices_dir=temp_voices_dir,
            device="cpu",
        )

        # Initially empty
        assert len(client.voice_cache) == 0

        # Find voices
        voice0 = client._find_voice_file("voice0")
        assert voice0 is not None

        # Read and cache
        audio = client._read_audio(str(voice0))
        client.voice_cache["voice0"] = audio

        # Cache persists
        assert "voice0" in client.voice_cache

    @pytest.mark.asyncio
    async def test_client_cleanup_clears_cache(self, mock_vibevoice_client):
        """Test cleanup clears voice cache."""
        import numpy as np

        mock_vibevoice_client.voice_cache["voice0"] = np.zeros(24000)
        mock_vibevoice_client.voice_cache["voice1"] = np.zeros(24000)

        await mock_vibevoice_client.cleanup()

        assert len(mock_vibevoice_client.voice_cache) == 0

    def test_client_audio_conversion_quality(self, temp_models_dir, temp_voices_dir):
        """Test audio conversion maintains quality."""
        import numpy as np

        from vibevoice_service.core.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(
            models_dir=temp_models_dir,
            voices_dir=temp_voices_dir,
        )

        # Create test audio with known values
        original = np.array([0.5, -0.5, 0.25, -0.25], dtype=np.float32)
        converted = client._convert_to_16_bit_wav(original)

        # Should be int16
        assert converted.dtype == np.int16

        # Values should be proportionally correct
        assert converted[0] > 0  # Positive remains positive
        assert converted[1] < 0  # Negative remains negative
