"""
Unit tests for tts_worker.py - TTS Worker with Priority Queue and Monitoring.

Tests the background worker that processes TTS jobs with priority queue.

Following TDD best practices:
- Test initialization
- Test worker registration
- Test heartbeat loop
- Test job polling with priority queue
- Test job processing
- Test retry logic with exponential backoff
- Test signal handling and graceful shutdown
- Target: 80%+ coverage
"""

import asyncio
import signal
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock

import pytest

from app.workers.tts_worker import TTSWorker, main


class TestTTSWorkerInit:
    """Test TTSWorker initialization."""

    def test_init_with_defaults(self):
        """Test initialization with default parameters."""
        with patch("app.workers.tts_worker.create_async_engine") as mock_engine:
            with patch("app.workers.tts_worker.sessionmaker") as mock_session:
                worker = TTSWorker(worker_id="tts-worker-1")

                assert worker.worker_id == "tts-worker-1"
                assert worker.poll_interval == 2.0
                assert worker.heartbeat_interval == 30.0
                assert worker.max_validation_attempts == 3
                assert worker.max_retry_delay == 300.0
                assert worker.should_stop is False
                assert worker.current_job_id is None
                assert worker.heartbeat_task is None

    def test_init_with_custom_parameters(self):
        """Test initialization with custom parameters."""
        with patch("app.workers.tts_worker.create_async_engine") as mock_engine:
            with patch("app.workers.tts_worker.sessionmaker") as mock_session:
                worker = TTSWorker(
                    worker_id="custom-tts-worker",
                    poll_interval=5.0,
                    heartbeat_interval=60.0,
                    max_validation_attempts=5,
                    max_retry_delay=600.0,
                    database_url="postgresql+asyncpg://test:test@localhost/test",
                )

                assert worker.worker_id == "custom-tts-worker"
                assert worker.poll_interval == 5.0
                assert worker.heartbeat_interval == 60.0
                assert worker.max_validation_attempts == 5
                assert worker.max_retry_delay == 600.0

    def test_init_uses_settings_database_url_when_not_provided(self):
        """Test initialization uses settings DATABASE_URL when not provided."""
        with patch("app.workers.tts_worker.settings") as mock_settings:
            mock_settings.DATABASE_URL = "postgresql+asyncpg://default:default@localhost/db"
            with patch("app.workers.tts_worker.create_async_engine") as mock_engine:
                with patch("app.workers.tts_worker.sessionmaker"):
                    worker = TTSWorker(worker_id="test-worker")

                    mock_engine.assert_called_once()
                    call_args = mock_engine.call_args
                    assert call_args[0][0] == "postgresql+asyncpg://default:default@localhost/db"

    def test_init_creates_async_engine(self):
        """Test initialization creates async database engine."""
        with patch("app.workers.tts_worker.create_async_engine") as mock_engine:
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(
                    worker_id="test-worker",
                    database_url="postgresql+asyncpg://test@localhost/test",
                )

                mock_engine.assert_called_once()


class TestTTSWorkerSignalHandler:
    """Test signal handler functionality."""

    def test_signal_handler_sets_should_stop(self):
        """Test signal handler sets should_stop flag."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                assert worker.should_stop is False

                # Call signal handler with SIGTERM
                worker._signal_handler(signal.SIGTERM, None)

                assert worker.should_stop is True

    def test_signal_handler_with_sigint(self):
        """Test signal handler with SIGINT."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                worker._signal_handler(signal.SIGINT, None)

                assert worker.should_stop is True


class TestTTSWorkerCalculateRetryDelay:
    """Test exponential backoff delay calculation."""

    def test_calculate_retry_delay_first_retry(self):
        """Test delay for first retry (2^0 = 1 second)."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                delay = worker.calculate_retry_delay(0)

                assert delay == 1.0

    def test_calculate_retry_delay_second_retry(self):
        """Test delay for second retry (2^1 = 2 seconds)."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                delay = worker.calculate_retry_delay(1)

                assert delay == 2.0

    def test_calculate_retry_delay_third_retry(self):
        """Test delay for third retry (2^2 = 4 seconds)."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                delay = worker.calculate_retry_delay(2)

                assert delay == 4.0

    def test_calculate_retry_delay_caps_at_max(self):
        """Test delay is capped at max_retry_delay."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1", max_retry_delay=300.0)

                # 2^10 = 1024 > 300, should be capped
                delay = worker.calculate_retry_delay(10)

                assert delay == 300.0

    def test_calculate_retry_delay_custom_max(self):
        """Test delay with custom max_retry_delay."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1", max_retry_delay=10.0)

                # 2^5 = 32 > 10, should be capped
                delay = worker.calculate_retry_delay(5)

                assert delay == 10.0


class TestTTSWorkerGetGpuMetrics:
    """Test GPU metrics retrieval."""

    def test_get_gpu_metrics_returns_zeros(self):
        """Test GPU metrics returns zeros when GPU not available."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                metrics = worker._get_gpu_metrics()

                assert metrics["used_mb"] == 0
                assert metrics["total_mb"] == 0


