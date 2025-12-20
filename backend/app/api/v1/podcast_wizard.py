"""
Podcast Creation Wizard API (DD-F004 Phase 3).

Implements all 13 REST API endpoints with authentication and authorization.
"""

from io import BytesIO

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
    status,
)
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.associations import UserPodcast
from app.models.caster import Caster
from app.models.content_area import ContentArea, PodcastContentArea
from app.models.podcast import Podcast
from app.models.user import User
from app.schemas.podcast_wizard import (
    CasterReferenceResponse,
    ContentAreaResponse,
    CoverImageUploadResponse,
    PodcastCreateRequest,
    PodcastListResponse,
    PodcastPublishRequest,
    PodcastResponse,
    PodcastUpdateRequest,
)
from app.services.caster_reference_service import (
    build_caster_response,
    get_all_active_casters,
    get_caster_ref_by_id,
    get_casters_by_content_areas,
    validate_casters_exist,
)
from app.services.config_service import get_default_tts_provider
from app.services.caster_reference_service import (
    get_caster_avatar as get_caster_avatar_bytes,
)
from app.services.caster_reference_service import (
    get_caster_voice_sample as get_caster_voice_sample_bytes,
)
from app.services.cover_image_service import (
    decode_base64_image,
    encode_image_to_base64,
    get_default_podcast_logo,
    validate_cover_image,
)
from app.services.episode_scheduling_service import EpisodeSchedulingService

router = APIRouter(prefix="/podcasts", tags=["podcast-wizard"])


# ========== Cover Image Endpoints ==========

