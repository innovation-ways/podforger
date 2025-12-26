"""
Episode Management API Endpoints.

Provides REST API for episode lifecycle management including listing,
detail retrieval, generation, status polling, retry, and deletion.
"""

import base64
from datetime import datetime

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi import status as http_status
from sqlalchemy import and_, select
from sqlalchemy import func as sql_func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.dependencies import get_current_user, get_tier_service, require_verified_email
from app.core.config import settings
from app.core.database import get_db
from app.core.feature_gates import check_episode_quota
from app.dependencies.audit import AuditLogger, get_audit_logger
from app.models.content_area import ContentArea, PodcastContentArea
from app.models.episode import Episode, EpisodeStatus
from app.models.podcast import Podcast
from app.models.user import User
from app.schemas.episode import (
    AdjacentEpisodeInfo,
    # Episode Detail Redesign: Navigation schemas
    AdjacentEpisodesResponse,
    ContentAreaItem,
    CreatorInfo,
    EpisodeDetailResponse,
    EpisodeFilteredListResponse,
    EpisodeGenerationRequest,
    EpisodeGenerationResponse,
    EpisodeListResponse,
    # F025: Public/Private Episode Publishing
    EpisodePublishResponse,
    EpisodeRetryResponse,
    EpisodeStatisticsResponse,
    EpisodeStatusResponse,
    PodcastInfo,
    PublicEpisodeItem,
    # F026: Public Library Browsing Page
    PublicEpisodeListResponse,
    # F056: Recent Episodes Module schemas
    RecentEpisodesResponse,
)
from app.services.audio_file_service import AudioFileService
from app.services.episode_publishing_rate_limiter import EpisodePublishingRateLimiter
from app.services.episode_service import EpisodeService
from app.services.tier_service import TierService

# NOTE: Metrics temporarily commented out due to duplicate registration issue
# from app.core.episode_metrics import (
#     episode_list_requests,
#     episode_detail_requests,
#     episode_generation_requests,
#     episode_status_requests,
#     episode_retry_requests,
#     episode_delete_requests,
#     episode_download_url_requests,
#     episode_access_denied,
#     episode_access_granted,
#     episode_api_latency,
# )

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/episodes", tags=["episodes"])


@router.get(
    "/podcasts/{podcast_id}/episodes",
    response_model=EpisodeListResponse,
    summary="List episodes for podcast",
    description="List episodes with filtering and pagination",
)
async def list_episodes(
    podcast_id: int,
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Results per page"),
    status: EpisodeStatus | None = Query(None, description="Filter by status"),
    is_public: bool | None = Query(None, description="Filter by public/private status"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    audit: AuditLogger = Depends(get_audit_logger),
) -> EpisodeListResponse:
    """
    List episodes for a podcast with filtering and pagination.

    Requires user to have at least viewer role on the podcast.
    """
    logger.info("list_episodes_request", podcast_id=podcast_id, page=page, per_page=per_page)

    # Metrics
    # episode_list_requests.labels(podcast_id=str(podcast_id)).inc()

    service = EpisodeService(db)

    # Check access
    has_access = await service.check_podcast_access(current_user.user_id, podcast_id, required_role="viewer")
    if not has_access:
        logger.warning("access_denied", user_id=current_user.user_id, podcast_id=podcast_id)
        # Audit access denied
        await audit.log_access_denied(
            action_type="episode_list",
            user_id=current_user.user_id,
            resource_type="podcast",
            resource_id=podcast_id,
            reason="User does not have viewer access to podcast",
        )
    # episode_access_denied.labels(operation="list_episodes", reason="no_access").inc()
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this podcast",
        )

    # episode_access_granted.labels(operation="list_episodes", role="viewer").inc()

    # List episodes
    if True:  # with episode_api_latency.labels(endpoint="/podcasts/{id}/episodes", method="GET").time():
        # Extract status value if EpisodeStatus enum, otherwise use as-is (for tests passing strings)
        status_value = status.value if status and hasattr(status, 'value') else status
        result = await service.list_episodes(
            podcast_id=podcast_id,
            page=page,
            per_page=per_page,
            status_filter=status_value,
            is_public_filter=is_public,
        )

    # Audit successful list operation
    await audit.log_success(
        user_id=current_user.user_id,
        action_type="episode_list",
        resource_type="podcast",
        resource_id=podcast_id,
        action_details={"page": page, "per_page": per_page, "status_filter": status, "is_public_filter": is_public, "result_count": len(result["items"])},
    )

    return EpisodeListResponse(**result)


# F026: Public Library Browsing Page
# NOTE: This endpoint MUST be defined BEFORE the /{episode_id} route
# to prevent FastAPI from interpreting "/public" as an episode_id parameter

