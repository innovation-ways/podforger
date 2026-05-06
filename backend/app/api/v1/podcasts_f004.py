"""
Enhanced podcast management API endpoints for DD-F004.

Includes content areas, cover image upload, and status management.
"""

import uuid
from pathlib import Path

import sqlalchemy as sa
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.content_area import PodcastContentArea
from app.models.podcast import Podcast
from app.models.user import User
from app.schemas.podcast_f004 import (
    CoverImageUploadResponse,
    EpisodeStats,
    PodcastCreateRequest,
    PodcastDetailResponse,
    PodcastResponseF004,
    PodcastStatusUpdate,
    PodcastUpdateRequest,
)

router = APIRouter(
    prefix="/podcasts",
    tags=["podcasts-f004"],
    responses={404: {"description": "Not found"}},
)


async def upload_podcast_cover(contents: bytes, content_type: str, user_id: int) -> str:
    """
    Upload podcast cover image to storage.

    For now, saves to local filesystem. Can be extended to use S3 or other cloud storage.
    """
    from app.core.config import settings

    # Create uploads directory if it doesn't exist
    upload_dir = Path(settings.UPLOAD_DIR) / "covers"
    upload_dir.mkdir(parents=True, exist_ok=True)

    # Generate unique filename
    ext = content_type.split("/")[-1].replace("jpeg", "jpg")
    filename = f"{user_id}_{uuid.uuid4()}.{ext}"
    filepath = upload_dir / filename

    # Save file
    with open(filepath, "wb") as f:
        f.write(contents)

    # Return URL (relative path for now, can be full URL in production)
    return f"/uploads/covers/{filename}"


@router.post("/upload-cover", response_model=CoverImageUploadResponse)
async def upload_cover_image(
    file: UploadFile = File(...), current_user: User = Depends(get_current_user)
) -> CoverImageUploadResponse:
    """
    Upload podcast cover image and return URL.

    Validates file type and size before uploading.
    """
    # Validate file type
    if file.content_type not in ["image/jpeg", "image/png", "image/webp"]:
        raise HTTPException(status_code=400, detail="File must be JPEG, PNG, or WebP")

    # Read file contents
    contents = await file.read()

    # Validate file size (5MB max)
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File must be less than 5MB")

    # Upload to storage
    url = await upload_podcast_cover(contents, file.content_type, current_user.id)

    return CoverImageUploadResponse(url=url)


@router.post("", response_model=PodcastResponseF004, status_code=status.HTTP_201_CREATED)
async def create_podcast(
    podcast_data: PodcastCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Podcast:
    """
    Create new podcast with content areas.

    Validates content area count and title uniqueness.
    """
    # Validate content area count (1-5)
    if len(podcast_data.content_area_ids) < 1 or len(podcast_data.content_area_ids) > 5:
        raise HTTPException(status_code=422, detail="Must select between 1 and 5 content areas")

    # Validate unique title per user
    stmt = select(Podcast).where(
        Podcast.user_id == current_user.id, Podcast.title == podcast_data.title
    )
    existing = await db.execute(stmt)
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=422, detail="You already have a podcast with this title")

    # Create podcast
    podcast = Podcast(
        user_id=current_user.id,
        title=podcast_data.title,
        description=podcast_data.description,
        language_code=podcast_data.language,
        cover_image_url=podcast_data.cover_image_url,
        target_duration_minutes=podcast_data.target_duration_minutes,
        status=podcast_data.status,
        # Store structured data as JSON in database
        eligible_host_casters=[podcast_data.host_caster_id] if podcast_data.host_caster_id else [],
        eligible_guest_casters=podcast_data.guest_caster_ids
        if podcast_data.guest_caster_ids
        else [],
    )

    db.add(podcast)
    await db.flush()

    # Add content areas
    for content_area_id in podcast_data.content_area_ids:
        pca = PodcastContentArea(podcast_id=podcast.podcast_id, content_area_id=content_area_id)
        db.add(pca)

    await db.commit()

    # Load relationships
    stmt = (
        select(Podcast)
        .where(Podcast.podcast_id == podcast.podcast_id)
        .options(selectinload(Podcast.content_areas))
    )
    result = await db.execute(stmt)
    podcast = result.scalar_one()

    return podcast


