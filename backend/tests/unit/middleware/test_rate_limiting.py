"""
Unit tests for API rate limiting middleware.

Tests the rate limiting implementation per SECURITY_AUDIT_REPORT.md Section 2.3.
"""

from unittest.mock import MagicMock, patch

import pytest
from fastapi import Request
from slowapi.errors import RateLimitExceeded
from starlette.datastructures import Headers

from app.middleware.rate_limiting import (
    get_identifier,
    get_ip_identifier,
    get_real_ip,
    rate_limit_exceeded_handler,
)


def create_rate_limit_exception(detail: str = "100 per minute") -> RateLimitExceeded:
    """Create a RateLimitExceeded exception for testing."""
    # Create a mock Limit object that RateLimitExceeded expects
    mock_limit = MagicMock()
    mock_limit.error_message = None
    exc = RateLimitExceeded(mock_limit)
    exc.detail = detail
    return exc


class TestGetRealIp:
    """Tests for get_real_ip function."""

    def test_x_forwarded_for_single_ip(self) -> None:
        """Should extract IP from X-Forwarded-For header with single IP."""
        request = MagicMock(spec=Request)
        request.headers = Headers({"x-forwarded-for": "192.168.1.100"})
        request.client = MagicMock()
        request.client.host = "127.0.0.1"

        result = get_real_ip(request)

        assert result == "192.168.1.100"

    def test_x_forwarded_for_multiple_ips(self) -> None:
        """Should extract first IP from X-Forwarded-For header with multiple IPs."""
        request = MagicMock(spec=Request)
        request.headers = Headers({"x-forwarded-for": "192.168.1.100, 10.0.0.1, 172.16.0.1"})
        request.client = MagicMock()
        request.client.host = "127.0.0.1"

        result = get_real_ip(request)

        assert result == "192.168.1.100"

    def test_x_forwarded_for_with_whitespace(self) -> None:
        """Should trim whitespace from X-Forwarded-For IPs."""
        request = MagicMock(spec=Request)
        request.headers = Headers({"x-forwarded-for": "  192.168.1.100  , 10.0.0.1"})
        request.client = MagicMock()
        request.client.host = "127.0.0.1"

        result = get_real_ip(request)

        assert result == "192.168.1.100"

    def test_x_real_ip_header(self) -> None:
        """Should extract IP from X-Real-IP header when X-Forwarded-For is absent."""
        request = MagicMock(spec=Request)
        request.headers = Headers({"x-real-ip": "192.168.1.200"})
        request.client = MagicMock()
        request.client.host = "127.0.0.1"

        result = get_real_ip(request)

        assert result == "192.168.1.200"

    def test_x_real_ip_with_whitespace(self) -> None:
        """Should trim whitespace from X-Real-IP."""
        request = MagicMock(spec=Request)
        request.headers = Headers({"x-real-ip": "  192.168.1.200  "})
        request.client = MagicMock()
        request.client.host = "127.0.0.1"

        result = get_real_ip(request)

        assert result == "192.168.1.200"

    def test_fallback_to_client_host(self) -> None:
        """Should fallback to client.host when proxy headers are absent."""
        request = MagicMock(spec=Request)
        request.headers = Headers({})
        request.client = MagicMock()
        request.client.host = "127.0.0.1"

        result = get_real_ip(request)

        assert result == "127.0.0.1"

    def test_x_forwarded_for_takes_precedence_over_x_real_ip(self) -> None:
        """Should prefer X-Forwarded-For over X-Real-IP."""
        request = MagicMock(spec=Request)
        request.headers = Headers(
            {
                "x-forwarded-for": "192.168.1.100",
                "x-real-ip": "192.168.1.200",
            }
        )
        request.client = MagicMock()
        request.client.host = "127.0.0.1"

        result = get_real_ip(request)

        assert result == "192.168.1.100"


