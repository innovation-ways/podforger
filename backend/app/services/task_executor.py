"""
Task Executor

Worker process that polls the task queue and executes tasks.
Implements concurrency control, timeout enforcement, and error handling.
"""

import asyncio
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.task_queue_service import TaskQueueService
from app.tasks.registry import get_task_executor
from app.models.task_queue import TaskQueue
import structlog

logger = structlog.get_logger(__name__)


class TaskExecutor:
    """
    Worker process for executing background tasks.

    Features:
    - Concurrent task execution with semaphore control
    - Task timeout enforcement
    - Graceful shutdown
    - Worker health monitoring
    """

    def __init__(
        self,
        session: AsyncSession,
        max_concurrent: int = 5,
        poll_interval_seconds: float = 1.0,
        task_timeout: int = 3600,  # Default 1 hour for long-running tasks like episode generation
        worker_id: Optional[str] = None,
    ) -> None:
        """
        Initialize task executor.

        Args:
            session: Async SQLAlchemy session
            max_concurrent: Maximum concurrent tasks
            poll_interval_seconds: Seconds between queue polls
            task_timeout: Task execution timeout in seconds
            worker_id: Unique worker identifier
        """
        self.session = session
        self.max_concurrent = max_concurrent
        self.poll_interval_seconds = poll_interval_seconds
        self.task_timeout = task_timeout
        self.worker_id = worker_id or f"worker-{id(self)}"

        self.queue_service = TaskQueueService(session)
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._is_running = False
        self._last_activity: Optional[datetime] = None
        self._shutdown_event = asyncio.Event()
        self._active_tasks: set[asyncio.Task] = set()

    @property
    def is_running(self) -> bool:
        """Check if worker is currently running"""
        return self._is_running

    async def start(self) -> None:
        """
        Start worker process.

        Continuously polls queue and executes tasks until stopped.
        """
        self._is_running = True
        self._shutdown_event.clear()

        logger.info(
            "worker_started",
            worker_id=self.worker_id,
            max_concurrent=self.max_concurrent,
            poll_interval_seconds=self.poll_interval_seconds,
            task_timeout=self.task_timeout,
        )

        try:
            while self._is_running:
                # Check for shutdown signal
                if self._shutdown_event.is_set():
                    break

                # Try to execute next task
                await self.execute_next_task()

                # Wait before next poll
                await asyncio.sleep(self.poll_interval_seconds)

        except Exception as e:
            logger.error(
                "worker_error",
                worker_id=self.worker_id,
                error=str(e),
                exc_info=True,
            )
            raise
        finally:
            self._is_running = False
            logger.info("worker_stopped", worker_id=self.worker_id)

    async def stop(self) -> None:
        """
        Stop worker gracefully.

        Signals shutdown and waits for current tasks to complete.
        """
        if not self._is_running:
            return

        logger.info("worker_stopping", worker_id=self.worker_id)

        self._is_running = False
        self._shutdown_event.set()

        # Wait for all tasks to complete
        # Acquire all semaphore slots to ensure no tasks running
        for _ in range(self.max_concurrent):
            await self._semaphore.acquire()

        logger.info("worker_stopped_gracefully", worker_id=self.worker_id)

    async def execute_next_task(self) -> None:
        """
        Dequeue and execute next available task.

        Respects concurrency limits via semaphore.
        """
        # Check if we have capacity
        if self._semaphore.locked():
            return  # All slots busy

        # Acquire slot
        await self._semaphore.acquire()

        try:
            # Dequeue task
            task = await self.queue_service.dequeue()

            if task is None:
                # No tasks available
                self._semaphore.release()
                return

            # Execute task in background and track it
            task_handle = asyncio.create_task(self._execute_task(task))
            self._active_tasks.add(task_handle)
            task_handle.add_done_callback(self._active_tasks.discard)

        except Exception as e:
            logger.error(
                "dequeue_error",
                worker_id=self.worker_id,
                error=str(e),
                exc_info=True,
            )
            # Release semaphore on error
            self._semaphore.release()

    async def _execute_task(self, task: TaskQueue) -> None:
        """
        Execute a single task with timeout and error handling.

        Args:
            task: Task to execute
        """
        task_id = task.task_id
        task_type = task.task_type

        try:
            logger.info(
                "task_execution_started",
                task_id=task_id,
                task_type=task_type,
                worker_id=self.worker_id,
            )

            # Get task executor
            executor = get_task_executor(task_type)

            if executor is None:
                error_msg = f"No executor registered for task type: {task_type}"
                logger.error(
                    "task_executor_not_found",
                    task_id=task_id,
                    task_type=task_type,
                )
                await self.queue_service.fail_task(task_id, error_msg)
                return

            # Execute with timeout
            try:
                await asyncio.wait_for(
                    executor(task.task_payload),
                    timeout=self.task_timeout,
                )

                # Mark as completed
                await self.queue_service.complete_task(task_id)

                logger.info(
                    "task_execution_completed",
                    task_id=task_id,
                    task_type=task_type,
                    worker_id=self.worker_id,
                    duration_seconds=task.duration_seconds,
                )

            except asyncio.TimeoutError:
                error_msg = f"Task execution timed out after {self.task_timeout} seconds"
                logger.error(
                    "task_execution_timeout",
                    task_id=task_id,
                    task_type=task_type,
                    timeout_seconds=self.task_timeout,
                )
                await self.queue_service.fail_task(task_id, error_msg)

            except Exception as e:
                error_msg = f"Task execution failed: {type(e).__name__}: {str(e)}"
                logger.error(
                    "task_execution_failed",
                    task_id=task_id,
                    task_type=task_type,
                    error=str(e),
                    exc_info=True,
                )
                await self.queue_service.fail_task(task_id, error_msg)

        except Exception as e:
            logger.error(
                "task_execution_error",
                task_id=task_id,
                error=str(e),
                exc_info=True,
            )
        finally:
            # Always release semaphore
            self._semaphore.release()
            self._last_activity = datetime.now(timezone.utc)

    async def wait_for_active_tasks(self, timeout: Optional[float] = None) -> None:
        """
        Wait for all active tasks to complete.

        Useful for testing to ensure tasks finish before assertions.

        Args:
            timeout: Maximum seconds to wait (None = no timeout)
        """
        if not self._active_tasks:
            return

        try:
            await asyncio.wait_for(
                asyncio.gather(*self._active_tasks, return_exceptions=True),
                timeout=timeout
            )
        except asyncio.TimeoutError:
            logger.warning(
                "wait_for_active_tasks_timeout",
                worker_id=self.worker_id,
                active_count=len(self._active_tasks),
            )

    def get_health(self) -> dict:
        """
        Get worker health status.

        Returns:
            Dictionary with health information
        """
        return {
            "worker_id": self.worker_id,
            "is_running": self._is_running,
            "max_concurrent": self.max_concurrent,
            "available_slots": self._semaphore._value,
            "last_activity": self._last_activity.isoformat() if self._last_activity else None,
            "poll_interval_seconds": self.poll_interval_seconds,
            "task_timeout": self.task_timeout,
        }
