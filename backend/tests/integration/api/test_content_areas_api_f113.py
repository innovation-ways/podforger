"""
Integration tests for F113: Content Areas API default_cover_filename field.

Tests that the content areas API endpoints correctly return the
defaultCoverFilename field for content-area-specific default podcast covers.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete

from app.models.content_area import ContentArea

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


@pytest_asyncio.fixture
async def content_area_with_cover(session: AsyncSession) -> ContentArea:
    """Create a content area with default_cover_filename for testing."""
    content_area = ContentArea(
        name="F113 Test Technology",
        slug="f113-test-technology",
        description="Test tech area with cover",
        icon_name="cpu",
        display_order=100,
        is_active=True,
        default_cover_filename="tech_ai.png"
    )
    session.add(content_area)
    await session.flush()
    await session.refresh(content_area)
    return content_area


@pytest_asyncio.fixture
async def content_area_without_cover(session: AsyncSession) -> ContentArea:
    """Create a content area without default_cover_filename for testing."""
    content_area = ContentArea(
        name="F113 Test No Cover",
        slug="f113-test-no-cover",
        description="Test area without cover",
        icon_name="help",
        display_order=101,
        is_active=True,
        default_cover_filename=None
    )
    session.add(content_area)
    await session.flush()
    await session.refresh(content_area)
    return content_area


class TestContentAreasApiDefaultCoverFilename:
    """Integration tests for content areas API with default_cover_filename."""

    async def test_list_content_areas_returns_default_cover_filename(
        self,
        authenticated_client: AsyncClient,
        content_area_with_cover: ContentArea
    ):
        """Verify GET /podcasts/content-areas returns defaultCoverFilename."""
        response = await authenticated_client.get("/api/v1/podcasts/content-areas")
        assert response.status_code == 200

        data = response.json()
        # Handle both response formats (list or nested in contentAreas key)
        content_areas = data.get("contentAreas", data) if isinstance(data, dict) else data

        # Find our test content area
        test_area = next(
            (ca for ca in content_areas if ca["slug"] == "f113-test-technology"),
            None
        )
        assert test_area is not None, f"Test content area not found in {[ca['slug'] for ca in content_areas]}"
        assert "defaultCoverFilename" in test_area
        assert test_area["defaultCoverFilename"] == "tech_ai.png"

    async def test_list_content_areas_returns_null_default_cover_filename(
        self,
        authenticated_client: AsyncClient,
        content_area_without_cover: ContentArea
    ):
        """Verify API returns null for content areas without default cover."""
        response = await authenticated_client.get("/api/v1/podcasts/content-areas")
        assert response.status_code == 200

        data = response.json()
        content_areas = data.get("contentAreas", data) if isinstance(data, dict) else data

        test_area = next(
            (ca for ca in content_areas if ca["slug"] == "f113-test-no-cover"),
            None
        )
        assert test_area is not None
        assert "defaultCoverFilename" in test_area
        assert test_area["defaultCoverFilename"] is None

    async def test_admin_list_content_areas_returns_default_cover_filename(
        self,
        client_admin: AsyncClient,
        content_area_with_cover: ContentArea
    ):
        """Verify GET /admin/content-areas returns defaultCoverFilename."""
        response = await client_admin.get("/api/v1/admin/content-areas")
        assert response.status_code == 200

        data = response.json()
        content_areas = data if isinstance(data, list) else data.get("data", [])

        test_area = next(
            (ca for ca in content_areas if ca["slug"] == "f113-test-technology"),
            None
        )
        assert test_area is not None
        assert "defaultCoverFilename" in test_area
        assert test_area["defaultCoverFilename"] == "tech_ai.png"

    async def test_admin_get_single_content_area_returns_default_cover_filename(
        self,
        client_admin: AsyncClient,
        content_area_with_cover: ContentArea
    ):
        """Verify GET /admin/content-areas/{id} returns defaultCoverFilename."""
        response = await client_admin.get(
            f"/api/v1/admin/content-areas/{content_area_with_cover.content_area_id}"
        )
        assert response.status_code == 200

        data = response.json()
        assert "defaultCoverFilename" in data
        assert data["defaultCoverFilename"] == "tech_ai.png"

    async def test_admin_get_content_area_null_cover_returns_null(
        self,
        client_admin: AsyncClient,
        content_area_without_cover: ContentArea
    ):
        """Verify GET /admin/content-areas/{id} returns null for no cover."""
        response = await client_admin.get(
            f"/api/v1/admin/content-areas/{content_area_without_cover.content_area_id}"
        )
        assert response.status_code == 200

        data = response.json()
        assert "defaultCoverFilename" in data
        assert data["defaultCoverFilename"] is None


class TestContentAreasApiResponseSchema:
    """Tests for content areas API response schema with F113 field."""

    async def test_content_area_response_contains_all_expected_fields(
        self,
        client_admin: AsyncClient,
        content_area_with_cover: ContentArea
    ):
        """Verify response contains all expected fields including defaultCoverFilename."""
        response = await client_admin.get(
            f"/api/v1/admin/content-areas/{content_area_with_cover.content_area_id}"
        )
        assert response.status_code == 200

        data = response.json()

        # All expected fields should be present
        expected_fields = [
            "contentAreaId",
            "name",
            "slug",
            "description",
            "iconName",
            "displayOrder",
            "isActive",
            "defaultCoverFilename",  # F113 field
            "createdAt",
            "updatedAt",
        ]

        for field in expected_fields:
            assert field in data, f"Missing expected field: {field}"

    async def test_content_area_list_response_schema(
        self,
        authenticated_client: AsyncClient,
        content_area_with_cover: ContentArea
    ):
        """Verify list response contains defaultCoverFilename for all items."""
        response = await authenticated_client.get("/api/v1/podcasts/content-areas")
        assert response.status_code == 200

        data = response.json()
        content_areas = data.get("contentAreas", data) if isinstance(data, dict) else data

        # All content areas should have the defaultCoverFilename field
        for area in content_areas:
            assert "defaultCoverFilename" in area, f"Missing defaultCoverFilename in area: {area.get('slug')}"


class TestContentAreasApiWithAllFilenames:
    """Test content areas with all expected F113 filenames."""

    @pytest_asyncio.fixture
    async def all_content_areas_with_covers(self, session: AsyncSession) -> list[ContentArea]:
        """Create content areas with all F113 specified filenames."""
        # Mapping from F113 design document
        content_area_data = [
            ("F113 Society & Culture", "f113-society-culture", "society_culture.png"),
            ("F113 Health & Wellness", "f113-health-wellness", "health_wellness.png"),
            ("F113 Science & Discovery", "f113-science-discovery", "science_discovery.png"),
            ("F113 History & Ideas", "f113-history-ideas", "history_ideas.png"),
            ("F113 Business & Career", "f113-business-career", "business_career.png"),
            ("F113 Finance & Investing", "f113-finance-investing", "finance_investing.png"),
            ("F113 Technology & AI", "f113-technology-ai", "tech_ai.png"),
            ("F113 Lifestyle & Hobbies", "f113-lifestyle-hobbies", "lyfestyle_hobbies.png"),  # Note: intentional typo
            ("F113 Parenting & Family", "f113-parenting-family", "parenting_family.png"),
            ("F113 Arts & Creativity", "f113-arts-creativity", "arts_creativity.png"),
            ("F113 News & Current Events", "f113-news-current-events", "news_events.png"),
        ]

        content_areas = []
        for i, (name, slug, filename) in enumerate(content_area_data):
            area = ContentArea(
                name=name,
                slug=slug,
                description=f"Test {name} area",
                display_order=200 + i,
                is_active=True,
                default_cover_filename=filename
            )
            session.add(area)
            content_areas.append(area)

        await session.flush()
        for area in content_areas:
            await session.refresh(area)

        return content_areas

    async def test_all_content_areas_return_correct_filenames(
        self,
        authenticated_client: AsyncClient,
        all_content_areas_with_covers: list[ContentArea]
    ):
        """Verify all content areas return their correct defaultCoverFilename."""
        response = await authenticated_client.get("/api/v1/podcasts/content-areas")
        assert response.status_code == 200

        data = response.json()
        content_areas = data.get("contentAreas", data) if isinstance(data, dict) else data

        # Build a lookup from the response
        response_lookup = {ca["slug"]: ca.get("defaultCoverFilename") for ca in content_areas}

        # Verify each expected content area
        expected_mappings = {
            "f113-society-culture": "society_culture.png",
            "f113-health-wellness": "health_wellness.png",
            "f113-science-discovery": "science_discovery.png",
            "f113-history-ideas": "history_ideas.png",
            "f113-business-career": "business_career.png",
            "f113-finance-investing": "finance_investing.png",
            "f113-technology-ai": "tech_ai.png",
            "f113-lifestyle-hobbies": "lyfestyle_hobbies.png",
            "f113-parenting-family": "parenting_family.png",
            "f113-arts-creativity": "arts_creativity.png",
            "f113-news-current-events": "news_events.png",
        }

        for slug, expected_filename in expected_mappings.items():
            assert slug in response_lookup, f"Content area {slug} not found in response"
            assert response_lookup[slug] == expected_filename, \
                f"Content area {slug} has wrong filename: {response_lookup[slug]} != {expected_filename}"
