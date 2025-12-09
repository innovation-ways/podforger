"""
Unit tests for JobWorker.

TDD: Write tests FIRST, then implement to make them pass.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


class TestJobWorker:
    """Tests for JobWorker class."""

    @pytest.fixture
    def mock_settings(self, temp_output_dir, temp_voices_dir):
        """Create mock settings."""
        settings = MagicMock()
        settings.DATABASE_URL = "postgresql://test:test@localhost:5432/test"
        settings.VOICES_DIR = temp_voices_dir
        settings.OUTPUT_DIR = temp_output_dir
        settings.GPU_DEVICE = "cpu"
        settings.POLL_INTERVAL_SECONDS = 1.0
        settings.HEARTBEAT_INTERVAL_SECONDS = 5.0
        return settings

    @pytest.mark.asyncio
    async def test_initialize_registers_worker(self, mock_settings):
        """Test that initialize registers worker in database."""
        from chatterbox_service.worker.job_worker import JobWorker

        with patch("chatterbox_service.worker.job_worker.get_settings", return_value=mock_settings):
            with patch("chatterbox_service.worker.job_worker.Database") as mock_db_class:
                with patch("chatterbox_service.worker.job_worker.ChatterboxClient") as mock_client_class:
                    # Setup mocks
                    mock_db = MagicMock()
                    mock_db.connect = AsyncMock()
                    mock_db.execute = AsyncMock()
                    mock_db_class.return_value = mock_db

                    mock_client = MagicMock()
                    mock_client.initialize = AsyncMock(return_value={"voice0": 0.5})
                    mock_client.SAMPLE_RATE = 24000
                    mock_client_class.return_value = mock_client

                    worker = JobWorker()
                    await worker.initialize()

                    # Verify worker was registered
                    mock_db.execute.assert_called()
                    call_args = str(mock_db.execute.call_args)
                    assert "tts_workers" in call_args or "INSERT" in call_args

    @pytest.mark.asyncio
    async def test_shutdown_updates_status(self, mock_settings):
        """Test that shutdown updates worker status."""
        from chatterbox_service.worker.job_worker import JobWorker

        with patch("chatterbox_service.worker.job_worker.get_settings", return_value=mock_settings):
            with patch("chatterbox_service.worker.job_worker.Database") as mock_db_class:
                mock_db = MagicMock()
                mock_db.connect = AsyncMock()
                mock_db.execute = AsyncMock()
                mock_db.close = AsyncMock()
                mock_db_class.return_value = mock_db

                worker = JobWorker()
                worker.db = mock_db
                worker.worker_id = "test-worker-123"

                await worker.shutdown()

                # Verify status was updated to shutdown
                mock_db.execute.assert_called()
                call_args = str(mock_db.execute.call_args)
                assert "shutdown" in call_args

                # Verify database was closed
                mock_db.close.assert_called_once()

    def test_worker_id_format(self, mock_settings):
        """Test worker ID format includes hostname and unique suffix."""
        from chatterbox_service.worker.job_worker import JobWorker

        with patch("chatterbox_service.worker.job_worker.get_settings", return_value=mock_settings):
            worker = JobWorker()

            assert worker.worker_id.startswith("chatterbox-")
            assert len(worker.worker_id) > len("chatterbox-")

    @pytest.mark.asyncio
    async def test_handle_shutdown_sets_event(self, mock_settings):
        """Test shutdown signal sets shutdown event."""
        from chatterbox_service.worker.job_worker import JobWorker

        with patch("chatterbox_service.worker.job_worker.get_settings", return_value=mock_settings):
            worker = JobWorker()

            assert not worker.shutdown_event.is_set()

            worker._handle_shutdown()

            assert worker.shutdown_event.is_set()
