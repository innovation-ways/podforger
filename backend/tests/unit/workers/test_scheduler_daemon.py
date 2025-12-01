"""
Unit tests for scheduler_daemon.py - Scheduler Daemon Process.

Tests the background daemon that manages cron-style scheduled tasks.

Following TDD best practices:
- Test initialization
- Test scheduler loop behavior
- Test signal handling and graceful shutdown
- Test schedule processing
- Target: 80%+ coverage
"""

import asyncio
import signal
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.workers.scheduler_daemon import SchedulerDaemon, main


class TestSchedulerDaemonInit:
    """Test SchedulerDaemon initialization."""

    def test_init_with_defaults(self):
        """Test initialization with default parameters."""
        with patch("app.workers.scheduler_daemon.create_async_engine") as mock_engine:
            with patch("app.workers.scheduler_daemon.sessionmaker") as mock_session:
                daemon = SchedulerDaemon()

                assert daemon.daemon_id == "scheduler-daemon"
                assert daemon.poll_interval == 60.0
                assert daemon.should_stop is False

    def test_init_with_custom_parameters(self):
        """Test initialization with custom parameters."""
        with patch("app.workers.scheduler_daemon.create_async_engine") as mock_engine:
            with patch("app.workers.scheduler_daemon.sessionmaker") as mock_session:
                daemon = SchedulerDaemon(
                    daemon_id="custom-daemon",
                    poll_interval=30.0,
                    database_url="postgresql+asyncpg://test:test@localhost/test",
                )

                assert daemon.daemon_id == "custom-daemon"
                assert daemon.poll_interval == 30.0

    def test_init_uses_settings_database_url_when_not_provided(self):
        """Test initialization uses settings DATABASE_URL when not provided."""
        with patch("app.workers.scheduler_daemon.settings") as mock_settings:
            mock_settings.DATABASE_URL = "postgresql+asyncpg://default:default@localhost/db"
            with patch("app.workers.scheduler_daemon.create_async_engine") as mock_engine:
                with patch("app.workers.scheduler_daemon.sessionmaker"):
                    daemon = SchedulerDaemon()

                    mock_engine.assert_called_once()
                    call_args = mock_engine.call_args
                    assert call_args[0][0] == "postgresql+asyncpg://default:default@localhost/db"

    def test_init_creates_async_engine(self):
        """Test initialization creates async database engine."""
        with patch("app.workers.scheduler_daemon.create_async_engine") as mock_engine:
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon(
                    database_url="postgresql+asyncpg://test@localhost/test"
                )

                mock_engine.assert_called_once()


class TestSchedulerDaemonSignalHandler:
    """Test signal handler functionality."""

    def test_signal_handler_sets_should_stop(self):
        """Test signal handler sets should_stop flag."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon()

                assert daemon.should_stop is False

                # Call signal handler with SIGTERM
                daemon._signal_handler(signal.SIGTERM, None)

                assert daemon.should_stop is True

    def test_signal_handler_with_sigint(self):
        """Test signal handler with SIGINT."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon()

                daemon._signal_handler(signal.SIGINT, None)

                assert daemon.should_stop is True


class TestSchedulerDaemonStart:
    """Test daemon start functionality."""

    @pytest.mark.asyncio
    async def test_start_sets_up_signal_handlers(self):
        """Test start method sets up signal handlers."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                with patch.object(signal, "signal") as mock_signal:
                    daemon = SchedulerDaemon()

                    # Mock the scheduler loop to return immediately
                    daemon._run_scheduler_loop = AsyncMock()
                    daemon.shutdown = AsyncMock()

                    await daemon.start()

                    # Verify signal handlers were set up
                    assert mock_signal.call_count == 2
                    calls = mock_signal.call_args_list
                    signal_nums = [call[0][0] for call in calls]
                    assert signal.SIGTERM in signal_nums
                    assert signal.SIGINT in signal_nums

    @pytest.mark.asyncio
    async def test_start_runs_scheduler_loop(self):
        """Test start method runs the scheduler loop."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon()

                daemon._run_scheduler_loop = AsyncMock()
                daemon.shutdown = AsyncMock()

                await daemon.start()

                daemon._run_scheduler_loop.assert_called_once()

    @pytest.mark.asyncio
    async def test_start_calls_shutdown_on_completion(self):
        """Test start method calls shutdown when loop completes."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon()

                daemon._run_scheduler_loop = AsyncMock()
                daemon.shutdown = AsyncMock()

                await daemon.start()

                daemon.shutdown.assert_called_once()

    @pytest.mark.asyncio
    async def test_start_calls_shutdown_on_exception(self):
        """Test start method calls shutdown even when loop raises exception."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                daemon = SchedulerDaemon()

                daemon._run_scheduler_loop = AsyncMock(side_effect=Exception("Test error"))
                daemon.shutdown = AsyncMock()

                with pytest.raises(Exception, match="Test error"):
                    await daemon.start()

                daemon.shutdown.assert_called_once()


