"""
Integration tests for Content Areas API endpoints.

Tests content area listing and retrieval endpoints.
"""

import pytest
from httpx import AsyncClient, ASGITransport

from fastapi import status

from app.main import app
from app.models.content_area import ContentArea

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestContentAreasAPI:
    """Tests for Content Areas API endpoints."""

    @pytest.fixture
    async def content_areas(self, session) -> list[ContentArea]:
        """Create sample content areas for testing."""
        areas = [
            ContentArea(
                name="Technology",
                slug="technology",
                description="Tech news and updates",
                display_order=1,
                is_active=True,
            ),
            ContentArea(
                name="Business",
                slug="business",
                description="Business and finance news",
                display_order=2,
                is_active=True,
            ),
            ContentArea(
                name="Science",
                slug="science",
                description="Scientific discoveries",
                display_order=3,
                is_active=True,
            ),
            ContentArea(
                name="Deprecated",
                slug="deprecated",
                description="Old content area",
                display_order=99,
                is_active=False,
            ),
        ]
        for area in areas:
            session.add(area)
        await session.commit()
        for area in areas:
            await session.refresh(area)
        return areas

    # =========================================================================
    # GET /admin/content-areas Tests
    # =========================================================================

    async def test_get_content_areas_success(
        self, session, content_areas: list[ContentArea]
    ):
        """Test successful retrieval of all active content areas."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/admin/content-areas")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        # Should return only active content areas
        assert len(data) == 3
        slugs = [area["slug"] for area in data]
        assert "technology" in slugs
        assert "business" in slugs
        assert "science" in slugs
        assert "deprecated" not in slugs  # Inactive should be excluded

    async def test_get_content_areas_ordered_by_display_order(
        self, session, content_areas: list[ContentArea]
    ):
        """Test that content areas are ordered by display_order."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/admin/content-areas")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        # Verify ordering
        display_orders = [area["displayOrder"] for area in data]
        assert display_orders == sorted(display_orders)

    async def test_get_content_areas_filter_by_ids(
        self, session, content_areas: list[ContentArea]
    ):
        """Test filtering content areas by IDs."""
        # Get IDs for technology and science
        tech = next(a for a in content_areas if a.slug == "technology")
        science = next(a for a in content_areas if a.slug == "science")

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/admin/content-areas",
                params={"ids": [tech.content_area_id, science.content_area_id]}
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        # Should only return requested content areas
        assert len(data) == 2
        slugs = [area["slug"] for area in data]
        assert "technology" in slugs
        assert "science" in slugs
        assert "business" not in slugs

    async def test_get_content_areas_empty(self, session):
        """Test listing content areas when none exist."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/admin/content-areas")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data == []

    async def test_get_content_areas_only_inactive(self, session):
        """Test when all content areas are inactive."""
        inactive = ContentArea(
            name="Inactive Only",
            slug="inactive",
            description="Only inactive area",
            display_order=1,
            is_active=False,
        )
        session.add(inactive)
        await session.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/admin/content-areas")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data == []  # No active areas to return

    async def test_get_content_areas_filter_by_single_id(
        self, session, content_areas: list[ContentArea]
    ):
        """Test filtering by single ID."""
        tech = next(a for a in content_areas if a.slug == "technology")

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/admin/content-areas",
                params={"ids": [tech.content_area_id]}
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data) == 1
        assert data[0]["slug"] == "technology"

    async def test_get_content_areas_filter_by_nonexistent_ids(
        self, session, content_areas: list[ContentArea]
    ):
        """Test filtering by IDs that don't exist."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/admin/content-areas",
                params={"ids": [999999, 888888]}
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data == []

    # =========================================================================
    # GET /admin/content-areas/{content_area_id} Tests
    # =========================================================================

    async def test_get_content_area_by_id_success(
        self, session, content_areas: list[ContentArea]
    ):
        """Test successful retrieval of single content area."""
        tech = next(a for a in content_areas if a.slug == "technology")

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                f"/api/v1/admin/content-areas/{tech.content_area_id}"
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["contentAreaId"] == tech.content_area_id
        assert data["name"] == "Technology"
        assert data["slug"] == "technology"
        assert data["description"] == "Tech news and updates"
        assert data["displayOrder"] == 1
        assert data["isActive"] is True

    async def test_get_content_area_by_id_not_found(self, session):
        """Test retrieval of non-existent content area."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/admin/content-areas/999999")

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "not found" in response.json()["detail"].lower()

    async def test_get_content_area_inactive_still_returns(
        self, session, content_areas: list[ContentArea]
    ):
        """Test that individual lookup can return inactive content areas."""
        deprecated = next(a for a in content_areas if a.slug == "deprecated")

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                f"/api/v1/admin/content-areas/{deprecated.content_area_id}"
            )

        # Individual lookup doesn't filter by is_active
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["slug"] == "deprecated"
        assert data["isActive"] is False

    # =========================================================================
    # Response Schema Tests
    # =========================================================================

    async def test_content_area_response_schema(
        self, session, content_areas: list[ContentArea]
    ):
        """Test that response matches expected schema."""
        tech = next(a for a in content_areas if a.slug == "technology")

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                f"/api/v1/admin/content-areas/{tech.content_area_id}"
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        # Verify all expected fields are present
        assert "contentAreaId" in data
        assert "name" in data
        assert "slug" in data
        assert "description" in data
        assert "displayOrder" in data
        assert "isActive" in data

    async def test_content_area_list_response_schema(
        self, session, content_areas: list[ContentArea]
    ):
        """Test that list response matches expected schema."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/admin/content-areas")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        assert isinstance(data, list)
        for item in data:
            assert "contentAreaId" in item
            assert "name" in item
            assert "slug" in item

    # =========================================================================
    # Edge Cases
    # =========================================================================

    async def test_get_content_areas_same_display_order(self, session):
        """Test ordering when multiple areas have same display_order."""
        areas = [
            ContentArea(
                name="Alpha Area",
                slug="alpha",
                description="First alphabetically",
                display_order=1,
                is_active=True,
            ),
            ContentArea(
                name="Zebra Area",
                slug="zebra",
                description="Last alphabetically",
                display_order=1,  # Same display_order
                is_active=True,
            ),
        ]
        for area in areas:
            session.add(area)
        await session.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/admin/content-areas")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        # Should be ordered by display_order first, then name
        assert len(data) == 2
        names = [area["name"] for area in data]
        assert names[0] == "Alpha Area"  # Alphabetically first with same display_order
        assert names[1] == "Zebra Area"

    async def test_get_content_areas_special_characters_in_name(self, session):
        """Test content area with special characters in name."""
        area = ContentArea(
            name="Tech & Innovation (2025)",
            slug="tech-innovation-2025",
            description="Special characters test",
            display_order=1,
            is_active=True,
        )
        session.add(area)
        await session.commit()
        await session.refresh(area)

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                f"/api/v1/admin/content-areas/{area.content_area_id}"
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["name"] == "Tech & Innovation (2025)"

    async def test_get_content_areas_unicode_content(self, session):
        """Test content area with unicode characters."""
        area = ContentArea(
            name="Технологии",  # Russian for "Technologies"
            slug="technologies-ru",
            description="Unicode content area",
            display_order=1,
            is_active=True,
        )
        session.add(area)
        await session.commit()
        await session.refresh(area)

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                f"/api/v1/admin/content-areas/{area.content_area_id}"
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["name"] == "Технологии"

    async def test_get_content_areas_filter_ids_with_mixed_validity(
        self, session, content_areas: list[ContentArea]
    ):
        """Test filtering with mix of valid and invalid IDs."""
        tech = next(a for a in content_areas if a.slug == "technology")

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/admin/content-areas",
                params={"ids": [tech.content_area_id, 999999]}
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        # Should only return the valid one
        assert len(data) == 1
        assert data[0]["slug"] == "technology"

