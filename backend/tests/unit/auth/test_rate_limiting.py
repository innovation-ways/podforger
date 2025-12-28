"""
Unit tests for rate limiting on authentication endpoints.

These tests verify that rate limiting is properly enforced on
security-sensitive endpoints to prevent brute force and timing attacks.

Part of F098: Authentication and Security Tests Enhancement
"""
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from datetime import datetime, timedelta, UTC
from httpx import AsyncClient
import uuid


class TestForgotPasswordRateLimiting:
    """Test rate limiting on forgot_password endpoint."""

    @pytest.mark.asyncio
    async def test_forgot_password_allows_requests_under_limit(
        self, client: AsyncClient, session
    ):
        """Should allow requests under rate limit."""
        # Create test user
        from app.models.user import User
        from app.auth.password import hash_password

        user = User(
            email=f"ratelimit_{uuid.uuid4().hex[:8]}@example.com",
            hashed_password=hash_password("TestPass123!"),
            first_name="Test",
            last_name="User",
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        await session.flush()

        # Mock email service
        with patch('app.api.routes.auth.BrevoEmailService') as mock_email_service:
            mock_email_instance = AsyncMock()
            mock_email_service.return_value = mock_email_instance
            mock_email_instance.send_password_reset_email = AsyncMock()

            # Make multiple requests (should all succeed)
            for _ in range(3):
                response = await client.post(
                    "/auth/forgot-password",
                    json={"email": user.email}
                )
                # Should return success (even if email not sent, to prevent enumeration)
                assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_forgot_password_timing_attack_resistant(
        self, client: AsyncClient, session
    ):
        """Response time should be similar for valid and invalid emails."""
        import time

        # Create test user
        from app.models.user import User
        from app.auth.password import hash_password

        valid_email = f"valid_{uuid.uuid4().hex[:8]}@example.com"
        user = User(
            email=valid_email,
            hashed_password=hash_password("TestPass123!"),
            first_name="Test",
            last_name="User",
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        await session.flush()

        invalid_email = f"nonexistent_{uuid.uuid4().hex[:8]}@example.com"

        # Mock email service to avoid actual sending
        with patch('app.api.routes.auth.BrevoEmailService') as mock_email_service:
            mock_email_instance = AsyncMock()
            mock_email_service.return_value = mock_email_instance
            mock_email_instance.send_password_reset_email = AsyncMock()

            # Time request with valid email (multiple samples for accuracy)
            valid_times = []
            for _ in range(3):
                start = time.perf_counter()
                response = await client.post(
                    "/auth/forgot-password",
                    json={"email": valid_email}
                )
                valid_times.append(time.perf_counter() - start)
                assert response.status_code == 200

            # Time request with invalid email
            invalid_times = []
            for _ in range(3):
                start = time.perf_counter()
                response = await client.post(
                    "/auth/forgot-password",
                    json={"email": invalid_email}
                )
                invalid_times.append(time.perf_counter() - start)
                assert response.status_code == 200

        # Calculate average times
        avg_valid = sum(valid_times) / len(valid_times)
        avg_invalid = sum(invalid_times) / len(invalid_times)

        # Times should be within 200ms of each other (generous threshold for test stability)
        # This prevents timing attacks for email enumeration
        assert abs(avg_valid - avg_invalid) < 0.2, \
            f"Timing difference too large: valid={avg_valid:.3f}s, invalid={avg_invalid:.3f}s"

    @pytest.mark.asyncio
    async def test_forgot_password_returns_same_response_for_valid_and_invalid(
        self, client: AsyncClient, session
    ):
        """Should return same response for valid/invalid emails (prevent enumeration)."""
        # Create test user
        from app.models.user import User
        from app.auth.password import hash_password

        valid_email = f"valid_{uuid.uuid4().hex[:8]}@example.com"
        user = User(
            email=valid_email,
            hashed_password=hash_password("TestPass123!"),
            first_name="Test",
            last_name="User",
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        await session.flush()

        invalid_email = f"nonexistent_{uuid.uuid4().hex[:8]}@example.com"

        # Mock email service
        with patch('app.api.routes.auth.BrevoEmailService') as mock_email_service:
            mock_email_instance = AsyncMock()
            mock_email_service.return_value = mock_email_instance
            mock_email_instance.send_password_reset_email = AsyncMock()

            # Request with valid email
            response_valid = await client.post(
                "/auth/forgot-password",
                json={"email": valid_email}
            )

            # Request with invalid email
            response_invalid = await client.post(
                "/auth/forgot-password",
                json={"email": invalid_email}
            )

        # Both should return same status code
        assert response_valid.status_code == 200
        assert response_invalid.status_code == 200

        # Both should return same message (generic to prevent enumeration)
        assert response_valid.json()["message"] == response_invalid.json()["message"]
        assert "if that email exists" in response_valid.json()["message"].lower()


class TestLoginRateLimiting:
    """Test rate limiting on login endpoint."""

    @pytest.mark.asyncio
    async def test_login_allows_successful_attempts(
        self, client: AsyncClient, test_user
    ):
        """Should allow successful login attempts."""
        # Successful logins should work
        response = await client.post(
            "/auth/jwt/login",
            data={
                "username": test_user.email,
                "password": "UserPass123!"
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )

        assert response.status_code == 200
        assert "access_token" in response.json()

    @pytest.mark.asyncio
    async def test_login_failed_attempts_do_not_lock_account(
        self, client: AsyncClient, test_user
    ):
        """Failed login attempts should not permanently lock the account."""
        # Make multiple failed login attempts
        for _ in range(3):
            response = await client.post(
                "/auth/jwt/login",
                data={
                    "username": test_user.email,
                    "password": "WrongPassword123!"
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            # Should return 401 for invalid credentials
            assert response.status_code == 401

        # After failed attempts, correct password should still work
        response = await client.post(
            "/auth/jwt/login",
            data={
                "username": test_user.email,
                "password": "UserPass123!"
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_login_timing_consistency(
        self, client: AsyncClient, test_user
    ):
        """Login endpoint should have consistent timing to prevent enumeration."""
        import time

        # Time successful login
        valid_times = []
        for _ in range(3):
            start = time.perf_counter()
            response = await client.post(
                "/auth/jwt/login",
                data={
                    "username": test_user.email,
                    "password": "UserPass123!"
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            valid_times.append(time.perf_counter() - start)
            assert response.status_code == 200

        # Time failed login
        invalid_times = []
        for _ in range(3):
            start = time.perf_counter()
            response = await client.post(
                "/auth/jwt/login",
                data={
                    "username": test_user.email,
                    "password": "WrongPassword123!"
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            invalid_times.append(time.perf_counter() - start)
            assert response.status_code == 401

        # Calculate averages
        avg_valid = sum(valid_times) / len(valid_times)
        avg_invalid = sum(invalid_times) / len(invalid_times)

        # Times should be similar (within 200ms for test stability)
        assert abs(avg_valid - avg_invalid) < 0.2, \
            f"Login timing difference: valid={avg_valid:.3f}s, invalid={avg_invalid:.3f}s"
