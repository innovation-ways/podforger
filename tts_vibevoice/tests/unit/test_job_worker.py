"""
Unit tests for VibeVoiceJobWorker.

TDD: Write tests FIRST, then implement to make them pass.
"""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


class TestVibeVoiceJobWorker:
    """Tests for VibeVoiceJobWorker class."""

    @pytest.fixture
    def worker_args(self, tmp_path):
        """Create common worker arguments."""
        models_dir = tmp_path / "models"
        models_dir.mkdir()
        voices_dir = tmp_path / "voices"
        voices_dir.mkdir()
        output_dir = tmp_path / "output"
        output_dir.mkdir()

        return {
            "database_url": "postgresql://localhost/test",
            "output_dir": str(output_dir),
            "models_dir": str(models_dir),
            "voices_dir": str(voices_dir),
            "poll_interval": 5.0,
            "heartbeat_interval": 30.0,
            "inference_steps": 8,
            "device": "cpu",
        }

    def test_provider_name_property(self, worker_args):
        """Test provider_name returns 'vibevoice'."""
        from vibevoice_service.worker.job_worker import VibeVoiceJobWorker

        worker = VibeVoiceJobWorker(**worker_args)
        assert worker.provider_name == "vibevoice"

    def test_worker_inherits_base_worker(self, worker_args):
        """Test worker inherits from BaseJobWorker."""
        from tts_common.worker.base_worker import BaseJobWorker
        from vibevoice_service.worker.job_worker import VibeVoiceJobWorker

        worker = VibeVoiceJobWorker(**worker_args)
        assert isinstance(worker, BaseJobWorker)

    def test_worker_stores_settings(self, worker_args):
        """Test worker stores settings on initialization."""
        from vibevoice_service.worker.job_worker import VibeVoiceJobWorker

        worker = VibeVoiceJobWorker(**worker_args)

        assert str(worker.models_dir) == worker_args["models_dir"]
        assert str(worker.voices_dir) == worker_args["voices_dir"]
        assert worker.inference_steps == worker_args["inference_steps"]
        assert worker.device == worker_args["device"]

    @pytest.mark.asyncio
    async def test_initialize_creates_client(self, worker_args):
        """Test initialize creates and initializes VibeVoice client."""
        from vibevoice_service.worker.job_worker import VibeVoiceJobWorker

        worker = VibeVoiceJobWorker(**worker_args)

        # Mock the VibeVoiceClient
        with patch(
            "vibevoice_service.worker.job_worker.VibeVoiceClient"
        ) as mock_client_class:
            mock_client = MagicMock()
            mock_client.initialize = AsyncMock(return_value={"voice0": 1.0})
            mock_client.is_ready = True
            mock_client.is_initialized = True
            mock_client.cached_voices = ["voice0"]
            mock_client_class.return_value = mock_client

            # Mock parent initialize
            with patch.object(
                VibeVoiceJobWorker.__bases__[0],
                "initialize",
                new_callable=AsyncMock,
            ):
                await worker.initialize()

                # Verify client was created with correct parameters
                mock_client_class.assert_called_once()
                mock_client.initialize.assert_called_once()

    @pytest.mark.asyncio
    async def test_shutdown_cleans_up_client(self, worker_args):
        """Test shutdown cleans up VibeVoice client."""
        from vibevoice_service.worker.job_worker import VibeVoiceJobWorker

        worker = VibeVoiceJobWorker(**worker_args)

        # Set up mock client
        mock_client = MagicMock()
        mock_client.cleanup = AsyncMock()
        worker.client = mock_client

        # Mock parent shutdown
        with patch.object(
            VibeVoiceJobWorker.__bases__[0],
            "shutdown",
            new_callable=AsyncMock,
        ):
            await worker.shutdown()

            mock_client.cleanup.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_processor_returns_vibevoice_processor(self, worker_args):
        """Test _create_processor returns VibeVoiceJobProcessor."""
        from vibevoice_service.worker.job_processor import VibeVoiceJobProcessor
        from vibevoice_service.worker.job_worker import VibeVoiceJobWorker

        worker = VibeVoiceJobWorker(**worker_args)

        # Set up required attributes
        mock_db = MagicMock()
        mock_client = MagicMock()
        mock_client.is_ready = True
        worker.db = mock_db
        worker.client = mock_client

        processor = await worker._create_processor()

        assert isinstance(processor, VibeVoiceJobProcessor)
        assert processor.db == mock_db
        assert processor.client == mock_client

    @pytest.mark.asyncio
    async def test_shutdown_handles_none_client(self, worker_args):
        """Test shutdown handles case where client is None."""
        from vibevoice_service.worker.job_worker import VibeVoiceJobWorker

        worker = VibeVoiceJobWorker(**worker_args)
        worker.client = None

        # Mock parent shutdown
        with patch.object(
            VibeVoiceJobWorker.__bases__[0],
            "shutdown",
            new_callable=AsyncMock,
        ):
            # Should not raise exception
            await worker.shutdown()

    def test_is_ready_returns_false_when_client_none(self, worker_args):
        """Test is_ready returns False when client is None."""
        from vibevoice_service.worker.job_worker import VibeVoiceJobWorker

        worker = VibeVoiceJobWorker(**worker_args)
        worker.client = None

        assert worker.is_ready is False

    def test_is_ready_returns_false_when_client_not_ready(self, worker_args):
        """Test is_ready returns False when client is not ready."""
        from vibevoice_service.worker.job_worker import VibeVoiceJobWorker

        worker = VibeVoiceJobWorker(**worker_args)

        mock_client = MagicMock()
        mock_client.is_ready = False
        worker.client = mock_client

        assert worker.is_ready is False

    def test_is_ready_returns_true_when_fully_initialized(self, worker_args):
        """Test is_ready returns True when all components initialized."""
        from vibevoice_service.worker.job_worker import VibeVoiceJobWorker

        worker = VibeVoiceJobWorker(**worker_args)

        mock_client = MagicMock()
        mock_client.is_ready = True
        worker.client = mock_client
        worker.db = MagicMock()
        worker.processor = MagicMock()

        assert worker.is_ready is True

    def test_get_status_returns_worker_info(self, worker_args):
        """Test get_status returns expected status info."""
        from vibevoice_service.worker.job_worker import VibeVoiceJobWorker

        worker = VibeVoiceJobWorker(**worker_args)

        mock_client = MagicMock()
        mock_client.is_initialized = True
        mock_client.cached_voices = ["voice0", "voice1"]
        worker.client = mock_client

        status = worker.get_status()

        assert "worker_id" in status
        assert status["provider"] == "vibevoice"
        assert status["model_loaded"] is True
        assert status["voices_cached"] == 2
        assert status["inference_steps"] == 8
        assert status["device"] == "cpu"

    @pytest.mark.asyncio
    async def test_create_processor_raises_without_client(self, worker_args):
        """Test _create_processor raises if client not initialized."""
        from vibevoice_service.worker.job_worker import VibeVoiceJobWorker

        worker = VibeVoiceJobWorker(**worker_args)
        worker.client = None
        worker.db = MagicMock()

        with pytest.raises(RuntimeError, match="client not initialized"):
            await worker._create_processor()

    @pytest.mark.asyncio
    async def test_create_processor_raises_without_db(self, worker_args):
        """Test _create_processor raises if database not initialized."""
        from vibevoice_service.worker.job_worker import VibeVoiceJobWorker

        worker = VibeVoiceJobWorker(**worker_args)
        worker.client = MagicMock()
        worker.db = None

        with pytest.raises(RuntimeError, match="Database not initialized"):
            await worker._create_processor()
