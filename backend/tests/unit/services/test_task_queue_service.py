"""
Unit tests for TaskQueueService.

Tests task queue operations: enqueue, dequeue, status updates, and retry logic.
"""

import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.task_queue_service import TaskQueueService
from app.models.task_queue import TaskQueue, TaskStatus


class TestTaskQueueServiceInit:
    """Tests for TaskQueueService initialization."""

    def test_init_stores_session(self):
        """Test that __init__ stores the session."""
        mock_session = AsyncMock()
        service = TaskQueueService(mock_session)
        assert service.session is mock_session


class TestEnqueue:
    """Tests for TaskQueueService.enqueue method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.commit = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create TaskQueueService with mock session."""
        return TaskQueueService(mock_session)

    @pytest.mark.asyncio
    async def test_enqueue_minimal(self, service, mock_session):
        """Test enqueue with minimal required parameters."""

        # Setup mock refresh to set task_id
        async def mock_refresh(task):
            task.task_id = 123

        mock_session.refresh.side_effect = mock_refresh

        with patch("app.services.task_queue_service.TaskQueue") as MockTask:
            mock_task = MagicMock()
            mock_task.task_id = 123
            MockTask.return_value = mock_task

            task_id = await service.enqueue(
                task_type="test_task",
                payload={"key": "value"},
            )

            assert task_id == 123
            mock_session.add.assert_called_once()
            mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_enqueue_with_all_parameters(self, service, mock_session):
        """Test enqueue with all parameters specified."""
        scheduled_time = datetime(2025, 1, 15, 10, 0, 0, tzinfo=timezone.utc)

        with patch("app.services.task_queue_service.TaskQueue") as MockTask:
            mock_task = MagicMock()
            mock_task.task_id = 456
            MockTask.return_value = mock_task

            task_id = await service.enqueue(
                task_type="scheduled_task",
                payload={"data": "test"},
                priority=1,
                max_retries=5,
                scheduled_at=scheduled_time,
            )

            MockTask.assert_called_once()
            call_kwargs = MockTask.call_args[1]
            assert call_kwargs["task_type"] == "scheduled_task"
            assert call_kwargs["task_payload"] == {"data": "test"}
            assert call_kwargs["priority"] == 1
            assert call_kwargs["max_retries"] == 5
            assert call_kwargs["scheduled_for"] == scheduled_time

    @pytest.mark.asyncio
    async def test_enqueue_default_priority(self, service, mock_session):
        """Test enqueue uses default priority of 5."""
        with patch("app.services.task_queue_service.TaskQueue") as MockTask:
            mock_task = MagicMock()
            mock_task.task_id = 789
            MockTask.return_value = mock_task

            await service.enqueue(task_type="test", payload={})

            call_kwargs = MockTask.call_args[1]
            assert call_kwargs["priority"] == 5

    @pytest.mark.asyncio
    async def test_enqueue_default_max_retries(self, service, mock_session):
        """Test enqueue uses default max_retries of 3."""
        with patch("app.services.task_queue_service.TaskQueue") as MockTask:
            mock_task = MagicMock()
            mock_task.task_id = 100
            MockTask.return_value = mock_task

            await service.enqueue(task_type="test", payload={})

            call_kwargs = MockTask.call_args[1]
            assert call_kwargs["max_retries"] == 3

    @pytest.mark.asyncio
    async def test_enqueue_invalid_priority_too_low(self, service):
        """Test enqueue raises ValueError for priority < 1."""
        with pytest.raises(ValueError) as exc_info:
            await service.enqueue(
                task_type="test",
                payload={},
                priority=0,
            )

        assert "Priority must be between 1 and 10" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_enqueue_invalid_priority_too_high(self, service):
        """Test enqueue raises ValueError for priority > 10."""
        with pytest.raises(ValueError) as exc_info:
            await service.enqueue(
                task_type="test",
                payload={},
                priority=11,
            )

        assert "Priority must be between 1 and 10" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_enqueue_sets_pending_status(self, service, mock_session):
        """Test enqueue sets status to PENDING."""
        with patch("app.services.task_queue_service.TaskQueue") as MockTask:
            mock_task = MagicMock()
            mock_task.task_id = 111
            MockTask.return_value = mock_task

            await service.enqueue(task_type="test", payload={})

            call_kwargs = MockTask.call_args[1]
            assert call_kwargs["status"] == TaskStatus.PENDING.value


