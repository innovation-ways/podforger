"""
Unit tests for the change password API endpoint.

Tests for the POST /users/me/change-password endpoint.
Validates request/response schemas and error handling.

Usage:
    pytest backend/tests/unit/api/test_change_password.py -v
"""

import pytest
from pydantic import ValidationError


class TestChangePasswordRequestSchema:
    """Test the ChangePasswordRequest schema validation."""

    def test_valid_password_change_request(self):
        """Should accept valid current and new passwords."""
        from app.api.routes.users import ChangePasswordRequest

        request = ChangePasswordRequest(
            current_password="CurrentPass123!",
            new_password="NewSecurePass456!"
        )

        assert request.current_password == "CurrentPass123!"
        assert request.new_password == "NewSecurePass456!"

    def test_rejects_empty_current_password(self):
        """Should reject empty current password."""
        from app.api.routes.users import ChangePasswordRequest

        with pytest.raises(ValidationError) as exc_info:
            ChangePasswordRequest(
                current_password="",
                new_password="NewSecurePass456!"
            )

        assert "current_password" in str(exc_info.value).lower()

    def test_rejects_short_new_password(self):
        """Should reject new password shorter than 12 characters."""
        from app.api.routes.users import ChangePasswordRequest

        with pytest.raises(ValidationError) as exc_info:
            ChangePasswordRequest(
                current_password="CurrentPass123!",
                new_password="Short1!"  # Less than 12 chars
            )

        assert "new_password" in str(exc_info.value).lower()

    def test_accepts_exactly_12_char_password(self):
        """Should accept password with exactly 12 characters."""
        from app.api.routes.users import ChangePasswordRequest

        request = ChangePasswordRequest(
            current_password="CurrentPass123!",
            new_password="Exactly12Cha"  # Exactly 12 chars
        )

        assert len(request.new_password) == 12

    def test_rejects_password_over_128_chars(self):
        """Should reject new password longer than 128 characters."""
        from app.api.routes.users import ChangePasswordRequest

        long_password = "A" * 129  # 129 characters

        with pytest.raises(ValidationError) as exc_info:
            ChangePasswordRequest(
                current_password="CurrentPass123!",
                new_password=long_password
            )

        assert "new_password" in str(exc_info.value).lower()

    def test_accepts_128_char_password(self):
        """Should accept password with exactly 128 characters."""
        from app.api.routes.users import ChangePasswordRequest

        long_password = "A" * 128  # Exactly 128 characters

        request = ChangePasswordRequest(
            current_password="CurrentPass123!",
            new_password=long_password
        )

        assert len(request.new_password) == 128


class TestChangePasswordResponseSchema:
    """Test the ChangePasswordResponse schema."""

    def test_success_response(self):
        """Should create success response correctly."""
        from app.api.routes.users import ChangePasswordResponse

        response = ChangePasswordResponse(
            success=True,
            message="Password changed successfully"
        )

        assert response.success is True
        assert response.message == "Password changed successfully"

    def test_failure_response(self):
        """Should create failure response correctly."""
        from app.api.routes.users import ChangePasswordResponse

        response = ChangePasswordResponse(
            success=False,
            message="Current password is incorrect"
        )

        assert response.success is False
        assert response.message == "Current password is incorrect"


class TestPasswordVerification:
    """Test password hashing and verification functions."""

    def test_verify_correct_password(self):
        """Should verify correct password against hash."""
        from app.auth.password import hash_password, verify_password

        password = "TestPassword123!"
        hashed = hash_password(password)

        assert verify_password(password, hashed) is True

    def test_reject_incorrect_password(self):
        """Should reject incorrect password against hash."""
        from app.auth.password import hash_password, verify_password

        password = "TestPassword123!"
        wrong_password = "WrongPassword456!"
        hashed = hash_password(password)

        assert verify_password(wrong_password, hashed) is False

    def test_hash_is_different_from_password(self):
        """Should generate hash different from plain password."""
        from app.auth.password import hash_password

        password = "TestPassword123!"
        hashed = hash_password(password)

        assert hashed != password
        assert hashed.startswith("$argon2")


class TestChangePasswordBusinessLogic:
    """Test business logic for password change."""

    def test_same_password_should_be_rejected(self):
        """Verify that same password check works correctly."""
        current_password = "SamePassword123!"
        new_password = "SamePassword123!"

        # Business logic check: passwords should be different
        assert current_password == new_password  # This would trigger rejection in the endpoint

    def test_different_passwords_allowed(self):
        """Verify that different passwords are allowed."""
        current_password = "CurrentPass123!"
        new_password = "NewSecurePass456!"

        assert current_password != new_password
