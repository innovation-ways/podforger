"""
Unit tests for ChatterboxJobWorker.

Tests for the Chatterbox-specific job worker that extends BaseJobWorker.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


class TestChatterboxJobWorker:
    """Tests for ChatterboxJobWorker class."""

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

    def test_worker_id_format(self, mock_settings):
        """Test worker ID format includes 'chatterbox' prefix."""
        from chatterbox_service.worker.job_worker import ChatterboxJobWorker

        with patch("chatterbox_service.worker.job_worker.get_settings", return_value=mock_settings):
            worker = ChatterboxJobWorker()

            assert worker.worker_id.startswith("chatterbox-")
            assert len(worker.worker_id) > len("chatterbox-")

    def test_provider_name_property(self, mock_settings):
        """Test provider_name property returns 'chatterbox'."""
        from chatterbox_service.worker.job_worker import ChatterboxJobWorker

        with patch("chatterbox_service.worker.job_worker.get_settings", return_value=mock_settings):
            worker = ChatterboxJobWorker()

            assert worker.provider_name == "chatterbox"

    def test_inherits_from_base_worker(self, mock_settings):
        """Test that worker inherits from BaseJobWorker."""
        from chatterbox_service.worker.job_worker import ChatterboxJobWorker
        from tts_common.worker import BaseJobWorker

        with patch("chatterbox_service.worker.job_worker.get_settings", return_value=mock_settings):
            worker = ChatterboxJobWorker()

            assert isinstance(worker, BaseJobWorker)

    def test_has_chatterbox_specific_attributes(self, mock_settings):
        """Test that worker has Chatterbox-specific attributes."""
        from chatterbox_service.worker.job_worker import ChatterboxJobWorker

        with patch("chatterbox_service.worker.job_worker.get_settings", return_value=mock_settings):
            worker = ChatterboxJobWorker()

            assert hasattr(worker, "client")
            assert hasattr(worker, "settings")

    def test_is_ready_false_initially(self, mock_settings):
        """Test is_ready returns False before initialization."""
        from chatterbox_service.worker.job_worker import ChatterboxJobWorker

        with patch("chatterbox_service.worker.job_worker.get_settings", return_value=mock_settings):
            worker = ChatterboxJobWorker()

            assert worker.is_ready is False

    @pytest.mark.asyncio
    async def test_initialize_loads_model(self, mock_settings):
        """Test initialize loads Chatterbox model."""
        from chatterbox_service.worker.job_worker import ChatterboxJobWorker

        with patch("chatterbox_service.worker.job_worker.get_settings", return_value=mock_settings):
            worker = ChatterboxJobWorker()

            # Mock the base class database initialization
            mock_db = MagicMock()
            mock_db.connect = AsyncMock()
            mock_db.execute = AsyncMock()

            with patch("tts_common.worker.base_worker.Database", return_value=mock_db):
                with patch(
                    "chatterbox_service.worker.job_worker.ChatterboxClient"
                ) as MockClient:
                    mock_client = MagicMock()
                    mock_client.initialize = AsyncMock(return_value={"voice1": 0.5})
                    mock_client.SAMPLE_RATE = 24000
                    mock_client.is_ready = True
                    mock_client.voice_cache = {"voice1": object()}
                    MockClient.return_value = mock_client

                    await worker.initialize()

                    # Verify model was loaded
                    mock_client.initialize.assert_called_once()
                    assert worker.client is not None

    @pytest.mark.asyncio
    async def test_shutdown_updates_status(self, mock_settings):
        """Test that shutdown updates worker status and cleans up."""
        from chatterbox_service.worker.job_worker import ChatterboxJobWorker

        with patch("chatterbox_service.worker.job_worker.get_settings", return_value=mock_settings):
            worker = ChatterboxJobWorker()

            mock_db = MagicMock()
            mock_db.connect = AsyncMock()
            mock_db.execute = AsyncMock()
            mock_db.close = AsyncMock()
            worker.db = mock_db
            worker.worker_id = "test-worker-123"

            # Mock client
            mock_client = MagicMock()
            mock_client.voice_cache = {"voice1": object()}
            mock_client.model = MagicMock()
            worker.client = mock_client

            await worker.shutdown()

            # Verify status was updated
            mock_db.execute.assert_called()

            # Verify database was closed
            mock_db.close.assert_called_once()

            # Verify client cleanup
            assert len(mock_client.voice_cache) == 0
            assert mock_client.model is None

    @pytest.mark.asyncio
    async def test_handle_shutdown_sets_event(self, mock_settings):
        """Test shutdown signal sets shutdown event."""
        from chatterbox_service.worker.job_worker import ChatterboxJobWorker

        with patch("chatterbox_service.worker.job_worker.get_settings", return_value=mock_settings):
            worker = ChatterboxJobWorker()

            assert not worker.shutdown_event.is_set()

            worker._handle_shutdown()

            assert worker.shutdown_event.is_set()

    def test_get_status_returns_dict(self, mock_settings):
        """Test get_status returns status dict."""
        from chatterbox_service.worker.job_worker import ChatterboxJobWorker

        with patch("chatterbox_service.worker.job_worker.get_settings", return_value=mock_settings):
            worker = ChatterboxJobWorker()

            status = worker.get_status()

            assert isinstance(status, dict)
            assert "worker_id" in status
            assert "provider" in status
            assert status["provider"] == "chatterbox"
            assert "model_loaded" in status
            assert "voices_loaded" in status

    def test_get_status_with_loaded_model(self, mock_settings):
        """Test get_status with loaded model."""
        from chatterbox_service.worker.job_worker import ChatterboxJobWorker

        with patch("chatterbox_service.worker.job_worker.get_settings", return_value=mock_settings):
            worker = ChatterboxJobWorker()

            # Mock loaded client
            mock_client = MagicMock()
            mock_client.model = MagicMock()
            mock_client.voice_cache = {"voice1": object(), "voice2": object()}
            mock_client.cached_voices = ["voice1", "voice2"]
            worker.client = mock_client

            status = worker.get_status()

            assert status["model_loaded"] is True
            assert status["voices_loaded"] == 2
            assert status["cached_voices"] == ["voice1", "voice2"]

    @pytest.mark.asyncio
    async def test_create_processor_returns_chatterbox_processor(self, mock_settings):
        """Test _create_processor returns ChatterboxJobProcessor."""
        from chatterbox_service.worker.job_worker import ChatterboxJobWorker
        from chatterbox_service.worker.job_processor import ChatterboxJobProcessor

        with patch("chatterbox_service.worker.job_worker.get_settings", return_value=mock_settings):
            worker = ChatterboxJobWorker()

            mock_db = MagicMock()
            worker.db = mock_db

            with patch(
                "chatterbox_service.worker.job_worker.ChatterboxClient"
            ) as MockClient:
                mock_client = MagicMock()
                mock_client.initialize = AsyncMock(return_value={"voice1": 0.5})
                mock_client.SAMPLE_RATE = 24000
                MockClient.return_value = mock_client

                processor = await worker._create_processor()

                assert isinstance(processor, ChatterboxJobProcessor)
                assert processor.PROVIDER_NAME == "chatterbox"


class TestBackwardsCompatibility:
    """Tests for backwards compatibility aliases."""

    def test_job_worker_alias(self, mock_settings):
        """Test JobWorker alias works."""
        with patch("chatterbox_service.worker.job_worker.get_settings", return_value=mock_settings):
            from chatterbox_service.worker import JobWorker

            worker = JobWorker()
            assert worker.provider_name == "chatterbox"

    def test_job_processor_alias(self, mock_database, temp_output_dir):
        """Test JobProcessor alias works."""
        from chatterbox_service.worker import JobProcessor

        mock_client = MagicMock()
        mock_client.SAMPLE_RATE = 24000

        processor = JobProcessor(
            db=mock_database,
            client=mock_client,
            output_dir=temp_output_dir,
        )
        assert processor.PROVIDER_NAME == "chatterbox"

    def test_tts_job_from_worker_module(self):
        """Test TTSJob is available from worker module."""
        from chatterbox_service.worker import TTSJob

        job = TTSJob(
            job_id=1,
            segment_id=100,
            script_text="Test",
            voice_files=["voice.wav"],
            num_speakers=1,
            language_code="en",
            retry_count=0,
            max_retries=3,
        )
        assert job.job_id == 1


@pytest.fixture
def mock_settings(temp_output_dir, temp_voices_dir):
    """Create mock settings (module-level fixture)."""
    settings = MagicMock()
    settings.DATABASE_URL = "postgresql://test:test@localhost:5432/test"
    settings.VOICES_DIR = temp_voices_dir
    settings.OUTPUT_DIR = temp_output_dir
    settings.GPU_DEVICE = "cpu"
    settings.POLL_INTERVAL_SECONDS = 1.0
    settings.HEARTBEAT_INTERVAL_SECONDS = 5.0
    return settings