class TestGetIdentifier:
    """Tests for get_identifier function."""

    def test_authenticated_user_returns_user_id(self) -> None:
        """Should return user:{id} for authenticated users."""
        request = MagicMock(spec=Request)
        request.headers = Headers({})
        request.client = MagicMock()
        request.client.host = "127.0.0.1"

        # Mock authenticated user in request state
        mock_user = MagicMock()
        mock_user.id = 42
        request.state = MagicMock()
        request.state.user = mock_user

        result = get_identifier(request)

        assert result == "user:42"

    def test_unauthenticated_returns_ip(self) -> None:
        """Should return IP address for unauthenticated requests."""
        request = MagicMock(spec=Request)
        request.headers = Headers({"x-forwarded-for": "192.168.1.100"})
        request.client = MagicMock()
        request.client.host = "127.0.0.1"

        # No user in state
        request.state = MagicMock()
        delattr(request.state, "user")  # Remove user attribute

        result = get_identifier(request)

        assert result == "192.168.1.100"

    def test_user_without_id_returns_ip(self) -> None:
        """Should return IP when user object lacks id attribute."""
        request = MagicMock(spec=Request)
        request.headers = Headers({})
        request.client = MagicMock()
        request.client.host = "10.0.0.5"

        # User object without id
        mock_user = MagicMock(spec=[])  # No attributes
        request.state = MagicMock()
        request.state.user = mock_user

        result = get_identifier(request)

        assert result == "10.0.0.5"


class TestGetIpIdentifier:
    """Tests for get_ip_identifier function."""

    def test_always_returns_ip(self) -> None:
        """Should always return IP regardless of authentication."""
        request = MagicMock(spec=Request)
        request.headers = Headers({"x-forwarded-for": "192.168.1.100"})
        request.client = MagicMock()
        request.client.host = "127.0.0.1"

        # Even with authenticated user
        mock_user = MagicMock()
        mock_user.id = 42
        request.state = MagicMock()
        request.state.user = mock_user

        result = get_ip_identifier(request)

        # Should still return IP, not user ID
        assert result == "192.168.1.100"


class TestRateLimitExceededHandler:
    """Tests for rate_limit_exceeded_handler function."""

    @pytest.mark.asyncio
    async def test_returns_429_status(self) -> None:
        """Should return HTTP 429 status code."""
        request = MagicMock(spec=Request)
        request.url = MagicMock()
        request.url.path = "/api/v1/test"
        request.method = "GET"
        request.headers = Headers({})
        request.client = MagicMock()
        request.client.host = "127.0.0.1"
        request.state = MagicMock()
        delattr(request.state, "user")

        exc = create_rate_limit_exception("100 per minute")

        with patch("app.middleware.rate_limiting.logger"):
            response = await rate_limit_exceeded_handler(request, exc)

        assert response.status_code == 429

    @pytest.mark.asyncio
    async def test_includes_retry_after_header(self) -> None:
        """Should include Retry-After header in response."""
        request = MagicMock(spec=Request)
        request.url = MagicMock()
        request.url.path = "/api/v1/test"
        request.method = "POST"
        request.headers = Headers({})
        request.client = MagicMock()
        request.client.host = "127.0.0.1"
        request.state = MagicMock()
        delattr(request.state, "user")

        exc = create_rate_limit_exception("100 per minute")

        with patch("app.middleware.rate_limiting.logger"):
            response = await rate_limit_exceeded_handler(request, exc)

        assert "Retry-After" in response.headers
        assert response.headers["Retry-After"] == "60"

    @pytest.mark.asyncio
    async def test_returns_json_body(self) -> None:
        """Should return JSON body with detail message."""
        import json

        request = MagicMock(spec=Request)
        request.url = MagicMock()
        request.url.path = "/api/v1/test"
        request.method = "GET"
        request.headers = Headers({})
        request.client = MagicMock()
        request.client.host = "127.0.0.1"
        request.state = MagicMock()
        delattr(request.state, "user")

        exc = create_rate_limit_exception("100 per minute")

        with patch("app.middleware.rate_limiting.logger"):
            response = await rate_limit_exceeded_handler(request, exc)

        body = json.loads(response.body)
        assert "detail" in body
        assert "Rate limit exceeded" in body["detail"]
        assert "retry_after" in body
        assert body["retry_after"] == 60

    @pytest.mark.asyncio
    async def test_logs_rate_limit_event(self) -> None:
        """Should log rate limit exceeded event."""
        request = MagicMock(spec=Request)
        request.url = MagicMock()
        request.url.path = "/api/v1/auth/login"
        request.method = "POST"
        request.headers = Headers({"x-forwarded-for": "203.0.113.50"})
        request.client = MagicMock()
        request.client.host = "127.0.0.1"
        request.state = MagicMock()
        delattr(request.state, "user")

        exc = create_rate_limit_exception("10 per minute")

        with patch("app.middleware.rate_limiting.logger") as mock_logger:
            await rate_limit_exceeded_handler(request, exc)

            mock_logger.warning.assert_called_once()
            call_args = mock_logger.warning.call_args
            assert call_args[0][0] == "rate_limit_exceeded"
            assert call_args[1]["path"] == "/api/v1/auth/login"
            assert call_args[1]["method"] == "POST"
            assert call_args[1]["client_ip"] == "203.0.113.50"

    @pytest.mark.asyncio
    async def test_retry_after_for_per_hour_limit(self) -> None:
        """Should set retry_after to 3600 for hourly limits."""
        request = MagicMock(spec=Request)
        request.url = MagicMock()
        request.url.path = "/api/v1/test"
        request.method = "GET"
        request.headers = Headers({})
        request.client = MagicMock()
        request.client.host = "127.0.0.1"
        request.state = MagicMock()
        delattr(request.state, "user")

        exc = create_rate_limit_exception("5 per hour")

        with patch("app.middleware.rate_limiting.logger"):
            response = await rate_limit_exceeded_handler(request, exc)

        assert response.headers["Retry-After"] == "3600"

    @pytest.mark.asyncio
    async def test_retry_after_for_per_second_limit(self) -> None:
        """Should set retry_after to 1 for per-second limits."""
        request = MagicMock(spec=Request)
        request.url = MagicMock()
        request.url.path = "/api/v1/test"
        request.method = "GET"
        request.headers = Headers({})
        request.client = MagicMock()
        request.client.host = "127.0.0.1"
        request.state = MagicMock()
        delattr(request.state, "user")

        exc = create_rate_limit_exception("10 per second")

        with patch("app.middleware.rate_limiting.logger"):
            response = await rate_limit_exceeded_handler(request, exc)

        assert response.headers["Retry-After"] == "1"


