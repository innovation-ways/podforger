"""
Integration tests for Admin Podcasts API (React-Admin read-only interface).

Tests admin workflows for podcast viewing including:
- List with pagination, sorting
- Get single podcast
- Authentication and authorization
- Data integrity
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.podcast import Podcast
from app.models.user import User


class TestAdminPodcastsAuthentication:
    """Test authentication and authorization for admin podcasts endpoints."""

    @pytest.mark.asyncio
    async def test_list_podcasts_requires_authentication(
        self,
        client: AsyncClient,
    ):
        """Should return 401 when no authentication token provided."""
        response = await client.get("/api/v1/admin/podcasts")

        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_list_podcasts_requires_admin_role(
        self,
        client: AsyncClient,
        user_token: str
    ):
        """Should return 403 when user is not admin."""
        response = await client.get(
            "/api/v1/admin/podcasts",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_list_podcasts_succeeds_for_admin(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str
    ):
        """Should return 200 and podcast list for admin user."""
        response = await client.get(
            "/api/v1/admin/podcasts",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data

    @pytest.mark.asyncio
    async def test_get_podcast_requires_authentication(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user: User
    ):
        """Should return 401 when no authentication token provided."""
        # Create test podcast
        podcast = Podcast(
            user_id=regular_user.id,
            title="Test Podcast",
            description="Test description",
            language_code="en",
            target_duration_minutes=30,
            is_active=True,
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        response = await client.get(f"/api/v1/admin/podcasts/{podcast.podcast_id}")

        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_get_podcast_requires_admin_role(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user: User,
        user_token: str
    ):
        """Should return 403 when user is not admin."""
        # Create test podcast
        podcast = Podcast(
            user_id=regular_user.id,
            title="Test Podcast",
            description="Test description",
            language_code="en",
            target_duration_minutes=30,
            is_active=True,
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        response = await client.get(
            f"/api/v1/admin/podcasts/{podcast.podcast_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 403


class TestAdminPodcastsListEndpoint:
    """Test admin podcasts listing with pagination and sorting."""

    @pytest.mark.asyncio
    async def test_list_podcasts_default_pagination(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
        regular_user: User
    ):
        """Test listing podcasts with default pagination."""
        # Create test podcasts
        for i in range(5):
            podcast = Podcast(
                user_id=regular_user.id,
                title=f"Test Podcast {i}",
                description=f"Description {i}",
                language_code="en",
                target_duration_minutes=20 + i,
                is_active=True,
            )
            session.add(podcast)
        await session.commit()

        # List podcasts
        response = await client.get(
            "/api/v1/admin/podcasts",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert data["total"] >= 5  # At least our 5 test podcasts
        assert len(data["items"]) >= 5

    @pytest.mark.asyncio
    async def test_list_podcasts_with_pagination(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
        regular_user: User
    ):
        """Test pagination works correctly."""
        # Create 15 test podcasts
        for i in range(15):
            podcast = Podcast(
                user_id=regular_user.id,
                title=f"Podcast {i:02d}",
                description=f"Description {i}",
                language_code="en",
                target_duration_minutes=20,
                is_active=True,
            )
            session.add(podcast)
        await session.commit()

        # Page 1
        response1 = await client.get(
            "/api/v1/admin/podcasts?limit=10&page=1",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response1.status_code == 200
        page1_data = response1.json()
        assert len(page1_data["items"]) == 10

        # Page 2
        response2 = await client.get(
            "/api/v1/admin/podcasts?limit=10&page=2",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response2.status_code == 200
        page2_data = response2.json()
        assert len(page2_data["items"]) >= 5  # At least 5 more podcasts

        # Pages should have different items
        page1_ids = {item["podcast_id"] for item in page1_data["items"]}
        page2_ids = {item["podcast_id"] for item in page2_data["items"]}
        assert page1_ids.isdisjoint(page2_ids)

    @pytest.mark.asyncio
    async def test_list_podcasts_sorting_by_title(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
        regular_user: User
    ):
        """Test sorting podcasts by title."""
        # Create podcasts with specific titles
        titles = ["Zebra Podcast", "Alpha Podcast", "Beta Podcast"]
        for title in titles:
            podcast = Podcast(
                user_id=regular_user.id,
                title=title,
                description="Test",
                language_code="en",
                target_duration_minutes=20,
                is_active=True,
            )
            session.add(podcast)
        await session.commit()

        # Ascending - Note: The endpoint uses 'title' as sort field
        response_asc = await client.get(
            "/api/v1/admin/podcasts?sort_field=title&sort_order=ASC&limit=100",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response_asc.status_code == 200
        titles_asc = [item["title"] for item in response_asc.json()["items"]]

        # Filter to our test podcasts
        test_titles_asc = [t for t in titles_asc if t in titles]
        assert test_titles_asc == sorted(test_titles_asc)

        # Descending
        response_desc = await client.get(
            "/api/v1/admin/podcasts?sort_field=title&sort_order=DESC&limit=100",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response_desc.status_code == 200
        titles_desc = [item["title"] for item in response_desc.json()["items"]]

        # Filter to our test podcasts
        test_titles_desc = [t for t in titles_desc if t in titles]
        assert test_titles_desc == sorted(test_titles_desc, reverse=True)


class TestAdminPodcastsDataIntegrity:
    """Test that all podcast fields are returned correctly."""

    @pytest.mark.asyncio
    async def test_list_podcasts_returns_all_required_fields(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
        regular_user: User
    ):
        """Should return all podcast fields in response."""
        # Create podcast with all fields
        podcast = Podcast(
            user_id=regular_user.id,
            title="Complete Podcast",
            description="Full description",
            language_code="en",
            target_duration_minutes=30,
            topic_focus="technology, AI",
            is_active=True,
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        response = await client.get(
            "/api/v1/admin/podcasts",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        podcasts = response.json()["items"]

        # Find our test podcast
        test_podcast = next((p for p in podcasts if p["title"] == "Complete Podcast"), None)
        assert test_podcast is not None

        # Required fields (check for snake_case as per current schema)
        assert "podcast_id" in test_podcast
        assert "title" in test_podcast
        assert "description" in test_podcast
        assert "language_code" in test_podcast
        assert "target_duration_minutes" in test_podcast
        assert "is_active" in test_podcast
        assert "created_date" in test_podcast

    @pytest.mark.asyncio
    async def test_get_podcast_by_id_returns_complete_data(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
        regular_user: User
    ):
        """Should return complete podcast data for single podcast."""
        podcast = Podcast(
            user_id=regular_user.id,
            title="Single Podcast",
            description="Podcast description",
            language_code="en",
            target_duration_minutes=25,
            topic_focus="science",
            is_active=True,
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        response = await client.get(
            f"/api/v1/admin/podcasts/{podcast.podcast_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Verify all fields are present
        assert data["podcast_id"] == podcast.podcast_id
        assert data["title"] == "Single Podcast"
        assert data["description"] == "Podcast description"
        assert data["language_code"] == "en"
        assert data["target_duration_minutes"] == 25
        assert data["topic_focus"] == "science"
        assert data["is_active"] is True
        assert "created_date" in data

    @pytest.mark.asyncio
    async def test_get_podcast_not_found(
        self,
        client: AsyncClient,
        admin_token: str
    ):
        """Test getting non-existent podcast returns 404."""
        response = await client.get(
            "/api/v1/admin/podcasts/999999",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 404
