"""
Admin API endpoints for Podcast viewing (read-only).
React-Admin List/Show interface for podcasts.
"""

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.models.user import User
from app.models.podcast import Podcast
from app.auth.permissions import require_admin
from app.schemas.podcast import PodcastResponse

logger = structlog.get_logger()

router = APIRouter(
    prefix="/api/v1/admin/podcasts",
    tags=["admin-podcasts"],
    dependencies=[Depends(require_admin)]
)


@router.get("", response_model=dict)
@router.get("/", response_model=dict)
async def list_podcasts(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    sort_field: str = Query("created_date"),
    sort_order: str = Query("DESC"),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """List all podcasts (read-only)."""

    query = select(Podcast)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0

    # Apply sorting
    sort_column = getattr(Podcast, sort_field, Podcast.created_date)
    if sort_order.upper() == "DESC":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    # Apply pagination
    offset = (page - 1) * limit
    query = query.offset(offset).limit(limit)

    result = await session.execute(query)
    podcasts = result.scalars().all()

    return {
        "items": [PodcastResponse.model_validate(podcast) for podcast in podcasts],
        "total": total,
    }


@router.get("/{podcast_id}", response_model=PodcastResponse)
async def get_podcast(
    podcast_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Get single podcast (read-only)."""
    result = await session.execute(
        select(Podcast).where(Podcast.podcast_id == podcast_id)
    )
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Podcast {podcast_id} not found"
        )

    return PodcastResponse.model_validate(podcast)
