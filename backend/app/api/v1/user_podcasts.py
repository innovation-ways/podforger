"""
User Podcast Management API endpoints (DD-17 Phase 5).

Authenticated user podcast operations including privacy, collaborators, and statistics.
"""

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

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
        raise HTTPException(status_code=500, detail="Failed to list podcasts")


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

    podcast = await service.get_user_podcast(
        user_id=current_user.user_id, podcast_id=podcast_id
    )

    if not podcast:
        raise HTTPException(status_code=404, detail="Podcast not found")

    return UserPodcastSummary.model_validate(podcast)


@router.patch(
    "/{podcast_id}/privacy",
    response_model=dict,
    summary="Set podcast privacy",
    description="Make podcast public or private (owner only)",
)
async def set_podcast_privacy(
    podcast_id: int,
    privacy: PodcastPrivacyUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Set podcast privacy settings."""
    service = UserPodcastService(session)

    try:
        result = await service.set_podcast_privacy(
            user_id=current_user.user_id,
            podcast_id=podcast_id,
            is_public=privacy.is_public,
        )
        return result
    except ValueError as e:
        if "owner permission" in str(e):
            raise HTTPException(status_code=403, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))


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
            raise HTTPException(status_code=403, detail=str(e))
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
        result = await service.add_collaborator(
            owner_user_id=current_user.user_id,
            podcast_id=podcast_id,
            collaborator_user_id=collab.user_id,
            role=collab.role,
        )
        # Get username for response
        collabs = await service.list_collaborators(current_user.user_id, podcast_id)
        collab_data = next(c for c in collabs if c["user_id"] == collab.user_id)
        return Collaborator.model_validate(collab_data)
    except IntegrityError as e:
        await session.rollback()
        raise HTTPException(
            status_code=409,
            detail="Collaborator already exists for this podcast"
        )
    except ValueError as e:
        if "owner permission" in str(e):
            raise HTTPException(status_code=403, detail=str(e))
        if "Invalid role" in str(e):
            raise HTTPException(status_code=422, detail=str(e))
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
            raise HTTPException(status_code=403, detail=str(e))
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
):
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
            raise HTTPException(status_code=403, detail=str(e))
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
        stats = await service.get_podcast_stats(
            user_id=current_user.user_id, podcast_id=podcast_id
        )
        return PodcastStats.model_validate(stats)
    except ValueError as e:
        if "access denied" in str(e):
            raise HTTPException(status_code=403, detail=str(e))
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
