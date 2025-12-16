"""
Integration tests for the change password API endpoint.

Tests for POST /api/v1/users/me/change-password with real database operations.
Part of the password change fix for the Settings page.

Usage:
    pytest backend/tests/integration/api/test_change_password_api.py -v
"""

import pytest
from datetime import datetime, timedelta, timezone
import jwt


class TestChangePasswordEndpoint:
    """Integration tests for the change password endpoint."""

    @pytest.mark.asyncio
    async def test_changes_password_with_valid_credentials(
        self, client, test_user, db_session
    ):
        """Test successfully changes password with correct current password."""
        from app.auth.password import hash_password, verify_password

        # Set a known password for the test user
        original_password = "OriginalPass123!"
        test_user.hashed_password = hash_password(original_password)
        await db_session.commit()
        await db_session.refresh(test_user)

        # Generate auth token
        secret = "your-nextauth-secret-change-in-production-32chars"
        payload = {
            "sub": str(test_user.user_id),
            "email": test_user.email,
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")
        client.cookies.set("podforger-session", token)

        # Change password
        new_password = "NewSecurePass456!"
        response = await client.post(
            "/api/v1/users/me/change-password",
            json={
                "current_password": original_password,
                "new_password": new_password
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "successfully" in data["message"].lower()

        # Verify password was actually changed in database
        await db_session.refresh(test_user)
        assert verify_password(new_password, test_user.hashed_password) is True
        assert verify_password(original_password, test_user.hashed_password) is False

    @pytest.mark.asyncio
    async def test_rejects_incorrect_current_password(
        self, client, test_user, db_session
    ):
        """Test rejects password change when current password is wrong."""
        from app.auth.password import hash_password

        # Set a known password
        original_password = "OriginalPass123!"
        test_user.hashed_password = hash_password(original_password)
        await db_session.commit()

        # Generate auth token
        secret = "your-nextauth-secret-change-in-production-32chars"
        payload = {
            "sub": str(test_user.user_id),
            "email": test_user.email,
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")
        client.cookies.set("podforger-session", token)

        # Try to change password with wrong current password
        response = await client.post(
            "/api/v1/users/me/change-password",
            json={
                "current_password": "WrongPassword123!",
                "new_password": "NewSecurePass456!"
            }
        )

        assert response.status_code == 400
        assert "incorrect" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_rejects_same_password(
        self, client, test_user, db_session
    ):
        """Test rejects password change when new password is same as current."""
        from app.auth.password import hash_password

        # Set a known password
        original_password = "SamePassword123!"
        test_user.hashed_password = hash_password(original_password)
        await db_session.commit()

        # Generate auth token
        secret = "your-nextauth-secret-change-in-production-32chars"
        payload = {
            "sub": str(test_user.user_id),
            "email": test_user.email,
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")
        client.cookies.set("podforger-session", token)

        # Try to change to same password
        response = await client.post(
            "/api/v1/users/me/change-password",
            json={
                "current_password": original_password,
                "new_password": original_password  # Same password
            }
        )

        assert response.status_code == 400
        assert "different" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_requires_authentication(self, client):
        """Test requires authentication to change password."""
        # Clear cookies
        client.cookies.clear()

        response = await client.post(
            "/api/v1/users/me/change-password",
            json={
                "current_password": "CurrentPass123!",
                "new_password": "NewSecurePass456!"
            }
        )

        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_validates_new_password_minimum_length(
        self, client, test_user, db_session
    ):
        """Test validates minimum password length requirement."""
        from app.auth.password import hash_password

        # Set a known password
        original_password = "OriginalPass123!"
        test_user.hashed_password = hash_password(original_password)
        await db_session.commit()

        # Generate auth token
        secret = "your-nextauth-secret-change-in-production-32chars"
        payload = {
            "sub": str(test_user.user_id),
            "email": test_user.email,
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")
        client.cookies.set("podforger-session", token)

        # Try to change to short password
        response = await client.post(
            "/api/v1/users/me/change-password",
            json={
                "current_password": original_password,
                "new_password": "Short1!"  # Less than 12 chars
            }
        )

        assert response.status_code == 422  # Validation error

    @pytest.mark.asyncio
    async def test_validates_new_password_maximum_length(
        self, client, test_user, db_session
    ):
        """Test validates maximum password length requirement."""
        from app.auth.password import hash_password

        # Set a known password
        original_password = "OriginalPass123!"
        test_user.hashed_password = hash_password(original_password)
        await db_session.commit()

        # Generate auth token
        secret = "your-nextauth-secret-change-in-production-32chars"
        payload = {
            "sub": str(test_user.user_id),
            "email": test_user.email,
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")
        client.cookies.set("podforger-session", token)

        # Try to change to too-long password
        long_password = "A" * 129  # 129 characters
        response = await client.post(
            "/api/v1/users/me/change-password",
            json={
                "current_password": original_password,
                "new_password": long_password
            }
        )

        assert response.status_code == 422  # Validation error

    @pytest.mark.asyncio
    async def test_preserves_user_data_after_password_change(
        self, client, test_user, db_session
    ):
        """Test that password change doesn't affect other user data."""
        from app.auth.password import hash_password

        # Set a known password and record user data
        original_password = "OriginalPass123!"
        test_user.hashed_password = hash_password(original_password)
        original_email = test_user.email
        original_first_name = test_user.first_name
        await db_session.commit()
        await db_session.refresh(test_user)

        # Generate auth token
        secret = "your-nextauth-secret-change-in-production-32chars"
        payload = {
            "sub": str(test_user.user_id),
            "email": test_user.email,
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")
        client.cookies.set("podforger-session", token)

        # Change password
        response = await client.post(
            "/api/v1/users/me/change-password",
            json={
                "current_password": original_password,
                "new_password": "NewSecurePass456!"
            }
        )

        assert response.status_code == 200

        # Verify other user data unchanged
        await db_session.refresh(test_user)
        assert test_user.email == original_email
        assert test_user.first_name == original_first_name
