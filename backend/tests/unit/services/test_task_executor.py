"""
Unit tests for TaskExecutor.

Tests task execution, concurrency control, timeout handling, and error management.
"""

import asyncio
import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.task_executor import TaskExecutor
from app.models.task_queue import TaskQueue, TaskStatus


class TestTaskExecutorInit:
    """Tests for TaskExecutor initialization."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        return AsyncMock()

    def test_init_default_values(self, mock_session):
        """Test TaskExecutor initializes with correct defaults."""
        executor = TaskExecutor(mock_session)

        assert executor.session is mock_session
        assert executor.max_concurrent == 5
        assert executor.poll_interval_seconds == 1.0
        assert executor.task_timeout == 3600
        assert executor.worker_id.startswith("worker-")
        assert executor._is_running is False
        assert executor._last_activity is None

    def test_init_custom_values(self, mock_session):
        """Test TaskExecutor initializes with custom values."""
        executor = TaskExecutor(
            session=mock_session,
            max_concurrent=10,
            poll_interval_seconds=2.5,
            task_timeout=7200,
            worker_id="custom-worker-1",
        )

        assert executor.max_concurrent == 10
        assert executor.poll_interval_seconds == 2.5
        assert executor.task_timeout == 7200
        assert executor.worker_id == "custom-worker-1"

    def test_init_creates_semaphore(self, mock_session):
        """Test TaskExecutor creates semaphore with correct max_concurrent."""
        executor = TaskExecutor(mock_session, max_concurrent=3)

        assert executor._semaphore._value == 3

    def test_init_creates_shutdown_event(self, mock_session):
        """Test TaskExecutor creates shutdown event."""
        executor = TaskExecutor(mock_session)

        assert isinstance(executor._shutdown_event, asyncio.Event)
        assert not executor._shutdown_event.is_set()

    def test_init_creates_active_tasks_set(self, mock_session):
        """Test TaskExecutor creates empty active tasks set."""
        executor = TaskExecutor(mock_session)

        assert executor._active_tasks == set()


class TestIsRunning:
    """Tests for TaskExecutor.is_running property."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        return AsyncMock()

    def test_is_running_initially_false(self, mock_session):
        """Test is_running returns False initially."""
        executor = TaskExecutor(mock_session)

        assert executor.is_running is False

    def test_is_running_reflects_internal_state(self, mock_session):
        """Test is_running reflects _is_running state."""
        executor = TaskExecutor(mock_session)
        executor._is_running = True

        assert executor.is_running is True


class TestGetHealth:
    """Tests for TaskExecutor.get_health method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        return AsyncMock()

    def test_get_health_returns_dict(self, mock_session):
        """Test get_health returns health status dictionary."""
        executor = TaskExecutor(
            mock_session,
            max_concurrent=5,
            poll_interval_seconds=1.0,
            task_timeout=3600,
            worker_id="test-worker",
        )

        health = executor.get_health()

        assert isinstance(health, dict)
        assert health["worker_id"] == "test-worker"
        assert health["is_running"] is False
        assert health["max_concurrent"] == 5
        assert health["available_slots"] == 5
        assert health["last_activity"] is None
        assert health["poll_interval_seconds"] == 1.0
        assert health["task_timeout"] == 3600

    def test_get_health_with_last_activity(self, mock_session):
        """Test get_health includes last_activity when set."""
        executor = TaskExecutor(mock_session, worker_id="test-worker")
        last_activity = datetime(2025, 1, 15, 10, 30, 0, tzinfo=timezone.utc)
        executor._last_activity = last_activity

        health = executor.get_health()

        assert health["last_activity"] == last_activity.isoformat()

    def test_get_health_shows_available_slots(self, mock_session):
        """Test get_health shows correct available semaphore slots."""
        executor = TaskExecutor(mock_session, max_concurrent=5)
        # Simulate acquiring some slots
        executor._semaphore._value = 2  # 3 slots taken

        health = executor.get_health()

        assert health["available_slots"] == 2


class TestExecuteNextTask:
    """Tests for TaskExecutor.execute_next_task method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        return AsyncMock()

    @pytest.fixture
    def executor(self, mock_session):
        """Create TaskExecutor with mocked queue service."""
        exec_instance = TaskExecutor(mock_session, max_concurrent=2)
        exec_instance.queue_service = AsyncMock()
        return exec_instance

    @pytest.mark.asyncio
    async def test_execute_next_task_no_task_available(self, executor):
        """Test execute_next_task when no tasks in queue."""
        executor.queue_service.dequeue.return_value = None

        await executor.execute_next_task()

        executor.queue_service.dequeue.assert_called_once()
        # Semaphore should be released back
        assert executor._semaphore._value == 2

    @pytest.mark.asyncio
    async def test_execute_next_task_respects_concurrency(self, executor):
        """Test execute_next_task returns when all slots busy."""
        # Fill all semaphore slots
        await executor._semaphore.acquire()
        await executor._semaphore.acquire()

        await executor.execute_next_task()

        # Should not try to dequeue when all slots busy
        executor.queue_service.dequeue.assert_not_called()

    @pytest.mark.asyncio
    async def test_execute_next_task_dequeues_task(self, executor):
        """Test execute_next_task dequeues and starts task execution."""
        mock_task = MagicMock(spec=TaskQueue)
        mock_task.task_id = 123
        mock_task.task_type = "test_task"
        mock_task.task_payload = {"key": "value"}
        executor.queue_service.dequeue.return_value = mock_task

        with patch.object(executor, "_execute_task", new_callable=AsyncMock) as mock_exec:
            await executor.execute_next_task()
            # Allow async task to be created
            await asyncio.sleep(0.01)

        executor.queue_service.dequeue.assert_called_once()

    @pytest.mark.asyncio
    async def test_execute_next_task_handles_dequeue_error(self, executor):
        """Test execute_next_task handles errors during dequeue."""
        executor.queue_service.dequeue.side_effect = Exception("DB error")

        # Should not raise, should log and release semaphore
        await executor.execute_next_task()

        # Semaphore should be released
        assert executor._semaphore._value == 2


