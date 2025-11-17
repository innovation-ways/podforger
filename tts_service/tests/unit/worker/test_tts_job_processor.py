"""
Unit tests for worker/tts_job_processor.py - TTS Job Processor.

Tests TTS job processor including:
- Job polling with FOR UPDATE SKIP LOCKED
- Job processing and audio generation
- Job status updates (completed/failed)
- Retry logic
- Worker loop

Target: 85%+ coverage (job processor)
"""

import pytest
import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch
from pathlib import Path

from tts_service.worker.tts_job_processor import TTSJobProcessor


# =============================================================================
# Test: TTSJobProcessor Initialization
# =============================================================================

class TestTTSJobProcessorInit:
    """Tests for TTSJobProcessor initialization."""

    def test_processor_initialization(self):
        """Test processor initializes with required components."""
        mock_vibevoice = MagicMock()
        mock_db = MagicMock()
        output_dir = Path("/output")

        with patch("pathlib.Path.mkdir"):
            # Act
            processor = TTSJobProcessor(
                vibevoice=mock_vibevoice,
                db=mock_db,
                output_dir=output_dir,
                poll_interval_seconds=10
            )

        # Assert
        assert processor.vibevoice == mock_vibevoice
        assert processor.db == mock_db
        assert processor.output_dir == output_dir
        assert processor.poll_interval_seconds == 10

    def test_processor_creates_output_directory(self):
        """Test processor creates output directory if it doesn't exist."""
        mock_vibevoice = MagicMock()
        mock_db = MagicMock()
        output_dir = Path("/output")

        with patch.object(Path, "mkdir") as mock_mkdir:
            # Act
            processor = TTSJobProcessor(
                vibevoice=mock_vibevoice,
                db=mock_db,
                output_dir=output_dir
            )

        # Assert
        mock_mkdir.assert_called_once_with(parents=True, exist_ok=True)

    def test_processor_initialization_logs(self):
        """Test processor initialization logs parameters."""
        mock_logger = MagicMock()
        mock_vibevoice = MagicMock()
        mock_db = MagicMock()

        with patch("pathlib.Path.mkdir"):
            with patch("tts_service.worker.tts_job_processor.logger", mock_logger):
                # Act
                processor = TTSJobProcessor(
                    vibevoice=mock_vibevoice,
                    db=mock_db,
                    output_dir=Path("/output"),
                    poll_interval_seconds=5
                )

        # Assert
        mock_logger.info.assert_called_once()
        assert "tts_job_processor_initialized" in str(mock_logger.info.call_args)


# =============================================================================
# Test: TTSJobProcessor.poll_for_job()
# =============================================================================

