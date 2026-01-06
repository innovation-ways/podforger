"""
Caster Reference Service (DD-F004).

Helper functions for casters_ref table operations.
Used by the podcast wizard API for caster selection.
"""

from pathlib import Path
from typing import cast

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.caster_ref import CasterRef
from app.schemas.podcast_wizard import CasterReferenceResponse


def get_voice_sample_path(voice_filename: str) -> Path | None:
    """
    Get the filesystem path for a voice sample file.

    Args:
        voice_filename: Voice filename without extension (e.g., 'en-Carter_man')

    Returns:
        Path to the voice sample file, or None if not found
    """
    if not voice_filename:
        return None

    voices_dir = Path(settings.VOICES_DIR)

    # Try .wav extension first (most common)
    wav_path = voices_dir / f"{voice_filename}.wav"
    if wav_path.exists():
        return wav_path

    # Try other supported formats
    for ext in [".mp3", ".ogg"]:
        path = voices_dir / f"{voice_filename}{ext}"
        if path.exists():
            return path

    return None


def has_voice_sample_file(voice_filename: str) -> bool:
    """
    Check if a voice sample file exists on disk.

    Args:
        voice_filename: Voice filename without extension

    Returns:
        True if voice sample file exists, False otherwise
    """
    return get_voice_sample_path(voice_filename) is not None


async def get_casters_by_content_areas(
    db: AsyncSession, content_area_slugs: list[str]
) -> list[CasterRef]:
    """
    Get caster references filtered by content areas.

    Args:
        db: Database session
        content_area_slugs: List of content area slugs

    Returns:
        List of CasterRef instances
    """
    query = (
        select(CasterRef)
        .where(CasterRef.content_area_slug.in_(content_area_slugs), CasterRef.is_active)
        .order_by(CasterRef.caster_name)
    )

    result = await db.execute(query)
    return cast(list[CasterRef], result.scalars().all())


async def get_all_active_casters(db: AsyncSession) -> list[CasterRef]:
    """
    Get all active caster references.

    Args:
        db: Database session

    Returns:
        List of CasterRef instances
    """
    query = (
        select(CasterRef)
        .where(CasterRef.is_active)
        .order_by(CasterRef.content_area_slug, CasterRef.caster_name)
    )

    result = await db.execute(query)
    return cast(list[CasterRef], result.scalars().all())


def _extract_personality_traits(traits: dict | str | None) -> str | None:
    """
    Extract personality traits as a string from JSONB data.

    The database stores personality_traits as JSONB which can be:
    - A dict with a "description" key: {"description": "Calm, reassuring..."}
    - A dict with a "traits" list: {"traits": ["calm", "articulate"]}
    - A plain string (legacy data)
    - None

    Args:
        traits: JSONB personality traits data

    Returns:
        String representation of personality traits or None
    """
    if traits is None:
        return None
    if isinstance(traits, str):
        return traits
    if isinstance(traits, dict):
        # Try "description" key first
        if "description" in traits:
            description = traits["description"]
            return str(description) if description is not None else None
        # Try "traits" list
        if "traits" in traits and isinstance(traits["traits"], list):
            return ", ".join(str(t) for t in traits["traits"])
        # Fallback: join all string values
        string_values = [str(v) for v in traits.values() if v]
        return ", ".join(string_values) if string_values else None
    return None


def build_caster_response(caster: CasterRef, base_url: str) -> CasterReferenceResponse:
    """
    Build CasterReferenceResponse from CasterRef model.

    F105: Updated to include profilePic field for direct static file access.

    Args:
        caster: CasterRef instance
        base_url: Base URL for building media URLs

    Returns:
        CasterReferenceResponse
    """
    avatar_url = None
    if caster.has_avatar:
        avatar_url = f"{base_url}/casters/references/{caster.caster_ref_id}/avatar"

    # Check for voice sample file on disk
    voice_sample_url = None
    if caster.has_voice_sample:
        voice_sample_url = f"{base_url}/casters/references/{caster.caster_ref_id}/voice-sample"

    # Convert JSONB personality_traits to string for API response
    personality_traits_str = _extract_personality_traits(caster.personality_traits)

    return CasterReferenceResponse(
        casterRefId=caster.caster_ref_id,
        contentAreaSlug=caster.content_area_slug,
        casterName=caster.caster_name,
        casterBio=caster.caster_bio,
        personalityTraits=personality_traits_str,
        expertiseAreas=caster.expertise_areas,
        voiceFilename=caster.voice_filename,
        languageCode=caster.language_code,
        isActive=caster.is_active,
        hasAvatar=caster.has_avatar,
        hasVoiceSample=caster.has_voice_sample,
        avatarUrl=avatar_url,
        voiceSampleUrl=voice_sample_url,
        # F105: Include profile_pic filename for direct static access
        profilePic=caster.profile_pic,
    )


async def get_caster_ref_by_id(db: AsyncSession, caster_ref_id: int) -> CasterRef | None:
    """
    Get caster reference by ID.

    Args:
        db: Database session
        caster_ref_id: Caster reference ID

    Returns:
        CasterRef instance or None
    """
    result = await db.execute(select(CasterRef).where(CasterRef.caster_ref_id == caster_ref_id))
    return cast(CasterRef | None, result.scalar_one_or_none())


async def get_caster_avatar(db: AsyncSession, caster_ref_id: int) -> str | None:
    """
    Get caster profile picture filename.

    F105: Now returns the profile_pic filename instead of binary data.
    The API endpoint should redirect to the static file.

    Args:
        db: Database session
        caster_ref_id: Caster reference ID

    Returns:
        Profile picture filename or None if not set

    Raises:
        ValueError: If caster not found
    """
    caster = await get_caster_ref_by_id(db, caster_ref_id)

    if not caster:
        raise ValueError(f"Caster reference {caster_ref_id} not found")

    # F105: Return profile_pic with explicit type handling
    profile_pic = caster.profile_pic
    return str(profile_pic) if profile_pic is not None else None


async def get_caster_voice_sample(db: AsyncSession, caster_ref_id: int) -> tuple[bytes, str]:
    """
    Get caster voice sample from file system.

    F105: Now reads from filesystem based on voice_filename instead of binary column.

    Args:
        db: Database session
        caster_ref_id: Caster reference ID

    Returns:
        Tuple of (voice_sample_bytes, content_type)

    Raises:
        ValueError: If caster not found, has no voice filename, or file not found
    """
    caster = await get_caster_ref_by_id(db, caster_ref_id)

    if not caster:
        raise ValueError(f"Caster reference {caster_ref_id} not found")

    if not caster.voice_filename:
        raise ValueError(f"Caster reference {caster_ref_id} has no voice filename")

    # F105: Get voice sample path from filesystem
    voice_path = get_voice_sample_path(caster.voice_filename)

    if voice_path is None:
        raise ValueError(f"Voice sample file not found for {caster.voice_filename}")

    # Read the file and determine content type based on extension
    voice_bytes = voice_path.read_bytes()

    # Map extension to content type
    content_type_map = {
        ".wav": "audio/wav",
        ".mp3": "audio/mpeg",
        ".ogg": "audio/ogg",
    }
    content_type = content_type_map.get(voice_path.suffix.lower(), "audio/wav")

    return voice_bytes, content_type


async def validate_casters_exist(db: AsyncSession, caster_ids: list[int]) -> bool:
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
        .where(CasterRef.caster_ref_id.in_(caster_ids), CasterRef.is_active)
    )
    count = result.scalar() or 0

    return count == len(caster_ids)
