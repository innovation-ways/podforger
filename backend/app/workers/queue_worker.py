"""
Queue Worker Process

Polls the task queue database table and executes tasks in the background.
Implements graceful shutdown and error handling with retry logic.
"""

import asyncio
import signal
import sys
from typing import Optional, Dict, Callable, Awaitable
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker, configure_mappers
import structlog

from app.core.config import settings
from app.services.task_queue_service import TaskQueueService
from app.models.task_queue import TaskQueue, TaskStatus

# Import ALL models to ensure proper mapper configuration
import app.models  # noqa: F401

# Import tasks to register them in the task registry
import app.tasks  # noqa: F401

# Configure SQLAlchemy mappers explicitly
configure_mappers()

logger = structlog.get_logger(__name__)


class QueueWorker:
    """
    Background worker for processing tasks from the task queue.

    Features:
    - Continuous polling with configurable intervals
    - Graceful shutdown on SIGTERM/SIGINT
    - Error handling with retry logic
    - Task handler registry for different task types
    - Worker identification for distributed processing
    """

    def __init__(
        self,
        worker_id: str,
        poll_interval: float = 1.0,
        max_concurrent_tasks: int = 5,
        database_url: Optional[str] = None,
    ):
        """
        Initialize queue worker.

        Args:
            worker_id: Unique worker identifier
            poll_interval: Seconds to wait between queue polls
            max_concurrent_tasks: Maximum concurrent task execution
            database_url: Database connection URL (uses settings if not provided)
        """
        self.worker_id = worker_id
        self.poll_interval = poll_interval
        self.max_concurrent_tasks = max_concurrent_tasks
        self.should_stop = False
        self.running_tasks: Dict[int, asyncio.Task] = {}

        # Database setup
        db_url = database_url or settings.DATABASE_URL
        self.engine = create_async_engine(db_url, echo=False)
        self.async_session = sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )

        # Task services
        self.task_queue_service: Optional[TaskQueueService] = None

        logger.info(
            "queue_worker_initialized",
            worker_id=worker_id,
            poll_interval=poll_interval,
            max_concurrent_tasks=max_concurrent_tasks,
        )

    async def start(self):
        """
        Start the worker process.

        Main entry point for worker execution.
        Sets up signal handlers and starts the polling loop.
        """
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)

        logger.info("queue_worker_starting", worker_id=self.worker_id)

        try:
            await self._run_worker_loop()
        except Exception as e:
            logger.error(
                "queue_worker_fatal_error",
                worker_id=self.worker_id,
                error=str(e),
                error_type=type(e).__name__,
            )
            raise
        finally:
            await self.shutdown()

    async def _run_worker_loop(self):
        """
        Main worker polling loop.

        Continuously polls the task queue and executes available tasks.
        """
        logger.info("queue_worker_loop_started", worker_id=self.worker_id)

        while not self.should_stop:
            try:
                # Create database session for this iteration
                async with self.async_session() as session:
                    # Initialize services with session
                    self.task_queue_service = TaskQueueService(session)

                    # Check if we can accept more tasks
                    if len(self.running_tasks) >= self.max_concurrent_tasks:
                        logger.debug(
                            "queue_worker_at_capacity",
                            worker_id=self.worker_id,
                            running_tasks=len(self.running_tasks),
                            max_concurrent=self.max_concurrent_tasks,
                        )
                        await asyncio.sleep(self.poll_interval)
                        continue

                    # Dequeue next available task
                    task = await self.task_queue_service.dequeue()

                    if task:
                        # Execute task asynchronously
                        task_future = asyncio.create_task(
                            self._execute_task(task)
                        )
                        self.running_tasks[task.task_id] = task_future

                        logger.info(
                            "queue_worker_task_started",
                            worker_id=self.worker_id,
                            task_id=task.task_id,
                            task_type=task.task_type,
                            running_tasks=len(self.running_tasks),
                        )
                    else:
                        # No tasks available, wait before next poll
                        await asyncio.sleep(self.poll_interval)

                # Clean up completed tasks
                await self._cleanup_completed_tasks()

            except Exception as e:
                logger.error(
                    "queue_worker_loop_error",
                    worker_id=self.worker_id,
                    error=str(e),
                    error_type=type(e).__name__,
                )
                await asyncio.sleep(self.poll_interval)

        logger.info("queue_worker_loop_stopped", worker_id=self.worker_id)

    async def _execute_task(self, task: TaskQueue):
        """
        Execute a single task.

        Args:
            task: Task object from database
        """
        task_id = task.task_id
        task_type = task.task_type

        try:
            async with self.async_session() as session:
                task_queue_service = TaskQueueService(session)

                # Get the task executor function from registry
                from app.tasks.registry import get_task_executor
                executor_func = get_task_executor(task_type)

                if executor_func is None:
                    error_msg = f"No executor registered for task type: {task_type}"
                    logger.error(
                        "task_executor_not_found",
                        task_id=task_id,
                        task_type=task_type,
                    )
                    await task_queue_service.fail_task(task_id, error_msg)
                    return

                # Execute the task with timeout
                # Different task types require different timeout durations:
                # - Episode audio generation: 3600s (1 hour) for TTS processing
                # - Script generation: 1800s (30 min) for LLM script generation
                # - RSS fetch tasks: 600s (10 min) for content extraction
                # - Other tasks: 300s (5 min) default
                if task_type == "generate_episode_audio":
                    task_timeout = 3600  # 1 hour for full episode TTS generation
                elif task_type == "generate_episode_scripts":
                    task_timeout = 1800  # 30 minutes for LLM script generation
                elif task_type.startswith("rss_fetch"):
                    task_timeout = 600  # 10 minutes for RSS content extraction
                else:
                    task_timeout = 300  # 5 minutes default
                try:
                    await asyncio.wait_for(
                        executor_func(task.task_payload),
                        timeout=task_timeout,
                    )

                    # Mark as completed
                    await task_queue_service.complete_task(task_id)

                    logger.info(
                        "queue_worker_task_completed",
                        worker_id=self.worker_id,
                        task_id=task_id,
                        task_type=task_type,
                    )

                except asyncio.TimeoutError:
                    error_msg = f"Task execution timed out after {task_timeout} seconds"
                    logger.error(
                        "task_execution_timeout",
                        task_id=task_id,
                        task_type=task_type,
                        timeout_seconds=task_timeout,
                    )
                    await task_queue_service.fail_task(task_id, error_msg)

                except Exception as e:
                    error_msg = f"Task execution failed: {type(e).__name__}: {str(e)}"
                    logger.error(
                        "task_execution_failed",
                        task_id=task_id,
                        task_type=task_type,
                        error=str(e),
                    )
                    await task_queue_service.fail_task(task_id, error_msg)

        except Exception as e:
            logger.error(
                "queue_worker_task_failed",
                worker_id=self.worker_id,
                task_id=task_id,
                error=str(e),
                error_type=type(e).__name__,
            )
        finally:
            # Remove from running tasks
            if task_id in self.running_tasks:
                del self.running_tasks[task_id]

    async def _cleanup_completed_tasks(self):
        """
        Remove completed tasks from running_tasks dictionary.
        """
        # Convert items() to list to get a stable snapshot before iteration
        completed_task_ids = [
            task_id
            for task_id, task_future in list(self.running_tasks.items())
            if task_future.done()
        ]

        for task_id in completed_task_ids:
            del self.running_tasks[task_id]

    def _signal_handler(self, signum, frame):
        """
        Handle shutdown signals.

        Args:
            signum: Signal number
            frame: Current stack frame
        """
        signal_name = signal.Signals(signum).name
        logger.warning(
            "queue_worker_shutdown_signal_received",
            worker_id=self.worker_id,
            signal=signal_name,
        )
        self.should_stop = True

    async def shutdown(self):
        """
        Graceful shutdown of worker.

        Waits for running tasks to complete before exiting.
        """
        logger.info(
            "queue_worker_shutting_down",
            worker_id=self.worker_id,
            running_tasks=len(self.running_tasks),
        )

        # Wait for running tasks to complete (with timeout)
        if self.running_tasks:
            logger.info(
                "queue_worker_waiting_for_tasks",
                worker_id=self.worker_id,
                task_count=len(self.running_tasks),
            )

            # Wrap gather in a coroutine to defer evaluation for test mocking
            async def wait_all_tasks():
                await asyncio.gather(*self.running_tasks.values())

            try:
                await asyncio.wait_for(
                    wait_all_tasks(),
                    timeout=30.0,
                )
            except asyncio.TimeoutError:
                logger.warning(
                    "queue_worker_shutdown_timeout",
                    worker_id=self.worker_id,
                    remaining_tasks=len(self.running_tasks),
                )

        # Close database connections
        await self.engine.dispose()

        logger.info("queue_worker_shutdown_complete", worker_id=self.worker_id)


async def main():
    """
    Main entry point for queue worker process.

    Example:
        python -m app.workers.queue_worker
    """
    import os

    worker_id = os.getenv("WORKER_ID", f"worker-{os.getpid()}")
    worker = QueueWorker(worker_id=worker_id)

    try:
        await worker.start()
    except KeyboardInterrupt:
        logger.info("queue_worker_interrupted")
    except Exception as e:
        logger.error("queue_worker_failed", error=str(e))
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