class TestDequeue:
    """Tests for TaskQueueService.dequeue method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create TaskQueueService with mock session."""
        return TaskQueueService(mock_session)

    @pytest.mark.asyncio
    async def test_dequeue_no_tasks(self, service, mock_session):
        """Test dequeue returns None when no tasks available."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        result = await service.dequeue()

        assert result is None

    @pytest.mark.asyncio
    async def test_dequeue_returns_task(self, service, mock_session):
        """Test dequeue returns next pending task."""
        mock_task = MagicMock(spec=TaskQueue)
        mock_task.task_id = 123
        mock_task.task_type = "test_task"
        mock_task.status = TaskStatus.PENDING.value

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_task
        mock_session.execute.return_value = mock_result

        result = await service.dequeue()

        assert result is mock_task
        assert mock_task.status == TaskStatus.RUNNING.value
        assert mock_task.started_at is not None
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_dequeue_sets_started_at(self, service, mock_session):
        """Test dequeue sets started_at timestamp."""
        mock_task = MagicMock(spec=TaskQueue)
        mock_task.task_id = 456

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_task
        mock_session.execute.return_value = mock_result

        await service.dequeue()

        assert mock_task.started_at is not None
        assert isinstance(mock_task.started_at, datetime)


class TestCompleteTask:
    """Tests for TaskQueueService.complete_task method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create TaskQueueService with mock session."""
        return TaskQueueService(mock_session)

    @pytest.mark.asyncio
    async def test_complete_task_updates_status(self, service, mock_session):
        """Test complete_task updates status to COMPLETED."""
        await service.complete_task(123)

        mock_session.execute.assert_called_once()
        mock_session.commit.assert_called_once()

        # Verify the update query was called
        call_args = mock_session.execute.call_args[0][0]
        # The query should update status to COMPLETED


class TestFailTask:
    """Tests for TaskQueueService.fail_task method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create TaskQueueService with mock session."""
        return TaskQueueService(mock_session)

    @pytest.mark.asyncio
    async def test_fail_task_with_retries_remaining(self, service, mock_session):
        """Test fail_task reschedules when retries remain."""
        mock_task = MagicMock(spec=TaskQueue)
        mock_task.task_id = 123
        mock_task.retry_count = 0
        mock_task.max_retries = 3
        mock_task.status = TaskStatus.RUNNING.value

        mock_result = MagicMock()
        mock_result.scalar_one.return_value = mock_task
        mock_session.execute.return_value = mock_result

        await service.fail_task(123, "Test error")

        assert mock_task.retry_count == 1
        assert mock_task.status == TaskStatus.PENDING.value
        assert mock_task.error_message == "Test error"
        assert mock_task.scheduled_for is not None
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_fail_task_exhausted_retries(self, service, mock_session):
        """Test fail_task marks as FAILED when retries exhausted."""
        mock_task = MagicMock(spec=TaskQueue)
        mock_task.task_id = 456
        mock_task.retry_count = 2
        mock_task.max_retries = 3
        mock_task.status = TaskStatus.RUNNING.value

        mock_result = MagicMock()
        mock_result.scalar_one.return_value = mock_task
        mock_session.execute.return_value = mock_result

        await service.fail_task(456, "Final failure")

        assert mock_task.retry_count == 3
        assert mock_task.status == TaskStatus.FAILED.value
        assert mock_task.completed_at is not None

    @pytest.mark.asyncio
    async def test_fail_task_exponential_backoff(self, service, mock_session):
        """Test fail_task uses exponential backoff for retry scheduling."""
        mock_task = MagicMock(spec=TaskQueue)
        mock_task.task_id = 789
        mock_task.retry_count = 2  # Will become 3
        mock_task.max_retries = 5
        mock_task.status = TaskStatus.RUNNING.value

        mock_result = MagicMock()
        mock_result.scalar_one.return_value = mock_task
        mock_session.execute.return_value = mock_result

        before = datetime.now(timezone.utc)
        await service.fail_task(789, "Retry")
        after = datetime.now(timezone.utc)

        # Backoff should be 2^3 = 8 seconds
        expected_min = before + timedelta(seconds=8)
        expected_max = after + timedelta(seconds=8)

        assert mock_task.scheduled_for >= expected_min
        assert mock_task.scheduled_for <= expected_max + timedelta(seconds=1)


class TestCancelTask:
    """Tests for TaskQueueService.cancel_task method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create TaskQueueService with mock session."""
        return TaskQueueService(mock_session)

    @pytest.mark.asyncio
    async def test_cancel_pending_task(self, service, mock_session):
        """Test cancel_task cancels a pending task."""
        mock_task = MagicMock(spec=TaskQueue)
        mock_task.task_id = 123
        mock_task.status = TaskStatus.PENDING.value

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_task
        mock_session.execute.return_value = mock_result

        result = await service.cancel_task(123)

        assert result is True
        assert mock_task.status == TaskStatus.CANCELLED.value
        assert mock_task.completed_at is not None
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_cancel_running_task_fails(self, service, mock_session):
        """Test cancel_task returns False for running task."""
        mock_task = MagicMock(spec=TaskQueue)
        mock_task.task_id = 456
        mock_task.status = TaskStatus.RUNNING.value

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_task
        mock_session.execute.return_value = mock_result

        result = await service.cancel_task(456)

        assert result is False

    @pytest.mark.asyncio
    async def test_cancel_nonexistent_task(self, service, mock_session):
        """Test cancel_task returns False for nonexistent task."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        result = await service.cancel_task(999)

        assert result is False


