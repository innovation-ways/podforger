"""
Casters API endpoints.

Provides REST API for managing podcast casters (hosts/guests) with voice file uploads.
"""

from datetime import datetime
from typing import Any

import structlog
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict, field_validator
from pydantic.alias_generators import to_camel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, require_role
from app.core.config import settings
from app.core.database import get_db
from app.models.user import User
from app.services.caster_service import CasterService
from app.services.voice_file_service import VoiceFileService

logger = structlog.get_logger()

router = APIRouter(prefix="/api/v1/casters", tags=["casters"])


def _extract_personality_traits(traits: dict | str | None) -> str | None:
    """
    Extract personality traits as a string from JSONB data.

    The database stores personality_traits as JSONB which can be:
    - A dict with a "description" key: {"description": "Calm, reassuring..."}
    - A dict with a "traits" list: {"traits": ["calm", "articulate"]}
    - A plain string (legacy data)
    - None
    """
    if traits is None:
        return None
    if isinstance(traits, str):
        return traits
    if isinstance(traits, dict):
        if "description" in traits:
            return str(traits["description"])
        if "traits" in traits and isinstance(traits["traits"], list):
            return ", ".join(str(t) for t in traits["traits"])
        string_values = [str(v) for v in traits.values() if v]
        return ", ".join(string_values) if string_values else None
    return None


# Response Models
class CasterResponse(BaseModel):
    """Response schema for caster."""

    caster_id: int
    caster_name: str
    caster_bio: str
    role: str
    voice_provider: str | None = None
    voice_filename: str | None = None
    voice_speed: int
    voice_pitch: int
    language_code: str
    personality_traits: str | None = None
    expertise_areas: list[str] | None = None
    is_active: bool
    created_date: datetime

    @field_validator("personality_traits", mode="before")
    @classmethod
    def convert_personality_traits(cls, v: Any) -> str | None:
        """Convert JSONB dict to string for API response."""
        return _extract_personality_traits(v)

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, alias_generator=to_camel)


class CasterList(BaseModel):
    """Response schema for paginated caster list."""

    items: list[CasterResponse]
    total_count: int
    page: int
    page_size: int

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


# Endpoints
@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=CasterResponse,
    summary="Create caster",
    description="Create caster with voice file upload. Requires admin role.",
)
async def create_caster(
    caster_name: str = Form(..., min_length=1, max_length=200, description="Caster name"),
    caster_bio: str = Form(..., description="Caster biography"),
    role: str = Form(..., description="Caster role: 'host' or 'guest'"),
    voice_file: UploadFile = File(..., description="Voice file (WAV format, max 10MB)"),
    language_code: str = Form(default="en", description="Language code (2-letter ISO 639-1)"),
    personality_traits: str | None = Form(None, description="Personality traits (JSON string)"),
    expertise_areas: str | None = Form(None, description="Expertise areas (comma-separated)"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(["system_admin"])),
) -> CasterResponse:
    """Create caster with voice file upload."""
    # Parse expertise_areas from comma-separated string
    expertise_list = None
    if expertise_areas:
        expertise_list = [area.strip() for area in expertise_areas.split(",") if area.strip()]

    # Parse personality_traits (expecting JSON string)
    traits_dict = None
    if personality_traits:
        import json

        try:
            traits_dict = json.loads(personality_traits)
        except json.JSONDecodeError as e:
            logger.warning("invalid_personality_traits_json", error=str(e))
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid personality_traits JSON: {e}",
            ) from None

    # Initialize services
    voice_service = VoiceFileService(
        s3_bucket=settings.S3_BUCKET_NAME,
        s3_prefix=settings.S3_VOICE_PREFIX,
        max_file_size_mb=settings.MAX_VOICE_FILE_SIZE_MB,
    )
    caster_service = CasterService(session, voice_service)

    try:
        caster = await caster_service.create_caster(
            caster_name=caster_name,
            caster_bio=caster_bio,
            role=role,
            voice_file=voice_file,
            language_code=language_code,
            personality_traits=traits_dict,
            expertise_areas=expertise_list,
        )

        logger.info(
            "caster_created_via_api",
            caster_id=caster.caster_id,
            caster_name=caster.caster_name,
            user_id=current_user.id,
        )

        return CasterResponse.model_validate(caster)

    except ValueError as e:
        logger.warning("caster_creation_failed", error=str(e), user_id=current_user.id)
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)) from e


