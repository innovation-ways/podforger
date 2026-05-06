"""
Integration tests for User Podcast Management API (DD-17 Phase 4).

Tests complete HTTP workflows for authenticated user podcast operations.
Requires authentication - users can only manage their own podcasts.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest_asyncio.fixture
async def test_podcast_with_owner(session: AsyncSession, regular_user, other_user):
    """Create test podcast owned by regular_user with UserPodcast entry."""
    from app.models.podcast import Podcast
    from app.models.associations import UserPodcast

    # Create podcast
    podcast = Podcast(
        user_id=regular_user.user_id,
        title="Test Podcast",
        description="Test podcast for user API tests",
        language_code="en",
        target_duration_minutes=30,
        topic_focus="technology",
        is_public=False,
        is_active=True,
    )
    session.add(podcast)
    await session.flush()

    # Create UserPodcast entry for owner
    user_podcast = UserPodcast(
        user_id=regular_user.user_id, podcast_id=podcast.podcast_id, role="owner"
    )
    session.add(user_podcast)
    await session.commit()
    await session.refresh(podcast)

    return podcast


class TestUserPodcastListing:
    """Test user podcast listing via HTTP API."""

    @pytest.mark.asyncio
    async def test_get_user_podcasts_authenticated(
        self, client_user: AsyncClient, session: AsyncSession
    ):
        """Test fetching user's podcasts with authentication."""

        response = await client_user.get("/api/v1/users/me/podcasts")

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data

    @pytest.mark.asyncio
    async def test_get_user_podcasts_unauthenticated_fails(self, client: AsyncClient):
        """Test that unauthenticated request returns 401."""

        response = await client.get("/api/v1/users/me/podcasts")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_get_user_podcast_by_id(
        self, client_user: AsyncClient, session: AsyncSession, test_podcast_with_owner
    ):
        """Test fetching single podcast user owns."""

        podcast = test_podcast_with_owner
        response = await client_user.get(f"/api/v1/users/me/podcasts/{podcast.podcast_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["podcastId"] == podcast.podcast_id
        assert "userRole" in data


class TestPodcastPrivacyAPI:
    """Test podcast privacy management via HTTP API.

    NOTE: F101 deprecated the privacy endpoint. These tests now verify
    the deprecated endpoint returns 410 Gone.
    """

    @pytest.mark.asyncio
    async def test_set_podcast_public(
        self, client_user: AsyncClient, session: AsyncSession, test_podcast_with_owner
    ):
        """Test that privacy endpoint returns 410 (deprecated per F101)."""

        podcast = test_podcast_with_owner
        response = await client_user.patch(
            f"/api/v1/users/me/podcasts/{podcast.podcast_id}/privacy", json={"is_public": True}
        )

        # F101: This endpoint is deprecated, should return 410
        assert response.status_code == 410
        data = response.json()
        assert "deprecated" in data.get("detail", {}).get("error", "").lower()

    @pytest.mark.asyncio
    async def test_set_privacy_non_owner_forbidden(
        self, client_user: AsyncClient, session: AsyncSession
    ):
        """Test that privacy endpoint returns 410 (deprecated per F101) even for non-existent podcast."""

        # F101: This endpoint is deprecated, should return 410 regardless of ownership
        response = await client_user.patch(
            "/api/v1/users/me/podcasts/99/privacy", json={"is_public": True}
        )

        # F101: Deprecated endpoint returns 410 before checking ownership
        assert response.status_code == 410


class TestCollaboratorManagementAPI:
    """Test collaborator management via HTTP API."""

    @pytest.mark.asyncio
    async def test_add_collaborator(
        self, client_user: AsyncClient, session: AsyncSession, test_podcast_with_owner, other_user
    ):
        """Test adding collaborator via API."""

        podcast = test_podcast_with_owner
        response = await client_user.post(
            f"/api/v1/users/me/podcasts/{podcast.podcast_id}/collaborators",
            json={"user_id": other_user.user_id, "role": "editor"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["userId"] == other_user.user_id
        assert data["role"] == "editor"

    @pytest.mark.asyncio
    async def test_list_collaborators(
        self, client_user: AsyncClient, session: AsyncSession, test_podcast_with_owner
    ):
        """Test listing podcast collaborators."""

        podcast = test_podcast_with_owner
        response = await client_user.get(
            f"/api/v1/users/me/podcasts/{podcast.podcast_id}/collaborators"
        )

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0  # At least owner

    @pytest.mark.asyncio
    async def test_remove_collaborator(
        self, client_user: AsyncClient, session: AsyncSession, test_podcast_with_owner, other_user
    ):
        """Test removing collaborator via API."""

        podcast = test_podcast_with_owner
        # First add the collaborator
        await client_user.post(
            f"/api/v1/users/me/podcasts/{podcast.podcast_id}/collaborators",
            json={"user_id": other_user.user_id, "role": "editor"},
        )

        # Then remove them
        response = await client_user.delete(
            f"/api/v1/users/me/podcasts/{podcast.podcast_id}/collaborators/{other_user.user_id}"
        )

        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_update_collaborator_role(
        self, client_user: AsyncClient, session: AsyncSession, test_podcast_with_owner, other_user
    ):
        """Test updating collaborator role."""

        podcast = test_podcast_with_owner
        # First add the collaborator
        await client_user.post(
            f"/api/v1/users/me/podcasts/{podcast.podcast_id}/collaborators",
            json={"user_id": other_user.user_id, "role": "editor"},
        )

        # Then update their role
        response = await client_user.patch(
            f"/api/v1/users/me/podcasts/{podcast.podcast_id}/collaborators/{other_user.user_id}",
            json={"role": "owner"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["role"] == "owner"


class TestPodcastStatisticsAPI:
    """Test podcast statistics via HTTP API."""

    @pytest.mark.asyncio
    async def test_get_podcast_stats(
        self, client_user: AsyncClient, session: AsyncSession, test_podcast_with_owner
    ):
        """Test getting podcast statistics."""

        podcast = test_podcast_with_owner
        response = await client_user.get(f"/api/v1/users/me/podcasts/{podcast.podcast_id}/stats")

        assert response.status_code == 200
        data = response.json()
        assert "episode_count" in data or "episodeCount" in data
        assert "total_duration_minutes" in data or "totalDurationMinutes" in data
        assert "last_episode_date" in data or "lastEpisodeDate" in data

    @pytest.mark.asyncio
    async def test_get_user_dashboard(
        self, client_user: AsyncClient, session: AsyncSession, test_podcast_with_owner
    ):
        """Test getting user dashboard summary."""

        response = await client_user.get("/api/v1/users/me/dashboard")

        assert response.status_code == 200
        data = response.json()
        assert "total_podcasts" in data
        assert "total_episodes" in data
        assert "public_podcasts" in data


class TestValidationAndErrors:
    """Test input validation and error handling."""

    @pytest.mark.asyncio
    async def test_invalid_podcast_id_returns_404(self, client_user: AsyncClient):
        """Test accessing non-existent podcast returns 404."""

        response = await client_user.get("/api/v1/users/me/podcasts/99999")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_invalid_role_returns_422(
        self, client_user: AsyncClient, test_podcast_with_owner, other_user
    ):
        """Test adding collaborator with invalid role."""

        podcast = test_podcast_with_owner
        response = await client_user.post(
            f"/api/v1/users/me/podcasts/{podcast.podcast_id}/collaborators",
            json={"user_id": other_user.user_id, "role": "invalid"},
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_add_duplicate_collaborator_returns_409(
        self, client_user: AsyncClient, test_podcast_with_owner, other_user
    ):
        """Test adding existing collaborator returns conflict."""

        podcast = test_podcast_with_owner
        # First add the collaborator
        response1 = await client_user.post(
            f"/api/v1/users/me/podcasts/{podcast.podcast_id}/collaborators",
            json={"user_id": other_user.user_id, "role": "editor"},
        )
        assert response1.status_code == 201

        # Try to add the same collaborator again
        response = await client_user.post(
            f"/api/v1/users/me/podcasts/{podcast.podcast_id}/collaborators",
            json={"user_id": other_user.user_id, "role": "editor"},
        )

        assert response.status_code == 409
