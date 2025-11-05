"""
Task Scheduler

APScheduler-based scheduled task management with cron expressions.
Automatically enqueues tasks at specified intervals.
"""

import re
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.services.task_queue_service import TaskQueueService
from app.models.scheduled_task import ScheduledTask
import structlog

logger = structlog.get_logger(__name__)


class TaskScheduler:
    """
    Manages scheduled tasks with APScheduler.

    Features:
    - Cron expression-based scheduling
    - Dynamic task activation/deactivation
    - Payload template with placeholder expansion
    - next_run calculation from cron
    """

    def __init__(self, session: AsyncSession) -> None:
        """
        Initialize task scheduler.

        Args:
            session: Async SQLAlchemy session
        """
        self.session = session
        self.queue_service = TaskQueueService(session)
        self.scheduler = AsyncIOScheduler(timezone="UTC")
        self._is_running = False

    @property
    def is_running(self) -> bool:
        """Check if scheduler is currently running"""
        return self._is_running

    async def start(self) -> None:
        """
        Start scheduler and load active scheduled tasks.
        """
        if self._is_running:
            return

        # Load active scheduled tasks from database
        await self._load_scheduled_tasks()

        # Start APScheduler
        self.scheduler.start()
        self._is_running = True

        logger.info("scheduler_started", jobs_loaded=len(self.scheduler.get_jobs()))

    async def stop(self) -> None:
        """
        Stop scheduler gracefully.
        """
        if not self._is_running:
            return

        self.scheduler.shutdown(wait=True)
        self._is_running = False

        logger.info("scheduler_stopped")

    async def create_scheduled_task(
        self,
        task_type: str,
        payload_template: dict,
        cron_expression: str,
        description: Optional[str] = None,
        is_active: bool = True,
    ) -> int:
        """
        Create a new scheduled task.

        Args:
            task_type: Type of task to enqueue
            payload_template: Payload template (supports placeholders)
            cron_expression: Cron schedule (e.g., "0 */6 * * *")
            description: Human-readable description
            is_active: Whether schedule is active

        Returns:
            schedule_id: ID of created scheduled task

        Raises:
            ValueError: If cron expression is invalid
        """
        # Validate cron expression
        try:
            trigger = CronTrigger.from_crontab(cron_expression, timezone="UTC")
        except Exception as e:
            raise ValueError(f"Invalid cron expression: {str(e)}")

        # Calculate next_run
        next_run = trigger.get_next_fire_time(None, datetime.now(timezone.utc))

        # Create scheduled task
        scheduled = ScheduledTask(
            task_type=task_type,
            payload_template=payload_template,
            cron_expression=cron_expression,
            description=description,
            is_active=is_active,
            next_run=next_run,
            run_count=0,
        )

        self.session.add(scheduled)
        await self.session.commit()
        await self.session.refresh(scheduled)

        # Add to APScheduler if active and running
        if is_active and self._is_running:
            self._add_job_to_scheduler(scheduled)

        logger.info(
            "scheduled_task_created",
            schedule_id=scheduled.schedule_id,
            task_type=task_type,
            cron_expression=cron_expression,
            next_run=next_run.isoformat() if next_run else None,
            is_active=is_active,
        )

        return scheduled.schedule_id

    async def deactivate_scheduled_task(self, schedule_id: int) -> None:
        """
        Deactivate scheduled task (stop scheduling).

        Args:
            schedule_id: ID of scheduled task
        """
        await self.session.execute(
            update(ScheduledTask)
            .where(ScheduledTask.schedule_id == schedule_id)
            .values(is_active=False)
        )
        await self.session.commit()

        # Remove from APScheduler if job exists
        job_id = f"schedule_{schedule_id}"
        try:
            self.scheduler.remove_job(job_id)
        except Exception:
            # Job not found in scheduler (not yet loaded or already removed)
            pass

        logger.info("scheduled_task_deactivated", schedule_id=schedule_id)

    async def activate_scheduled_task(self, schedule_id: int) -> None:
        """
        Activate scheduled task (resume scheduling).

        Args:
            schedule_id: ID of scheduled task
        """
        # Fetch scheduled task
        result = await self.session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        )
        scheduled = result.scalar_one()

        # Update database
        scheduled.is_active = True

        # Recalculate next_run
        trigger = CronTrigger.from_crontab(scheduled.cron_expression, timezone="UTC")
        scheduled.next_run = trigger.get_next_fire_time(None, datetime.now(timezone.utc))

        await self.session.commit()

        # Add to APScheduler if running
        if self._is_running:
            self._add_job_to_scheduler(scheduled)

        logger.info(
            "scheduled_task_activated",
            schedule_id=schedule_id,
            next_run=scheduled.next_run.isoformat() if scheduled.next_run else None,
        )

    async def update_cron_expression(self, schedule_id: int, cron_expression: str) -> None:
        """
        Update cron expression for scheduled task.

        Args:
            schedule_id: ID of scheduled task
            cron_expression: New cron expression

        Raises:
            ValueError: If cron expression is invalid
        """
        # Validate cron expression
        try:
            trigger = CronTrigger.from_crontab(cron_expression, timezone="UTC")
        except Exception as e:
            raise ValueError(f"Invalid cron expression: {str(e)}")

        # Fetch scheduled task
        result = await self.session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        )
        scheduled = result.scalar_one()

        # Update database
        scheduled.cron_expression = cron_expression
        scheduled.next_run = trigger.get_next_fire_time(None, datetime.now(timezone.utc))
        await self.session.commit()

        # Update APScheduler job if active and running
        if scheduled.is_active and self._is_running:
            job_id = f"schedule_{schedule_id}"
            self.scheduler.remove_job(job_id)
            self._add_job_to_scheduler(scheduled)

        logger.info(
            "scheduled_task_cron_updated",
            schedule_id=schedule_id,
            cron_expression=cron_expression,
            next_run=scheduled.next_run.isoformat() if scheduled.next_run else None,
        )

    async def delete_scheduled_task(self, schedule_id: int) -> None:
        """
        Delete scheduled task.

        Args:
            schedule_id: ID of scheduled task
        """
        # Remove from APScheduler
        job_id = f"schedule_{schedule_id}"
        try:
            self.scheduler.remove_job(job_id)
        except Exception:
            pass  # Job may not exist

        # Delete from database
        result = await self.session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        )
        scheduled = result.scalar_one()
        await self.session.delete(scheduled)
        await self.session.commit()

        logger.info("scheduled_task_deleted", schedule_id=schedule_id)

    async def list_scheduled_tasks(self, active_only: bool = False) -> list[dict]:
        """
        List scheduled tasks.

        Args:
            active_only: Only return active schedules

        Returns:
            List of scheduled task dictionaries
        """
        query = select(ScheduledTask)

        if active_only:
            query = query.where(ScheduledTask.is_active == True)

        result = await self.session.execute(query)
        schedules = result.scalars().all()

        return [s.to_dict() for s in schedules]

    def get_jobs(self) -> list[dict]:
        """
        Get APScheduler jobs.

        Returns:
            List of job information dictionaries
        """
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                "job_id": job.id,
                "schedule_id": int(job.id.replace("schedule_", "")),
                "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
            })
        return jobs

    async def _load_scheduled_tasks(self) -> None:
        """
        Load active scheduled tasks from database into APScheduler.
        """
        result = await self.session.execute(
            select(ScheduledTask).where(ScheduledTask.is_active == True)
        )
        schedules = result.scalars().all()

        for scheduled in schedules:
            self._add_job_to_scheduler(scheduled)

        logger.info("scheduled_tasks_loaded", count=len(schedules))

    def _add_job_to_scheduler(self, scheduled: ScheduledTask) -> None:
        """
        Add scheduled task to APScheduler.

        Args:
            scheduled: ScheduledTask instance
        """
        job_id = f"schedule_{scheduled.schedule_id}"

        # Create cron trigger
        trigger = CronTrigger.from_crontab(scheduled.cron_expression, timezone="UTC")

        # Add job
        self.scheduler.add_job(
            func=self._execute_scheduled_task,
            trigger=trigger,
            id=job_id,
            args=[scheduled.schedule_id],
            replace_existing=True,
        )

        logger.debug("job_added_to_scheduler", schedule_id=scheduled.schedule_id, job_id=job_id)

    async def _execute_scheduled_task(self, schedule_id: int) -> None:
        """
        Execute scheduled task: expand payload template and enqueue task.

        Args:
            schedule_id: ID of scheduled task to execute
        """
        try:
            # Fetch scheduled task
            result = await self.session.execute(
                select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
            )
            scheduled = result.scalar_one()

            # Expand payload template
            payload = self._expand_payload_template(scheduled.payload_template)

            # Enqueue task with high priority (4 for scheduled tasks)
            task_id = await self.queue_service.enqueue(
                task_type=scheduled.task_type,
                payload=payload,
                priority=4,  # High priority for scheduled tasks
            )

            # Update scheduled task stats
            scheduled.last_run = datetime.now(timezone.utc)
            scheduled.run_count += 1
            scheduled.last_task_id = task_id

            # Update next_run
            trigger = CronTrigger.from_crontab(scheduled.cron_expression, timezone="UTC")
            scheduled.next_run = trigger.get_next_fire_time(
                None, datetime.now(timezone.utc)
            )

            await self.session.commit()

            logger.info(
                "scheduled_task_executed",
                schedule_id=schedule_id,
                task_id=task_id,
                task_type=scheduled.task_type,
                run_count=scheduled.run_count,
                next_run=scheduled.next_run.isoformat() if scheduled.next_run else None,
            )

        except Exception as e:
            logger.error(
                "scheduled_task_execution_error",
                schedule_id=schedule_id,
                error=str(e),
                exc_info=True,
            )

    def _expand_payload_template(self, template: dict) -> dict:
        """
        Expand payload template with dynamic placeholders.

        Supports:
        - {date}: Current date YYYY-MM-DD
        - {timestamp}: Current ISO timestamp

        Args:
            template: Payload template dictionary

        Returns:
            Expanded payload dictionary
        """
        now = datetime.now(timezone.utc)
        date_str = now.strftime("%Y-%m-%d")
        timestamp_str = now.isoformat()

        def expand_value(value):
            if isinstance(value, str):
                value = value.replace("{date}", date_str)
                value = value.replace("{timestamp}", timestamp_str)
                return value
            elif isinstance(value, dict):
                return {k: expand_value(v) for k, v in value.items()}
            elif isinstance(value, list):
                return [expand_value(item) for item in value]
            else:
                return value

        return expand_value(template)

    async def process_due_schedules(self, current_time: Optional[datetime] = None) -> int:
        """
        Process all due scheduled tasks.

        Queries for all active scheduled tasks where next_run <= current_time,
        executes each task by enqueueing it, and updates tracking fields.

        This method is designed to be called by the scheduler daemon's polling loop.
        It handles errors gracefully - if one scheduled task fails, others continue.

        Args:
            current_time: Current time (defaults to now in UTC)

        Returns:
            Count of scheduled tasks processed successfully

        Example:
            >>> scheduler = TaskScheduler(session)
            >>> count = await scheduler.process_due_schedules()
            >>> print(f"Processed {count} scheduled tasks")
        """
        if current_time is None:
            current_time = datetime.now(timezone.utc)

        # Query due schedules: is_active AND next_run <= current_time
        result = await self.session.execute(
            select(ScheduledTask)
            .where(
                ScheduledTask.is_active == True,
                ScheduledTask.next_run <= current_time
            )
            .order_by(ScheduledTask.next_run)
        )
        due_schedules = result.scalars().all()

        if not due_schedules:
            logger.debug("no_due_schedules", current_time=current_time.isoformat())
            return 0

        processed_count = 0
        for scheduled in due_schedules:
            try:
                # Expand payload template
                payload = self._expand_payload_template(scheduled.payload_template)

                # Enqueue task with high priority (4 for scheduled tasks)
                task_id = await self.queue_service.enqueue(
                    task_type=scheduled.task_type,
                    payload=payload,
                    priority=4,
                )

                # Update scheduled task tracking fields
                scheduled.last_run = current_time
                scheduled.run_count += 1
                scheduled.last_task_id = task_id

                # Calculate next_run from cron expression
                # Use last_run (just set to current_time) as the reference point
                trigger = CronTrigger.from_crontab(scheduled.cron_expression, timezone="UTC")
                # Calculate next occurrence from when the task actually ran (last_run)
                scheduled.next_run = trigger.get_next_fire_time(scheduled.last_run, current_time)

                await self.session.commit()

                processed_count += 1

                logger.info(
                    "scheduled_task_processed",
                    schedule_id=scheduled.schedule_id,
                    task_id=task_id,
                    task_type=scheduled.task_type,
                    run_count=scheduled.run_count,
                    next_run=scheduled.next_run.isoformat() if scheduled.next_run else None,
                )

            except Exception as e:
                logger.error(
                    "scheduled_task_processing_failed",
                    schedule_id=scheduled.schedule_id,
                    task_type=scheduled.task_type,
                    error=str(e),
                    exc_info=True,
                )
                # Continue processing other schedules even if one fails
                await self.session.rollback()

        logger.info(
            "due_schedules_processed",
            current_time=current_time.isoformat(),
            total_due=len(due_schedules),
            processed=processed_count,
            failed=len(due_schedules) - processed_count,
        )

        return processed_count

    async def _enqueue_task_from_schedule(
        self, schedule_id: int, task_type: str, payload: dict
    ) -> int:
        """
        Enqueue task from schedule (for testing).

        Args:
            schedule_id: Schedule ID
            task_type: Task type
            payload: Task payload

        Returns:
            task_id: Created task ID
        """
        return await self.queue_service.enqueue(
            task_type=task_type,
            payload=payload,
            priority=4,
        )
