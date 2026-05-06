"""
Podcast Management API endpoints (DD-11).

Provides REST API for podcast CRUD operations with multi-user ownership support.
Implements owner/editor/viewer roles via UserPodcast junction table.

Rate limiting applied per SECURITY_AUDIT_REPORT.md Section 2.3:
- 20 requests/minute for sensitive operations (create podcast)
"""

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, require_verified_email
from app.core.config import settings
from app.core.database import get_db
from app.middleware.rate_limiting import limiter
from app.models.caster import Caster
from app.models.user import User
from app.schemas.content_area import ContentAreaResponse
from app.schemas.podcast import (
    EpisodeStats,
    PodcastCreate,
    PodcastList,
    PodcastResponse,
    PodcastStats,
    PodcastUpdate,
    UserPodcastCreate,
    UserPodcastResponse,
)
from app.services.podcast_service import PodcastService
from app.services.quota_service import QuotaService
from app.services.tier_service import TierService

logger = structlog.get_logger()

router = APIRouter(prefix="/api/v1/podcasts", tags=["podcasts"])


# Helper functions
async def get_podcast_with_access_check(
    podcast_id: int, user: User, session: AsyncSession, required_role: str = "viewer"
) -> PodcastResponse:
    """
    Get podcast and verify user has required access.

    Args:
        podcast_id: Podcast ID
        user: Current user
        session: Database session
        required_role: Required role (owner/editor/viewer)

    Returns:
        Podcast if found and user has access

    Raises:
        HTTPException: 404 if not found, 403 if no access
    """
    service = PodcastService(session)

    podcast = await service.get_podcast(podcast_id)
    if not podcast:
        logger.warning("podcast_not_found_api", podcast_id=podcast_id, user_id=user.user_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Podcast {podcast_id} not found"
        )

    # Check access (admins bypass ownership checks)
    if not user.is_superuser:
        has_access = await service.check_user_access(
            user_id=user.user_id, podcast_id=podcast_id, required_role=required_role
        )
        if not has_access:
            logger.warning(
                "podcast_access_denied",
                podcast_id=podcast_id,
                user_id=user.user_id,
                required_role=required_role,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have access to this podcast",
            )

    # Debug: Check if content_areas are loaded
    logger.debug(
        "get_podcast_response",
        podcast_id=podcast.podcast_id,
        content_areas_count=len(podcast.content_areas) if podcast.content_areas else 0,
    )

    # Explicitly convert to dict to ensure relationships are serialized
    content_areas_list = (
        [ContentAreaResponse.model_validate(ca) for ca in podcast.content_areas]
        if podcast.content_areas
        else []
    )
    content_area_ids_list = (
        [ca.content_area_id for ca in podcast.content_areas] if podcast.content_areas else []
    )

    # Calculate episode stats
    from sqlalchemy import func, select

    from app.models.episode import Episode

    # Count completed episodes (total)
    stats_query = select(func.count(Episode.episode_id)).where(
        Episode.podcast_id == podcast_id, Episode.status == "completed"
    )
    completed_result = await session.execute(stats_query)
    completed_count = completed_result.scalar() or 0

    # Count public episodes (is_public = true AND status = completed)
    public_query = select(func.count(Episode.episode_id)).where(
        Episode.podcast_id == podcast_id, Episode.status == "completed", Episode.is_public
    )
    public_result = await session.execute(public_query)
    public_count = public_result.scalar() or 0

    # Get last completed episode date
    last_episode_query = (
        select(Episode.completed_date)
        .where(Episode.podcast_id == podcast_id, Episode.status == "completed")
        .order_by(Episode.completed_date.desc())
        .limit(1)
    )
    last_date_result = await session.execute(last_episode_query)
    last_date = last_date_result.scalar()

    episode_stats = EpisodeStats(
        total=completed_count,
        published=public_count,
        draft=0,
        generating=0,
        last_generated_date=last_date.isoformat() if last_date else None,
    )

    # Generate cover image URL if podcast has cover image data
    # Include updated_at timestamp as cache-busting parameter
    cover_image_url = None
    if podcast.cover_image is not None:
        # Use updated_at timestamp for cache busting (Unix timestamp)
        cache_buster = int(podcast.updated_at.timestamp()) if podcast.updated_at else ""
        cover_image_url = f"/api/v1/podcasts/{podcast.podcast_id}/cover?v={cache_buster}"

    # Fetch casters for this podcast to get caster_ref_ids for frontend display
    # The frontend expects caster_ref_ids (from casters_ref table) to match against
    # the caster references list for display.
    #
    # Query the casters table directly by podcast_id to find all active casters,
    # regardless of whether eligible_host_casters/eligible_guest_casters arrays are populated.
    # This handles cases where casters were created directly in the casters table.
    host_caster_ref_id = None
    guest_caster_ref_ids = []

    # Query all active casters for this podcast
    from sqlalchemy import and_

    all_casters_query = select(Caster).where(
        and_(
            Caster.podcast_id == podcast.podcast_id,
            Caster.is_active == True,  # noqa: E712
        )
    )
    all_casters_result = await session.execute(all_casters_query)
    all_casters = all_casters_result.scalars().all()

    # Debug logging - using print for immediate visibility
    print(
        f"DEBUG CASTERS: podcast_id={podcast.podcast_id}, count={len(all_casters)}, details={([(c.caster_id, c.caster_name, c.role, c.caster_ref_id) for c in all_casters])}"
    )
    logger.info(
        "casters_query_debug",
        podcast_id=podcast.podcast_id,
        all_casters_count=len(all_casters),
        caster_details=[(c.caster_id, c.caster_name, c.role, c.caster_ref_id) for c in all_casters],
    )

    # Separate host and guest casters by role
    for caster in all_casters:
        if caster.caster_ref_id:
            if caster.role == "host" and host_caster_ref_id is None:
                host_caster_ref_id = caster.caster_ref_id
            elif caster.role == "guest":
                guest_caster_ref_ids.append(caster.caster_ref_id)

    podcast_dict = {
        "podcast_id": podcast.podcast_id,
        "title": podcast.title,
        "description": podcast.description,
        "description_llm": podcast.description_llm,  # F095: AI generation instructions (owner only)
        "language_code": podcast.language_code,
        "target_duration_minutes": podcast.target_duration_minutes,
        "topic_focus": podcast.topic_focus,
        "eligible_host_casters": podcast.eligible_host_casters,
        "eligible_guest_casters": podcast.eligible_guest_casters,
        "content_areas": content_areas_list,
        "content_area_ids": content_area_ids_list,
        "is_active": podcast.is_active,
        "created_date": podcast.created_date,
        "episode_stats": episode_stats,
        "cover_image_url": cover_image_url,
        # Additional fields for segment editing (F058)
        "segment_mix": podcast.segment_mix,
        "episode_frequency": podcast.episode_frequency,
        "publication_schedule": podcast.publication_schedule,
        # Return caster_ref_ids for frontend display (caster references matching)
        "host_caster_id": host_caster_ref_id,
        "guest_caster_ids": guest_caster_ref_ids,
    }

    logger.debug(
        "podcast_dict_content_areas",
        content_areas_in_dict=len(content_areas_list),
        content_area_names=[ca.name for ca in content_areas_list],
    )

    response = PodcastResponse(**podcast_dict)
    logger.debug(
        "podcast_response_model",
        content_areas_in_response=len(response.content_areas) if response.content_areas else 0,
    )

    return response


