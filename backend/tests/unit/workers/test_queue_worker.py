"""
Unit tests for queue_worker.py - Queue Worker Process.

Tests the background worker that polls the task queue database and executes tasks.

Following TDD best practices:
- Test initialization
- Test worker loop behavior
- Test task execution with various scenarios
- Test signal handling and graceful shutdown
- Test cleanup of completed tasks
- Target: 80%+ coverage
"""

import asyncio
import signal
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock

import pytest

from app.workers.queue_worker import QueueWorker, main


class TestQueueWorkerInit:
    """Test QueueWorker initialization."""

    def test_init_with_defaults(self):
        """Test initialization with default parameters."""
        with patch("app.workers.queue_worker.create_async_engine") as mock_engine:
            with patch("app.workers.queue_worker.sessionmaker") as mock_session:
                worker = QueueWorker(worker_id="test-worker-1")

                assert worker.worker_id == "test-worker-1"
                assert worker.poll_interval == 1.0
                assert worker.max_concurrent_tasks == 5
                assert worker.should_stop is False
                assert worker.running_tasks == {}
                assert worker.task_queue_service is None

    def test_init_with_custom_parameters(self):
        """Test initialization with custom parameters."""
        with patch("app.workers.queue_worker.create_async_engine") as mock_engine:
            with patch("app.workers.queue_worker.sessionmaker") as mock_session:
                worker = QueueWorker(
                    worker_id="custom-worker",
                    poll_interval=5.0,
                    max_concurrent_tasks=10,
                    database_url="postgresql+asyncpg://test:test@localhost/test",
                )

                assert worker.worker_id == "custom-worker"
                assert worker.poll_interval == 5.0
                assert worker.max_concurrent_tasks == 10

    def test_init_uses_settings_database_url_when_not_provided(self):
        """Test initialization uses settings DATABASE_URL when not provided."""
        with patch("app.workers.queue_worker.settings") as mock_settings:
            mock_settings.DATABASE_URL = "postgresql+asyncpg://default:default@localhost/db"
            with patch("app.workers.queue_worker.create_async_engine") as mock_engine:
                with patch("app.workers.queue_worker.sessionmaker"):
                    worker = QueueWorker(worker_id="test-worker")

                    mock_engine.assert_called_once()
                    call_args = mock_engine.call_args
                    assert call_args[0][0] == "postgresql+asyncpg://default:default@localhost/db"

    def test_init_creates_async_engine(self):
        """Test initialization creates async database engine."""
        with patch("app.workers.queue_worker.create_async_engine") as mock_engine:
            with patch("app.workers.queue_worker.sessionmaker"):
                worker = QueueWorker(
                    worker_id="test-worker",
                    database_url="postgresql+asyncpg://test@localhost/test",
                )

                mock_engine.assert_called_once()


class TestQueueWorkerSignalHandler:
    """Test signal handler functionality."""

    def test_signal_handler_sets_should_stop(self):
        """Test signal handler sets should_stop flag."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker"):
                worker = QueueWorker(worker_id="test-worker")

                assert worker.should_stop is False

                # Call signal handler with SIGTERM
                worker._signal_handler(signal.SIGTERM, None)

                assert worker.should_stop is True

    def test_signal_handler_with_sigint(self):
        """Test signal handler with SIGINT."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker"):
                worker = QueueWorker(worker_id="test-worker")

                worker._signal_handler(signal.SIGINT, None)

                assert worker.should_stop is True


class TestQueueWorkerStart:
    """Test worker start functionality."""

    @pytest.mark.asyncio
    async def test_start_sets_up_signal_handlers(self):
        """Test start method sets up signal handlers."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker"):
                with patch.object(signal, "signal") as mock_signal:
                    worker = QueueWorker(worker_id="test-worker")

                    # Mock the worker loop to return immediately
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
    async def test_start_runs_worker_loop(self):
        """Test start method runs the worker loop."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker"):
                worker = QueueWorker(worker_id="test-worker")

                worker._run_worker_loop = AsyncMock()
                worker.shutdown = AsyncMock()

                await worker.start()

                worker._run_worker_loop.assert_called_once()

    @pytest.mark.asyncio
    async def test_start_calls_shutdown_on_completion(self):
        """Test start method calls shutdown when loop completes."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker"):
                worker = QueueWorker(worker_id="test-worker")

                worker._run_worker_loop = AsyncMock()
                worker.shutdown = AsyncMock()

                await worker.start()

                worker.shutdown.assert_called_once()

    @pytest.mark.asyncio
    async def test_start_calls_shutdown_on_exception(self):
        """Test start method calls shutdown even when loop raises exception."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker"):
                worker = QueueWorker(worker_id="test-worker")

                worker._run_worker_loop = AsyncMock(side_effect=Exception("Test error"))
                worker.shutdown = AsyncMock()

                with pytest.raises(Exception, match="Test error"):
                    await worker.start()

                worker.shutdown.assert_called_once()