@router.get(
    "/{caster_id}",
    response_model=CasterResponse,
    summary="Get caster",
    description="Retrieve caster by ID.",
)
async def get_caster(
    caster_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CasterResponse:
    """Get caster by ID."""
    voice_service = VoiceFileService(
        s3_bucket=settings.S3_BUCKET_NAME,
        s3_prefix=settings.S3_VOICE_PREFIX,
        max_file_size_mb=settings.MAX_VOICE_FILE_SIZE_MB,
    )
    caster_service = CasterService(session, voice_service)

    caster = await caster_service.get_caster(caster_id)

    if not caster:
        logger.warning("caster_not_found", caster_id=caster_id, user_id=current_user.id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Caster {caster_id} not found"
        )

    return CasterResponse.model_validate(caster)


# F105: Avatar endpoint with redirect to static files
@router.get(
    "/{caster_id}/avatar",
    summary="Get caster avatar",
    description="F105: Redirect to caster profile picture or default avatar",
    response_model=None,
    responses={
        307: {"description": "Redirect to profile picture or default avatar"},
        404: {"description": "Caster not found"},
    },
)
async def get_caster_avatar(
    caster_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RedirectResponse:
    """
    Get caster avatar image with fallback chain (F105 refactor).

    F105: Now uses RedirectResponse to static files instead of binary streaming.

    Fallback order:
    1. caster.profile_pic (direct)
    2. caster.caster_ref.profile_pic (reference template)
    3. Redirect to default avatar at /assets/default_caster_logo.png
    """
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload

    from app.models.caster import Caster

    # Query caster with caster_ref relationship loaded
    query = (
        select(Caster).where(Caster.caster_id == caster_id).options(selectinload(Caster.caster_ref))
    )
    result = await session.execute(query)
    caster = result.scalar_one_or_none()

    if not caster:
        logger.warning("caster_not_found", caster_id=caster_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Caster {caster_id} not found"
        )

    # F105: Fallback 1 - Direct caster profile_pic
    if caster.profile_pic:
        logger.info("serving_caster_avatar", caster_id=caster_id, source="direct")
        return RedirectResponse(
            url=f"/assets/caster_pics/{caster.profile_pic}",
            status_code=status.HTTP_307_TEMPORARY_REDIRECT,
            headers={"Cache-Control": "public, max-age=86400"},  # Cache for 24 hours
        )

    # F105: Fallback 2 - Caster reference profile_pic
    if caster.caster_ref is not None and caster.caster_ref.profile_pic:
        logger.info("serving_caster_avatar", caster_id=caster_id, source="caster_ref")
        return RedirectResponse(
            url=f"/assets/caster_pics/{caster.caster_ref.profile_pic}",
            status_code=status.HTTP_307_TEMPORARY_REDIRECT,
            headers={"Cache-Control": "public, max-age=86400"},  # Cache for 24 hours
        )

    # Fallback 3: Redirect to default avatar
    logger.info("serving_caster_avatar", caster_id=caster_id, source="default")
    return RedirectResponse(
        url="/assets/default_caster_logo.png",
        status_code=status.HTTP_307_TEMPORARY_REDIRECT,
        headers={"Cache-Control": "public, max-age=86400"},  # Cache for 24 hours
    )


@router.put(
    "/{caster_id}",
    response_model=CasterResponse,
    summary="Update caster",
    description="Update caster with optional voice file replacement. Requires admin role.",
)
async def update_caster(
    caster_id: int,
    caster_name: str | None = Form(None, min_length=1, max_length=200),
    caster_bio: str | None = Form(None),
    role: str | None = Form(None, description="'host' or 'guest'"),
    voice_file: UploadFile | None = File(None, description="New voice file (WAV, max 10MB)"),
    language_code: str | None = Form(None, description="2-letter ISO 639-1 code"),
    personality_traits: str | None = Form(None, description="Personality traits (JSON string)"),
    expertise_areas: str | None = Form(None, description="Expertise areas (comma-separated)"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(["system_admin"])),
) -> CasterResponse:
    """Update caster with optional voice file replacement."""
    # Parse expertise_areas
    expertise_list = None
    if expertise_areas is not None:
        expertise_list = [area.strip() for area in expertise_areas.split(",") if area.strip()]

    # Parse personality_traits
    traits_dict = None
    if personality_traits is not None:
        import json

        try:
            traits_dict = json.loads(personality_traits)
        except json.JSONDecodeError as e:
            logger.warning("invalid_personality_traits_json", error=str(e))
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid personality_traits JSON: {e}",
            ) from None

    # Initialize services
    voice_service = VoiceFileService(
        s3_bucket=settings.S3_BUCKET_NAME,
        s3_prefix=settings.S3_VOICE_PREFIX,
        max_file_size_mb=settings.MAX_VOICE_FILE_SIZE_MB,
    )
    caster_service = CasterService(session, voice_service)

    try:
        caster = await caster_service.update_caster(
            caster_id=caster_id,
            caster_name=caster_name,
            caster_bio=caster_bio,
            role=role,
            voice_file=voice_file,
            language_code=language_code,
            personality_traits=traits_dict,
            expertise_areas=expertise_list,
        )

        logger.info(
            "caster_updated_via_api",
            caster_id=caster_id,
            user_id=current_user.id,
        )

        return CasterResponse.model_validate(caster)

    except ValueError as e:
        if "not found" in str(e):
            logger.warning("caster_not_found", caster_id=caster_id, user_id=current_user.id)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
        else:
            logger.warning("caster_update_failed", caster_id=caster_id, error=str(e))
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)
            ) from e


