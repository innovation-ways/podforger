"""
Public Podcast Discovery API endpoints (DD-17 Phase 3, F083 Episodes).

Provides REST API for publicly accessible podcast browsing and search.
- Podcast list/detail: OPTIONAL AUTHENTICATION - excludes own podcasts when authenticated
- Episode endpoints: AUTHENTICATION REQUIRED - for logged-in users only

Rate limiting applied per SECURITY_AUDIT_REPORT.md Section 2.3:
- 60 requests/minute for public endpoints
"""

from typing import Literal

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_optional_current_user
from app.core.config import settings
from app.core.database import get_db
from app.middleware.rate_limiting import limiter
from app.models.user import User
from app.schemas.public_podcast import (
    LandingPagePodcast,
    LandingPageResponse,
    PublicEpisodeDetailResponse,
    PublicEpisodeListItem,
    PublicEpisodeListResponse,
    PublicPodcastDetail,
    PublicPodcastListResponse,
    PublicPodcastSummary,
    PublicSegmentResponse,
    PublicTopicResponse,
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
@limiter.limit(settings.RATE_LIMIT_PUBLIC)
async def list_public_podcasts(
    request: Request,
    response: Response,
    search: str | None = Query(
        None, max_length=200, description="Search term for title/description"
    ),
    language: str | None = Query(
        None, pattern="^[a-z]{2}$", description="ISO 639-1 language code filter"
    ),
    topic: str | None = Query(None, max_length=100, description="Topic keyword filter"),
    order_by: Literal["created_at", "title", "episode_count"] = Query(
        "created_at", description="Sort field: created_at, title, episode_count"
    ),
    order_direction: Literal["asc", "desc"] = Query(
        "desc", description="Sort direction: asc or desc"
    ),
    limit: int = Query(20, ge=1, le=100, description="Page size (1-100)"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    exclude_own: bool = Query(
        True, alias="excludeOwn", description="Exclude user's own podcasts when authenticated"
    ),
    session: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
) -> PublicPodcastListResponse:
    """List public podcasts with search and filtering."""
    # Determine if we should exclude the user's own podcasts
    exclude_user_id = None
    if current_user is not None and exclude_own:
        exclude_user_id = current_user.id

    logger.info(
        "api_list_public_podcasts",
        search=search,
        language=language,
        topic=topic,
        order_by=order_by,
        limit=limit,
        offset=offset,
        exclude_user_id=exclude_user_id,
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
            exclude_user_id=exclude_user_id,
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
        ) from e


# =============================================================================
# F091: Landing Page Podcasts
# IMPORTANT: This route MUST be defined BEFORE /{podcast_id} routes to avoid
# FastAPI matching "landing-page" as a podcast_id parameter.
# =============================================================================


@router.get(
    "/landing-page",
    status_code=status.HTTP_200_OK,
    response_model=LandingPageResponse,
    summary="Get landing page featured podcasts",
    description="""
    Get podcasts featured on the landing page with their latest episodes.

    **No authentication required** - this endpoint is publicly accessible.

    **Filters**:
    - Only podcasts where landing_page_eligible=TRUE
    - Only public podcasts (is_public=TRUE)
    - Only active podcasts (status='active')

    **Returns**:
    - List of featured podcasts with subscriber/play counts
    - Latest completed episode for each podcast (if any)
    - Maximum 10 podcasts, ordered by most recently updated

    **Business Logic**:
    1. Query podcasts with landing_page_eligible=TRUE, is_public=TRUE, status='active'
    2. For each podcast, fetch the most recent episode with status='completed'
    3. Order by updated_at DESC
    4. Limit to 10 podcasts
    """,
    response_description="Featured podcasts for landing page",
)
async def get_landing_page_podcasts(
    session: AsyncSession = Depends(get_db),
) -> LandingPageResponse:
    """Get podcasts featured on the landing page with their latest episodes."""
    logger.info("api_get_landing_page_podcasts")

    service = PublicPodcastService(session)

    try:
        podcasts = await service.get_landing_page_podcasts()

        return LandingPageResponse(
            podcasts=[LandingPagePodcast.model_validate(p) for p in podcasts],
            total=len(podcasts),
        )

    except Exception as e:
        logger.error(
            "api_get_landing_page_podcasts_error",
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve landing page podcasts",
        ) from e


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
        ) from e


# =============================================================================
# F083: Public Podcast Episodes (AUTHENTICATION REQUIRED)
# =============================================================================


@router.get(
    "/{podcast_id}/episodes",
    status_code=status.HTTP_200_OK,
    response_model=PublicEpisodeListResponse,
    summary="List published episodes for a public podcast",
    description="""
    Get paginated list of published episodes for a public podcast.

    **Authentication required** - user must be logged in.

    **Features**:
    - Only shows published (is_public=true) episodes
    - Ordered by creation date (newest first)
    - Pagination with limit/offset

    **Returns**:
    - List of episode summaries
    - Total count of published episodes
    - Pagination metadata

    **Errors**:
    - 401 if not authenticated
    - 404 if podcast not found or not public
    """,
    response_description="Paginated list of published episodes",
)
async def list_public_podcast_episodes(
    podcast_id: int,
    limit: int = Query(20, ge=1, le=100, description="Page size (1-100)"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> PublicEpisodeListResponse:
    """List published episodes for a public podcast."""
    logger.info(
        "api_list_public_podcast_episodes",
        podcast_id=podcast_id,
        user_id=current_user.id,
        limit=limit,
        offset=offset,
    )

    service = PublicPodcastService(session)

    try:
        result = await service.get_public_podcast_episodes(
            podcast_id=podcast_id,
            limit=limit,
            offset=offset,
        )

        if result is None:
            logger.warning(
                "api_public_podcast_not_found_for_episodes",
                podcast_id=podcast_id,
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Public podcast {podcast_id} not found",
            )

        return PublicEpisodeListResponse(
            items=[PublicEpisodeListItem.model_validate(ep) for ep in result["episodes"]],
            total=result["total"],
            limit=limit,
            offset=offset,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "api_list_public_podcast_episodes_error",
            podcast_id=podcast_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve public podcast episodes",
        ) from e


@router.get(
    "/{podcast_id}/episodes/{episode_id}",
    status_code=status.HTTP_200_OK,
    response_model=PublicEpisodeDetailResponse,
    summary="Get published episode details",
    description="""
    Get detailed information about a single published episode.

    **Authentication required** - user must be logged in.

    **Returns**:
    - Full episode details including segments and topics
    - Audio duration and metadata
    - Research sources for topics

    **Errors**:
    - 401 if not authenticated
    - 404 if podcast not public, episode not found, or episode not published
    """,
    response_description="Published episode details with segments and topics",
)
async def get_public_episode_detail(
    podcast_id: int,
    episode_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> PublicEpisodeDetailResponse:
    """Get detailed information about a published episode."""
    logger.info(
        "api_get_public_episode_detail",
        podcast_id=podcast_id,
        episode_id=episode_id,
        user_id=current_user.id,
    )

    service = PublicPodcastService(session)

    try:
        result = await service.get_public_episode_detail(
            podcast_id=podcast_id,
            episode_id=episode_id,
        )

        if result is None:
            logger.warning(
                "api_public_episode_not_found",
                podcast_id=podcast_id,
                episode_id=episode_id,
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Published episode {episode_id} not found in public podcast {podcast_id}",
            )

        return PublicEpisodeDetailResponse(
            episode_id=result["episode_id"],
            podcast_id=result["podcast_id"],
            podcast_title=result["podcast_title"],
            episode_number=result["episode_number"],
            title=result["title"],
            description=result["description"],
            status=result["status"],
            audio_duration_seconds=result["audio_duration_seconds"],
            published_date=result.get("published_date"),
            public_published_date=result.get("public_published_date"),
            created_at=result["created_at"],
            segments=[PublicSegmentResponse.model_validate(seg) for seg in result["segments"]],
            topics=[PublicTopicResponse.model_validate(topic) for topic in result["topics"]],
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "api_get_public_episode_detail_error",
            podcast_id=podcast_id,
            episode_id=episode_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve public episode details",
        ) from e