class TestTTSJobProcessorPollForJob:
    """Tests for TTSJobProcessor.poll_for_job()."""

    @pytest.mark.asyncio
    async def test_poll_for_job_returns_pending_job(self):
        """Test poll_for_job() returns pending job."""
        mock_vibevoice = MagicMock()
        mock_db = MagicMock()

        # Mock database connection and transaction
        mock_conn = AsyncMock()
        mock_row = {
            "job_id": 123,
            "segment_id": 456,
            "script_text": "Hello world",
            "voice_files": ["voice1.pth"],
            "num_speakers": 1,
            "language_code": "en",
            "retry_count": 0,
            "max_retries": 3,
        }
        mock_conn.fetchrow.return_value = mock_row
        mock_conn.execute = AsyncMock()

        mock_pool = MagicMock()
        mock_pool.acquire.return_value.__aenter__.return_value = mock_conn
        mock_conn.transaction.return_value.__aenter__.return_value = AsyncMock()

        mock_db.pool = mock_pool

        with patch("pathlib.Path.mkdir"):
            processor = TTSJobProcessor(
                vibevoice=mock_vibevoice,
                db=mock_db,
                output_dir=Path("/output")
            )

            # Act
            job = await processor.poll_for_job()

        # Assert
        assert job is not None
        assert job["job_id"] == 123
        assert job["segment_id"] == 456

    @pytest.mark.asyncio
    async def test_poll_for_job_returns_none_when_no_jobs(self):
        """Test poll_for_job() returns None when no pending jobs."""
        mock_vibevoice = MagicMock()
        mock_db = MagicMock()

        mock_conn = AsyncMock()
        mock_conn.fetchrow.return_value = None

        mock_pool = MagicMock()
        mock_pool.acquire.return_value.__aenter__.return_value = mock_conn
        mock_conn.transaction.return_value.__aenter__.return_value = AsyncMock()

        mock_db.pool = mock_pool

        with patch("pathlib.Path.mkdir"):
            processor = TTSJobProcessor(
                vibevoice=mock_vibevoice,
                db=mock_db,
                output_dir=Path("/output")
            )

            # Act
            job = await processor.poll_for_job()

        # Assert
        assert job is None

    @pytest.mark.asyncio
    async def test_poll_for_job_marks_job_as_processing(self):
        """Test poll_for_job() marks job as processing."""
        mock_vibevoice = MagicMock()
        mock_db = MagicMock()

        mock_conn = AsyncMock()
        mock_row = {"job_id": 123, "segment_id": 456, "script_text": "Test",
                   "voice_files": [], "num_speakers": 1, "language_code": "en",
                   "retry_count": 0, "max_retries": 3}
        mock_conn.fetchrow.return_value = mock_row
        mock_conn.execute = AsyncMock()

        mock_pool = MagicMock()
        mock_pool.acquire.return_value.__aenter__.return_value = mock_conn
        mock_conn.transaction.return_value.__aenter__.return_value = AsyncMock()

        mock_db.pool = mock_pool

        with patch("pathlib.Path.mkdir"):
            processor = TTSJobProcessor(
                vibevoice=mock_vibevoice,
                db=mock_db,
                output_dir=Path("/output")
            )

            # Act
            await processor.poll_for_job()

        # Assert - execute called to mark as processing
        assert mock_conn.execute.called

    @pytest.mark.asyncio
    async def test_poll_for_job_handles_exceptions(self):
        """Test poll_for_job() handles exceptions gracefully."""
        mock_vibevoice = MagicMock()
        mock_db = MagicMock()

        mock_pool = MagicMock()
        mock_pool.acquire.side_effect = Exception("Database error")
        mock_db.pool = mock_pool

        with patch("pathlib.Path.mkdir"):
            processor = TTSJobProcessor(
                vibevoice=mock_vibevoice,
                db=mock_db,
                output_dir=Path("/output")
            )

            # Act
            job = await processor.poll_for_job()

        # Assert - returns None on error
        assert job is None

    @pytest.mark.asyncio
    async def test_poll_for_job_orders_by_priority_then_submitted_at(self):
        """
        Test poll_for_job() returns jobs ordered by priority ASC, then submitted_at ASC.

        This test verifies DD-F007 Phase 2 priority queue implementation:
        - Lower priority numbers (1-10) are processed first (1 = highest priority)
        - Within same priority, older jobs (earlier submitted_at) are processed first

        🔴 RED: This test will FAIL initially because current implementation
        only orders by submitted_at ASC without considering priority column.
        """
        mock_vibevoice = MagicMock()
        mock_db = MagicMock()

        # Mock database connection and transaction
        mock_conn = AsyncMock()

        # The query should return job_id=101 which has priority=1 (highest)
        # Even though job_id=100 was submitted earlier, it has priority=5 (lower)
        expected_job = {
            "job_id": 101,
            "segment_id": 456,
            "script_text": "High priority job",
            "voice_files": ["voice1.pth"],
            "num_speakers": 1,
            "language_code": "en",
            "retry_count": 0,
            "max_retries": 3,
        }

        # Mock fetchrow to return the expected job
        mock_conn.fetchrow.return_value = expected_job
        mock_conn.execute = AsyncMock()

        mock_pool = MagicMock()
        mock_pool.acquire.return_value.__aenter__.return_value = mock_conn
        mock_conn.transaction.return_value.__aenter__.return_value = AsyncMock()

        mock_db.pool = mock_pool

        with patch("pathlib.Path.mkdir"):
            processor = TTSJobProcessor(
                vibevoice=mock_vibevoice,
                db=mock_db,
                output_dir=Path("/output")
            )

            # Act
            job = await processor.poll_for_job()

        # Assert
        assert job is not None

        # Verify the SQL query uses ORDER BY priority ASC, submitted_at ASC
        call_args = mock_conn.fetchrow.call_args[0][0]
        assert "ORDER BY priority ASC, submitted_at ASC" in call_args, \
            "Query must order by priority ASC, then submitted_at ASC (DD-F007 Phase 2)"


# =============================================================================
# Test: TTSJobProcessor.process_job()
# =============================================================================

