"""
Unit tests for worker/tts_job_worker.py - TTS Job Worker Entry Point.

Tests TTS job worker including:
- Worker initialization
- Component setup (database, VibeVoice, processor)
- Signal handling
- Graceful shutdown
- Main entry point

Target: 85%+ coverage (worker entry point)
"""

import pytest
import signal
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch, call

from tts_service.worker.tts_job_worker import TTSJobWorker, main


# =============================================================================
# Test: TTSJobWorker Initialization
# =============================================================================

class TestTTSJobWorkerInit:
    """Tests for TTSJobWorker initialization."""

    def test_worker_initialization(self):
        """Test worker initializes with default state."""
        with patch("tts_service.worker.tts_job_worker.get_settings"):
            # Act
            worker = TTSJobWorker()

        # Assert
        assert worker.shutdown_event is not None
        assert worker.processor is None
        assert worker.db is None
        assert worker.vibevoice is None

    def test_worker_initialization_logs(self):
        """Test worker initialization logs message."""
        mock_logger = MagicMock()

        with patch("tts_service.worker.tts_job_worker.get_settings"):
            with patch("tts_service.worker.tts_job_worker.logger", mock_logger):
                # Act
                worker = TTSJobWorker()

        # Assert
        mock_logger.info.assert_called_once()
        assert "tts_job_worker_initialized" in str(mock_logger.info.call_args)


# =============================================================================
# Test: TTSJobWorker.initialize()
# =============================================================================

class TestTTSJobWorkerInitialize:
    """Tests for TTSJobWorker.initialize()."""

    @pytest.mark.asyncio
    async def test_initialize_sets_up_all_components(self):
        """Test initialize() sets up database, VibeVoice, and processor."""
        mock_settings = MagicMock()
        mock_settings.MODELS_DIR = "/models"
        mock_settings.VOICES_DIR = "/voices"
        mock_settings.OUTPUT_DIR = "/output"
        mock_settings.DATABASE_URL = "postgresql://test"
        mock_settings.INFERENCE_STEPS = 10
        mock_settings.POLL_INTERVAL_SECONDS = 5

        mock_db = AsyncMock()
        mock_vibevoice = AsyncMock()
        mock_vibevoice.device = "cpu"
        mock_vibevoice.available_voices = ["voice1", "voice2"]
        mock_processor = MagicMock()

        with patch("tts_service.worker.tts_job_worker.get_settings", return_value=mock_settings):
            worker = TTSJobWorker()
            worker._check_flash_attention = MagicMock()

            with patch("tts_service.worker.tts_job_worker.Database", return_value=mock_db):
                with patch("tts_service.worker.tts_job_worker.VibeVoiceClient", return_value=mock_vibevoice):
                    with patch("tts_service.worker.tts_job_worker.TTSJobProcessor", return_value=mock_processor):
                        # Act
                        await worker.initialize()

        # Assert
        mock_db.connect.assert_called_once()
        mock_vibevoice.initialize.assert_called_once()
        assert worker.db == mock_db
        assert worker.vibevoice == mock_vibevoice
        assert worker.processor == mock_processor

    @pytest.mark.asyncio
    async def test_initialize_checks_flash_attention(self):
        """Test initialize() checks for Flash Attention."""
        mock_settings = MagicMock()
        mock_settings.MODELS_DIR = "/models"
        mock_settings.VOICES_DIR = "/voices"
        mock_settings.OUTPUT_DIR = "/output"
        mock_settings.DATABASE_URL = "postgresql://test"

        mock_db = AsyncMock()
        mock_vibevoice = AsyncMock()
        mock_vibevoice.device = "cpu"
        mock_vibevoice.available_voices = []

        with patch("tts_service.worker.tts_job_worker.get_settings", return_value=mock_settings):
            worker = TTSJobWorker()
            worker._check_flash_attention = MagicMock()

            with patch("tts_service.worker.tts_job_worker.Database", return_value=mock_db):
                with patch("tts_service.worker.tts_job_worker.VibeVoiceClient", return_value=mock_vibevoice):
                    with patch("tts_service.worker.tts_job_worker.TTSJobProcessor"):
                        # Act
                        await worker.initialize()

        # Assert
        worker._check_flash_attention.assert_called_once()

    @pytest.mark.asyncio
    async def test_initialize_logs_component_info(self):
        """Test initialize() logs component initialization."""
        mock_settings = MagicMock()
        mock_settings.MODELS_DIR = "/models"
        mock_settings.VOICES_DIR = "/voices"
        mock_settings.OUTPUT_DIR = "/output"
        mock_settings.DATABASE_URL = "postgresql://test"

        mock_logger = MagicMock()
        mock_db = AsyncMock()
        mock_vibevoice = AsyncMock()
        mock_vibevoice.device = "cuda"
        mock_vibevoice.available_voices = ["v1", "v2", "v3"]

        with patch("tts_service.worker.tts_job_worker.get_settings", return_value=mock_settings):
            worker = TTSJobWorker()
            worker._check_flash_attention = MagicMock()

            with patch("tts_service.worker.tts_job_worker.Database", return_value=mock_db):
                with patch("tts_service.worker.tts_job_worker.VibeVoiceClient", return_value=mock_vibevoice):
                    with patch("tts_service.worker.tts_job_worker.TTSJobProcessor"):
                        with patch("tts_service.worker.tts_job_worker.logger", mock_logger):
                            # Act
                            await worker.initialize()

        # Assert - should log database, vibevoice, processor initialization
        assert mock_logger.info.call_count >= 4


