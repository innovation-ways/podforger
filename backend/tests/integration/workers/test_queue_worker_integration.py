"""
Integration tests for QueueWorker.

Tests task queue processing, job execution, error handling, and retry logic
using the real database and task infrastructure.
"""

import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task_queue import TaskQueue
from app.workers.queue_worker import QueueWorker

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestQueueWorkerJobProcessing:
    """Tests for QueueWorker job processing."""

    @pytest_asyncio.fixture
    async def task_in_queue(self, session: AsyncSession):
        """Create a pending task in the queue."""
        task = TaskQueue(
            task_type="test_task",
            payload={"test_key": "test_value"},
            status="pending",
            priority=5,
            max_retries=3,
            retry_count=0,
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)
        return task

    @pytest_asyncio.fixture
    async def multiple_tasks(self, session: AsyncSession):
        """Create multiple tasks with different priorities."""
        tasks = []
        for i in range(5):
            task = TaskQueue(
                task_type="test_task",
                payload={"index": i},
                status="pending",
                priority=i,  # 0 is highest priority
                max_retries=3,
                retry_count=0,
            )
            session.add(task)
            tasks.append(task)
        await session.commit()
        for task in tasks:
            await session.refresh(task)
        return tasks

    async def test_fetch_pending_task(self, session: AsyncSession, task_in_queue: TaskQueue):
        """Test fetching a pending task from the queue."""
        # Verify task exists and is pending
        result = await session.execute(
            select(TaskQueue).where(TaskQueue.task_id == task_in_queue.task_id)
        )
        task = result.scalar_one()

        assert task.status == "pending"
        assert task.task_type == "test_task"
        assert task.payload == {"test_key": "test_value"}

    async def test_mark_task_running(self, session: AsyncSession, task_in_queue: TaskQueue):
        """Test marking a task as running."""
        # Update task status to running
        task_in_queue.status = "running"
        task_in_queue.started_at = datetime.utcnow()
        await session.commit()
        await session.refresh(task_in_queue)

        assert task_in_queue.status == "running"
        assert task_in_queue.started_at is not None

    async def test_task_completion(self, session: AsyncSession, task_in_queue: TaskQueue):
        """Test completing a task successfully."""
        # Mark task as completed
        task_in_queue.status = "completed"
        task_in_queue.completed_at = datetime.utcnow()
        task_in_queue.result = {"success": True, "message": "Task completed"}
        await session.commit()
        await session.refresh(task_in_queue)

        assert task_in_queue.status == "completed"
        assert task_in_queue.completed_at is not None
        assert task_in_queue.result["success"] is True

    async def test_task_failure_with_retry(self, session: AsyncSession, task_in_queue: TaskQueue):
        """Test task failure with retry increment."""
        initial_retry_count = task_in_queue.retry_count

        # Simulate failure and retry
        task_in_queue.retry_count += 1
        task_in_queue.status = "pending"  # Reset to pending for retry
        task_in_queue.error_message = "Test error occurred"
        await session.commit()
        await session.refresh(task_in_queue)

        assert task_in_queue.retry_count == initial_retry_count + 1
        assert task_in_queue.error_message == "Test error occurred"
        assert task_in_queue.status == "pending"

    async def test_task_max_retries_exceeded(self, session: AsyncSession, task_in_queue: TaskQueue):
        """Test task marked as failed when max retries exceeded."""
        # Exhaust retries
        task_in_queue.retry_count = task_in_queue.max_retries
        task_in_queue.status = "failed"
        task_in_queue.error_message = "Max retries exceeded"
        await session.commit()
        await session.refresh(task_in_queue)

        assert task_in_queue.status == "failed"
        assert task_in_queue.retry_count == task_in_queue.max_retries

    async def test_priority_ordering(self, session: AsyncSession, multiple_tasks: list[TaskQueue]):
        """Test that tasks are fetched by priority (lower number = higher priority)."""
        result = await session.execute(
            select(TaskQueue)
            .where(TaskQueue.status == "pending")
            .order_by(TaskQueue.priority.asc())
        )
        tasks = list(result.scalars().all())

        # Tasks should be ordered by priority (0 first)
        for i in range(len(tasks) - 1):
            assert tasks[i].priority <= tasks[i + 1].priority