class TestTTSWorkerStart:
    """Test worker start functionality."""

    @pytest.mark.asyncio
    async def test_start_sets_up_signal_handlers(self):
        """Test start method sets up signal handlers."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                with patch.object(signal, "signal") as mock_signal:
                    worker = TTSWorker(worker_id="tts-worker-1")

                    worker._register_worker = AsyncMock()
                    worker._run_worker_loop = AsyncMock()
                    worker.shutdown = AsyncMock()

                    await worker.start()

                    # Verify signal handlers were set up
                    assert mock_signal.call_count == 2
                    calls = mock_signal.call_args_list
                    signal_nums = [call[0][0] for call in calls]
                    assert signal.SIGTERM in signal_nums
                    assert signal.SIGINT in signal_nums

    @pytest.mark.asyncio
    async def test_start_registers_worker(self):
        """Test start method registers worker."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                worker._register_worker = AsyncMock()
                worker._run_worker_loop = AsyncMock()
                worker.shutdown = AsyncMock()

                await worker.start()

                worker._register_worker.assert_called_once()

    @pytest.mark.asyncio
    async def test_start_creates_heartbeat_task(self):
        """Test start method creates heartbeat background task."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                worker._register_worker = AsyncMock()
                worker._run_worker_loop = AsyncMock()
                worker.shutdown = AsyncMock()
                worker._heartbeat_loop = AsyncMock()

                await worker.start()

                assert worker.heartbeat_task is not None

    @pytest.mark.asyncio
    async def test_start_calls_shutdown_on_completion(self):
        """Test start method calls shutdown when loop completes."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                worker._register_worker = AsyncMock()
                worker._run_worker_loop = AsyncMock()
                worker.shutdown = AsyncMock()

                await worker.start()

                worker.shutdown.assert_called_once()

    @pytest.mark.asyncio
    async def test_start_calls_shutdown_on_exception(self):
        """Test start method calls shutdown even when loop raises exception."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                worker._register_worker = AsyncMock()
                worker._run_worker_loop = AsyncMock(side_effect=Exception("Test error"))
                worker.shutdown = AsyncMock()

                with pytest.raises(Exception, match="Test error"):
                    await worker.start()

                worker.shutdown.assert_called_once()


class TestTTSWorkerRegisterWorker:
    """Test worker registration functionality."""

    @pytest.mark.asyncio
    async def test_register_worker_creates_new_worker(self):
        """Test registration creates new worker record."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                with patch("app.workers.tts_worker.select"):
                    with patch("app.workers.tts_worker.TTSWorkerModel"):
                        worker = TTSWorker(worker_id="new-worker")

                        # Create mock session context manager
                        mock_session = AsyncMock()
                        mock_result = MagicMock()
                        mock_result.scalar_one_or_none.return_value = None
                        mock_session.execute = AsyncMock(return_value=mock_result)

                        # Mock async_session to return context manager
                        mock_ctx = AsyncMock()
                        mock_ctx.__aenter__ = AsyncMock(return_value=mock_session)
                        mock_ctx.__aexit__ = AsyncMock(return_value=None)
                        worker.async_session = MagicMock(return_value=mock_ctx)

                        await worker._register_worker()

                        mock_session.add.assert_called_once()
                        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_register_worker_updates_existing_worker(self):
        """Test registration updates existing worker record."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                with patch("app.workers.tts_worker.select"):
                    with patch("app.workers.tts_worker.TTSWorkerModel"):
                        worker = TTSWorker(worker_id="existing-worker")

                        # Mock existing worker
                        mock_existing_worker = MagicMock()
                        mock_existing_worker.status = "old_status"

                        mock_session = AsyncMock()
                        mock_result = MagicMock()
                        mock_result.scalar_one_or_none.return_value = mock_existing_worker
                        mock_session.execute = AsyncMock(return_value=mock_result)

                        mock_ctx = AsyncMock()
                        mock_ctx.__aenter__ = AsyncMock(return_value=mock_session)
                        mock_ctx.__aexit__ = AsyncMock(return_value=None)
                        worker.async_session = MagicMock(return_value=mock_ctx)

                        await worker._register_worker()

                        # Should update existing worker
                        assert mock_existing_worker.status == "idle"
                        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_register_worker_handles_exception(self):
        """Test registration handles database exception."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                with patch("app.workers.tts_worker.select"):
                    worker = TTSWorker(worker_id="error-worker")

                    mock_session = AsyncMock()
                    mock_session.execute = AsyncMock(side_effect=Exception("DB error"))

                    mock_ctx = AsyncMock()
                    mock_ctx.__aenter__ = AsyncMock(return_value=mock_session)
                    mock_ctx.__aexit__ = AsyncMock(return_value=None)
                    worker.async_session = MagicMock(return_value=mock_ctx)

                    with pytest.raises(Exception, match="DB error"):
                        await worker._register_worker()

                    mock_session.rollback.assert_called_once()


