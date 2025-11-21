"""
Public Podcast Discovery API endpoints (DD-17 Phase 3).

Provides REST API for publicly accessible podcast browsing and search.
NO AUTHENTICATION REQUIRED - all endpoints are public.
"""

import structlog
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.public_podcast import (
    PublicPodcastDetail,
    PublicPodcastListResponse,
    PublicPodcastSearchParams,
    PublicPodcastSummary,
)
from app.services.public_podcast_service import PublicPodcastService

logger = structlog.get_logger()

router = APIRouter(prefix="/api/v1/podcasts/public", tags=["public"])


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=PublicPodcastListResponse,
    summary="List public podcasts",
    description="""
    Get paginated list of public podcasts with optional search and filtering.

    **No authentication required** - this endpoint is publicly accessible.

    **Features**:
    - Search by title/description keywords
    - Filter by language (ISO 639-1 codes: en, es, fr, etc.)
    - Filter by topic keywords
    - Sort by created_at, title, or episode_count
    - Pagination with limit/offset

    **Returns**:
    - List of public podcast summaries
    - Total count matching filters
    - Pagination metadata
    """,
    response_description="Paginated list of public podcasts",
)
async def list_public_podcasts(
    search: str | None = Query(None, max_length=200, description="Search term for title/description"),
    language: str | None = Query(None, pattern="^[a-z]{2}$", description="ISO 639-1 language code filter"),
    topic: str | None = Query(None, max_length=100, description="Topic keyword filter"),
    order_by: Literal["created_at", "title", "episode_count"] = Query("created_at", description="Sort field: created_at, title, episode_count"),
    order_direction: Literal["asc", "desc"] = Query("desc", description="Sort direction: asc or desc"),
    limit: int = Query(20, ge=1, le=100, description="Page size (1-100)"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    session: AsyncSession = Depends(get_db),
) -> PublicPodcastListResponse:
    """List public podcasts with search and filtering."""
    logger.info(
        "api_list_public_podcasts",
        search=search,
        language=language,
        topic=topic,
        order_by=order_by,
        limit=limit,
        offset=offset,
    )

    service = PublicPodcastService(session)

    try:
        result = await service.get_public_podcasts(
            limit=limit,
            offset=offset,
            search=search,
            language=language,
            topic=topic,
            order_by=order_by,
            order_direction=order_direction,
        )

        return PublicPodcastListResponse(
            items=[PublicPodcastSummary.model_validate(p) for p in result["podcasts"]],
            total=result["total"],
            limit=limit,
            offset=offset,
        )

    except Exception as e:
        logger.error(
            "api_list_public_podcasts_error",
            error=str(e),
            search=search,
            language=language,
            topic=topic,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve public podcasts",
        )


@router.get(
    "/{podcast_id}",
    status_code=status.HTTP_200_OK,
    response_model=PublicPodcastDetail,
    summary="Get public podcast details",
    description="""
    Get detailed information about a single public podcast by ID.

    **No authentication required** - this endpoint is publicly accessible.

    **Returns**:
    - Full podcast details including episode count and last episode date
    - Owner username
    - Topic keywords and focus
    - All podcast configuration details

    **Errors**:
    - 404 if podcast not found or not public
    """,
    response_description="Public podcast details",
)
async def get_public_podcast(
    podcast_id: int,
    session: AsyncSession = Depends(get_db),
) -> PublicPodcastDetail:
    """Get single public podcast by ID."""
    logger.info("api_get_public_podcast", podcast_id=podcast_id)

    service = PublicPodcastService(session)

    try:
        podcast = await service.get_public_podcast_by_id(podcast_id)

        if not podcast:
            logger.warning("api_public_podcast_not_found", podcast_id=podcast_id)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Public podcast {podcast_id} not found",
            )

        return PublicPodcastDetail.model_validate(podcast)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "api_get_public_podcast_error",
            podcast_id=podcast_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve public podcast",
        )