# =============================================================================
# Test: TTSJobWorker.shutdown()
# =============================================================================

class TestTTSJobWorkerShutdown:
    """Tests for TTSJobWorker.shutdown()."""

    @pytest.mark.asyncio
    async def test_shutdown_cleans_up_vibevoice(self):
        """Test shutdown() calls VibeVoice cleanup."""
        mock_vibevoice = AsyncMock()

        with patch("tts_service.worker.tts_job_worker.get_settings"):
            worker = TTSJobWorker()
            worker.vibevoice = mock_vibevoice

            # Act
            await worker.shutdown()

        # Assert
        mock_vibevoice.cleanup.assert_called_once()

    @pytest.mark.asyncio
    async def test_shutdown_disconnects_database(self):
        """Test shutdown() disconnects database."""
        mock_db = AsyncMock()

        with patch("tts_service.worker.tts_job_worker.get_settings"):
            worker = TTSJobWorker()
            worker.db = mock_db

            # Act
            await worker.shutdown()

        # Assert
        mock_db.disconnect.assert_called_once()

    @pytest.mark.asyncio
    async def test_shutdown_logs_messages(self):
        """Test shutdown() logs shutting down and complete."""
        mock_logger = MagicMock()

        with patch("tts_service.worker.tts_job_worker.get_settings"):
            worker = TTSJobWorker()

            with patch("tts_service.worker.tts_job_worker.logger", mock_logger):
                # Act
                await worker.shutdown()

        # Assert
        shutting_down = [c for c in mock_logger.info.call_args_list
                        if "shutting_down" in str(c)]
        complete = [c for c in mock_logger.info.call_args_list
                   if "shutdown_complete" in str(c)]
        assert len(shutting_down) > 0
        assert len(complete) > 0


# =============================================================================
# Test: TTSJobWorker.run()
# =============================================================================

class TestTTSJobWorkerRun:
    """Tests for TTSJobWorker.run()."""

    @pytest.mark.asyncio
    async def test_run_requires_initialization(self):
        """Test run() raises error if processor not initialized."""
        with patch("tts_service.worker.tts_job_worker.get_settings"):
            worker = TTSJobWorker()
            # processor is None

            # Act & Assert
            with pytest.raises(RuntimeError, match="not initialized"):
                await worker.run()

    @pytest.mark.asyncio
    async def test_run_calls_processor_run(self):
        """Test run() calls processor.run() with shutdown event."""
        mock_processor = AsyncMock()

        with patch("tts_service.worker.tts_job_worker.get_settings"):
            worker = TTSJobWorker()
            worker.processor = mock_processor

            # Act
            await worker.run()

        # Assert
        mock_processor.run.assert_called_once()
        # Verify shutdown_event passed
        call_args = mock_processor.run.call_args[0]
        assert call_args[0] == worker.shutdown_event

    @pytest.mark.asyncio
    async def test_run_logs_start_and_stop(self):
        """Test run() logs start and stop messages."""
        mock_processor = AsyncMock()
        mock_logger = MagicMock()

        with patch("tts_service.worker.tts_job_worker.get_settings"):
            worker = TTSJobWorker()
            worker.processor = mock_processor

            with patch("tts_service.worker.tts_job_worker.logger", mock_logger):
                # Act
                await worker.run()

        # Assert
        start_logs = [c for c in mock_logger.info.call_args_list
                     if "tts_job_worker_loop_started" in str(c)]
        stop_logs = [c for c in mock_logger.info.call_args_list
                    if "tts_job_worker_loop_stopped" in str(c)]
        assert len(start_logs) > 0
        assert len(stop_logs) > 0


# =============================================================================
# Test: TTSJobWorker.handle_shutdown_signal()
# =============================================================================

class TestTTSJobWorkerHandleShutdownSignal:
    """Tests for TTSJobWorker.handle_shutdown_signal()."""

    def test_handle_shutdown_signal_sets_event(self):
        """Test handle_shutdown_signal() sets shutdown event."""
        with patch("tts_service.worker.tts_job_worker.get_settings"):
            worker = TTSJobWorker()
            assert not worker.shutdown_event.is_set()

            # Act
            worker.handle_shutdown_signal(signal.SIGTERM)

        # Assert
        assert worker.shutdown_event.is_set()

    def test_handle_shutdown_signal_logs(self):
        """Test handle_shutdown_signal() logs signal received."""
        mock_logger = MagicMock()

        with patch("tts_service.worker.tts_job_worker.get_settings"):
            worker = TTSJobWorker()

            with patch("tts_service.worker.tts_job_worker.logger", mock_logger):
                # Act
                worker.handle_shutdown_signal(signal.SIGINT)

        # Assert
        mock_logger.info.assert_called_once()
        assert "shutdown_signal_received" in str(mock_logger.info.call_args)