class TestTTSWorkerHeartbeatLoop:
    """Test heartbeat loop functionality."""

    @pytest.mark.asyncio
    async def test_heartbeat_loop_stops_when_should_stop(self):
        """Test heartbeat loop exits when should_stop is True."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1", heartbeat_interval=0.01)
                worker.should_stop = True

                # Should return immediately
                await worker._heartbeat_loop()

    @pytest.mark.asyncio
    async def test_heartbeat_loop_updates_worker_status(self):
        """Test heartbeat loop updates worker status."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                with patch("app.workers.tts_worker.update"):
                    worker = TTSWorker(worker_id="tts-worker-1", heartbeat_interval=0.01)

                    mock_session = AsyncMock()

                    mock_ctx = AsyncMock()
                    mock_ctx.__aenter__ = AsyncMock(return_value=mock_session)
                    mock_ctx.__aexit__ = AsyncMock(return_value=None)
                    worker.async_session = MagicMock(return_value=mock_ctx)

                    heartbeat_count = 0

                    async def mock_sleep(interval):
                        nonlocal heartbeat_count
                        heartbeat_count += 1
                        if heartbeat_count >= 2:
                            worker.should_stop = True

                    with patch("asyncio.sleep", side_effect=mock_sleep):
                        await worker._heartbeat_loop()

                    assert mock_session.execute.called
                    assert mock_session.commit.called


