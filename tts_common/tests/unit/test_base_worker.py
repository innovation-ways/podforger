"""
Unit tests for BaseJobWorker.

Tests worker initialization, ID generation, registration, and lifecycle.
"""

import asyncio
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tts_common.worker.base_worker import BaseJobWorker
from tts_common.worker.base_processor import BaseJobProcessor
from tts_common.models.job import TTSJob


class ConcreteProcessor(BaseJobProcessor):
    """Concrete processor for testing."""

    PROVIDER_NAME = "test_worker"

    async def process_job(self, job: TTSJob) -> None:
        pass


class ConcreteWorker(BaseJobWorker):
    """Concrete worker implementation for testing."""

    @property
    def provider_name(self) -> str:
        return "test_worker"

    async def _create_processor(self) -> BaseJobProcessor:
        return ConcreteProcessor(self.db, Path(self.output_dir))


class TestWorkerIdGeneration:
    """Tests for worker ID generation."""

    def test_worker_id_format(self) -> None:
        """Test worker ID follows expected format."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        # Format: {provider}-{hostname}-{uuid8}
        parts = worker.worker_id.split("-")
        assert len(parts) >= 3
        assert parts[0] == "test_worker"

    def test_worker_id_unique(self) -> None:
        """Test each worker gets unique ID."""
        worker1 = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        worker2 = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        assert worker1.worker_id != worker2.worker_id

    def test_worker_id_contains_hostname(self) -> None:
        """Test worker ID contains hostname."""
        with patch("socket.gethostname", return_value="testhost"):
            worker = ConcreteWorker(
                database_url="postgresql://localhost/test",
                output_dir="/output",
            )
            assert "testhost" in worker.worker_id


class TestShutdownEvent:
    """Tests for shutdown event."""

    def test_shutdown_event_initialized(self) -> None:
        """Test shutdown event is initialized as unset."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        assert not worker.shutdown_event.is_set()

    def test_handle_shutdown_sets_event(self) -> None:
        """Test _handle_shutdown sets the shutdown event."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        worker._handle_shutdown()
        assert worker.shutdown_event.is_set()


class TestWorkerInit:
    """Tests for worker initialization."""

    def test_worker_stores_database_url(self) -> None:
        """Test worker stores database URL."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        assert worker.database_url == "postgresql://localhost/test"

    def test_worker_stores_output_dir(self) -> None:
        """Test worker stores output directory."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        assert worker.output_dir == "/output"

    def test_worker_db_initially_none(self) -> None:
        """Test database is None before initialize."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        assert worker.db is None

    def test_worker_processor_initially_none(self) -> None:
        """Test processor is None before initialize."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        assert worker.processor is None


class TestRegisterWorker:
    """Tests for _register_worker method."""

    @pytest.mark.asyncio
    async def test_register_worker_sql(self) -> None:
        """Test _register_worker builds correct SQL."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        mock_db = AsyncMock()
        worker.db = mock_db

        await worker._register_worker()

        mock_db.execute.assert_called_once()
        call_args = mock_db.execute.call_args[0]
        sql = call_args[0]
        assert "INSERT INTO tts_workers" in sql
        assert "ON CONFLICT" in sql

    @pytest.mark.asyncio
    async def test_register_worker_uses_worker_id(self) -> None:
        """Test _register_worker uses correct worker_id."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        mock_db = AsyncMock()
        worker.db = mock_db

        await worker._register_worker()

        call_args = mock_db.execute.call_args[0]
        # Worker ID should be the first parameter
        assert call_args[1] == worker.worker_id

    @pytest.mark.asyncio
    async def test_register_worker_raises_when_db_none(self) -> None:
        """Test _register_worker raises when database not set."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        # db is None by default
        with pytest.raises(RuntimeError, match="not initialized"):
            await worker._register_worker()


class TestHeartbeatInterval:
    """Tests for heartbeat configuration."""

    def test_default_heartbeat_interval(self) -> None:
        """Test default heartbeat interval is set."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        assert worker.heartbeat_interval > 0

    def test_custom_heartbeat_interval(self) -> None:
        """Test custom heartbeat interval is stored."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
            heartbeat_interval=60.0,
        )
        assert worker.heartbeat_interval == 60.0


