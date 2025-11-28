"""
User Notifications API endpoints (DD-F060).

Authenticated endpoints for managing user notifications.
Supports listing, reading, marking as read, and deletion.
"""

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.notification import (
    BulkMarkReadRequest,
    BulkMarkReadResponse,
    NotificationCountResponse,
    NotificationDeleteResponse,
    NotificationListResponse,
    NotificationMarkAllReadResponse,
    NotificationMarkReadResponse,
    NotificationRead,
)
from app.services.user_notification_service import UserNotificationService

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get(
    "",
    response_model=NotificationListResponse,
    summary="List user notifications",
    description="Get paginated list of notifications for authenticated user",
)
async def list_notifications(
    unread_only: bool = Query(False, description="Only return unread notifications"),
    notification_type: str | None = Query(None, description="Filter by notification type"),
    limit: int = Query(50, ge=1, le=100, description="Maximum notifications to return"),
    offset: int = Query(0, ge=0, description="Number of notifications to skip"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NotificationListResponse:
    """Get notifications for authenticated user."""
    service = UserNotificationService(session)

    try:
        notifications = await service.get_notifications(
            user_id=current_user.user_id,
            unread_only=unread_only,
            notification_type=notification_type,
            limit=limit,
            offset=offset
        )

        unread_count = await service.get_unread_count(user_id=current_user.user_id)

        # Get total count for pagination (efficient COUNT query)
        total = await service.get_total_count(
            user_id=current_user.user_id,
            unread_only=unread_only
        )

        return NotificationListResponse(
            notifications=[NotificationRead.model_validate(n) for n in notifications],
            total=total,
            unread_count=unread_count,
            offset=offset,
            limit=limit
        )

    except Exception as e:
        logger.error("list_notifications_error", user_id=current_user.user_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve notifications") from None


@router.get(
    "/count",
    response_model=NotificationCountResponse,
    summary="Get unread notification count",
    description="Get count of unread notifications for badge display",
)
async def get_unread_count(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NotificationCountResponse:
    """Get unread notification count."""
    service = UserNotificationService(session)

    try:
        count = await service.get_unread_count(user_id=current_user.user_id)
        return NotificationCountResponse(unread_count=count)

    except Exception as e:
        logger.error("get_unread_count_error", user_id=current_user.user_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get notification count") from None


@router.get(
    "/{notification_id}",
    response_model=NotificationRead,
    summary="Get notification by ID",
    description="Get a specific notification by its ID",
)
async def get_notification(
    notification_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NotificationRead:
    """Get a specific notification."""
    service = UserNotificationService(session)

    notification = await service.get_notification_by_id(
        notification_id=notification_id,
        user_id=current_user.user_id
    )

    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")

    return NotificationRead.model_validate(notification)


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationMarkReadResponse,
    summary="Mark notification as read",
    description="Mark a specific notification as read",
)
async def mark_notification_read(
    notification_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NotificationMarkReadResponse:
    """Mark a notification as read."""
    service = UserNotificationService(session)

    try:
        success = await service.mark_as_read(
            notification_id=notification_id,
            user_id=current_user.user_id
        )

        if not success:
            raise HTTPException(status_code=404, detail="Notification not found")

        return NotificationMarkReadResponse(
            success=True,
            message="Notification marked as read"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "mark_read_error",
            user_id=current_user.user_id,
            notification_id=notification_id,
            error=str(e)
        )
        raise HTTPException(status_code=500, detail="Failed to mark notification as read") from None


@router.post(
    "/read-all",
    response_model=NotificationMarkAllReadResponse,
    summary="Mark all notifications as read",
    description="Mark all unread notifications as read",
)
async def mark_all_notifications_read(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NotificationMarkAllReadResponse:
    """Mark all notifications as read."""
    service = UserNotificationService(session)

    try:
        count = await service.mark_all_as_read(user_id=current_user.user_id)

        return NotificationMarkAllReadResponse(
            success=True,
            marked_count=count
        )

    except Exception as e:
        logger.error("mark_all_read_error", user_id=current_user.user_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to mark notifications as read") from None


@router.post(
    "/mark-read",
    response_model=BulkMarkReadResponse,
    summary="Mark notifications as read (bulk)",
    description="Mark specific notifications as read (DD-F060 Section 5.1). Pass notification_ids array or null/empty to mark all.",
)
async def mark_notifications_read_bulk(
    request: BulkMarkReadRequest,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BulkMarkReadResponse:
    """
    Mark notifications as read (bulk operation).

    Per DD-F060 Section 5.1:
    - If notification_ids is provided and non-empty, mark only those
    - If notification_ids is null or empty, mark all as read
    """
    service = UserNotificationService(session)

    try:
        if request.notification_ids:
            # Mark specific notifications
            count = await service.mark_as_read_bulk(
                user_id=current_user.user_id,
                notification_ids=request.notification_ids
            )
        else:
            # Mark all as read
            count = await service.mark_all_as_read(user_id=current_user.user_id)

        return BulkMarkReadResponse(
            success=True,
            marked_count=count
        )

    except Exception as e:
        logger.error(
            "mark_read_bulk_error",
            user_id=current_user.user_id,
            notification_ids=request.notification_ids,
            error=str(e)
        )
        raise HTTPException(status_code=500, detail="Failed to mark notifications as read") from None


@router.delete(
    "/{notification_id}",
    response_model=NotificationDeleteResponse,
    summary="Delete notification",
    description="Delete a specific notification",
)
async def delete_notification(
    notification_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NotificationDeleteResponse:
    """Delete a notification."""
    service = UserNotificationService(session)

    try:
        success = await service.delete_notification(
            notification_id=notification_id,
            user_id=current_user.user_id
        )

        if not success:
            raise HTTPException(status_code=404, detail="Notification not found")

        return NotificationDeleteResponse(
            success=True,
            message="Notification deleted successfully"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "delete_notification_error",
            user_id=current_user.user_id,
            notification_id=notification_id,
            error=str(e)
        )
        raise HTTPException(status_code=500, detail="Failed to delete notification") from None
