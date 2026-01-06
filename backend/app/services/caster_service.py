"""
Caster Service for managing podcast casters (hosts/guests).

Handles CRUD operations with voice file management and personality traits.
"""

from typing import Any, cast

import structlog
from fastapi import UploadFile
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.caster import Caster
from app.services.voice_file_service import VoiceFileService

logger = structlog.get_logger()


class CasterService:
    """
    Service for caster management.

    Features:
    - CRUD operations with voice file upload
    - Personality traits management (JSON)
    - Role validation (host/guest)
    - Language code validation
    - Soft delete (is_active flag)
    - Pagination and filtering
    """

    def __init__(
        self, session: AsyncSession, voice_service: VoiceFileService | None = None
    ) -> None:
        """
        Initialize CasterService.

        Args:
            session: Async SQLAlchemy session
            voice_service: Voice file service for upload/delete operations (optional)
        """
        self.session = session
        self.voice_service = voice_service

    async def create_caster(
        self,
        caster_name: str,
        caster_bio: str,
        role: str,
        voice_file: UploadFile,
        language_code: str = "en",
        personality_traits: dict | None = None,
        expertise_areas: list[str] | None = None,
    ) -> Caster:
        """
        Create caster with voice file upload.

        Args:
            caster_name: Name of the caster
            caster_bio: Biography
            role: 'host' or 'guest'
            voice_file: WAV voice file
            language_code: ISO 639-1 code (e.g., 'en', 'es')
            personality_traits: JSON personality traits
            expertise_areas: List of expertise areas

        Returns:
            Created Caster

        Raises:
            ValueError: Invalid role, language code, or voice file
        """
        # Validate role
        if role not in ("host", "guest"):
            logger.warning("invalid_caster_role", role=role, caster_name=caster_name)
            raise ValueError(f"Invalid role: {role}. Must be 'host' or 'guest'")

        # Validate language code (2-letter ISO 639-1)
        if not (isinstance(language_code, str) and len(language_code) == 2):
            logger.warning(
                "invalid_language_code", language_code=language_code, caster_name=caster_name
            )
            raise ValueError(
                f"Invalid language code: {language_code}. "
                "Must be 2-letter ISO 639-1 code (e.g., 'en', 'es')"
            )

        # Upload voice file
        if self.voice_service is None:
            raise ValueError("Voice service is required for caster creation with voice file")
        voice_filename = await self.voice_service.upload_voice_file(voice_file, caster_name)

        # Create caster
        caster = Caster(
            caster_name=caster_name,
            caster_bio=caster_bio,
            role=role,
            voice_filename=voice_filename,
            language_code=language_code,
            personality_traits=personality_traits,  # Store as JSONB (native dict)
            expertise_areas=expertise_areas or [],
            is_active=True,
        )

        self.session.add(caster)
        await self.session.commit()
        await self.session.refresh(caster)

        logger.info(
            "caster_created",
            caster_id=caster.caster_id,
            caster_name=caster_name,
            role=role,
            voice_file=voice_filename,
        )

        return caster

    async def get_caster(self, caster_id: int) -> Caster | None:
        """
        Get caster by ID.

        Args:
            caster_id: Caster ID

        Returns:
            Caster or None if not found
        """
        result = await self.session.execute(select(Caster).where(Caster.caster_id == caster_id))
        return cast(Caster | None, result.scalar_one_or_none())

    async def update_caster(
        self,
        caster_id: int,
        caster_name: str | None = None,
        caster_bio: str | None = None,
        role: str | None = None,
        voice_file: UploadFile | None = None,
        language_code: str | None = None,
        personality_traits: dict | None = None,
        expertise_areas: list[str] | None = None,
    ) -> Caster:
        """
        Update caster with optional voice file replacement.

        Args:
            caster_id: Caster ID
            caster_name: New name (optional)
            caster_bio: New bio (optional)
            role: New role (optional)
            voice_file: New voice file (optional)
            language_code: New language code (optional)
            personality_traits: New personality traits (optional)
            expertise_areas: New expertise areas (optional)

        Returns:
            Updated Caster

        Raises:
            ValueError: Caster not found or invalid data
        """
        caster = await self.get_caster(caster_id)
        if not caster:
            raise ValueError(f"Caster {caster_id} not found")

        # Update fields with validation
        if caster_name is not None:
            caster.caster_name = caster_name

        if caster_bio is not None:
            caster.caster_bio = caster_bio

        if role is not None:
            if role not in ("host", "guest"):
                raise ValueError(f"Invalid role: {role}. Must be 'host' or 'guest'")
            caster.role = role

        if language_code is not None:
            if not (isinstance(language_code, str) and len(language_code) == 2):
                raise ValueError(
                    f"Invalid language code: {language_code}. Must be 2-letter ISO 639-1 code"
                )
            caster.language_code = language_code

        if personality_traits is not None:
            caster.personality_traits = personality_traits  # Store as JSONB (native dict)

        if expertise_areas is not None:
            caster.expertise_areas = expertise_areas

        # Replace voice file if provided
        if voice_file is not None:
            if self.voice_service is None:
                raise ValueError("Voice service is required for voice file operations")
            # Delete old voice file
            if caster.voice_filename:
                try:
                    await self.voice_service.delete_voice_file(caster.voice_filename)
                except Exception as e:
                    logger.warning(
                        "old_voice_file_delete_failed",
                        caster_id=caster_id,
                        voice_file=caster.voice_filename,
                        error=str(e),
                    )

            # Upload new voice file
            new_voice_filename = await self.voice_service.upload_voice_file(
                voice_file, caster.caster_name
            )
            caster.voice_filename = new_voice_filename

        await self.session.commit()
        await self.session.refresh(caster)

        logger.info("caster_updated", caster_id=caster_id)
        return caster

    async def delete_caster(self, caster_id: int) -> None:
        """
        Soft delete caster (set is_active=false).

        Note: Voice file is NOT deleted to preserve historical data

        Args:
            caster_id: Caster ID

        Raises:
            ValueError: Caster not found
        """
        caster = await self.get_caster(caster_id)
        if not caster:
            raise ValueError(f"Caster {caster_id} not found")

        caster.is_active = False
        await self.session.commit()

        logger.info("caster_deleted", caster_id=caster_id)

    async def list_casters(
        self,
        page: int = 1,
        page_size: int = 20,
        is_active: bool | None = None,
        role: str | None = None,
        language_code: str | None = None,
    ) -> dict[str, Any]:
        """
        List casters with pagination and filtering.

        Args:
            page: Page number (1-indexed)
            page_size: Number of items per page
            is_active: Filter by active status
            role: Filter by role ('host' or 'guest')
            language_code: Filter by language code

        Returns:
            Dictionary with items, total_count, page, page_size

        Raises:
            ValueError: Invalid role filter
        """
        # Build query
        query = select(Caster)
        filters = []

        # Filter by active status
        if is_active is not None:
            filters.append(Caster.is_active == is_active)

        # Filter by role
        if role is not None:
            if role not in ("host", "guest"):
                raise ValueError(f"Invalid role filter: {role}. Must be 'host' or 'guest'")
            filters.append(Caster.role == role)

        # Filter by language
        if language_code is not None:
            filters.append(Caster.language_code == language_code)

        if filters:
            query = query.where(and_(*filters))

        # Get total count
        count_query = select(func.count()).select_from(Caster)
        if filters:
            count_query = count_query.where(and_(*filters))

        total_count_result = await self.session.execute(count_query)
        total_count = total_count_result.scalar()

        # Apply pagination
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)

        # Execute query
        result = await self.session.execute(query)
        items = list(result.scalars().all())

        logger.info(
            "casters_listed",
            page=page,
            page_size=page_size,
            total_count=total_count,
            is_active=is_active,
            role=role,
            language_code=language_code,
        )

        return {
            "items": items,
            "total_count": total_count,
            "page": page,
            "page_size": page_size,
        }

    # ========== F058: Voice Sample Streaming ==========

    async def get_voice_sample(self, caster_id: int) -> tuple[bytes, str]:
        """
        Get voice sample for caster with CasterRef fallback (F058).

        F105 refactored: Voice samples now read from filesystem instead of DB binary.

        Voice sample fallback logic:
        1. Check if caster has caster_ref_id
        2. Load caster_ref and check for voice_filename
        3. Read voice file from disk if available, else raise error

        Args:
            caster_id: Caster ID

        Returns:
            Tuple of (voice_sample_bytes, content_type)

        Raises:
            ValueError: Caster not found or voice sample not available
        """
        from app.models.caster_ref import CasterRef
        from app.services.caster_reference_service import get_voice_sample_path

        # Get caster
        caster = await self.get_caster(caster_id)
        if not caster:
            raise ValueError(f"Caster {caster_id} not found")

        # Check if caster has caster_ref
        if not caster.caster_ref_id:
            logger.warning(
                "voice_sample_not_available_no_ref",
                caster_id=caster_id,
                caster_name=caster.caster_name,
            )
            raise ValueError(f"Voice sample not available for caster {caster_id}")

        # Load caster_ref
        result = await self.session.execute(
            select(CasterRef).where(CasterRef.caster_ref_id == caster.caster_ref_id)
        )
        caster_ref = result.scalar_one_or_none()

        # F105: Check voice_filename and read from filesystem
        if not caster_ref or not caster_ref.voice_filename:
            logger.warning(
                "voice_sample_not_available_no_filename",
                caster_id=caster_id,
                caster_ref_id=caster.caster_ref_id,
                caster_name=caster.caster_name,
            )
            raise ValueError(f"Voice sample not available for caster {caster_id}")

        # F105: Get voice file path
        voice_path = get_voice_sample_path(caster_ref.voice_filename)
        if not voice_path:
            logger.warning(
                "voice_sample_file_not_found",
                caster_id=caster_id,
                caster_ref_id=caster.caster_ref_id,
                voice_filename=caster_ref.voice_filename,
            )
            raise ValueError(f"Voice sample file not found for caster {caster_id}")

        # Determine content type based on file extension
        content_type = "audio/wav"  # Default
        ext = voice_path.suffix.lower()
        if ext == ".mp3":
            content_type = "audio/mpeg"
        elif ext == ".ogg":
            content_type = "audio/ogg"

        # Read file bytes
        voice_bytes = voice_path.read_bytes()

        logger.info(
            "voice_sample_retrieved",
            caster_id=caster_id,
            caster_ref_id=caster.caster_ref_id,
            voice_filename=caster_ref.voice_filename,
            size_bytes=len(voice_bytes),
        )

        return voice_bytes, content_type