# Endpoints
@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=PodcastResponse,
    summary="Create podcast",
    description="Create new podcast with user as owner. Creates UserPodcast ownership entry.",
)
@limiter.limit(settings.RATE_LIMIT_SENSITIVE)
async def create_podcast(
    request: Request,
    podcast_data: PodcastCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_verified_email),
) -> PodcastResponse:
    """Create podcast with current user as owner. Enforces tier podcast quota."""
    logger.info("api_create_podcast", user_id=current_user.user_id, title=podcast_data.title)

    # Check quota before creating podcast
    tier_service = TierService(db)
    quota_service = QuotaService(db, tier_service)
    quota_check = await quota_service.can_create_podcast(current_user.user_id)

    if not quota_check["allowed"]:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "QUOTA_EXCEEDED",
                "message": quota_check["reason"],
                "quota_type": "podcasts",
                "current": quota_check["current_count"],
                "max": quota_check["max_allowed"],
                "upgradeRequired": True,
            },
        )

    service = PodcastService(db)

    try:
        podcast = await service.create_podcast(
            user_id=current_user.user_id,
            title=podcast_data.title,
            description=podcast_data.description,
            description_llm=podcast_data.description_llm,  # F095
            language_code=podcast_data.language_code,
            target_duration_minutes=int(podcast_data.target_duration_minutes),
            topic_focus=podcast_data.topic_focus,
            eligible_host_casters=podcast_data.eligible_host_casters,
            eligible_guest_casters=podcast_data.eligible_guest_casters,
        )

        logger.info(
            "api_podcast_created", podcast_id=podcast.podcast_id, user_id=current_user.user_id
        )

        return PodcastResponse.model_validate(podcast)

    except ValueError as e:
        logger.warning(
            "api_create_podcast_validation_error", error=str(e), user_id=current_user.user_id
        )
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)) from e