class TestRateLimitConfiguration:
    """Tests for rate limit configuration."""

    def test_limiter_is_configured(self) -> None:
        """Should have limiter instance configured."""
        from app.middleware.rate_limiting import limiter

        assert limiter is not None

    def test_auth_limit_decorator_exists(self) -> None:
        """Should have auth_limit decorator available."""
        from app.middleware.rate_limiting import auth_limit

        assert auth_limit is not None

    def test_sensitive_limit_decorator_exists(self) -> None:
        """Should have sensitive_limit decorator available."""
        from app.middleware.rate_limiting import sensitive_limit

        assert sensitive_limit is not None

    def test_public_limit_decorator_exists(self) -> None:
        """Should have public_limit decorator available."""
        from app.middleware.rate_limiting import public_limit

        assert public_limit is not None


class TestConfigSettings:
    """Tests for rate limit config settings."""

    def test_rate_limit_enabled_default(self) -> None:
        """Should have rate limiting enabled by default."""
        import os
        from unittest.mock import patch
        from app.core.config import Settings

        # Test default value with fresh Settings instance (avoiding conftest override)
        with patch.dict(
            os.environ, {"DATABASE_URL": "postgresql://test:test@localhost/test"}, clear=True
        ):
            fresh_settings = Settings(_env_file=None)
            assert fresh_settings.RATE_LIMIT_ENABLED is True

    def test_rate_limit_default_value(self) -> None:
        """Should have default rate limit of 100/minute."""
        from app.core.config import settings

        assert settings.RATE_LIMIT_DEFAULT == "100/minute"

    def test_rate_limit_auth_value(self) -> None:
        """Should have auth rate limit of 10/minute."""
        from app.core.config import settings

        assert settings.RATE_LIMIT_AUTH == "10/minute"

    def test_rate_limit_sensitive_value(self) -> None:
        """Should have sensitive rate limit of 20/minute."""
        from app.core.config import settings

        assert settings.RATE_LIMIT_SENSITIVE == "20/minute"

    def test_rate_limit_public_value(self) -> None:
        """Should have public rate limit of 60/minute."""
        from app.core.config import settings

        assert settings.RATE_LIMIT_PUBLIC == "60/minute"

    def test_rate_limit_storage_default(self) -> None:
        """Should use memory storage by default."""
        from app.core.config import settings

        assert settings.RATE_LIMIT_STORAGE == "memory://"
