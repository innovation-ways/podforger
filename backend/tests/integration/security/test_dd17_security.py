"""
Security tests for DD-17 API Enhancements (Phase 10).

Tests authentication, authorization, input validation, and security policies
for all DD-17 endpoints.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

# Skip module - app initialization hangs on Celery/Redis connection
# See conftest.py for detailed root cause analysis and recommended fixes
pytestmark = pytest.mark.skip(reason="App initialization hangs on Celery/Redis connection - see conftest.py for details")


class TestAuthenticationRequirements:
    """Test authentication requirements for protected endpoints."""

    @pytest.mark.asyncio
    async def test_user_profile_requires_authentication(self, client: AsyncClient):
        """Test user profile endpoint requires authentication."""
        response = await client.get("/api/v1/users/me/profile")

        assert response.status_code == 401
        assert "detail" in response.json()

    @pytest.mark.asyncio
    async def test_user_activity_requires_authentication(self, client: AsyncClient):
        """Test activity stats endpoint requires authentication."""
        response = await client.get("/api/v1/users/me/activity")

        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_user_preferences_requires_authentication(self, client: AsyncClient):
        """Test preferences endpoint requires authentication."""
        response = await client.get("/api/v1/users/me/preferences")

        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_update_profile_requires_authentication(self, client: AsyncClient):
        """Test profile update requires authentication."""
        response = await client.patch(
            "/api/v1/users/me/profile",
            json={"first_name": "Hacker", "last_name": "User"}
        )

        assert response.status_code == 401


class TestAuthorizationRules:
    """Test authorization and access control rules."""

    @pytest.mark.asyncio
    async def test_user_cannot_update_other_users_podcasts(
        self, client: AsyncClient, session: AsyncSession, user_token: str, other_user_podcast
    ):
        """Test users cannot modify podcasts they don't have access to."""
        # User A authenticated, tries to update User B's podcast
        client.headers["Authorization"] = f"Bearer {user_token}"
        response = await client.patch(
            f"/api/v1/podcasts/{other_user_podcast.podcast_id}/details",
            json={"title": "Hijacked Podcast"}
        )

        assert response.status_code in [403, 404]

    @pytest.mark.asyncio
    async def test_viewer_cannot_update_podcast(
        self, client: AsyncClient, session: AsyncSession, viewer_token: str, view_only_podcast
    ):
        """Test viewer role cannot update podcast details."""
        # User with viewer role attempts update on their own podcast (but only has viewer permission)
        client.headers["Authorization"] = f"Bearer {viewer_token}"
        response = await client.patch(
            f"/api/v1/podcasts/{view_only_podcast.podcast_id}/details",
            json={"title": "Modified Title"}
        )

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_only_owner_can_delete_podcast(
        self, client: AsyncClient, session: AsyncSession, regular_user, editor_user, user_podcast
    ):
        """Test only owners can delete podcasts."""
        from app.auth.jwt_manager import JWTManager

        # Create editor token
        jwt_manager = JWTManager()
        editor_token = jwt_manager.create_access_token(user_id=editor_user.user_id)

        # Editor user attempts to delete someone else's podcast
        client.headers["Authorization"] = f"Bearer {editor_token}"
        response = await client.delete(f"/api/v1/podcasts/{user_podcast.podcast_id}")

        assert response.status_code == 403


class TestPublicEndpointAccess:
    """Test public endpoints are accessible without authentication."""

    @pytest.mark.asyncio
    async def test_public_podcasts_no_auth_required(self, client: AsyncClient):
        """Test public podcasts endpoint accessible without auth."""
        response = await client.get("/api/v1/podcasts/public")

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_caster_references_no_auth_required(self, client: AsyncClient):
        """Test caster references endpoint accessible without auth."""
        response = await client.get("/api/v1/casters/references")

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_caster_statistics_no_auth_required(self, client: AsyncClient):
        """Test caster statistics endpoint accessible without auth."""
        response = await client.get("/api/v1/casters/references/statistics")

        assert response.status_code == 200


class TestInputValidation:
    """Test input validation and SQL injection prevention."""

    @pytest.mark.asyncio
    async def test_sql_injection_in_search_parameter(self, client: AsyncClient):
        """Test SQL injection attempt in search parameter fails safely."""
        # Attempt SQL injection via search parameter
        malicious_search = "'; DROP TABLE users; --"
        response = await client.get(
            "/api/v1/casters/references",
            params={"search": malicious_search}
        )

        # Should return 200 with empty results, not crash
        assert response.status_code == 200
        assert "items" in response.json()

    @pytest.mark.asyncio
    async def test_invalid_email_format_rejected(self, client: AsyncClient, user_token: str):
        """Test invalid email format is rejected with 422."""
        client.headers["Authorization"] = f"Bearer {user_token}"
        response = await client.patch(
            "/api/v1/users/me/profile",
            json={"email": "not-an-email"}
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_negative_pagination_parameters_rejected(self, client: AsyncClient):
        """Test negative limit/offset parameters are rejected."""
        response = await client.get(
            "/api/v1/podcasts/public",
            params={"limit": -10, "offset": -5}
        )

        assert response.status_code == 422


class TestRateLimiting:
    """Test rate limiting policies (placeholder - requires middleware)."""

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Rate limiting not implemented yet")
    async def test_rate_limiting_for_authenticated_endpoints(self, client: AsyncClient):
        """Test rate limiting prevents abuse of authenticated endpoints."""

        # Make 100 rapid requests
        responses = []
        for _ in range(100):
            response = await client.get("/users/me/profile")
            responses.append(response)

        # Should eventually get 429 Too Many Requests
        assert any(r.status_code == 429 for r in responses)


class TestCORSPolicy:
    """Test CORS policy configuration."""

    @pytest.mark.asyncio
    async def test_cors_headers_present_on_public_endpoints(self, client: AsyncClient):
        """Test CORS headers are present on public endpoints."""
        response = await client.options("/api/v1/podcasts/public")

        assert response.status_code == 200
        assert "access-control-allow-origin" in response.headers


class TestTokenExpiration:
    """Test token expiration and refresh handling."""

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Token expiration infrastructure not testable yet")
    async def test_expired_token_returns_401(self, client: AsyncClient):
        """Test expired authentication token returns 401."""

        # Use expired token
        response = await client.get(
            "/users/me/profile",
            headers={"Authorization": "Bearer expired_token"}
        )

        assert response.status_code == 401
