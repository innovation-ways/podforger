"""
Schedule Run History API endpoints (DD-F060).

Authenticated endpoints for viewing schedule execution history and statistics.
"""

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.notification import (
    PodcastStatsResponse,
    ScheduleRunHistoryListResponse,
    ScheduleRunHistoryRead,
    ScheduleStatsResponse,
)
from app.services.schedule_run_history_service import ScheduleRunHistoryService

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/schedule-history", tags=["schedule-history"])


@router.get(
    "/recent",
    response_model=ScheduleRunHistoryListResponse,
    summary="Get recent schedule runs",
    description="Get recent schedule runs for all podcasts owned by authenticated user",
)
async def get_recent_runs(
    limit: int = Query(20, ge=1, le=100, description="Maximum records to return"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScheduleRunHistoryListResponse:
    """Get recent schedule runs for user's podcasts."""
    service = ScheduleRunHistoryService(session)

    try:
        runs = await service.get_recent_runs(
            user_id=current_user.user_id,
            limit=limit
        )

        return ScheduleRunHistoryListResponse(
            runs=[ScheduleRunHistoryRead.model_validate(r) for r in runs],
            total=len(runs),
            offset=0,
            limit=limit
        )

    except Exception as e:
        logger.error("get_recent_runs_error", user_id=current_user.user_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve schedule history") from None


@router.get(
    "/schedule/{schedule_id}",
    response_model=ScheduleRunHistoryListResponse,
    summary="Get history for schedule",
    description="Get execution history for a specific schedule",
)
async def get_schedule_history(
    schedule_id: int,
    limit: int = Query(50, ge=1, le=100, description="Maximum records to return"),
    offset: int = Query(0, ge=0, description="Records to skip"),
    status: str = Query(None, description="Filter by status"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScheduleRunHistoryListResponse:
    """Get execution history for a schedule."""
    service = ScheduleRunHistoryService(session)

    try:
        runs = await service.get_history_by_schedule(
            schedule_id=schedule_id,
            limit=limit,
            offset=offset,
            status_filter=status
        )

        # Get total for pagination (efficient COUNT query)
        total = await service.count_history_by_schedule(
            schedule_id=schedule_id,
            status_filter=status
        )

        return ScheduleRunHistoryListResponse(
            runs=[ScheduleRunHistoryRead.model_validate(r) for r in runs],
            total=total,
            offset=offset,
            limit=limit
        )

    except Exception as e:
        logger.error(
            "get_schedule_history_error",
            user_id=current_user.user_id,
            schedule_id=schedule_id,
            error=str(e)
        )
        raise HTTPException(status_code=500, detail="Failed to retrieve schedule history") from None


@router.get(
    "/podcast/{podcast_id}",
    response_model=ScheduleRunHistoryListResponse,
    summary="Get history for podcast",
    description="Get execution history for all schedules of a podcast",
)
async def get_podcast_history(
    podcast_id: int,
    limit: int = Query(50, ge=1, le=100, description="Maximum records to return"),
    offset: int = Query(0, ge=0, description="Records to skip"),
    days: int = Query(30, ge=1, le=90, description="Days to look back"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScheduleRunHistoryListResponse:
    """Get execution history for a podcast."""
    service = ScheduleRunHistoryService(session)

    try:
        runs = await service.get_history_by_podcast(
            podcast_id=podcast_id,
            limit=limit,
            offset=offset,
            days=days
        )

        # Get total for pagination (efficient COUNT query)
        total = await service.count_history_by_podcast(
            podcast_id=podcast_id,
            days=days
        )

        return ScheduleRunHistoryListResponse(
            runs=[ScheduleRunHistoryRead.model_validate(r) for r in runs],
            total=total,
            offset=offset,
            limit=limit
        )

    except Exception as e:
        logger.error(
            "get_podcast_history_error",
            user_id=current_user.user_id,
            podcast_id=podcast_id,
            error=str(e)
        )
        raise HTTPException(status_code=500, detail="Failed to retrieve podcast history") from None


@router.get(
    "/run/{run_id}",
    response_model=ScheduleRunHistoryRead,
    summary="Get run details",
    description="Get details of a specific schedule run",
)
async def get_run_details(
    run_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScheduleRunHistoryRead:
    """Get details of a specific run."""
    service = ScheduleRunHistoryService(session)

    run = await service.get_run_by_id(run_id=run_id)

    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    return ScheduleRunHistoryRead.model_validate(run)


@router.get(
    "/stats/schedule/{schedule_id}",
    response_model=ScheduleStatsResponse,
    summary="Get schedule statistics",
    description="Get execution statistics for a specific schedule",
)
async def get_schedule_stats(
    schedule_id: int,
    days: int = Query(30, ge=1, le=90, description="Days to analyze"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScheduleStatsResponse:
    """Get schedule statistics."""
    service = ScheduleRunHistoryService(session)

    try:
        stats = await service.get_schedule_stats(
            schedule_id=schedule_id,
            days=days
        )

        return ScheduleStatsResponse.model_validate(stats)

    except Exception as e:
        logger.error(
            "get_schedule_stats_error",
            user_id=current_user.user_id,
            schedule_id=schedule_id,
            error=str(e)
        )
        raise HTTPException(status_code=500, detail="Failed to retrieve schedule statistics") from None


@router.get(
    "/stats/podcast/{podcast_id}",
    response_model=PodcastStatsResponse,
    summary="Get podcast statistics",
    description="Get schedule execution statistics for a podcast",
)
async def get_podcast_stats(
    podcast_id: int,
    days: int = Query(30, ge=1, le=90, description="Days to analyze"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PodcastStatsResponse:
    """Get podcast schedule statistics."""
    service = ScheduleRunHistoryService(session)

    try:
        stats = await service.get_podcast_stats(
            podcast_id=podcast_id,
            days=days
        )

        return PodcastStatsResponse.model_validate(stats)

    except Exception as e:
        logger.error(
            "get_podcast_stats_error",
            user_id=current_user.user_id,
            podcast_id=podcast_id,
            error=str(e)
        )
        raise HTTPException(status_code=500, detail="Failed to retrieve podcast statistics") from None
