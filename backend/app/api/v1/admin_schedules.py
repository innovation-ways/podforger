"""
Admin System Scheduling API endpoints (DD-15 Phase 3).

Admin-level system scheduling - administrators can create schedules for:
- RSS ingestion (rss_fetch_single, rss_fetch_all)
- Article classification (classify_articles)
- Episode generation (episode_generation)

Requires admin role for all operations.
"""


import structlog
from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.permissions import require_admin
from app.core.database import get_db
from app.models.scheduled_task import ScheduledTask
from app.models.user import User
from app.schemas.scheduled_task import (
    AdminScheduleCreateRequest,
    AdminScheduleResponse,
    AdminScheduleUpdateRequest,
)
from app.services.task_scheduler import TaskScheduler

logger = structlog.get_logger()

router = APIRouter(
    prefix="/api/v1/admin/schedules",
    tags=["admin-schedules"],
    dependencies=[Depends(require_admin)]  # All endpoints require admin
)


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=AdminScheduleResponse,
    summary="Create system schedule (Admin)",
    description="""
    Create system-level scheduled task.

    **Admin Only** - Requires system administrator role.

    Allowed task types:
    - `episode_generation`: Generate podcast episodes
    - `rss_fetch_single`: Fetch single RSS source
    - `rss_fetch_all`: Fetch all active RSS sources
    - `classify_articles`: Classify articles for podcast

    Payload template supports placeholders:
    - `{date}`: Current date (YYYY-MM-DD)
    - `{timestamp}`: Current ISO timestamp

    Examples:
    - RSS fetch every 6 hours: `{"source_id": 1}` with `"0 */6 * * *"`
    - Daily classification: `{"podcast_id": 123}` with `"0 0 * * *"`
    """
)
async def create_admin_schedule(
    request: AdminScheduleCreateRequest,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> AdminScheduleResponse:
    """Create system schedule."""
    logger.info(
        "api_create_admin_schedule",
        admin_id=admin.user_id,
        task_type=request.task_type,
        cron=request.cron_expression
    )

    scheduler = TaskScheduler(session)

    try:
        schedule_id = await scheduler.create_scheduled_task(
            task_type=request.task_type,
            payload_template=request.payload_template,
            cron_expression=request.cron_expression,
            description=request.description,
            is_active=request.is_active
        )

        # Fetch created schedule
        result = await session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        )
        schedule = result.scalar_one()

        logger.info(
            "admin_schedule_created",
            schedule_id=schedule_id,
            admin_id=admin.user_id,
            task_type=request.task_type,
            next_run=schedule.next_run.isoformat() if schedule.next_run else None
        )

        return AdminScheduleResponse(
            schedule_id=schedule.schedule_id,
            task_type=schedule.task_type,
            payload_template=schedule.payload_template,
            cron_expression=schedule.cron_expression,
            description=schedule.description,
            is_active=schedule.is_active,
            next_run=schedule.next_run,
            last_run=schedule.last_run,
            run_count=schedule.run_count,
            last_task_id=schedule.last_task_id,
            created_at=schedule.created_date
        )

    except ValueError as e:
        await session.rollback()
        logger.error(
            "invalid_admin_schedule_request",
            admin_id=admin.user_id,
            error=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        await session.rollback()
        logger.error(
            "admin_schedule_creation_failed",
            admin_id=admin.user_id,
            error=str(e),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create schedule"
        )


@router.get(
    "/",
    response_model=list[AdminScheduleResponse],
    summary="List all system schedules (Admin)",
    description="""
    Get all system schedules across all task types.

    **Admin Only** - Requires system administrator role.

    Optional filters:
    - `task_type`: Filter by task type
    - `active_only`: Show only active schedules
    """
)
async def list_admin_schedules(
    task_type: str | None = Query(None, description="Filter by task type"),
    active_only: bool = Query(False, description="Show only active schedules"),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> list[AdminScheduleResponse]:
    """List all system schedules."""
    query = select(ScheduledTask).order_by(ScheduledTask.created_date.desc())

    if task_type:
        query = query.where(ScheduledTask.task_type == task_type)

    if active_only:
        query = query.where(ScheduledTask.is_active == True)

    result = await session.execute(query)
    schedules = result.scalars().all()

    logger.info(
        "api_list_admin_schedules",
        admin_id=admin.user_id,
        task_type_filter=task_type,
        active_only=active_only,
        count=len(schedules)
    )

    return [
        AdminScheduleResponse(
            schedule_id=s.schedule_id,
            task_type=s.task_type,
            payload_template=s.payload_template,
            cron_expression=s.cron_expression,
            description=s.description,
            is_active=s.is_active,
            next_run=s.next_run,
            last_run=s.last_run,
            run_count=s.run_count,
            last_task_id=s.last_task_id,
            created_at=s.created_date
        )
        for s in schedules
    ]


@router.get(
    "/{schedule_id}",
    response_model=AdminScheduleResponse,
    summary="Get system schedule details (Admin)",
    description="Get specific schedule details. Admin only."
)
async def get_admin_schedule(
    schedule_id: int = Path(..., description="Schedule ID"),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> AdminScheduleResponse:
    """Get schedule details."""
    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    schedule = result.scalar_one_or_none()

    if not schedule:
        logger.warning(
            "admin_schedule_not_found",
            schedule_id=schedule_id,
            admin_id=admin.user_id
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Schedule {schedule_id} not found"
        )

    return AdminScheduleResponse(
        schedule_id=schedule.schedule_id,
        task_type=schedule.task_type,
        payload_template=schedule.payload_template,
        cron_expression=schedule.cron_expression,
        description=schedule.description,
        is_active=schedule.is_active,
        next_run=schedule.next_run,
        last_run=schedule.last_run,
        run_count=schedule.run_count,
        last_task_id=schedule.last_task_id,
        created_at=schedule.created_date
    )


@router.patch(
    "/{schedule_id}",
    response_model=AdminScheduleResponse,
    summary="Update system schedule (Admin)",
    description="Update schedule cron, description, or payload. Admin only."
)
async def update_admin_schedule(
    schedule_id: int = Path(..., description="Schedule ID"),
    request: AdminScheduleUpdateRequest = ...,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> AdminScheduleResponse:
    """Update schedule details."""
    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    schedule = result.scalar_one_or_none()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Schedule {schedule_id} not found"
        )

    scheduler = TaskScheduler(session)

    try:
        # Update cron expression if provided
        if request.cron_expression:
            await scheduler.update_cron_expression(schedule_id, request.cron_expression)

        # Update description if provided
        if request.description is not None:
            schedule.description = request.description

        # Update payload template if provided
        if request.payload_template is not None:
            schedule.payload_template = request.payload_template

        await session.commit()
        await session.refresh(schedule)

        logger.info(
            "admin_schedule_updated",
            schedule_id=schedule_id,
            admin_id=admin.user_id,
            updated_cron=request.cron_expression is not None,
            updated_description=request.description is not None,
            updated_payload=request.payload_template is not None
        )

        return AdminScheduleResponse(
            schedule_id=schedule.schedule_id,
            task_type=schedule.task_type,
            payload_template=schedule.payload_template,
            cron_expression=schedule.cron_expression,
            description=schedule.description,
            is_active=schedule.is_active,
            next_run=schedule.next_run,
            last_run=schedule.last_run,
            run_count=schedule.run_count,
            last_task_id=schedule.last_task_id,
            created_at=schedule.created_date
        )

    except ValueError as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        await session.rollback()
        logger.error(
            "admin_schedule_update_failed",
            schedule_id=schedule_id,
            error=str(e),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update schedule"
        )


@router.delete(
    "/{schedule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete system schedule (Admin)",
    description="Delete schedule permanently. Admin only."
)
async def delete_admin_schedule(
    schedule_id: int = Path(..., description="Schedule ID"),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> None:
    """Delete schedule."""
    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    schedule = result.scalar_one_or_none()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Schedule {schedule_id} not found"
        )

    scheduler = TaskScheduler(session)
    await scheduler.delete_scheduled_task(schedule_id)

    logger.info(
        "admin_schedule_deleted",
        schedule_id=schedule_id,
        admin_id=admin.user_id,
        task_type=schedule.task_type
    )


@router.post(
    "/{schedule_id}/activate",
    response_model=AdminScheduleResponse,
    summary="Activate system schedule (Admin)",
    description="Resume execution of paused schedule. Admin only."
)
async def activate_admin_schedule(
    schedule_id: int = Path(..., description="Schedule ID"),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> AdminScheduleResponse:
    """Activate schedule."""
    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    schedule = result.scalar_one_or_none()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Schedule {schedule_id} not found"
        )

    scheduler = TaskScheduler(session)
    await scheduler.activate_scheduled_task(schedule_id)
    await session.refresh(schedule)

    logger.info(
        "admin_schedule_activated",
        schedule_id=schedule_id,
        admin_id=admin.user_id,
        next_run=schedule.next_run.isoformat() if schedule.next_run else None
    )

    return AdminScheduleResponse(
        schedule_id=schedule.schedule_id,
        task_type=schedule.task_type,
        payload_template=schedule.payload_template,
        cron_expression=schedule.cron_expression,
        description=schedule.description,
        is_active=schedule.is_active,
        next_run=schedule.next_run,
        last_run=schedule.last_run,
        run_count=schedule.run_count,
        last_task_id=schedule.last_task_id,
        created_at=schedule.created_date
    )


@router.post(
    "/{schedule_id}/deactivate",
    response_model=AdminScheduleResponse,
    summary="Deactivate system schedule (Admin)",
    description="Pause schedule execution without deleting. Admin only."
)
async def deactivate_admin_schedule(
    schedule_id: int = Path(..., description="Schedule ID"),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> AdminScheduleResponse:
    """Deactivate schedule."""
    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    schedule = result.scalar_one_or_none()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Schedule {schedule_id} not found"
        )

    scheduler = TaskScheduler(session)
    await scheduler.deactivate_scheduled_task(schedule_id)
    await session.refresh(schedule)

    logger.info(
        "admin_schedule_deactivated",
        schedule_id=schedule_id,
        admin_id=admin.user_id
    )

    return AdminScheduleResponse(
        schedule_id=schedule.schedule_id,
        task_type=schedule.task_type,
        payload_template=schedule.payload_template,
        cron_expression=schedule.cron_expression,
        description=schedule.description,
        is_active=schedule.is_active,
        next_run=schedule.next_run,
        last_run=schedule.last_run,
        run_count=schedule.run_count,
        last_task_id=schedule.last_task_id,
        created_at=schedule.created_date
    )
