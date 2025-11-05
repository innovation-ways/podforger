"""
Podcast Scheduling API endpoints (DD-15 Phase 2).

User-level podcast scheduling - users can create recurring episode generation
schedules for their own podcasts only.
"""

import structlog
from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.models.podcast import Podcast
from app.models.scheduled_task import ScheduledTask
from app.schemas.scheduled_task import (
    PodcastScheduleCreateRequest,
    PodcastScheduleUpdateRequest,
    PodcastScheduleResponse,
)
from app.services.task_scheduler import TaskScheduler

logger = structlog.get_logger()

router = APIRouter(
    prefix="/api/v1/podcasts/{podcast_id}/schedules",
    tags=["podcast-schedules"]
)


async def get_schedule_for_podcast(
    schedule_id: int,
    podcast_id: int,
    session: AsyncSession
) -> ScheduledTask:
    """
    Fetch a scheduled task and verify it belongs to the specified podcast.

    Args:
        schedule_id: Schedule ID
        podcast_id: Expected podcast ID
        session: Database session

    Returns:
        ScheduledTask if found and belongs to podcast

    Raises:
        HTTPException: 404 if not found, 403 if belongs to different podcast
    """
    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    schedule = result.scalar_one_or_none()

    if not schedule:
        logger.warning("schedule_not_found", schedule_id=schedule_id, podcast_id=podcast_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Schedule {schedule_id} not found"
        )

    # Verify schedule belongs to this podcast (podcast_id is in payload_template)
    schedule_podcast_id = schedule.payload_template.get("podcast_id")
    if schedule_podcast_id != podcast_id:
        logger.warning(
            "schedule_podcast_mismatch",
            schedule_id=schedule_id,
            expected_podcast_id=podcast_id,
            actual_podcast_id=schedule_podcast_id
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Schedule {schedule_id} does not belong to podcast {podcast_id}"
        )

    return schedule


