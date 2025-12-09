"""
Integration tests for Admin RSS Sources API.

Tests all CRUD operations with proper field mappings between frontend and backend.
Addresses issues with field naming mismatches (name vs rss_name, etc.)
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.rss import RSSSource
from app.models.user import User


class TestAdminRSSSourcesList:
    """Test listing RSS sources with all fields."""

    @pytest.mark.asyncio
    async def test_list_rss_sources_returns_all_fields(
        self,
        client_admin: AsyncClient,
        session: AsyncSession,

    ):
        """Should return id, name, category, is_active, fetch_interval_minutes, last_fetched_at in list."""
        # Create test RSS source with all fields
        source = RSSSource(
            rss_name="TechCrunch",
            feed_url="https://techcrunch.com/feed/",
            description="Technology news",
            category="Technology",
            fetch_interval_minutes=60,
            is_active=True,
        )
        session.add(source)
        await session.commit()
        await session.refresh(source)

        # List sources
        response = await client_admin.get(
            "/api/v1/admin/rss-sources",
        )

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert len(data["items"]) > 0

        item = data["items"][0]
        # Verify all required fields are present
        assert "id" in item
        assert "name" in item
        assert "feed_url" in item
        assert "description" in item
        assert "category" in item
        assert "is_active" in item
        assert "fetch_interval_minutes" in item
        assert "last_fetched_at" in item
        assert "created_at" in item
        assert "updated_at" in item

        # Verify field values
        assert item["name"] == "TechCrunch"
        assert item["category"] == "Technology"
        assert item["description"] == "Technology news"
        assert item["isActive"] is True
        assert item["fetchIntervalMinutes"] == 60

    @pytest.mark.asyncio
    async def test_list_filters_by_is_active(
        self,
        client_admin: AsyncClient,
        session: AsyncSession,

    ):
        """Should filter RSS sources by is_active status."""
        # Create active and inactive sources with unique names for identification
        active_source = RSSSource(
            rss_name="Active Source Filter Test",
            feed_url="https://active-filter-test.com/feed/",
            is_active=True,
        )
        inactive_source = RSSSource(
            rss_name="Inactive Source Filter Test",
            feed_url="https://inactive-filter-test.com/feed/",
            is_active=False,
        )
        session.add_all([active_source, inactive_source])
        await session.commit()
        await session.refresh(active_source)
        await session.refresh(inactive_source)

        # Filter by active - use isActive (the alias) as query param
        response = await client_admin.get(
            "/api/v1/admin/rss-sources?isActive=true",
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) >= 1
        # Verify ALL returned items have isActive=True (filter is working)
        assert all(item["isActive"] is True for item in data["items"])
        # Verify our active source is in the results
        assert any(item["name"] == "Active Source Filter Test" for item in data["items"])
        # Verify our inactive source is NOT in the results
        assert not any(item["name"] == "Inactive Source Filter Test" for item in data["items"])

    @pytest.mark.asyncio
    async def test_list_filters_by_category(
        self,
        client_admin: AsyncClient,
        session: AsyncSession,

    ):
        """Should filter RSS sources by category."""
        # Create sources with different categories
        tech_source = RSSSource(
            rss_name="Tech Source",
            feed_url="https://tech.com/feed/",
            category="Technology",
        )
        business_source = RSSSource(
            rss_name="Business Source",
            feed_url="https://business.com/feed/",
            category="Business",
        )
        session.add_all([tech_source, business_source])
        await session.commit()

        # Filter by Technology
        response = await client_admin.get(
            "/api/v1/admin/rss-sources?category=Technology",
        )

        assert response.status_code == 200
        data = response.json()
        assert all(item["category"] == "Technology" for item in data["items"])


class TestAdminRSSSourcesGet:
    """Test getting single RSS source."""

    @pytest.mark.asyncio
    async def test_get_rss_source_by_id_returns_complete_data(
        self,
        client_admin: AsyncClient,
        session: AsyncSession,

    ):
        """Should return all fields including name, category, description, and timestamps."""
        # Create test source
        source = RSSSource(
            rss_name="Complete Source",
            feed_url="https://complete.com/feed/",
            description="Complete description",
            category="Technology",
            fetch_interval_minutes=120,
            is_active=True,
        )
        session.add(source)
        await session.commit()
        await session.refresh(source)

        # Get source
        response = await client_admin.get(
            f"/api/v1/admin/rss-sources/{source.rss_id}",
        )

        assert response.status_code == 200
        data = response.json()

        # Verify all fields present and correct
        assert data["id"] == source.rss_id
        assert data["name"] == "Complete Source"
        assert data["feedUrl"] == "https://complete.com/feed/"
        assert data["description"] == "Complete description"
        assert data["category"] == "Technology"
        assert data["fetchIntervalMinutes"] == 120
        assert data["isActive"] is True
        assert "last_fetched_at" in data
        assert "created_at" in data
        assert "updated_at" in data

    @pytest.mark.asyncio
    async def test_get_nonexistent_rss_source_returns_404(
        self,
        client_admin: AsyncClient,
    ):
        """Should return 404 for nonexistent RSS source."""
        response = await client_admin.get(
            "/api/v1/admin/rss-sources/99999",
        )

        assert response.status_code == 404


class TestAdminRSSSourcesCreate:
    """Test creating RSS sources."""

    @pytest.mark.asyncio
    async def test_create_rss_source_with_valid_data(
        self,
        client_admin: AsyncClient,
        session: AsyncSession,

    ):
        """Should create RSS source with all fields using correct field names."""
        payload = {
            "name": "New Source",
            "feed_url": "https://newsource.com/feed/",
            "description": "A new RSS source",
            "category": "Technology",
            "is_active": True,
            "fetch_interval_minutes": 60,
        }

        response = await client_admin.post(
            "/api/v1/admin/rss-sources",
            json=payload,
        )

        assert response.status_code == 201
        data = response.json()

        # Verify response contains all fields
        assert data["name"] == "New Source"
        assert data["feedUrl"] == "https://newsource.com/feed/"
        assert data["description"] == "A new RSS source"
        assert data["category"] == "Technology"
        assert data["isActive"] is True
        assert data["fetchIntervalMinutes"] == 60
        assert "id" in data
        assert "created_at" in data
        assert "updated_at" in data

        # Verify database record
        result = await session.execute(
            select(RSSSource).where(RSSSource.rss_id == data["id"])
        )
        source = result.scalar_one()
        assert source.rss_name == "New Source"
        assert source.description == "A new RSS source"
        assert source.category == "Technology"

    @pytest.mark.asyncio
    async def test_create_rss_source_validates_url(
        self,
        client_admin: AsyncClient,
    ):
        """Should reject invalid URLs."""
        payload = {
            "name": "Invalid Source",
            "feed_url": "not-a-valid-url",
            "is_active": True,
            "fetch_interval_minutes": 60,
        }

        response = await client_admin.post(
            "/api/v1/admin/rss-sources",
            json=payload,
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_create_rss_source_rejects_duplicate_url(
        self,
        client_admin: AsyncClient,
        session: AsyncSession,

    ):
        """Should reject duplicate feed URLs."""
        # Create existing source
        existing = RSSSource(
            rss_name="Existing",
            feed_url="https://existing.com/feed/",
        )
        session.add(existing)
        await session.commit()

        # Try to create duplicate
        payload = {
            "name": "Duplicate",
            "feed_url": "https://existing.com/feed/",
            "is_active": True,
            "fetch_interval_minutes": 60,
        }

        response = await client_admin.post(
            "/api/v1/admin/rss-sources",
            json=payload,
        )

        assert response.status_code == 400


class TestAdminRSSSourcesUpdate:
    """Test updating RSS sources."""

    @pytest.mark.asyncio
    async def test_update_rss_source_persists_changes(
        self,
        client_admin: AsyncClient,
        session: AsyncSession,

    ):
        """Should update all fields including name, category, description in database."""
        # Create source
        source = RSSSource(
            rss_name="Original Name",
            feed_url="https://original.com/feed/",
            description="Original description",
            category="Technology",
            fetch_interval_minutes=60,
            is_active=True,
        )
        session.add(source)
        await session.commit()
        await session.refresh(source)

        # Update source
        payload = {
            "name": "Updated Name",
            "description": "Updated description",
            "category": "Business",
            "fetch_interval_minutes": 120,
            "is_active": False,
        }

        response = await client_admin.put(
            f"/api/v1/admin/rss-sources/{source.rss_id}",
            json=payload,
        )

        assert response.status_code == 200
        data = response.json()

        # Verify response
        assert data["name"] == "Updated Name"
        assert data["description"] == "Updated description"
        assert data["category"] == "Business"
        assert data["fetchIntervalMinutes"] == 120
        assert data["isActive"] is False

        # Verify database
        await session.refresh(source)
        assert source.rss_name == "Updated Name"
        assert source.description == "Updated description"
        assert source.category == "Business"
        assert source.fetch_interval_minutes == 120
        assert source.is_active is False

    @pytest.mark.asyncio
    async def test_update_rss_source_partial_update(
        self,
        client_admin: AsyncClient,
        session: AsyncSession,

    ):
        """Should allow updating only some fields (PATCH semantics with PUT)."""
        # Create source
        source = RSSSource(
            rss_name="Original",
            feed_url="https://original.com/feed/",
            category="Technology",
            fetch_interval_minutes=60,
        )
        session.add(source)
        await session.commit()
        await session.refresh(source)

        # Update only name
        payload = {"name": "Updated Name"}

        response = await client_admin.put(
            f"/api/v1/admin/rss-sources/{source.rss_id}",
            json=payload,
        )

        assert response.status_code == 200
        data = response.json()

        # Name updated, other fields unchanged
        assert data["name"] == "Updated Name"
        assert data["category"] == "Technology"
        assert data["fetchIntervalMinutes"] == 60


class TestAdminRSSSourcesDelete:
    """Test deleting RSS sources."""

    @pytest.mark.asyncio
    async def test_delete_rss_source(
        self,
        client_admin: AsyncClient,
        session: AsyncSession,

    ):
        """Should delete RSS source from database."""
        # Create source
        source = RSSSource(
            rss_name="To Delete",
            feed_url="https://todelete.com/feed/",
        )
        session.add(source)
        await session.commit()
        await session.refresh(source)

        # Delete source
        response = await client_admin.delete(
            f"/api/v1/admin/rss-sources/{source.rss_id}",
        )

        assert response.status_code == 204

        # Verify deleted
        result = await session.execute(
            select(RSSSource).where(RSSSource.rss_id == source.rss_id)
        )
        assert result.scalar_one_or_none() is None


class TestAdminRSSSourcesFieldMapping:
    """Test that frontend field names map correctly to backend."""

    @pytest.mark.asyncio
    async def test_frontend_uses_name_backend_stores_rss_name(
        self,
        client_admin: AsyncClient,
        session: AsyncSession,

    ):
        """Frontend 'name' field should map to database 'rss_name' column."""
        payload = {"name": "Test Name", "feed_url": "https://test.com/feed/"}

        response = await client_admin.post(
            "/api/v1/admin/rss-sources",
            json=payload,
        )

        assert response.status_code == 201
        data = response.json()

        # Verify database has rss_name
        result = await session.execute(
            select(RSSSource).where(RSSSource.rss_id == data["id"])
        )
        source = result.scalar_one()
        assert source.rss_name == "Test Name"

    @pytest.mark.asyncio
    async def test_frontend_uses_id_backend_stores_rss_id(
        self,
        client_admin: AsyncClient,
        session: AsyncSession,

    ):
        """Frontend 'id' field should map to database 'rss_id' column."""
        source = RSSSource(rss_name="Test", feed_url="https://test.com/feed/")
        session.add(source)
        await session.commit()
        await session.refresh(source)

        response = await client_admin.get(
            f"/api/v1/admin/rss-sources/{source.rss_id}",
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == source.rss_id
        assert "rss_id" not in data  # Should use alias 'id', not 'rss_id'

    @pytest.mark.asyncio
    async def test_frontend_timestamp_fields_use_snake_case_with_at(
        self,
        client_admin: AsyncClient,
        session: AsyncSession,

    ):
        """Frontend should use created_at/updated_at/last_fetched_at (not created_date etc)."""
        source = RSSSource(rss_name="Test", feed_url="https://test.com/feed/")
        session.add(source)
        await session.commit()
        await session.refresh(source)

        response = await client_admin.get(
            f"/api/v1/admin/rss-sources/{source.rss_id}",
        )

        assert response.status_code == 200
        data = response.json()
        assert "created_at" in data
        assert "updated_at" in data
        assert "last_fetched_at" in data
        assert "created_date" not in data
        assert "last_fetched_date" not in data