class TestQueueWorkerLoop:
    """Test main worker loop functionality."""

    @pytest.mark.asyncio
    async def test_worker_loop_stops_when_should_stop_is_true(self):
        """Test worker loop exits when should_stop is True."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker") as mock_sessionmaker:
                worker = QueueWorker(worker_id="test-worker")
                worker.should_stop = True

                # Should return immediately
                await worker._run_worker_loop()

    @pytest.mark.asyncio
    async def test_worker_loop_dequeues_task(self):
        """Test worker loop dequeues tasks from service."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker") as mock_sessionmaker:
                # Create mock session
                mock_session = AsyncMock()
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )

                # Set up session context manager
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)

                worker = QueueWorker(worker_id="test-worker", poll_interval=0.01)

                # Create mock task
                mock_task = MagicMock()
                mock_task.task_id = 1
                mock_task.task_type = "test_task"

                call_count = 0

                async def mock_dequeue():
                    nonlocal call_count
                    call_count += 1
                    if call_count == 1:
                        return mock_task
                    worker.should_stop = True
                    return None

                with patch("app.workers.queue_worker.TaskQueueService") as mock_service_class:
                    mock_service = AsyncMock()
                    mock_service.dequeue = mock_dequeue
                    mock_service_class.return_value = mock_service

                    worker._execute_task = AsyncMock()
                    worker._cleanup_completed_tasks = AsyncMock()

                    await worker._run_worker_loop()

                    # Verify dequeue was called
                    assert call_count >= 1

    @pytest.mark.asyncio
    async def test_worker_loop_respects_max_concurrent_tasks(self):
        """Test worker loop waits when at max capacity."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker") as mock_sessionmaker:
                # Create mock session context manager
                mock_session = AsyncMock()
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )

                worker = QueueWorker(
                    worker_id="test-worker",
                    max_concurrent_tasks=2,
                    poll_interval=0.01,
                )

                # Pre-fill running tasks to max capacity with mocked done() returning False
                mock_task1 = MagicMock()
                mock_task1.done.return_value = False
                mock_task2 = MagicMock()
                mock_task2.done.return_value = False
                worker.running_tasks = {1: mock_task1, 2: mock_task2}

                with patch("app.workers.queue_worker.TaskQueueService") as mock_service_class:
                    mock_service = AsyncMock()
                    mock_service.dequeue = AsyncMock(return_value=None)
                    mock_service_class.return_value = mock_service

                    sleep_count = 0

                    original_sleep = asyncio.sleep

                    async def mock_sleep(interval):
                        nonlocal sleep_count
                        sleep_count += 1
                        if sleep_count >= 1:
                            worker.should_stop = True
                        # Return immediately to avoid timeout
                        return

                    with patch("asyncio.sleep", side_effect=mock_sleep):
                        await worker._run_worker_loop()

                    # At capacity, dequeue should not be called since we skip polling
                    mock_service.dequeue.assert_not_called()


class TestQueueWorkerExecuteTask:
    """Test task execution functionality."""

    @pytest.mark.asyncio
    async def test_execute_task_calls_executor(self):
        """Test task execution calls the registered executor."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker") as mock_sessionmaker:
                # Setup mock session
                mock_session = AsyncMock()
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )

                worker = QueueWorker(worker_id="test-worker")

                # Create mock task
                mock_task = MagicMock()
                mock_task.task_id = 1
                mock_task.task_type = "test_task"
                mock_task.task_payload = {"key": "value"}

                # Mock executor
                mock_executor = AsyncMock()

                with patch("app.workers.queue_worker.TaskQueueService") as mock_service_class:
                    mock_service = AsyncMock()
                    mock_service_class.return_value = mock_service

                    with patch(
                        "app.tasks.registry.get_task_executor",
                        return_value=mock_executor,
                    ):
                        await worker._execute_task(mock_task)

                        mock_executor.assert_called_once_with({"key": "value"})

    @pytest.mark.asyncio
    async def test_execute_task_marks_completed_on_success(self):
        """Test task is marked completed on successful execution."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )

                worker = QueueWorker(worker_id="test-worker")

                mock_task = MagicMock()
                mock_task.task_id = 1
                mock_task.task_type = "test_task"
                mock_task.task_payload = {}

                with patch("app.workers.queue_worker.TaskQueueService") as mock_service_class:
                    mock_service = AsyncMock()
                    mock_service_class.return_value = mock_service

                    with patch(
                        "app.tasks.registry.get_task_executor",
                        return_value=AsyncMock(),
                    ):
                        await worker._execute_task(mock_task)

                        mock_service.complete_task.assert_called_once_with(1)

    @pytest.mark.asyncio
    async def test_execute_task_handles_missing_executor(self):
        """Test task execution handles missing executor gracefully."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )

                worker = QueueWorker(worker_id="test-worker")

                mock_task = MagicMock()
                mock_task.task_id = 1
                mock_task.task_type = "unknown_task"
                mock_task.task_payload = {}

                with patch("app.workers.queue_worker.TaskQueueService") as mock_service_class:
                    mock_service = AsyncMock()
                    mock_service_class.return_value = mock_service

                    with patch(
                        "app.tasks.registry.get_task_executor",
                        return_value=None,
                    ):
                        await worker._execute_task(mock_task)

                        mock_service.fail_task.assert_called_once()
                        call_args = mock_service.fail_task.call_args
                        assert call_args[0][0] == 1
                        assert "No executor registered" in call_args[0][1]

    @pytest.mark.asyncio
    async def test_execute_task_handles_executor_exception(self):
        """Test task execution handles executor exceptions."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )

                worker = QueueWorker(worker_id="test-worker")

                mock_task = MagicMock()
                mock_task.task_id = 1
                mock_task.task_type = "failing_task"
                mock_task.task_payload = {}

                mock_executor = AsyncMock(side_effect=ValueError("Test execution error"))

                with patch("app.workers.queue_worker.TaskQueueService") as mock_service_class:
                    mock_service = AsyncMock()
                    mock_service_class.return_value = mock_service

                    with patch(
                        "app.tasks.registry.get_task_executor",
                        return_value=mock_executor,
                    ):
                        await worker._execute_task(mock_task)

                        mock_service.fail_task.assert_called_once()
                        call_args = mock_service.fail_task.call_args
                        assert call_args[0][0] == 1
                        assert "Test execution error" in call_args[0][1]

    @pytest.mark.asyncio
    async def test_execute_task_handles_timeout(self):
        """Test task execution handles timeout."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )

                worker = QueueWorker(worker_id="test-worker")

                mock_task = MagicMock()
                mock_task.task_id = 1
                mock_task.task_type = "slow_task"
                mock_task.task_payload = {}

                with patch("app.workers.queue_worker.TaskQueueService") as mock_service_class:
                    mock_service = AsyncMock()
                    mock_service_class.return_value = mock_service

                    # Use AsyncMock to avoid unawaited coroutine warning
                    # when asyncio.wait_for is mocked to raise immediately
                    with patch(
                        "app.tasks.registry.get_task_executor",
                        return_value=AsyncMock(),
                    ):
                        with patch("asyncio.wait_for", side_effect=asyncio.TimeoutError):
                            await worker._execute_task(mock_task)

                            mock_service.fail_task.assert_called_once()
                            call_args = mock_service.fail_task.call_args
                            assert "timed out" in call_args[0][1]

    @pytest.mark.asyncio
    async def test_execute_task_removes_from_running_tasks_on_completion(self):
        """Test task is removed from running_tasks after execution."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )

                worker = QueueWorker(worker_id="test-worker")
                worker.running_tasks[1] = AsyncMock()

                mock_task = MagicMock()
                mock_task.task_id = 1
                mock_task.task_type = "test_task"
                mock_task.task_payload = {}

                with patch("app.workers.queue_worker.TaskQueueService") as mock_service_class:
                    mock_service = AsyncMock()
                    mock_service_class.return_value = mock_service

                    with patch(
                        "app.tasks.registry.get_task_executor",
                        return_value=AsyncMock(),
                    ):
                        await worker._execute_task(mock_task)

                        assert 1 not in worker.running_tasks

    @pytest.mark.asyncio
    async def test_execute_task_timeout_by_task_type_generate_episode_audio(self):
        """Test task timeout is 1 hour for generate_episode_audio."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )

                worker = QueueWorker(worker_id="test-worker")

                mock_task = MagicMock()
                mock_task.task_id = 1
                mock_task.task_type = "generate_episode_audio"
                mock_task.task_payload = {}

                with patch("app.workers.queue_worker.TaskQueueService") as mock_service_class:
                    mock_service = AsyncMock()
                    mock_service_class.return_value = mock_service

                    with patch(
                        "app.tasks.registry.get_task_executor",
                        return_value=AsyncMock(),
                    ):
                        with patch("asyncio.wait_for") as mock_wait_for:
                            mock_wait_for.return_value = None
                            await worker._execute_task(mock_task)

                            # Verify timeout was 3600 (1 hour)
                            call_args = mock_wait_for.call_args
                            assert call_args[1]["timeout"] == 3600

    @pytest.mark.asyncio
    async def test_execute_task_timeout_by_task_type_generate_episode_scripts(self):
        """Test task timeout is 30 min for generate_episode_scripts."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )

                worker = QueueWorker(worker_id="test-worker")

                mock_task = MagicMock()
                mock_task.task_id = 1
                mock_task.task_type = "generate_episode_scripts"
                mock_task.task_payload = {}

                with patch("app.workers.queue_worker.TaskQueueService") as mock_service_class:
                    mock_service = AsyncMock()
                    mock_service_class.return_value = mock_service

                    with patch(
                        "app.tasks.registry.get_task_executor",
                        return_value=AsyncMock(),
                    ):
                        with patch("asyncio.wait_for") as mock_wait_for:
                            mock_wait_for.return_value = None
                            await worker._execute_task(mock_task)

                            call_args = mock_wait_for.call_args
                            assert call_args[1]["timeout"] == 1800

    @pytest.mark.asyncio
    async def test_execute_task_timeout_by_task_type_rss_fetch(self):
        """Test task timeout is 10 min for rss_fetch tasks."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )

                worker = QueueWorker(worker_id="test-worker")

                mock_task = MagicMock()
                mock_task.task_id = 1
                mock_task.task_type = "rss_fetch_content"
                mock_task.task_payload = {}

                with patch("app.workers.queue_worker.TaskQueueService") as mock_service_class:
                    mock_service = AsyncMock()
                    mock_service_class.return_value = mock_service

                    with patch(
                        "app.tasks.registry.get_task_executor",
                        return_value=AsyncMock(),
                    ):
                        with patch("asyncio.wait_for") as mock_wait_for:
                            mock_wait_for.return_value = None
                            await worker._execute_task(mock_task)

                            call_args = mock_wait_for.call_args
                            assert call_args[1]["timeout"] == 600

    @pytest.mark.asyncio
    async def test_execute_task_timeout_by_task_type_episode_generation(self):
        """Test task timeout is 2 hours for episode_generation orchestrator task.

        Regression test: episode_generation was using 300s default timeout,
        causing timeouts for episodes that take longer than 5 minutes to generate.
        """
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )

                worker = QueueWorker(worker_id="test-worker")

                mock_task = MagicMock()
                mock_task.task_id = 1
                mock_task.task_type = "episode_generation"
                mock_task.task_payload = {}

                with patch("app.workers.queue_worker.TaskQueueService") as mock_service_class:
                    mock_service = AsyncMock()
                    mock_service_class.return_value = mock_service

                    with patch(
                        "app.tasks.registry.get_task_executor",
                        return_value=AsyncMock(),
                    ):
                        with patch("asyncio.wait_for") as mock_wait_for:
                            mock_wait_for.return_value = None
                            await worker._execute_task(mock_task)

                            # Verify timeout is 7200 (2 hours) for orchestrator tasks
                            call_args = mock_wait_for.call_args
                            assert call_args[1]["timeout"] == 7200

    @pytest.mark.asyncio
    async def test_execute_task_timeout_by_task_type_episode_full_generation(self):
        """Test task timeout is 2 hours for episode_full_generation orchestrator task.

        Regression test: episode_full_generation was using 300s default timeout,
        causing timeouts for episodes that take longer than 5 minutes to generate.
        """
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )

                worker = QueueWorker(worker_id="test-worker")

                mock_task = MagicMock()
                mock_task.task_id = 1
                mock_task.task_type = "episode_full_generation"
                mock_task.task_payload = {}

                with patch("app.workers.queue_worker.TaskQueueService") as mock_service_class:
                    mock_service = AsyncMock()
                    mock_service_class.return_value = mock_service

                    with patch(
                        "app.tasks.registry.get_task_executor",
                        return_value=AsyncMock(),
                    ):
                        with patch("asyncio.wait_for") as mock_wait_for:
                            mock_wait_for.return_value = None
                            await worker._execute_task(mock_task)

                            # Verify timeout is 7200 (2 hours) for orchestrator tasks
                            call_args = mock_wait_for.call_args
                            assert call_args[1]["timeout"] == 7200

    @pytest.mark.asyncio
    async def test_execute_task_timeout_by_task_type_scheduled_episode_creation(self):
        """Test task timeout is 2 hours for scheduled_episode_creation orchestrator task.

        Regression test: scheduled_episode_creation was using 300s default timeout,
        causing timeouts for scheduled episodes that take longer than 5 minutes.
        """
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )

                worker = QueueWorker(worker_id="test-worker")

                mock_task = MagicMock()
                mock_task.task_id = 1
                mock_task.task_type = "scheduled_episode_creation"
                mock_task.task_payload = {}

                with patch("app.workers.queue_worker.TaskQueueService") as mock_service_class:
                    mock_service = AsyncMock()
                    mock_service_class.return_value = mock_service

                    with patch(
                        "app.tasks.registry.get_task_executor",
                        return_value=AsyncMock(),
                    ):
                        with patch("asyncio.wait_for") as mock_wait_for:
                            mock_wait_for.return_value = None
                            await worker._execute_task(mock_task)

                            # Verify timeout is 7200 (2 hours) for orchestrator tasks
                            call_args = mock_wait_for.call_args
                            assert call_args[1]["timeout"] == 7200

    @pytest.mark.asyncio
    async def test_execute_task_timeout_default_for_other_tasks(self):
        """Test task timeout is 300s (5 min) for tasks not explicitly configured."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker") as mock_sessionmaker:
                mock_session = AsyncMock()
                mock_session.__aenter__ = AsyncMock(return_value=mock_session)
                mock_session.__aexit__ = AsyncMock(return_value=None)
                mock_sessionmaker.return_value = MagicMock(
                    __call__=MagicMock(return_value=mock_session)
                )

                worker = QueueWorker(worker_id="test-worker")

                mock_task = MagicMock()
                mock_task.task_id = 1
                mock_task.task_type = "some_other_task"
                mock_task.task_payload = {}

                with patch("app.workers.queue_worker.TaskQueueService") as mock_service_class:
                    mock_service = AsyncMock()
                    mock_service_class.return_value = mock_service

                    with patch(
                        "app.tasks.registry.get_task_executor",
                        return_value=AsyncMock(),
                    ):
                        with patch("asyncio.wait_for") as mock_wait_for:
                            mock_wait_for.return_value = None
                            await worker._execute_task(mock_task)

                            # Verify default timeout is 300s (5 minutes)
                            call_args = mock_wait_for.call_args
                            assert call_args[1]["timeout"] == 300


class TestQueueWorkerCleanupCompletedTasks:
    """Test cleanup of completed tasks."""

    @pytest.mark.asyncio
    async def test_cleanup_completed_tasks_removes_done_tasks(self):
        """Test cleanup removes tasks that are done."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker"):
                worker = QueueWorker(worker_id="test-worker")

                # Create mock tasks - some done, some not
                done_task = MagicMock()
                done_task.done.return_value = True

                running_task = MagicMock()
                running_task.done.return_value = False

                worker.running_tasks = {
                    1: done_task,
                    2: running_task,
                    3: done_task,
                }

                await worker._cleanup_completed_tasks()

                # Done tasks should be removed
                assert 1 not in worker.running_tasks
                assert 3 not in worker.running_tasks
                # Running task should remain
                assert 2 in worker.running_tasks

    @pytest.mark.asyncio
    async def test_cleanup_completed_tasks_handles_empty_running_tasks(self):
        """Test cleanup handles empty running_tasks dict."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker"):
                worker = QueueWorker(worker_id="test-worker")
                worker.running_tasks = {}

                # Should not raise
                await worker._cleanup_completed_tasks()

                assert worker.running_tasks == {}


class TestQueueWorkerShutdown:
    """Test graceful shutdown functionality."""

    @pytest.mark.asyncio
    async def test_shutdown_disposes_engine(self):
        """Test shutdown disposes database engine."""
        with patch("app.workers.queue_worker.create_async_engine") as mock_engine_factory:
            with patch("app.workers.queue_worker.sessionmaker"):
                mock_engine = AsyncMock()
                mock_engine_factory.return_value = mock_engine

                worker = QueueWorker(worker_id="test-worker")

                await worker.shutdown()

                mock_engine.dispose.assert_called_once()

    @pytest.mark.asyncio
    async def test_shutdown_waits_for_running_tasks(self):
        """Test shutdown waits for running tasks to complete."""
        with patch("app.workers.queue_worker.create_async_engine") as mock_engine_factory:
            with patch("app.workers.queue_worker.sessionmaker"):
                mock_engine = AsyncMock()
                mock_engine_factory.return_value = mock_engine

                worker = QueueWorker(worker_id="test-worker")

                # Add a running task
                running_task = asyncio.create_task(asyncio.sleep(0.01))
                worker.running_tasks = {1: running_task}

                await worker.shutdown()

                # Task should be done after shutdown
                assert running_task.done()

    @pytest.mark.asyncio
    async def test_shutdown_handles_timeout_waiting_for_tasks(self):
        """Test shutdown handles timeout when waiting for tasks."""
        with patch("app.workers.queue_worker.create_async_engine") as mock_engine_factory:
            with patch("app.workers.queue_worker.sessionmaker"):
                mock_engine = AsyncMock()
                mock_engine_factory.return_value = mock_engine

                worker = QueueWorker(worker_id="test-worker")

                # Add a task that would take forever
                async def long_running():
                    await asyncio.sleep(1000)

                running_task = asyncio.create_task(long_running())
                worker.running_tasks = {1: running_task}

                # Patch wait_for to close the coroutine before raising TimeoutError
                # to avoid "coroutine was never awaited" warning
                async def mock_wait_for_with_cleanup(coro, timeout):
                    coro.close()  # Clean up the coroutine
                    raise asyncio.TimeoutError()

                with patch("asyncio.wait_for", side_effect=mock_wait_for_with_cleanup):
                    # Should not raise
                    await worker.shutdown()

                # Cancel the task to clean up
                running_task.cancel()
                try:
                    await running_task
                except asyncio.CancelledError:
                    pass


class TestQueueWorkerMain:
    """Test main entry point function."""

    @pytest.mark.asyncio
    async def test_main_creates_worker_with_env_worker_id(self):
        """Test main creates worker with WORKER_ID from environment."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker"):
                with patch.dict("os.environ", {"WORKER_ID": "env-worker-1"}):
                    with patch("app.workers.queue_worker.QueueWorker") as mock_worker_class:
                        mock_worker = AsyncMock()
                        mock_worker_class.return_value = mock_worker

                        await main()

                        mock_worker_class.assert_called_once_with(worker_id="env-worker-1")

    @pytest.mark.asyncio
    async def test_main_creates_worker_with_default_id_when_no_env(self):
        """Test main creates worker with default ID when no WORKER_ID env var."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker"):
                with patch.dict("os.environ", {}, clear=True):
                    # Remove WORKER_ID if present
                    import os

                    if "WORKER_ID" in os.environ:
                        del os.environ["WORKER_ID"]

                    with patch("app.workers.queue_worker.QueueWorker") as mock_worker_class:
                        mock_worker = AsyncMock()
                        mock_worker_class.return_value = mock_worker

                        await main()

                        call_args = mock_worker_class.call_args
                        assert "worker_id" in call_args[1]
                        assert call_args[1]["worker_id"].startswith("worker-")

    @pytest.mark.asyncio
    async def test_main_starts_worker(self):
        """Test main starts the worker."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker"):
                with patch("app.workers.queue_worker.QueueWorker") as mock_worker_class:
                    mock_worker = AsyncMock()
                    mock_worker_class.return_value = mock_worker

                    await main()

                    mock_worker.start.assert_called_once()

    @pytest.mark.asyncio
    async def test_main_handles_keyboard_interrupt(self):
        """Test main handles KeyboardInterrupt gracefully."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker"):
                with patch("app.workers.queue_worker.QueueWorker") as mock_worker_class:
                    mock_worker = AsyncMock()
                    mock_worker.start.side_effect = KeyboardInterrupt()
                    mock_worker_class.return_value = mock_worker

                    # Should not raise
                    await main()

    @pytest.mark.asyncio
    async def test_main_exits_on_exception(self):
        """Test main exits with code 1 on exception."""
        with patch("app.workers.queue_worker.create_async_engine"):
            with patch("app.workers.queue_worker.sessionmaker"):
                with patch("app.workers.queue_worker.QueueWorker") as mock_worker_class:
                    mock_worker = AsyncMock()
                    mock_worker.start.side_effect = Exception("Fatal error")
                    mock_worker_class.return_value = mock_worker

                    with pytest.raises(SystemExit) as exc_info:
                        await main()

                    assert exc_info.value.code == 1
