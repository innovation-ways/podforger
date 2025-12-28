"""
Unit tests for NextAuth.js token validation.

Tests for decoding and validating NextAuth.js JWT tokens from cookies.
Part of F070: NextAuth.js Migration.

Usage:
    pytest backend/tests/unit/core/test_nextauth.py -v
"""

import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException


class TestDecodeNextauthToken:
    """Tests for NextAuth.js token decoding."""

    def test_decode_valid_token(self):
        """Test decoding valid NextAuth.js token."""
        import jwt

        secret = "test-secret-key-at-least-32-chars-long"
        payload = {
            "sub": "123",
            "email": "test@example.com",
            "name": "Test User",
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")

        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = secret

            from app.core.nextauth import decode_nextauth_token
            result = decode_nextauth_token(token)

        assert result["sub"] == "123"
        assert result["email"] == "test@example.com"
        assert result["name"] == "Test User"

    def test_decode_expired_token_raises_401(self):
        """Test expired token raises HTTPException with 401."""
        import jwt

        secret = "test-secret-key-at-least-32-chars-long"
        payload = {
            "sub": "123",
            "email": "test@example.com",
            "iat": int((datetime.now(timezone.utc) - timedelta(hours=2)).timestamp()),
            "exp": int((datetime.now(timezone.utc) - timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")

        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = secret

            from app.core.nextauth import decode_nextauth_token
            with pytest.raises(HTTPException) as exc_info:
                decode_nextauth_token(token)

        assert exc_info.value.status_code == 401
        assert "expired" in exc_info.value.detail.lower()

    def test_decode_invalid_token_raises_401(self):
        """Test invalid/malformed token raises HTTPException with 401."""
        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = "test-secret-key-at-least-32-chars-long"

            from app.core.nextauth import decode_nextauth_token
            with pytest.raises(HTTPException) as exc_info:
                decode_nextauth_token("invalid-token-string")

        assert exc_info.value.status_code == 401

    def test_decode_wrong_secret_raises_401(self):
        """Test token signed with wrong secret raises HTTPException with 401."""
        import jwt

        wrong_secret = "wrong-secret-key-32-chars-padding"
        correct_secret = "correct-secret-32-chars-padding!"

        payload = {
            "sub": "123",
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, wrong_secret, algorithm="HS256")

        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = correct_secret

            from app.core.nextauth import decode_nextauth_token
            with pytest.raises(HTTPException) as exc_info:
                decode_nextauth_token(token)

        assert exc_info.value.status_code == 401

    def test_decode_token_without_sub_raises_401(self):
        """Test token without 'sub' claim raises HTTPException."""
        import jwt

        secret = "test-secret-key-at-least-32-chars-long"
        payload = {
            "email": "test@example.com",
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")

        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = secret

            from app.core.nextauth import decode_nextauth_token
            with pytest.raises(HTTPException) as exc_info:
                decode_nextauth_token(token)

        assert exc_info.value.status_code == 401
        assert "sub" in exc_info.value.detail.lower() or "user" in exc_info.value.detail.lower()


class TestValidateSessionCookie:
    """Tests for session cookie validation."""

    def test_missing_cookie_raises_401(self):
        """Test missing cookie (None) raises HTTPException with 401."""
        from app.core.nextauth import validate_session_cookie

        with pytest.raises(HTTPException) as exc_info:
            validate_session_cookie(None)

        assert exc_info.value.status_code == 401
        assert "no session cookie" in exc_info.value.detail.lower()

    def test_empty_cookie_raises_401(self):
        """Test empty string cookie raises HTTPException with 401."""
        from app.core.nextauth import validate_session_cookie

        with pytest.raises(HTTPException) as exc_info:
            validate_session_cookie("")

        assert exc_info.value.status_code == 401
        assert "no session cookie" in exc_info.value.detail.lower()

    def test_valid_cookie_returns_payload(self):
        """Test valid cookie returns decoded payload."""
        import jwt

        secret = "test-secret-key-at-least-32-chars-long"
        payload = {
            "sub": "456",
            "email": "user@example.com",
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")

        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = secret

            from app.core.nextauth import validate_session_cookie
            result = validate_session_cookie(token)

        assert result["sub"] == "456"
        assert result["email"] == "user@example.com"


class TestGetSessionCookie:
    """Tests for extracting session cookie from request."""

    def test_extracts_cookie_from_request(self):
        """Test extracting NextAuth.js session cookie from request."""
        from app.core.nextauth import get_session_cookie

        mock_request = MagicMock()
        # Simulate production cookie being present
        mock_request.cookies.get.return_value = "test-session-token"

        result = get_session_cookie(mock_request)

        # The function tries __Secure-next-auth.session-token first
        mock_request.cookies.get.assert_called_with("__Secure-next-auth.session-token")
        assert result == "test-session-token"

    def test_returns_none_when_cookie_missing(self):
        """Test returns None when cookie is not present."""
        from app.core.nextauth import get_session_cookie

        mock_request = MagicMock()
        mock_request.cookies.get.return_value = None

        result = get_session_cookie(mock_request)

        assert result is None

    def test_get_session_cookie_primary_name(self):
        """Should use __Secure-next-auth.session-token (production HTTPS)."""
        from app.core.nextauth import get_session_cookie

        mock_request = MagicMock()
        mock_request.cookies = {
            "__Secure-next-auth.session-token": "secure-token",
            "next-auth.session-token": "dev-token",
            "podforger-session": "legacy-token",
        }

        result = get_session_cookie(mock_request)

        # Should return the secure (primary) cookie
        assert result == "secure-token"

    def test_get_session_cookie_fallback_to_dev(self):
        """Should fall back to next-auth.session-token (development HTTP)."""
        from app.core.nextauth import get_session_cookie

        mock_request = MagicMock()
        mock_request.cookies = {
            "next-auth.session-token": "dev-token",
            "podforger-session": "legacy-token",
        }

        result = get_session_cookie(mock_request)

        # Should return dev cookie when secure not present
        assert result == "dev-token"

    def test_get_session_cookie_fallback_to_legacy(self):
        """Should fall back to podforger-session (legacy cookie name)."""
        from app.core.nextauth import get_session_cookie

        mock_request = MagicMock()
        mock_request.cookies = {
            "podforger-session": "legacy-token",
        }

        result = get_session_cookie(mock_request)

        # Should return legacy cookie when others not present
        assert result == "legacy-token"

    def test_get_session_cookie_no_cookie_returns_none(self):
        """Should return None when no session cookie is present."""
        from app.core.nextauth import get_session_cookie

        mock_request = MagicMock()
        mock_request.cookies = {}

        result = get_session_cookie(mock_request)

        # Should gracefully return None
        assert result is None


class TestTokenSecurity:
    """Tests for token security features (F098 enhancement)."""

    def test_decode_token_rejects_none_algorithm(self):
        """Should prevent algorithm confusion attack (none algorithm)."""
        import jwt

        secret = "test-secret-key-at-least-32-chars-long"
        payload = {
            "sub": "123",
            "email": "attacker@example.com",
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }

        # Try to create token with "none" algorithm (algorithm confusion attack)
        # PyJWT library prevents encoding with "none" algorithm by default
        # So we test that even if someone manually crafts such a token, it's rejected
        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = secret

            from app.core.nextauth import decode_nextauth_token

            # Token with algorithm "none" would be rejected
            # We verify our decode function only accepts HS256
            with pytest.raises(HTTPException) as exc_info:
                # This will fail because JWT with "none" algorithm is malformed
                decode_nextauth_token("eyJhbGciOiJub25lIn0.eyJzdWIiOiIxMjMifQ.")

            assert exc_info.value.status_code == 401

    def test_decode_token_rejects_wrong_algorithm(self):
        """Should only accept HS256 algorithm, reject others."""
        import jwt

        secret = "test-secret-key-at-least-32-chars-long"
        payload = {
            "sub": "123",
            "email": "test@example.com",
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }

        # Create token with HS384 (different algorithm)
        token_hs384 = jwt.encode(payload, secret, algorithm="HS384")

        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = secret

            from app.core.nextauth import decode_nextauth_token

            # Should reject token with wrong algorithm
            with pytest.raises(HTTPException) as exc_info:
                decode_nextauth_token(token_hs384)

            assert exc_info.value.status_code == 401

    def test_decode_token_handles_unexpected_claims(self):
        """Extra claims in token should not cause errors."""
        import jwt

        secret = "test-secret-key-at-least-32-chars-long"
        payload = {
            "sub": "123",
            "email": "test@example.com",
            "name": "Test User",
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
            # Extra claims that might be added by NextAuth or other systems
            "picture": "https://example.com/avatar.jpg",
            "customClaim": "someValue",
            "tier": "premium",
        }
        token = jwt.encode(payload, secret, algorithm="HS256")

        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = secret

            from app.core.nextauth import decode_nextauth_token
            result = decode_nextauth_token(token)

        # Should successfully decode and include extra claims
        assert result["sub"] == "123"
        assert result["email"] == "test@example.com"
        assert result["customClaim"] == "someValue"
        assert result["tier"] == "premium"


class TestGenerateTestToken:
    """Tests for test token generation utility."""

    def test_generate_test_token_creates_valid_jwt(self):
        """Test generate_test_token creates a valid JWT."""
        from app.core.nextauth import generate_test_token
        import jwt

        secret = "test-secret-key-at-least-32-chars-long"

        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = secret

            token = generate_test_token(user_id="789", email="test@example.com")

        # Decode and verify
        decoded = jwt.decode(token, secret, algorithms=["HS256"])
        assert decoded["sub"] == "789"
        assert decoded["email"] == "test@example.com"

    def test_generate_test_token_with_custom_expiry(self):
        """Test generate_test_token with custom expiry time."""
        from app.core.nextauth import generate_test_token
        import jwt

        secret = "test-secret-key-at-least-32-chars-long"

        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = secret

            # Generate token expiring in 5 minutes
            token = generate_test_token(
                user_id="789",
                email="test@example.com",
                expires_in_seconds=300
            )

        # Decode and verify expiry is roughly 5 minutes
        decoded = jwt.decode(token, secret, algorithms=["HS256"])
        exp_time = datetime.fromtimestamp(decoded["exp"], tz=timezone.utc)
        now = datetime.now(timezone.utc)

        # Allow 10 second tolerance
        assert 290 < (exp_time - now).total_seconds() < 310

    def test_generate_expired_test_token(self):
        """Test generate_test_token with negative expiry (expired token)."""
        from app.core.nextauth import generate_test_token
        import jwt

        secret = "test-secret-key-at-least-32-chars-long"

        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = secret

            # Generate expired token
            token = generate_test_token(
                user_id="789",
                email="test@example.com",
                expires_in_seconds=-3600  # Expired 1 hour ago
            )

        # Verify token is expired
        with pytest.raises(jwt.ExpiredSignatureError):
            jwt.decode(token, secret, algorithms=["HS256"])
