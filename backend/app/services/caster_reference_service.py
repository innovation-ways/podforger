"""
CasterReferenceService (DD-17 Phase 7).

Service layer for caster reference browsing operations.
"""

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.caster_reference import CasterReference


class CasterReferenceService:
    """Service for caster reference browsing and discovery."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_caster_references(
        self,
        limit: int = 50,
        offset: int = 0,
        active_only: bool = False,
        language: str | None = None,
        voice_provider: str | None = None,
        gender: str | None = None,
        accent: str | None = None,
    ) -> dict:
        """List caster references with pagination and filtering.

        Args:
            limit: Maximum number of results (1-100)
            offset: Number of results to skip
            active_only: Filter to only active casters
            language: Filter by language code (e.g., "en")
            voice_provider: Filter by voice provider (e.g., "edge-tts")
            gender: Filter by gender
            accent: Filter by accent

        Returns:
            Dict with keys:
                - items: List of caster reference dicts
                - total: Total count of matching casters
        """
        # Base query
        query = select(CasterReference)
        count_query = select(func.count()).select_from(CasterReference)

        # Apply filters
        if active_only:
            query = query.where(CasterReference.is_active == True)
            count_query = count_query.where(CasterReference.is_active == True)

        if language:
            query = query.where(CasterReference.language == language)
            count_query = count_query.where(CasterReference.language == language)

        if voice_provider:
            query = query.where(CasterReference.voice_provider == voice_provider)
            count_query = count_query.where(CasterReference.voice_provider == voice_provider)

        if gender:
            query = query.where(CasterReference.gender == gender)
            count_query = count_query.where(CasterReference.gender == gender)

        if accent:
            query = query.where(CasterReference.accent == accent)
            count_query = count_query.where(CasterReference.accent == accent)

        # Get total count
        total_result = await self.session.execute(count_query)
        total = total_result.scalar()

        # Add pagination and ordering
        query = query.order_by(CasterReference.caster_name).limit(limit).offset(offset)

        # Execute query
        result = await self.session.execute(query)
        casters = result.scalars().all()

        # Convert to dicts
        items = []
        for caster in casters:
            items.append({
                "caster_ref_id": caster.caster_ref_id,
                "caster_name": caster.caster_name,
                "voice_provider": caster.voice_provider,
                "voice_model": caster.voice_model,
                "voice_filename": caster.voice_filename,
                "personality_traits": caster.personality_traits,
                "speaking_style": caster.speaking_style,
                "bio": caster.bio,
                "gender": caster.gender,
                "age_range": caster.age_range,
                "accent": caster.accent,
                "language": caster.language,
                "is_active": caster.is_active,
                "created_at": caster.created_at,
                "updated_at": caster.updated_at,
            })

        return {"items": items, "total": total}

    async def get_caster_reference(self, caster_ref_id: int) -> dict | None:
        """Get single caster reference by ID.

        Args:
            caster_ref_id: ID of the caster reference

        Returns:
            Dict with caster reference data, or None if not found
        """
        query = select(CasterReference).where(
            CasterReference.caster_ref_id == caster_ref_id
        )
        result = await self.session.execute(query)
        caster = result.scalar_one_or_none()

        if not caster:
            return None

        return {
            "caster_ref_id": caster.caster_ref_id,
            "caster_name": caster.caster_name,
            "voice_provider": caster.voice_provider,
            "voice_model": caster.voice_model,
            "voice_filename": caster.voice_filename,
            "personality_traits": caster.personality_traits,
            "speaking_style": caster.speaking_style,
            "bio": caster.bio,
            "gender": caster.gender,
            "age_range": caster.age_range,
            "accent": caster.accent,
            "language": caster.language,
            "is_active": caster.is_active,
            "created_at": caster.created_at,
            "updated_at": caster.updated_at,
        }

    async def search_caster_references(self, search: str) -> list[dict]:
        """Search caster references by name (case insensitive).

        Args:
            search: Search term to match against caster name

        Returns:
            List of matching caster reference dicts
        """
        # Case-insensitive search using ILIKE
        query = select(CasterReference).where(
            CasterReference.caster_name.ilike(f"%{search}%")
        )
        result = await self.session.execute(query)
        casters = result.scalars().all()

        # Convert to dicts
        items = []
        for caster in casters:
            items.append({
                "caster_ref_id": caster.caster_ref_id,
                "caster_name": caster.caster_name,
                "voice_provider": caster.voice_provider,
                "voice_model": caster.voice_model,
                "voice_filename": caster.voice_filename,
                "personality_traits": caster.personality_traits,
                "speaking_style": caster.speaking_style,
                "bio": caster.bio,
                "gender": caster.gender,
                "age_range": caster.age_range,
                "accent": caster.accent,
                "language": caster.language,
                "is_active": caster.is_active,
                "created_at": caster.created_at,
                "updated_at": caster.updated_at,
            })

        return items

    async def get_caster_statistics(self) -> dict:
        """Get aggregated caster reference statistics.

        Returns:
            Dict with keys:
                - total_casters: Total number of caster references
                - active_casters: Number of active casters
                - languages: List of available languages
                - voice_providers: List of available voice providers
        """
        # Get counts
        total_query = select(func.count()).select_from(CasterReference)
        total_result = await self.session.execute(total_query)
        total_casters = total_result.scalar()

        active_query = select(func.count()).select_from(CasterReference).where(
            CasterReference.is_active == True
        )
        active_result = await self.session.execute(active_query)
        active_casters = active_result.scalar()

        # Get distinct languages
        languages_query = select(CasterReference.language).distinct()
        languages_result = await self.session.execute(languages_query)
        languages = [lang for (lang,) in languages_result.all()]

        # Get distinct voice providers
        providers_query = select(CasterReference.voice_provider).distinct()
        providers_result = await self.session.execute(providers_query)
        voice_providers = [provider for (provider,) in providers_result.all()]

        return {
            "total_casters": total_casters,
            "active_casters": active_casters,
            "languages": languages,
            "voice_providers": voice_providers,
        }
