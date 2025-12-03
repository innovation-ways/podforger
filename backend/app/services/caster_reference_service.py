"""
Caster Reference Service (DD-F004).

Helper functions for casters_ref table operations.
Used by the podcast wizard API for caster selection.
"""

from typing import List, Tuple
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.caster_ref import CasterRef
from app.schemas.podcast_wizard import CasterReferenceResponse


async def get_casters_by_content_areas(
    db: AsyncSession,
    content_area_slugs: List[str]
) -> List[CasterRef]:
    """
    Get caster references filtered by content areas.

    Args:
        db: Database session
        content_area_slugs: List of content area slugs

    Returns:
        List of CasterRef instances
    """
    query = select(CasterRef).where(
        CasterRef.content_area_slug.in_(content_area_slugs),
        CasterRef.is_active == True
    ).order_by(CasterRef.caster_name)

    result = await db.execute(query)
    return result.scalars().all()


async def get_all_active_casters(db: AsyncSession) -> List[CasterRef]:
    """
    Get all active caster references.

    Args:
        db: Database session

    Returns:
        List of CasterRef instances
    """
    query = select(CasterRef).where(
        CasterRef.is_active == True
    ).order_by(CasterRef.content_area_slug, CasterRef.caster_name)

    result = await db.execute(query)
    return result.scalars().all()


def build_caster_response(caster: CasterRef, base_url: str) -> CasterReferenceResponse:
    """
    Build CasterReferenceResponse from CasterRef model.

    Args:
        caster: CasterRef instance
        base_url: Base URL for building media URLs

    Returns:
        CasterReferenceResponse
    """
    avatar_url = None
    if caster.has_avatar:
        avatar_url = f"{base_url}/casters/references/{caster.caster_ref_id}/avatar"

    voice_sample_url = None
    if caster.has_voice_sample:
        voice_sample_url = f"{base_url}/casters/references/{caster.caster_ref_id}/voice-sample"

    return CasterReferenceResponse(
        casterRefId=caster.caster_ref_id,
        contentAreaSlug=caster.content_area_slug,
        casterName=caster.caster_name,
        casterBio=caster.caster_bio,
        personalityTraits=caster.personality_traits,
        expertiseAreas=caster.expertise_areas,
        voiceFilename=caster.voice_filename,
        languageCode=caster.language_code,
        isActive=caster.is_active,
        hasAvatar=caster.has_avatar,
        hasVoiceSample=caster.has_voice_sample,
        avatarUrl=avatar_url,
        voiceSampleUrl=voice_sample_url
    )


async def get_caster_ref_by_id(db: AsyncSession, caster_ref_id: int) -> CasterRef:
    """
    Get caster reference by ID.

    Args:
        db: Database session
        caster_ref_id: Caster reference ID

    Returns:
        CasterRef instance or None
    """
    result = await db.execute(
        select(CasterRef).where(CasterRef.caster_ref_id == caster_ref_id)
    )
    return result.scalar_one_or_none()


async def get_caster_avatar(db: AsyncSession, caster_ref_id: int) -> Tuple[bytes, str]:
    """
    Get caster avatar binary data.

    Args:
        db: Database session
        caster_ref_id: Caster reference ID

    Returns:
        Tuple of (avatar_bytes, content_type)

    Raises:
        ValueError: If caster not found or has no avatar
    """
    caster = await get_caster_ref_by_id(db, caster_ref_id)

    if not caster:
        raise ValueError(f"Caster reference {caster_ref_id} not found")

    if not caster.avatar:
        raise ValueError(f"Caster reference {caster_ref_id} has no avatar")

    return caster.avatar, caster.avatar_content_type


async def get_caster_voice_sample(db: AsyncSession, caster_ref_id: int) -> Tuple[bytes, str]:
    """
    Get caster voice sample binary data.

    Args:
        db: Database session
        caster_ref_id: Caster reference ID

    Returns:
        Tuple of (voice_sample_bytes, content_type)

    Raises:
        ValueError: If caster not found or has no voice sample
    """
    caster = await get_caster_ref_by_id(db, caster_ref_id)

    if not caster:
        raise ValueError(f"Caster reference {caster_ref_id} not found")

    if not caster.voice_sample:
        raise ValueError(f"Caster reference {caster_ref_id} has no voice sample")

    return caster.voice_sample, caster.voice_sample_content_type


async def validate_casters_exist(db: AsyncSession, caster_ids: List[int]) -> bool:
    """
    Validate that all caster reference IDs exist and are active.

    Args:
        db: Database session
        caster_ids: List of caster reference IDs to validate

    Returns:
        True if all exist and are active, False otherwise
    """
    result = await db.execute(
        select(func.count())
        .select_from(CasterRef)
        .where(
            CasterRef.caster_ref_id.in_(caster_ids),
            CasterRef.is_active == True
        )
    )
    count = result.scalar()

    return count == len(caster_ids)