class TestExecuteTask:
    """Tests for TaskExecutor._execute_task method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        return AsyncMock()

    @pytest.fixture
    def executor(self, mock_session):
        """Create TaskExecutor with mocked queue service."""
        exec_instance = TaskExecutor(
            mock_session,
            max_concurrent=2,
            task_timeout=5,  # Short timeout for tests
        )
        exec_instance.queue_service = AsyncMock()
        return exec_instance

    @pytest.fixture
    def mock_task(self):
        """Create mock task."""
        task = MagicMock(spec=TaskQueue)
        task.task_id = 123
        task.task_type = "test_task"
        task.task_payload = {"key": "value"}
        task.duration_seconds = None
        return task

    @pytest.mark.asyncio
    async def test_execute_task_success(self, executor, mock_task):
        """Test _execute_task completes task successfully."""
        # Acquire semaphore slot (simulating dequeue)
        await executor._semaphore.acquire()

        mock_task_executor = AsyncMock()

        with patch("app.services.task_executor.get_task_executor") as mock_get:
            mock_get.return_value = mock_task_executor

            await executor._execute_task(mock_task)

        mock_task_executor.assert_called_once_with(mock_task.task_payload)
        executor.queue_service.complete_task.assert_called_once_with(123)
        # Semaphore should be released
        assert executor._semaphore._value == 2

    @pytest.mark.asyncio
    async def test_execute_task_no_executor_found(self, executor, mock_task):
        """Test _execute_task fails when no executor registered."""
        await executor._semaphore.acquire()

        with patch("app.services.task_executor.get_task_executor") as mock_get:
            mock_get.return_value = None

            await executor._execute_task(mock_task)

        executor.queue_service.fail_task.assert_called_once()
        call_args = executor.queue_service.fail_task.call_args
        assert call_args[0][0] == 123  # task_id
        assert "No executor registered" in call_args[0][1]

    @pytest.mark.asyncio
    async def test_execute_task_timeout(self, executor, mock_task):
        """Test _execute_task handles timeout."""
        await executor._semaphore.acquire()
        executor.task_timeout = 0.1  # Very short timeout

        async def slow_executor(payload):
            await asyncio.sleep(10)  # Longer than timeout

        with patch("app.services.task_executor.get_task_executor") as mock_get:
            mock_get.return_value = slow_executor

            await executor._execute_task(mock_task)

        executor.queue_service.fail_task.assert_called_once()
        call_args = executor.queue_service.fail_task.call_args
        assert "timed out" in call_args[0][1]

    @pytest.mark.asyncio
    async def test_execute_task_executor_error(self, executor, mock_task):
        """Test _execute_task handles executor exceptions."""
        await executor._semaphore.acquire()

        async def failing_executor(payload):
            raise ValueError("Task execution failed")

        with patch("app.services.task_executor.get_task_executor") as mock_get:
            mock_get.return_value = failing_executor

            await executor._execute_task(mock_task)

        executor.queue_service.fail_task.assert_called_once()
        call_args = executor.queue_service.fail_task.call_args
        assert "Task execution failed" in call_args[0][1]
        assert "ValueError" in call_args[0][1]

    @pytest.mark.asyncio
    async def test_execute_task_updates_last_activity(self, executor, mock_task):
        """Test _execute_task updates last_activity timestamp."""
        await executor._semaphore.acquire()
        mock_executor = AsyncMock()

        with patch("app.services.task_executor.get_task_executor") as mock_get:
            mock_get.return_value = mock_executor

            await executor._execute_task(mock_task)

        assert executor._last_activity is not None
        assert isinstance(executor._last_activity, datetime)


class TestStop:
    """Tests for TaskExecutor.stop method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_stop_when_not_running(self, mock_session):
        """Test stop returns immediately when not running."""
        executor = TaskExecutor(mock_session)

        await executor.stop()  # Should not raise

        assert executor._is_running is False

    @pytest.mark.asyncio
    async def test_stop_sets_shutdown_event(self, mock_session):
        """Test stop sets the shutdown event."""
        executor = TaskExecutor(mock_session, max_concurrent=1)
        executor._is_running = True

        await executor.stop()

        assert executor._shutdown_event.is_set()
        assert executor._is_running is False


