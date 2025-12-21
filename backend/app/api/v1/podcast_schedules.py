"""
Podcast Scheduling API endpoints (DD-15 Phase 2).

User-level podcast scheduling - users can create recurring episode generation
schedules for their own podcasts only.

F096: Enhanced with timezone conversion and RTF offset calculation.
"""

from datetime import UTC

import structlog
from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.podcast import Podcast
from app.models.scheduled_task import ScheduledTask
from app.models.user import User
from app.schemas.scheduled_task import (
    PodcastScheduleCreateRequest,
    PodcastScheduleResponse,
    PodcastScheduleUpdateRequest,
)
from app.services.schedule_utils import (
    apply_rtf_offset,
    build_cron_expression,
    convert_local_hour_to_utc,
    get_rtf_value,
    get_user_timezone,
    parse_cron_expression,
)
from app.services.task_scheduler import TaskScheduler

logger = structlog.get_logger()

router = APIRouter(
    prefix="/api/v1/podcasts",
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
        HTTPException: 404 if not found/deleted, 403 if not owner
    """
    result = await session.execute(
        select(Podcast).where(
            Podcast.podcast_id == podcast_id,
            Podcast.status != 'deleted'
        )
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
    "/{podcast_id}/schedules",
    status_code=status.HTTP_201_CREATED,
    response_model=PodcastScheduleResponse,
    summary="Create podcast episode schedule",
    description="""
    Create recurring episode generation schedule for podcast.

    Users can only schedule episodes for their own podcasts.
    Task type is fixed to 'scheduled_episode_creation' which handles the full
    episode creation workflow (creates episode, then generates content).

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
    # Verify ownership and get podcast for duration calculation
    podcast = await verify_podcast_ownership(podcast_id, current_user, session)

    logger.info(
        "api_create_podcast_schedule",
        podcast_id=podcast_id,
        user_id=current_user.user_id,
        cron=request.cron_expression,
    )

    # F096: Get user timezone from preferences
    user_timezone = await get_user_timezone(session, current_user.user_id)

    # F096: Parse cron to extract hour/minute and schedule type
    try:
        parsed = parse_cron_expression(request.cron_expression)
    except ValueError as e:
        logger.error(
            "f096_invalid_cron",
            cron=request.cron_expression,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from None

    # F096: Get podcast duration for RTF calculation
    target_duration = podcast.get_calculated_duration_minutes()

    # F096: Apply RTF offset (same logic as EpisodeSchedulingService)
    rtf = await get_rtf_value(session)
    offset_minutes = int(target_duration * rtf)
    adjusted_hour, adjusted_minute = apply_rtf_offset(
        parsed.hour, parsed.minute, offset_minutes
    )

    logger.debug(
        "f096_rtf_offset_applied",
        original_hour=parsed.hour,
        original_minute=parsed.minute,
        target_duration=target_duration,
        rtf=rtf,
        offset_minutes=offset_minutes,
        adjusted_hour=adjusted_hour,
        adjusted_minute=adjusted_minute,
    )

    # F096: Convert adjusted local time to UTC
    utc_hour, utc_minute = convert_local_hour_to_utc(
        adjusted_hour, adjusted_minute, user_timezone
    )

    logger.debug(
        "f096_timezone_conversion",
        user_timezone=user_timezone,
        local_hour=adjusted_hour,
        local_minute=adjusted_minute,
        utc_hour=utc_hour,
        utc_minute=utc_minute,
    )

    # F096: Build new cron expression in UTC
    utc_cron = build_cron_expression(
        utc_minute, utc_hour, parsed.day_of_week, parsed.day_of_month
    )

    logger.info(
        "f096_cron_transformed",
        podcast_id=podcast_id,
        original_cron=request.cron_expression,
        utc_cron=utc_cron,
        user_timezone=user_timezone,
        rtf_offset_minutes=offset_minutes,
    )

    # Create schedule (task_type fixed to scheduled_episode_creation)
    scheduler = TaskScheduler(session)

    try:
        schedule_id = await scheduler.create_scheduled_task(
            task_type="scheduled_episode_creation",  # Full episode creation workflow
            payload_template={
                "podcast_id": podcast_id,
                "schedule_id": "{schedule_id}",  # Placeholder for tracking
            },
            cron_expression=utc_cron,  # F096: Now in UTC with RTF offset
            description=request.description,
            is_active=request.is_active,
            user_timezone=user_timezone,  # F096: Store for display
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
            created_at=schedule.created_date,
            # DD-F060: Enhanced fields
            pause_reason=schedule.pause_reason,
            last_error_message=schedule.last_error_message,
            consecutive_failures=schedule.consecutive_failures,
            user_timezone=schedule.user_timezone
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
        ) from None


@router.get(
    "/{podcast_id}/schedules",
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

    # Query schedules for this podcast (supports both old and new task types)
    result = await session.execute(
        select(ScheduledTask)
        .where(
            ScheduledTask.task_type.in_(["episode_generation", "scheduled_episode_creation"]),
            ScheduledTask.payload_template["podcast_id"].astext == str(podcast_id)
        )
        .order_by(ScheduledTask.created_date.desc())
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
            created_at=s.created_date,
            # DD-F060: Enhanced fields
            pause_reason=s.pause_reason,
            last_error_message=s.last_error_message,
            consecutive_failures=s.consecutive_failures,
            user_timezone=s.user_timezone
        )
        for s in schedules
    ]


@router.get(
    "/{podcast_id}/schedules/{schedule_id}",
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
        created_at=schedule.created_date,
        # DD-F060: Enhanced fields
        pause_reason=schedule.pause_reason,
        last_error_message=schedule.last_error_message,
        consecutive_failures=schedule.consecutive_failures,
        user_timezone=schedule.user_timezone
    )


@router.patch(
    "/{podcast_id}/schedules/{schedule_id}",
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
            # Refresh to get updated cron_expression and next_run
            await session.refresh(schedule)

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
            created_at=schedule.created_date,
            # DD-F060: Enhanced fields
            pause_reason=schedule.pause_reason,
            last_error_message=schedule.last_error_message,
            consecutive_failures=schedule.consecutive_failures,
            user_timezone=schedule.user_timezone
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        ) from None


@router.delete(
    "/{podcast_id}/schedules/{schedule_id}",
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

    # Fetch schedule and verify it belongs to this podcast (validates ownership)
    await get_schedule_for_podcast(schedule_id, podcast_id, session)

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
    "/{podcast_id}/schedules/{schedule_id}/activate",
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
        created_at=schedule.created_date,
        # DD-F060: Enhanced fields
        pause_reason=schedule.pause_reason,
        last_error_message=schedule.last_error_message,
        consecutive_failures=schedule.consecutive_failures,
        user_timezone=schedule.user_timezone
    )


@router.post(
    "/{podcast_id}/schedules/{schedule_id}/resume",
    response_model=PodcastScheduleResponse,
    summary="Resume paused schedule (DD-F060)",
    description="""
    Resume a paused schedule with full reset of failure state.

    Unlike activate, this endpoint:
    - Clears pause_reason (manual, failure, quota_exhausted)
    - Clears last_error_message
    - Resets consecutive_failures to 0

    Use this when resuming a schedule that was auto-paused due to failures
    or quota exhaustion, providing a clean slate for new executions.
    """
)
async def resume_podcast_schedule(
    podcast_id: int = Path(..., description="Podcast ID"),
    schedule_id: int = Path(..., description="Schedule ID"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PodcastScheduleResponse:
    """Resume paused schedule with full state reset."""
    # Verify ownership
    await verify_podcast_ownership(podcast_id, current_user, session)

    # Fetch schedule and verify it belongs to this podcast
    schedule = await get_schedule_for_podcast(schedule_id, podcast_id, session)

    # Resume with full reset
    scheduler = TaskScheduler(session)
    await scheduler.resume_scheduled_task(schedule_id)
    await session.refresh(schedule)

    logger.info(
        "podcast_schedule_resumed",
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
        created_at=schedule.created_date,
        # DD-F060: Enhanced fields (all cleared by resume)
        pause_reason=schedule.pause_reason,
        last_error_message=schedule.last_error_message,
        consecutive_failures=schedule.consecutive_failures,
        user_timezone=schedule.user_timezone
    )


@router.post(
    "/{podcast_id}/schedules/{schedule_id}/trigger",
    response_model=dict,
    summary="Trigger schedule immediately",
    description="""
    Manually trigger the schedule to run immediately (Generate Now).

    This queues a new episode generation task for the podcast.
    Rate limited to 1 trigger per minute per schedule.
    """
)
async def trigger_podcast_schedule(
    podcast_id: int = Path(..., description="Podcast ID"),
    schedule_id: int = Path(..., description="Schedule ID"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Manually trigger the schedule to run immediately."""
    # Verify ownership
    await verify_podcast_ownership(podcast_id, current_user, session)

    # Fetch schedule and verify it belongs to this podcast
    schedule = await get_schedule_for_podcast(schedule_id, podcast_id, session)

    # Check rate limit: last_run should be more than 1 minute ago
    from datetime import datetime, timedelta

    if schedule.last_run:
        time_since_last_run = datetime.now(UTC) - schedule.last_run
        if time_since_last_run < timedelta(minutes=1):
            logger.warning(
                "schedule_trigger_rate_limited",
                schedule_id=schedule_id,
                podcast_id=podcast_id,
                user_id=current_user.user_id,
                last_run=schedule.last_run.isoformat()
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Please wait at least 1 minute between manual triggers"
            )

    # Trigger the task
    try:
        from app.services.task_queue_service import TaskQueueService

        task_queue = TaskQueueService(session)

        # Use the scheduled_episode_creation task type for consistency
        task_id = await task_queue.enqueue(
            task_type="scheduled_episode_creation",
            payload={
                "podcast_id": podcast_id,
                "trigger": "manual",
                "schedule_id": schedule_id
            },
            priority=5  # Higher priority for manual triggers
        )

        # Update last_run to enforce rate limiting
        schedule.last_run = datetime.now(UTC)
        await session.commit()

        logger.info(
            "schedule_manually_triggered",
            schedule_id=schedule_id,
            podcast_id=podcast_id,
            user_id=current_user.user_id,
            task_id=task_id
        )

        return {
            "success": True,
            "message": "Episode generation triggered successfully",
            "task_id": task_id
        }

    except Exception as e:
        logger.error(
            "schedule_trigger_failed",
            schedule_id=schedule_id,
            podcast_id=podcast_id,
            user_id=current_user.user_id,
            error=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to trigger episode generation: {str(e)}"
        ) from None


@router.post(
    "/{podcast_id}/schedules/{schedule_id}/deactivate",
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
        created_at=schedule.created_date,
        # DD-F060: Enhanced fields
        pause_reason=schedule.pause_reason,
        last_error_message=schedule.last_error_message,
        consecutive_failures=schedule.consecutive_failures,
        user_timezone=schedule.user_timezone
    )
