"""
Integration tests for User Preferences API endpoints.

Tests the notification preferences API to ensure:
1. camelCase field names are returned in JSON responses
2. snake_case field names are accepted in requests
3. Preferences are properly persisted

@see DD-17 User Profile Management
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.user_preference import UserPreference


class TestGetUserPreferences:
    """Test GET /api/v1/users/me/preferences endpoint."""

    @pytest.mark.asyncio
    async def test_preferences_returned_with_camelcase_keys(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """
        Test that preferences are returned with camelCase keys.

        This is a regression test for the bug where frontend was reading
        snake_case fields (preferences?.email_weekly_digest) but the API
        returns camelCase fields (emailWeeklyDigest).
        """
        response = await client.get(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Verify all keys are camelCase (this was the bug - frontend expected snake_case)
        assert "emailOnEpisodeComplete" in data
        assert "emailOnEpisodeError" in data
        assert "emailOnPodcastInvite" in data
        assert "emailWeeklyDigest" in data
        assert "emailMarketing" in data
        assert "theme" in data

        # Verify snake_case keys are NOT in the response
        assert "email_on_episode_complete" not in data
        assert "email_on_episode_error" not in data
        assert "email_on_podcast_invite" not in data
        assert "email_weekly_digest" not in data
        assert "email_marketing" not in data

    @pytest.mark.asyncio
    async def test_preferences_have_correct_default_values(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test that preferences have correct default values."""
        response = await client.get(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Default values as per schema
        assert data["theme"] in ["system", "light", "dark"]
        # Boolean values should be returned
        assert isinstance(data["emailOnEpisodeComplete"], bool)
        assert isinstance(data["emailOnEpisodeError"], bool)
        assert isinstance(data["emailOnPodcastInvite"], bool)
        assert isinstance(data["emailWeeklyDigest"], bool)
        assert isinstance(data["emailMarketing"], bool)


class TestUpdateUserPreferences:
    """Test PATCH /api/v1/users/me/preferences endpoint."""

    @pytest.mark.asyncio
    async def test_update_with_snake_case_input(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test that snake_case input is accepted for updates."""
        response = await client.patch(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"},
            json={
                "email_weekly_digest": True,
                "email_marketing": True,
            }
        )

        assert response.status_code == 200
        data = response.json()

        # Response should still use camelCase
        assert data["emailWeeklyDigest"] is True
        assert data["emailMarketing"] is True

    @pytest.mark.asyncio
    async def test_update_with_camelcase_input(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test that camelCase input is also accepted for updates."""
        response = await client.patch(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"},
            json={
                "emailWeeklyDigest": False,
                "emailMarketing": False,
            }
        )

        assert response.status_code == 200
        data = response.json()

        # Response should use camelCase
        assert data["emailWeeklyDigest"] is False
        assert data["emailMarketing"] is False

    @pytest.mark.asyncio
    async def test_update_email_on_episode_complete(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test updating email_on_episode_complete preference."""
        # First get current value
        get_response = await client.get(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        original_value = get_response.json()["emailOnEpisodeComplete"]

        # Toggle the value
        new_value = not original_value
        response = await client.patch(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"email_on_episode_complete": new_value}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["emailOnEpisodeComplete"] is new_value

        # Verify persistence by fetching again
        verify_response = await client.get(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert verify_response.json()["emailOnEpisodeComplete"] is new_value

        # Cleanup - restore original value
        await client.patch(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"email_on_episode_complete": original_value}
        )

    @pytest.mark.asyncio
    async def test_update_email_on_episode_error(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test updating email_on_episode_error preference."""
        response = await client.patch(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"email_on_episode_error": False}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["emailOnEpisodeError"] is False

    @pytest.mark.asyncio
    async def test_update_email_on_podcast_invite(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test updating email_on_podcast_invite preference."""
        response = await client.patch(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"email_on_podcast_invite": False}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["emailOnPodcastInvite"] is False

    @pytest.mark.asyncio
    async def test_update_theme_to_light(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test updating theme to light."""
        response = await client.patch(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"theme": "light"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["theme"] == "light"

    @pytest.mark.asyncio
    async def test_update_theme_to_dark(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test updating theme to dark."""
        response = await client.patch(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"theme": "dark"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["theme"] == "dark"

    @pytest.mark.asyncio
    async def test_update_theme_to_system(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test updating theme to system."""
        response = await client.patch(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"theme": "system"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["theme"] == "system"

    @pytest.mark.asyncio
    async def test_update_multiple_preferences_at_once(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test updating multiple preferences in a single request."""
        response = await client.patch(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"},
            json={
                "theme": "dark",
                "email_on_episode_complete": False,
                "email_weekly_digest": True,
                "email_marketing": True,
            }
        )

        assert response.status_code == 200
        data = response.json()

        assert data["theme"] == "dark"
        assert data["emailOnEpisodeComplete"] is False
        assert data["emailWeeklyDigest"] is True
        assert data["emailMarketing"] is True

    @pytest.mark.asyncio
    async def test_update_requires_authentication(self, client: AsyncClient):
        """Test that preference update requires authentication."""
        response = await client.patch(
            "/api/v1/users/me/preferences",
            json={"theme": "dark"}
        )
        assert response.status_code in [401, 403]


class TestPreferencesPersistence:
    """Test that preferences persist across requests."""

    @pytest.mark.asyncio
    async def test_weekly_digest_persistence(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """
        Test weekly digest preference persists.

        This is a regression test for the bug where weekly digest
        would appear to save but wouldn't be returned correctly.
        """
        # Set weekly digest to True
        update_response = await client.patch(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"email_weekly_digest": True}
        )
        assert update_response.status_code == 200
        assert update_response.json()["emailWeeklyDigest"] is True

        # Fetch preferences again to verify persistence
        get_response = await client.get(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert get_response.status_code == 200
        assert get_response.json()["emailWeeklyDigest"] is True

        # Now set it back to False
        update_response2 = await client.patch(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"email_weekly_digest": False}
        )
        assert update_response2.status_code == 200
        assert update_response2.json()["emailWeeklyDigest"] is False

        # Verify again
        get_response2 = await client.get(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert get_response2.status_code == 200
        assert get_response2.json()["emailWeeklyDigest"] is False

    @pytest.mark.asyncio
    async def test_all_notification_toggles_persist(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test all notification toggles persist correctly."""
        # Set all to True
        await client.patch(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"},
            json={
                "email_on_episode_complete": True,
                "email_on_episode_error": True,
                "email_on_podcast_invite": True,
                "email_weekly_digest": True,
                "email_marketing": True,
            }
        )

        # Verify
        response = await client.get(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        data = response.json()

        assert data["emailOnEpisodeComplete"] is True
        assert data["emailOnEpisodeError"] is True
        assert data["emailOnPodcastInvite"] is True
        assert data["emailWeeklyDigest"] is True
        assert data["emailMarketing"] is True

        # Now set all to False
        await client.patch(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"},
            json={
                "email_on_episode_complete": False,
                "email_on_episode_error": False,
                "email_on_podcast_invite": False,
                "email_weekly_digest": False,
                "email_marketing": False,
            }
        )

        # Verify
        response2 = await client.get(
            "/api/v1/users/me/preferences",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        data2 = response2.json()

        assert data2["emailOnEpisodeComplete"] is False
        assert data2["emailOnEpisodeError"] is False
        assert data2["emailOnPodcastInvite"] is False
        assert data2["emailWeeklyDigest"] is False
        assert data2["emailMarketing"] is False

    @pytest.mark.asyncio
    async def test_theme_persistence(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test theme preference persists across requests."""
        themes = ["light", "dark", "system"]

        for theme in themes:
            # Set theme
            await client.patch(
                "/api/v1/users/me/preferences",
                headers={"Authorization": f"Bearer {user_token}"},
                json={"theme": theme}
            )

            # Verify persistence
            response = await client.get(
                "/api/v1/users/me/preferences",
                headers={"Authorization": f"Bearer {user_token}"}
            )
            assert response.json()["theme"] == theme
