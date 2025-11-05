"""
Integration tests for User Profile Management API (DD-17 Phase 8).

Tests complete HTTP workflows for user profile operations.
All endpoints require authentication.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


class TestUserProfileRetrieval:
    """Test user profile viewing via HTTP API."""

    @pytest.mark.asyncio
    async def test_get_own_profile(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Test authenticated user viewing their own profile."""
        pytest.skip("API not implemented yet - TDD Red phase")

        response = await client.get("/api/v1/users/me/profile")

        assert response.status_code == 200
        data = response.json()
        assert "user_id" in data
        assert "email" in data
        assert "full_name" in data
        assert "role" in data

    @pytest.mark.asyncio
    async def test_get_profile_requires_auth(self, client: AsyncClient):
        """Test profile endpoint requires authentication."""
        pytest.skip("API not implemented yet - TDD Red phase")

        response = await client.get("/api/v1/users/me/profile")
        assert response.status_code == 401


class TestUserProfileUpdate:
    """Test user profile update via HTTP API."""

    @pytest.mark.asyncio
    async def test_update_profile(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Test updating user profile."""
        pytest.skip("API not implemented yet - TDD Red phase")

        response = await client.patch(
            "/api/v1/users/me/profile",
            json={"full_name": "Updated Name"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["full_name"] == "Updated Name"

    @pytest.mark.asyncio
    async def test_update_email(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Test updating user email."""
        pytest.skip("API not implemented yet - TDD Red phase")

        response = await client.patch(
            "/api/v1/users/me/profile",
            json={"email": "newemail@example.com"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "newemail@example.com"

    @pytest.mark.asyncio
    async def test_update_with_invalid_email_returns_422(
        self, client: AsyncClient
    ):
        """Test invalid email format returns validation error."""
        pytest.skip("API not implemented yet - TDD Red phase")

        response = await client.patch(
            "/api/v1/users/me/profile",
            json={"email": "invalid-email"}
        )

        assert response.status_code == 422


class TestUserActivityStats:
    """Test user activity statistics via HTTP API."""

    @pytest.mark.asyncio
    async def test_get_activity_stats(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Test getting user activity statistics."""
        pytest.skip("API not implemented yet - TDD Red phase")

        response = await client.get("/api/v1/users/me/activity")

        assert response.status_code == 200
        data = response.json()
        assert "podcasts_created" in data
        assert "podcasts_collaborating" in data
        assert "total_episodes" in data
        assert "total_listening_time_minutes" in data


class TestNotificationPreferences:
    """Test notification preferences via HTTP API."""

    @pytest.mark.asyncio
    async def test_get_notification_preferences(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Test getting notification preferences."""
        pytest.skip("API not implemented yet - TDD Red phase")

        response = await client.get("/api/v1/users/me/preferences")

        assert response.status_code == 200
        data = response.json()
        assert "email_on_episode_complete" in data
        assert "email_on_podcast_invite" in data
        assert "email_on_system_updates" in data

    @pytest.mark.asyncio
    async def test_update_notification_preferences(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Test updating notification preferences."""
        pytest.skip("API not implemented yet - TDD Red phase")

        response = await client.patch(
            "/api/v1/users/me/preferences",
            json={
                "email_on_episode_complete": True,
                "email_on_podcast_invite": False,
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["email_on_episode_complete"] is True
        assert data["email_on_podcast_invite"] is False
