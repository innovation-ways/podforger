"""
Integration tests for NextAuth.js authentication endpoints.

Tests for Google OAuth callback, password reset, and session validation.
Part of F070: NextAuth.js Migration.

Usage:
    pytest backend/tests/integration/api/test_auth_nextauth.py -v
"""

import pytest
from unittest.mock import patch, AsyncMock
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient
import jwt


class TestGoogleOAuthCallback:
    """Integration tests for Google OAuth callback endpoint."""

    @pytest.mark.asyncio
    async def test_creates_new_user_on_first_login(self, client: AsyncClient):
        """Test Google OAuth creates new user on first login."""
        response = await client.post(
            "/auth/oauth/google",
            json={
                "email": "newgoogleuser@gmail.com",
                "name": "New Google User",
                "picture": "https://lh3.googleusercontent.com/photo.jpg",
                "sub": "google-user-id-123456",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "newgoogleuser@gmail.com"
        assert data["is_verified"] is True
        assert "id" in data

    @pytest.mark.asyncio
    async def test_returns_existing_user_with_matching_email(self, client: AsyncClient, test_user):
        """Test Google OAuth returns existing user when email matches."""
        response = await client.post(
            "/auth/oauth/google",
            json={"email": test_user.email, "name": "Google Name", "sub": "google-user-id-new"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_user.id
        assert data["email"] == test_user.email
        assert data["is_verified"] is True  # Google users are auto-verified

    @pytest.mark.asyncio
    async def test_links_google_id_to_existing_user(
        self, client: AsyncClient, test_user, db_session
    ):
        """Test Google OAuth links Google ID to existing user."""
        response = await client.post(
            "/auth/oauth/google",
            json={"email": test_user.email, "name": "Test User", "sub": "google-link-id-789"},
        )

        assert response.status_code == 200

        # Verify google_id was linked
        await db_session.refresh(test_user)
        assert test_user.google_id == "google-link-id-789"

    @pytest.mark.asyncio
    async def test_returns_user_with_matching_google_id(self, client: AsyncClient, google_user):
        """Test Google OAuth returns user with matching google_id."""
        response = await client.post(
            "/auth/oauth/google",
            json={
                "email": google_user.email,
                "name": google_user.full_name or "Google User",
                "sub": google_user.google_id,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == google_user.id

    @pytest.mark.asyncio
    async def test_validates_required_fields(self, client: AsyncClient):
        """Test Google OAuth validates required fields."""
        # Missing email
        response = await client.post(
            "/auth/oauth/google", json={"name": "Test", "sub": "google-123"}
        )
        assert response.status_code == 422

        # Missing sub
        response = await client.post(
            "/auth/oauth/google", json={"email": "test@gmail.com", "name": "Test"}
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_returns_valid_access_token(self, client: AsyncClient):
        """Test Google OAuth returns a valid JWT access token."""
        from app.auth.jwt_manager import JWTManager

        response = await client.post(
            "/auth/oauth/google",
            json={
                "email": "newoauthuser@gmail.com",
                "name": "OAuth Test User",
                "picture": "https://lh3.googleusercontent.com/photo.jpg",
                "sub": "google-access-token-test-123",
            },
        )

        assert response.status_code == 200
        data = response.json()

        # Verify access_token is returned
        assert "access_token" in data
        assert data["access_token"] is not None
        assert len(data["access_token"]) > 0

        # Verify access_token is a valid JWT
        jwt_manager = JWTManager()
        token_data = jwt_manager.verify_token(data["access_token"])
        assert token_data["sub"] == str(data["id"])

    @pytest.mark.asyncio
    async def test_returns_role_and_is_superuser_for_new_user(self, client: AsyncClient):
        """Test Google OAuth returns role and is_superuser for new user."""
        response = await client.post(
            "/auth/oauth/google",
            json={
                "email": "newroletest@gmail.com",
                "name": "Role Test User",
                "sub": "google-role-test-456",
            },
        )

        assert response.status_code == 200
        data = response.json()

        # New users should have default role and not be superuser
        assert data["role"] == "user"
        assert data["is_superuser"] is False

    @pytest.mark.asyncio
    async def test_returns_role_for_existing_user(self, client: AsyncClient, test_user):
        """Test Google OAuth returns correct role for existing user."""
        response = await client.post(
            "/auth/oauth/google",
            json={
                "email": test_user.email,
                "name": "Existing User",
                "sub": "google-existing-role-789",
            },
        )

        assert response.status_code == 200
        data = response.json()

        # Should return correct role from existing user
        assert "role" in data
        assert data["role"] == test_user.role

    @pytest.mark.asyncio
    async def test_returns_admin_role_for_superuser(self, client: AsyncClient, admin_user):
        """Test Google OAuth returns admin role for superuser."""
        response = await client.post(
            "/auth/oauth/google",
            json={"email": admin_user.email, "name": "Admin User", "sub": "google-admin-test-101"},
        )

        assert response.status_code == 200
        data = response.json()

        # Admin users should have admin role and is_superuser
        assert data["role"] == "admin"
        assert data["is_superuser"] is True

    @pytest.mark.asyncio
    async def test_access_token_works_for_api_authentication(self, client: AsyncClient):
        """Test that the returned access_token works for API authentication."""
        # Create user via Google OAuth
        oauth_response = await client.post(
            "/auth/oauth/google",
            json={
                "email": "apitest@gmail.com",
                "name": "API Test User",
                "sub": "google-api-test-202",
            },
        )

        assert oauth_response.status_code == 200
        access_token = oauth_response.json()["access_token"]

        # Use the token to access a protected endpoint
        client.headers["Authorization"] = f"Bearer {access_token}"
        session_response = await client.get("/auth/session")

        assert session_response.status_code == 200
        session_data = session_response.json()
        assert session_data["email"] == "apitest@gmail.com"


class TestForgotPassword:
    """Integration tests for forgot password endpoint."""

    @pytest.mark.asyncio
    async def test_returns_success_for_existing_email(self, client: AsyncClient, test_user):
        """Test returns success message for existing email."""
        with patch(
            "app.services.brevo_email_service.BrevoEmailService.send_password_reset_email"
        ) as mock_send:
            mock_send.return_value = None

            response = await client.post("/auth/forgot-password", json={"email": test_user.email})

        assert response.status_code == 200
        data = response.json()
        assert "reset link was sent" in data["message"].lower()

    @pytest.mark.asyncio
    async def test_returns_success_for_nonexistent_email(self, client: AsyncClient):
        """Test returns success even for non-existent email (prevent enumeration)."""
        response = await client.post(
            "/auth/forgot-password", json={"email": "nonexistent-user-12345@example.com"}
        )

        # Should ALWAYS return success to prevent email enumeration
        assert response.status_code == 200
        data = response.json()
        assert "reset link was sent" in data["message"].lower()

    @pytest.mark.asyncio
    async def test_creates_reset_token_for_existing_user(
        self, client: AsyncClient, test_user, db_session
    ):
        """Test creates password reset token in database."""
        with patch("app.services.brevo_email_service.BrevoEmailService.send_password_reset_email"):
            await client.post("/auth/forgot-password", json={"email": test_user.email})

        # Verify token was created
        from sqlalchemy import select
        from app.models.password_reset_token import PasswordResetToken

        result = await db_session.execute(
            select(PasswordResetToken).where(PasswordResetToken.user_id == test_user.id)
        )
        token = result.scalar_one_or_none()

        assert token is not None
        assert token.used_at is None
        assert token.expires_at > datetime.now(timezone.utc)

    @pytest.mark.asyncio
    async def test_validates_email_format(self, client: AsyncClient):
        """Test validates email format."""
        response = await client.post("/auth/forgot-password", json={"email": "not-an-email"})

        assert response.status_code == 422


class TestResetPassword:
    """Integration tests for reset password endpoint."""

    @pytest.mark.asyncio
    async def test_resets_password_with_valid_token(self, client: AsyncClient, reset_token):
        """Test successfully resets password with valid token."""
        response = await client.post(
            "/auth/reset-password",
            json={"token": reset_token.token, "new_password": "NewSecurePassword123!"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "success" in data["message"].lower()

    @pytest.mark.asyncio
    async def test_marks_token_as_used(self, client: AsyncClient, reset_token, db_session):
        """Test marks token as used after password reset."""
        await client.post(
            "/auth/reset-password",
            json={"token": reset_token.token, "new_password": "NewPassword123!"},
        )

        await db_session.refresh(reset_token)
        assert reset_token.used_at is not None

    @pytest.mark.asyncio
    async def test_rejects_expired_token(self, client: AsyncClient, expired_reset_token):
        """Test rejects expired reset token."""
        response = await client.post(
            "/auth/reset-password",
            json={"token": expired_reset_token.token, "new_password": "NewPassword123!"},
        )

        assert response.status_code == 400
        assert "expired" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_rejects_used_token(self, client: AsyncClient, used_reset_token):
        """Test rejects already-used token."""
        response = await client.post(
            "/auth/reset-password",
            json={"token": used_reset_token.token, "new_password": "NewPassword123!"},
        )

        assert response.status_code == 400
        assert "invalid" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_rejects_invalid_token(self, client: AsyncClient):
        """Test rejects non-existent token."""
        response = await client.post(
            "/auth/reset-password",
            json={
                "token": "nonexistent-token-1234567890123456789012345678901234567890",
                "new_password": "NewPassword123!",
            },
        )

        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_validates_password_length(self, client: AsyncClient, reset_token):
        """Test validates minimum password length."""
        response = await client.post(
            "/auth/reset-password",
            json={
                "token": reset_token.token,
                "new_password": "short",  # Too short
            },
        )

        assert response.status_code == 422


class TestSessionValidation:
    """Integration tests for session validation endpoint."""

    @pytest.mark.asyncio
    async def test_returns_user_info_with_valid_session(self, client: AsyncClient, test_user):
        """Test returns user info when valid session cookie present."""
        # Generate a valid NextAuth.js token
        secret = "your-nextauth-secret-change-in-production-32chars"  # Default test secret
        payload = {
            "sub": str(test_user.id),
            "email": test_user.email,
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")

        # Set the session cookie
        client.cookies.set("podforger-session", token)

        response = await client.get("/auth/session")

        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == test_user.id
        assert data["email"] == test_user.email

    @pytest.mark.asyncio
    async def test_returns_401_without_session(self, client: AsyncClient):
        """Test returns 401 when no session cookie."""
        # Clear any cookies
        client.cookies.clear()

        response = await client.get("/auth/session")

        assert response.status_code == 401
        assert "not authenticated" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_returns_401_with_expired_token(self, client: AsyncClient, test_user):
        """Test returns 401 when session token is expired."""
        secret = "your-nextauth-secret-change-in-production-32chars"
        payload = {
            "sub": str(test_user.id),
            "iat": int((datetime.now(timezone.utc) - timedelta(hours=2)).timestamp()),
            "exp": int((datetime.now(timezone.utc) - timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")

        client.cookies.set("podforger-session", token)

        response = await client.get("/auth/session")

        assert response.status_code == 401
        assert "expired" in response.json()["detail"].lower()


class TestProtectedEndpointWithCookieAuth:
    """Integration tests for protected endpoints using cookie authentication."""

    @pytest.mark.asyncio
    async def test_protected_endpoint_accepts_valid_cookie(self, client: AsyncClient, test_user):
        """Test protected endpoint accepts valid session cookie."""
        secret = "your-nextauth-secret-change-in-production-32chars"
        payload = {
            "sub": str(test_user.id),
            "email": test_user.email,
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")

        client.cookies.set("podforger-session", token)

        # Call a protected endpoint
        response = await client.get("/auth/session")

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_protected_endpoint_rejects_invalid_cookie(self, client: AsyncClient):
        """Test protected endpoint rejects invalid session cookie."""
        client.cookies.set("podforger-session", "invalid-token")

        response = await client.get("/auth/session")

        assert response.status_code == 401