@router.get(
    "/public",
    response_model=PublicEpisodeListResponse,
    status_code=http_status.HTTP_200_OK,
    summary="List public episodes",
    description="Get paginated list of public episodes with filtering by content area. Accessible to all registered users.",
)
async def list_public_episodes(
    content_area: str | None = Query(
        None,
        description="Filter by content area slug (e.g., 'technology')"
    ),
    page: int = Query(1, ge=1, description="Page number (1-based)"),
    per_page: int = Query(20, ge=1, le=50, description="Episodes per page (max 50)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PublicEpisodeListResponse:
    """
    List public episodes with optional content area filtering.

    Accessible to all registered users (Free, Pro, Creator tiers).
    Returns episodes sorted by published_date DESC (most recent first).

    Args:
        content_area: Optional content area slug to filter by
        page: Page number for pagination (1-based)
        per_page: Number of episodes per page (1-50)
        db: Database session
        current_user: Authenticated user

    Returns:
        PublicEpisodeListResponse with paginated episodes

    Raises:
        HTTPException 401: Not authenticated
        HTTPException 400: Invalid pagination parameters
        HTTPException 404: Content area not found
    """
    logger.info(
        "list_public_episodes_request",
        user_id=current_user.user_id,
        page=page,
        per_page=per_page,
        content_area=content_area
    )

    # Step 1: Build base query with joins
    query = (
        select(Episode)
        .where(
            and_(
                Episode.status == 'completed',
                Episode.is_active == True,
                Episode.is_public == True,
            )
        )
        .join(Episode.podcast)
        .where(Podcast.is_active == True)
        .options(
            # Eager load podcast with content areas using consistent strategy
            # Using selectinload for both podcast and content_areas to avoid conflict
            selectinload(Episode.podcast)
            .selectinload(Podcast.content_areas)
        )
    )

    # Step 2: Apply content area filter if specified
    if content_area:
        # Verify content area exists
        content_area_result = await db.execute(
            select(ContentArea).where(ContentArea.slug == content_area)
        )
        content_area_obj = content_area_result.scalar_one_or_none()

        if not content_area_obj:
            logger.warning("content_area_not_found", slug=content_area)
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail=f"Content area '{content_area}' not found"
            )

        # Add content area filter via junction table
        query = query.join(
            PodcastContentArea,
            PodcastContentArea.podcast_id == Podcast.podcast_id
        ).join(
            ContentArea,
            ContentArea.content_area_id == PodcastContentArea.content_area_id
        ).where(
            ContentArea.slug == content_area
        )

    # Step 3: Get total count for pagination
    count_query = select(sql_func.count()).select_from(
        query.distinct().subquery()
    )
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0

    # Step 4: Apply sorting and pagination
    query = query.order_by(Episode.published_date.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)

    # Step 5: Execute query
    result = await db.execute(query)
    episodes = result.unique().scalars().all()

    # Step 5b: Fetch users for all podcasts (Podcast model has no user relationship)
    user_ids = list(set(ep.podcast.user_id for ep in episodes))
    users_dict: dict[int, User] = {}
    if user_ids:
        users_result = await db.execute(
            select(User).where(User.id.in_(user_ids))
        )
        users_dict = {u.id: u for u in users_result.scalars().all()}

    # Step 6: Build response items
    items = []
    for episode in episodes:
        # Convert cover image to Base64 data URL
        cover_image_url = None
        if episode.podcast.cover_image:
            content_type = episode.podcast.cover_image_content_type or 'image/jpeg'
            encoded = base64.b64encode(episode.podcast.cover_image).decode('utf-8')
            cover_image_url = f"data:{content_type};base64,{encoded}"

        # Build content areas list
        content_areas_list = [
            ContentAreaItem(
                content_area_id=ca.content_area_id,
                name=ca.name,
                slug=ca.slug
            )
            for ca in episode.podcast.content_areas
        ]

        # Get user from cached dict
        user = users_dict.get(episode.podcast.user_id)
        creator_info = CreatorInfo(
            user_id=user.id if user else episode.podcast.user_id,
            first_name=user.first_name if user else "Unknown",
            last_name=user.last_name if user else "Creator",
            full_name=f"{user.first_name} {user.last_name}" if user else "Unknown Creator"
        )

        # Build episode item
        items.append(PublicEpisodeItem(
            episode_id=episode.episode_id,
            podcast_id=episode.podcast_id,
            episode_number=episode.episode_number,
            title=episode.title,
            description=episode.description,
            status=episode.status,
            audio_file_path=episode.audio_file_path,
            audio_duration_seconds=episode.audio_duration_seconds,
            published_date=episode.published_date,

            podcast=PodcastInfo(
                podcast_id=episode.podcast.podcast_id,
                title=episode.podcast.title,
                cover_image_url=cover_image_url,
                content_areas=content_areas_list
            ),

            creator=creator_info
        ))

    # Step 7: Calculate pagination metadata
    pages = (total + per_page - 1) // per_page if total > 0 else 0  # Ceiling division
    has_next = page < pages
    has_prev = page > 1

    logger.info(
        "list_public_episodes_response",
        total=total,
        page=page,
        per_page=per_page,
        pages=pages,
        items_count=len(items)
    )

    return PublicEpisodeListResponse(
        items=items,
        total=total,
        page=page,
        per_page=per_page,
        pages=pages,
        has_next=has_next,
        has_prev=has_prev
    )


# F056: Recent Episodes Module endpoints
# NOTE: This endpoint MUST be defined BEFORE the /{episode_id} route
# to prevent FastAPI from interpreting "/recent" as an episode_id parameter

@router.get(
    "/recent",
    response_model=RecentEpisodesResponse,
    summary="Get recent episodes",
    description="Get recent episodes for authenticated user across all podcasts",
)
async def get_recent_episodes(
    limit: int = Query(5, ge=1, le=100, description="Number of episodes to return"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RecentEpisodesResponse:
    """
    Get recent episodes for user across all their podcasts.

    Returns most recent episodes ordered by creation date (newest first).
    Includes podcast information and status mappings.
    """
    logger.info("get_recent_episodes_request", user_id=current_user.user_id, limit=limit)

    service = EpisodeService(db)
    result = await service.get_recent_episodes(current_user.user_id, limit=limit)

    return RecentEpisodesResponse(**result)


# View tracking static routes - MUST be before /{episode_id} routes
# NOTE: FastAPI matches routes in declaration order, NOT by specificity

@router.get(
    "/continue-watching",
    summary="Get episodes to continue watching",
    description="Get in-progress episodes for resume functionality",
)
async def get_continue_watching(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = Query(10, ge=1, le=50),
):
    """
    Get episodes the user has started but not completed.

    Returns episodes with playback progress for resume functionality.
    """
    from app.services.episode_view_service import EpisodeViewService

    logger.info("get_continue_watching_request", user_id=current_user.user_id, limit=limit)

    service = EpisodeViewService(db)
    items = await service.get_continue_watching(
        user_id=current_user.user_id,
        limit=limit,
    )

    return {"items": items}


@router.get(
    "/history",
    summary="Get episode view history",
    description="Get user's episode view history with pagination",
)
async def get_view_history(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100, alias="perPage"),
):
    """
    Get user's episode view history.

    Returns paginated list of viewed episodes with playback details.
    """
    from app.services.episode_view_service import EpisodeViewService

    logger.info(
        "get_view_history_request",
        user_id=current_user.user_id,
        page=page,
        per_page=per_page,
    )

    service = EpisodeViewService(db)
    result = await service.get_view_history(
        user_id=current_user.user_id,
        page=page,
        per_page=per_page,
    )

    return result


# Episode Detail Redesign: Adjacent Episodes Navigation
# NOTE: This endpoint MUST be defined BEFORE the /{episode_id} route
# to prevent FastAPI from interpreting "/adjacent" path as an episode_id parameter

@router.get(
    "/{episode_id}/adjacent",
    response_model=AdjacentEpisodesResponse,
    summary="Get adjacent episodes",
    description="Get previous and next completed episodes for navigation",
)
async def get_adjacent_episodes(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AdjacentEpisodesResponse:
    """
    Get adjacent (previous and next) completed episodes for navigation.

    Returns the previous completed episode (highest episode_number < current)
    and next completed episode (lowest episode_number > current) within the
    same podcast.

    Requires user to have access to the episode's podcast (owner or public episode).
    """
    logger.info("get_adjacent_episodes_request", episode_id=episode_id, user_id=current_user.user_id)

    service = EpisodeService(db)

    # Get current episode to find podcast_id and episode_number
    try:
        current_episode = await service.get_episode_detail(episode_id)
    except ValueError as e:
        logger.warning("episode_not_found", episode_id=episode_id)
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )

    # Check access (owner OR public episode)
    is_public = current_episode.get("is_public", False)
    has_podcast_access = await service.check_podcast_access(
        current_user.user_id, current_episode["podcast_id"], required_role="viewer"
    )

    if not (has_podcast_access or is_public):
        logger.warning(
            "adjacent_episodes_access_denied",
            user_id=current_user.user_id,
            episode_id=episode_id,
        )
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this episode",
        )

    podcast_id = current_episode["podcast_id"]
    current_episode_number = current_episode["episode_number"]

    # Query for previous completed episode (highest episode_number < current)
    prev_query = (
        select(Episode)
        .where(
            and_(
                Episode.podcast_id == podcast_id,
                Episode.episode_number < current_episode_number,
                Episode.status == "completed",
                Episode.is_active == True,
            )
        )
        .order_by(Episode.episode_number.desc())
        .limit(1)
    )
    prev_result = await db.execute(prev_query)
    prev_episode = prev_result.scalar_one_or_none()

    # Query for next completed episode (lowest episode_number > current)
    next_query = (
        select(Episode)
        .where(
            and_(
                Episode.podcast_id == podcast_id,
                Episode.episode_number > current_episode_number,
                Episode.status == "completed",
                Episode.is_active == True,
            )
        )
        .order_by(Episode.episode_number.asc())
        .limit(1)
    )
    next_result = await db.execute(next_query)
    next_episode = next_result.scalar_one_or_none()

    # Build response
    previous_info = None
    next_info = None

    if prev_episode:
        previous_info = AdjacentEpisodeInfo(
            episode_id=prev_episode.episode_id,
            episode_number=prev_episode.episode_number,
            title=prev_episode.title,
        )

    if next_episode:
        next_info = AdjacentEpisodeInfo(
            episode_id=next_episode.episode_id,
            episode_number=next_episode.episode_number,
            title=next_episode.title,
        )

    logger.info(
        "get_adjacent_episodes_response",
        episode_id=episode_id,
        has_previous=previous_info is not None,
        has_next=next_info is not None,
    )

    return AdjacentEpisodesResponse(
        previous=previous_info,
        next=next_info,
    )


# Episode Detail Redesign: Casters endpoint for segment display
# NOTE: This endpoint MUST be defined BEFORE the /{episode_id} route

@router.get(
    "/{episode_id}/casters",
    summary="Get episode casters",
    description="Get all casters participating in episode segments with full details",
)
async def get_episode_casters(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get all casters participating in episode segments with full details.

    Returns a dictionary mapping caster_id to caster details including:
    - Basic info (name, bio, role)
    - Personality traits and expertise areas
    - Avatar URL (uses fallback chain: caster → caster_ref → default)

    This endpoint is used by the frontend to populate caster information
    in the segment timeline and caster popup details.
    """
    from app.models.caster import Caster
    from app.models.episode import EpisodeSegment

    logger.info("get_episode_casters_request", episode_id=episode_id, user_id=current_user.user_id)

    service = EpisodeService(db)

    # Check episode exists and user has access
    try:
        episode_data = await service.get_episode_detail(episode_id)
    except ValueError as e:
        logger.warning("episode_not_found", episode_id=episode_id)
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )

    # Check access (owner OR public episode)
    is_public = episode_data.get("is_public", False)
    has_podcast_access = await service.check_podcast_access(
        current_user.user_id, episode_data["podcast_id"], required_role="viewer"
    )

    if not (has_podcast_access or is_public):
        logger.warning(
            "episode_casters_access_denied",
            user_id=current_user.user_id,
            episode_id=episode_id,
        )
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this episode",
        )

    # Get all unique caster IDs from episode segments
    segments_query = (
        select(EpisodeSegment.participating_casters)
        .where(EpisodeSegment.episode_id == episode_id)
    )
    segments_result = await db.execute(segments_query)
    all_caster_ids = set()
    for (participating_casters,) in segments_result.all():
        if participating_casters:
            all_caster_ids.update(participating_casters)

    if not all_caster_ids:
        logger.info("no_casters_found", episode_id=episode_id)
        return {"casters": {}}

    # Fetch all casters with their caster_ref relationships
    casters_query = (
        select(Caster)
        .where(Caster.caster_id.in_(all_caster_ids))
        .options(selectinload(Caster.caster_ref))
    )
    casters_result = await db.execute(casters_query)
    casters = casters_result.scalars().all()

    # Build response with caster details
    casters_dict = {}
    for caster in casters:
        # Build avatar URL using the endpoint we just created
        avatar_url = f"/api/v1/casters/{caster.caster_id}/avatar"

        # Parse expertise_areas if stored as string
        expertise_areas = caster.expertise_areas
        if expertise_areas and isinstance(expertise_areas, str):
            expertise_areas = [area.strip() for area in expertise_areas.split(",")]

        casters_dict[str(caster.caster_id)] = {
            "casterId": caster.caster_id,
            "casterName": caster.caster_name,
            "casterBio": caster.caster_bio,
            "role": caster.role,
            "personalityTraits": caster.personality_traits,
            "expertiseAreas": expertise_areas,
            "avatarUrl": avatar_url,
            "languageCode": caster.language_code,
        }

    logger.info(
        "get_episode_casters_response",
        episode_id=episode_id,
        casters_count=len(casters_dict),
    )

    return {"casters": casters_dict}


@router.get(
    "/{episode_id}",
    response_model=EpisodeDetailResponse,
    summary="Get episode detail",
    description="Get detailed episode information with segments and articles",
)
async def get_episode_detail(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EpisodeDetailResponse:
    """
    Get detailed episode information including segments, topics, and articles.

    F025: Access control updated to allow:
    - Owner (via podcast access check), OR
    - Anyone if episode is public (is_public = true)
    """
    logger.info("get_episode_detail_request", episode_id=episode_id, user_id=current_user.user_id)

    service = EpisodeService(db)

    # Get episode to check podcast access
    try:
        episode_data = await service.get_episode_detail(episode_id)
    except ValueError as e:
        logger.warning("episode_not_found", episode_id=episode_id)
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail=str(e))

    # F025: Check access (owner OR public)
    is_public = episode_data.get("is_public", False)
    has_podcast_access = await service.check_podcast_access(
        current_user.user_id, episode_data["podcast_id"], required_role="viewer"
    )

    if not (has_podcast_access or is_public):
        logger.warning(
            "episode_access_denied",
            user_id=current_user.user_id,
            episode_id=episode_id,
            is_public=is_public,
            has_podcast_access=has_podcast_access
        )
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this episode",
        )

    return EpisodeDetailResponse(**episode_data)


@router.post(
    "/generate",
    response_model=EpisodeGenerationResponse,
    status_code=http_status.HTTP_202_ACCEPTED,
    summary="Trigger episode generation",
    description="Asynchronously generate new episode for podcast",
)
async def trigger_episode_generation(
    request: EpisodeGenerationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_verified_email),
    audit: AuditLogger = Depends(get_audit_logger),
) -> EpisodeGenerationResponse:
    """
    Trigger asynchronous episode generation for a podcast.

    Requires user to have at least editor role on the podcast.
    Returns immediately with 202 Accepted and episode details.

    F048: Enforces episode duration and monthly quota limits.
    """
    logger.info("trigger_episode_generation_request", podcast_id=request.podcast_id)

    service = EpisodeService(db)

    # Check access (editor required for generation)
    has_access = await service.check_podcast_access(
        current_user.user_id, request.podcast_id, required_role="editor"
    )
    if not has_access:
        logger.warning("access_denied", user_id=current_user.user_id, podcast_id=request.podcast_id)
        # Audit access denied
        await audit.log_access_denied(
            action_type="episode_generation",
            user_id=current_user.user_id,
            resource_type="podcast",
            resource_id=request.podcast_id,
            reason="User does not have editor access to podcast",
        )
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You do not have editor access to this podcast",
        )

    # F048: Check quota before generation
    # Get podcast to determine requested duration (exclude deleted)
    from sqlalchemy import select

    from app.models.podcast import Podcast

    stmt = select(Podcast).where(
        Podcast.podcast_id == request.podcast_id,
        Podcast.status != 'deleted'
    )
    result_podcast = await db.execute(stmt)
    podcast = result_podcast.scalar_one_or_none()

    if not podcast:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail=f"Podcast {request.podcast_id} not found"
        )

    # Check if podcast is read-only (F048: downgraded user)
    if podcast.read_only:
        logger.warning(
            "episode_generation_blocked_readonly",
            podcast_id=request.podcast_id,
            user_id=current_user.user_id
        )
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail={
                "error": "PODCAST_READONLY",
                "message": "This podcast is read-only. Upgrade to Pro to generate episodes.",
                "podcast_id": request.podcast_id,
                "upgradeRequired": True
            }
        )

    # Check episode generation quota using calculated duration from segment_mix
    # This ensures quota check uses actual configured duration, not stale target_duration_minutes
    requested_duration = podcast.get_calculated_duration_minutes()
    await check_episode_quota(
        user_id=current_user.user_id,
        requested_duration_minutes=requested_duration,
        db=db
    )

    logger.info(
        "episode_quota_check_passed",
        user_id=current_user.user_id,
        podcast_id=request.podcast_id,
        requested_duration=requested_duration
    )

    # Trigger generation (with duplicate prevention check)
    try:
        result = await service.trigger_episode_generation(request.podcast_id)
    except ValueError as e:
        # Episode already being generated for this podcast
        logger.warning(
            "duplicate_episode_generation_rejected",
            user_id=current_user.user_id,
            podcast_id=request.podcast_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=http_status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error": "EPISODE_GENERATION_IN_PROGRESS",
                "message": str(e),
                "podcast_id": request.podcast_id,
            }
        )

    # Queue async task for actual episode generation using database task queue
    from app.services.task_queue_service import TaskQueueService

    task_queue_service = TaskQueueService(db)
    task_id = await task_queue_service.enqueue(
        task_type="episode_generation",
        payload={"episode_id": result["episode_id"]},
        priority=5
    )

    logger.info(
        "episode_generation_queued",
        episode_id=result["episode_id"],
        podcast_id=request.podcast_id,
        task_id=task_id,
    )

    # Audit successful episode generation trigger
    await audit.log_success(
        user_id=current_user.user_id,
        action_type="episode_generation_triggered",
        resource_type="episode",
        resource_id=result["episode_id"],
        action_details={
            "podcast_id": request.podcast_id,
            "task_id": task_id,
            "status": result["status"],
        },
    )

    return EpisodeGenerationResponse(**result)


@router.get(
    "/{episode_id}/status",
    response_model=EpisodeStatusResponse,
    summary="Get episode status",
    description="Get episode generation status with progress tracking",
)
async def get_episode_status(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EpisodeStatusResponse:
    """
    Get episode generation status with progress information.

    Requires user to have access to the episode's podcast.
    """
    logger.info("get_episode_status_request", episode_id=episode_id)

    service = EpisodeService(db)

    # Get status
    try:
        status_data = await service.get_episode_status_detail(episode_id)
    except ValueError as e:
        logger.warning("episode_not_found", episode_id=episode_id)
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail=str(e))

    # Get episode to check podcast access
    episode_detail = await service.get_episode_detail(episode_id)

    # Check access
    has_access = await service.check_podcast_access(
        current_user.user_id, episode_detail["podcast_id"], required_role="viewer"
    )
    if not has_access:
        logger.warning("access_denied", user_id=current_user.user_id, episode_id=episode_id)
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this episode",
        )

    return EpisodeStatusResponse(**status_data)


@router.post(
    "/{episode_id}/retry",
    response_model=EpisodeRetryResponse,
    status_code=http_status.HTTP_202_ACCEPTED,
    summary="Retry failed episode",
    description="Retry episode generation for failed episodes",
)
async def retry_episode(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EpisodeRetryResponse:
    """
    Retry failed episode generation.

    Requires user to have at least editor role on the episode's podcast.
    Only works for episodes in 'failed' status.
    """
    logger.info("retry_episode_request", episode_id=episode_id)

    service = EpisodeService(db)

    # Get episode to check podcast access
    try:
        episode_detail = await service.get_episode_detail(episode_id)
    except ValueError as e:
        logger.warning("episode_not_found", episode_id=episode_id)
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail=str(e))

    # Check access (editor required)
    has_access = await service.check_podcast_access(
        current_user.user_id, episode_detail["podcast_id"], required_role="editor"
    )
    if not has_access:
        logger.warning("access_denied", user_id=current_user.user_id, episode_id=episode_id)
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You do not have editor access to this episode",
        )

    # Retry
    try:
        result = await service.retry_episode(episode_id)
    except ValueError as e:
        logger.warning("retry_failed", episode_id=episode_id, error=str(e))
        raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail=str(e))

    return EpisodeRetryResponse(**result)


@router.delete(
    "/{episode_id}",
    status_code=http_status.HTTP_204_NO_CONTENT,
    summary="Delete episode",
    description="Delete episode with cascade to segments and articles",
)
async def delete_episode(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    audit: AuditLogger = Depends(get_audit_logger),
) -> None:
    """
    Delete episode and cascade to segments, topics, and articles.

    Requires user to have at least editor role on the episode's podcast.
    """
    logger.info("delete_episode_request", episode_id=episode_id)

    service = EpisodeService(db)

    # Get episode to check podcast access
    try:
        episode_detail = await service.get_episode_detail(episode_id)
    except ValueError as e:
        logger.warning("episode_not_found", episode_id=episode_id)
        # Audit failed delete attempt (not found)
        await audit.log_failure(
            action_type="episode_delete",
            error_message=f"Episode not found: {str(e)}",
            user_id=current_user.user_id,
            resource_type="episode",
            resource_id=episode_id,
        )
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail=str(e))

    # Check access (editor required)
    has_access = await service.check_podcast_access(
        current_user.user_id, episode_detail["podcast_id"], required_role="editor"
    )
    if not has_access:
        logger.warning("access_denied", user_id=current_user.user_id, episode_id=episode_id)
        # Audit access denied
        await audit.log_access_denied(
            action_type="episode_delete",
            user_id=current_user.user_id,
            resource_type="episode",
            resource_id=episode_id,
            reason="User does not have editor access to episode's podcast",
        )
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You do not have editor access to this episode",
        )

    # Delete
    await service.delete_episode(episode_id)

    logger.info("episode_deleted", episode_id=episode_id)

    # Audit successful deletion (CRITICAL for compliance)
    await audit.log_success(
        user_id=current_user.user_id,
        action_type="episode_deleted",
        resource_type="episode",
        resource_id=episode_id,
        action_details={
            "podcast_id": episode_detail["podcast_id"],
            "episode_title": episode_detail.get("title"),
            "episode_status": episode_detail.get("status"),
        },
    )


@router.get(
    "/{episode_id}/download",
    summary="Get episode audio download URL",
    description="Get presigned S3 URL for episode audio download",
)
async def get_episode_audio_url(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """
    Generate presigned S3 URL for episode audio download.

    URL expires after 24 hours.
    Requires user to have access to the episode's podcast.
    """
    logger.info("get_episode_audio_url_request", episode_id=episode_id)

    service = EpisodeService(db)

    # Get episode to check podcast access and audio path
    try:
        episode_detail = await service.get_episode_detail(episode_id)
    except ValueError as e:
        logger.warning("episode_not_found", episode_id=episode_id)
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail=str(e))

    # Check access
    has_access = await service.check_podcast_access(
        current_user.user_id, episode_detail["podcast_id"], required_role="viewer"
    )
    if not has_access:
        logger.warning("access_denied", user_id=current_user.user_id, episode_id=episode_id)
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this episode",
        )

    # Check audio file exists
    if not episode_detail.get("audio_file_path"):
        logger.warning("no_audio_file", episode_id=episode_id)
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Episode audio file not available",
        )

    # Generate download URL
    audio_service = AudioFileService(
        s3_bucket=settings.S3_EPISODE_BUCKET,
        s3_prefix=settings.S3_EPISODE_PREFIX,
        url_expiration_hours=settings.AUDIO_URL_EXPIRATION_HOURS,
    )

    try:
        download_url = audio_service.generate_download_url(episode_detail["audio_file_path"])
    except Exception as e:
        logger.error("download_url_generation_failed", episode_id=episode_id, error=str(e))
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate download URL",
        )

    return {
        "episode_id": episode_id,
        "download_url": download_url,
        "expires_in_hours": 24,
    }


@router.get(
    "/{episode_id}/statistics",
    response_model=EpisodeStatisticsResponse,
    summary="Get episode statistics",
    description="Get calculated statistics from episode segments",
)
async def get_episode_statistics(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EpisodeStatisticsResponse:
    """
    Get episode statistics calculated from segments.

    Includes total segments, duration, and LLM costs.
    Requires user to have access to the episode's podcast.
    """
    logger.info("get_episode_statistics_request", episode_id=episode_id)

    service = EpisodeService(db)

    # Get episode to check podcast access
    try:
        episode_detail = await service.get_episode_detail(episode_id)
    except ValueError as e:
        logger.warning("episode_not_found", episode_id=episode_id)
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail=str(e))

    # Check access
    has_access = await service.check_podcast_access(
        current_user.user_id, episode_detail["podcast_id"], required_role="viewer"
    )
    if not has_access:
        logger.warning("access_denied", user_id=current_user.user_id, episode_id=episode_id)
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this episode",
        )

    # Calculate statistics
    try:
        stats = await service.calculate_episode_statistics(episode_id)
    except ValueError as e:
        logger.warning("statistics_calculation_failed", episode_id=episode_id, error=str(e))
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail=str(e))

    return EpisodeStatisticsResponse(**stats)


@router.get(
    "",
    response_model=EpisodeFilteredListResponse,
    summary="Get all episodes with filtering",
    description="Get all episodes for authenticated user with filtering and pagination",
)
async def get_all_episodes(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Results per page"),
    podcast_id: int | None = Query(None, description="Filter by podcast ID"),
    status: str | None = Query(None, description="Filter by episode status"),
    date_from: str | None = Query(None, regex=r'^\d{4}-\d{2}-\d{2}$', description="Filter from date (YYYY-MM-DD)"),
    date_to: str | None = Query(None, regex=r'^\d{4}-\d{2}-\d{2}$', description="Filter to date (YYYY-MM-DD)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EpisodeFilteredListResponse:
    """
    Get all episodes for user with filtering and pagination.

    Supports filters:
    - podcast_id: Show episodes from specific podcast
    - status: Filter by episode status
    - date_from/date_to: Filter by creation date range
    """
    logger.info(
        "get_all_episodes_request",
        user_id=current_user.user_id,
        page=page,
        per_page=per_page,
        podcast_id=podcast_id,
        status=status,
    )

    service = EpisodeService(db)

    try:
        result = await service.get_all_episodes_filtered(
            user_id=current_user.user_id,
            page=page,
            per_page=per_page,
            podcast_id=podcast_id,
            status=status,
            date_from=date_from,
            date_to=date_to,
        )
    except ValueError as e:
        logger.warning("invalid_filter_parameters", error=str(e))
        raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail=str(e))

    return EpisodeFilteredListResponse(**result)


# NEW: Audio Streaming Endpoints

@router.get(
    "/{episode_id}/audio",
    summary="Stream episode audio",
    description="Stream episode audio file with range request support for seeking",
)
async def stream_episode_audio(
    episode_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Stream episode audio file.

    Supports range requests for seeking in audio player.
    Requires user to have access to the episode's podcast (public or owner).
    """
    logger.info("stream_episode_audio_request", episode_id=episode_id, user_id=current_user.user_id)

    service = EpisodeService(db)

    # Check access (respecting is_public flag)
    has_access = await service.check_episode_access(
        current_user.user_id, episode_id
    )
    if not has_access:
        logger.warning("access_denied", user_id=current_user.user_id, episode_id=episode_id)
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this episode"
        )

    # Get episode raw audio file path from database (not the transformed URL)
    from sqlalchemy import select

    from app.models.episode import Episode

    query = select(Episode.audio_file_path).where(Episode.episode_id == episode_id)
    result = await db.execute(query)
    audio_file_path = result.scalar_one_or_none()

    if audio_file_path is None:
        logger.warning("episode_not_found", episode_id=episode_id)
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail=f"Episode {episode_id} not found"
        )

    # Check audio file exists
    if not audio_file_path:
        logger.warning("no_audio_file", episode_id=episode_id)
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Episode audio file not available"
        )

    # Stream audio file using raw file:// URI from database with range request support
    from app.services.audio_streaming_service import AudioStreamingService

    audio_service = AudioStreamingService(base_path=settings.LOCAL_STORAGE_PATH if hasattr(settings, 'LOCAL_STORAGE_PATH') else "/output")

    return await audio_service.stream_audio_file(audio_file_path, request=request)