# NOTE: Static paths MUST be before /{podcast_id} to avoid route conflicts
@router.get(
    "/count",
    summary="Get podcast count",
    description="Get podcast count for authenticated user (for empty state detection)",
)
async def get_podcast_count(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    """
    Get podcast count for authenticated user.

    Used by frontend to detect empty state (has podcasts vs no podcasts).
    """

    logger.info("get_podcast_count_request", user_id=user.user_id)

    service = PodcastService(db)
    result = await service.get_podcast_count(user.user_id)

    return result


@router.get(
    "/{podcast_id}",
    response_model=PodcastResponse,
    summary="Get podcast",
    description="Get podcast by ID. Requires viewer access (owner/editor/viewer role).",
)
async def get_podcast(
    podcast_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PodcastResponse:
    """Get podcast by ID with access check."""
    logger.debug("api_get_podcast", podcast_id=podcast_id, user_id=current_user.user_id)

    return await get_podcast_with_access_check(
        podcast_id=podcast_id, user=current_user, session=session, required_role="viewer"
    )


@router.get(
    "/",
    response_model=PodcastList,
    summary="List podcasts",
    description="List podcasts owned or shared with current user. Admins see all podcasts.",
)
async def list_podcasts(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    is_active: bool | None = Query(None, description="Filter by active status"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PodcastList:
    """List podcasts for current user with pagination."""
    logger.debug(
        "api_list_podcasts",
        user_id=current_user.user_id,
        page=page,
        page_size=page_size,
        is_active=is_active,
    )

    service = PodcastService(session)

    # Admins can see all podcasts, regular users only see their own
    user_id = None if current_user.is_superuser else current_user.user_id

    result = await service.list_podcasts(
        user_id=user_id, page=page, page_size=page_size, is_active=is_active
    )

    # Convert items to PodcastResponse with episode stats and cover image URL
    from app.schemas.podcast import EpisodeStats

    podcast_responses = []
    for item in result["items"]:
        # Debug: Check if episode_stats exists
        logger.debug(
            f"Podcast {item.podcast_id}: has episode_stats = {hasattr(item, 'episode_stats')}"
        )
        if hasattr(item, "episode_stats"):
            logger.debug(f"Episode stats: {item.episode_stats}")

        # Generate cover image URL if podcast has cover image data
        # Include updated_at timestamp as cache-busting parameter
        cover_image_url = None
        if item.cover_image is not None:
            # Use updated_at timestamp for cache busting (Unix timestamp)
            cache_buster = int(item.updated_at.timestamp()) if item.updated_at else ""
            cover_image_url = f"/api/v1/podcasts/{item.podcast_id}/cover?v={cache_buster}"

        podcast_dict = {
            **{k: v for k, v in item.__dict__.items() if not k.startswith("_")},
            "episode_stats": EpisodeStats(**item.episode_stats)
            if hasattr(item, "episode_stats")
            else None,
            "cover_image_url": cover_image_url,
        }
        podcast_responses.append(PodcastResponse.model_validate(podcast_dict))

    return PodcastList(
        items=podcast_responses,
        total_count=result["total_count"],
        page=result["page"],
        page_size=result["page_size"],
    )


@router.api_route(
    "/{podcast_id}",
    methods=["PUT", "PATCH"],
    response_model=PodcastResponse,
    summary="Update podcast",
    description="Update podcast. Requires editor or owner role.",
)
async def update_podcast(
    podcast_id: int,
    podcast_data: PodcastUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PodcastResponse:
    """Update podcast with access check. F048: Blocks updates to read-only podcasts."""
    logger.info("api_update_podcast", podcast_id=podcast_id, user_id=current_user.user_id)

    # Check access (editor or owner)
    await get_podcast_with_access_check(
        podcast_id=podcast_id, user=current_user, session=db, required_role="editor"
    )

    service = PodcastService(db)

    # F048: Check if podcast is read-only (due to tier downgrade)
    podcast = await service.get_podcast(podcast_id)
    if podcast and podcast.read_only:
        logger.warning(
            "podcast_readonly_update_blocked", podcast_id=podcast_id, user_id=current_user.user_id
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "PODCAST_READONLY",
                "message": "This podcast is read-only. Upgrade to Pro to unlock editing.",
                "podcast_id": podcast_id,
                "upgradeRequired": True,
            },
        )

    try:
        # Handle host_caster_id → eligible_host_casters mapping
        # Frontend sends hostCasterId, but service expects eligible_host_casters as list
        eligible_host_casters = podcast_data.eligible_host_casters
        if podcast_data.host_caster_id is not None:
            eligible_host_casters = [podcast_data.host_caster_id]

        # Handle guest_caster_ids → eligible_guest_casters mapping
        eligible_guest_casters = podcast_data.eligible_guest_casters
        if podcast_data.guest_caster_ids is not None:
            eligible_guest_casters = podcast_data.guest_caster_ids

        # F095: Only pass description_llm if it was explicitly provided in the request
        # This allows us to distinguish between "not provided" and "set to None to clear"
        description_llm_value: str | None = None
        description_llm_provided = "description_llm" in podcast_data.model_fields_set
        if description_llm_provided:
            description_llm_value = podcast_data.description_llm

        podcast = await service.update_podcast(
            podcast_id=podcast_id,
            title=podcast_data.title,
            description=podcast_data.description,
            description_llm=description_llm_value if description_llm_provided else None,  # F095
            language_code=podcast_data.language_code,
            target_duration_minutes=podcast_data.target_duration_minutes,
            topic_focus=podcast_data.topic_focus,
            eligible_host_casters=eligible_host_casters,
            eligible_guest_casters=eligible_guest_casters,
            content_area_ids=podcast_data.content_area_ids,
            is_active=podcast_data.is_active,
            # F058: Additional fields for segment editing and scheduling
            segment_mix=podcast_data.segment_mix,
            episode_frequency=podcast_data.episode_frequency,
            publication_schedule=podcast_data.publication_schedule,
        )

        logger.info("api_podcast_updated", podcast_id=podcast_id, user_id=current_user.user_id)

        return PodcastResponse.model_validate(podcast)

    except ValueError as e:
        logger.warning("api_update_podcast_validation_error", error=str(e), podcast_id=podcast_id)
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)) from e


@router.patch(
    "/{podcast_id}/details",
    response_model=PodcastResponse,
    summary="Update podcast details",
    description="Partially update podcast details. Requires editor or owner role.",
)
async def update_podcast_details(
    podcast_id: int,
    podcast_data: PodcastUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PodcastResponse:
    """Partially update podcast details with access check."""
    logger.info("api_update_podcast_details", podcast_id=podcast_id, user_id=current_user.user_id)

    # Check access (editor or owner)
    await get_podcast_with_access_check(
        podcast_id=podcast_id, user=current_user, session=db, required_role="editor"
    )

    service = PodcastService(db)

    # Check if podcast is read-only (due to tier downgrade)
    podcast = await service.get_podcast(podcast_id)
    if podcast and podcast.read_only:
        logger.warning(
            "podcast_readonly_update_blocked", podcast_id=podcast_id, user_id=current_user.user_id
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "PODCAST_READONLY",
                "message": "This podcast is read-only. Upgrade to Pro to unlock editing.",
                "podcast_id": podcast_id,
                "upgrade_required": True,
            },
        )

    try:
        # Handle host_caster_id → eligible_host_casters mapping
        eligible_host_casters = podcast_data.eligible_host_casters
        if podcast_data.host_caster_id is not None:
            eligible_host_casters = [podcast_data.host_caster_id]

        # Handle guest_caster_ids → eligible_guest_casters mapping
        eligible_guest_casters = podcast_data.eligible_guest_casters
        if podcast_data.guest_caster_ids is not None:
            eligible_guest_casters = podcast_data.guest_caster_ids

        # F095: Only pass description_llm if it was explicitly provided in the request
        # This allows us to distinguish between "not provided" and "set to None to clear"
        description_llm_value: str | None = None
        description_llm_provided = "description_llm" in podcast_data.model_fields_set
        if description_llm_provided:
            description_llm_value = podcast_data.description_llm

        podcast = await service.update_podcast(
            podcast_id=podcast_id,
            title=podcast_data.title,
            description=podcast_data.description,
            description_llm=description_llm_value if description_llm_provided else None,  # F095
            language_code=podcast_data.language_code,
            target_duration_minutes=podcast_data.target_duration_minutes,
            topic_focus=podcast_data.topic_focus,
            eligible_host_casters=eligible_host_casters,
            eligible_guest_casters=eligible_guest_casters,
            content_area_ids=podcast_data.content_area_ids,
            is_active=podcast_data.is_active,
            # F058: Additional fields for segment editing and scheduling
            segment_mix=podcast_data.segment_mix,
            episode_frequency=podcast_data.episode_frequency,
            publication_schedule=podcast_data.publication_schedule,
        )

        logger.info(
            "api_podcast_details_updated", podcast_id=podcast_id, user_id=current_user.user_id
        )

        return PodcastResponse.model_validate(podcast)

    except ValueError as e:
        logger.warning(
            "api_update_podcast_details_validation_error", error=str(e), podcast_id=podcast_id
        )
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)) from e