class TestPollInterval:
    """Tests for poll interval configuration."""

    def test_default_poll_interval(self) -> None:
        """Test default poll interval is set."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        assert worker.poll_interval > 0

    def test_custom_poll_interval(self) -> None:
        """Test custom poll interval is stored."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
            poll_interval=10.0,
        )
        assert worker.poll_interval == 10.0


class TestShutdown:
    """Tests for shutdown method."""

    @pytest.mark.asyncio
    async def test_shutdown_updates_worker_status(self) -> None:
        """Test shutdown updates worker status to shutdown."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        mock_db = AsyncMock()
        worker.db = mock_db

        await worker.shutdown()

        # Should call execute to update status
        mock_db.execute.assert_called()
        call_args = mock_db.execute.call_args[0]
        sql = call_args[0]
        assert "shutdown" in sql.lower() or "status" in sql.lower()

    @pytest.mark.asyncio
    async def test_shutdown_closes_database(self) -> None:
        """Test shutdown closes database connection."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        mock_db = AsyncMock()
        worker.db = mock_db

        await worker.shutdown()

        mock_db.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_shutdown_when_db_none(self) -> None:
        """Test shutdown handles None database gracefully."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        # db is None
        # Should not raise
        await worker.shutdown()

    @pytest.mark.asyncio
    async def test_shutdown_handles_db_error(self) -> None:
        """Test shutdown handles database error gracefully."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        mock_db = AsyncMock()
        mock_db.execute = AsyncMock(side_effect=Exception("Connection lost"))
        worker.db = mock_db

        # Should not raise, just log warning
        await worker.shutdown()
        mock_db.close.assert_called_once()


class TestInitialize:
    """Tests for initialize method."""

    @pytest.mark.asyncio
    async def test_initialize_creates_database(self) -> None:
        """Test initialize creates database instance."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )

        with patch("tts_common.worker.base_worker.Database") as MockDatabase:
            mock_db = AsyncMock()
            MockDatabase.return_value = mock_db

            await worker.initialize()

            MockDatabase.assert_called_once_with("postgresql://localhost/test")
            mock_db.connect.assert_called_once()

    @pytest.mark.asyncio
    async def test_initialize_registers_worker(self) -> None:
        """Test initialize calls _register_worker."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )

        with patch("tts_common.worker.base_worker.Database") as MockDatabase:
            mock_db = AsyncMock()
            MockDatabase.return_value = mock_db

            await worker.initialize()

            # Verify register_worker was called (via execute)
            mock_db.execute.assert_called()

    @pytest.mark.asyncio
    async def test_initialize_creates_processor(self) -> None:
        """Test initialize creates processor."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )

        with patch("tts_common.worker.base_worker.Database") as MockDatabase:
            mock_db = AsyncMock()
            MockDatabase.return_value = mock_db

            await worker.initialize()

            assert worker.processor is not None


class TestHeartbeatLoop:
    """Tests for _heartbeat_loop method."""

    @pytest.mark.asyncio
    async def test_heartbeat_updates_database(self) -> None:
        """Test heartbeat loop updates database."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
            heartbeat_interval=0.01,  # Very short for testing
        )
        mock_db = AsyncMock()
        worker.db = mock_db

        # Run heartbeat once then stop
        async def stop_after_one():
            await asyncio.sleep(0.02)
            worker.shutdown_event.set()

        await asyncio.gather(
            worker._heartbeat_loop(),
            stop_after_one(),
        )

        # Should have called execute at least once
        assert mock_db.execute.call_count >= 1

    @pytest.mark.asyncio
    async def test_heartbeat_handles_error(self) -> None:
        """Test heartbeat loop handles database error."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
            heartbeat_interval=0.01,
        )
        mock_db = AsyncMock()
        mock_db.execute = AsyncMock(side_effect=Exception("Connection lost"))
        worker.db = mock_db

        async def stop_after_one():
            await asyncio.sleep(0.02)
            worker.shutdown_event.set()

        # Should not raise
        await asyncio.gather(
            worker._heartbeat_loop(),
            stop_after_one(),
        )

    @pytest.mark.asyncio
    async def test_heartbeat_stops_on_shutdown(self) -> None:
        """Test heartbeat loop stops when shutdown event set."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
            heartbeat_interval=10.0,  # Long interval
        )
        mock_db = AsyncMock()
        worker.db = mock_db

        # Set shutdown immediately
        worker.shutdown_event.set()

        # Should return quickly without waiting for interval
        await asyncio.wait_for(worker._heartbeat_loop(), timeout=1.0)


