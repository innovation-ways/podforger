"""
User Podcast Management API endpoints (DD-17 Phase 5).

Authenticated user podcast operations including privacy, collaborators, and statistics.
"""

from datetime import datetime

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.user_podcast import (
    Collaborator,
    CollaboratorAdd,
    CollaboratorUpdate,
    MonthlyStatsResponse,
    PodcastPrivacyUpdate,
    PodcastStats,
    UserDashboard,
    UserPodcastListResponse,
    UserPodcastSummary,
)
from app.services.user_podcast_service import UserPodcastService

logger = structlog.get_logger()

router = APIRouter(prefix="/api/v1/users/me/podcasts", tags=["user-podcasts"])


@router.get(
    "",
    response_model=UserPodcastListResponse,
    summary="List user's podcasts",
    description="Get paginated list of podcasts owned by authenticated user",
)
async def list_user_podcasts(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserPodcastListResponse:
    """List authenticated user's podcasts."""
    service = UserPodcastService(session)

    try:
        result = await service.get_user_podcasts(
            user_id=current_user.user_id, limit=limit, offset=offset
        )
        return UserPodcastListResponse(
            items=[UserPodcastSummary.model_validate(p) for p in result["items"]],
            total=result["total"],
        )
    except Exception as e:
        logger.error("list_user_podcasts_error", user_id=current_user.user_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to list podcasts") from e


@router.get(
    "/{podcast_id}",
    response_model=UserPodcastSummary,
    summary="Get user podcast",
    description="Get single podcast with access check",
)
async def get_user_podcast(
    podcast_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserPodcastSummary:
    """Get single podcast user has access to."""
    service = UserPodcastService(session)

    podcast = await service.get_user_podcast(user_id=current_user.user_id, podcast_id=podcast_id)

    if not podcast:
        raise HTTPException(status_code=404, detail="Podcast not found")

    return UserPodcastSummary.model_validate(podcast)


@router.patch(
    "/{podcast_id}/privacy",
    status_code=410,
    summary="[DEPRECATED] Set podcast privacy",
    description="""
    DEPRECATED: This endpoint is no longer available.

    F101: Podcast visibility is now managed automatically based on episode visibility.
    Use POST /api/v1/episodes/{id}/publish or /unpublish instead.
    """,
    responses={
        410: {
            "description": "Endpoint deprecated",
            "content": {
                "application/json": {
                    "example": {
                        "error": "This endpoint is deprecated",
                        "message": "Podcast visibility is now managed automatically based on episode visibility. Use POST /episodes/{id}/publish or /unpublish instead.",
                        "code": "ENDPOINT_DEPRECATED",
                    }
                }
            },
        }
    },
)
async def set_podcast_privacy(
    podcast_id: int,
    privacy: PodcastPrivacyUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """
    DEPRECATED: Set podcast privacy settings.

    F101: This endpoint has been deprecated. Podcast visibility is now
    automatically managed based on episode visibility.

    Use the following endpoints instead:
    - POST /api/v1/episodes/{id}/publish - Publish an episode (with makePodcastPublic option)
    - POST /api/v1/episodes/{id}/unpublish - Unpublish an episode (auto-manages podcast visibility)
    """
    raise HTTPException(
        status_code=410,
        detail={
            "error": "This endpoint is deprecated",
            "message": "Podcast visibility is now managed automatically based on episode visibility. Use POST /episodes/{id}/publish or /unpublish instead.",
            "code": "ENDPOINT_DEPRECATED",
        },
    )


@router.get(
    "/{podcast_id}/collaborators",
    response_model=list[Collaborator],
    summary="List collaborators",
    description="Get all collaborators for a podcast",
)
async def list_collaborators(
    podcast_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Collaborator]:
    """List podcast collaborators."""
    service = UserPodcastService(session)

    try:
        collaborators = await service.list_collaborators(
            user_id=current_user.user_id, podcast_id=podcast_id
        )
        return [Collaborator.model_validate(c) for c in collaborators]
    except ValueError as e:
        if "access denied" in str(e):
            raise HTTPException(status_code=403, detail=str(e)) from e
        raise


@router.post(
    "/{podcast_id}/collaborators",
    response_model=Collaborator,
    status_code=status.HTTP_201_CREATED,
    summary="Add collaborator",
    description="Add collaborator to podcast (owner only)",
)
async def add_collaborator(
    podcast_id: int,
    collab: CollaboratorAdd,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Collaborator:
    """Add collaborator to podcast."""
    service = UserPodcastService(session)

    try:
        _result = await service.add_collaborator(
            owner_user_id=current_user.user_id,
            podcast_id=podcast_id,
            collaborator_user_id=collab.user_id,
            role=collab.role,
        )
        # Get username for response
        collabs = await service.list_collaborators(current_user.user_id, podcast_id)
        collab_data = next(c for c in collabs if c["user_id"] == collab.user_id)
        return Collaborator.model_validate(collab_data)
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=409, detail="Collaborator already exists for this podcast"
        ) from None
    except ValueError as e:
        if "owner permission" in str(e):
            raise HTTPException(status_code=403, detail=str(e)) from e
        if "Invalid role" in str(e):
            raise HTTPException(status_code=422, detail=str(e)) from e
        raise


@router.patch(
    "/{podcast_id}/collaborators/{collaborator_id}",
    response_model=Collaborator,
    summary="Update collaborator role",
    description="Update collaborator role (owner only)",
)
async def update_collaborator(
    podcast_id: int,
    collaborator_id: int,
    update: CollaboratorUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Collaborator:
    """Update collaborator role."""
    service = UserPodcastService(session)

    try:
        await service.update_collaborator_role(
            owner_user_id=current_user.user_id,
            podcast_id=podcast_id,
            collaborator_user_id=collaborator_id,
            new_role=update.role,
        )
        collabs = await service.list_collaborators(current_user.user_id, podcast_id)
        collab_data = next(c for c in collabs if c["user_id"] == collaborator_id)
        return Collaborator.model_validate(collab_data)
    except ValueError as e:
        if "owner permission" in str(e):
            raise HTTPException(status_code=403, detail=str(e)) from e
        raise


@router.delete(
    "/{podcast_id}/collaborators/{collaborator_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove collaborator",
    description="Remove collaborator from podcast (owner only)",
)
async def remove_collaborator(
    podcast_id: int,
    collaborator_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Remove collaborator from podcast."""
    service = UserPodcastService(session)

    try:
        success = await service.remove_collaborator(
            owner_user_id=current_user.user_id,
            podcast_id=podcast_id,
            collaborator_user_id=collaborator_id,
        )
        if not success:
            raise HTTPException(status_code=404, detail="Collaborator not found")
    except ValueError as e:
        if "owner permission" in str(e):
            raise HTTPException(status_code=403, detail=str(e)) from e
        raise


@router.get(
    "/{podcast_id}/stats",
    response_model=PodcastStats,
    summary="Get podcast stats",
    description="Get statistics for a podcast",
)
async def get_podcast_stats(
    podcast_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PodcastStats:
    """Get podcast statistics."""
    service = UserPodcastService(session)

    try:
        stats = await service.get_podcast_stats(user_id=current_user.user_id, podcast_id=podcast_id)
        return PodcastStats.model_validate(stats)
    except ValueError as e:
        if "access denied" in str(e):
            raise HTTPException(status_code=403, detail=str(e)) from e
        raise


# Dashboard endpoint at different path
dashboard_router = APIRouter(prefix="/api/v1/users/me", tags=["user-dashboard"])


@dashboard_router.get(
    "/dashboard",
    response_model=UserDashboard,
    summary="Get user dashboard",
    description="Get summary statistics for user",
)
async def get_user_dashboard(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserDashboard:
    """Get user dashboard summary."""
    service = UserPodcastService(session)

    dashboard = await service.get_user_dashboard(user_id=current_user.user_id)
    return UserDashboard.model_validate(dashboard)


@dashboard_router.get(
    "/monthly-stats",
    response_model=MonthlyStatsResponse,
    summary="Get monthly statistics",
    description="Get current month's episode statistics for dashboard sidebar",
)
async def get_monthly_stats(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MonthlyStatsResponse:
    """
    Get monthly statistics for the authenticated user.

    Returns completed episodes count, total audio minutes, and active podcasts
    for the current calendar month (UTC). Used by the sidebar "This Month" component.

    - **episodesCount**: Number of completed episodes this month
    - **totalMinutes**: Total audio duration in minutes
    - **activePodcasts**: Podcasts with at least one completed episode this month
    - **periodStart**: First day of current month (UTC)
    - **periodEnd**: Current timestamp (UTC)
    """
    service = UserPodcastService(session)
    stats = await service.get_monthly_stats(user_id=current_user.user_id)
    return MonthlyStatsResponse.model_validate(stats)


# ============================================================================
# Centralized Schedule Endpoint (DD-F060)
# ============================================================================


class UserScheduleWithPodcast(BaseModel):
    """Schedule with associated podcast info for centralized dashboard (DD-F060)."""

    # Schedule fields
    schedule_id: int = Field(..., description="Schedule ID")
    task_type: str = Field(..., description="Task type")
    cron_expression: str = Field(..., description="Cron expression")
    description: str | None = Field(None, description="Schedule description")
    is_active: bool = Field(..., description="Whether schedule is active")
    next_run: datetime | None = Field(None, description="Next scheduled run")
    last_run: datetime | None = Field(None, description="Last run time")
    run_count: int = Field(0, description="Total run count")
    created_at: datetime | None = Field(None, description="Schedule creation time")

    # DD-F060 enhanced fields
    pause_reason: str | None = Field(None, description="Pause reason if paused")
    last_error_message: str | None = Field(None, description="Last error message")
    consecutive_failures: int = Field(0, description="Consecutive failure count")
    user_timezone: str | None = Field(None, description="User timezone")

    # Associated podcast info
    podcast_id: int = Field(..., description="Podcast ID")
    podcast_title: str = Field(..., description="Podcast title")
    podcast_cover_url: str | None = Field(None, description="Podcast cover image URL")

    model_config = {"from_attributes": True}


class UserSchedulesListResponse(BaseModel):
    """Response for user schedules list (DD-F060)."""

    schedules: list[UserScheduleWithPodcast] = Field(..., description="List of schedules")
    total: int = Field(..., description="Total count of schedules")


@dashboard_router.get(
    "/schedules",
    response_model=UserSchedulesListResponse,
    summary="Get all user schedules (DD-F060)",
    description="""
    Get all schedules across all user's podcasts in a single API call.

    This eliminates N+1 query pattern where frontend would need to:
    1. Fetch all podcasts
    2. For each podcast, fetch schedules

    Instead, this returns all schedules with their associated podcast info
    in one efficient query.
    """,
)
async def get_user_schedules(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserSchedulesListResponse:
    """Get all schedules for user's podcasts in a single query."""
    from app.models.user_podcast import UserPodcast
    from sqlalchemy import select

    from app.models.podcast import Podcast
    from app.models.scheduled_task import ScheduledTask

    try:
        # Get all podcast IDs owned by user
        podcast_ids_result = await session.execute(
            select(UserPodcast.podcast_id).where(UserPodcast.user_id == current_user.user_id)
        )
        podcast_ids = [row[0] for row in podcast_ids_result.fetchall()]

        if not podcast_ids:
            return UserSchedulesListResponse(schedules=[], total=0)

        # Fetch all schedules for user's podcasts with podcast info
        # Note: cover_image is binary, we select podcast_id to generate URL dynamically
        # Exclude deleted/archived podcasts and inactive podcasts
        schedules_result = await session.execute(
            select(ScheduledTask, Podcast.title, Podcast.podcast_id, Podcast.cover_image)
            .join(
                Podcast,
                ScheduledTask.payload_template["podcast_id"].astext.cast(
                    type_=Podcast.podcast_id.type
                )
                == Podcast.podcast_id,
            )
            .where(
                ScheduledTask.payload_template["podcast_id"]
                .astext.cast(type_=Podcast.podcast_id.type)
                .in_(podcast_ids),
                Podcast.status.notin_(["deleted", "archived"]),
                Podcast.is_active == True,  # noqa: E712 - Only show schedules for active podcasts
            )
            .order_by(ScheduledTask.created_date.desc())
        )

        schedules = []
        for row in schedules_result.fetchall():
            schedule = row[0]
            podcast_title = row[1]
            podcast_id = row[2]
            cover_image = row[3]
            # Generate cover URL dynamically - cover_image is binary, URL is dynamic endpoint
            podcast_cover_url = f"/api/v1/podcasts/{podcast_id}/cover" if cover_image else None

            schedules.append(
                UserScheduleWithPodcast(
                    schedule_id=schedule.schedule_id,
                    task_type=schedule.task_type,
                    cron_expression=schedule.cron_expression,
                    description=schedule.description,
                    is_active=schedule.is_active,
                    next_run=schedule.next_run,
                    last_run=schedule.last_run,
                    run_count=schedule.run_count,
                    created_at=schedule.created_date,
                    pause_reason=schedule.pause_reason,
                    last_error_message=schedule.last_error_message,
                    consecutive_failures=schedule.consecutive_failures,
                    user_timezone=schedule.user_timezone,
                    podcast_id=podcast_id,
                    podcast_title=podcast_title,
                    podcast_cover_url=podcast_cover_url,
                )
            )

        logger.info(
            "user_schedules_fetched", user_id=current_user.user_id, schedule_count=len(schedules)
        )

        return UserSchedulesListResponse(schedules=schedules, total=len(schedules))

    except Exception as e:
        logger.error("get_user_schedules_error", user_id=current_user.user_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch user schedules",
        ) from None
