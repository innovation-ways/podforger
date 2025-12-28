"""
F058 - Enhanced Podcast View API endpoints.

Provides REST API for enhanced podcast management, cover images, voice samples,
episode segments, sharing, and archiving.
"""

import structlog
from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import (
    get_current_user,
    require_caster_viewer,
    require_episode_editor,
    require_episode_owner,
    require_episode_viewer,
    require_podcast_editor,
    require_podcast_owner,
    require_podcast_viewer,
    require_segment_viewer,
)
from app.core.database import get_db
from app.models.user import User
from app.schemas.f058 import (
    EnhancedPodcastDetailResponse,
    EpisodeMetadataUpdateRequest,
    EpisodeShareResponse,
    PodcastUpdateRequest,
    SegmentResponse,
)
from app.schemas.podcast import PodcastResponse
from app.services.caster_service import CasterService
from app.services.cover_image_service import ImageTooLargeError, InvalidImageError
from app.services.episode_service import EpisodeService
from app.services.podcast_service import PodcastService
from app.services.segment_service import SegmentService

logger = structlog.get_logger()

router = APIRouter(tags=["f058-enhanced-podcast-view"])


# ========== Podcast Endpoints ==========


@router.get(
    "/api/v1/podcasts/{podcast_id}",
    response_model=EnhancedPodcastDetailResponse,
    summary="Get enhanced podcast detail",
    description="Get podcast with eager-loaded casters, content areas, and statistics (F058)",
)
async def get_enhanced_podcast_detail(
    podcast_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: User = Depends(require_podcast_viewer),
) -> EnhancedPodcastDetailResponse:
    """Get enhanced podcast detail with all related data."""
    service = PodcastService(session)

    try:
        detail = await service.get_enhanced_detail(podcast_id)

        # Map to response schema
        podcast = detail["podcast"]

        # Generate cover image URL if podcast has cover image data
        # Include updated_at timestamp as cache-busting parameter
        cover_image_url = None
        if podcast.cover_image is not None:
            # Use updated_at timestamp for cache busting (Unix timestamp)
            cache_buster = int(podcast.updated_at.timestamp()) if podcast.updated_at else ""
            cover_image_url = f"/api/v1/podcasts/{podcast.podcast_id}/cover?v={cache_buster}"

        return EnhancedPodcastDetailResponse(
            podcast_id=podcast.podcast_id,
            title=podcast.title,
            description=podcast.description,
            language_code=podcast.language_code,
            episode_frequency=podcast.episode_frequency,
            publication_schedule=podcast.publication_schedule,
            casters=[
                {
                    "caster_id": c.caster_id,
                    "caster_name": c.caster_name,
                    "role": c.role,
                    "language_code": c.language_code,
                }
                for c in detail["casters"]
            ],
            content_areas=[
                {
                    "area_id": ca.area_id,
                    "area_name": ca.area_name,
                    "area_description": ca.area_description,
                }
                for ca in detail["content_areas"]
            ],
            stats=detail["stats"],
            cover_image_url=cover_image_url,
        )
    except ValueError as e:
        logger.warning("podcast_not_found", podcast_id=podcast_id, error=str(e))
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e


@router.put(
    "/api/v1/podcasts/{podcast_id}",
    response_model=PodcastResponse,
    summary="Update podcast",
    description="Update podcast with publication schedule and content area validation (F058)",
)
async def update_podcast(
    podcast_id: int,
    request: PodcastUpdateRequest,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: User = Depends(require_podcast_editor),
) -> PodcastResponse:
    """Update podcast configuration."""
    service = PodcastService(session)

    try:
        podcast = await service.update_podcast(
            podcast_id=podcast_id,
            title=request.title,
            description=request.description,
            episode_frequency=request.episode_frequency,
            publication_schedule=request.publication_schedule,
            content_area_ids=request.content_area_ids,
            target_duration_minutes=request.target_duration_minutes,
            segment_mix=request.segment_mix,
            eligible_host_casters=[request.host_caster_id] if request.host_caster_id else None,
            eligible_guest_casters=request.guest_caster_ids,
        )

        return PodcastResponse.model_validate(podcast)
    except ValueError as e:
        logger.warning("podcast_update_failed", podcast_id=podcast_id, error=str(e))
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.post(
    "/api/v1/podcasts/{podcast_id}/cover",
    status_code=status.HTTP_201_CREATED,
    summary="Upload podcast cover image",
    description="Upload cover image with optional crop parameters (F058)",
)
async def upload_cover_image(
    podcast_id: int,
    file: UploadFile = File(...),
    crop_x: int | None = Query(None),
    crop_y: int | None = Query(None),
    crop_width: int | None = Query(None),
    crop_height: int | None = Query(None),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: User = Depends(require_podcast_editor),
) -> dict:
    """Upload cover image with validation and optional cropping."""
    service = PodcastService(session)

    # Validate content type
    if file.content_type not in ["image/jpeg", "image/png", "image/webp"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid content type: {file.content_type}. Must be image/jpeg, image/png, or image/webp",
        )

    # Read file bytes
    image_bytes = await file.read()

    try:
        await service.upload_cover_image(
            podcast_id=podcast_id,
            image_bytes=image_bytes,
            content_type=file.content_type,
            crop_x=crop_x,
            crop_y=crop_y,
            crop_width=crop_width,
            crop_height=crop_height,
        )

        logger.info("cover_image_uploaded", podcast_id=podcast_id, size=len(image_bytes))
        return {"message": "Cover image uploaded successfully"}

    except InvalidImageError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    except ImageTooLargeError as e:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=str(e)
        ) from e
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e


