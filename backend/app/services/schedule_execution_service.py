"""
Schedule Execution Service (DD-F060).

Orchestrates scheduled task execution with:
- Run history tracking via ScheduleRunHistoryService
- User notifications for schedule events
- Failure tracking and auto-pause logic
- Quota validation before execution
"""

from datetime import UTC, datetime
from typing import Any, cast

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.podcast import Podcast
from app.models.schedule_run_history import ScheduleRunHistory
from app.models.scheduled_task import ScheduledTask
from app.models.user_notification import UserNotification
from app.services.schedule_run_history_service import ScheduleRunHistoryService
from app.services.task_queue_service import TaskQueueService
from app.services.user_notification_service import UserNotificationService

logger = structlog.get_logger(__name__)


class ScheduleExecutionService:
    """
    Orchestrates scheduled task execution with comprehensive tracking.

    Responsibilities:
    - Execute scheduled tasks with history logging
    - Track consecutive failures and auto-pause
    - Send user notifications for schedule events
    - Validate quota before episode generation
    """

    # Auto-pause threshold: pause after N consecutive failures
    AUTO_PAUSE_THRESHOLD = 3

    def __init__(self, session: AsyncSession):
        self.session = session
        self.history_service = ScheduleRunHistoryService(session)
        self.notification_service = UserNotificationService(session)
        self.queue_service = TaskQueueService(session)

    async def execute_schedule(
        self, schedule: ScheduledTask, payload: dict[str, Any], current_time: datetime | None = None
    ) -> dict[str, Any]:
        """
        Execute a scheduled task with full history tracking.

        Args:
            schedule: ScheduledTask to execute
            payload: Expanded payload for the task
            current_time: Current time for tracking (defaults to now)

        Returns:
            Execution result dict with status and details
        """
        if current_time is None:
            current_time = datetime.now(UTC)

        # Get podcast info for notifications
        podcast_id = payload.get("podcast_id")
        podcast = await self._get_podcast(podcast_id) if podcast_id else None

        # Start run history record
        # Note: podcast_id should always be present for schedule runs that involve podcasts.
        # For non-podcast tasks, use 0 as a placeholder (DB constraint allows this).
        resolved_podcast_id = cast(int, podcast_id) if podcast_id else 0
        run = await self.history_service.start_run(
            schedule_id=schedule.schedule_id,
            podcast_id=resolved_podcast_id,
        )

        try:
            # Check quota if this is an episode generation task
            if schedule.task_type in ["episode_generation", "scheduled_episode_creation"]:
                quota_check = await self._check_quota(podcast_id, podcast)
                if not quota_check["has_quota"]:
                    return await self._handle_quota_skip(schedule, run, podcast, quota_check)

            # Enqueue the actual task
            task_id = await self.queue_service.enqueue(
                task_type=schedule.task_type,
                payload=payload,
                priority=4,  # High priority for scheduled tasks
            )

            # Update schedule tracking
            schedule.last_run = current_time
            schedule.run_count += 1
            schedule.last_task_id = task_id
            schedule.record_success()  # Reset consecutive failures

            await self.session.commit()

            # Complete run history with success
            await self.history_service.complete_run(
                run=run,
                status=ScheduleRunHistory.STATUS_SUCCESS,
                episode_id=None,  # Will be set by task completion handler
            )

            logger.info(
                "schedule_executed_successfully",
                schedule_id=schedule.schedule_id,
                task_id=task_id,
                podcast_id=podcast_id,
                run_count=schedule.run_count,
            )

            return {
                "status": "success",
                "task_id": task_id,
                "run_id": run.run_id,
                "schedule_id": schedule.schedule_id,
            }

        except Exception as e:
            return await self._handle_execution_failure(schedule, run, podcast, str(e))

    async def _handle_quota_skip(
        self,
        schedule: ScheduledTask,
        run: ScheduleRunHistory,
        podcast: Podcast | None,
        quota_info: dict[str, Any],
    ) -> dict[str, Any]:
        """Handle schedule skip due to quota exhaustion."""
        # Complete run with skipped status
        await self.history_service.complete_run(
            run=run, status=ScheduleRunHistory.STATUS_SKIPPED_QUOTA, quota_info=quota_info
        )

        # Send notification if podcast owner exists
        if podcast and podcast.user_id:
            await self.notification_service.create_notification(
                user_id=podcast.user_id,
                notification_type=UserNotification.TYPE_QUOTA_INSUFFICIENT,
                title=f"Episode Skipped - {podcast.title}",
                message=(
                    f"Scheduled episode skipped due to insufficient quota. "
                    f"Required: {quota_info.get('required', 0)} min, "
                    f"Available: {quota_info.get('available', 0)} min."
                ),
                related_entity_type=UserNotification.ENTITY_PODCAST,
                related_entity_id=podcast.podcast_id,
                action_url="/dashboard/usage",
            )

        logger.warning(
            "schedule_skipped_quota",
            schedule_id=schedule.schedule_id,
            podcast_id=podcast.podcast_id if podcast else None,
            quota_info=quota_info,
        )

        return {
            "status": "skipped_quota",
            "run_id": run.run_id,
            "schedule_id": schedule.schedule_id,
            "quota_info": quota_info,
        }

    async def _handle_execution_failure(
        self,
        schedule: ScheduledTask,
        run: ScheduleRunHistory,
        podcast: Podcast | None,
        error_message: str,
    ) -> dict[str, Any]:
        """Handle schedule execution failure."""
        # Record failure and check if auto-pause needed
        should_pause = schedule.record_failure(error_message)

        if should_pause:
            schedule.pause(reason=ScheduledTask.PAUSE_FAILURE, error_message=error_message)
            logger.warning(
                "schedule_auto_paused",
                schedule_id=schedule.schedule_id,
                consecutive_failures=schedule.consecutive_failures,
                error=error_message,
            )

        await self.session.commit()

        # Complete run history with failure
        await self.history_service.complete_run(
            run=run, status=ScheduleRunHistory.STATUS_FAILED, error_message=error_message
        )

        # Send notification if auto-paused
        if should_pause and podcast and podcast.user_id:
            await self.notification_service.create_notification(
                user_id=podcast.user_id,
                notification_type=UserNotification.TYPE_SCHEDULE_PAUSED,
                title=f"Schedule Paused - {podcast.title}",
                message=(
                    f"Episode schedule paused after {schedule.consecutive_failures} "
                    f"consecutive failures. Error: {error_message[:100]}..."
                ),
                related_entity_type=UserNotification.ENTITY_SCHEDULE,
                related_entity_id=schedule.schedule_id,
                action_url=f"/podcasts/{podcast.podcast_id}/settings?tab=schedules",
            )

        logger.error(
            "schedule_execution_failed",
            schedule_id=schedule.schedule_id,
            podcast_id=podcast.podcast_id if podcast else None,
            consecutive_failures=schedule.consecutive_failures,
            auto_paused=should_pause,
            error=error_message,
        )

        return {
            "status": "failed",
            "run_id": run.run_id,
            "schedule_id": schedule.schedule_id,
            "error": error_message,
            "auto_paused": should_pause,
        }

    async def _get_podcast(self, podcast_id: int | None) -> Podcast | None:
        """Fetch podcast by ID (excludes deleted podcasts)."""
        if not podcast_id:
            return None

        result = await self.session.execute(
            select(Podcast).where(Podcast.podcast_id == podcast_id, Podcast.status != "deleted")
        )
        return cast(Podcast | None, result.scalar_one_or_none())

    async def _check_quota(self, podcast_id: int | None, podcast: Podcast | None) -> dict[str, Any]:
        """
        Check if user has sufficient quota for episode generation.

        Uses RTF formula per DD-F060 FR-04:
        required_minutes = target_duration_minutes × RTF_SCHEDULE_VALUE

        Returns:
            Dict with has_quota, required, available keys
        """
        if not podcast or not podcast.user_id:
            return {"has_quota": True, "required": 0, "available": 0}

        try:
            # Import here to avoid circular imports
            from app.core.config import settings
            from app.services.quota_service import QuotaService
            from app.services.tier_service import TierService

            tier_service = TierService(self.session)
            quota_service = QuotaService(self.session, tier_service)

            # Get available minutes (monthly remaining + alacarte)
            quota_summary = await quota_service.get_quota_summary(podcast.user_id)
            monthly_remaining = quota_summary["monthly_minutes"]["remaining"]
            alacarte_balance = quota_summary["alacarte_minutes"]
            available = monthly_remaining + alacarte_balance

            # DD-F060 FR-04: Apply RTF formula for quota calculation
            # required_minutes = target_duration × rtf_schedule_value
            # Use calculated duration from segment_mix, not stale target_duration_minutes
            target_duration = podcast.get_calculated_duration_minutes()
            rtf_value = settings.RTF_SCHEDULE_VALUE
            required = int(target_duration * rtf_value)

            logger.debug(
                "quota_check_rtf",
                podcast_id=podcast_id,
                target_duration=target_duration,
                rtf_value=rtf_value,
                required=required,
                available=available,
            )

            return {
                "has_quota": available >= required,
                "required": required,
                "available": available,
                "rtf_value": rtf_value,
            }
        except Exception as e:
            logger.warning("quota_check_failed", podcast_id=podcast_id, error=str(e))
            # Fail open - allow execution if quota check fails
            return {"has_quota": True, "required": 0, "available": 0, "error": str(e)}

    async def notify_episode_completed(
        self, user_id: int, episode_id: int, podcast_title: str, episode_title: str
    ) -> None:
        """
        Send notification when scheduled episode completes.

        Called by episode completion handler.
        """
        await self.notification_service.create_notification(
            user_id=user_id,
            notification_type=UserNotification.TYPE_EPISODE_COMPLETED,
            title=f"Episode Ready - {podcast_title}",
            message=f'"{episode_title}" is now available.',
            related_entity_type=UserNotification.ENTITY_EPISODE,
            related_entity_id=episode_id,
            action_url=f"/episodes/{episode_id}",
        )

        logger.info("episode_completed_notification_sent", user_id=user_id, episode_id=episode_id)

    async def notify_episode_failed(
        self, user_id: int, episode_id: int, podcast_title: str, error_message: str
    ) -> None:
        """
        Send notification when scheduled episode fails.

        Called by episode failure handler.
        """
        await self.notification_service.create_notification(
            user_id=user_id,
            notification_type=UserNotification.TYPE_EPISODE_FAILED,
            title=f"Episode Failed - {podcast_title}",
            message=f"Episode generation failed: {error_message[:100]}...",
            related_entity_type=UserNotification.ENTITY_EPISODE,
            related_entity_id=episode_id,
            action_url=f"/episodes/{episode_id}",
        )

        logger.info("episode_failed_notification_sent", user_id=user_id, episode_id=episode_id)
