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
        async_client: AsyncClient,
        test_db: AsyncSession,
        admin_token_headers: dict,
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
        test_db.add(source)
        await test_db.commit()
        await test_db.refresh(source)

        # List sources
        response = await async_client.get(
            "/api/v1/admin/rss-sources",
            headers=admin_token_headers,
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
        assert item["is_active"] is True
        assert item["fetch_interval_minutes"] == 60

    @pytest.mark.asyncio
    async def test_list_filters_by_is_active(
        self,
        async_client: AsyncClient,
        test_db: AsyncSession,
        admin_token_headers: dict,
    ):
        """Should filter RSS sources by is_active status."""
        # Create active and inactive sources
        active_source = RSSSource(
            rss_name="Active Source",
            feed_url="https://active.com/feed/",
            is_active=True,
        )
        inactive_source = RSSSource(
            rss_name="Inactive Source",
            feed_url="https://inactive.com/feed/",
            is_active=False,
        )
        test_db.add_all([active_source, inactive_source])
        await test_db.commit()

        # Filter by active
        response = await async_client.get(
            "/api/v1/admin/rss-sources?is_active=true",
            headers=admin_token_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) >= 1
        assert all(item["is_active"] is True for item in data["items"])

    @pytest.mark.asyncio
    async def test_list_filters_by_category(
        self,
        async_client: AsyncClient,
        test_db: AsyncSession,
        admin_token_headers: dict,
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
        test_db.add_all([tech_source, business_source])
        await test_db.commit()

        # Filter by Technology
        response = await async_client.get(
            "/api/v1/admin/rss-sources?category=Technology",
            headers=admin_token_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert all(item["category"] == "Technology" for item in data["items"])


class TestAdminRSSSourcesGet:
    """Test getting single RSS source."""

    @pytest.mark.asyncio
    async def test_get_rss_source_by_id_returns_complete_data(
        self,
        async_client: AsyncClient,
        test_db: AsyncSession,
        admin_token_headers: dict,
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
        test_db.add(source)
        await test_db.commit()
        await test_db.refresh(source)

        # Get source
        response = await async_client.get(
            f"/api/v1/admin/rss-sources/{source.rss_id}",
            headers=admin_token_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Verify all fields present and correct
        assert data["id"] == source.rss_id
        assert data["name"] == "Complete Source"
        assert data["feed_url"] == "https://complete.com/feed/"
        assert data["description"] == "Complete description"
        assert data["category"] == "Technology"
        assert data["fetch_interval_minutes"] == 120
        assert data["is_active"] is True
        assert "last_fetched_at" in data
        assert "created_at" in data
        assert "updated_at" in data

    @pytest.mark.asyncio
    async def test_get_nonexistent_rss_source_returns_404(
        self,
        async_client: AsyncClient,
        admin_token_headers: dict,
    ):
        """Should return 404 for nonexistent RSS source."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources/99999",
            headers=admin_token_headers,
        )

        assert response.status_code == 404


class TestAdminRSSSourcesCreate:
    """Test creating RSS sources."""

    @pytest.mark.asyncio
    async def test_create_rss_source_with_valid_data(
        self,
        async_client: AsyncClient,
        test_db: AsyncSession,
        admin_token_headers: dict,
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

        response = await async_client.post(
            "/api/v1/admin/rss-sources",
            json=payload,
            headers=admin_token_headers,
        )

        assert response.status_code == 201
        data = response.json()

        # Verify response contains all fields
        assert data["name"] == "New Source"
        assert data["feed_url"] == "https://newsource.com/feed/"
        assert data["description"] == "A new RSS source"
        assert data["category"] == "Technology"
        assert data["is_active"] is True
        assert data["fetch_interval_minutes"] == 60
        assert "id" in data
        assert "created_at" in data
        assert "updated_at" in data

        # Verify database record
        result = await test_db.execute(
            select(RSSSource).where(RSSSource.rss_id == data["id"])
        )
        source = result.scalar_one()
        assert source.rss_name == "New Source"
        assert source.description == "A new RSS source"
        assert source.category == "Technology"

    @pytest.mark.asyncio
    async def test_create_rss_source_validates_url(
        self,
        async_client: AsyncClient,
        admin_token_headers: dict,
    ):
        """Should reject invalid URLs."""
        payload = {
            "name": "Invalid Source",
            "feed_url": "not-a-valid-url",
            "is_active": True,
            "fetch_interval_minutes": 60,
        }

        response = await async_client.post(
            "/api/v1/admin/rss-sources",
            json=payload,
            headers=admin_token_headers,
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_create_rss_source_rejects_duplicate_url(
        self,
        async_client: AsyncClient,
        test_db: AsyncSession,
        admin_token_headers: dict,
    ):
        """Should reject duplicate feed URLs."""
        # Create existing source
        existing = RSSSource(
            rss_name="Existing",
            feed_url="https://existing.com/feed/",
        )
        test_db.add(existing)
        await test_db.commit()

        # Try to create duplicate
        payload = {
            "name": "Duplicate",
            "feed_url": "https://existing.com/feed/",
            "is_active": True,
            "fetch_interval_minutes": 60,
        }

        response = await async_client.post(
            "/api/v1/admin/rss-sources",
            json=payload,
            headers=admin_token_headers,
        )

        assert response.status_code == 400


class TestAdminRSSSourcesUpdate:
    """Test updating RSS sources."""

    @pytest.mark.asyncio
    async def test_update_rss_source_persists_changes(
        self,
        async_client: AsyncClient,
        test_db: AsyncSession,
        admin_token_headers: dict,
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
        test_db.add(source)
        await test_db.commit()
        await test_db.refresh(source)

        # Update source
        payload = {
            "name": "Updated Name",
            "description": "Updated description",
            "category": "Business",
            "fetch_interval_minutes": 120,
            "is_active": False,
        }

        response = await async_client.put(
            f"/api/v1/admin/rss-sources/{source.rss_id}",
            json=payload,
            headers=admin_token_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Verify response
        assert data["name"] == "Updated Name"
        assert data["description"] == "Updated description"
        assert data["category"] == "Business"
        assert data["fetch_interval_minutes"] == 120
        assert data["is_active"] is False

        # Verify database
        await test_db.refresh(source)
        assert source.rss_name == "Updated Name"
        assert source.description == "Updated description"
        assert source.category == "Business"
        assert source.fetch_interval_minutes == 120
        assert source.is_active is False

    @pytest.mark.asyncio
    async def test_update_rss_source_partial_update(
        self,
        async_client: AsyncClient,
        test_db: AsyncSession,
        admin_token_headers: dict,
    ):
        """Should allow updating only some fields (PATCH semantics with PUT)."""
        # Create source
        source = RSSSource(
            rss_name="Original",
            feed_url="https://original.com/feed/",
            category="Technology",
            fetch_interval_minutes=60,
        )
        test_db.add(source)
        await test_db.commit()
        await test_db.refresh(source)

        # Update only name
        payload = {"name": "Updated Name"}

        response = await async_client.put(
            f"/api/v1/admin/rss-sources/{source.rss_id}",
            json=payload,
            headers=admin_token_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Name updated, other fields unchanged
        assert data["name"] == "Updated Name"
        assert data["category"] == "Technology"
        assert data["fetch_interval_minutes"] == 60


class TestAdminRSSSourcesDelete:
    """Test deleting RSS sources."""

    @pytest.mark.asyncio
    async def test_delete_rss_source(
        self,
        async_client: AsyncClient,
        test_db: AsyncSession,
        admin_token_headers: dict,
    ):
        """Should delete RSS source from database."""
        # Create source
        source = RSSSource(
            rss_name="To Delete",
            feed_url="https://todelete.com/feed/",
        )
        test_db.add(source)
        await test_db.commit()
        await test_db.refresh(source)

        # Delete source
        response = await async_client.delete(
            f"/api/v1/admin/rss-sources/{source.rss_id}",
            headers=admin_token_headers,
        )

        assert response.status_code == 204

        # Verify deleted
        result = await test_db.execute(
            select(RSSSource).where(RSSSource.rss_id == source.rss_id)
        )
        assert result.scalar_one_or_none() is None


class TestAdminRSSSourcesFieldMapping:
    """Test that frontend field names map correctly to backend."""

    @pytest.mark.asyncio
    async def test_frontend_uses_name_backend_stores_rss_name(
        self,
        async_client: AsyncClient,
        test_db: AsyncSession,
        admin_token_headers: dict,
    ):
        """Frontend 'name' field should map to database 'rss_name' column."""
        payload = {"name": "Test Name", "feed_url": "https://test.com/feed/"}

        response = await async_client.post(
            "/api/v1/admin/rss-sources",
            json=payload,
            headers=admin_token_headers,
        )

        assert response.status_code == 201
        data = response.json()

        # Verify database has rss_name
        result = await test_db.execute(
            select(RSSSource).where(RSSSource.rss_id == data["id"])
        )
        source = result.scalar_one()
        assert source.rss_name == "Test Name"

    @pytest.mark.asyncio
    async def test_frontend_uses_id_backend_stores_rss_id(
        self,
        async_client: AsyncClient,
        test_db: AsyncSession,
        admin_token_headers: dict,
    ):
        """Frontend 'id' field should map to database 'rss_id' column."""
        source = RSSSource(rss_name="Test", feed_url="https://test.com/feed/")
        test_db.add(source)
        await test_db.commit()
        await test_db.refresh(source)

        response = await async_client.get(
            f"/api/v1/admin/rss-sources/{source.rss_id}",
            headers=admin_token_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == source.rss_id
        assert "rss_id" not in data  # Should use alias 'id', not 'rss_id'

    @pytest.mark.asyncio
    async def test_frontend_timestamp_fields_use_snake_case_with_at(
        self,
        async_client: AsyncClient,
        test_db: AsyncSession,
        admin_token_headers: dict,
    ):
        """Frontend should use created_at/updated_at/last_fetched_at (not created_date etc)."""
        source = RSSSource(rss_name="Test", feed_url="https://test.com/feed/")
        test_db.add(source)
        await test_db.commit()
        await test_db.refresh(source)

        response = await async_client.get(
            f"/api/v1/admin/rss-sources/{source.rss_id}",
            headers=admin_token_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "created_at" in data
        assert "updated_at" in data
        assert "last_fetched_at" in data
        assert "created_date" not in data
        assert "last_fetched_date" not in data
