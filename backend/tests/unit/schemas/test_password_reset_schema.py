"""
Unit tests for Password Reset Pydantic schemas.

Tests request and response schemas for password reset endpoints.
Part of F070: NextAuth.js Migration.
"""

import pytest
from pydantic import ValidationError

from app.schemas.password_reset import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    GoogleOAuthRequest,
    GoogleOAuthResponse,
    ResetPasswordRequest,
    ResetPasswordResponse,
    SessionResponse,
)


class TestForgotPasswordRequest:
    """Tests for ForgotPasswordRequest schema."""

    def test_valid_email(self):
        """Test valid email is accepted."""
        request = ForgotPasswordRequest(email="user@example.com")
        assert request.email == "user@example.com"

    def test_invalid_email_format(self):
        """Test invalid email format is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            ForgotPasswordRequest(email="not-an-email")

        errors = exc_info.value.errors()
        assert any("email" in str(e).lower() for e in errors)

    def test_missing_email(self):
        """Test missing email raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            ForgotPasswordRequest()

        errors = exc_info.value.errors()
        assert any(e["type"] == "missing" for e in errors)

    def test_email_with_plus_sign(self):
        """Test email with plus sign is accepted."""
        request = ForgotPasswordRequest(email="user+tag@example.com")
        assert request.email == "user+tag@example.com"


class TestForgotPasswordResponse:
    """Tests for ForgotPasswordResponse schema."""

    def test_default_message(self):
        """Test default message is set."""
        response = ForgotPasswordResponse()
        assert response.message == "If that email exists, a password reset link was sent."

    def test_custom_message(self):
        """Test custom message can be set."""
        response = ForgotPasswordResponse(message="Custom message")
        assert response.message == "Custom message"


class TestResetPasswordRequest:
    """Tests for ResetPasswordRequest schema."""

    def test_valid_request(self):
        """Test valid reset request."""
        request = ResetPasswordRequest(
            token="a" * 32,  # 32 character token
            new_password="securepassword123"
        )
        assert len(request.token) == 32
        assert request.new_password == "securepassword123"

    def test_token_too_short(self):
        """Test token below minimum length is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            ResetPasswordRequest(
                token="short",  # Less than 32 chars
                new_password="validpassword"
            )

        errors = exc_info.value.errors()
        assert any("token" in str(e).lower() or "min_length" in str(e).lower() for e in errors)

    def test_password_too_short(self):
        """Test password below minimum length is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            ResetPasswordRequest(
                token="a" * 32,
                new_password="short"  # Less than 8 chars
            )

        errors = exc_info.value.errors()
        assert any("password" in str(e).lower() or "min_length" in str(e).lower() for e in errors)

    def test_password_too_long(self):
        """Test password exceeding maximum length is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            ResetPasswordRequest(
                token="a" * 32,
                new_password="x" * 129  # More than 128 chars
            )

        errors = exc_info.value.errors()
        assert any("password" in str(e).lower() or "max_length" in str(e).lower() for e in errors)

    def test_minimum_valid_password(self):
        """Test minimum valid password length is accepted."""
        request = ResetPasswordRequest(
            token="a" * 32,
            new_password="12345678"  # Exactly 8 chars
        )
        assert len(request.new_password) == 8

    def test_maximum_valid_password(self):
        """Test maximum valid password length is accepted."""
        request = ResetPasswordRequest(
            token="a" * 32,
            new_password="x" * 128  # Exactly 128 chars
        )
        assert len(request.new_password) == 128


class TestResetPasswordResponse:
    """Tests for ResetPasswordResponse schema."""

    def test_default_message(self):
        """Test default success message."""
        response = ResetPasswordResponse()
        assert response.message == "Password reset successful"

    def test_custom_message(self):
        """Test custom message can be set."""
        response = ResetPasswordResponse(message="Your password has been updated")
        assert response.message == "Your password has been updated"


class TestGoogleOAuthRequest:
    """Tests for GoogleOAuthRequest schema."""

    def test_valid_request(self):
        """Test valid Google OAuth request."""
        request = GoogleOAuthRequest(
            email="user@gmail.com",
            name="John Doe",
            picture="https://lh3.googleusercontent.com/photo.jpg",
            sub="123456789012345678901"
        )
        assert request.email == "user@gmail.com"
        assert request.name == "John Doe"
        assert request.picture == "https://lh3.googleusercontent.com/photo.jpg"
        assert request.sub == "123456789012345678901"

    def test_optional_fields(self):
        """Test request with only required fields."""
        request = GoogleOAuthRequest(
            email="user@gmail.com",
            sub="123456789012345678901"
        )
        assert request.name is None
        assert request.picture is None

    def test_invalid_email(self):
        """Test invalid email is rejected."""
        with pytest.raises(ValidationError):
            GoogleOAuthRequest(
                email="not-valid",
                sub="123456789012345678901"
            )

    def test_missing_sub(self):
        """Test missing sub (subject identifier) raises error."""
        with pytest.raises(ValidationError):
            GoogleOAuthRequest(email="user@gmail.com")


class TestGoogleOAuthResponse:
    """Tests for GoogleOAuthResponse schema."""

    def test_complete_response(self):
        """Test complete OAuth response."""
        response = GoogleOAuthResponse(
            id=1,
            email="user@gmail.com",
            name="John Doe",
            tier="pro",
            is_verified=True,
            access_token="test_jwt_token"
        )
        assert response.id == 1
        assert response.email == "user@gmail.com"
        assert response.name == "John Doe"
        assert response.tier == "pro"
        assert response.is_verified is True
        assert response.access_token == "test_jwt_token"

    def test_default_values(self):
        """Test default values are applied."""
        response = GoogleOAuthResponse(
            id=1,
            email="user@gmail.com",
            access_token="test_jwt_token"
        )
        assert response.name is None
        assert response.tier == "free"
        assert response.is_verified is True  # Always True for OAuth
        assert response.access_token == "test_jwt_token"

    def test_missing_required_fields(self):
        """Test missing required fields raise error."""
        with pytest.raises(ValidationError):
            GoogleOAuthResponse(email="user@gmail.com")  # Missing id


class TestSessionResponse:
    """Tests for SessionResponse schema."""

    def test_complete_session(self):
        """Test complete session response."""
        response = SessionResponse(
            user_id=1,
            email="user@example.com",
            name="Test User",
            tier="premium",
            is_verified=True,
            role="admin"
        )
        assert response.user_id == 1
        assert response.email == "user@example.com"
        assert response.name == "Test User"
        assert response.tier == "premium"
        assert response.is_verified is True
        assert response.role == "admin"

    def test_default_values(self):
        """Test default values for session response."""
        response = SessionResponse(
            user_id=1,
            email="user@example.com",
            is_verified=True
        )
        assert response.name is None
        assert response.tier == "free"
        assert response.role == "user"

    def test_missing_required_fields(self):
        """Test missing required fields raise error."""
        with pytest.raises(ValidationError):
            SessionResponse(
                user_id=1,
                email="user@example.com"
                # Missing is_verified which is required
            )

    def test_serialization(self):
        """Test session can be serialized to dict."""
        response = SessionResponse(
            user_id=1,
            email="user@example.com",
            name="Test",
            tier="free",
            is_verified=True,
            role="user"
        )
        data = response.model_dump()

        assert data["user_id"] == 1
        assert data["email"] == "user@example.com"
        assert data["name"] == "Test"
        assert data["tier"] == "free"
        assert data["is_verified"] is True
        assert data["role"] == "user"
