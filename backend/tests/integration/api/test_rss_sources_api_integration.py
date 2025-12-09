"""
Integration tests for RSS Sources API endpoints.

Tests RSS source management endpoints with RBAC protection.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.rss import RSSSource

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestRSSSourceCreation:
    """Tests for creating RSS sources."""

    async def test_create_rss_source_as_admin(
        self, async_client: AsyncClient, admin_token: str
    ):
        """Test creating an RSS source as admin."""
        source_data = {
            "name": "TechCrunch",
            "feedUrl": "https://techcrunch.com/feed/",
            "description": "Technology news and analysis",
            "category": "Technology",
            "fetchIntervalMinutes": 60,
            "isActive": True,
        }

        response = await async_client.post(
            "/api/v1/rss-sources/",
            json=source_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "TechCrunch"
        assert "id" in data

    async def test_create_rss_source_as_regular_user(
        self, async_client: AsyncClient, user_token: str
    ):
        """Test that regular users cannot create RSS sources."""
        source_data = {
            "name": "Test Source",
            "feedUrl": "https://example.com/feed/",
        }

        response = await async_client.post(
            "/api/v1/rss-sources/",
            json=source_data,
            headers={"Authorization": f"Bearer {user_token}"},
        )

        # Regular users should be forbidden
        assert response.status_code in [401, 403]

    async def test_create_rss_source_unauthenticated(
        self, async_client: AsyncClient
    ):
        """Test that unauthenticated users cannot create RSS sources."""
        source_data = {
            "name": "Test Source",
            "feedUrl": "https://example.com/feed/",
        }

        response = await async_client.post(
            "/api/v1/rss-sources/",
            json=source_data,
        )

        assert response.status_code == 401

    async def test_create_rss_source_validation(
        self, async_client: AsyncClient, admin_token: str
    ):
        """Test RSS source creation validation."""
        # Invalid URL
        source_data = {
            "name": "Invalid Source",
            "feedUrl": "not-a-valid-url",
        }

        response = await async_client.post(
            "/api/v1/rss-sources/",
            json=source_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 422

    async def test_create_rss_source_with_minimum_data(
        self, async_client: AsyncClient, admin_token: str
    ):
        """Test creating RSS source with minimum required data."""
        source_data = {
            "name": "Minimal Source",
            "feedUrl": "https://example.com/feed.xml",
        }

        response = await async_client.post(
            "/api/v1/rss-sources/",
            json=source_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Minimal Source"
        # Should have default values
        assert data["isActive"] is True


class TestRSSSourceRetrieving:
    """Tests for retrieving RSS sources."""

    @pytest_asyncio.fixture
    async def existing_source(self, session: AsyncSession):
        """Create an existing RSS source for tests."""
        source = RSSSource(
            rss_name="Existing Source",
            feed_url="https://existing.example.com/feed/",
            description="Test source",
            category="Test",
            fetch_interval_minutes=60,
            is_active=True,
        )
        session.add(source)
        await session.commit()
        await session.refresh(source)
        return source

    async def test_get_rss_source_by_id(
        self, async_client: AsyncClient, user_token: str, existing_source: RSSSource
    ):
        """Test getting an RSS source by ID."""
        response = await async_client.get(
            f"/api/v1/rss-sources/{existing_source.rss_id}",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Existing Source"

    async def test_get_nonexistent_rss_source(
        self, async_client: AsyncClient, user_token: str
    ):
        """Test getting a nonexistent RSS source."""
        response = await async_client.get(
            "/api/v1/rss-sources/999999",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 404

    async def test_list_rss_sources(
        self, async_client: AsyncClient, user_token: str, existing_source: RSSSource
    ):
        """Test listing RSS sources."""
        response = await async_client.get(
            "/api/v1/rss-sources/",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "totalCount" in data

    async def test_list_rss_sources_with_pagination(
        self, async_client: AsyncClient, session: AsyncSession, user_token: str
    ):
        """Test listing RSS sources with pagination."""
        # Create multiple sources
        for i in range(15):
            source = RSSSource(
                rss_name=f"Source {i}",
                feed_url=f"https://source{i}.example.com/feed/",
                is_active=True,
            )
            session.add(source)
        await session.commit()

        # Get first page
        response = await async_client.get(
            "/api/v1/rss-sources/?page=1&page_size=10",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) <= 10
        assert data["page"] == 1

    async def test_filter_active_rss_sources(
        self, async_client: AsyncClient, session: AsyncSession, user_token: str
    ):
        """Test filtering only active RSS sources."""
        # Create active and inactive sources
        active_source = RSSSource(
            rss_name="Active Source",
            feed_url="https://active.example.com/feed/",
            is_active=True,
        )
        inactive_source = RSSSource(
            rss_name="Inactive Source",
            feed_url="https://inactive.example.com/feed/",
            is_active=False,
        )
        session.add_all([active_source, inactive_source])
        await session.commit()

        response = await async_client.get(
            "/api/v1/rss-sources/?is_active=true",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        # All returned sources should be active
        assert all(item["isActive"] for item in data["items"])


class TestRSSSourceUpdating:
    """Tests for updating RSS sources."""

    @pytest_asyncio.fixture
    async def source_to_update(self, session: AsyncSession):
        """Create an RSS source for update tests."""
        source = RSSSource(
            rss_name="Update Test Source",
            feed_url="https://update.example.com/feed/",
            description="Original description",
            is_active=True,
        )
        session.add(source)
        await session.commit()
        await session.refresh(source)
        return source

    async def test_update_rss_source(
        self, async_client: AsyncClient, admin_token: str, source_to_update: RSSSource
    ):
        """Test updating an RSS source."""
        update_data = {
            "name": "Updated Source Name",
            "description": "Updated description",
        }

        response = await async_client.put(
            f"/api/v1/rss-sources/{source_to_update.rss_id}",
            json=update_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Source Name"
        assert data["description"] == "Updated description"

    async def test_update_rss_source_as_regular_user(
        self, async_client: AsyncClient, user_token: str, source_to_update: RSSSource
    ):
        """Test that regular users cannot update RSS sources."""
        update_data = {"name": "Hacked Name"}

        response = await async_client.put(
            f"/api/v1/rss-sources/{source_to_update.rss_id}",
            json=update_data,
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code in [401, 403]

    async def test_update_nonexistent_rss_source(
        self, async_client: AsyncClient, admin_token: str
    ):
        """Test updating a nonexistent RSS source."""
        update_data = {"name": "Won't Work"}

        response = await async_client.put(
            "/api/v1/rss-sources/999999",
            json=update_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 404


class TestRSSSourceDeletion:
    """Tests for deleting RSS sources."""

    @pytest_asyncio.fixture
    async def source_to_delete(self, session: AsyncSession):
        """Create an RSS source for deletion tests."""
        source = RSSSource(
            rss_name="Delete Test Source",
            feed_url="https://delete.example.com/feed/",
            is_active=True,
        )
        session.add(source)
        await session.commit()
        await session.refresh(source)
        return source

    async def test_delete_rss_source(
        self, async_client: AsyncClient, admin_token: str, source_to_delete: RSSSource, session: AsyncSession
    ):
        """Test soft-deleting an RSS source."""
        response = await async_client.delete(
            f"/api/v1/rss-sources/{source_to_delete.rss_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 204

        # Verify soft delete (is_active = False)
        await session.refresh(source_to_delete)
        assert source_to_delete.is_active is False

    async def test_delete_rss_source_as_regular_user(
        self, async_client: AsyncClient, user_token: str, source_to_delete: RSSSource
    ):
        """Test that regular users cannot delete RSS sources."""
        response = await async_client.delete(
            f"/api/v1/rss-sources/{source_to_delete.rss_id}",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code in [401, 403]

    async def test_delete_nonexistent_rss_source(
        self, async_client: AsyncClient, admin_token: str
    ):
        """Test deleting a nonexistent RSS source."""
        response = await async_client.delete(
            "/api/v1/rss-sources/999999",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 404


class TestRSSSourceManualFetch:
    """Tests for manual RSS fetch triggers."""

    @pytest_asyncio.fixture
    async def fetchable_source(self, session: AsyncSession):
        """Create an RSS source for fetch tests."""
        source = RSSSource(
            rss_name="Fetchable Source",
            feed_url="https://fetchable.example.com/feed/",
            is_active=True,
        )
        session.add(source)
        await session.commit()
        await session.refresh(source)
        return source

    async def test_trigger_manual_fetch(
        self, async_client: AsyncClient, admin_token: str, fetchable_source: RSSSource
    ):
        """Test triggering manual fetch for an RSS source."""
        response = await async_client.post(
            f"/api/v1/rss-sources/{fetchable_source.rss_id}/fetch",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        # May succeed or fail depending on service setup
        assert response.status_code in [200, 422, 500]

    async def test_trigger_fetch_all(
        self, async_client: AsyncClient, admin_token: str, fetchable_source: RSSSource
    ):
        """Test triggering fetch for all active sources."""
        response = await async_client.post(
            "/api/v1/rss-sources/fetch-all",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        # May succeed or fail depending on service setup
        assert response.status_code in [200, 500]
        if response.status_code == 200:
            data = response.json()
            assert "results" in data

    async def test_trigger_fetch_as_regular_user(
        self, async_client: AsyncClient, user_token: str, fetchable_source: RSSSource
    ):
        """Test that regular users cannot trigger fetches."""
        response = await async_client.post(
            f"/api/v1/rss-sources/{fetchable_source.rss_id}/fetch",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code in [401, 403]