# =============================================================================
# Test: main() Entry Point
# =============================================================================

class TestMain:
    """Tests for main() entry point."""

    @pytest.mark.asyncio
    async def test_main_initializes_and_runs_worker(self):
        """Test main() initializes and runs worker."""
        mock_worker = AsyncMock()
        mock_loop = MagicMock()

        with patch("tts_service.worker.tts_job_worker.TTSJobWorker", return_value=mock_worker):
            with patch("asyncio.get_event_loop", return_value=mock_loop):
                # Act
                await main()

        # Assert
        mock_worker.initialize.assert_called_once()
        mock_worker.run.assert_called_once()
        mock_worker.shutdown.assert_called_once()

    @pytest.mark.asyncio
    async def test_main_registers_signal_handlers(self):
        """Test main() registers SIGTERM and SIGINT handlers."""
        mock_worker = AsyncMock()
        mock_loop = MagicMock()

        with patch("tts_service.worker.tts_job_worker.TTSJobWorker", return_value=mock_worker):
            with patch("asyncio.get_event_loop", return_value=mock_loop):
                # Act
                await main()

        # Assert - verify signal handlers registered
        assert mock_loop.add_signal_handler.call_count == 2

    @pytest.mark.asyncio
    async def test_main_handles_keyboard_interrupt(self):
        """Test main() handles KeyboardInterrupt."""
        mock_worker = AsyncMock()
        mock_worker.run.side_effect = KeyboardInterrupt()
        mock_loop = MagicMock()
        mock_logger = MagicMock()

        with patch("tts_service.worker.tts_job_worker.TTSJobWorker", return_value=mock_worker):
            with patch("asyncio.get_event_loop", return_value=mock_loop):
                with patch("tts_service.worker.tts_job_worker.logger", mock_logger):
                    # Act
                    await main()

        # Assert
        interrupted_logs = [c for c in mock_logger.info.call_args_list
                          if "keyboard_interrupt_received" in str(c)]
        assert len(interrupted_logs) > 0
        mock_worker.shutdown.assert_called_once()

    @pytest.mark.asyncio
    async def test_main_handles_exceptions_and_exits(self):
        """Test main() handles exceptions and exits with code 1."""
        mock_worker = AsyncMock()
        mock_worker.initialize.side_effect = Exception("Fatal error")
        mock_loop = MagicMock()
        mock_logger = MagicMock()

        with patch("tts_service.worker.tts_job_worker.TTSJobWorker", return_value=mock_worker):
            with patch("asyncio.get_event_loop", return_value=mock_loop):
                with patch("tts_service.worker.tts_job_worker.logger", mock_logger):
                    with patch("sys.exit") as mock_exit:
                        # Act
                        await main()

        # Assert
        error_logs = [c for c in mock_logger.error.call_args_list
                     if "fatal_error" in str(c)]
        assert len(error_logs) > 0
        mock_exit.assert_called_once_with(1)
        mock_worker.shutdown.assert_called_once()


# =============================================================================
# Test: Flash Attention Check
# =============================================================================

class TestFlashAttentionCheck:
    """Tests for _check_flash_attention()."""

    def test_check_flash_attention_with_flash_attn_installed(self):
        """Test check logs success when flash_attn is available."""
        mock_logger = MagicMock()

        with patch("tts_service.worker.tts_job_worker.get_settings"):
            worker = TTSJobWorker()

            with patch("tts_service.worker.tts_job_worker.logger", mock_logger):
                # Mock flash_attn module
                with patch.dict('sys.modules', {'flash_attn': MagicMock(__version__="2.0.0")}):
                    # Act
                    worker._check_flash_attention()

        # Assert - should log availability
        available_logs = [c for c in mock_logger.info.call_args_list
                         if "flash_attention_available" in str(c)]
        assert len(available_logs) > 0

    def test_check_flash_attention_warns_when_not_installed(self):
        """Test check warns when flash_attn is not available."""
        mock_logger = MagicMock()

        with patch("tts_service.worker.tts_job_worker.get_settings"):
            worker = TTSJobWorker()

            with patch("tts_service.worker.tts_job_worker.logger", mock_logger):
                # Act
                worker._check_flash_attention()

        # Assert - should log warning
        warning_logs = [c for c in mock_logger.warning.call_args_list
                       if "flash_attention_disabled" in str(c)]
        assert len(warning_logs) > 0
