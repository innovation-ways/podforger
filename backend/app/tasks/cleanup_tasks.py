"""
Cleanup Task Executors (DD-F060).

Task implementations for data retention and cleanup operations.
"""

from structlog import get_logger

from app.core.database import async_session_maker
from app.services.schedule_run_history_service import ScheduleRunHistoryService
from app.services.user_notification_service import UserNotificationService
from app.tasks.registry import register_task

logger = get_logger(__name__)


@register_task("notification_cleanup")
async def notification_cleanup_task(payload: dict) -> None:
    """
    Clean up old notifications based on retention policy (DD-F060).

    Per DD-F060 Section 5.4, notifications older than 30 days are deleted.

    Payload:
        retention_days (int, optional): Number of days to retain notifications (default: 30)

    Returns:
        None
    """
    retention_days = payload.get("retention_days", 30)

    logger.info("notification_cleanup_started", retention_days=retention_days)

    async with async_session_maker() as session:
        service = UserNotificationService(session)
        deleted_count = await service.delete_old_notifications(days=retention_days)

        logger.info(
            "notification_cleanup_completed",
            retention_days=retention_days,
            deleted_count=deleted_count,
        )


@register_task("schedule_history_cleanup")
async def schedule_history_cleanup_task(payload: dict) -> None:
    """
    Clean up old schedule run history based on retention policy (DD-F060 FR-10).

    Per DD-F060 Section 5.4, schedule run history older than 30 days is deleted.

    Payload:
        retention_days (int, optional): Number of days to retain history (default: 30)

    Returns:
        None
    """
    retention_days = payload.get("retention_days", 30)

    logger.info("schedule_history_cleanup_started", retention_days=retention_days)

    async with async_session_maker() as session:
        service = ScheduleRunHistoryService(session)
        deleted_count = await service.cleanup_old_records(retention_days=retention_days)

        logger.info(
            "schedule_history_cleanup_completed",
            retention_days=retention_days,
            deleted_count=deleted_count,
        )
