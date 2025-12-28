"""
Unit tests for NextAuth.js-based get_current_user dependency.

Tests for the updated authentication dependency that reads JWT from cookies.
Part of F071: NextAuth Authentication Cleanup - Pure NextAuth.js implementation.

Usage:
    pytest backend/tests/unit/auth/test_dependencies_nextauth.py -v
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException


class TestGetCurrentUser:
    """Tests for NextAuth.js-based get_current_user dependency (F071 update)."""

    @pytest.mark.asyncio
    async def test_valid_session_cookie_returns_user(self):
        """Test that valid session cookie returns the authenticated user."""
        from app.models.user import User
        import jwt

        # Create mock user
        mock_user = MagicMock(spec=User)
        mock_user.id = 123
        mock_user.user_id = 123
        mock_user.email = "user@example.com"
        mock_user.is_active = True
        mock_user.is_verified = True

        # Create mock request with session cookie
        mock_request = MagicMock()
        secret = "test-secret-key-at-least-32-chars-long"
        payload = {
            "sub": "123",
            "email": "user@example.com",
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")
        mock_request.cookies.get.return_value = token
        # Ensure no Authorization header (Bearer token path not triggered)
        mock_request.headers.get.return_value = None

        # Create mock db session
        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user
        mock_db.execute = AsyncMock(return_value=mock_result)

        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = secret

            from app.api.dependencies import get_current_user

            user = await get_current_user(mock_request, mock_db)

        assert user.id == 123
        assert user.email == "user@example.com"

    @pytest.mark.asyncio
    async def test_missing_cookie_raises_401(self):
        """Test that missing session cookie raises HTTPException with 401."""
        mock_request = MagicMock()
        mock_request.cookies.get.return_value = None
        # Ensure no Authorization header
        mock_request.headers.get.return_value = None

        mock_db = AsyncMock()

        from app.api.dependencies import get_current_user

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(mock_request, mock_db)

        assert exc_info.value.status_code == 401
        assert "not authenticated" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_invalid_token_raises_401(self):
        """Test that invalid token in cookie raises HTTPException with 401."""
        mock_request = MagicMock()
        mock_request.cookies.get.return_value = "invalid-token"
        # Ensure no Authorization header
        mock_request.headers.get.return_value = None

        mock_db = AsyncMock()

        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = "test-secret-key-at-least-32-chars-long"

            from app.api.dependencies import get_current_user

            with pytest.raises(HTTPException) as exc_info:
                await get_current_user(mock_request, mock_db)

        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_expired_token_raises_401(self):
        """Test that expired token raises HTTPException with 401."""
        import jwt

        mock_request = MagicMock()
        secret = "test-secret-key-at-least-32-chars-long"
        payload = {
            "sub": "123",
            "iat": int((datetime.now(timezone.utc) - timedelta(hours=2)).timestamp()),
            "exp": int((datetime.now(timezone.utc) - timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")
        mock_request.cookies.get.return_value = token
        # Ensure no Authorization header
        mock_request.headers.get.return_value = None

        mock_db = AsyncMock()

        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = secret

            from app.api.dependencies import get_current_user

            with pytest.raises(HTTPException) as exc_info:
                await get_current_user(mock_request, mock_db)

        assert exc_info.value.status_code == 401
        assert "expired" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_user_not_found_raises_401(self):
        """Test that non-existent user raises HTTPException with 401."""
        import jwt

        mock_request = MagicMock()
        secret = "test-secret-key-at-least-32-chars-long"
        payload = {
            "sub": "99999",  # Non-existent user
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")
        mock_request.cookies.get.return_value = token
        # Ensure no Authorization header
        mock_request.headers.get.return_value = None

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None  # User not found
        mock_db.execute = AsyncMock(return_value=mock_result)

        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = secret

            from app.api.dependencies import get_current_user

            with pytest.raises(HTTPException) as exc_info:
                await get_current_user(mock_request, mock_db)

        assert exc_info.value.status_code == 401
        assert "not found" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_inactive_user_raises_403(self):
        """Test that inactive user raises HTTPException with 403."""
        from app.models.user import User
        import jwt

        # Create mock inactive user
        mock_user = MagicMock(spec=User)
        mock_user.id = 123
        mock_user.email = "user@example.com"
        mock_user.is_active = False  # Inactive
        mock_user.is_verified = True

        mock_request = MagicMock()
        secret = "test-secret-key-at-least-32-chars-long"
        payload = {
            "sub": "123",
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")
        mock_request.cookies.get.return_value = token
        # Ensure no Authorization header
        mock_request.headers.get.return_value = None

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user
        mock_db.execute = AsyncMock(return_value=mock_result)

        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = secret

            from app.api.dependencies import get_current_user

            with pytest.raises(HTTPException) as exc_info:
                await get_current_user(mock_request, mock_db)

        assert exc_info.value.status_code == 403
        assert (
            "inactive" in exc_info.value.detail.lower()
            or "disabled" in exc_info.value.detail.lower()
        )


class TestGetOptionalCurrentUser:
    """Tests for optional user dependency (returns None if not authenticated)."""

    @pytest.mark.asyncio
    async def test_returns_user_when_authenticated(self):
        """Test returns user when valid session cookie present."""
        from app.models.user import User
        import jwt

        mock_user = MagicMock(spec=User)
        mock_user.id = 123
        mock_user.is_active = True

        mock_request = MagicMock()
        secret = "test-secret-key-at-least-32-chars-long"
        payload = {
            "sub": "123",
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")
        mock_request.cookies.get.return_value = token
        # Ensure no Authorization header
        mock_request.headers.get.return_value = None

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user
        mock_db.execute = AsyncMock(return_value=mock_result)

        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = secret

            from app.api.dependencies import get_optional_current_user

            user = await get_optional_current_user(mock_request, mock_db)

        assert user is not None
        assert user.id == 123

    @pytest.mark.asyncio
    async def test_returns_none_when_no_cookie(self):
        """Test returns None when no session cookie present."""
        mock_request = MagicMock()
        mock_request.cookies.get.return_value = None
        # Ensure no Authorization header
        mock_request.headers.get.return_value = None

        mock_db = AsyncMock()

        from app.api.dependencies import get_optional_current_user

        user = await get_optional_current_user(mock_request, mock_db)

        assert user is None

    @pytest.mark.asyncio
    async def test_returns_none_when_invalid_token(self):
        """Test returns None when token is invalid (instead of raising)."""
        mock_request = MagicMock()
        mock_request.cookies.get.return_value = "invalid-token"
        # Ensure no Authorization header
        mock_request.headers.get.return_value = None

        mock_db = AsyncMock()

        with patch("app.core.nextauth.settings") as mock_settings:
            mock_settings.NEXTAUTH_SECRET = "test-secret-key-at-least-32-chars-long"

            from app.api.dependencies import get_optional_current_user

            user = await get_optional_current_user(mock_request, mock_db)

        assert user is None