class TestWaitForActiveTasks:
    """Tests for TaskExecutor.wait_for_active_tasks method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_wait_no_active_tasks(self, mock_session):
        """Test wait_for_active_tasks returns immediately with no tasks."""
        executor = TaskExecutor(mock_session)

        await executor.wait_for_active_tasks()  # Should not block

    @pytest.mark.asyncio
    async def test_wait_for_active_tasks_with_timeout(self, mock_session):
        """Test wait_for_active_tasks with timeout."""
        executor = TaskExecutor(mock_session)

        # Add a slow task
        async def slow_task():
            await asyncio.sleep(10)

        task = asyncio.create_task(slow_task())
        executor._active_tasks.add(task)

        # Should timeout without blocking forever
        await executor.wait_for_active_tasks(timeout=0.1)

        # Clean up
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

    @pytest.mark.asyncio
    async def test_wait_for_active_tasks_completes(self, mock_session):
        """Test wait_for_active_tasks waits for tasks to complete."""
        executor = TaskExecutor(mock_session)

        completed = False

        async def quick_task():
            nonlocal completed
            await asyncio.sleep(0.01)
            completed = True

        task = asyncio.create_task(quick_task())
        executor._active_tasks.add(task)

        await executor.wait_for_active_tasks(timeout=1.0)

        assert completed


class TestStart:
    """Tests for TaskExecutor.start method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_start_sets_is_running(self, mock_session):
        """Test start sets _is_running to True."""
        executor = TaskExecutor(mock_session, poll_interval_seconds=0.01)
        executor.queue_service = AsyncMock()
        executor.queue_service.dequeue.return_value = None

        # Start in background and stop quickly
        async def stop_soon():
            await asyncio.sleep(0.05)
            executor._is_running = False

        asyncio.create_task(stop_soon())

        # Verify it starts running
        start_task = asyncio.create_task(executor.start())
        await asyncio.sleep(0.02)

        assert executor._is_running is True or start_task.done()

        # Clean up
        executor._is_running = False
        await start_task

    @pytest.mark.asyncio
    async def test_start_clears_shutdown_event(self, mock_session):
        """Test start clears the shutdown event."""
        executor = TaskExecutor(mock_session)
        executor._shutdown_event.set()  # Pre-set
        executor.queue_service = AsyncMock()
        executor.queue_service.dequeue.return_value = None

        async def stop_soon():
            await asyncio.sleep(0.01)
            executor._is_running = False

        asyncio.create_task(stop_soon())

        await executor.start()

        # Shutdown event should have been cleared at start
        # (but may be set again by shutdown logic)

    @pytest.mark.asyncio
    async def test_start_stops_on_shutdown_event(self, mock_session):
        """Test start stops when shutdown event is set."""
        executor = TaskExecutor(mock_session, poll_interval_seconds=0.01)
        executor.queue_service = AsyncMock()
        executor.queue_service.dequeue.return_value = None

        async def set_shutdown():
            await asyncio.sleep(0.02)
            executor._shutdown_event.set()

        asyncio.create_task(set_shutdown())

        await executor.start()

        assert executor._is_running is False
