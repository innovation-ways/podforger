"""
Episode Scheduling Service (DD-F004 Phase 4).

Manages scheduled episode generation using existing TaskScheduler infrastructure.
Converts podcast publication schedules to cron expressions with pre-launch offset.
"""
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
import structlog

from app.models.scheduled_task import ScheduledTask
from app.services.task_scheduler import TaskScheduler
from app.services.config_service import get_config_value

logger = structlog.get_logger(__name__)


class EpisodeSchedulingService:
    """
    Manages podcast episode scheduling with APScheduler integration.

    Responsibilities:
    - Convert publication schedules to cron expressions
    - Apply pre-launch timing offset (episode ready before scheduled time)
    - ISO 8601 weekday to cron weekday conversion
    - Schedule lifecycle management (create, update, delete, pause, resume)
    """

    def __init__(self, db: AsyncSession):
        """
        Initialize scheduling service.

        Args:
            db: Database session for config and scheduled_tasks access
        """
        self.db = db
        self.task_scheduler = TaskScheduler(db)

    async def create_episode_schedules(
        self,
        podcast_id: int,
        episode_frequency: str,
        publication_schedule: Optional[dict]
    ) -> List[int]:
        """
        Create scheduled tasks for podcast episode generation.

        Args:
            podcast_id: Podcast ID
            episode_frequency: 'daily', 'weekly', 'weekly_custom', 'monthly', 'manual'
            publication_schedule: Schedule configuration dict with timeOfDay, etc.

        Returns:
            List of created schedule_ids

        Raises:
            ValueError: If frequency is invalid or required schedule fields missing

        Examples:
            Daily:
                >>> await service.create_episode_schedules(
                ...     podcast_id=123,
                ...     episode_frequency='daily',
                ...     publication_schedule={'timeOfDay': '09:00'}
                ... )
                [456]  # Returns single schedule_id

            Weekly Custom (multiple schedules):
                >>> await service.create_episode_schedules(
                ...     podcast_id=123,
                ...     episode_frequency='weekly_custom',
                ...     publication_schedule={'days': [1, 3, 5], 'timeOfDay': '10:00'}
                ... )
                [10, 11, 12]  # Returns 3 schedule_ids (Mon, Wed, Fri)

            Manual (no schedules):
                >>> await service.create_episode_schedules(
                ...     podcast_id=123,
                ...     episode_frequency='manual',
                ...     publication_schedule=None
                ... )
                []  # Returns empty list
        """
        # Manual frequency: no scheduled tasks
        if episode_frequency == 'manual':
            logger.info("episode_scheduling_skipped_manual", podcast_id=podcast_id)
            return []

        # Validate publication_schedule provided (must not be None)
        if publication_schedule is None:
            raise ValueError(
                f"publication_schedule required for {episode_frequency} frequency"
            )

        # Validate timeOfDay is provided
        time_of_day = publication_schedule.get('timeOfDay')
        if not time_of_day:
            raise ValueError("timeOfDay required in publication_schedule")

        # Validate frequency-specific fields BEFORE calculating launch time
        if episode_frequency == 'daily':
            pass  # No additional validation needed

        elif episode_frequency == 'weekly':
            day_of_week = publication_schedule.get('dayOfWeek')
            if day_of_week is None:
                raise ValueError("dayOfWeek required for weekly frequency")

        elif episode_frequency == 'weekly_custom':
            days = publication_schedule.get('days')
            if not days:
                raise ValueError("days array required for weekly_custom frequency")

        elif episode_frequency == 'monthly':
            day_of_month = publication_schedule.get('dayOfMonth')
            if day_of_month is None:
                raise ValueError("dayOfMonth required for monthly frequency")

        else:
            raise ValueError(f"Invalid episode_frequency: {episode_frequency}")

        # Calculate actual launch time (subtract pre-launch offset)
        launch_hour, launch_minute = await self._calculate_launch_time(time_of_day)

        schedule_ids = []

        # Create schedule based on frequency type
        if episode_frequency == 'daily':
            schedule_id = await self._create_daily_schedule(
                podcast_id, launch_hour, launch_minute, time_of_day
            )
            schedule_ids.append(schedule_id)

        elif episode_frequency == 'weekly':
            day_of_week = publication_schedule.get('dayOfWeek')
            schedule_id = await self._create_weekly_schedule(
                podcast_id, day_of_week, launch_hour, launch_minute, time_of_day
            )
            schedule_ids.append(schedule_id)

        elif episode_frequency == 'weekly_custom':
            days = publication_schedule.get('days')
            # Create one schedule per day
            for day in days:
                schedule_id = await self._create_weekly_schedule(
                    podcast_id, day, launch_hour, launch_minute, time_of_day
                )
                schedule_ids.append(schedule_id)

        elif episode_frequency == 'monthly':
            day_of_month = publication_schedule.get('dayOfMonth')
            schedule_id = await self._create_monthly_schedule(
                podcast_id, day_of_month, launch_hour, launch_minute, time_of_day
            )
            schedule_ids.append(schedule_id)

        logger.info(
            "episode_schedules_created",
            podcast_id=podcast_id,
            frequency=episode_frequency,
            schedule_count=len(schedule_ids),
            schedule_ids=schedule_ids
        )

        return schedule_ids

    async def update_episode_schedules(
        self,
        podcast_id: int,
        episode_frequency: str,
        publication_schedule: Optional[dict]
    ) -> List[int]:
        """
        Update podcast episode schedules (delete old, create new).

        This is a delete-and-recreate operation because cron expressions
        and schedule counts may change significantly.

        Args:
            podcast_id: Podcast ID
            episode_frequency: New frequency
            publication_schedule: New schedule configuration

        Returns:
            List of new schedule_ids

        Examples:
            >>> # Change from daily to weekly custom
            >>> await service.update_episode_schedules(
            ...     podcast_id=123,
            ...     episode_frequency='weekly_custom',
            ...     publication_schedule={'days': [1, 5], 'timeOfDay': '10:00'}
            ... )
            [20, 21]  # New schedules created
        """
        # Delete all existing schedules
        await self.delete_episode_schedules(podcast_id)

        # Create new schedules (unless manual)
        if episode_frequency != 'manual' and publication_schedule:
            return await self.create_episode_schedules(
                podcast_id, episode_frequency, publication_schedule
            )

        return []

    async def delete_episode_schedules(self, podcast_id: int) -> int:
        """
        Delete all scheduled tasks for a podcast.

        Used when:
        - Podcast is archived/deleted
        - Changing to manual frequency
        - Updating schedules (delete-then-create)

        Args:
            podcast_id: Podcast ID

        Returns:
            Number of schedules deleted
        """
        # Find all scheduled tasks for this podcast
        result = await self.db.execute(
            select(ScheduledTask).where(
                and_(
                    ScheduledTask.task_type == 'episode_generation',
                    ScheduledTask.payload_template['podcast_id'].astext == str(podcast_id)
                )
            )
        )
        scheduled_tasks = result.scalars().all()

        count = 0
        for task in scheduled_tasks:
            await self.task_scheduler.delete_scheduled_task(task.schedule_id)
            count += 1

        logger.info(
            "episode_schedules_deleted",
            podcast_id=podcast_id,
            count=count
        )

        return count

    async def pause_episode_schedules(self, podcast_id: int) -> int:
        """
        Pause (deactivate) all scheduled tasks for a podcast.

        Schedules remain in database but won't trigger episode generation.
        Use when temporarily disabling podcast without deleting schedules.

        Args:
            podcast_id: Podcast ID

        Returns:
            Number of schedules paused
        """
        result = await self.db.execute(
            select(ScheduledTask).where(
                and_(
                    ScheduledTask.task_type == 'episode_generation',
                    ScheduledTask.payload_template['podcast_id'].astext == str(podcast_id),
                    ScheduledTask.is_active == True
                )
            )
        )
        scheduled_tasks = result.scalars().all()

        count = 0
        for task in scheduled_tasks:
            await self.task_scheduler.deactivate_scheduled_task(task.schedule_id)
            count += 1

        logger.info(
            "episode_schedules_paused",
            podcast_id=podcast_id,
            count=count
        )

        return count

    async def resume_episode_schedules(self, podcast_id: int) -> int:
        """
        Resume (activate) all paused scheduled tasks for a podcast.

        Re-enables previously paused schedules.

        Args:
            podcast_id: Podcast ID

        Returns:
            Number of schedules resumed
        """
        result = await self.db.execute(
            select(ScheduledTask).where(
                and_(
                    ScheduledTask.task_type == 'episode_generation',
                    ScheduledTask.payload_template['podcast_id'].astext == str(podcast_id),
                    ScheduledTask.is_active == False
                )
            )
        )
        scheduled_tasks = result.scalars().all()

        count = 0
        for task in scheduled_tasks:
            await self.task_scheduler.activate_scheduled_task(task.schedule_id)
            count += 1

        logger.info(
            "episode_schedules_resumed",
            podcast_id=podcast_id,
            count=count
        )

        return count

    # ==================== Private Helper Methods ====================

    async def _calculate_launch_time(self, time_of_day: str) -> tuple[int, int]:
        """
        Calculate actual launch time considering pre-launch offset.

        Episodes must be READY by scheduled time, not STARTED at scheduled time.
        We subtract the pre-launch offset to ensure episodes complete in time.

        Args:
            time_of_day: "HH:MM" format (e.g., "09:00")

        Returns:
            Tuple of (hour, minute) for cron schedule

        Examples:
            >>> # With episode_launch_minutes_before=30
            >>> await service._calculate_launch_time("09:00")
            (8, 30)  # Launch at 08:30 to be ready by 09:00

            >>> await service._calculate_launch_time("00:15")
            (23, 45)  # Wraps to previous day
        """
        hour, minute = map(int, time_of_day.split(":"))

        # Get offset from config (default 30 minutes)
        offset_minutes = await get_config_value(
            self.db, 'global', 'episode_launch_minutes_before', 30
        )

        # Calculate launch time
        total_minutes = hour * 60 + minute - offset_minutes
        if total_minutes < 0:
            # Wrap to previous day
            total_minutes += 24 * 60

        launch_hour = total_minutes // 60
        launch_minute = total_minutes % 60

        return launch_hour, launch_minute

    async def _create_daily_schedule(
        self,
        podcast_id: int,
        hour: int,
        minute: int,
        scheduled_time: str
    ) -> int:
        """
        Create daily episode generation schedule.

        Cron: {minute} {hour} * * *

        Args:
            podcast_id: Podcast ID
            hour: Cron hour (0-23)
            minute: Cron minute (0-59)
            scheduled_time: Original publication time for logging

        Returns:
            Created schedule_id
        """
        cron_expression = f"{minute} {hour} * * *"
        payload = {
            "podcast_id": podcast_id,
            "scheduled_date": "{{current_date}}",
            "scheduled_time": scheduled_time,
            "trigger": "scheduled"
        }

        schedule_id = await self.task_scheduler.create_scheduled_task(
            task_type="episode_generation",
            payload_template=payload,
            cron_expression=cron_expression,
            description=f"Daily episode generation for podcast {podcast_id}",
            is_active=True
        )

        return schedule_id

    async def _create_weekly_schedule(
        self,
        podcast_id: int,
        day_of_week: int,
        hour: int,
        minute: int,
        scheduled_time: str
    ) -> int:
        """
        Create weekly episode generation schedule.

        Converts ISO 8601 weekday (1-7) to cron weekday (0-6).

        ISO 8601: 1=Monday, 2=Tuesday, ..., 7=Sunday
        Cron:     0=Sunday, 1=Monday, ..., 6=Saturday

        Conversion formula: cron_day = day_of_week % 7
        - Monday (1): 1 % 7 = 1
        - Tuesday (2): 2 % 7 = 2
        - ...
        - Saturday (6): 6 % 7 = 6
        - Sunday (7): 7 % 7 = 0 ✓

        Cron: {minute} {hour} * * {day_of_week}

        Args:
            podcast_id: Podcast ID
            day_of_week: ISO 8601 weekday (1=Monday, 7=Sunday)
            hour: Cron hour (0-23)
            minute: Cron minute (0-59)
            scheduled_time: Original publication time for logging

        Returns:
            Created schedule_id
        """
        # Convert ISO 8601 (1-7) to cron (0-6)
        cron_day = day_of_week % 7

        cron_expression = f"{minute} {hour} * * {cron_day}"
        payload = {
            "podcast_id": podcast_id,
            "scheduled_date": "{{current_date}}",
            "scheduled_time": scheduled_time,
            "trigger": "scheduled",
            "day_of_week": day_of_week
        }

        # Human-readable day names for description
        day_names = [
            'Monday', 'Tuesday', 'Wednesday', 'Thursday',
            'Friday', 'Saturday', 'Sunday'
        ]
        day_name = day_names[day_of_week - 1]  # ISO 8601: 1=Monday

        schedule_id = await self.task_scheduler.create_scheduled_task(
            task_type="episode_generation",
            payload_template=payload,
            cron_expression=cron_expression,
            description=f"Weekly episode generation for podcast {podcast_id} ({day_name})",
            is_active=True
        )

        return schedule_id

    async def _create_monthly_schedule(
        self,
        podcast_id: int,
        day_of_month: int,
        hour: int,
        minute: int,
        scheduled_time: str
    ) -> int:
        """
        Create monthly episode generation schedule.

        Cron: {minute} {hour} {day_of_month} * *

        Note: Cron automatically skips months where the day doesn't exist.
        For example, day 31 will only run in months with 31 days.

        Args:
            podcast_id: Podcast ID
            day_of_month: Day of month (1-31)
            hour: Cron hour (0-23)
            minute: Cron minute (0-59)
            scheduled_time: Original publication time for logging

        Returns:
            Created schedule_id
        """
        cron_expression = f"{minute} {hour} {day_of_month} * *"
        payload = {
            "podcast_id": podcast_id,
            "scheduled_date": "{{current_date}}",
            "scheduled_time": scheduled_time,
            "trigger": "scheduled",
            "day_of_month": day_of_month
        }

        schedule_id = await self.task_scheduler.create_scheduled_task(
            task_type="episode_generation",
            payload_template=payload,
            cron_expression=cron_expression,
            description=f"Monthly episode generation for podcast {podcast_id} (day {day_of_month})",
            is_active=True
        )

        return schedule_id
