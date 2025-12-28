"""Integration tests for authentication API endpoints.

TDD: Write tests FIRST - these will fail until implementation.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestRegistrationAPI:
    """Test user registration endpoints."""

    async def test_register_new_user_success(self, client: AsyncClient):
        """Should successfully register new user."""
        response = await client.post(
            "/auth/register",
            json={
                "email": "newuser@example.com",
                "password": "SecurePass123!",
                "first_name": "New",
                "last_name": "User",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert "id" in data  # API returns 'id' not 'user_id' due to field alias
        assert "hashed_password" not in data  # Should not expose password

    async def test_register_duplicate_email_fails(self, client: AsyncClient, existing_user):
        """Should reject registration with duplicate email."""
        response = await client.post(
            "/auth/register",
            json={
                "email": existing_user.email,
                "password": "SecurePass123!",
                "first_name": "Duplicate",
                "last_name": "User",
            },
        )

        assert response.status_code == 400
        data = response.json()
        assert (
            "already_exists" in data["detail"].lower()
        )  # FastAPI-Users uses REGISTER_USER_ALREADY_EXISTS

    async def test_register_weak_password_fails(self, client: AsyncClient):
        """Should reject registration with weak password."""
        response = await client.post(
            "/auth/register",
            json={
                "email": "weakpass@example.com",
                "password": "weak",
                "first_name": "Weak Pass",
                "last_name": "User",
            },
        )

        assert response.status_code == 422
        data = response.json()
        assert "password" in str(data).lower()


@pytest.mark.asyncio
class TestLoginAPI:
    """Test user login endpoints."""

    async def test_login_with_valid_credentials(self, client: AsyncClient, verified_user):
        """Should successfully login with valid credentials."""
        response = await client.post(
            "/auth/jwt/login",
            data={
                "username": verified_user.email,
                "password": "UserPass123!",  # Must match password in regular_user fixture
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    async def test_login_with_invalid_password(self, client: AsyncClient, verified_user):
        """Should reject login with invalid password."""
        response = await client.post(
            "/auth/jwt/login",
            data={"username": verified_user.email, "password": "WrongPassword123!"},
        )

        assert response.status_code == 400
        data = response.json()
        assert "credentials" in data["detail"].lower()

    async def test_login_with_nonexistent_user(self, client: AsyncClient):
        """Should reject login for nonexistent user."""
        response = await client.post(
            "/auth/jwt/login",
            data={"username": "nonexistent@example.com", "password": "SomePassword123!"},
        )

        assert response.status_code == 400

    async def test_login_with_inactive_user(self, client: AsyncClient, inactive_user):
        """Should reject login for inactive user."""
        response = await client.post(
            "/auth/jwt/login",
            data={
                "username": inactive_user.email,
                "password": "InactivePass123!",  # Must match password in inactive_user fixture
            },
        )

        assert response.status_code == 400


@pytest.mark.asyncio
class TestLogoutAPI:
    """Test user logout endpoints."""

    async def test_logout_with_valid_token(self, client: AsyncClient, user_token):
        """Should successfully logout with valid token."""
        response = await client.post(
            "/auth/jwt/logout", headers={"Authorization": f"Bearer {user_token}"}
        )

        # FastAPI-Users JWT logout returns 200 or 204
        assert response.status_code in [200, 204]

    async def test_logout_without_token(self, client: AsyncClient):
        """Should reject logout without token."""
        response = await client.post("/auth/jwt/logout")

        assert response.status_code == 401

    async def test_logout_with_invalid_token(self, client: AsyncClient):
        """Should reject logout with invalid token."""
        response = await client.post(
            "/auth/jwt/logout", headers={"Authorization": "Bearer invalid.token.here"}
        )

        assert response.status_code == 401

    async def test_token_remains_valid_after_logout_jwt(self, client: AsyncClient, verified_user):
        """
        Should document JWT logout behavior (stateless).

        With JWT bearer transport, tokens remain technically valid until expiration
        since there's no server-side session. The logout endpoint exists for
        client-side cleanup and potential future stateful implementations.
        """
        # Login first
        login_response = await client.post(
            "/auth/jwt/login",
            data={
                "username": verified_user.email,
                "password": "UserPass123!",  # Must match password in regular_user fixture
            },
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]

        # Logout
        logout_response = await client.post(
            "/auth/jwt/logout", headers={"Authorization": f"Bearer {token}"}
        )
        assert logout_response.status_code in [200, 204]

        # With JWT (stateless), token still works until expiration
        # This documents expected behavior - clients should discard token
        me_response = await client.get(
            "/api/v1/users/me", headers={"Authorization": f"Bearer {token}"}
        )
        assert me_response.status_code == 200  # JWT still valid


@pytest.mark.asyncio
class TestProtectedEndpoints:
    """Test protected endpoint access."""

    async def test_access_protected_endpoint_with_valid_token(
        self, client: AsyncClient, user_token
    ):
        """Should access protected endpoint with valid token."""
        response = await client.get(
            "/api/v1/users/me", headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "email" in data

    async def test_access_protected_endpoint_without_token(self, client: AsyncClient):
        """Should reject access without token."""
        response = await client.get("/api/v1/users/me")

        assert response.status_code == 401

    async def test_access_protected_endpoint_with_invalid_token(self, client: AsyncClient):
        """Should reject access with invalid token."""
        response = await client.get(
            "/api/v1/users/me", headers={"Authorization": "Bearer invalid.token.here"}
        )

        assert response.status_code == 401

    async def test_access_admin_endpoint_as_regular_user(self, client: AsyncClient, user_token):
        """Should reject admin endpoint access for regular user."""
        response = await client.get(
            "/admin/users", headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 403
