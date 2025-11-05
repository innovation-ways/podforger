"""
Scheduler Daemon Process

Manages cron-style scheduled tasks by polling the scheduled_tasks table
and enqueueing tasks when they're due to run.
"""

import asyncio
import signal
import sys
from typing import Optional
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
import structlog

from app.core.config import settings
from app.services.task_scheduler import TaskScheduler

logger = structlog.get_logger(__name__)


class SchedulerDaemon:
    """
    Background daemon for managing scheduled tasks.

    Features:
    - Cron-style task scheduling
    - Continuous polling with configurable intervals
    - Graceful shutdown on SIGTERM/SIGINT
    - Automatic next run calculation
    - Concurrent task enqueuing
    """

    def __init__(
        self,
        daemon_id: str = "scheduler-daemon",
        poll_interval: float = 60.0,
        database_url: Optional[str] = None,
    ):
        """
        Initialize scheduler daemon.

        Args:
            daemon_id: Unique daemon identifier
            poll_interval: Seconds to wait between schedule checks
            database_url: Database connection URL (uses settings if not provided)
        """
        self.daemon_id = daemon_id
        self.poll_interval = poll_interval
        self.should_stop = False

        # Database setup
        db_url = database_url or settings.DATABASE_URL
        self.engine = create_async_engine(db_url, echo=False)
        self.async_session = sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )

        logger.info(
            "scheduler_daemon_initialized",
            daemon_id=daemon_id,
            poll_interval=poll_interval,
        )

    async def start(self):
        """
        Start the scheduler daemon.

        Main entry point for daemon execution.
        Sets up signal handlers and starts the polling loop.
        """
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)

        logger.info("scheduler_daemon_starting", daemon_id=self.daemon_id)

        try:
            await self._run_scheduler_loop()
        except Exception as e:
            logger.error(
                "scheduler_daemon_fatal_error",
                daemon_id=self.daemon_id,
                error=str(e),
                error_type=type(e).__name__,
            )
            raise
        finally:
            await self.shutdown()

    async def _run_scheduler_loop(self):
        """
        Main scheduler polling loop.

        Continuously checks for due scheduled tasks and enqueues them.
        """
        logger.info("scheduler_daemon_loop_started", daemon_id=self.daemon_id)

        while not self.should_stop:
            try:
                async with self.async_session() as session:
                    scheduler = TaskScheduler(session)

                    # Get current time
                    now = datetime.now(timezone.utc)

                    # Process all due scheduled tasks
                    due_count = await scheduler.process_due_schedules(now)

                    if due_count > 0:
                        logger.info(
                            "scheduler_daemon_processed_schedules",
                            daemon_id=self.daemon_id,
                            due_count=due_count,
                            timestamp=now.isoformat(),
                        )

                # Wait before next poll
                await asyncio.sleep(self.poll_interval)

            except Exception as e:
                logger.error(
                    "scheduler_daemon_loop_error",
                    daemon_id=self.daemon_id,
                    error=str(e),
                    error_type=type(e).__name__,
                )
                await asyncio.sleep(self.poll_interval)

        logger.info("scheduler_daemon_loop_stopped", daemon_id=self.daemon_id)

    def _signal_handler(self, signum, frame):
        """
        Handle shutdown signals.

        Args:
            signum: Signal number
            frame: Current stack frame
        """
        signal_name = signal.Signals(signum).name
        logger.warning(
            "scheduler_daemon_shutdown_signal_received",
            daemon_id=self.daemon_id,
            signal=signal_name,
        )
        self.should_stop = True

    async def shutdown(self):
        """
        Graceful shutdown of scheduler daemon.
        """
        logger.info("scheduler_daemon_shutting_down", daemon_id=self.daemon_id)

        # Close database connections
        await self.engine.dispose()

        logger.info("scheduler_daemon_shutdown_complete", daemon_id=self.daemon_id)


async def main():
    """
    Main entry point for scheduler daemon process.

    Example:
        python -m app.workers.scheduler_daemon
    """
    daemon = SchedulerDaemon()

    try:
        await daemon.start()
    except KeyboardInterrupt:
        logger.info("scheduler_daemon_interrupted")
    except Exception as e:
        logger.error("scheduler_daemon_failed", error=str(e))
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