@router.get(
    "/api/v1/podcasts/{podcast_id}/cover",
    summary="Get podcast cover image",
    description="Retrieve podcast cover image as binary data (F058)",
    response_class=Response,
)
async def get_cover_image(
    podcast_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: User = Depends(require_podcast_viewer),
) -> Response:
    """Stream podcast cover image."""
    service = PodcastService(session)

    try:
        image_bytes, content_type = await service.get_cover_image(podcast_id)

        return Response(
            content=image_bytes,
            media_type=content_type,
            headers={
                "Content-Disposition": f"inline; filename=podcast_{podcast_id}_cover.jpg",
                "Cache-Control": "public, max-age=86400",  # Cache for 24 hours
            },
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e


@router.delete(
    "/api/v1/podcasts/{podcast_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Archive podcast",
    description="Soft delete podcast by setting is_active=false (F058)",
)
async def archive_podcast(
    podcast_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: User = Depends(require_podcast_owner),
) -> None:
    """Archive (soft delete) podcast."""
    service = PodcastService(session)

    try:
        await service.delete_podcast(podcast_id)
        logger.info("podcast_archived", podcast_id=podcast_id, user_id=current_user.user_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e


# ========== Caster Endpoints ==========


@router.get(
    "/api/v1/casters/{caster_id}/voice-sample",
    summary="Get caster voice sample",
    description="Stream caster voice sample with CasterRef fallback (F058)",
    response_class=Response,
)
async def get_voice_sample(
    caster_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: User = Depends(require_caster_viewer),
) -> Response:
    """Stream caster voice sample audio."""
    service = CasterService(session, voice_service=None)

    try:
        sample_bytes, content_type = await service.get_voice_sample(caster_id)

        return Response(
            content=sample_bytes,
            media_type=content_type,
            headers={
                "Content-Disposition": f"inline; filename=caster_{caster_id}_voice_sample.wav",
                "Cache-Control": "public, max-age=3600",  # Cache for 1 hour
            },
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e


# ========== Episode Endpoints ==========


@router.get(
    "/api/v1/episodes/{episode_id}/segments",
    response_model=list[SegmentResponse],
    summary="Get episode segments",
    description="Get all segments for an episode with audio paths (F058)",
)
async def get_episode_segments(
    episode_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: User = Depends(require_episode_viewer),
) -> list[SegmentResponse]:
    """Get all segments for an episode."""
    service = EpisodeService(session)

    try:
        segments = await service.get_episode_segments(episode_id)
        return [SegmentResponse.model_validate(s) for s in segments]
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e


@router.patch(
    "/api/v1/episodes/{episode_id}/metadata",
    summary="Update episode metadata",
    description="Update episode title and/or description (F058)",
)
async def update_episode_metadata(
    episode_id: int,
    request: EpisodeMetadataUpdateRequest,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: User = Depends(require_episode_editor),
) -> dict:
    """Update episode metadata."""
    service = EpisodeService(session)

    try:
        episode = await service.update_episode_metadata(
            episode_id=episode_id, title=request.title, description=request.description
        )

        return {
            "episode_id": episode.episode_id,
            "title": episode.title,
            "description": episode.description,
        }
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e


@router.post(
    "/api/v1/episodes/{episode_id}/share",
    response_model=EpisodeShareResponse,
    summary="Generate episode share token",
    description="Generate JWT token for episode sharing (F058)",
)
async def generate_share_token(
    episode_id: int,
    expires_hours: int = Query(72, description="Token expiry in hours"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: User = Depends(require_episode_viewer),
) -> EpisodeShareResponse:
    """Generate share token for episode."""
    service = EpisodeService(session)

    try:
        token = await service.generate_share_token(episode_id, expires_hours=expires_hours)

        return EpisodeShareResponse(token=token, expires_hours=expires_hours)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e


@router.delete(
    "/api/v1/episodes/{episode_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Archive episode",
    description="Soft delete episode by setting is_active=false (F058)",
)
async def archive_episode(
    episode_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: User = Depends(require_episode_owner),
) -> None:
    """Archive (soft delete) episode."""
    service = EpisodeService(session)

    try:
        await service.delete_episode(episode_id)
        logger.info("episode_archived", episode_id=episode_id, user_id=current_user.user_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e


# ========== Segment Endpoints ==========


@router.get(
    "/api/v1/segments/{segment_id}/audio",
    summary="Stream segment audio",
    description="Stream audio file for a specific segment (F058)",
    response_class=Response,
)
async def stream_segment_audio(
    segment_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: User = Depends(require_segment_viewer),
) -> Response:
    """Stream segment audio file."""
    service = SegmentService(session)

    try:
        audio_bytes, content_type = await service.get_segment_audio(segment_id)

        return Response(
            content=audio_bytes,
            media_type=content_type,
            headers={
                "Content-Disposition": f"inline; filename=segment_{segment_id}.mp3",
                "Accept-Ranges": "bytes",
                "Cache-Control": "public, max-age=3600",  # Cache for 1 hour
            },
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    except FileNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
