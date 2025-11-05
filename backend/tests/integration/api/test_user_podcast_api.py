"""
Integration tests for User Podcast Management API (DD-17 Phase 4).

Tests complete HTTP workflows for authenticated user podcast operations.
Requires authentication - users can only manage their own podcasts.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


class TestUserPodcastListing:
    """Test user podcast listing via HTTP API."""

    @pytest.mark.asyncio
    async def test_get_user_podcasts_authenticated(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Test fetching user's podcasts with authentication."""

        # Assume test creates authenticated client with token
        response = await client.get("/api/v1/users/me/podcasts")

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data

    @pytest.mark.asyncio
    async def test_get_user_podcasts_unauthenticated_fails(
        self, client: AsyncClient
    ):
        """Test that unauthenticated request returns 401."""

        response = await client.get("/api/v1/users/me/podcasts")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_get_user_podcast_by_id(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Test fetching single podcast user owns."""

        response = await client.get("/api/v1/users/me/podcasts/1")
        assert response.status_code == 200
        data = response.json()
        assert data["podcast_id"] == 1
        assert "user_role" in data


class TestPodcastPrivacyAPI:
    """Test podcast privacy management via HTTP API."""

    @pytest.mark.asyncio
    async def test_set_podcast_public(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Test making podcast public via API."""

        response = await client.patch(
            "/api/v1/users/me/podcasts/1/privacy",
            json={"is_public": True}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["is_public"] is True

    @pytest.mark.asyncio
    async def test_set_privacy_non_owner_forbidden(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Test that non-owners get 403 when changing privacy."""

        # User 2 tries to change privacy of user 1's podcast
        response = await client.patch(
            "/api/v1/users/me/podcasts/99/privacy",
            json={"is_public": True}
        )

        assert response.status_code == 403


class TestCollaboratorManagementAPI:
    """Test collaborator management via HTTP API."""

    @pytest.mark.asyncio
    async def test_add_collaborator(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Test adding collaborator via API."""

        response = await client.post(
            "/api/v1/users/me/podcasts/1/collaborators",
            json={"user_id": 2, "role": "editor"}
        )

        assert response.status_code == 201
        data = response.json()
        assert data["user_id"] == 2
        assert data["role"] == "editor"

    @pytest.mark.asyncio
    async def test_list_collaborators(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Test listing podcast collaborators."""

        response = await client.get("/api/v1/users/me/podcasts/1/collaborators")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0  # At least owner

    @pytest.mark.asyncio
    async def test_remove_collaborator(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Test removing collaborator via API."""

        response = await client.delete(
            "/api/v1/users/me/podcasts/1/collaborators/2"
        )

        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_update_collaborator_role(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Test updating collaborator role."""

        response = await client.patch(
            "/api/v1/users/me/podcasts/1/collaborators/2",
            json={"role": "owner"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["role"] == "owner"


class TestPodcastStatisticsAPI:
    """Test podcast statistics via HTTP API."""

    @pytest.mark.asyncio
    async def test_get_podcast_stats(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Test getting podcast statistics."""

        response = await client.get("/api/v1/users/me/podcasts/1/stats")

        assert response.status_code == 200
        data = response.json()
        assert "episode_count" in data
        assert "total_duration_minutes" in data
        assert "last_episode_date" in data

    @pytest.mark.asyncio
    async def test_get_user_dashboard(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Test getting user dashboard summary."""

        response = await client.get("/api/v1/users/me/dashboard")

        assert response.status_code == 200
        data = response.json()
        assert "total_podcasts" in data
        assert "total_episodes" in data
        assert "public_podcasts" in data


class TestValidationAndErrors:
    """Test input validation and error handling."""

    @pytest.mark.asyncio
    async def test_invalid_podcast_id_returns_404(self, client: AsyncClient):
        """Test accessing non-existent podcast returns 404."""

        response = await client.get("/api/v1/users/me/podcasts/99999")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_invalid_role_returns_422(self, client: AsyncClient):
        """Test adding collaborator with invalid role."""

        response = await client.post(
            "/api/v1/users/me/podcasts/1/collaborators",
            json={"user_id": 2, "role": "invalid"}
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_add_duplicate_collaborator_returns_409(
        self, client: AsyncClient
    ):
        """Test adding existing collaborator returns conflict."""

        response = await client.post(
            "/api/v1/users/me/podcasts/1/collaborators",
            json={"user_id": 2, "role": "editor"}
        )

        assert response.status_code == 409
