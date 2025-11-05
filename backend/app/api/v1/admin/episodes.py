"""
Admin API endpoints for Episode viewing (read-only).
React-Admin List/Show interface for episodes.
"""

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.models.user import User
from app.models.episode import Episode
from app.auth.permissions import require_admin
from app.schemas.episode import EpisodeResponse

logger = structlog.get_logger()

router = APIRouter(
    prefix="/api/v1/admin/episodes",
    tags=["admin-episodes"],
    dependencies=[Depends(require_admin)]
)


@router.get("", response_model=dict)
@router.get("/", response_model=dict)
async def list_episodes(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    sort_field: str = Query("created_date"),
    sort_order: str = Query("DESC"),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """List all episodes (read-only)."""

    query = select(Episode)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0

    # Apply sorting
    sort_column = getattr(Episode, sort_field, Episode.created_date)
    if sort_order.upper() == "DESC":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    # Apply pagination
    offset = (page - 1) * limit
    query = query.offset(offset).limit(limit)

    result = await session.execute(query)
    episodes = result.scalars().all()

    return {
        "items": [EpisodeResponse.model_validate(episode) for episode in episodes],
        "total": total,
    }


@router.get("/{episode_id}", response_model=EpisodeResponse)
async def get_episode(
    episode_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Get single episode (read-only)."""
    result = await session.execute(
        select(Episode).where(Episode.episode_id == episode_id)
    )
    episode = result.scalar_one_or_none()

    if not episode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Episode {episode_id} not found"
        )

    return EpisodeResponse.model_validate(episode)
