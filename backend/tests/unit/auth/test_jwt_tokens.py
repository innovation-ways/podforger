"""Unit tests for JWT token management.

TDD: Write tests FIRST - these will fail until implementation.
"""

import pytest
from datetime import UTC, datetime, timedelta
from app.auth.jwt_manager import JWTManager


class TestJWTTokenGeneration:
    """Test JWT token generation."""

    def test_create_access_token_returns_string(self):
        """Should return JWT token as string."""
        jwt_manager = JWTManager()

        token = jwt_manager.create_access_token(user_id=123)

        assert isinstance(token, str)
        assert len(token) > 0

    def test_create_access_token_contains_user_id(self):
        """Should encode user_id in token payload."""
        jwt_manager = JWTManager()
        user_id = 456

        token = jwt_manager.create_access_token(user_id=user_id)
        payload = jwt_manager.verify_token(token)

        assert payload["sub"] == str(user_id)

    def test_create_access_token_has_expiration(self):
        """Should include expiration time in token."""
        jwt_manager = JWTManager()

        token = jwt_manager.create_access_token(user_id=123)
        payload = jwt_manager.verify_token(token)

        assert "exp" in payload
        exp_timestamp = payload["exp"]
        exp_datetime = datetime.fromtimestamp(exp_timestamp, tz=UTC)
        now = datetime.now(UTC)
        assert exp_datetime > now
        # Should expire in 30 days (matches NextAuth session lifetime)
        time_diff = (exp_datetime - now).total_seconds()
        expected_seconds = 30 * 24 * 60 * 60  # 30 days
        assert expected_seconds - 300 < time_diff < expected_seconds + 300

    def test_create_refresh_token_expiration(self):
        """Should create refresh token with 30-day expiration."""
        jwt_manager = JWTManager()

        token = jwt_manager.create_refresh_token(user_id=123)
        payload = jwt_manager.verify_token(token)

        exp_timestamp = payload["exp"]
        exp_datetime = datetime.fromtimestamp(exp_timestamp, tz=UTC)
        now = datetime.now(UTC)
        time_diff = (exp_datetime - now).total_seconds()
        # Should be approximately 30 days
        expected_seconds = 30 * 24 * 60 * 60
        assert expected_seconds - 300 < time_diff < expected_seconds + 300


class TestJWTTokenVerification:
    """Test JWT token verification."""

    def test_verify_token_with_valid_token(self):
        """Should successfully verify valid token."""
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=123)

        payload = jwt_manager.verify_token(token)

        assert payload is not None
        assert "sub" in payload
        assert payload["sub"] == "123"

    def test_verify_token_with_invalid_token(self):
        """Should raise exception for invalid token."""
        jwt_manager = JWTManager()
        invalid_token = "invalid.jwt.token"

        with pytest.raises(Exception):  # Will be JWTError in implementation
            jwt_manager.verify_token(invalid_token)

    def test_verify_token_with_expired_token(self):
        """Should raise exception for expired token."""
        jwt_manager = JWTManager()
        # Create token that expires immediately
        expired_token = jwt_manager._create_token(
            user_id=123,
            expires_delta=timedelta(seconds=-1),  # Already expired
        )

        with pytest.raises(Exception):  # Will be JWTError in implementation
            jwt_manager.verify_token(expired_token)

    def test_verify_token_with_tampered_signature(self):
        """Should reject token with tampered signature."""
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=123)
        # Tamper with token by replacing the signature with an invalid one
        # JWT format: header.payload.signature
        parts = token.split(".")
        if len(parts) == 3:
            # Replace signature with a completely different invalid signature
            tampered_token = f"{parts[0]}.{parts[1]}.INVALIDSIGNATURE123456789"
        else:
            # Fallback: append invalid characters
            tampered_token = token + "INVALID"

        with pytest.raises(Exception):  # Will be JWTError in implementation
            jwt_manager.verify_token(tampered_token)

    def test_verify_token_extracts_user_id(self):
        """Should extract user_id from token payload."""
        jwt_manager = JWTManager()
        user_id = 789
        token = jwt_manager.create_access_token(user_id=user_id)

        payload = jwt_manager.verify_token(token)

        assert int(payload["sub"]) == user_id
