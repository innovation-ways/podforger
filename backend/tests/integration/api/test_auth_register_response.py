"""
Integration tests for user registration endpoint response handling.

Validates that the registration endpoint returns proper HTTP responses
when rate limiting middleware (slowapi) is active, preventing the
'parameter response must be an instance of starlette.responses.Response'
error that occurs when endpoints return Pydantic models instead of
Response objects through the slowapi middleware chain.

Usage:
    pytest backend/tests/integration/api/test_auth_register_response.py -v
"""

import pytest
from httpx import AsyncClient


pytestmark = pytest.mark.integration


class TestRegistrationEndpointResponse:
    """Integration tests for /auth/register endpoint response handling."""

    @pytest.mark.asyncio
    async def test_register_new_user_returns_201(self, client: AsyncClient):
        """
        Registration must return 201 with valid JSON response.

        This test catches the slowapi middleware crash where returning
        a Pydantic model instead of a Response caused:
        'parameter response must be an instance of starlette.responses.Response'
        """
        response = await client.post(
            "/auth/register",
            json={
                "email": "integration_register_test@example.com",
                "password": "SecureTestPass123!",
            },
        )

        assert response.status_code == 201, (
            f"Expected 201 Created, got {response.status_code}. Body: {response.text}"
        )
        data = response.json()
        assert data["email"] == "integration_register_test@example.com"
        assert "id" in data
        assert data["isVerified"] is False
        assert data["isActive"] is True

    @pytest.mark.asyncio
    async def test_register_duplicate_email_returns_400(self, client: AsyncClient, test_user):
        """
        Registering with an existing email must return 400, not a server error.

        Ensures the error path also returns a proper Response through slowapi.
        """
        response = await client.post(
            "/auth/register",
            json={
                "email": test_user.email,
                "password": "AnyPassword123!",
            },
        )

        assert response.status_code == 400
        data = response.json()
        assert "already exists" in data["detail"].lower()

    @pytest.mark.asyncio
    async def test_register_response_is_valid_json(self, client: AsyncClient):
        """
        Registration response must be parseable JSON (not a serialization error).

        When endpoints return Pydantic models through slowapi, the response
        body may be malformed. This verifies the full response is valid JSON
        with all expected UserRead fields.
        """
        response = await client.post(
            "/auth/register",
            json={
                "email": "json_validation_test@example.com",
                "password": "SecureTestPass123!",
            },
        )

        assert response.status_code == 201
        data = response.json()

        # Verify all expected UserRead fields are present
        expected_fields = [
            "id",
            "email",
            "role",
            "isActive",
            "isVerified",
            "isSuperuser",
            "timezone",
        ]
        for field in expected_fields:
            assert field in data, f"Missing expected field '{field}' in registration response"

    @pytest.mark.asyncio
    async def test_register_response_has_correct_content_type(self, client: AsyncClient):
        """Registration must return application/json content type."""
        response = await client.post(
            "/auth/register",
            json={
                "email": "content_type_test@example.com",
                "password": "SecureTestPass123!",
            },
        )

        assert response.status_code == 201
        assert "application/json" in response.headers.get("content-type", "")


class TestForgotPasswordEndpointResponse:
    """Integration tests for /auth/forgot-password response handling."""

    @pytest.mark.asyncio
    async def test_forgot_password_returns_200(self, client: AsyncClient):
        """
        Forgot password must return 200 with JSON response through slowapi.
        """
        response = await client.post(
            "/auth/forgot-password",
            json={"email": "nonexistent@example.com"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "message" in data