@router.get("", response_model=list[PodcastResponseF004])
async def get_podcasts(
    status: str | None = Query(None, description="Filter by status (active/archived)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Podcast]:
    """
    Get all user's podcasts with optional status filter.

    Deleted podcasts are never returned.
    """
    stmt = (
        select(Podcast)
        .where(Podcast.user_id == current_user.id, Podcast.status != "deleted")
        .options(selectinload(Podcast.content_areas))
    )

    if status:
        stmt = stmt.where(Podcast.status == status)

    stmt = stmt.order_by(Podcast.created_date.desc())

    result = await db.execute(stmt)
    podcasts = result.scalars().all()

    return list(podcasts)


@router.get("/{podcast_id}", response_model=PodcastDetailResponse)
async def get_podcast(
    podcast_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PodcastDetailResponse:
    """
    Get single podcast with full details including episode statistics.

    Deleted podcasts return 404.
    """
    stmt = (
        select(Podcast)
        .where(
            Podcast.podcast_id == podcast_id,
            Podcast.user_id == current_user.id,
            Podcast.status != "deleted",
        )
        .options(selectinload(Podcast.content_areas))
    )

    result = await db.execute(stmt)
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(status_code=404, detail="Podcast not found")

    # Get episode statistics
    episode_stats = await get_podcast_episode_stats(db, podcast_id)

    # Convert to response model
    response_data = {
        **podcast.__dict__,
        "episode_stats": episode_stats,
        # Map arrays to expected fields
        "host_caster_id": podcast.eligible_host_casters[0]
        if podcast.eligible_host_casters
        else None,
        "guest_caster_ids": podcast.eligible_guest_casters or [],
    }

    return PodcastDetailResponse(**response_data)


@router.put("/{podcast_id}", response_model=PodcastResponseF004)
async def update_podcast(
    podcast_id: int,
    podcast_data: PodcastUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Podcast:
    """
    Update existing podcast.

    Deleted podcasts cannot be updated.
    """
    stmt = select(Podcast).where(
        Podcast.podcast_id == podcast_id,
        Podcast.user_id == current_user.id,
        Podcast.status != "deleted",
    )
    result = await db.execute(stmt)
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(status_code=404, detail="Podcast not found")

    # Update fields
    update_data = podcast_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        if field == "content_area_ids":
            continue  # Handle separately
        elif field == "host_caster_id":
            podcast.eligible_host_casters = [value] if value else []
        elif field == "guest_caster_ids":
            podcast.eligible_guest_casters = value or []
        elif field == "language":
            podcast.language_code = value
        else:
            setattr(podcast, field, value)

    # Update content areas if provided
    if podcast_data.content_area_ids is not None:
        # Validate count
        if len(podcast_data.content_area_ids) < 1 or len(podcast_data.content_area_ids) > 5:
            raise HTTPException(status_code=422, detail="Must select between 1 and 5 content areas")

        # Delete existing associations
        await db.execute(
            delete(PodcastContentArea).where(PodcastContentArea.podcast_id == podcast_id)
        )

        # Add new associations
        for content_area_id in podcast_data.content_area_ids:
            pca = PodcastContentArea(podcast_id=podcast_id, content_area_id=content_area_id)
            db.add(pca)

    await db.commit()

    # Reload with relationships
    reload_stmt = (
        select(Podcast)
        .where(Podcast.podcast_id == podcast_id)
        .options(selectinload(Podcast.content_areas))
    )
    reload_result = await db.execute(reload_stmt)
    updated_podcast: Podcast = reload_result.scalar_one()

    return updated_podcast


@router.patch("/{podcast_id}/status", response_model=PodcastResponseF004)
async def toggle_podcast_status(
    podcast_id: int,
    status_update: PodcastStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Podcast:
    """
    Toggle podcast status between active and archived.

    Deleted podcasts cannot have their status changed.
    """
    stmt = select(Podcast).where(
        Podcast.podcast_id == podcast_id,
        Podcast.user_id == current_user.id,
        Podcast.status != "deleted",
    )
    result = await db.execute(stmt)
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(status_code=404, detail="Podcast not found")

    podcast.status = status_update.status

    if status_update.status == "archived":
        podcast.archived_at = func.now()
    else:
        podcast.archived_at = None

    await db.commit()

    # Reload with relationships
    reload_stmt = (
        select(Podcast)
        .where(Podcast.podcast_id == podcast_id)
        .options(selectinload(Podcast.content_areas))
    )
    reload_result = await db.execute(reload_stmt)
    updated_podcast: Podcast = reload_result.scalar_one()

    return updated_podcast


@router.delete("/{podcast_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_podcast(
    podcast_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Soft delete podcast by setting is_active=False and status='deleted'.

    Does NOT remove the record from the database.
    Already deleted podcasts return 404.
    """
    stmt = select(Podcast).where(
        Podcast.podcast_id == podcast_id,
        Podcast.user_id == current_user.id,
        Podcast.status != "deleted",
    )
    result = await db.execute(stmt)
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(status_code=404, detail="Podcast not found")

    # Soft delete: mark as inactive and set status to deleted
    podcast.is_active = False
    podcast.status = "deleted"
    await db.commit()


async def get_podcast_episode_stats(db: AsyncSession, podcast_id: int) -> EpisodeStats:
    """
    Helper to get episode statistics for a podcast.

    Counts:
    - total: Only completed episodes (what users see)
    - published: Episodes with status='published' (legacy)
    - publicCount: Completed episodes that are public (is_public=true)
    - draft: Episodes in draft status
    - generating: Episodes being generated or processed
    """
    stmt = sa.text("""
        SELECT
            SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as total,
            SUM(CASE WHEN status = 'published' THEN 1 ELSE 0 END) as published,
            SUM(CASE WHEN status = 'completed' AND is_public = true THEN 1 ELSE 0 END) as public_count,
            SUM(CASE WHEN status = 'draft' THEN 1 ELSE 0 END) as draft,
            SUM(CASE WHEN status LIKE '%generating%' OR status LIKE '%processing%' THEN 1 ELSE 0 END) as generating
        FROM episodes
        WHERE podcast_id = :podcast_id
    """)

    result = await db.execute(stmt, {"podcast_id": podcast_id})
    row = result.fetchone()

    if row is None:
        return EpisodeStats(total=0, published=0, publicCount=0, draft=0, generating=0)

    return EpisodeStats(
        total=row.total or 0,
        published=row.published or 0,
        publicCount=row.public_count or 0,
        draft=row.draft or 0,
        generating=row.generating or 0,
    )