class TestSchedulerDaemonLoop:
    """Test main scheduler loop functionality."""

    @pytest.mark.asyncio
    async def test_scheduler_loop_stops_when_should_stop_is_true(self):
        """Test scheduler loop exits when should_stop is True."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker") as mock_sessionmaker:
                daemon = SchedulerDaemon()
                daemon.should_stop = True

                # Should return immediately
                await daemon._run_scheduler_loop()

    @pytest.mark.asyncio
    async def test_scheduler_loop_processes_due_schedules(self):
        """Test scheduler loop processes due schedules."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker") as mock_sessionmaker:
                # Create mock session
                mock_session = AsyncMock()
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )

                # Set up session context manager
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)

                daemon = SchedulerDaemon(poll_interval=0.01)

                call_count = 0

                async def mock_process_due(timestamp):
                    nonlocal call_count
                    call_count += 1
                    if call_count >= 2:
                        daemon.should_stop = True
                    return 0

                with patch("app.workers.scheduler_daemon.TaskScheduler") as mock_scheduler_class:
                    mock_scheduler = AsyncMock()
                    mock_scheduler.process_due_schedules = mock_process_due
                    mock_scheduler_class.return_value = mock_scheduler

                    await daemon._run_scheduler_loop()

                    assert call_count >= 1

    @pytest.mark.asyncio
    async def test_scheduler_loop_logs_due_count_when_positive(self):
        """Test scheduler loop logs when tasks are processed."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)

                daemon = SchedulerDaemon(poll_interval=0.01)

                call_count = 0

                async def mock_process_due(timestamp):
                    nonlocal call_count
                    call_count += 1
                    if call_count >= 1:
                        daemon.should_stop = True
                    return 5  # Return positive count to trigger logging

                with patch("app.workers.scheduler_daemon.TaskScheduler") as mock_scheduler_class:
                    mock_scheduler = AsyncMock()
                    mock_scheduler.process_due_schedules = mock_process_due
                    mock_scheduler_class.return_value = mock_scheduler

                    with patch("app.workers.scheduler_daemon.logger") as mock_logger:
                        await daemon._run_scheduler_loop()

                        # Check that info was logged for due_count > 0
                        assert mock_logger.info.called

    @pytest.mark.asyncio
    async def test_scheduler_loop_handles_exception(self):
        """Test scheduler loop handles exceptions gracefully."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)

                daemon = SchedulerDaemon(poll_interval=0.01)

                call_count = 0

                def raise_on_first_call(session):
                    nonlocal call_count
                    call_count += 1
                    if call_count == 1:
                        raise Exception("Database error")
                    daemon.should_stop = True
                    mock_sched = AsyncMock()
                    mock_sched.process_due_schedules = AsyncMock(return_value=0)
                    return mock_sched

                with patch(
                    "app.workers.scheduler_daemon.TaskScheduler",
                    side_effect=raise_on_first_call,
                ):
                    # Should not raise, should continue
                    await daemon._run_scheduler_loop()

                    assert call_count >= 1

    @pytest.mark.asyncio
    async def test_scheduler_loop_passes_utc_timestamp(self):
        """Test scheduler loop passes UTC timestamp to process_due_schedules."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)

                daemon = SchedulerDaemon(poll_interval=0.01)

                captured_timestamp = None

                async def capture_timestamp(timestamp):
                    nonlocal captured_timestamp
                    captured_timestamp = timestamp
                    daemon.should_stop = True
                    return 0

                with patch("app.workers.scheduler_daemon.TaskScheduler") as mock_scheduler_class:
                    mock_scheduler = AsyncMock()
                    mock_scheduler.process_due_schedules = capture_timestamp
                    mock_scheduler_class.return_value = mock_scheduler

                    await daemon._run_scheduler_loop()

                    assert captured_timestamp is not None
                    assert captured_timestamp.tzinfo == timezone.utc


class TestSchedulerDaemonShutdown:
    """Test graceful shutdown functionality."""

    @pytest.mark.asyncio
    async def test_shutdown_disposes_engine(self):
        """Test shutdown disposes database engine."""
        with patch("app.workers.scheduler_daemon.create_async_engine") as mock_engine_factory:
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                mock_engine = AsyncMock()
                mock_engine_factory.return_value = mock_engine

                daemon = SchedulerDaemon()

                await daemon.shutdown()

                mock_engine.dispose.assert_called_once()


class TestSchedulerDaemonMain:
    """Test main entry point function."""

    @pytest.mark.asyncio
    async def test_main_creates_daemon(self):
        """Test main creates daemon."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                with patch(
                    "app.workers.scheduler_daemon.SchedulerDaemon"
                ) as mock_daemon_class:
                    mock_daemon = AsyncMock()
                    mock_daemon_class.return_value = mock_daemon

                    await main()

                    mock_daemon_class.assert_called_once()

    @pytest.mark.asyncio
    async def test_main_starts_daemon(self):
        """Test main starts the daemon."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                with patch(
                    "app.workers.scheduler_daemon.SchedulerDaemon"
                ) as mock_daemon_class:
                    mock_daemon = AsyncMock()
                    mock_daemon_class.return_value = mock_daemon

                    await main()

                    mock_daemon.start.assert_called_once()

    @pytest.mark.asyncio
    async def test_main_handles_keyboard_interrupt(self):
        """Test main handles KeyboardInterrupt gracefully."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                with patch(
                    "app.workers.scheduler_daemon.SchedulerDaemon"
                ) as mock_daemon_class:
                    mock_daemon = AsyncMock()
                    mock_daemon.start.side_effect = KeyboardInterrupt()
                    mock_daemon_class.return_value = mock_daemon

                    # Should not raise
                    await main()

    @pytest.mark.asyncio
    async def test_main_exits_on_exception(self):
        """Test main exits with code 1 on exception."""
        with patch("app.workers.scheduler_daemon.create_async_engine"):
            with patch("app.workers.scheduler_daemon.sessionmaker"):
                with patch(
                    "app.workers.scheduler_daemon.SchedulerDaemon"
                ) as mock_daemon_class:
                    mock_daemon = AsyncMock()
                    mock_daemon.start.side_effect = Exception("Fatal error")
                    mock_daemon_class.return_value = mock_daemon

                    with pytest.raises(SystemExit) as exc_info:
                        await main()

                    assert exc_info.value.code == 1