class TestTTSWorkerLoop:
    """Test main worker loop functionality."""

    @pytest.mark.asyncio
    async def test_worker_loop_stops_when_should_stop_is_true(self):
        """Test worker loop exits when should_stop is True."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")
                worker.should_stop = True

                await worker._run_worker_loop()

    @pytest.mark.asyncio
    async def test_worker_loop_polls_for_jobs(self):
        """Test worker loop polls for jobs."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)

                worker = TTSWorker(worker_id="tts-worker-1", poll_interval=0.01)

                poll_count = 0

                async def mock_poll(session):
                    nonlocal poll_count
                    poll_count += 1
                    if poll_count >= 2:
                        worker.should_stop = True
                    return None

                worker._poll_for_job = mock_poll

                await worker._run_worker_loop()

                assert poll_count >= 1

    @pytest.mark.asyncio
    async def test_worker_loop_processes_found_job(self):
        """Test worker loop processes job when found."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)

                worker = TTSWorker(worker_id="tts-worker-1", poll_interval=0.01)

                mock_job = MagicMock()
                call_count = 0

                async def mock_poll(session):
                    nonlocal call_count
                    call_count += 1
                    if call_count == 1:
                        return mock_job
                    worker.should_stop = True
                    return None

                worker._poll_for_job = mock_poll
                worker._process_job = AsyncMock()

                await worker._run_worker_loop()

                # Verify process_job was called with the mock_job
                assert worker._process_job.called
                call_args = worker._process_job.call_args
                assert call_args[0][0] == mock_job


class TestTTSWorkerPollForJob:
    """Test job polling functionality."""

    @pytest.mark.asyncio
    async def test_poll_for_job_returns_pending_job(self):
        """Test polling returns pending job with priority order."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                # Create a chainable mock for the select statement
                mock_stmt = MagicMock()
                mock_stmt.where.return_value = mock_stmt
                mock_stmt.order_by.return_value = mock_stmt
                mock_stmt.limit.return_value = mock_stmt
                mock_stmt.with_for_update.return_value = mock_stmt

                with patch("app.workers.tts_worker.select", return_value=mock_stmt):
                    # Mock TTSJob model to avoid column access errors
                    with patch("app.workers.tts_worker.TTSJob") as mock_tts_job:
                        # Set up mock column attributes
                        mock_priority_col = MagicMock()
                        mock_priority_col.asc.return_value = MagicMock()
                        mock_submitted_col = MagicMock()
                        mock_submitted_col.asc.return_value = MagicMock()

                        mock_tts_job.status = MagicMock()
                        mock_tts_job.priority = mock_priority_col
                        mock_tts_job.submitted_at = mock_submitted_col

                        worker = TTSWorker(worker_id="tts-worker-1")

                        mock_session = AsyncMock()
                        mock_job = MagicMock()
                        mock_job.job_id = 1
                        mock_job.segment_id = 100
                        mock_job.priority = 1
                        mock_job.submitted_at = datetime.utcnow()

                        mock_result = MagicMock()
                        mock_result.scalar_one_or_none.return_value = mock_job
                        mock_session.execute = AsyncMock(return_value=mock_result)

                        job = await worker._poll_for_job(mock_session)

                        assert job == mock_job
                        mock_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_poll_for_job_returns_none_when_no_jobs(self):
        """Test polling returns None when no pending jobs."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                with patch("app.workers.tts_worker.select"):
                    worker = TTSWorker(worker_id="tts-worker-1")

                    mock_session = AsyncMock()
                    mock_result = MagicMock()
                    mock_result.scalar_one_or_none.return_value = None
                    mock_session.execute = AsyncMock(return_value=mock_result)

                    job = await worker._poll_for_job(mock_session)

                    assert job is None

    @pytest.mark.asyncio
    async def test_poll_for_job_handles_exception(self):
        """Test polling handles database exception."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                mock_session = AsyncMock()
                mock_session.execute = AsyncMock(side_effect=Exception("Query error"))

                job = await worker._poll_for_job(mock_session)

                assert job is None


