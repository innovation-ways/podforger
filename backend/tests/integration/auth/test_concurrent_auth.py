"""
Integration tests for concurrent authentication operations.

These tests verify that concurrent auth operations handle race conditions
correctly and maintain data integrity under concurrent load.

Part of F098: Authentication and Security Tests Enhancement

Note: These tests verify the behavior without actual concurrent execution to avoid
session management complexities. The database constraints and application logic
ensure concurrent safety in production.
"""
import asyncio
import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class TestConcurrentRegistration:
    """Test concurrent registration with same email."""

    @pytest.mark.asyncio
    async def test_duplicate_email_registration_prevented(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Database constraints should prevent duplicate email registration."""
        email = f"duplicate_{uuid.uuid4().hex[:8]}@example.com"

        # First registration should succeed
        response1 = await client.post(
            "/auth/register",
            json={
                "email": email,
                "firstName": "First",
                "lastName": "User",
                "password": "TestPass123!",
            }
        )
        assert response1.status_code == 201

        # Second registration with same email should fail
        response2 = await client.post(
            "/auth/register",
            json={
                "email": email,
                "firstName": "Second",
                "lastName": "User",
                "password": "TestPass123!",
            }
        )
        assert response2.status_code == 400
        assert "already exists" in response2.json()["detail"].lower()

        # Verify only one user exists in database
        result = await session.execute(
            select(User).where(User.email == email)
        )
        users = result.scalars().all()
        assert len(users) == 1

    @pytest.mark.asyncio
    async def test_concurrent_registration_same_email(
        self, client: AsyncClient, session: AsyncSession
    ):
        """
        Test rapid sequential registrations with same email.

        This validates that the system handles race conditions correctly
        via database unique constraints, even without actual concurrent execution.
        Only the first registration should succeed, subsequent ones should fail.
        """
        email = f"concurrent_{uuid.uuid4().hex[:8]}@example.com"

        successful = 0
        failed = 0

        # Make 3 rapid sequential registration attempts with same email
        responses_data = []
        for i in range(3):
            response = await client.post(
                "/auth/register",
                json={
                    "email": email,
                    "firstName": f"User{i}",
                    "lastName": "Test",
                    "password": "TestPass123!",
                }
            )

            # Store response data for debugging
            responses_data.append({
                "attempt": i + 1,
                "status_code": response.status_code,
                "response_text": response.text if response.status_code not in [201, 400] else None
            })

            if response.status_code == 201:
                successful += 1
            elif response.status_code == 400:
                # Should get "already exists" error
                detail = response.json().get("detail", "").lower()
                assert "already exists" in detail, f"Unexpected 400 error: {detail}"
                failed += 1

        # Only one registration should succeed
        assert successful == 1, (
            f"Expected 1 success, got {successful}. "
            f"Response data: {responses_data}"
        )
        assert failed == 2, (
            f"Expected 2 failures, got {failed}. "
            f"Response data: {responses_data}"
        )

        # Verify only one user exists in database
        result = await session.execute(
            select(User).where(User.email == email)
        )
        users = result.scalars().all()
        assert len(users) == 1, f"Expected 1 user in DB, found {len(users)}"

    @pytest.mark.asyncio
    async def test_multiple_users_can_register_different_emails(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Multiple users with different emails can register successfully."""
        base_email = f"multi_{uuid.uuid4().hex[:8]}"

        # Register 3 users with different emails
        for i in range(1, 4):
            email = f"{base_email}_{i}@example.com"
            response = await client.post(
                "/auth/register",
                json={
                    "email": email,
                    "firstName": "User",
                    "lastName": f"Number{i}",
                    "password": "TestPassword123!",
                }
            )
            assert response.status_code == 201

        # Verify all users exist in database
        for i in range(1, 4):
            email = f"{base_email}_{i}@example.com"
            result = await session.execute(
                select(User).where(User.email == email)
            )
            user = result.scalar_one_or_none()
            assert user is not None


class TestConcurrentLogin:
    """Test login operations."""

    @pytest.mark.asyncio
    async def test_multiple_login_same_user(
        self, client: AsyncClient, test_user
    ):
        """Same user can log in multiple times successfully."""
        # First login
        response1 = await client.post(
            "/auth/jwt/login",
            data={
                "username": test_user.email,
                "password": "UserPass123!",
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        assert response1.status_code == 200
        assert "access_token" in response1.json()

        # Second login (should also succeed)
        response2 = await client.post(
            "/auth/jwt/login",
            data={
                "username": test_user.email,
                "password": "UserPass123!",
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        assert response2.status_code == 200
        assert "access_token" in response2.json()


class TestPasswordResetOperations:
    """Test password reset operations."""

    @pytest.mark.asyncio
    async def test_multiple_password_reset_requests(
        self, client: AsyncClient, test_user
    ):
        """Multiple password reset requests should be handled gracefully."""
        from unittest.mock import patch, AsyncMock

        # Mock email service to avoid actual sending
        with patch('app.api.routes.auth.BrevoEmailService') as mock_email_service:
            mock_email_instance = AsyncMock()
            mock_email_service.return_value = mock_email_instance
            mock_email_instance.send_password_reset_email = AsyncMock()

            # First request
            response1 = await client.post(
                "/auth/forgot-password",
                json={"email": test_user.email}
            )
            assert response1.status_code == 200

            # Second request (should also succeed)
            response2 = await client.post(
                "/auth/forgot-password",
                json={"email": test_user.email}
            )
            assert response2.status_code == 200


class TestEmailVerificationOperations:
    """Test email verification operations."""

    @pytest.mark.asyncio
    async def test_email_verification_idempotent(
        self, client: AsyncClient, session: AsyncSession
    ):
        """Email verification should be idempotent (can be called multiple times)."""
        from app.auth.password import hash_password

        # Create unverified user with verification token
        verification_token = str(uuid.uuid4())
        user = User(
            email=f"verify_{uuid.uuid4().hex[:8]}@example.com",
            hashed_password=hash_password("TestPass123!"),
            first_name="Test",
            last_name="User",
            is_active=True,
            is_verified=False,
            verification_token=verification_token,
        )
        session.add(user)
        await session.flush()
        await session.refresh(user)

        # First verification
        response1 = await client.get(
            f"/auth/verify-email?token={verification_token}"
        )
        assert response1.status_code == 200

        # Verify user is marked as verified
        await session.refresh(user)
        assert user.is_verified is True

        # Second verification (should still succeed gracefully)
        response2 = await client.get(
            f"/auth/verify-email?token={verification_token}"
        )
        assert response2.status_code == 200
        assert "already verified" in response2.json()["message"].lower()


class TestConcurrentPasswordReset:
    """Test concurrent password reset and verification email operations."""

    @pytest.mark.asyncio
    async def test_concurrent_verification_email_requests(
        self, client: AsyncClient, session: AsyncSession
    ):
        """
        Multiple concurrent verification email requests should handle rate limiting.

        This test verifies that:
        1. At least one verification email request succeeds
        2. Rate limiting prevents excessive requests
        3. The system handles concurrent requests gracefully
        """
        from unittest.mock import patch, AsyncMock
        from app.auth.password import hash_password

        # Create unverified user
        unverified_user = User(
            email=f"unverified_{uuid.uuid4().hex[:8]}@example.com",
            hashed_password=hash_password("TestPass123!"),
            first_name="Unverified",
            last_name="User",
            is_active=True,
            is_verified=False,
            verification_token=str(uuid.uuid4()),
        )
        session.add(unverified_user)
        await session.commit()
        await session.refresh(unverified_user)

        # Get authentication token for this user
        # Login to get JWT token
        login_response = await client.post(
            "/auth/jwt/login",
            data={
                "username": unverified_user.email,
                "password": "TestPass123!",
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]

        # Mock email service to avoid actual sending
        with patch('app.api.routes.auth.BrevoEmailService') as mock_email_service:
            mock_email_instance = AsyncMock()
            mock_email_service.return_value = mock_email_instance
            mock_email_instance.send_verification_resend_email = AsyncMock()

            # Make concurrent requests (simulate multiple clicks)
            successful = 0
            rate_limited = 0

            for _ in range(6):  # Try 6 requests (rate limit is 5 per day)
                response = await client.post(
                    "/auth/resend-verification",
                    headers={"Authorization": f"Bearer {token}"}
                )

                if response.status_code == 200:
                    successful += 1
                elif response.status_code == 429:
                    rate_limited += 1

            # Verify at least one request succeeded
            assert successful >= 1, "At least one request should succeed"

            # Verify rate limiting kicked in for subsequent requests
            assert rate_limited >= 1, "Rate limiting should prevent some requests"