@router.delete(
    "/{podcast_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete podcast",
    description="Soft delete podcast (set is_active=false). Requires owner role.",
)
async def delete_podcast(
    podcast_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Soft delete podcast with access check."""
    logger.info("api_delete_podcast", podcast_id=podcast_id, user_id=current_user.user_id)

    # Check access (owner only)
    await get_podcast_with_access_check(
        podcast_id=podcast_id, user=current_user, session=session, required_role="owner"
    )

    service = PodcastService(session)

    try:
        await service.delete_podcast(podcast_id)

        logger.info("api_podcast_deleted", podcast_id=podcast_id, user_id=current_user.user_id)

    except ValueError as e:
        logger.warning("api_delete_podcast_error", error=str(e), podcast_id=podcast_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e


# F083: Public Library Subscriptions - Owner Stats Endpoints
# NOTE: Must be declared BEFORE /{podcast_id}/stats to avoid route conflict


@router.get(
    "/my-public/stats",
    summary="Get stats for all my public podcasts",
    description="Get aggregate statistics for all public podcasts owned by user (Pro tier)",
)
async def get_my_public_podcasts_stats(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """
    Get statistics for all public podcasts owned by user.

    Pro tier feature that shows aggregate stats across all
    user's public podcasts including subscriber counts and play counts.

    Returns 403 for Free tier users.
    """
    from app.services.podcast_stats_service import PodcastStatsService

    logger.info("get_my_public_podcasts_stats_request", user_id=current_user.user_id)

    # Check if user is on Free tier - return 403 if so
    tier_service = TierService(session)
    user_tier = await tier_service.get_user_tier(current_user.user_id)

    if user_tier == "free":
        logger.info(
            "my_public_stats_denied_free_tier",
            user_id=current_user.user_id,
            tier=user_tier,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "PRO_TIER_REQUIRED",
                "message": "Upgrade to Pro to access podcast analytics.",
                "upgrade_required": True,
            },
        )

    stats_service = PodcastStatsService(session)
    result = await stats_service.get_my_public_podcasts_stats(user_id=current_user.user_id)

    return {
        "items": result["items"],
        "totalSubscribers": result["total_subscribers"],
        "totalPlays": result["total_plays"],
    }


@router.get(
    "/{podcast_id}/stats",
    response_model=PodcastStats,
    summary="Get podcast statistics",
    description="Get podcast statistics (episode count, duration, last episode). Requires viewer access.",
)
async def get_podcast_statistics(
    podcast_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PodcastStats:
    """Get podcast statistics with access check."""
    logger.debug("api_get_podcast_stats", podcast_id=podcast_id, user_id=current_user.user_id)

    # Check access (viewer or higher)
    await get_podcast_with_access_check(
        podcast_id=podcast_id, user=current_user, session=session, required_role="viewer"
    )

    service = PodcastService(session)
    stats = await service.get_podcast_stats(podcast_id)

    return PodcastStats(**stats)


# Collaboration endpoints
@router.post(
    "/{podcast_id}/users",
    status_code=status.HTTP_201_CREATED,
    response_model=UserPodcastResponse,
    summary="Add user to podcast",
    description="Add user as collaborator (owner/editor/viewer). Requires owner role.",
)
async def add_user_to_podcast(
    podcast_id: int,
    user_data: UserPodcastCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserPodcastResponse:
    """Add user to podcast as collaborator."""
    logger.info(
        "api_add_user_to_podcast",
        podcast_id=podcast_id,
        target_user_id=user_data.user_id,
        role=user_data.role,
        current_user_id=current_user.user_id,
    )

    # Check access (owner only)
    await get_podcast_with_access_check(
        podcast_id=podcast_id, user=current_user, session=session, required_role="owner"
    )

    service = PodcastService(session)

    try:
        user_podcast = await service.add_user_to_podcast(
            podcast_id=podcast_id, user_id=user_data.user_id, role=user_data.role
        )

        logger.info(
            "api_user_added_to_podcast",
            podcast_id=podcast_id,
            user_id=user_data.user_id,
            role=user_data.role,
        )

        return UserPodcastResponse.model_validate(user_podcast)

    except ValueError as e:
        logger.warning("api_add_user_validation_error", error=str(e), podcast_id=podcast_id)
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)) from e


@router.delete(
    "/{podcast_id}/users/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove user from podcast",
    description="Remove user's access to podcast. Requires owner role. Cannot remove last owner.",
)
async def remove_user_from_podcast(
    podcast_id: int,
    user_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Remove user from podcast."""
    logger.info(
        "api_remove_user_from_podcast",
        podcast_id=podcast_id,
        target_user_id=user_id,
        current_user_id=current_user.user_id,
    )

    # Check access (owner only)
    await get_podcast_with_access_check(
        podcast_id=podcast_id, user=current_user, session=session, required_role="owner"
    )

    service = PodcastService(session)

    try:
        await service.remove_user_from_podcast(podcast_id=podcast_id, user_id=user_id)

        logger.info("api_user_removed_from_podcast", podcast_id=podcast_id, user_id=user_id)

    except ValueError as e:
        logger.warning(
            "api_remove_user_error", error=str(e), podcast_id=podcast_id, user_id=user_id
        )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.post(
    "/{podcast_id}/classify-articles",
    status_code=status.HTTP_200_OK,
    summary="Classify articles for podcast",
    description="""
    Trigger article classification for a podcast.

    Classifies all unclassified articles from RSS sources associated with this podcast.
    Uses LLM to determine relevance based on podcast topics.
    """,
)
async def classify_articles(
    podcast_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """
    Classify articles for podcast relevance.

    Args:
        podcast_id: Podcast ID to classify articles for
        session: Database session
        current_user: Current authenticated user

    Returns:
        Dict with classification results including counts and costs
    """
    from sqlalchemy import and_, exists, select

    from app.models.associations import PodcastRSSSource
    from app.models.classification import ClassificationJob, RSSArticleClassification
    from app.models.llm import LLMConfiguration
    from app.models.rss import RSSArticle
    from app.services.article_classification_service import ArticleClassificationService

    logger.info(
        "api_classify_articles",
        podcast_id=podcast_id,
        user_id=current_user.user_id,
    )

    # Check podcast access
    await get_podcast_with_access_check(
        podcast_id=podcast_id, user=current_user, session=session, required_role="editor"
    )

    # Get LLM config for classification
    llm_config_query = (
        select(LLMConfiguration)
        .where(
            and_(
                LLMConfiguration.is_active.is_(True),
                LLMConfiguration.usage_context == "classification",
            )
        )
        .order_by(LLMConfiguration.priority.desc())
    )

    llm_config_result = await session.execute(llm_config_query)
    llm_config = llm_config_result.scalars().first()

    if not llm_config:
        logger.error("no_llm_config_for_classification", podcast_id=podcast_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No LLM configuration available for classification",
        )

    # Create classification job
    job = ClassificationJob(
        podcast_id=podcast_id,
        llm_config_id=llm_config.llm_config_id,
        job_type="manual",
        status="running",
    )
    session.add(job)
    await session.commit()
    await session.refresh(job)

    logger.info("classification_job_created", job_id=job.job_id, podcast_id=podcast_id)

    try:
        # Get unclassified articles
        unclassified_query = (
            select(RSSArticle)
            .join(
                PodcastRSSSource,
                RSSArticle.source_id == PodcastRSSSource.rss_id,
            )
            .where(PodcastRSSSource.podcast_id == podcast_id)
            .where(
                ~exists(
                    select(1)
                    .select_from(RSSArticleClassification)
                    .where(
                        and_(
                            RSSArticleClassification.article_id == RSSArticle.article_id,
                            RSSArticleClassification.podcast_id == podcast_id,
                        )
                    )
                )
            )
        )

        result = await session.execute(unclassified_query)
        articles = result.scalars().all()

        job.total_articles = len(articles)
        await session.commit()

        if not articles:
            job.status = "completed"
            job.articles_processed = 0
            await session.commit()

            logger.info(
                "classification_job_no_articles",
                job_id=job.job_id,
                podcast_id=podcast_id,
            )

            return {
                "job_id": job.job_id,
                "status": "completed",
                "classified_count": 0,
                "relevant_count": 0,
                "total_cost_eur": 0.0,
            }

        # Classify each article
        classification_service = ArticleClassificationService(session)
        classified_count = 0
        relevant_count = 0
        total_cost = 0.0

        for article in articles:
            classify_result = await classification_service.classify_article(
                article_id=article.article_id,
                podcast_id=podcast_id,
                llm_config_id=llm_config.llm_config_id,
                job_id=job.job_id,
            )

            if classify_result["status"] == "completed":
                classified_count += 1
                if classify_result.get("is_relevant"):
                    relevant_count += 1
                total_cost += classify_result.get("cost_eur", 0.0)
            elif classify_result["status"] == "skipped":
                classified_count += 1

            job.articles_processed += 1
            await session.commit()

        # Update job status
        job.status = "completed"
        job.articles_classified_relevant = relevant_count
        await session.commit()

        logger.info(
            "classification_job_completed",
            job_id=job.job_id,
            podcast_id=podcast_id,
            classified=classified_count,
            relevant=relevant_count,
            cost_eur=total_cost,
        )

        return {
            "job_id": job.job_id,
            "status": "completed",
            "classified_count": classified_count,
            "relevant_count": relevant_count,
            "total_cost_eur": round(total_cost, 4),
            "llm_usage": {
                "model": llm_config.model_name,
                "provider": llm_config.provider_name,
            },
        }

    except Exception as e:
        logger.exception(
            "classification_job_failed",
            job_id=job.job_id,
            error=str(e),
        )

        job.status = "failed"
        job.error_message = str(e)
        await session.commit()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Classification failed: {str(e)}",
        ) from e


# F056: Podcast owner stats endpoints


@router.get(
    "/{podcast_id}/owner-stats",
    summary="Get detailed podcast stats (owner only)",
    description="Get detailed statistics including subscriber count and play counts. Owner only.",
)
async def get_podcast_owner_stats(
    podcast_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """
    Get detailed podcast statistics for owners.

    Returns subscriber count, play counts, episode count, and average plays.
    Owner only endpoint.
    """
    from app.services.podcast_stats_service import PodcastStatsService

    logger.info(
        "get_podcast_owner_stats_request",
        podcast_id=podcast_id,
        user_id=current_user.user_id,
    )

    stats_service = PodcastStatsService(session)

    try:
        result = await stats_service.get_podcast_stats(
            podcast_id=podcast_id,
            user_id=current_user.user_id,
        )
    except ValueError as e:
        error_msg = str(e).lower()
        if "not found" in error_msg:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
        if "access denied" in error_msg:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e)) from e
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e

    return {
        "podcastId": result["podcast_id"],
        "subscriberCount": result["subscriber_count"],
        "totalPlayCount": result["total_play_count"],
        "episodeCount": result["episode_count"],
        "averagePlaysPerEpisode": result["average_plays_per_episode"],
    }


