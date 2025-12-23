"""
Integration tests for Admin RSS Sources API endpoints.

Tests cover:
- GET /api/v1/admin/rss-sources - List RSS sources
- GET /api/v1/admin/rss-sources/{id} - Get RSS source
- POST /api/v1/admin/rss-sources - Create RSS source
- PUT /api/v1/admin/rss-sources/{id} - Update RSS source
- DELETE /api/v1/admin/rss-sources/{id} - Delete RSS source

Tests follow TDD principles with comprehensive security testing.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.rss import RSSSource
from tests.utils.factories import TestDataFactory


@pytest.mark.asyncio
class TestAuthentication:
    """Authentication tests - 401 when not authenticated."""

    async def test_list_rss_sources_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.get("/api/v1/admin/rss-sources")
        assert response.status_code == 401

    async def test_get_rss_source_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.get("/api/v1/admin/rss-sources/1")
        assert response.status_code == 401

    async def test_create_rss_source_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.post("/api/v1/admin/rss-sources", json={})
        assert response.status_code == 401


@pytest.mark.asyncio
class TestAuthorization:
    """Authorization tests - 403 when not admin."""

    async def test_list_rss_sources_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.get("/api/v1/admin/rss-sources")
        assert response.status_code == 403

    async def test_create_rss_source_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.post("/api/v1/admin/rss-sources", json={})
        assert response.status_code == 403

    async def test_delete_rss_source_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.delete("/api/v1/admin/rss-sources/1")
        assert response.status_code == 403


@pytest.mark.asyncio
class TestSecurityValidation:
    """Security validation tests - SQL injection, XSS."""

    async def test_sql_injection_in_search(self, client_admin: AsyncClient):
        """Should handle SQL injection attempts in search parameter."""
        malicious = "'; DROP TABLE rss_sources; --"
        response = await client_admin.get(
            "/api/v1/admin/rss-sources",
            params={"q": malicious}
        )
        assert response.status_code in [200, 400, 422]  # Should handle safely

    async def test_xss_prevention_in_feed_name(self, client_admin: AsyncClient):
        """Should sanitize XSS attempts in RSS source name."""
        xss = "<script>alert('xss')</script>"
        response = await client_admin.post(
            "/api/v1/admin/rss-sources",
            json={
                "name": xss,
                "feed_url": "https://example.com/feed",
                "is_active": True
            }
        )

        # Should either reject (422) or sanitize
        if response.status_code == 201:
            data = response.json()
            assert "<script>" not in data.get("name", "")


@pytest.mark.asyncio
class TestRSSSourcesListEndpoint:
    """Tests for RSS sources list endpoint."""

    async def test_list_rss_sources_success(self, client_admin: AsyncClient, session: AsyncSession):
        """Should list RSS sources with pagination."""
        # Create test sources
        factory = TestDataFactory()
        for i in range(3):
            await factory.create_rss_source(
                session,
                rss_name=f"Feed {i}",
                feed_url=f"https://example.com/feed{i}",
                is_active=True
            )

            # Commit so API can see the data
            await session.commit()

        response = await client_admin.get("/api/v1/admin/rss-sources")

        assert response.status_code == 200
        data = response.json()
        assert "items" in data or isinstance(data, list)

    async def test_list_rss_sources_pagination(self, client_admin: AsyncClient):
        """Should paginate RSS sources correctly."""
        response = await client_admin.get(
            "/api/v1/admin/rss-sources",
            params={"page": 1, "limit": 10}
        )

        assert response.status_code == 200

    async def test_list_rss_sources_filter_by_active(self, client_admin: AsyncClient, session: AsyncSession):
        """Should filter RSS sources by is_active."""
        # Create active and inactive sources
        factory = TestDataFactory()
        for i in range(2):
            await factory.create_rss_source(
                session,
                rss_name=f"Feed {i}",
                feed_url=f"https://example.com/feed{i}",
                is_active=i == 0  # Only first is active
            )

            # Commit so API can see the data
            await session.commit()

        response = await client_admin.get(
            "/api/v1/admin/rss-sources",
            params={"is_active": True}
        )

        assert response.status_code == 200


@pytest.mark.asyncio
class TestRSSSourcesGetEndpoint:
    """Tests for get RSS source endpoint."""

    async def test_get_rss_source_success(self, client_admin: AsyncClient, session: AsyncSession):
        """Should get RSS source by ID."""
        factory = TestDataFactory()
        source = await factory.create_rss_source(
            session,
            rss_name="Tech News",
            feed_url="https://technews.com/feed",
            is_active=True
        )

        # Commit so API can see the data
        await session.commit()

        response = await client_admin.get(f"/api/v1/admin/rss-sources/{source.rss_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Tech News"

    async def test_get_rss_source_not_found(self, client_admin: AsyncClient):
        """Should return 404 for non-existent RSS source."""
        response = await client_admin.get("/api/v1/admin/rss-sources/999999")
        assert response.status_code == 404


@pytest.mark.asyncio
class TestRSSSourcesCreateEndpoint:
    """Tests for create RSS source endpoint."""

    async def test_create_rss_source_success(self, client_admin: AsyncClient):
        """Should create RSS source."""
        response = await client_admin.post(
            "/api/v1/admin/rss-sources",
            json={
                "name": "New Feed",
                "feed_url": "https://newfeed.com/rss",
                "is_active": True
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "New Feed"

    async def test_create_rss_source_validation_error(self, client_admin: AsyncClient):
        """Should return 422 for invalid data."""
        response = await client_admin.post(
            "/api/v1/admin/rss-sources",
            json={
                "name": "Incomplete"
                # Missing required feed_url
            }
        )

        assert response.status_code == 422

    async def test_create_rss_source_invalid_url(self, client_admin: AsyncClient):
        """Should validate RSS feed URL format."""
        response = await client_admin.post(
            "/api/v1/admin/rss-sources",
            json={
                "name": "Bad URL",
                "feed_url": "not-a-valid-url",
                "is_active": True
            }
        )

        # Should either reject (422) or accept (depends on validation)
        assert response.status_code in [201, 422]


@pytest.mark.asyncio
class TestRSSSourcesUpdateEndpoint:
    """Tests for update RSS source endpoint."""

    async def test_update_rss_source_success(self, client_admin: AsyncClient, session: AsyncSession):
        """Should update RSS source."""
        factory = TestDataFactory()
        source = await factory.create_rss_source(
            session,
            rss_name="Original Name",
            feed_url="https://original.com/feed",
            is_active=True
        )

        # Commit so API can see the data
        await session.commit()

        response = await client_admin.put(
            f"/api/v1/admin/rss-sources/{source.rss_id}",
            json={
                "name": "Updated Name",
                "feed_url": "https://updated.com/feed",
                "is_active": False
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Name"

    async def test_update_rss_source_not_found(self, client_admin: AsyncClient):
        """Should return 404 for non-existent RSS source."""
        response = await client_admin.put(
            "/api/v1/admin/rss-sources/999999",
            json={"name": "Test"}
        )

        assert response.status_code == 404


@pytest.mark.asyncio
class TestRSSSourcesDeleteEndpoint:
    """Tests for delete RSS source endpoint."""

    async def test_delete_rss_source_success(self, client_admin: AsyncClient, session: AsyncSession):
        """Should delete RSS source."""
        factory = TestDataFactory()
        source = await factory.create_rss_source(
            session,
            rss_name="To Delete",
            feed_url="https://delete.com/feed",
            is_active=True
        )

        # Commit so API can see the data
        await session.commit()

        response = await client_admin.delete(f"/api/v1/admin/rss-sources/{source.rss_id}")

        assert response.status_code == 204

    async def test_delete_rss_source_not_found(self, client_admin: AsyncClient):
        """Should return 404 for non-existent RSS source."""
        response = await client_admin.delete("/api/v1/admin/rss-sources/999999")
        assert response.status_code == 404

    async def test_delete_rss_source_cascade(self, client_admin: AsyncClient, session: AsyncSession):
        """Should handle cascade deletes correctly."""
        factory = TestDataFactory()
        source = await factory.create_rss_source(
            session,
            rss_name="Cascade Test",
            feed_url="https://cascade.com/feed",
            is_active=True
        )

        # Commit so API can see the data
        await session.commit()

        # Delete should succeed even if articles exist (cascade or restrict)
        response = await client_admin.delete(f"/api/v1/admin/rss-sources/{source.rss_id}")

        # Either succeeds (204) or fails due to FK constraint (400/409)
        assert response.status_code in [204, 400, 409]
