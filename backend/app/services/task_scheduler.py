"""
Task Scheduler

APScheduler-based scheduled task management with cron expressions.
Automatically enqueues tasks at specified intervals.

DD-F060: Enhanced with run history tracking and notifications.
"""

from datetime import UTC, datetime
from typing import Any, cast

import structlog
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.scheduled_task import ScheduledTask
from app.services.task_queue_service import TaskQueueService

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
        description: str | None = None,
        is_active: bool = True,
        user_timezone: str | None = None,
    ) -> int:
        """
        Create a new scheduled task.

        Args:
            task_type: Type of task to enqueue
            payload_template: Payload template (supports placeholders)
            cron_expression: Cron schedule (e.g., "0 */6 * * *")
            description: Human-readable description
            is_active: Whether schedule is active
            user_timezone: User's timezone for display (DD-F060)

        Returns:
            schedule_id: ID of created scheduled task

        Raises:
            ValueError: If cron expression is invalid
        """
        # Validate cron expression and use user's timezone for scheduling
        tz = user_timezone or "UTC"
        try:
            trigger = CronTrigger.from_crontab(cron_expression, timezone=tz)
        except Exception as e:
            raise ValueError(f"Invalid cron expression: {str(e)}") from None

        # Calculate next_run only for active tasks
        next_run = None
        if is_active:
            next_run = trigger.get_next_fire_time(None, datetime.now(UTC))

        # Create scheduled task
        scheduled = ScheduledTask(
            task_type=task_type,
            payload_template=payload_template,
            cron_expression=cron_expression,
            description=description,
            is_active=is_active,
            next_run=next_run,
            run_count=0,
            user_timezone=user_timezone,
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
            user_timezone=user_timezone,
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

        # Recalculate next_run using user's timezone
        tz = scheduled.user_timezone or "UTC"
        trigger = CronTrigger.from_crontab(scheduled.cron_expression, timezone=tz)
        scheduled.next_run = trigger.get_next_fire_time(None, datetime.now(UTC))

        await self.session.commit()

        # Add to APScheduler if running
        if self._is_running:
            self._add_job_to_scheduler(scheduled)

        logger.info(
            "scheduled_task_activated",
            schedule_id=schedule_id,
            next_run=scheduled.next_run.isoformat() if scheduled.next_run else None,
        )

    async def resume_scheduled_task(self, schedule_id: int) -> None:
        """
        Resume a paused scheduled task, resetting failure state (DD-F060).

        Unlike activate, this also clears pause_reason, last_error_message,
        and consecutive_failures to provide a clean slate for the schedule.

        Args:
            schedule_id: ID of scheduled task
        """
        # Fetch scheduled task
        result = await self.session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        )
        scheduled = result.scalar_one()

        # Use the model's resume method to properly reset all state
        scheduled.resume()

        # Recalculate next_run using user's timezone
        tz = scheduled.user_timezone or "UTC"
        trigger = CronTrigger.from_crontab(scheduled.cron_expression, timezone=tz)
        scheduled.next_run = trigger.get_next_fire_time(None, datetime.now(UTC))

        await self.session.commit()

        # Add to APScheduler if running
        if self._is_running:
            self._add_job_to_scheduler(scheduled)

        logger.info(
            "scheduled_task_resumed",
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
        # Fetch scheduled task first to get user's timezone
        result = await self.session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        )
        scheduled = result.scalar_one()

        # Validate cron expression using user's timezone
        tz = scheduled.user_timezone or "UTC"
        try:
            trigger = CronTrigger.from_crontab(cron_expression, timezone=tz)
        except Exception as e:
            raise ValueError(f"Invalid cron expression: {str(e)}") from None

        # Update database
        scheduled.cron_expression = cron_expression
        scheduled.next_run = trigger.get_next_fire_time(None, datetime.now(UTC))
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

    async def update_next_run(self, schedule_id: int) -> None:
        """
        Update next_run for a scheduled task based on its cron expression.

        Args:
            schedule_id: ID of scheduled task

        Raises:
            ValueError: If schedule does not exist
        """
        result = await self.session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        )
        scheduled = result.scalar_one_or_none()
        if scheduled is None:
            raise ValueError(f"Scheduled task {schedule_id} does not exist")

        # Calculate next run time using user's timezone
        tz = scheduled.user_timezone or "UTC"
        trigger = CronTrigger.from_crontab(scheduled.cron_expression, timezone=tz)
        scheduled.next_run = trigger.get_next_fire_time(None, datetime.now(UTC))
        await self.session.commit()

        logger.info(
            "scheduled_task_next_run_updated",
            schedule_id=schedule_id,
            next_run=scheduled.next_run.isoformat() if scheduled.next_run else None,
        )

    async def delete_scheduled_task(self, schedule_id: int) -> None:
        """
        Delete scheduled task.

        Args:
            schedule_id: ID of scheduled task

        Raises:
            ValueError: If schedule does not exist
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
        scheduled = result.scalar_one_or_none()
        if scheduled is None:
            raise ValueError(f"Scheduled task {schedule_id} does not exist")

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
            query = query.where(ScheduledTask.is_active == True)  # noqa: E712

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
            jobs.append(
                {
                    "job_id": job.id,
                    "schedule_id": int(job.id.replace("schedule_", "")),
                    "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
                }
            )
        return jobs

    async def _load_scheduled_tasks(self) -> None:
        """
        Load active scheduled tasks from database into APScheduler.
        """
        result = await self.session.execute(
            select(ScheduledTask).where(ScheduledTask.is_active == True)  # noqa: E712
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

        # Create cron trigger using user's timezone
        tz = scheduled.user_timezone or "UTC"
        trigger = CronTrigger.from_crontab(scheduled.cron_expression, timezone=tz)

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

            # Expand payload template with schedule context
            payload = self._expand_payload_template(
                scheduled.payload_template, schedule_id=scheduled.schedule_id
            )

            # Enqueue task with high priority (4 for scheduled tasks)
            task_id = await self.queue_service.enqueue(
                task_type=scheduled.task_type,
                payload=payload,
                priority=4,  # High priority for scheduled tasks
            )

            # Update scheduled task stats
            scheduled.last_run = datetime.now(UTC)
            scheduled.run_count += 1
            scheduled.last_task_id = task_id

            # Update next_run using user's timezone
            tz = scheduled.user_timezone or "UTC"
            trigger = CronTrigger.from_crontab(scheduled.cron_expression, timezone=tz)
            scheduled.next_run = trigger.get_next_fire_time(None, datetime.now(UTC))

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

    def _expand_payload_template(self, template: dict, schedule_id: int | None = None) -> dict:
        """
        Expand payload template with dynamic placeholders.

        Supports:
        - {schedule_id}: The schedule's ID (integer)
        - {date}: Current date YYYY-MM-DD
        - {timestamp}: Current ISO timestamp

        Args:
            template: Payload template dictionary
            schedule_id: Optional schedule ID for {schedule_id} placeholder

        Returns:
            Expanded payload dictionary
        """
        now = datetime.now(UTC)
        date_str = now.strftime("%Y-%m-%d")
        timestamp_str = now.isoformat()
        schedule_id_str = str(schedule_id) if schedule_id is not None else ""

        def expand_value(value: Any) -> Any:
            if isinstance(value, str):
                value = value.replace("{schedule_id}", schedule_id_str)
                value = value.replace("{date}", date_str)
                value = value.replace("{timestamp}", timestamp_str)
                return value
            elif isinstance(value, dict):
                return {k: expand_value(v) for k, v in value.items()}
            elif isinstance(value, list):
                return [expand_value(item) for item in value]
            else:
                return value

        return cast(dict[Any, Any], expand_value(template))

    async def process_due_schedules(
        self, current_time: datetime | None = None, use_execution_service: bool = True
    ) -> int:
        """
        Process all due scheduled tasks.

        Queries for all active scheduled tasks where next_run <= current_time,
        executes each task by enqueueing it, and updates tracking fields.

        DD-F060: Enhanced with optional execution service integration for
        run history tracking and notifications.

        This method is designed to be called by the scheduler daemon's polling loop.
        It handles errors gracefully - if one scheduled task fails, others continue.

        Args:
            current_time: Current time (defaults to now in UTC)
            use_execution_service: If True, use ScheduleExecutionService for
                comprehensive tracking (history, notifications). Default True.

        Returns:
            Count of scheduled tasks processed successfully

        Example:
            >>> scheduler = TaskScheduler(session)
            >>> count = await scheduler.process_due_schedules()
            >>> print(f"Processed {count} scheduled tasks")
        """
        if current_time is None:
            current_time = datetime.now(UTC)

        # Query due schedules: is_active AND next_run <= current_time
        result = await self.session.execute(
            select(ScheduledTask)
            .where(
                ScheduledTask.is_active == True,  # noqa: E712
                ScheduledTask.next_run <= current_time,
            )
            .order_by(ScheduledTask.next_run)
        )
        due_schedules = result.scalars().all()

        if not due_schedules:
            logger.debug("no_due_schedules", current_time=current_time.isoformat())
            return 0

        # DD-F060: Use execution service for comprehensive tracking
        execution_service = None
        if use_execution_service:
            from app.services.schedule_execution_service import ScheduleExecutionService

            execution_service = ScheduleExecutionService(self.session)

        processed_count = 0
        failed_count = 0

        for scheduled in due_schedules:
            try:
                # Expand payload template with schedule context
                payload = self._expand_payload_template(
                    scheduled.payload_template, schedule_id=scheduled.schedule_id
                )

                if execution_service:
                    # DD-F060: Use execution service with full tracking
                    exec_result = await execution_service.execute_schedule(
                        schedule=scheduled, payload=payload, current_time=current_time
                    )

                    if exec_result["status"] == "success":
                        processed_count += 1
                    elif exec_result["status"] == "skipped_quota":
                        # Skipped but not failed - still update next_run
                        pass
                    else:
                        failed_count += 1
                else:
                    # Legacy mode: direct enqueue without tracking
                    task_id = await self.queue_service.enqueue(
                        task_type=scheduled.task_type,
                        payload=payload,
                        priority=4,
                    )

                    scheduled.last_run = current_time
                    scheduled.run_count += 1
                    scheduled.last_task_id = task_id
                    processed_count += 1

                # Update next_run for all processed schedules using user's timezone
                tz = scheduled.user_timezone or "UTC"
                trigger = CronTrigger.from_crontab(scheduled.cron_expression, timezone=tz)
                scheduled.next_run = trigger.get_next_fire_time(current_time, current_time)

                await self.session.commit()

                logger.info(
                    "scheduled_task_processed",
                    schedule_id=scheduled.schedule_id,
                    task_type=scheduled.task_type,
                    run_count=scheduled.run_count,
                    next_run=scheduled.next_run.isoformat() if scheduled.next_run else None,
                )

            except Exception as e:
                failed_count += 1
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
            failed=failed_count,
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