class TestTTSWorkerProcessJob:
    """Test job processing functionality."""

    @pytest.mark.asyncio
    async def test_process_job_marks_as_processing(self):
        """Test job is marked as processing."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                mock_session = AsyncMock()
                mock_job = MagicMock()
                mock_job.job_id = 1
                mock_job.segment_id = 100
                mock_job.priority = 1
                mock_job.script_text = "Test script"
                mock_job.voice_files = ["voice1.wav"]
                mock_job.language_code = "en"
                mock_job.num_speakers = 1

                mock_provider = AsyncMock()
                mock_result = MagicMock()
                mock_result.audio_data = b"audio"
                mock_result.duration_seconds = 10.0
                mock_result.file_size_bytes = 1000
                mock_provider.generate_audio = AsyncMock(return_value=mock_result)
                mock_provider.validate_audio = AsyncMock(return_value=True)

                worker._get_provider_for_job = AsyncMock(return_value=mock_provider)
                worker._update_worker_stats = AsyncMock()

                await worker._process_job(mock_job, mock_session)

                mock_job.mark_as_processing.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_job_assigns_worker_id(self):
        """Test worker_id is assigned to job."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                mock_session = AsyncMock()
                mock_job = MagicMock()
                mock_job.job_id = 1
                mock_job.segment_id = 100
                mock_job.priority = 1
                mock_job.script_text = "Test script"
                mock_job.voice_files = ["voice1.wav"]
                mock_job.language_code = "en"
                mock_job.num_speakers = 1

                mock_provider = AsyncMock()
                mock_result = MagicMock()
                mock_result.audio_data = b"audio"
                mock_result.duration_seconds = 10.0
                mock_result.file_size_bytes = 1000
                mock_provider.generate_audio = AsyncMock(return_value=mock_result)
                mock_provider.validate_audio = AsyncMock(return_value=True)

                worker._get_provider_for_job = AsyncMock(return_value=mock_provider)
                worker._update_worker_stats = AsyncMock()

                await worker._process_job(mock_job, mock_session)

                assert mock_job.worker_id == "tts-worker-1"

    @pytest.mark.asyncio
    async def test_process_job_completes_on_success(self):
        """Test job is marked as completed on success."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                mock_session = AsyncMock()
                mock_job = MagicMock()
                mock_job.job_id = 1
                mock_job.segment_id = 100
                mock_job.priority = 1
                mock_job.script_text = "Test script"
                mock_job.voice_files = ["voice1.wav"]
                mock_job.language_code = "en"
                mock_job.num_speakers = 1

                mock_provider = AsyncMock()
                mock_result = MagicMock()
                mock_result.audio_data = b"audio"
                mock_result.duration_seconds = 10.0
                mock_result.file_size_bytes = 1000
                mock_provider.generate_audio = AsyncMock(return_value=mock_result)
                mock_provider.validate_audio = AsyncMock(return_value=True)

                worker._get_provider_for_job = AsyncMock(return_value=mock_provider)
                worker._update_worker_stats = AsyncMock()

                await worker._process_job(mock_job, mock_session)

                mock_job.mark_as_completed.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_job_retries_on_validation_failure(self):
        """Test job is retried on validation failure."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(
                    worker_id="tts-worker-1", max_validation_attempts=3
                )

                mock_session = AsyncMock()
                mock_job = MagicMock()
                mock_job.job_id = 1
                mock_job.segment_id = 100
                mock_job.priority = 1
                mock_job.script_text = "Test script"
                mock_job.voice_files = ["voice1.wav"]
                mock_job.language_code = "en"
                mock_job.num_speakers = 1
                mock_job.validation_attempts = 0

                mock_provider = AsyncMock()
                mock_result = MagicMock()
                mock_result.audio_data = b"audio"
                mock_result.duration_seconds = 10.0
                mock_result.file_size_bytes = 1000
                mock_provider.generate_audio = AsyncMock(return_value=mock_result)
                mock_provider.validate_audio = AsyncMock(return_value=False)

                worker._get_provider_for_job = AsyncMock(return_value=mock_provider)
                worker.calculate_retry_delay = MagicMock(return_value=0.01)

                with patch("asyncio.sleep", new=AsyncMock()):
                    await worker._process_job(mock_job, mock_session)

                mock_job.reset_for_retry.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_job_fails_after_max_validation_attempts(self):
        """Test job fails after max validation attempts."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(
                    worker_id="tts-worker-1", max_validation_attempts=3
                )

                mock_session = AsyncMock()
                mock_job = MagicMock()
                mock_job.job_id = 1
                mock_job.segment_id = 100
                mock_job.priority = 1
                mock_job.script_text = "Test script"
                mock_job.voice_files = ["voice1.wav"]
                mock_job.language_code = "en"
                mock_job.num_speakers = 1
                mock_job.validation_attempts = 2  # Already at max - 1

                mock_provider = AsyncMock()
                mock_result = MagicMock()
                mock_result.audio_data = b"audio"
                mock_result.duration_seconds = 10.0
                mock_result.file_size_bytes = 1000
                mock_provider.generate_audio = AsyncMock(return_value=mock_result)
                mock_provider.validate_audio = AsyncMock(return_value=False)

                worker._get_provider_for_job = AsyncMock(return_value=mock_provider)
                worker._update_worker_stats = AsyncMock()

                await worker._process_job(mock_job, mock_session)

                mock_job.mark_as_failed.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_job_handles_provider_error(self):
        """Test job handles TTS provider error."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                mock_session = AsyncMock()
                mock_job = MagicMock()
                mock_job.job_id = 1
                mock_job.segment_id = 100
                mock_job.priority = 1
                mock_job.script_text = "Test script"
                mock_job.voice_files = ["voice1.wav"]
                mock_job.language_code = "en"
                mock_job.num_speakers = 1

                from app.services.tts_providers import TTSProviderError

                worker._get_provider_for_job = AsyncMock(
                    side_effect=TTSProviderError("Provider failed")
                )
                worker._update_worker_stats = AsyncMock()

                await worker._process_job(mock_job, mock_session)

                mock_job.mark_as_failed.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_job_handles_unexpected_error(self):
        """Test job handles unexpected error."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                mock_session = AsyncMock()
                mock_job = MagicMock()
                mock_job.job_id = 1
                mock_job.segment_id = 100
                mock_job.priority = 1
                mock_job.script_text = "Test script"
                mock_job.voice_files = ["voice1.wav"]
                mock_job.language_code = "en"
                mock_job.num_speakers = 1

                worker._get_provider_for_job = AsyncMock(
                    side_effect=ValueError("Unexpected error")
                )
                worker._update_worker_stats = AsyncMock()

                await worker._process_job(mock_job, mock_session)

                mock_job.mark_as_failed.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_job_clears_current_job_id_on_completion(self):
        """Test current_job_id is cleared after processing."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                mock_session = AsyncMock()
                mock_job = MagicMock()
                mock_job.job_id = 1
                mock_job.segment_id = 100
                mock_job.priority = 1
                mock_job.script_text = "Test script"
                mock_job.voice_files = ["voice1.wav"]
                mock_job.language_code = "en"
                mock_job.num_speakers = 1

                mock_provider = AsyncMock()
                mock_result = MagicMock()
                mock_result.audio_data = b"audio"
                mock_result.duration_seconds = 10.0
                mock_result.file_size_bytes = 1000
                mock_provider.generate_audio = AsyncMock(return_value=mock_result)
                mock_provider.validate_audio = AsyncMock(return_value=True)

                worker._get_provider_for_job = AsyncMock(return_value=mock_provider)
                worker._update_worker_stats = AsyncMock()

                await worker._process_job(mock_job, mock_session)

                assert worker.current_job_id is None