async def verify_podcast_ownership(
    podcast_id: int,
    user: User,
    session: AsyncSession
) -> Podcast:
    """
    Verify user owns the podcast.

    Args:
        podcast_id: Podcast ID
        user: Current user
        session: Database session

    Returns:
        Podcast if found and user is owner

    Raises:
        HTTPException: 404 if not found, 403 if not owner
    """
    result = await session.execute(
        select(Podcast).where(Podcast.podcast_id == podcast_id)
    )
    podcast = result.scalar_one_or_none()

    if not podcast:
        logger.warning("podcast_not_found", podcast_id=podcast_id, user_id=user.user_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Podcast {podcast_id} not found"
        )

    # Check ownership via UserPodcast table (role = 'owner')
    from app.models.associations import UserPodcast

    ownership_result = await session.execute(
        select(UserPodcast).where(
            UserPodcast.user_id == user.user_id,
            UserPodcast.podcast_id == podcast_id,
            UserPodcast.role == "owner"
        )
    )
    user_podcast = ownership_result.scalar_one_or_none()

    if not user_podcast:
        logger.warning(
            "unauthorized_podcast_access",
            user_id=user.user_id,
            podcast_id=podcast_id
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to manage this podcast"
        )

    logger.info(
        "podcast_ownership_verified",
        podcast_id=podcast_id,
        user_id=user.user_id
    )
    return podcast


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=PodcastScheduleResponse,
    summary="Create podcast episode schedule",
    description="""
    Create recurring episode generation schedule for podcast.

    Users can only schedule episodes for their own podcasts.
    Task type is fixed to 'episode_generation' - users cannot schedule other task types.

    Examples:
    - Daily at 9 AM: "0 9 * * *"
    - Every 6 hours: "0 */6 * * *"
    - Weekly on Monday at 10 AM: "0 10 * * 1"
    """
)
async def create_podcast_schedule(
    podcast_id: int = Path(..., description="Podcast ID"),
    request: PodcastScheduleCreateRequest = ...,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PodcastScheduleResponse:
    """Create episode schedule for podcast."""
    # Verify ownership
    podcast = await verify_podcast_ownership(podcast_id, current_user, session)

    logger.info(
        "api_create_podcast_schedule",
        podcast_id=podcast_id,
        user_id=current_user.user_id,
        cron=request.cron_expression
    )

    # Create schedule (task_type fixed to episode_generation)
    scheduler = TaskScheduler(session)

    try:
        schedule_id = await scheduler.create_scheduled_task(
            task_type="episode_generation",  # ONLY allowed type for users
            payload_template={
                "podcast_id": podcast_id,
                "date": "{date}"  # Dynamic date placeholder
            },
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
            "podcast_schedule_created",
            schedule_id=schedule_id,
            podcast_id=podcast_id,
            user_id=current_user.user_id,
            next_run=schedule.next_run.isoformat() if schedule.next_run else None
        )

        return PodcastScheduleResponse(
            schedule_id=schedule.schedule_id,
            podcast_id=podcast_id,
            task_type=schedule.task_type,
            cron_expression=schedule.cron_expression,
            description=schedule.description,
            is_active=schedule.is_active,
            next_run=schedule.next_run,
            last_run=schedule.last_run,
            run_count=schedule.run_count,
            created_at=schedule.created_at
        )

    except ValueError as e:
        logger.error(
            "invalid_cron_expression",
            podcast_id=podcast_id,
            cron=request.cron_expression,
            error=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get(
    "/",
    response_model=list[PodcastScheduleResponse],
    summary="List podcast schedules",
    description="Get all episode schedules for podcast (active and inactive)."
)
async def list_podcast_schedules(
    podcast_id: int = Path(..., description="Podcast ID"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[PodcastScheduleResponse]:
    """List all schedules for podcast."""
    # Verify ownership
    await verify_podcast_ownership(podcast_id, current_user, session)

    # Query schedules for this podcast
    result = await session.execute(
        select(ScheduledTask)
        .where(
            ScheduledTask.task_type == "episode_generation",
            ScheduledTask.payload_template["podcast_id"].astext == str(podcast_id)
        )
        .order_by(ScheduledTask.created_at.desc())
    )
    schedules = result.scalars().all()

    logger.info(
        "api_list_podcast_schedules",
        podcast_id=podcast_id,
        user_id=current_user.user_id,
        count=len(schedules)
    )

    return [
        PodcastScheduleResponse(
            schedule_id=s.schedule_id,
            podcast_id=podcast_id,
            task_type=s.task_type,
            cron_expression=s.cron_expression,
            description=s.description,
            is_active=s.is_active,
            next_run=s.next_run,
            last_run=s.last_run,
            run_count=s.run_count,
            created_at=s.created_at
        )
        for s in schedules
    ]


@router.get(
    "/{schedule_id}",
    response_model=PodcastScheduleResponse,
    summary="Get podcast schedule details",
    description="Get specific schedule details with ownership verification."
)
async def get_podcast_schedule(
    podcast_id: int = Path(..., description="Podcast ID"),
    schedule_id: int = Path(..., description="Schedule ID"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PodcastScheduleResponse:
    """Get schedule details."""
    # Verify ownership
    await verify_podcast_ownership(podcast_id, current_user, session)

    # Fetch schedule and verify it belongs to this podcast
    schedule = await get_schedule_for_podcast(schedule_id, podcast_id, session)

    return PodcastScheduleResponse(
        schedule_id=schedule.schedule_id,
        podcast_id=podcast_id,
        task_type=schedule.task_type,
        cron_expression=schedule.cron_expression,
        description=schedule.description,
        is_active=schedule.is_active,
        next_run=schedule.next_run,
        last_run=schedule.last_run,
        run_count=schedule.run_count,
        created_at=schedule.created_at
    )


@router.patch(
    "/{schedule_id}",
    response_model=PodcastScheduleResponse,
    summary="Update podcast schedule",
    description="Update cron expression or description for existing schedule."
)
async def update_podcast_schedule(
    podcast_id: int = Path(..., description="Podcast ID"),
    schedule_id: int = Path(..., description="Schedule ID"),
    request: PodcastScheduleUpdateRequest = ...,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PodcastScheduleResponse:
    """Update schedule details."""
    # Verify ownership
    await verify_podcast_ownership(podcast_id, current_user, session)

    # Fetch schedule and verify it belongs to this podcast
    schedule = await get_schedule_for_podcast(schedule_id, podcast_id, session)

    # Update fields
    scheduler = TaskScheduler(session)

    try:
        if request.cron_expression:
            await scheduler.update_cron_expression(schedule_id, request.cron_expression)

        if request.description is not None:
            schedule.description = request.description
            await session.commit()
            await session.refresh(schedule)

        logger.info(
            "podcast_schedule_updated",
            schedule_id=schedule_id,
            podcast_id=podcast_id,
            user_id=current_user.user_id,
            updated_cron=request.cron_expression is not None,
            updated_description=request.description is not None
        )

        return PodcastScheduleResponse(
            schedule_id=schedule.schedule_id,
            podcast_id=podcast_id,
            task_type=schedule.task_type,
            cron_expression=schedule.cron_expression,
            description=schedule.description,
            is_active=schedule.is_active,
            next_run=schedule.next_run,
            last_run=schedule.last_run,
            run_count=schedule.run_count,
            created_at=schedule.created_at
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete(
    "/{schedule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete podcast schedule",
    description="Delete schedule permanently."
)
async def delete_podcast_schedule(
    podcast_id: int = Path(..., description="Podcast ID"),
    schedule_id: int = Path(..., description="Schedule ID"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete schedule."""
    # Verify ownership
    await verify_podcast_ownership(podcast_id, current_user, session)

    # Fetch schedule and verify it belongs to this podcast
    schedule = await get_schedule_for_podcast(schedule_id, podcast_id, session)

    # Delete
    scheduler = TaskScheduler(session)
    await scheduler.delete_scheduled_task(schedule_id)

    logger.info(
        "podcast_schedule_deleted",
        schedule_id=schedule_id,
        podcast_id=podcast_id,
        user_id=current_user.user_id
    )


@router.post(
    "/{schedule_id}/activate",
    response_model=PodcastScheduleResponse,
    summary="Activate schedule",
    description="Resume execution of paused schedule."
)
async def activate_podcast_schedule(
    podcast_id: int = Path(..., description="Podcast ID"),
    schedule_id: int = Path(..., description="Schedule ID"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PodcastScheduleResponse:
    """Activate schedule."""
    # Verify ownership
    await verify_podcast_ownership(podcast_id, current_user, session)

    # Fetch schedule and verify it belongs to this podcast
    schedule = await get_schedule_for_podcast(schedule_id, podcast_id, session)

    # Activate
    scheduler = TaskScheduler(session)
    await scheduler.activate_scheduled_task(schedule_id)
    await session.refresh(schedule)

    logger.info(
        "podcast_schedule_activated",
        schedule_id=schedule_id,
        podcast_id=podcast_id,
        user_id=current_user.user_id,
        next_run=schedule.next_run.isoformat() if schedule.next_run else None
    )

    return PodcastScheduleResponse(
        schedule_id=schedule.schedule_id,
        podcast_id=podcast_id,
        task_type=schedule.task_type,
        cron_expression=schedule.cron_expression,
        description=schedule.description,
        is_active=schedule.is_active,
        next_run=schedule.next_run,
        last_run=schedule.last_run,
        run_count=schedule.run_count,
        created_at=schedule.created_at
    )


@router.post(
    "/{schedule_id}/deactivate",
    response_model=PodcastScheduleResponse,
    summary="Deactivate schedule",
    description="Pause schedule execution without deleting."
)
async def deactivate_podcast_schedule(
    podcast_id: int = Path(..., description="Podcast ID"),
    schedule_id: int = Path(..., description="Schedule ID"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PodcastScheduleResponse:
    """Deactivate schedule."""
    # Verify ownership
    await verify_podcast_ownership(podcast_id, current_user, session)

    # Fetch schedule and verify it belongs to this podcast
    schedule = await get_schedule_for_podcast(schedule_id, podcast_id, session)

    # Deactivate
    scheduler = TaskScheduler(session)
    await scheduler.deactivate_scheduled_task(schedule_id)
    await session.refresh(schedule)

    logger.info(
        "podcast_schedule_deactivated",
        schedule_id=schedule_id,
        podcast_id=podcast_id,
        user_id=current_user.user_id
    )

    return PodcastScheduleResponse(
        schedule_id=schedule.schedule_id,
        podcast_id=podcast_id,
        task_type=schedule.task_type,
        cron_expression=schedule.cron_expression,
        description=schedule.description,
        is_active=schedule.is_active,
        next_run=schedule.next_run,
        last_run=schedule.last_run,
        run_count=schedule.run_count,
        created_at=schedule.created_at
    )