class TestTTSJobProcessorProcessJob:
    """Tests for TTSJobProcessor.process_job()."""

    @pytest.mark.asyncio
    async def test_process_job_generates_audio_and_marks_completed(self):
        """Test process_job() generates audio and marks job completed."""
        mock_vibevoice = AsyncMock()
        audio_path = "/output/audio_123.wav"
        metadata = {"duration": 3.5}
        mock_vibevoice.generate.return_value = (audio_path, metadata)

        mock_db = MagicMock()

        job = {
            "job_id": 123,
            "segment_id": 456,
            "script_text": "Hello world",
            "voice_files": json.dumps(["voice1.pth"]),
            "num_speakers": 1,
            "language_code": "en",
            "retry_count": 0,
            "max_retries": 3,
        }

        with patch("pathlib.Path.mkdir"):
            processor = TTSJobProcessor(
                vibevoice=mock_vibevoice,
                db=mock_db,
                output_dir=Path("/output")
            )
            processor.mark_job_completed = AsyncMock()

            with patch("os.path.getsize", return_value=1024000):
                # Act
                await processor.process_job(job)

        # Assert
        mock_vibevoice.generate.assert_called_once()
        processor.mark_job_completed.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_job_marks_failed_on_exception(self):
        """Test process_job() marks job failed when exception occurs."""
        mock_vibevoice = AsyncMock()
        mock_vibevoice.generate.side_effect = Exception("TTS error")

        mock_db = MagicMock()

        job = {
            "job_id": 123,
            "segment_id": 456,
            "script_text": "Test",
            "voice_files": "[]",
            "num_speakers": 1,
            "language_code": "en",
            "retry_count": 0,
            "max_retries": 3,
        }

        with patch("pathlib.Path.mkdir"):
            processor = TTSJobProcessor(
                vibevoice=mock_vibevoice,
                db=mock_db,
                output_dir=Path("/output")
            )
            processor.mark_job_failed = AsyncMock()

            # Act & Assert
            with pytest.raises(Exception, match="TTS error"):
                await processor.process_job(job)

        # Assert
        processor.mark_job_failed.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_job_logs_retry_when_under_max(self):
        """Test process_job() logs retry info when under max retries."""
        mock_vibevoice = AsyncMock()
        mock_vibevoice.generate.side_effect = Exception("TTS error")

        mock_db = MagicMock()
        mock_logger = MagicMock()

        job = {
            "job_id": 123,
            "segment_id": 456,
            "script_text": "Test",
            "voice_files": "[]",
            "num_speakers": 1,
            "language_code": "en",
            "retry_count": 1,
            "max_retries": 3,
        }

        with patch("pathlib.Path.mkdir"):
            processor = TTSJobProcessor(
                vibevoice=mock_vibevoice,
                db=mock_db,
                output_dir=Path("/output")
            )
            processor.mark_job_failed = AsyncMock()

            with patch("tts_service.worker.tts_job_processor.logger", mock_logger):
                # Act
                with pytest.raises(Exception):
                    await processor.process_job(job)

        # Assert - should log retry info
        retry_logs = [c for c in mock_logger.info.call_args_list
                     if "tts_job_will_retry" in str(c)]
        assert len(retry_logs) > 0


# =============================================================================
# Test: TTSJobProcessor.mark_job_completed()
# =============================================================================

class TestTTSJobProcessorMarkJobCompleted:
    """Tests for TTSJobProcessor.mark_job_completed()."""

    @pytest.mark.asyncio
    async def test_mark_job_completed_updates_database(self):
        """Test mark_job_completed() updates database with results."""
        mock_vibevoice = MagicMock()
        mock_db = AsyncMock()

        with patch("pathlib.Path.mkdir"):
            processor = TTSJobProcessor(
                vibevoice=mock_vibevoice,
                db=mock_db,
                output_dir=Path("/output")
            )

            # Act
            await processor.mark_job_completed(
                job_id=123,
                audio_file_path="/output/audio.wav",
                audio_duration_seconds=3.5,
                audio_file_size_bytes=1024000
            )

        # Assert
        mock_db.execute.assert_called_once()
        call_args = mock_db.execute.call_args[0]
        assert call_args[1] == 123  # job_id
        assert "/output/audio.wav" in call_args[2]  # audio_file_path


# =============================================================================
# Test: TTSJobProcessor.mark_job_failed()
# =============================================================================

class TestTTSJobProcessorMarkJobFailed:
    """Tests for TTSJobProcessor.mark_job_failed()."""

    @pytest.mark.asyncio
    async def test_mark_job_failed_updates_database(self):
        """Test mark_job_failed() updates database with error."""
        mock_vibevoice = MagicMock()
        mock_db = AsyncMock()

        with patch("pathlib.Path.mkdir"):
            processor = TTSJobProcessor(
                vibevoice=mock_vibevoice,
                db=mock_db,
                output_dir=Path("/output")
            )

            # Act
            await processor.mark_job_failed(
                job_id=123,
                error_message="TTS generation failed",
                error_details={"exception_type": "ValueError"}
            )

        # Assert
        mock_db.execute.assert_called_once()
        call_args = mock_db.execute.call_args[0]
        assert call_args[1] == 123  # job_id
        assert "TTS generation failed" in call_args[2]  # error_message