@router.delete(
    "/{caster_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete caster",
    description="Soft delete caster (sets is_active=false). Requires admin role.",
)
async def delete_caster(
    caster_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(["system_admin"])),
) -> None:
    """Soft delete caster."""
    voice_service = VoiceFileService(
        s3_bucket=settings.S3_BUCKET_NAME,
        s3_prefix=settings.S3_VOICE_PREFIX,
        max_file_size_mb=settings.MAX_VOICE_FILE_SIZE_MB,
    )
    caster_service = CasterService(session, voice_service)

    try:
        await caster_service.delete_caster(caster_id)

        logger.info(
            "caster_deleted_via_api",
            caster_id=caster_id,
            user_id=current_user.id,
        )

    except ValueError as e:
        logger.warning("caster_not_found", caster_id=caster_id, user_id=current_user.id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e


@router.get(
    "/",
    response_model=CasterList,
    summary="List casters",
    description="List casters with pagination and filtering.",
)
async def list_casters(
    page: int = 1,
    page_size: int = 20,
    is_active: bool | None = None,
    role: str | None = None,
    language_code: str | None = None,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CasterList:
    """List casters with pagination and filtering."""
    voice_service = VoiceFileService(
        s3_bucket=settings.S3_BUCKET_NAME,
        s3_prefix=settings.S3_VOICE_PREFIX,
        max_file_size_mb=settings.MAX_VOICE_FILE_SIZE_MB,
    )
    caster_service = CasterService(session, voice_service)

    try:
        result = await caster_service.list_casters(
            page=page,
            page_size=page_size,
            is_active=is_active,
            role=role,
            language_code=language_code,
        )

        items = [CasterResponse.model_validate(item) for item in result["items"]]

        return CasterList(
            items=items,
            total_count=result["total_count"],
            page=result["page"],
            page_size=result["page_size"],
        )

    except ValueError as e:
        logger.warning("caster_list_failed", error=str(e))
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)) from e