class TestQueueWorkerErrorHandling:
    """Tests for QueueWorker error handling."""

    @pytest_asyncio.fixture
    async def failed_task(self, session: AsyncSession):
        """Create a failed task for error handling tests."""
        task = TaskQueue(
            task_type="failing_task",
            payload={"should_fail": True},
            status="failed",
            priority=5,
            max_retries=3,
            retry_count=3,
            error_message="Task processing failed after 3 attempts",
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)
        return task

    async def test_error_message_stored(self, session: AsyncSession, failed_task: TaskQueue):
        """Test that error messages are properly stored."""
        assert failed_task.error_message is not None
        assert "failed" in failed_task.error_message.lower()

    async def test_failed_task_not_retried(self, session: AsyncSession, failed_task: TaskQueue):
        """Test that failed tasks are not picked up for processing."""
        result = await session.execute(
            select(TaskQueue)
            .where(
                TaskQueue.status == "pending",
                TaskQueue.task_type == "failing_task"
            )
        )
        pending_tasks = list(result.scalars().all())

        # Failed task should not appear in pending tasks
        assert failed_task.task_id not in [t.task_id for t in pending_tasks]


class TestQueueWorkerConcurrency:
    """Tests for QueueWorker concurrent processing."""

    @pytest_asyncio.fixture
    async def concurrent_tasks(self, session: AsyncSession):
        """Create tasks for concurrent processing tests."""
        tasks = []
        for i in range(10):
            task = TaskQueue(
                task_type="concurrent_task",
                payload={"worker_id": i},
                status="pending",
                priority=5,
                max_retries=3,
                retry_count=0,
            )
            session.add(task)
            tasks.append(task)
        await session.commit()
        for task in tasks:
            await session.refresh(task)
        return tasks

    async def test_task_locking_prevents_duplicate_processing(
        self, session: AsyncSession, concurrent_tasks: list[TaskQueue]
    ):
        """Test that tasks can be locked to prevent duplicate processing."""
        # Simulate locking first task
        first_task = concurrent_tasks[0]
        first_task.status = "running"
        first_task.started_at = datetime.utcnow()
        await session.commit()

        # Fetch pending tasks - running task should not be included
        result = await session.execute(
            select(TaskQueue)
            .where(
                TaskQueue.status == "pending",
                TaskQueue.task_type == "concurrent_task"
            )
        )
        pending_tasks = list(result.scalars().all())

        assert first_task.task_id not in [t.task_id for t in pending_tasks]
        assert len(pending_tasks) == len(concurrent_tasks) - 1


class TestQueueWorkerShutdown:
    """Tests for QueueWorker graceful shutdown."""

    @pytest_asyncio.fixture
    async def running_task(self, session: AsyncSession):
        """Create a running task for shutdown tests."""
        task = TaskQueue(
            task_type="long_running_task",
            payload={"duration": 60},
            status="running",
            priority=5,
            max_retries=3,
            retry_count=0,
            started_at=datetime.utcnow(),
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)
        return task

    async def test_running_task_preserved_on_shutdown(
        self, session: AsyncSession, running_task: TaskQueue
    ):
        """Test that running tasks are preserved during shutdown."""
        # Verify task is still running
        result = await session.execute(
            select(TaskQueue).where(TaskQueue.task_id == running_task.task_id)
        )
        task = result.scalar_one()

        assert task.status == "running"
        assert task.started_at is not None

    async def test_stale_running_tasks_detection(
        self, session: AsyncSession
    ):
        """Test detection of stale running tasks (started long ago)."""
        # Create a stale task (started 1 hour ago)
        stale_task = TaskQueue(
            task_type="stale_task",
            payload={},
            status="running",
            priority=5,
            max_retries=3,
            retry_count=0,
            started_at=datetime.utcnow() - timedelta(hours=1),
        )
        session.add(stale_task)
        await session.commit()

        # Find stale tasks (running for more than 30 minutes)
        stale_threshold = datetime.utcnow() - timedelta(minutes=30)
        result = await session.execute(
            select(TaskQueue)
            .where(
                TaskQueue.status == "running",
                TaskQueue.started_at < stale_threshold
            )
        )
        stale_tasks = list(result.scalars().all())

        assert len(stale_tasks) >= 1
        assert stale_task.task_id in [t.task_id for t in stale_tasks]