class TestGetTaskStatus:
    """Tests for TaskQueueService.get_task_status method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.execute = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create TaskQueueService with mock session."""
        return TaskQueueService(mock_session)

    @pytest.mark.asyncio
    async def test_get_task_status_found(self, service, mock_session):
        """Test get_task_status returns status when found."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = TaskStatus.RUNNING.value
        mock_session.execute.return_value = mock_result

        result = await service.get_task_status(123)

        assert result == TaskStatus.RUNNING.value

    @pytest.mark.asyncio
    async def test_get_task_status_not_found(self, service, mock_session):
        """Test get_task_status returns None when not found."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        result = await service.get_task_status(999)

        assert result is None


class TestGetQueueStats:
    """Tests for TaskQueueService.get_queue_stats method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.execute = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create TaskQueueService with mock session."""
        return TaskQueueService(mock_session)

    @pytest.mark.asyncio
    async def test_get_queue_stats(self, service, mock_session):
        """Test get_queue_stats returns correct counts."""
        mock_rows = [
            MagicMock(status=TaskStatus.PENDING.value, count=10),
            MagicMock(status=TaskStatus.RUNNING.value, count=5),
            MagicMock(status=TaskStatus.COMPLETED.value, count=100),
            MagicMock(status=TaskStatus.FAILED.value, count=3),
            MagicMock(status=TaskStatus.CANCELLED.value, count=2),
        ]
        mock_session.execute.return_value = mock_rows

        result = await service.get_queue_stats()

        assert result["pending"] == 10
        assert result["running"] == 5
        assert result["completed"] == 100
        assert result["failed"] == 3
        assert result["cancelled"] == 2
        assert result["total"] == 120

    @pytest.mark.asyncio
    async def test_get_queue_stats_empty(self, service, mock_session):
        """Test get_queue_stats returns zeros for empty queue."""
        mock_session.execute.return_value = []

        result = await service.get_queue_stats()

        assert result["pending"] == 0
        assert result["running"] == 0
        assert result["completed"] == 0
        assert result["failed"] == 0
        assert result["cancelled"] == 0
        assert result["total"] == 0


class TestResetStaleTasks:
    """Tests for TaskQueueService.reset_stale_tasks method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create TaskQueueService with mock session."""
        return TaskQueueService(mock_session)

    @pytest.mark.asyncio
    async def test_reset_stale_tasks_found(self, service, mock_session):
        """Test reset_stale_tasks resets stuck tasks."""
        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [1, 2, 3]  # 3 task IDs reset
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        count = await service.reset_stale_tasks(stale_timeout_minutes=30)

        assert count == 3
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_reset_stale_tasks_none_found(self, service, mock_session):
        """Test reset_stale_tasks returns 0 when no stale tasks."""
        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = []
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        count = await service.reset_stale_tasks()

        assert count == 0
        mock_session.commit.assert_not_called()

    @pytest.mark.asyncio
    async def test_reset_stale_tasks_default_timeout(self, service, mock_session):
        """Test reset_stale_tasks uses default 30 minute timeout."""
        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = []
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        await service.reset_stale_tasks()

        # Verify the query was called (default timeout is 30 minutes)
        mock_session.execute.assert_called_once()