@router.post("/upload-cover", response_model=CoverImageUploadResponse)
async def upload_cover_image(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Upload and validate cover image, return base64 data URL for preview"""
    contents = await file.read()
    content_type = file.content_type

    # Validate
    await validate_cover_image(db, contents, content_type)

    # Encode to base64 for preview
    data_url = encode_image_to_base64(contents, content_type)

    return CoverImageUploadResponse(
        url=data_url,
        contentType=content_type,
        sizeBytes=len(contents)
    )


@router.get("/{podcast_id}/cover")
async def get_podcast_cover(
    podcast_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Stream podcast cover image.

    This endpoint uses NextAuth authentication. For private podcasts, only owners
    can view the cover. For public podcasts, anyone can view the cover.
    If no custom cover exists, returns the default PodForger logo.

    Note: Frontend should proxy this through Next.js API routes to ensure
    cookies are sent correctly for cross-origin requests.
    """
    from app.api.dependencies import get_optional_current_user

    # Get optional user (may be None for unauthenticated requests)
    # Uses hybrid authentication supporting both NextAuth cookies AND Bearer tokens
    # This is needed because the frontend proxy sends Bearer token (not cookies)
    current_user = await get_optional_current_user(request, db)

    result = await db.execute(
        select(Podcast).where(
            Podcast.podcast_id == podcast_id,
            Podcast.status != 'deleted'
        )
    )
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(404, "Podcast not found")

    # Authorization: For private podcasts, must be authenticated and be the owner
    if not podcast.is_public:
        if current_user is None or podcast.user_id != current_user.user_id:
            # Return default logo instead of 403 for better UX with img tags
            image_bytes, content_type = get_default_podcast_logo()
            return StreamingResponse(
                BytesIO(image_bytes),
                media_type=content_type,
                headers={"Cache-Control": "public, max-age=604800"}
            )

    if not podcast.cover_image:
        # Return default PodForger logo when no custom cover
        image_bytes, content_type = get_default_podcast_logo()
        return StreamingResponse(
            BytesIO(image_bytes),
            media_type=content_type,
            headers={"Cache-Control": "public, max-age=604800"}
        )

    return StreamingResponse(
        BytesIO(podcast.cover_image),
        media_type=podcast.cover_image_content_type or "image/jpeg",
        headers={
            "Cache-Control": "public, max-age=86400",
            "Content-Length": str(len(podcast.cover_image))
        }
    )


@router.get("/placeholder-cover")
async def get_placeholder_cover():
    """Return default PodForger logo as placeholder cover image"""
    image_bytes, content_type = get_default_podcast_logo()

    return StreamingResponse(
        BytesIO(image_bytes),
        media_type=content_type,
        headers={"Cache-Control": "public, max-age=604800"}
    )


# ========== Podcast CRUD Endpoints ==========

@router.post("", response_model=PodcastResponse, status_code=status.HTTP_201_CREATED)
async def create_podcast(
    request: PodcastCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create new podcast from wizard data"""
    # Validate casters exist
    all_caster_ids = [request.hostCasterId] + request.guestCasterIds
    if not await validate_casters_exist(db, all_caster_ids):
        raise HTTPException(404, "One or more caster references not found")

    # Validate content areas exist
    result = await db.execute(
        select(func.count())
        .select_from(ContentArea)
        .where(
            ContentArea.content_area_id.in_(request.contentAreaIds),
            ContentArea.is_active == True
        )
    )
    if result.scalar() != len(request.contentAreaIds):
        raise HTTPException(404, "One or more content areas not found")

    # Decode cover image if provided
    cover_image_bytes = None
    cover_image_type = None
    if request.coverImageData:
        cover_image_bytes, cover_image_type = decode_base64_image(request.coverImageData)
        await validate_cover_image(db, cover_image_bytes, cover_image_type)

    # Get the default TTS provider from configuration
    default_tts_provider = await get_default_tts_provider(db)

    # Create podcast
    podcast = Podcast(
        user_id=current_user.user_id,
        title=request.title,
        description=request.description,
        language_code=request.language,
        cover_image=cover_image_bytes,
        cover_image_content_type=cover_image_type,
        target_duration_minutes=request.targetDurationMinutes,
        segment_mix=request.segmentMix.model_dump(),
        episode_frequency=request.episodeFrequency,
        publication_schedule=request.publicationSchedule.model_dump() if request.publicationSchedule else None,
        eligible_host_casters=[request.hostCasterId],
        eligible_guest_casters=request.guestCasterIds,
        tts_provider=default_tts_provider,
        status='active',
        is_public=False,
        is_active=True
    )
    db.add(podcast)
    await db.flush()

    # Create caster instances
    await create_podcast_casters(
        db, podcast, request.hostCasterId, request.guestCasterIds, default_tts_provider
    )

    # Link content areas
    for content_area_id in request.contentAreaIds:
        link = PodcastContentArea(
            podcast_id=podcast.podcast_id,
            content_area_id=content_area_id
        )
        db.add(link)

    # Grant creator owner role
    from app.models.associations import UserPodcast
    user_podcast = UserPodcast(
        user_id=current_user.user_id,
        podcast_id=podcast.podcast_id,
        role='owner'
    )
    db.add(user_podcast)

    await db.commit()
    await db.refresh(podcast)

    # Create episode schedules if not manual (Phase 4)
    if request.episodeFrequency != 'manual' and request.publicationSchedule:
        scheduling_service = EpisodeSchedulingService(db)
        schedule_ids = await scheduling_service.create_episode_schedules(
            podcast_id=podcast.podcast_id,
            episode_frequency=request.episodeFrequency,
            publication_schedule=request.publicationSchedule.model_dump()
        )
        # Note: Using print for logging since logger not imported
        # In production, import structlog.get_logger
        print(f"Created schedules {schedule_ids} for podcast {podcast.podcast_id}")

    return await build_podcast_response(db, podcast)


@router.get("", response_model=PodcastListResponse)
async def list_podcasts(
    page: int = Query(1, ge=1),
    pageSize: int = Query(20, ge=1, le=100),
    status: str | None = Query(None, pattern="^(active|archived)$"),
    isPublic: bool | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List podcasts for current user with pagination"""
    # Use user_podcasts association table to find podcasts owned by the user
    # Never return deleted podcasts
    query = select(Podcast).join(
        UserPodcast, Podcast.podcast_id == UserPodcast.podcast_id
    ).where(
        UserPodcast.user_id == current_user.user_id,
        Podcast.status != 'deleted'
    )

    if status:
        query = query.where(Podcast.status == status)
    if isPublic is not None:
        query = query.where(Podcast.is_public == isPublic)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_count = await db.scalar(count_query)

    # Paginate with eager loading to prevent N+1 queries
    offset = (page - 1) * pageSize
    query = query.options(selectinload(Podcast.content_areas)).offset(offset).limit(pageSize).order_by(Podcast.created_date.desc())

    result = await db.execute(query)
    podcasts = result.scalars().all()

    items = [await build_podcast_response(db, p) for p in podcasts]

    return PodcastListResponse(
        items=items,
        totalCount=total_count,
        page=page,
        pageSize=pageSize,
        totalPages=(total_count + pageSize - 1) // pageSize
    )


# ========== Content Area Endpoints ==========

@router.get("/content-areas", response_model=list[ContentAreaResponse])
async def list_content_areas(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List all active content areas"""
    result = await db.execute(
        select(ContentArea)
        .where(ContentArea.is_active == True)
        .order_by(ContentArea.display_order, ContentArea.name)
    )
    content_areas = result.scalars().all()

    return [ContentAreaResponse.model_validate(ca) for ca in content_areas]


# ========== Caster Reference Endpoints ==========

@router.get("/casters/references", response_model=list[CasterReferenceResponse])
async def list_caster_references(
    contentAreaSlugs: list[str] | None = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """List caster references, optionally filtered by content areas (PUBLIC endpoint)"""
    if contentAreaSlugs:
        casters = await get_casters_by_content_areas(db, contentAreaSlugs)
    else:
        casters = await get_all_active_casters(db)

    base_url = "/api/v1/podcasts"
    return [build_caster_response(c, base_url) for c in casters]


@router.get("/casters/references/{caster_ref_id}/avatar")
async def get_caster_avatar(
    caster_ref_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Stream caster avatar image (PUBLIC endpoint)"""
    try:
        avatar_bytes, content_type = await get_caster_avatar_bytes(db, caster_ref_id)
    except ValueError as e:
        raise HTTPException(404, str(e))

    return StreamingResponse(
        BytesIO(avatar_bytes),
        media_type=content_type,
        headers={"Cache-Control": "public, max-age=86400"}
    )


@router.get("/casters/references/{caster_ref_id}/voice-sample")
async def get_caster_voice_sample(
    caster_ref_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Stream caster voice sample audio (PUBLIC endpoint)"""
    try:
        sample_bytes, content_type = await get_caster_voice_sample_bytes(db, caster_ref_id)
    except ValueError as e:
        raise HTTPException(404, str(e))

    return StreamingResponse(
        BytesIO(sample_bytes),
        media_type=content_type,
        headers={"Cache-Control": "public, max-age=86400"}
    )


# ========== Podcast Detail & Update Endpoints ==========

@router.get("/{podcast_id}", response_model=PodcastResponse)
async def get_podcast(
    podcast_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get podcast details by ID"""
    podcast = await get_podcast_or_404(db, podcast_id, current_user.user_id)
    return await build_podcast_response(db, podcast)


@router.patch("/{podcast_id}", response_model=PodcastResponse)
async def update_podcast(
    podcast_id: int,
    request: PodcastUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Partial update of podcast"""
    podcast = await get_podcast_or_404(db, podcast_id, current_user.user_id)

    # Update fields if provided
    if request.title is not None:
        podcast.title = request.title
    if request.description is not None:
        podcast.description = request.description
    if request.language is not None:
        podcast.language_code = request.language
    if request.targetDurationMinutes is not None:
        podcast.target_duration_minutes = request.targetDurationMinutes
    if request.segmentMix is not None:
        podcast.segment_mix = request.segmentMix.model_dump()
    if request.episodeFrequency is not None:
        podcast.episode_frequency = request.episodeFrequency
    if request.publicationSchedule is not None:
        podcast.publication_schedule = request.publicationSchedule.model_dump()
    if request.coverImageData is not None:
        cover_bytes, cover_type = decode_base64_image(request.coverImageData)
        await validate_cover_image(db, cover_bytes, cover_type)
        podcast.cover_image = cover_bytes
        podcast.cover_image_content_type = cover_type
    if request.hostCasterId is not None:
        podcast.eligible_host_casters = [request.hostCasterId]
    if request.guestCasterIds is not None:
        podcast.eligible_guest_casters = request.guestCasterIds
    if request.contentAreaIds is not None:
        # Delete existing links
        await db.execute(
            select(PodcastContentArea).where(PodcastContentArea.podcast_id == podcast_id)
        )
        # Create new links
        for content_area_id in request.contentAreaIds:
            link = PodcastContentArea(
                podcast_id=podcast_id,
                content_area_id=content_area_id
            )
            db.add(link)

    await db.commit()
    await db.refresh(podcast)

    # Update episode schedules if frequency or schedule changed (Phase 4)
    if request.episodeFrequency is not None or request.publicationSchedule is not None:
        scheduling_service = EpisodeSchedulingService(db)

        # Get current values (use updated if provided, otherwise use existing)
        current_frequency = request.episodeFrequency if request.episodeFrequency is not None else podcast.episode_frequency
        current_schedule = request.publicationSchedule.model_dump() if request.publicationSchedule is not None else podcast.publication_schedule

        # Update schedules (delete old, create new)
        schedule_ids = await scheduling_service.update_episode_schedules(
            podcast_id=podcast.podcast_id,
            episode_frequency=current_frequency,
            publication_schedule=current_schedule
        )
        print(f"Updated schedules for podcast {podcast.podcast_id}: {schedule_ids}")

    return await build_podcast_response(db, podcast)


@router.delete("/{podcast_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_podcast(
    podcast_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Soft delete podcast (archive)"""
    podcast = await get_podcast_or_404(db, podcast_id, current_user.user_id)

    podcast.status = 'archived'
    podcast.is_public = False
    podcast.archived_at = func.now()

    await db.commit()

    # Delete all episode schedules (Phase 4)
    scheduling_service = EpisodeSchedulingService(db)
    deleted_count = await scheduling_service.delete_episode_schedules(podcast_id)
    print(f"Deleted {deleted_count} schedules for archived podcast {podcast_id}")

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch("/{podcast_id}/publish", response_model=PodcastResponse)
async def publish_podcast(
    podcast_id: int,
    request: PodcastPublishRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Toggle podcast public/private status"""
    podcast = await get_podcast_or_404(db, podcast_id, current_user.user_id)

    if podcast.status == 'archived':
        raise HTTPException(400, "Cannot publish archived podcast")

    podcast.is_public = request.isPublic
    await db.commit()
    await db.refresh(podcast)

    return await build_podcast_response(db, podcast)


# ========== Helper Functions ==========

async def get_podcast_or_404(db: AsyncSession, podcast_id: int, user_id: int) -> Podcast:
    """Get podcast or raise 404, verify ownership via user_podcasts association.

    Deleted podcasts are not returned.
    """
    # First get the podcast (exclude deleted)
    result = await db.execute(
        select(Podcast).where(
            Podcast.podcast_id == podcast_id,
            Podcast.status != 'deleted'
        )
    )
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(404, "Podcast not found")

    # Check ownership via user_podcasts association table
    ownership_result = await db.execute(
        select(UserPodcast).where(
            UserPodcast.podcast_id == podcast_id,
            UserPodcast.user_id == user_id
        )
    )
    ownership = ownership_result.scalar_one_or_none()

    if not ownership:
        raise HTTPException(403, "Not authorized to access this podcast")

    return podcast


async def build_podcast_response(db: AsyncSession, podcast: Podcast) -> PodcastResponse:
    """Build PodcastResponse from Podcast model with optimized content area loading"""
    from app.models.episode import Episode
    from app.schemas.podcast_wizard import EpisodeStats

    host_caster_id = podcast.eligible_host_casters[0] if podcast.eligible_host_casters else None
    guest_caster_ids = podcast.eligible_guest_casters or []

    # Add cache-busting parameter using updated_at timestamp
    cache_buster = int(podcast.updated_at.timestamp()) if podcast.updated_at else ""
    cover_image_url = f"/api/v1/podcasts/{podcast.podcast_id}/cover?v={cache_buster}"

    # Get content area IDs - use eager loaded relationship if available to prevent N+1
    from sqlalchemy.inspection import inspect

    # Check if content_areas relationship is already loaded
    state = inspect(podcast)
    if 'content_areas' in state.unloaded:
        # Not loaded - fetch explicitly
        result = await db.execute(
            select(PodcastContentArea.content_area_id)
            .where(PodcastContentArea.podcast_id == podcast.podcast_id)
        )
        content_area_ids = [row[0] for row in result.all()]
    else:
        # Already loaded - use the relationship
        content_area_ids = [ca.content_area_id for ca in podcast.content_areas]

    # Get episode statistics
    stats_query = select(func.count(Episode.episode_id)).where(
        Episode.podcast_id == podcast.podcast_id,
        Episode.status == 'completed'
    )
    completed_result = await db.execute(stats_query)
    completed_count = completed_result.scalar() or 0

    # Get count of public episodes (completed AND is_public=true)
    public_query = select(func.count(Episode.episode_id)).where(
        Episode.podcast_id == podcast.podcast_id,
        Episode.status == 'completed',
        Episode.is_public == True  # noqa: E712
    )
    public_result = await db.execute(public_query)
    public_count = public_result.scalar() or 0

    # Get last completed episode date
    last_episode_query = select(Episode.completed_date).where(
        Episode.podcast_id == podcast.podcast_id,
        Episode.status == 'completed'
    ).order_by(Episode.completed_date.desc()).limit(1)
    last_date_result = await db.execute(last_episode_query)
    last_date = last_date_result.scalar()

    episode_stats = EpisodeStats(
        total=completed_count,
        published=completed_count,
        publicCount=public_count,
        draft=0,
        generating=0,
        lastGeneratedDate=last_date.isoformat() if last_date else None
    )

    return PodcastResponse(
        podcastId=podcast.podcast_id,
        userId=podcast.user_id,
        title=podcast.title,
        description=podcast.description,
        language=podcast.language_code,
        coverImageUrl=cover_image_url,
        status=podcast.status,
        isPublic=podcast.is_public,
        targetDurationMinutes=podcast.target_duration_minutes,
        segmentMix=podcast.segment_mix,
        episodeFrequency=podcast.episode_frequency,
        publicationSchedule=podcast.publication_schedule,
        hostCasterId=host_caster_id,
        guestCasterIds=guest_caster_ids,
        contentAreaIds=content_area_ids,
        episodeStats=episode_stats,
        isActive=podcast.is_active,
        createdDate=podcast.created_date,
        archivedAt=podcast.archived_at
    )


async def create_podcast_casters(
    db: AsyncSession,
    podcast: Podcast,
    host_ref_id: int,
    guest_ref_ids: list[int],
    tts_provider: str = "chatterbox"
) -> None:
    """Create Caster instances for podcast from caster references.

    Args:
        db: Database session
        podcast: The podcast to create casters for
        host_ref_id: Reference ID for the host caster
        guest_ref_ids: Reference IDs for guest casters
        tts_provider: TTS provider to use for voice generation (from config)
    """
    # Create host caster
    host_ref = await get_caster_ref_by_id(db, host_ref_id)
    host_caster = Caster(
        podcast_id=podcast.podcast_id,
        caster_ref_id=host_ref_id,
        caster_name=host_ref.caster_name,
        caster_bio=host_ref.caster_bio,
        role='host',
        personality_traits=host_ref.personality_traits,
        expertise_areas=host_ref.expertise_areas,
        voice_provider=tts_provider,
        voice_filename=host_ref.voice_filename,
        language_code=host_ref.language_code,
        is_active=True
    )
    db.add(host_caster)

    # Create guest casters
    for guest_ref_id in guest_ref_ids:
        guest_ref = await get_caster_ref_by_id(db, guest_ref_id)
        guest_caster = Caster(
            podcast_id=podcast.podcast_id,
            caster_ref_id=guest_ref_id,
            caster_name=guest_ref.caster_name,
            caster_bio=guest_ref.caster_bio,
            role='guest',
            personality_traits=guest_ref.personality_traits,
            expertise_areas=guest_ref.expertise_areas,
            voice_provider=tts_provider,
            voice_filename=guest_ref.voice_filename,
            language_code=guest_ref.language_code,
            is_active=True
        )
        db.add(guest_caster)
