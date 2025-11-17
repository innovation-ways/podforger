"""
Unit tests for workers/scheduler_daemon.py - Scheduler Daemon Process.

Tests scheduler daemon for cron-style scheduled tasks including:
- Daemon initialization
- Polling loop
- Task scheduling
- Signal handling
- Graceful shutdown

Target: 85%+ coverage (daemon process module)
"""

import pytest
import signal
from unittest.mock import AsyncMock, MagicMock, patch, call
from datetime import datetime, timezone

from app.workers.scheduler_daemon import SchedulerDaemon, main


# =============================================================================
# Test: SchedulerDaemon Initialization
# =============================================================================

class TestSchedulerDaemonInit:
    """Tests for SchedulerDaemon initialization."""

    def test_daemon_initialization_with_defaults(self):
        """Test daemon initializes with default parameters."""
        with patch("app.workers.scheduler_daemon.create_async_engine") as mock_engine:
            with patch("app.workers.scheduler_daemon.sessionmaker") as mock_sessionmaker:
                # Act
                daemon = SchedulerDaemon()

        # Assert
        assert daemon.daemon_id == "scheduler-daemon"
        assert daemon.poll_interval == 60.0
        assert daemon.should_stop is False

    def test_daemon_initialization_with_custom_parameters(self):
        """Test daemon initializes with custom parameters."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                # Act
                daemon = SchedulerDaemon(
                    daemon_id="custom-scheduler",
                    poll_interval=30.0,
                    database_url="postgresql://custom/db"
                )

        # Assert
        assert daemon.daemon_id == "custom-scheduler"
        assert daemon.poll_interval == 30.0

    def test_daemon_uses_settings_database_url_when_not_provided(self):
        """Test daemon uses settings DATABASE_URL when not provided."""
        with patch("app.workers.scheduler_daemon.create_async_engine") as mock_engine:
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                with patch("app.workers.scheduler_daemon.settings") as mock_settings:
                    mock_settings.DATABASE_URL = "postgresql://settings/db"
                    # Act
                    daemon = SchedulerDaemon()

        # Assert - create_async_engine called with settings URL
        mock_engine.assert_called_once()
        call_args = mock_engine.call_args[0][0]
        assert "postgresql://settings/db" in call_args

    def test_daemon_initialization_logs_parameters(self):
        """Test daemon initialization logs daemon ID and poll interval."""
        mock_logger = MagicMock()

        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                with patch("app.workers.scheduler_daemon.logger", mock_logger):
                    # Act
                    daemon = SchedulerDaemon(
                        daemon_id="test-daemon",
                        poll_interval=15.0
                    )

        # Assert
        mock_logger.info.assert_called_once()
        assert "scheduler_daemon_initialized" in str(mock_logger.info.call_args)


# =============================================================================
# Test: SchedulerDaemon.start()
# =============================================================================

class TestSchedulerDaemonStart:
    """Tests for SchedulerDaemon.start() method."""

    @pytest.mark.asyncio
    async def test_start_sets_up_signal_handlers(self):
        """Test start() sets up SIGTERM and SIGINT signal handlers."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon()
                daemon._run_scheduler_loop = AsyncMock()
                daemon.shutdown = AsyncMock()

                with patch("signal.signal") as mock_signal:
                    # Act
                    await daemon.start()

        # Assert
        signal_calls = [call[0][0] for call in mock_signal.call_args_list]
        assert signal.SIGTERM in signal_calls
        assert signal.SIGINT in signal_calls

    @pytest.mark.asyncio
    async def test_start_calls_scheduler_loop(self):
        """Test start() calls _run_scheduler_loop."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon()
                daemon._run_scheduler_loop = AsyncMock()
                daemon.shutdown = AsyncMock()

                with patch("signal.signal"):
                    # Act
                    await daemon.start()

        # Assert
        daemon._run_scheduler_loop.assert_called_once()

    @pytest.mark.asyncio
    async def test_start_calls_shutdown_on_completion(self):
        """Test start() calls shutdown() when loop completes."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon()
                daemon._run_scheduler_loop = AsyncMock()
                daemon.shutdown = AsyncMock()

                with patch("signal.signal"):
                    # Act
                    await daemon.start()

        # Assert
        daemon.shutdown.assert_called_once()

    @pytest.mark.asyncio
    async def test_start_calls_shutdown_on_exception(self):
        """Test start() calls shutdown() even when exception occurs."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon()
                daemon._run_scheduler_loop = AsyncMock(
                    side_effect=Exception("Loop error")
                )
                daemon.shutdown = AsyncMock()

                with patch("signal.signal"):
                    # Act & Assert
                    with pytest.raises(Exception, match="Loop error"):
                        await daemon.start()

        # Assert - shutdown called despite exception
        daemon.shutdown.assert_called_once()

    @pytest.mark.asyncio
    async def test_start_logs_startup(self):
        """Test start() logs daemon startup."""
        mock_logger = MagicMock()

        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon(daemon_id="test-daemon")
                daemon._run_scheduler_loop = AsyncMock()
                daemon.shutdown = AsyncMock()

                with patch("signal.signal"):
                    with patch("app.workers.scheduler_daemon.logger", mock_logger):
                        # Act
                        await daemon.start()

        # Assert
        startup_logs = [c for c in mock_logger.info.call_args_list
                       if "scheduler_daemon_starting" in str(c)]
        assert len(startup_logs) > 0

    @pytest.mark.asyncio
    async def test_start_logs_fatal_error(self):
        """Test start() logs fatal error when exception occurs."""
        mock_logger = MagicMock()

        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon()
                daemon._run_scheduler_loop = AsyncMock(
                    side_effect=Exception("Fatal error")
                )
                daemon.shutdown = AsyncMock()

                with patch("signal.signal"):
                    with patch("app.workers.scheduler_daemon.logger", mock_logger):
                        # Act & Assert
                        with pytest.raises(Exception):
                            await daemon.start()

        # Assert
        error_logs = [c for c in mock_logger.error.call_args_list
                     if "scheduler_daemon_fatal_error" in str(c)]
        assert len(error_logs) > 0


# =============================================================================
# Test: SchedulerDaemon._run_scheduler_loop()
# =============================================================================

class TestSchedulerDaemonRunSchedulerLoop:
    """Tests for SchedulerDaemon._run_scheduler_loop() method."""

    @pytest.mark.asyncio
    async def test_scheduler_loop_processes_due_schedules(self):
        """Test scheduler loop processes due schedules."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_sessionmaker.return_value.return_value.__aenter__.return_value = mock_session

                mock_scheduler = AsyncMock()
                mock_scheduler.process_due_schedules.return_value = 3  # 3 due schedules

                daemon = SchedulerDaemon()
                daemon.should_stop = False

                # Stop after first iteration
                async def stop_after_first(*args):
                    daemon.should_stop = True
                    return 3

                mock_scheduler.process_due_schedules = stop_after_first

                with patch("app.workers.scheduler_daemon.TaskScheduler", return_value=mock_scheduler):
                    with patch("asyncio.sleep"):
                        # Act
                        await daemon._run_scheduler_loop()

        # Assert - scheduler was used
        # (implicitly passes if no exception)

    @pytest.mark.asyncio
    async def test_scheduler_loop_stops_when_should_stop_is_true(self):
        """Test scheduler loop exits when should_stop is True."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon()
                daemon.should_stop = True  # Already stopped

                # Act
                await daemon._run_scheduler_loop()

        # Assert - loop exits immediately (implicitly passes)

    @pytest.mark.asyncio
    async def test_scheduler_loop_sleeps_between_iterations(self):
        """Test scheduler loop sleeps for poll_interval between iterations."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_sessionmaker.return_value.return_value.__aenter__.return_value = mock_session

                mock_scheduler = AsyncMock()
                mock_scheduler.process_due_schedules.return_value = 0

                daemon = SchedulerDaemon(poll_interval=5.0)

                # Stop after first sleep
                call_count = [0]

                async def mock_sleep(duration):
                    call_count[0] += 1
                    if call_count[0] == 1:
                        assert duration == 5.0
                        daemon.should_stop = True

                with patch("app.workers.scheduler_daemon.TaskScheduler", return_value=mock_scheduler):
                    with patch("asyncio.sleep", side_effect=mock_sleep):
                        # Act
                        await daemon._run_scheduler_loop()

        # Assert - sleep was called with correct interval

    @pytest.mark.asyncio
    async def test_scheduler_loop_logs_due_schedules_when_processed(self):
        """Test scheduler loop logs when due schedules are processed."""
        mock_logger = MagicMock()

        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_sessionmaker.return_value.return_value.__aenter__.return_value = mock_session

                mock_scheduler = AsyncMock()

                # Return 5 due schedules, then stop
                async def process_then_stop(*args):
                    daemon.should_stop = True
                    return 5

                mock_scheduler.process_due_schedules = process_then_stop

                daemon = SchedulerDaemon()
                daemon.should_stop = False

                with patch("app.workers.scheduler_daemon.TaskScheduler", return_value=mock_scheduler):
                    with patch("asyncio.sleep"):
                        with patch("app.workers.scheduler_daemon.logger", mock_logger):
                            # Act
                            await daemon._run_scheduler_loop()

        # Assert - should log processed schedules
        processed_logs = [c for c in mock_logger.info.call_args_list
                         if "scheduler_daemon_processed_schedules" in str(c)]
        assert len(processed_logs) > 0

    @pytest.mark.asyncio
    async def test_scheduler_loop_handles_exceptions_and_continues(self):
        """Test scheduler loop handles exceptions and continues processing."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_sessionmaker.return_value.return_value.__aenter__.return_value = mock_session

                mock_scheduler = AsyncMock()

                # First call raises exception, second call succeeds and stops
                call_count = [0]

                async def process_with_error(*args):
                    call_count[0] += 1
                    if call_count[0] == 1:
                        raise Exception("Database error")
                    daemon.should_stop = True
                    return 0

                mock_scheduler.process_due_schedules = process_with_error

                daemon = SchedulerDaemon()

                with patch("app.workers.scheduler_daemon.TaskScheduler", return_value=mock_scheduler):
                    with patch("asyncio.sleep"):
                        # Act
                        await daemon._run_scheduler_loop()

        # Assert - loop continued after exception (implicitly passes)

    @pytest.mark.asyncio
    async def test_scheduler_loop_logs_errors(self):
        """Test scheduler loop logs errors when exceptions occur."""
        mock_logger = MagicMock()

        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_sessionmaker.return_value.return_value.__aenter__.return_value = mock_session

                mock_scheduler = AsyncMock()

                # Raise error once, then stop
                async def error_then_stop(*args):
                    if daemon.should_stop:
                        return 0
                    daemon.should_stop = True
                    raise Exception("Processing error")

                mock_scheduler.process_due_schedules = error_then_stop

                daemon = SchedulerDaemon()

                with patch("app.workers.scheduler_daemon.TaskScheduler", return_value=mock_scheduler):
                    with patch("asyncio.sleep"):
                        with patch("app.workers.scheduler_daemon.logger", mock_logger):
                            # Act
                            await daemon._run_scheduler_loop()

        # Assert
        error_logs = [c for c in mock_logger.error.call_args_list
                     if "scheduler_daemon_loop_error" in str(c)]
        assert len(error_logs) > 0

    @pytest.mark.asyncio
    async def test_scheduler_loop_logs_start_and_stop(self):
        """Test scheduler loop logs start and stop messages."""
        mock_logger = MagicMock()

        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon()
                daemon.should_stop = True  # Exit immediately

                with patch("app.workers.scheduler_daemon.logger", mock_logger):
                    # Act
                    await daemon._run_scheduler_loop()

        # Assert
        start_logs = [c for c in mock_logger.info.call_args_list
                     if "scheduler_daemon_loop_started" in str(c)]
        stop_logs = [c for c in mock_logger.info.call_args_list
                    if "scheduler_daemon_loop_stopped" in str(c)]
        assert len(start_logs) > 0
        assert len(stop_logs) > 0


# =============================================================================
# Test: SchedulerDaemon._signal_handler()
# =============================================================================

class TestSchedulerDaemonSignalHandler:
    """Tests for SchedulerDaemon._signal_handler() method."""

    def test_signal_handler_sets_should_stop(self):
        """Test signal handler sets should_stop to True."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon()
                daemon.should_stop = False

                # Act
                daemon._signal_handler(signal.SIGTERM, None)

        # Assert
        assert daemon.should_stop is True

    def test_signal_handler_logs_signal_received(self):
        """Test signal handler logs signal received."""
        mock_logger = MagicMock()

        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon(daemon_id="test-daemon")

                with patch("app.workers.scheduler_daemon.logger", mock_logger):
                    # Act
                    daemon._signal_handler(signal.SIGTERM, None)

        # Assert
        mock_logger.warning.assert_called_once()
        assert "scheduler_daemon_shutdown_signal_received" in str(mock_logger.warning.call_args)

    def test_signal_handler_handles_sigint(self):
        """Test signal handler handles SIGINT."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon()
                daemon.should_stop = False

                # Act
                daemon._signal_handler(signal.SIGINT, None)

        # Assert
        assert daemon.should_stop is True


# =============================================================================
# Test: SchedulerDaemon.shutdown()
# =============================================================================

class TestSchedulerDaemonShutdown:
    """Tests for SchedulerDaemon.shutdown() method."""

    @pytest.mark.asyncio
    async def test_shutdown_disposes_engine(self):
        """Test shutdown() disposes database engine."""
        mock_engine = AsyncMock()

        with patch("app.workers.scheduler_daemon.create_async_engine", return_value=mock_engine):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon()

                # Act
                await daemon.shutdown()

        # Assert
        mock_engine.dispose.assert_called_once()

    @pytest.mark.asyncio
    async def test_shutdown_logs_shutdown_messages(self):
        """Test shutdown() logs shutting down and complete messages."""
        mock_logger = MagicMock()
        mock_engine = AsyncMock()

        with patch("app.workers.scheduler_daemon.create_async_engine", return_value=mock_engine):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon(daemon_id="test-daemon")

                with patch("app.workers.scheduler_daemon.logger", mock_logger):
                    # Act
                    await daemon.shutdown()

        # Assert
        assert mock_logger.info.call_count == 2
        shutting_down = [c for c in mock_logger.info.call_args_list
                        if "scheduler_daemon_shutting_down" in str(c)]
        complete = [c for c in mock_logger.info.call_args_list
                   if "scheduler_daemon_shutdown_complete" in str(c)]
        assert len(shutting_down) > 0
        assert len(complete) > 0


# =============================================================================
# Test: main() Entry Point
# =============================================================================

class TestMain:
    """Tests for main() entry point."""

    @pytest.mark.asyncio
    async def test_main_creates_daemon_and_starts(self):
        """Test main() creates daemon and calls start()."""
        mock_daemon = AsyncMock()

        with patch("app.workers.scheduler_daemon.SchedulerDaemon", return_value=mock_daemon):
            # Act
            await main()

        # Assert
        mock_daemon.start.assert_called_once()

    @pytest.mark.asyncio
    async def test_main_handles_keyboard_interrupt(self):
        """Test main() handles KeyboardInterrupt gracefully."""
        mock_daemon = AsyncMock()
        mock_daemon.start.side_effect = KeyboardInterrupt()

        mock_logger = MagicMock()

        with patch("app.workers.scheduler_daemon.SchedulerDaemon", return_value=mock_daemon):
            with patch("app.workers.scheduler_daemon.logger", mock_logger):
                # Act
                await main()

        # Assert - should log interrupted message
        interrupted_logs = [c for c in mock_logger.info.call_args_list
                          if "scheduler_daemon_interrupted" in str(c)]
        assert len(interrupted_logs) > 0

    @pytest.mark.asyncio
    async def test_main_logs_failure_and_exits_on_exception(self):
        """Test main() logs failure and exits on exception."""
        mock_daemon = AsyncMock()
        mock_daemon.start.side_effect = Exception("Startup failed")

        mock_logger = MagicMock()

        with patch("app.workers.scheduler_daemon.SchedulerDaemon", return_value=mock_daemon):
            with patch("app.workers.scheduler_daemon.logger", mock_logger):
                with patch("sys.exit") as mock_exit:
                    # Act
                    await main()

        # Assert
        failed_logs = [c for c in mock_logger.error.call_args_list
                      if "scheduler_daemon_failed" in str(c)]
        assert len(failed_logs) > 0
        mock_exit.assert_called_once_with(1)