class TestTTSWorkerGetProviderForJob:
    """Test provider factory functionality."""

    @pytest.mark.asyncio
    async def test_get_provider_creates_vibevoice_provider(self):
        """Test provider factory creates VibeVoice provider."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                mock_session = AsyncMock()
                mock_job = MagicMock()

                with patch("app.workers.tts_worker.TTSProviderFactory") as mock_factory:
                    mock_provider = MagicMock()
                    mock_factory.create_provider.return_value = mock_provider

                    provider = await worker._get_provider_for_job(mock_job, mock_session)

                    mock_factory.create_provider.assert_called_once_with(
                        "vibevoice",
                        {
                            "api_url": mock_factory.create_provider.call_args[0][1]["api_url"],
                            "model_version": "7b",
                        },
                    )
                    assert provider == mock_provider


class TestTTSWorkerUpdateWorkerStats:
    """Test worker statistics update functionality."""

    @pytest.mark.asyncio
    async def test_update_worker_stats_increments_completed(self):
        """Test completed job increments jobs_completed."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                mock_session = AsyncMock()

                await worker._update_worker_stats(mock_session, completed=True)

                mock_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_worker_stats_increments_failed(self):
        """Test failed job increments jobs_failed."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                worker = TTSWorker(worker_id="tts-worker-1")

                mock_session = AsyncMock()

                await worker._update_worker_stats(mock_session, completed=False)

                mock_session.execute.assert_called_once()


class TestTTSWorkerShutdown:
    """Test graceful shutdown functionality."""

    @pytest.mark.asyncio
    async def test_shutdown_cancels_heartbeat_task(self):
        """Test shutdown cancels heartbeat task."""
        with patch("app.workers.tts_worker.create_async_engine") as mock_engine_factory:
            with patch("app.workers.tts_worker.sessionmaker") as mock_sessionmaker:
                mock_engine = AsyncMock()
                mock_engine_factory.return_value = mock_engine

                mock_session = AsyncMock()
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)

                worker = TTSWorker(worker_id="tts-worker-1")

                # Create a mock heartbeat task
                worker.heartbeat_task = asyncio.create_task(asyncio.sleep(1000))

                await worker.shutdown()

                assert worker.heartbeat_task.cancelled() or worker.heartbeat_task.done()

    @pytest.mark.asyncio
    async def test_shutdown_updates_worker_status(self):
        """Test shutdown updates worker status to shutdown."""
        with patch("app.workers.tts_worker.create_async_engine") as mock_engine_factory:
            with patch("app.workers.tts_worker.sessionmaker"):
                with patch("app.workers.tts_worker.update"):
                    mock_engine = AsyncMock()
                    mock_engine_factory.return_value = mock_engine

                    worker = TTSWorker(worker_id="tts-worker-1")

                    # Directly mock the async_session after worker creation
                    mock_session = AsyncMock()

                    mock_ctx = AsyncMock()
                    mock_ctx.__aenter__ = AsyncMock(return_value=mock_session)
                    mock_ctx.__aexit__ = AsyncMock(return_value=None)
                    worker.async_session = MagicMock(return_value=mock_ctx)

                    await worker.shutdown()

                    mock_session.execute.assert_called()
                    mock_session.commit.assert_called()

    @pytest.mark.asyncio
    async def test_shutdown_disposes_engine(self):
        """Test shutdown disposes database engine."""
        with patch("app.workers.tts_worker.create_async_engine") as mock_engine_factory:
            with patch("app.workers.tts_worker.sessionmaker") as mock_sessionmaker:
                mock_engine = AsyncMock()
                mock_engine_factory.return_value = mock_engine

                mock_session = AsyncMock()
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)

                worker = TTSWorker(worker_id="tts-worker-1")

                await worker.shutdown()

                mock_engine.dispose.assert_called_once()

    @pytest.mark.asyncio
    async def test_shutdown_handles_db_error(self):
        """Test shutdown handles database error during status update."""
        with patch("app.workers.tts_worker.create_async_engine") as mock_engine_factory:
            with patch("app.workers.tts_worker.sessionmaker") as mock_sessionmaker:
                mock_engine = AsyncMock()
                mock_engine_factory.return_value = mock_engine

                mock_session = AsyncMock()
                mock_session.execute = AsyncMock(side_effect=Exception("DB error"))
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)

                worker = TTSWorker(worker_id="tts-worker-1")

                # Should not raise
                await worker.shutdown()

                # Engine should still be disposed
                mock_engine.dispose.assert_called_once()


class TestTTSWorkerMain:
    """Test main entry point function."""

    @pytest.mark.asyncio
    async def test_main_creates_worker_with_env_worker_id(self):
        """Test main creates worker with WORKER_ID from environment."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                with patch.dict("os.environ", {"WORKER_ID": "env-tts-worker-1"}):
                    with patch("app.workers.tts_worker.TTSWorker") as mock_worker_class:
                        mock_worker = AsyncMock()
                        mock_worker_class.return_value = mock_worker

                        await main()

                        mock_worker_class.assert_called_once_with(
                            worker_id="env-tts-worker-1"
                        )

    @pytest.mark.asyncio
    async def test_main_creates_worker_with_default_id_when_no_env(self):
        """Test main creates worker with default ID when no WORKER_ID env var."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                with patch.dict("os.environ", {}, clear=True):
                    import os

                    if "WORKER_ID" in os.environ:
                        del os.environ["WORKER_ID"]

                    with patch("app.workers.tts_worker.TTSWorker") as mock_worker_class:
                        mock_worker = AsyncMock()
                        mock_worker_class.return_value = mock_worker

                        await main()

                        call_args = mock_worker_class.call_args
                        assert "worker_id" in call_args[1]
                        assert call_args[1]["worker_id"].startswith("tts-worker-")

    @pytest.mark.asyncio
    async def test_main_starts_worker(self):
        """Test main starts the worker."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                with patch("app.workers.tts_worker.TTSWorker") as mock_worker_class:
                    mock_worker = AsyncMock()
                    mock_worker_class.return_value = mock_worker

                    await main()

                    mock_worker.start.assert_called_once()

    @pytest.mark.asyncio
    async def test_main_handles_keyboard_interrupt(self):
        """Test main handles KeyboardInterrupt gracefully."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                with patch("app.workers.tts_worker.TTSWorker") as mock_worker_class:
                    mock_worker = AsyncMock()
                    mock_worker.start.side_effect = KeyboardInterrupt()
                    mock_worker_class.return_value = mock_worker

                    # Should not raise
                    await main()

    @pytest.mark.asyncio
    async def test_main_exits_on_exception(self):
        """Test main exits with code 1 on exception."""
        with patch("app.workers.tts_worker.create_async_engine"):
            with patch("app.workers.tts_worker.sessionmaker"):
                with patch("app.workers.tts_worker.TTSWorker") as mock_worker_class:
                    mock_worker = AsyncMock()
                    mock_worker.start.side_effect = Exception("Fatal error")
                    mock_worker_class.return_value = mock_worker

                    with pytest.raises(SystemExit) as exc_info:
                        await main()

                    assert exc_info.value.code == 1
