"""
Unit tests for JobProcessor.

TDD: Write tests FIRST, then implement to make them pass.
"""

from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import numpy as np
import pytest

from chatterbox_service.worker.job_processor import JobProcessor, TTSJob


class TestTTSJob:
    """Tests for TTSJob dataclass."""

    def test_tts_job_creation(self, sample_tts_job):
        """Test TTSJob dataclass creation."""
        job = TTSJob(**sample_tts_job)

        assert job.job_id == 1
        assert job.segment_id == 100
        assert job.script_text == "Speaker 0: Hello world. Speaker 1: Hello back."
        assert job.voice_files == ["voice0.wav", "voice1.wav"]
        assert job.num_speakers == 2
        assert job.language_code == "en"
        assert job.retry_count == 0
        assert job.max_retries == 3


class TestJobProcessor:
    """Tests for JobProcessor class."""

    @pytest.fixture
    def job_processor(self, mock_database, temp_output_dir):
        """Create JobProcessor with mocked dependencies."""
        mock_client = MagicMock()
        mock_client.SAMPLE_RATE = 24000
        mock_client.voice_cache = {"voice0": object(), "voice1": object()}

        processor = JobProcessor(
            db=mock_database,
            client=mock_client,
            output_dir=temp_output_dir,
            poll_interval=1.0,
        )
        return processor

    @pytest.mark.asyncio
    async def test_poll_for_job_returns_pending_job(self, job_processor, sample_tts_job):
        """Test polling returns a pending job."""
        job_processor.db.fetchrow = AsyncMock(return_value=sample_tts_job)

        with patch.object(job_processor.db, "execute", new_callable=AsyncMock) as mock_execute:
            with patch.object(job_processor.db, "transaction") as mock_transaction:
                # Setup transaction context manager
                mock_conn = MagicMock()
                mock_transaction.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
                mock_transaction.return_value.__aexit__ = AsyncMock(return_value=None)

                job = await job_processor.poll_for_job()

                assert job is not None
                assert job.job_id == 1
                assert job.segment_id == 100

    @pytest.mark.asyncio
    async def test_poll_for_job_filters_by_provider(self, job_processor):
        """Test that polling filters by tts_provider='chatterbox'."""
        job_processor.db.fetchrow = AsyncMock(return_value=None)

        with patch.object(job_processor.db, "transaction") as mock_transaction:
            mock_transaction.return_value.__aenter__ = AsyncMock()
            mock_transaction.return_value.__aexit__ = AsyncMock()

            await job_processor.poll_for_job()

            # Check the query includes chatterbox provider filter
            call_args = job_processor.db.fetchrow.call_args
            assert "chatterbox" in str(call_args) or call_args[0][1] == "chatterbox"

    @pytest.mark.asyncio
    async def test_poll_for_job_returns_none_when_empty(self, job_processor):
        """Test that polling returns None when no jobs available."""
        job_processor.db.fetchrow = AsyncMock(return_value=None)

        with patch.object(job_processor.db, "transaction") as mock_transaction:
            mock_transaction.return_value.__aenter__ = AsyncMock()
            mock_transaction.return_value.__aexit__ = AsyncMock()

            job = await job_processor.poll_for_job()

            assert job is None

    @pytest.mark.asyncio
    async def test_process_job_generates_audio(self, job_processor, sample_tts_job, temp_output_dir):
        """Test that process_job generates audio files."""
        job = TTSJob(**sample_tts_job)

        # Mock client generate
        async def mock_generate(text, voice_id, language_code):
            from chatterbox_service.core.chatterbox_client import GenerationResult

            return GenerationResult(
                audio=np.sin(np.linspace(0, 10, 24000)).astype(np.float32),
                sample_rate=24000,
                duration_seconds=1.0,
                generation_time_seconds=0.5,
                voice_id=voice_id,
            )

        job_processor.client.generate = mock_generate

        # Mock audio processor
        with patch.object(job_processor.audio_processor, "process") as mock_process:
            mp3_path = temp_output_dir / f"job_{job.job_id}.mp3"
            mp3_path.write_bytes(b"fake mp3")

            mock_process.return_value = (
                mp3_path,
                {"duration_seconds": 2.0, "file_size_bytes": 1000, "format": "mp3"},
            )

            with patch.object(job_processor, "_mark_completed", new_callable=AsyncMock):
                await job_processor.process_job(job)

                mock_process.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_job_marks_completed(self, job_processor, sample_tts_job, temp_output_dir):
        """Test that process_job marks job as completed."""
        job = TTSJob(**sample_tts_job)

        async def mock_generate(text, voice_id, language_code):
            from chatterbox_service.core.chatterbox_client import GenerationResult

            return GenerationResult(
                audio=np.zeros(24000, dtype=np.float32),
                sample_rate=24000,
                duration_seconds=1.0,
                generation_time_seconds=0.5,
                voice_id=voice_id,
            )

        job_processor.client.generate = mock_generate

        with patch.object(job_processor.audio_processor, "process") as mock_process:
            mp3_path = temp_output_dir / f"job_{job.job_id}.mp3"
            mp3_path.write_bytes(b"fake mp3")

            mock_process.return_value = (
                mp3_path,
                {"duration_seconds": 2.0, "file_size_bytes": 1000, "format": "mp3"},
            )

            with patch.object(
                job_processor, "_mark_completed", new_callable=AsyncMock
            ) as mock_complete:
                await job_processor.process_job(job)

                mock_complete.assert_called_once()
                call_kwargs = mock_complete.call_args[1]
                assert call_kwargs["job_id"] == 1
                assert "audio_file_path" in call_kwargs

    @pytest.mark.asyncio
    async def test_process_job_handles_parse_error(self, job_processor, temp_output_dir):
        """Test that process_job handles parsing errors."""
        job = TTSJob(
            job_id=1,
            segment_id=100,
            script_text="Invalid script without speaker markers",
            voice_files=["voice0.wav"],
            num_speakers=1,
            language_code="en",
            retry_count=0,
            max_retries=3,
        )

        with patch.object(job_processor, "_mark_failed", new_callable=AsyncMock) as mock_failed:
            await job_processor.process_job(job)

            mock_failed.assert_called_once()
            call_kwargs = mock_failed.call_args[1]
            assert call_kwargs["job_id"] == 1
            assert call_kwargs["retry"] is False  # Parse errors are permanent

    @pytest.mark.asyncio
    async def test_process_job_retries_on_transient_error(self, job_processor, sample_tts_job):
        """Test that process_job retries on transient errors."""
        job = TTSJob(**sample_tts_job)

        # Make generation fail with transient error
        async def mock_generate_fail(text, voice_id, language_code):
            raise RuntimeError("GPU out of memory")

        job_processor.client.generate = mock_generate_fail

        with patch.object(job_processor, "_mark_failed", new_callable=AsyncMock) as mock_failed:
            await job_processor.process_job(job)

            mock_failed.assert_called_once()
            call_kwargs = mock_failed.call_args[1]
            assert call_kwargs["retry"] is True  # Transient errors allow retry

    @pytest.mark.asyncio
    async def test_mark_completed_updates_database(self, job_processor):
        """Test _mark_completed updates database correctly."""
        job_processor.db.execute = AsyncMock()

        await job_processor._mark_completed(
            job_id=1,
            audio_file_path="/output/job_1.mp3",
            audio_duration_seconds=60.5,
            audio_file_size_bytes=1024000,
            processing_time_seconds=5.2,
        )

        job_processor.db.execute.assert_called_once()
        call_args = job_processor.db.execute.call_args
        assert "completed" in call_args[0][0]
        assert call_args[0][1] == 1  # job_id

    @pytest.mark.asyncio
    async def test_mark_failed_with_retry(self, job_processor):
        """Test _mark_failed with retry enabled."""
        job_processor.db.execute = AsyncMock()

        await job_processor._mark_failed(
            job_id=1,
            error_message="Transient error",
            error_details={"type": "RuntimeError"},
            retry=True,
        )

        job_processor.db.execute.assert_called_once()
        call_args = job_processor.db.execute.call_args
        assert "pending" in call_args[0][0]  # Reset to pending for retry
        assert "retry_count" in call_args[0][0]

    @pytest.mark.asyncio
    async def test_mark_failed_permanent(self, job_processor):
        """Test _mark_failed for permanent failure."""
        job_processor.db.execute = AsyncMock()

        await job_processor._mark_failed(
            job_id=1,
            error_message="Parse error",
            error_details={"type": "ScriptParserError"},
            retry=False,
        )

        job_processor.db.execute.assert_called_once()
        call_args = job_processor.db.execute.call_args
        assert "failed" in call_args[0][0]  # Marked as failed, not pending

    def test_provider_name_constant(self, job_processor):
        """Test PROVIDER_NAME constant."""
        assert job_processor.PROVIDER_NAME == "chatterbox"
