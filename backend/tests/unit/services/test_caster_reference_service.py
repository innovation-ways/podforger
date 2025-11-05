"""
Unit tests for CasterReferenceService (DD-17 Phase 6).

Following strict TDD - write tests FIRST, implementation SECOND.
Tests cover caster reference browsing and management operations.
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession


class TestCasterReferenceListing:
    """Test caster reference listing and filtering."""

    @pytest.mark.asyncio
    async def test_list_active_casters(self, session: AsyncSession):
        """Test fetching all active caster references."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.caster_reference_service import CasterReferenceService

        service = CasterReferenceService(session)

        # List only active casters
        result = await service.list_caster_references(
            limit=50, offset=0, active_only=True
        )

        assert "items" in result
        assert "total" in result
        assert len(result["items"]) > 0
        assert all(item["is_active"] for item in result["items"])

    @pytest.mark.asyncio
    async def test_list_casters_with_language_filter(self, session: AsyncSession):
        """Test filtering casters by language."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.caster_reference_service import CasterReferenceService

        service = CasterReferenceService(session)

        # Filter by English language
        result = await service.list_caster_references(
            limit=50, offset=0, language="en"
        )

        assert all(item["language"] == "en" for item in result["items"])

    @pytest.mark.asyncio
    async def test_list_casters_with_pagination(self, session: AsyncSession):
        """Test pagination for caster reference listing."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.caster_reference_service import CasterReferenceService

        service = CasterReferenceService(session)

        # Get first page
        page1 = await service.list_caster_references(limit=10, offset=0)
        assert len(page1["items"]) <= 10

        # Get second page
        page2 = await service.list_caster_references(limit=10, offset=10)

        # Verify no overlap
        page1_ids = {c["caster_ref_id"] for c in page1["items"]}
        page2_ids = {c["caster_ref_id"] for c in page2["items"]}
        assert page1_ids.isdisjoint(page2_ids)

    @pytest.mark.asyncio
    async def test_get_caster_reference_by_id(self, session: AsyncSession):
        """Test getting single caster reference by ID."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.caster_reference_service import CasterReferenceService

        service = CasterReferenceService(session)

        # Get existing caster reference
        caster = await service.get_caster_reference(caster_ref_id=1)

        assert caster is not None
        assert caster["caster_ref_id"] == 1
        assert "caster_name" in caster
        assert "voice_provider" in caster

    @pytest.mark.asyncio
    async def test_get_nonexistent_caster_returns_none(self, session: AsyncSession):
        """Test getting nonexistent caster reference returns None."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.caster_reference_service import CasterReferenceService

        service = CasterReferenceService(session)

        # Get nonexistent caster
        caster = await service.get_caster_reference(caster_ref_id=9999)

        assert caster is None


class TestCasterReferenceSearch:
    """Test caster reference search functionality."""

    @pytest.mark.asyncio
    async def test_search_casters_by_name(self, session: AsyncSession):
        """Test searching casters by name."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.caster_reference_service import CasterReferenceService

        service = CasterReferenceService(session)

        # Search for casters with "Alex" in name
        result = await service.search_caster_references(search="Alex")

        assert len(result) > 0
        assert all("Alex" in c["caster_name"] for c in result)

    @pytest.mark.asyncio
    async def test_search_casters_case_insensitive(self, session: AsyncSession):
        """Test search is case insensitive."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.caster_reference_service import CasterReferenceService

        service = CasterReferenceService(session)

        # Search with lowercase
        result_lower = await service.search_caster_references(search="alex")

        # Search with uppercase
        result_upper = await service.search_caster_references(search="ALEX")

        # Should return same results
        assert len(result_lower) == len(result_upper)


class TestCasterReferenceFiltering:
    """Test caster reference filtering by attributes."""

    @pytest.mark.asyncio
    async def test_filter_by_voice_provider(self, session: AsyncSession):
        """Test filtering casters by voice provider."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.caster_reference_service import CasterReferenceService

        service = CasterReferenceService(session)

        # Filter by Edge TTS provider
        result = await service.list_caster_references(
            voice_provider="edge-tts"
        )

        assert all(c["voice_provider"] == "edge-tts" for c in result["items"])

    @pytest.mark.asyncio
    async def test_filter_by_gender(self, session: AsyncSession):
        """Test filtering casters by gender."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.caster_reference_service import CasterReferenceService

        service = CasterReferenceService(session)

        # Filter by female gender
        result = await service.list_caster_references(gender="female")

        assert all(
            c["gender"] == "female" for c in result["items"] if c["gender"]
        )

    @pytest.mark.asyncio
    async def test_filter_by_accent(self, session: AsyncSession):
        """Test filtering casters by accent."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.caster_reference_service import CasterReferenceService

        service = CasterReferenceService(session)

        # Filter by American accent
        result = await service.list_caster_references(accent="American")

        assert all(
            c["accent"] == "American" for c in result["items"] if c["accent"]
        )


class TestCasterReferenceStatistics:
    """Test caster reference statistics."""

    @pytest.mark.asyncio
    async def test_get_caster_statistics(self, session: AsyncSession):
        """Test getting overall caster statistics."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.caster_reference_service import CasterReferenceService

        service = CasterReferenceService(session)

        stats = await service.get_caster_statistics()

        assert "total_casters" in stats
        assert "active_casters" in stats
        assert "languages" in stats
        assert "voice_providers" in stats
        assert stats["active_casters"] <= stats["total_casters"]
