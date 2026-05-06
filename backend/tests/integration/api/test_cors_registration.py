"""
Integration tests for CORS configuration and user registration flow.

Tests verify that:
1. CORS preflight requests are handled correctly
2. User registration works from frontend origins
3. CORS headers are present on actual registration requests
"""

import pytest
from httpx import AsyncClient


class TestCORSConfiguration:
    """Test CORS configuration for frontend integration"""

    @pytest.mark.asyncio
    async def test_cors_preflight_registration_endpoint(self, client: AsyncClient):
        """Test CORS preflight for registration endpoint from localhost:3000"""
        response = await client.options(
            "/auth/register",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )

        assert response.status_code == 200
        assert "access-control-allow-origin" in response.headers
        assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
        assert "access-control-allow-methods" in response.headers
        assert "POST" in response.headers["access-control-allow-methods"]
        assert "access-control-allow-credentials" in response.headers
        assert response.headers["access-control-allow-credentials"] == "true"

    @pytest.mark.asyncio
    async def test_cors_preflight_with_127_0_0_1(self, client: AsyncClient):
        """Test CORS preflight works with 127.0.0.1 (browser alternative to localhost)"""
        response = await client.options(
            "/auth/register",
            headers={
                "Origin": "http://127.0.0.1:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )

        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:3000"

    @pytest.mark.asyncio
    async def test_cors_headers_on_actual_request(self, client: AsyncClient):
        """Test CORS headers are present on actual registration POST request"""
        response = await client.post(
            "/auth/register",
            json={
                "email": "newuser@test.com",
                "password": "SecurePass123!",
                "first_name": "Test",
                "last_name": "User",
            },
            headers={
                "Origin": "http://localhost:3000",
            },
        )

        # Registration should succeed or fail with validation, but CORS should work
        assert response.status_code in [201, 400, 422]
        assert "access-control-allow-origin" in response.headers
        assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
        assert "access-control-allow-credentials" in response.headers

    @pytest.mark.asyncio
    async def test_cors_rejected_for_unauthorized_origin(self, client: AsyncClient):
        """Test CORS blocks requests from unauthorized origins"""
        response = await client.options(
            "/auth/register",
            headers={
                "Origin": "http://malicious-site.com",
                "Access-Control-Request-Method": "POST",
            },
        )

        # CORS middleware should not include allow-origin header for unauthorized origins
        # The request itself may return 200, but without the allow-origin header
        # the browser will block it
        assert response.status_code == 200
        # Either no header, or it shouldn't match the malicious origin
        if "access-control-allow-origin" in response.headers:
            assert response.headers["access-control-allow-origin"] != "http://malicious-site.com"


class TestUserRegistrationFlow:
    """Test complete user registration flow"""

    @pytest.mark.asyncio
    async def test_successful_registration_from_frontend(self, client: AsyncClient):
        """Test successful user registration with all required fields"""
        response = await client.post(
            "/auth/register",
            json={
                "email": "testuser@podforger.dev",
                "password": "TestPass123!@#",
                "first_name": "John",
                "last_name": "Doe",
            },
            headers={
                "Origin": "http://localhost:3000",
                "Content-Type": "application/json",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "testuser@podforger.dev"
        # API returns snake_case field names (alias is for input only)
        assert data.get("first_name") == "John" or data.get("firstName") == "John"
        assert data.get("last_name") == "Doe" or data.get("lastName") == "Doe"
        assert "id" in data
        assert "password" not in data  # Password should never be in response

    @pytest.mark.asyncio
    async def test_registration_with_duplicate_email(self, client: AsyncClient):
        """Test registration fails with duplicate email"""
        # First registration (password must be 12+ chars)
        first_response = await client.post(
            "/auth/register",
            json={
                "email": "duplicate@test.com",
                "password": "SecurePass123!@#",
                "first_name": "First",
                "last_name": "User",
            },
        )
        # First registration should succeed
        assert first_response.status_code == 201, (
            f"First registration failed: {first_response.json()}"
        )

        # Second registration with same email
        response = await client.post(
            "/auth/register",
            json={
                "email": "duplicate@test.com",
                "password": "AnotherPass456!@#",
                "first_name": "Second",
                "last_name": "User",
            },
            headers={
                "Origin": "http://localhost:3000",
            },
        )

        assert response.status_code == 400
        # CORS headers should still be present even on error responses
        assert "access-control-allow-origin" in response.headers

    @pytest.mark.asyncio
    async def test_registration_validation_errors(self, client: AsyncClient):
        """Test registration fails with validation errors"""
        response = await client.post(
            "/auth/register",
            json={
                "email": "invalid-email",  # Invalid email format
                "password": "weak",  # Too weak password
                "first_name": "",  # Empty name
                "last_name": "",
            },
            headers={
                "Origin": "http://localhost:3000",
            },
        )

        assert response.status_code == 422
        # CORS headers should be present on validation errors
        assert "access-control-allow-origin" in response.headers

    @pytest.mark.asyncio
    async def test_registration_requires_all_fields(self, client: AsyncClient):
        """Test registration fails when required fields are missing"""
        response = await client.post(
            "/auth/register",
            json={
                "email": "test@test.com",
                # Missing password, first_name, last_name
            },
            headers={
                "Origin": "http://localhost:3000",
            },
        )

        assert response.status_code == 422
        data = response.json()
        assert "detail" in data


class TestCORSAcrossEndpoints:
    """Test CORS configuration works across different endpoints"""

    @pytest.mark.asyncio
    async def test_cors_on_login_endpoint(self, client: AsyncClient):
        """Test CORS on login endpoint"""
        response = await client.options(
            "/auth/jwt/login",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
            },
        )

        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == "http://localhost:3000"

    @pytest.mark.asyncio
    async def test_cors_on_api_endpoints(self, client: AsyncClient):
        """Test CORS on API v1 endpoints"""
        response = await client.options(
            "/api/v1/users",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )

        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == "http://localhost:3000"

    @pytest.mark.asyncio
    async def test_cors_on_health_endpoint(self, client: AsyncClient):
        """Test CORS on health check endpoint"""
        response = await client.get(
            "/health",
            headers={
                "Origin": "http://localhost:3000",
            },
        )

        assert response.status_code == 200
        assert "access-control-allow-origin" in response.headers