# =============================================================================
# Test: TTSJobProcessor.run()
# =============================================================================

class TestTTSJobProcessorRun:
    """Tests for TTSJobProcessor.run() worker loop."""

    @pytest.mark.asyncio
    async def test_run_polls_and_processes_jobs(self):
        """Test run() polls for jobs and processes them."""
        mock_vibevoice = MagicMock()
        mock_db = MagicMock()

        mock_job = {"job_id": 123, "segment_id": 456}

        with patch("pathlib.Path.mkdir"):
            processor = TTSJobProcessor(
                vibevoice=mock_vibevoice,
                db=mock_db,
                output_dir=Path("/output")
            )

            # Mock poll and process - process one job then stop
            call_count = [0]

            async def mock_poll():
                call_count[0] += 1
                if call_count[0] == 1:
                    return mock_job
                shutdown_event.set()
                return None

            processor.poll_for_job = mock_poll
            processor.process_job = AsyncMock()

            shutdown_event = asyncio.Event()

            # Act
            await processor.run(shutdown_event)

        # Assert
        processor.process_job.assert_called_once_with(mock_job)

    @pytest.mark.asyncio
    async def test_run_sleeps_when_no_jobs(self):
        """Test run() sleeps when no jobs available."""
        mock_vibevoice = MagicMock()
        mock_db = MagicMock()

        with patch("pathlib.Path.mkdir"):
            processor = TTSJobProcessor(
                vibevoice=mock_vibevoice,
                db=mock_db,
                output_dir=Path("/output"),
                poll_interval_seconds=1
            )

            processor.poll_for_job = AsyncMock(return_value=None)

            shutdown_event = asyncio.Event()

            # Stop after first sleep
            async def mock_sleep(duration):
                assert duration == 1
                shutdown_event.set()

            with patch("asyncio.sleep", side_effect=mock_sleep):
                # Act
                await processor.run(shutdown_event)

    @pytest.mark.asyncio
    async def test_run_handles_cancelled_error(self):
        """Test run() handles CancelledError."""
        mock_vibevoice = MagicMock()
        mock_db = MagicMock()

        with patch("pathlib.Path.mkdir"):
            processor = TTSJobProcessor(
                vibevoice=mock_vibevoice,
                db=mock_db,
                output_dir=Path("/output")
            )

            processor.poll_for_job = AsyncMock(side_effect=asyncio.CancelledError())
            shutdown_event = asyncio.Event()

            # Act
            await processor.run(shutdown_event)

        # Assert - exits gracefully (implicitly passes)

    @pytest.mark.asyncio
    async def test_run_continues_after_job_processing_error(self):
        """Test run() continues after job processing error."""
        mock_vibevoice = MagicMock()
        mock_db = MagicMock()

        with patch("pathlib.Path.mkdir"):
            processor = TTSJobProcessor(
                vibevoice=mock_vibevoice,
                db=mock_db,
                output_dir=Path("/output")
            )

            call_count = [0]

            async def mock_poll():
                call_count[0] += 1
                if call_count[0] <= 2:
                    return {"job_id": call_count[0]}
                shutdown_event.set()
                return None

            async def mock_process(job):
                if job["job_id"] == 1:
                    raise Exception("Processing error")

            processor.poll_for_job = mock_poll
            processor.process_job = mock_process

            shutdown_event = asyncio.Event()

            # Act
            await processor.run(shutdown_event)

        # Assert - should have attempted to process 2 jobs
        assert call_count[0] >= 2

    @pytest.mark.asyncio
    async def test_run_logs_start_and_stop(self):
        """Test run() logs start and stop messages."""
        mock_vibevoice = MagicMock()
        mock_db = MagicMock()
        mock_logger = MagicMock()

        with patch("pathlib.Path.mkdir"):
            processor = TTSJobProcessor(
                vibevoice=mock_vibevoice,
                db=mock_db,
                output_dir=Path("/output")
            )

            processor.poll_for_job = AsyncMock(return_value=None)
            shutdown_event = asyncio.Event()
            shutdown_event.set()  # Exit immediately

            with patch("tts_service.worker.tts_job_processor.logger", mock_logger):
                # Act
                await processor.run(shutdown_event)

        # Assert
        start_logs = [c for c in mock_logger.info.call_args_list
                     if "tts_job_processor_started" in str(c)]
        stop_logs = [c for c in mock_logger.info.call_args_list
                    if "tts_job_processor_stopped" in str(c)]
        assert len(start_logs) > 0
        assert len(stop_logs) > 0