class TestProcessingLoop:
    """Tests for _processing_loop method."""

    @pytest.mark.asyncio
    async def test_processing_loop_polls_for_jobs(self) -> None:
        """Test processing loop polls for jobs."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
            poll_interval=0.01,
        )
        mock_db = AsyncMock()
        mock_processor = AsyncMock()
        mock_processor.poll_for_job = AsyncMock(return_value=None)
        mock_processor.poll_interval = 0.01
        worker.db = mock_db
        worker.processor = mock_processor

        async def stop_after_one():
            await asyncio.sleep(0.02)
            worker.shutdown_event.set()

        await asyncio.gather(
            worker._processing_loop(),
            stop_after_one(),
        )

        # Should have called poll_for_job at least once
        assert mock_processor.poll_for_job.call_count >= 1

    @pytest.mark.asyncio
    async def test_processing_loop_processes_job(self) -> None:
        """Test processing loop processes found jobs."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
            poll_interval=0.01,
        )
        mock_db = AsyncMock()
        mock_processor = AsyncMock()

        mock_job = TTSJob(
            job_id=1,
            segment_id=100,
            script_text="Hello",
            voice_files=["voice1.wav"],
            num_speakers=1,
            language_code="en",
            retry_count=0,
            max_retries=3,
        )

        # Return job once, then None
        call_count = 0

        async def poll_mock():
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return mock_job
            return None

        mock_processor.poll_for_job = poll_mock
        mock_processor.process_job = AsyncMock()
        mock_processor.poll_interval = 0.01
        worker.db = mock_db
        worker.processor = mock_processor

        async def stop_after_processing():
            await asyncio.sleep(0.05)
            worker.shutdown_event.set()

        await asyncio.gather(
            worker._processing_loop(),
            stop_after_processing(),
        )

        # Should have processed the job
        mock_processor.process_job.assert_called_once_with(mock_job)

    @pytest.mark.asyncio
    async def test_processing_loop_raises_when_not_initialized(self) -> None:
        """Test processing loop raises when not initialized."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
        )
        # processor and db are None

        with pytest.raises(RuntimeError, match="not initialized"):
            await worker._processing_loop()

    @pytest.mark.asyncio
    async def test_processing_loop_handles_error(self) -> None:
        """Test processing loop handles processing error."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
            poll_interval=0.01,
        )
        mock_db = AsyncMock()
        mock_processor = AsyncMock()
        mock_processor.poll_for_job = AsyncMock(side_effect=Exception("Error"))
        mock_processor.poll_interval = 0.01
        worker.db = mock_db
        worker.processor = mock_processor

        async def stop_after_error():
            await asyncio.sleep(0.1)
            worker.shutdown_event.set()

        # Should not raise, just log and continue
        await asyncio.gather(
            worker._processing_loop(),
            stop_after_error(),
        )

    @pytest.mark.asyncio
    async def test_processing_loop_updates_worker_status(self) -> None:
        """Test processing loop updates worker status when processing."""
        worker = ConcreteWorker(
            database_url="postgresql://localhost/test",
            output_dir="/output",
            poll_interval=0.01,
        )
        mock_db = AsyncMock()
        mock_processor = AsyncMock()

        mock_job = TTSJob(
            job_id=1,
            segment_id=100,
            script_text="Hello",
            voice_files=["voice1.wav"],
            num_speakers=1,
            language_code="en",
            retry_count=0,
            max_retries=3,
        )

        call_count = 0

        async def poll_mock():
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return mock_job
            return None

        mock_processor.poll_for_job = poll_mock
        mock_processor.process_job = AsyncMock()
        mock_processor.poll_interval = 0.01
        worker.db = mock_db
        worker.processor = mock_processor

        async def stop_after_processing():
            await asyncio.sleep(0.05)
            worker.shutdown_event.set()

        await asyncio.gather(
            worker._processing_loop(),
            stop_after_processing(),
        )

        # Should have called execute to update worker status
        assert mock_db.execute.call_count >= 2  # At least processing and idle