@router.get(
    "/{podcast_id}/episodes/stats",
    summary="Get episode stats for podcast (owner only)",
    description="Get play statistics for all episodes in a podcast. Owner only.",
)
async def get_podcast_episode_stats(
    podcast_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """
    Get play statistics for all episodes in a podcast.

    Returns episode list with play counts, ordered by episode number.
    Owner only endpoint.
    """
    from app.services.podcast_stats_service import PodcastStatsService

    logger.info(
        "get_podcast_episode_stats_request",
        podcast_id=podcast_id,
        user_id=current_user.user_id,
    )

    stats_service = PodcastStatsService(session)

    try:
        result = await stats_service.get_episode_stats(
            podcast_id=podcast_id,
            user_id=current_user.user_id,
        )
    except ValueError as e:
        error_msg = str(e).lower()
        if "not found" in error_msg:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
        if "access denied" in error_msg:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e)) from e
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e

    return {
        "podcastId": result["podcast_id"],
        "episodes": [
            {
                "episodeId": ep["episode_id"],
                "episodeNumber": ep["episode_number"],
                "title": ep["title"],
                "playCount": ep["play_count"],
                "publicPublishedDate": ep["public_published_date"],
                "audioDurationSeconds": ep["audio_duration_seconds"],
            }
            for ep in result["episodes"]
        ],
    }


