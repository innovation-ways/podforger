"""
Integration tests for Caster Reference Management API (DD-17 Phase 6).

Tests complete HTTP workflows for caster reference browsing.
These are public endpoints - no authentication required.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.caster_reference import CasterReference


@pytest_asyncio.fixture
async def caster_reference_data(session: AsyncSession):
    """Create test caster reference data."""
    casters = [
        CasterReference(
            caster_name="Alex Thompson",
            voice_provider="edge-tts",
            voice_model="en-US-AriaNeural",
            language="en",
            gender="female",
            is_active=True,
            personality_traits="Friendly, professional",
            speaking_style="Clear and engaging",
            bio="Professional news anchor",
        ),
        CasterReference(
            caster_name="Marcus Chen",
            voice_provider="edge-tts",
            voice_model="en-US-GuyNeural",
            language="en",
            gender="male",
            is_active=True,
            personality_traits="Authoritative, calm",
            speaking_style="Deep and measured",
            bio="Veteran broadcaster",
        ),
        CasterReference(
            caster_name="Sofia Garcia",
            voice_provider="elevenlabs",
            voice_model="custom-spanish",
            language="es",
            gender="female",
            is_active=False,
            personality_traits="Warm, energetic",
            speaking_style="Expressive",
            bio="Spanish language specialist",
        ),
    ]

    for caster in casters:
        session.add(caster)
    await session.commit()

    # Refresh to get IDs
    for caster in casters:
        await session.refresh(caster)

    return casters


class TestCasterReferenceListing:
    """Test caster reference listing via HTTP API."""

    @pytest.mark.asyncio
    async def test_get_caster_references(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Test fetching all caster references."""

        response = await client.get("/api/v1/casters/references")

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert isinstance(data["items"], list)

    @pytest.mark.asyncio
    async def test_get_caster_references_with_pagination(
        self, client: AsyncClient
    ):
        """Test pagination for caster reference listing."""

        response = await client.get(
            "/api/v1/casters/references",
            params={"limit": 10, "offset": 0}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) <= 10

    @pytest.mark.asyncio
    async def test_get_caster_reference_by_id(
        self, client: AsyncClient, session: AsyncSession, caster_reference_data
    ):
        """Test fetching single caster reference by ID."""
        # Use the first caster from the fixture
        caster = caster_reference_data[0]

        response = await client.get(f"/api/v1/casters/references/{caster.caster_ref_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["caster_ref_id"] == caster.caster_ref_id
        assert "caster_name" in data

    @pytest.mark.asyncio
    async def test_get_nonexistent_caster_returns_404(
        self, client: AsyncClient
    ):
        """Test accessing nonexistent caster returns 404."""

        response = await client.get("/api/v1/casters/references/99999")
        assert response.status_code == 404


class TestCasterReferenceFiltering:
    """Test caster reference filtering via HTTP API."""

    @pytest.mark.asyncio
    async def test_filter_by_language(
        self, client: AsyncClient
    ):
        """Test filtering casters by language."""

        response = await client.get(
            "/api/v1/casters/references",
            params={"language": "en"}
        )

        assert response.status_code == 200
        data = response.json()
        assert all(c["language"] == "en" for c in data["items"])

    @pytest.mark.asyncio
    async def test_filter_by_voice_provider(
        self, client: AsyncClient
    ):
        """Test filtering casters by voice provider."""

        response = await client.get(
            "/api/v1/casters/references",
            params={"voice_provider": "edge-tts"}
        )

        assert response.status_code == 200
        data = response.json()
        assert all(c["voice_provider"] == "edge-tts" for c in data["items"])

    @pytest.mark.asyncio
    async def test_filter_active_only(
        self, client: AsyncClient
    ):
        """Test filtering for active casters only."""

        response = await client.get(
            "/api/v1/casters/references",
            params={"active_only": True}
        )

        assert response.status_code == 200
        data = response.json()
        assert all(c["is_active"] for c in data["items"])

    @pytest.mark.asyncio
    async def test_filter_by_gender(
        self, client: AsyncClient
    ):
        """Test filtering casters by gender."""

        response = await client.get(
            "/api/v1/casters/references",
            params={"gender": "female"}
        )

        assert response.status_code == 200
        data = response.json()
        assert all(
            c["gender"] == "female" for c in data["items"] if c["gender"]
        )


class TestCasterReferenceSearch:
    """Test caster reference search via HTTP API."""

    @pytest.mark.asyncio
    async def test_search_casters(
        self, client: AsyncClient, caster_reference_data
    ):
        """Test searching casters by name."""

        response = await client.get(
            "/api/v1/casters/references",
            params={"search": "Alex"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) > 0
        # Should match casters with "Alex" in name (Alex Thompson from fixture)

    @pytest.mark.asyncio
    async def test_search_case_insensitive(
        self, client: AsyncClient
    ):
        """Test search is case insensitive."""

        response_lower = await client.get(
            "/api/v1/casters/references",
            params={"search": "alex"}
        )

        response_upper = await client.get(
            "/api/v1/casters/references",
            params={"search": "ALEX"}
        )

        assert response_lower.status_code == 200
        assert response_upper.status_code == 200

        data_lower = response_lower.json()
        data_upper = response_upper.json()

        # Should return same results
        assert len(data_lower["items"]) == len(data_upper["items"])


class TestCasterReferenceStatistics:
    """Test caster reference statistics via HTTP API."""

    @pytest.mark.asyncio
    async def test_get_caster_statistics(
        self, client: AsyncClient
    ):
        """Test getting overall caster statistics."""

        response = await client.get("/api/v1/casters/references/statistics")

        assert response.status_code == 200
        data = response.json()
        assert "total_casters" in data
        assert "active_casters" in data
        assert "languages" in data
        assert "voice_providers" in data


class TestInputValidation:
    """Test input validation for caster reference API."""

    @pytest.mark.asyncio
    async def test_invalid_limit_returns_422(
        self, client: AsyncClient
    ):
        """Test invalid limit parameter."""

        response = await client.get(
            "/api/v1/casters/references",
            params={"limit": -1}
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_invalid_offset_returns_422(
        self, client: AsyncClient
    ):
        """Test invalid offset parameter."""

        response = await client.get(
            "/api/v1/casters/references",
            params={"offset": -1}
        )

        assert response.status_code == 422
