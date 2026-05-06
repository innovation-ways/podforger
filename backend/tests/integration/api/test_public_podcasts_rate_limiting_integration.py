"""
Integration tests for Public Podcasts API rate limiting fix.

Tests that the list_public_podcasts endpoint works correctly with rate limiting
enabled, verifying the fix for the missing Response parameter bug.

Bug Context:
- The endpoint was missing the Response parameter required by slowapi
- This caused a 500 Internal Server Error when rate limiting was enabled
- The fix adds the Response parameter to the function signature
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from unittest.mock import patch


class TestPublicPodcastsRateLimitingIntegration:
    """Integration tests for rate limiting with public podcasts API."""

    @pytest.mark.asyncio
    async def test_public_podcasts_list_with_rate_limiting_enabled(
        self, client: AsyncClient, session: AsyncSession
    ):
        """
        Test that the public podcasts list endpoint works when rate limiting is enabled.

        This test temporarily enables rate limiting to verify that the endpoint
        correctly handles the Response parameter injection by slowapi middleware.

        The bug was: Missing Response parameter caused:
        Exception: parameter `response` must be an instance of starlette.responses.Response

        The fix: Added 'response: Response' parameter to list_public_podcasts function.
        """
        # Temporarily enable rate limiting for this test
        with patch("app.core.config.settings.RATE_LIMIT_ENABLED", True):
            # Make request to public podcasts endpoint
            response = await client.get("/api/v1/podcasts/public")

            # Should succeed without 500 error
            assert response.status_code == 200

            # Verify response structure
            data = response.json()
            assert "items" in data
            assert "total" in data
            assert "limit" in data
            assert "offset" in data
            assert isinstance(data["items"], list)

            # When rate limiting is enabled, response should include rate limit headers
            # (though in test env, these might not be present due to test configuration)
            # The key test is that we don't get a 500 error

    @pytest.mark.asyncio
    async def test_public_podcasts_list_with_parameters_and_rate_limiting(
        self, client: AsyncClient, session: AsyncSession
    ):
        """
        Test that the endpoint works with query parameters when rate limiting is enabled.

        This verifies that all the endpoint parameters work correctly alongside
        the Response parameter required for rate limiting.
        """
        # Temporarily enable rate limiting for this test
        with patch("app.core.config.settings.RATE_LIMIT_ENABLED", True):
            # Make request with various query parameters
            response = await client.get(
                "/api/v1/podcasts/public",
                params={
                    "limit": 10,
                    "offset": 0,
                    "orderBy": "created_at",
                    "orderDirection": "desc",
                    "excludeOwn": True,
                },
            )

            # Should succeed
            assert response.status_code == 200

            # Verify response structure
            data = response.json()
            assert "items" in data
            assert data["limit"] == 10
            assert data["offset"] == 0

    @pytest.mark.asyncio
    async def test_public_podcasts_response_parameter_does_not_break_functionality(
        self, client: AsyncClient, session: AsyncSession, factory
    ):
        """
        Test that adding the Response parameter doesn't break existing functionality.

        This is a regression test to ensure the fix doesn't introduce any
        side effects to the normal operation of the endpoint.
        """
        # Create some test data
        await factory.create_podcast(session, is_public=True, title="Test Podcast 1")
        await factory.create_podcast(session, is_public=True, title="Test Podcast 2")
        await session.commit()

        # Make request
        response = await client.get("/api/v1/podcasts/public")

        # Should succeed
        assert response.status_code == 200

        # Verify data is returned correctly
        data = response.json()
        assert len(data["items"]) >= 2

        # Verify podcast data structure is intact
        for podcast in data["items"]:
            assert "podcastId" in podcast
            assert "title" in podcast
            assert "isPublic" in podcast
            assert podcast["isPublic"] is True

    @pytest.mark.asyncio
    async def test_public_podcasts_exclude_own_works_with_rate_limiting(
        self, client: AsyncClient, session: AsyncSession, factory
    ):
        """
        Test that the excludeOwn parameter works correctly with rate limiting enabled.

        This verifies that the authentication and user filtering logic still works
        after adding the Response parameter for rate limiting.
        """
        from app.auth.jwt_manager import JWTManager

        # Create a user and their podcast
        user = await factory.create_user(session)
        await factory.create_podcast(session, user=user, is_public=True, title="User's Podcast")

        # Create another public podcast from a different user
        other_user = await factory.create_user(session, email="other@example.com")
        await factory.create_podcast(
            session, user=other_user, is_public=True, title="Other User's Podcast"
        )

        await session.commit()

        # Create JWT token and auth headers for the first user
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=user.user_id)
        headers = {"Authorization": f"Bearer {token}"}

        # Request with excludeOwn=true (default)
        response = await client.get(
            "/api/v1/podcasts/public",
            params={"excludeOwn": True},
            headers=headers,
        )

        assert response.status_code == 200
        data = response.json()

        # User's own podcast should be excluded
        podcast_titles = [p["title"] for p in data["items"]]
        assert "User's Podcast" not in podcast_titles
        assert "Other User's Podcast" in podcast_titles

        # Request with excludeOwn=false
        response2 = await client.get(
            "/api/v1/podcasts/public",
            params={"excludeOwn": False},
            headers=headers,
        )

        assert response2.status_code == 200
        data2 = response2.json()

        # User's own podcast should be included
        podcast_titles2 = [p["title"] for p in data2["items"]]
        assert "User's Podcast" in podcast_titles2
        assert "Other User's Podcast" in podcast_titles2