@router.get(
    "/{podcast_id}/subscriber-growth",
    summary="Get subscriber growth data (owner only)",
    description="Get daily subscriber growth data for a podcast. Owner only.",
)
async def get_subscriber_growth(
    podcast_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    days: int = Query(30, ge=1, le=365),
) -> dict:
    """
    Get subscriber growth data over time.

    Returns daily new subscriber counts for the specified period.
    Owner only endpoint.
    """
    from app.services.podcast_stats_service import PodcastStatsService

    logger.info(
        "get_subscriber_growth_request",
        podcast_id=podcast_id,
        user_id=current_user.user_id,
        days=days,
    )

    stats_service = PodcastStatsService(session)

    try:
        result = await stats_service.get_subscriber_growth(
            podcast_id=podcast_id,
            user_id=current_user.user_id,
            days=days,
        )
    except ValueError as e:
        error_msg = str(e).lower()
        if "not found" in error_msg:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
        if "access denied" in error_msg:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e)) from e
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e

    return {
        "podcastId": result["podcast_id"],
        "startDate": result["start_date"],
        "endDate": result["end_date"],
        "days": result["days"],
        "data": [
            {"date": item["date"], "newSubscribers": item["new_subscribers"]}
            for item in result["data"]
        ],
    }


@router.get(
    "/{podcast_id}/top-episodes",
    summary="Get top episodes by play count (owner only)",
    description="Get top episodes sorted by play count. Owner only.",
)
async def get_top_episodes(
    podcast_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = Query(10, ge=1, le=50),
) -> dict:
    """
    Get top episodes by play count.

    Returns episodes sorted by play count descending.
    Owner only endpoint.
    """
    from app.services.podcast_stats_service import PodcastStatsService

    logger.info(
        "get_top_episodes_request",
        podcast_id=podcast_id,
        user_id=current_user.user_id,
        limit=limit,
    )

    stats_service = PodcastStatsService(session)

    try:
        result = await stats_service.get_top_episodes(
            podcast_id=podcast_id,
            user_id=current_user.user_id,
            limit=limit,
        )
    except ValueError as e:
        error_msg = str(e).lower()
        if "not found" in error_msg:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
        if "access denied" in error_msg:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e)) from e
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e

    return {
        "podcastId": result["podcast_id"],
        "episodes": [
            {
                "episodeId": ep["episode_id"],
                "episodeNumber": ep["episode_number"],
                "title": ep["title"],
                "playCount": ep["play_count"],
                "publicPublishedDate": ep["public_published_date"],
            }
            for ep in result["episodes"]
        ],
    }