@router.get(
    "/{episode_id}/segments/{segment_id}/audio",
    summary="Stream segment audio",
    description="Stream individual segment audio file with range request support",
)
async def stream_segment_audio(
    episode_id: int,
    segment_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Stream segment audio file.

    Supports range requests for seeking.
    Requires user to have access to the episode's podcast.
    """
    logger.info("stream_segment_audio_request", episode_id=episode_id, segment_id=segment_id, user_id=current_user.user_id)

    from app.models.episode import EpisodeSegment
    from app.services.audio_streaming_service import AudioStreamingService

    service = EpisodeService(db)

    # Check episode access first
    has_access = await service.check_episode_access(current_user.user_id, episode_id)
    if not has_access:
        logger.warning("access_denied", user_id=current_user.user_id, episode_id=episode_id)
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this episode"
        )

    # Get segment
    from sqlalchemy import select
    result = await db.execute(
        select(EpisodeSegment).where(
            EpisodeSegment.segment_id == segment_id,
            EpisodeSegment.episode_id == episode_id
        )
    )
    segment = result.scalar_one_or_none()

    if not segment:
        logger.warning("segment_not_found", segment_id=segment_id, episode_id=episode_id)
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Segment not found"
        )

    if not segment.audio_file_path:
        logger.warning("no_segment_audio", segment_id=segment_id)
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Segment audio file not available"
        )

    # Stream segment audio with range request support
    audio_service = AudioStreamingService(base_path=settings.LOCAL_STORAGE_PATH if hasattr(settings, 'LOCAL_STORAGE_PATH') else "/output")

    return await audio_service.stream_audio_file(segment.audio_file_path, request=request)


# F025: Public/Private Episode Publishing Control

@router.post(
    "/{episode_id}/publish",
    response_model=EpisodePublishResponse,
    status_code=http_status.HTTP_200_OK,
    summary="Publish episode publicly",
    description="Publish a completed episode to make it accessible to all users. Requires Pro tier.",
)
async def publish_episode(
    episode_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tier_service: TierService = Depends(get_tier_service),
    audit: AuditLogger = Depends(get_audit_logger),
) -> EpisodePublishResponse:
    """
    Publish a completed episode publicly.

    Requirements:
    - User must be authenticated
    - User must own the podcast containing the episode
    - User must have Pro tier with can_publish_publicly feature
    - Episode status must be 'completed'

    Returns:
        EpisodePublishResponse with updated publishing status

    Raises:
        HTTPException 401: Not authenticated
        HTTPException 403: Insufficient permissions or tier restriction
        HTTPException 404: Episode not found
        HTTPException 400: Invalid episode status or already published
    """
    logger.info("publish_episode_request", episode_id=episode_id, user_id=current_user.user_id)

    # Check rate limit (10 requests per minute)
    rate_limiter = EpisodePublishingRateLimiter(db)
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    if not await rate_limiter.check_publishing_rate_limit(
        user_id=current_user.user_id,
        ip_address=ip_address,
        user_agent=user_agent
    ):
        raise HTTPException(
            status_code=http_status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Publishing rate limit exceeded. Maximum 10 requests per minute."
        )

    # Step 1: Fetch episode with podcast relationship (eagerly loaded)
    stmt = (
        select(Episode)
        .where(
            and_(
                Episode.episode_id == episode_id,
                Episode.is_active == True
            )
        )
        .options(selectinload(Episode.podcast))
    )
    result = await db.execute(stmt)
    episode = result.scalar_one_or_none()

    if not episode:
        logger.warning("episode_not_found", episode_id=episode_id)
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Episode not found"
        )

    # Step 2: Check ownership
    if episode.podcast.user_id != current_user.user_id:
        logger.warning(
            "publish_access_denied_not_owner",
            episode_id=episode_id,
            user_id=current_user.user_id,
            owner_id=episode.podcast.user_id
        )
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to publish this episode"
        )

    # Step 3: Check tier access
    has_access = await tier_service.check_feature_access(
        user_id=current_user.user_id,
        feature="can_publish_publicly"
    )

    if not has_access:
        user_tier = await tier_service.get_user_tier(current_user.user_id)
        logger.warning(
            "publish_denied_tier_restriction",
            episode_id=episode_id,
            user_id=current_user.user_id,
            tier=user_tier
        )
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail={
                "detail": "Publishing episodes requires a Pro subscription. Upgrade to Pro to publish.",
                "error_code": "TIER_RESTRICTION",
                "current_tier": user_tier,
                "required_tier": "pro",
                "upgrade_url": "/pricing"
            }
        )

    # Step 4: Check episode status
    if episode.status != "completed":
        logger.warning(
            "publish_invalid_status",
            episode_id=episode_id,
            status=episode.status
        )
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail={
                "detail": f"Only completed episodes can be published. Current status: {episode.status}",
                "error_code": "INVALID_STATUS",
                "current_status": episode.status
            }
        )

    # Step 5: Idempotency check
    if episode.is_public:
        logger.info("episode_already_published", episode_id=episode_id)
        return EpisodePublishResponse(
            episode_id=episode.episode_id,
            is_public=True,
            published_at=episode.published_at,
            message="Episode is already published"
        )

    # Step 6: Update episode
    episode.is_public = True
    episode.published_at = datetime.utcnow()
    await db.commit()
    await db.refresh(episode)

    logger.info(
        "episode_published",
        episode_id=episode_id,
        user_id=current_user.user_id,
        podcast_id=episode.podcast_id
    )

    # Step 7: Audit log
    user_tier = await tier_service.get_user_tier(current_user.user_id)
    await audit.log_success(
        user_id=current_user.user_id,
        action_type="episode_published",
        resource_type="episode",
        resource_id=episode_id,
        action_details={
            "podcast_id": episode.podcast_id,
            "episode_title": episode.title,
            "tier": user_tier,
            "admin_action": False
        }
    )

    # Step 8: Return response
    return EpisodePublishResponse(
        episode_id=episode.episode_id,
        is_public=True,
        published_at=episode.published_at,
        message="Episode published successfully"
    )


@router.post(
    "/{episode_id}/unpublish",
    response_model=EpisodePublishResponse,
    status_code=http_status.HTTP_200_OK,
    summary="Unpublish episode",
    description="Unpublish a public episode to make it private again. Owner or admin only.",
)
async def unpublish_episode(
    episode_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    audit: AuditLogger = Depends(get_audit_logger),
) -> EpisodePublishResponse:
    """
    Unpublish a public episode to make it private.

    Requirements:
    - User must be authenticated
    - User must own the podcast OR be an admin

    Returns:
        EpisodePublishResponse with updated publishing status

    Raises:
        HTTPException 401: Not authenticated
        HTTPException 403: Insufficient permissions
        HTTPException 404: Episode not found
    """
    logger.info("unpublish_episode_request", episode_id=episode_id, user_id=current_user.user_id)

    # Check rate limit (10 requests per minute)
    rate_limiter = EpisodePublishingRateLimiter(db)
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    if not await rate_limiter.check_publishing_rate_limit(
        user_id=current_user.user_id,
        ip_address=ip_address,
        user_agent=user_agent
    ):
        raise HTTPException(
            status_code=http_status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Publishing rate limit exceeded. Maximum 10 requests per minute."
        )

    # Step 1: Fetch episode with podcast relationship (eagerly loaded)
    stmt = (
        select(Episode)
        .where(
            and_(
                Episode.episode_id == episode_id,
                Episode.is_active == True
            )
        )
        .options(selectinload(Episode.podcast))
    )
    result = await db.execute(stmt)
    episode = result.scalar_one_or_none()

    if not episode:
        logger.warning("episode_not_found", episode_id=episode_id)
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Episode not found"
        )

    # Step 2: Check ownership or admin
    # Store podcast_user_id before refresh to avoid MissingGreenlet error
    podcast_user_id = episode.podcast.user_id
    is_owner = (podcast_user_id == current_user.user_id)
    is_admin = current_user.is_superuser

    if not (is_owner or is_admin):
        logger.warning(
            "unpublish_access_denied",
            episode_id=episode_id,
            user_id=current_user.user_id,
            owner_id=podcast_user_id,
            is_admin=is_admin
        )
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to unpublish this episode"
        )

    # Step 3: Idempotency check
    if not episode.is_public:
        logger.info("episode_already_private", episode_id=episode_id)
        return EpisodePublishResponse(
            episode_id=episode.episode_id,
            is_public=False,
            published_at=None,
            message="Episode is already private"
        )

    # Step 4: Update episode
    episode.is_public = False
    episode.published_at = None
    await db.commit()
    await db.refresh(episode)

    logger.info(
        "episode_unpublished",
        episode_id=episode_id,
        user_id=current_user.user_id,
        podcast_id=episode.podcast_id,
        admin_action=is_admin
    )

    # Step 5: Audit log
    await audit.log_success(
        user_id=current_user.user_id,
        action_type="episode_unpublished",
        resource_type="episode",
        resource_id=episode_id,
        action_details={
            "podcast_id": episode.podcast_id,
            "episode_title": episode.title,
            "admin_action": is_admin,
            "original_owner_id": podcast_user_id
        }
    )

    # Step 6: Return response
    return EpisodePublishResponse(
        episode_id=episode.episode_id,
        is_public=False,
        published_at=None,
        message="Episode unpublished successfully"
    )


# F083: Public Library Subscriptions - Episode View/Play Tracking

@router.post(
    "/{episode_id}/view",
    status_code=http_status.HTTP_201_CREATED,
    summary="Record episode view",
    description="Record an episode view for tracking purposes",
    responses={
        201: {"description": "View recorded successfully"},
        200: {"description": "View count incremented (already viewed)"},
        404: {"description": "Episode not found"},
    },
)
async def record_episode_view(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Record an episode view.

    Creates a new view record or increments existing view count.
    Does NOT increment play counts (use /play for that).
    """
    from app.services.episode_view_service import EpisodeViewService

    logger.info("record_view_request", episode_id=episode_id, user_id=current_user.user_id)

    service = EpisodeViewService(db)

    try:
        view = await service.record_view(
            user_id=current_user.user_id,
            episode_id=episode_id,
        )
    except ValueError as e:
        logger.warning("view_failed", episode_id=episode_id, error=str(e))
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    # Return 201 for new views, 200 for existing
    status_code = 201 if view.view_count == 1 else 200

    return {
        "viewId": view.view_id,
        "episodeId": view.episode_id,
        "podcastId": view.podcast_id,
        "viewCount": view.view_count,
        "firstViewedAt": view.first_viewed_at,
        "lastViewedAt": view.last_viewed_at,
    }


@router.post(
    "/{episode_id}/play",
    status_code=http_status.HTTP_201_CREATED,
    summary="Record episode play",
    description="Record an episode play, incrementing play counts",
    responses={
        201: {"description": "Play recorded successfully"},
        404: {"description": "Episode not found"},
    },
)
async def record_episode_play(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Record an episode play.

    Records view AND atomically increments play counts on episode and podcast.
    """
    from app.services.episode_view_service import EpisodeViewService

    logger.info("record_play_request", episode_id=episode_id, user_id=current_user.user_id)

    service = EpisodeViewService(db)

    try:
        view = await service.record_play(
            user_id=current_user.user_id,
            episode_id=episode_id,
        )
    except ValueError as e:
        logger.warning("play_failed", episode_id=episode_id, error=str(e))
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    return {
        "viewId": view.view_id,
        "episodeId": view.episode_id,
        "podcastId": view.podcast_id,
        "viewCount": view.view_count,
    }


@router.patch(
    "/{episode_id}/playback",
    summary="Update playback position",
    description="Update playback position for resume functionality",
    responses={
        200: {"description": "Position updated successfully"},
        404: {"description": "No view record exists for this episode"},
    },
)
async def update_playback_position(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    position_seconds: int = Query(..., alias="positionSeconds", ge=0),
):
    """
    Update playback position for an episode.

    Used for resume functionality. Requires an existing view record.
    """
    from app.services.episode_view_service import EpisodeViewService

    logger.info(
        "update_playback_request",
        episode_id=episode_id,
        user_id=current_user.user_id,
        position_seconds=position_seconds,
    )

    service = EpisodeViewService(db)
    success = await service.update_playback_position(
        user_id=current_user.user_id,
        episode_id=episode_id,
        position_seconds=position_seconds,
    )

    if not success:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="No view record exists for this episode. View the episode first.",
        )

    return {"success": True}


@router.post(
    "/{episode_id}/completed",
    summary="Mark episode as completed",
    description="Mark an episode as completed for tracking",
    responses={
        200: {"description": "Episode marked as completed"},
        404: {"description": "No view record exists for this episode"},
    },
)
async def mark_episode_completed(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Mark an episode as completed.

    Requires an existing view record.
    """
    from app.services.episode_view_service import EpisodeViewService

    logger.info("mark_completed_request", episode_id=episode_id, user_id=current_user.user_id)

    service = EpisodeViewService(db)
    success = await service.mark_completed(
        user_id=current_user.user_id,
        episode_id=episode_id,
    )

    if not success:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="No view record exists for this episode. View the episode first.",
        )

    return {"success": True}
