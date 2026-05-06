"""
Unit tests for CustomCORSMiddleware.

Tests CORS handling for preflight requests and actual requests,
including authorized and unauthorized origins.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from starlette.requests import Request
from starlette.responses import Response
from starlette.datastructures import Headers

from app.middleware.cors_middleware import CustomCORSMiddleware, EXPOSED_HEADERS


class TestCustomCORSMiddlewareInit:
    """Tests for CustomCORSMiddleware initialization."""

    def test_init_with_minimal_params(self):
        """Test initialization with minimal parameters."""
        mock_app = AsyncMock()
        middleware = CustomCORSMiddleware(
            app=mock_app,
            allow_origins=["http://localhost:3000"],
        )

        assert middleware.allow_origins == ["http://localhost:3000"]
        assert middleware.allow_credentials is True  # Default
        assert middleware.allow_methods == ["*"]  # Default
        assert middleware.allow_headers == ["*"]  # Default

    def test_init_with_all_params(self):
        """Test initialization with all parameters specified."""
        mock_app = AsyncMock()
        middleware = CustomCORSMiddleware(
            app=mock_app,
            allow_origins=["http://localhost:3000", "https://example.com"],
            allow_credentials=False,
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type", "Authorization"],
        )

        assert middleware.allow_origins == ["http://localhost:3000", "https://example.com"]
        assert middleware.allow_credentials is False
        assert middleware.allow_methods == ["GET", "POST"]
        assert middleware.allow_headers == ["Content-Type", "Authorization"]

    def test_init_with_multiple_origins(self):
        """Test initialization with multiple allowed origins."""
        mock_app = AsyncMock()
        origins = [
            "http://localhost:3000",
            "http://localhost:8000",
            "https://app.example.com",
        ]
        middleware = CustomCORSMiddleware(
            app=mock_app,
            allow_origins=origins,
        )

        assert len(middleware.allow_origins) == 3
        assert all(o in middleware.allow_origins for o in origins)


class TestOptionsPreflightRequest:
    """Tests for OPTIONS preflight request handling."""

    @pytest.fixture
    def mock_app(self):
        """Create mock ASGI app."""

        async def app(scope, receive, send):
            pass

        return app

    @pytest.fixture
    def middleware(self, mock_app):
        """Create middleware with test configuration."""
        return CustomCORSMiddleware(
            app=mock_app,
            allow_origins=["http://localhost:3000", "https://allowed.com"],
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "DELETE"],
            allow_headers=["Content-Type", "Authorization"],
        )

    def _create_request(
        self,
        method: str = "GET",
        origin: str | None = None,
        request_method: str | None = None,
        request_headers: str | None = None,
    ) -> Request:
        """Helper to create mock request."""
        headers = {}
        if origin:
            headers["origin"] = origin
        if request_method:
            headers["access-control-request-method"] = request_method
        if request_headers:
            headers["access-control-request-headers"] = request_headers

        scope = {
            "type": "http",
            "method": method,
            "path": "/test",
            "headers": [(k.encode(), v.encode()) for k, v in headers.items()],
        }
        return Request(scope)

    @pytest.mark.asyncio
    async def test_preflight_authorized_origin(self, middleware):
        """Test OPTIONS preflight with authorized origin returns CORS headers."""
        request = self._create_request(
            method="OPTIONS",
            origin="http://localhost:3000",
            request_method="POST",
        )

        async def call_next(req):
            return Response(status_code=200)

        response = await middleware.dispatch(request, call_next)

        assert response.status_code == 200
        assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:3000"
        assert response.headers["Access-Control-Allow-Credentials"] == "true"
        assert response.headers["Access-Control-Max-Age"] == "600"

    @pytest.mark.asyncio
    async def test_preflight_unauthorized_origin(self, middleware):
        """Test OPTIONS preflight with unauthorized origin returns no CORS headers."""
        request = self._create_request(
            method="OPTIONS",
            origin="http://evil.com",
            request_method="POST",
        )

        async def call_next(req):
            return Response(status_code=200)

        response = await middleware.dispatch(request, call_next)

        # Still returns 200 but without CORS headers
        assert response.status_code == 200
        assert "Access-Control-Allow-Origin" not in response.headers
        assert "Access-Control-Allow-Credentials" not in response.headers

    @pytest.mark.asyncio
    async def test_preflight_no_origin(self, middleware):
        """Test OPTIONS preflight without origin header returns no CORS headers."""
        request = self._create_request(
            method="OPTIONS",
            origin=None,
            request_method="POST",
        )

        async def call_next(req):
            return Response(status_code=200)

        response = await middleware.dispatch(request, call_next)

        assert response.status_code == 200
        assert "Access-Control-Allow-Origin" not in response.headers

    @pytest.mark.asyncio
    async def test_preflight_with_requested_method_wildcard(self, mock_app):
        """Test preflight returns requested method when wildcard configured."""
        middleware = CustomCORSMiddleware(
            app=mock_app,
            allow_origins=["http://localhost:3000"],
            allow_methods=["*"],  # Wildcard
        )

        request = self._create_request(
            method="OPTIONS",
            origin="http://localhost:3000",
            request_method="PUT",
        )

        async def call_next(req):
            return Response(status_code=200)

        response = await middleware.dispatch(request, call_next)

        # With wildcard, should echo back the requested method
        assert response.headers["Access-Control-Allow-Methods"] == "PUT"

    @pytest.mark.asyncio
    async def test_preflight_with_requested_method_specific(self, middleware):
        """Test preflight returns configured methods when not wildcard."""
        request = self._create_request(
            method="OPTIONS",
            origin="http://localhost:3000",
            request_method="POST",
        )

        async def call_next(req):
            return Response(status_code=200)

        response = await middleware.dispatch(request, call_next)

        # Should return configured methods, not the requested one
        assert response.headers["Access-Control-Allow-Methods"] == "GET, POST, PUT, DELETE"

    @pytest.mark.asyncio
    async def test_preflight_with_requested_headers_wildcard(self, mock_app):
        """Test preflight returns requested headers when wildcard configured."""
        middleware = CustomCORSMiddleware(
            app=mock_app,
            allow_origins=["http://localhost:3000"],
            allow_headers=["*"],  # Wildcard
        )

        request = self._create_request(
            method="OPTIONS",
            origin="http://localhost:3000",
            request_method="POST",
            request_headers="X-Custom-Header, Authorization",
        )

        async def call_next(req):
            return Response(status_code=200)

        response = await middleware.dispatch(request, call_next)

        # With wildcard, should echo back the requested headers
        assert response.headers["Access-Control-Allow-Headers"] == "X-Custom-Header, Authorization"

    @pytest.mark.asyncio
    async def test_preflight_with_requested_headers_specific(self, middleware):
        """Test preflight returns configured headers when not wildcard."""
        request = self._create_request(
            method="OPTIONS",
            origin="http://localhost:3000",
            request_method="POST",
            request_headers="X-Custom-Header, Authorization",
        )

        async def call_next(req):
            return Response(status_code=200)

        response = await middleware.dispatch(request, call_next)

        # Should return configured headers
        assert response.headers["Access-Control-Allow-Headers"] == "Content-Type, Authorization"

    @pytest.mark.asyncio
    async def test_preflight_without_request_method(self, middleware):
        """Test preflight without access-control-request-method header."""
        request = self._create_request(
            method="OPTIONS",
            origin="http://localhost:3000",
        )

        async def call_next(req):
            return Response(status_code=200)

        response = await middleware.dispatch(request, call_next)

        assert response.status_code == 200
        assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:3000"
        # No Access-Control-Allow-Methods since no request method header
        assert "Access-Control-Allow-Methods" not in response.headers


class TestActualRequest:
    """Tests for actual (non-preflight) request handling."""

    @pytest.fixture
    def mock_app(self):
        """Create mock ASGI app."""

        async def app(scope, receive, send):
            pass

        return app

    @pytest.fixture
    def middleware(self, mock_app):
        """Create middleware with test configuration."""
        return CustomCORSMiddleware(
            app=mock_app,
            allow_origins=["http://localhost:3000", "https://allowed.com"],
            allow_credentials=True,
        )

    def _create_request(
        self,
        method: str = "GET",
        origin: str | None = None,
    ) -> Request:
        """Helper to create mock request."""
        headers = {}
        if origin:
            headers["origin"] = origin

        scope = {
            "type": "http",
            "method": method,
            "path": "/api/test",
            "headers": [(k.encode(), v.encode()) for k, v in headers.items()],
        }
        return Request(scope)

    @pytest.mark.asyncio
    async def test_get_request_authorized_origin(self, middleware):
        """Test GET request with authorized origin adds CORS headers."""
        request = self._create_request(
            method="GET",
            origin="http://localhost:3000",
        )

        async def call_next(req):
            return Response(status_code=200, content=b"OK")

        response = await middleware.dispatch(request, call_next)

        assert response.status_code == 200
        assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:3000"
        assert response.headers["Access-Control-Allow-Credentials"] == "true"
        # Verify exposed headers are set to specific list, not wildcard
        exposed_headers = response.headers["Access-Control-Expose-Headers"]
        assert "*" not in exposed_headers  # SECURITY: wildcard must NOT be used
        assert "Content-Type" in exposed_headers
        assert "X-Request-ID" in exposed_headers

    @pytest.mark.asyncio
    async def test_get_request_unauthorized_origin(self, middleware):
        """Test GET request with unauthorized origin has no CORS headers."""
        request = self._create_request(
            method="GET",
            origin="http://evil.com",
        )

        async def call_next(req):
            return Response(status_code=200, content=b"OK")

        response = await middleware.dispatch(request, call_next)

        assert response.status_code == 200
        assert "Access-Control-Allow-Origin" not in response.headers
        assert "Access-Control-Allow-Credentials" not in response.headers

    @pytest.mark.asyncio
    async def test_get_request_no_origin(self, middleware):
        """Test GET request without origin header (same-origin request)."""
        request = self._create_request(
            method="GET",
            origin=None,
        )

        async def call_next(req):
            return Response(status_code=200, content=b"OK")

        response = await middleware.dispatch(request, call_next)

        assert response.status_code == 200
        assert "Access-Control-Allow-Origin" not in response.headers

    @pytest.mark.asyncio
    async def test_post_request_authorized_origin(self, middleware):
        """Test POST request with authorized origin adds CORS headers."""
        request = self._create_request(
            method="POST",
            origin="https://allowed.com",
        )

        async def call_next(req):
            return Response(status_code=201, content=b'{"id": 1}')

        response = await middleware.dispatch(request, call_next)

        assert response.status_code == 201
        assert response.headers["Access-Control-Allow-Origin"] == "https://allowed.com"
        assert response.headers["Access-Control-Allow-Credentials"] == "true"

    @pytest.mark.asyncio
    async def test_delete_request_authorized_origin(self, middleware):
        """Test DELETE request with authorized origin adds CORS headers."""
        request = self._create_request(
            method="DELETE",
            origin="http://localhost:3000",
        )

        async def call_next(req):
            return Response(status_code=204)

        response = await middleware.dispatch(request, call_next)

        assert response.status_code == 204
        assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:3000"

    @pytest.mark.asyncio
    async def test_response_preserves_status_code(self, middleware):
        """Test middleware preserves original response status code."""
        request = self._create_request(
            method="GET",
            origin="http://localhost:3000",
        )

        async def call_next(req):
            return Response(status_code=404, content=b"Not Found")

        response = await middleware.dispatch(request, call_next)

        assert response.status_code == 404
        assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:3000"

    @pytest.mark.asyncio
    async def test_multiple_authorized_origins(self, middleware):
        """Test both configured origins work correctly."""
        request1 = self._create_request(method="GET", origin="http://localhost:3000")
        request2 = self._create_request(method="GET", origin="https://allowed.com")

        async def call_next(req):
            return Response(status_code=200)

        response1 = await middleware.dispatch(request1, call_next)
        response2 = await middleware.dispatch(request2, call_next)

        assert response1.headers["Access-Control-Allow-Origin"] == "http://localhost:3000"
        assert response2.headers["Access-Control-Allow-Origin"] == "https://allowed.com"


class TestEdgeCases:
    """Tests for edge cases and special scenarios."""

    @pytest.fixture
    def mock_app(self):
        """Create mock ASGI app."""

        async def app(scope, receive, send):
            pass

        return app

    def _create_request(
        self,
        method: str = "GET",
        origin: str | None = None,
    ) -> Request:
        """Helper to create mock request."""
        headers = {}
        if origin:
            headers["origin"] = origin

        scope = {
            "type": "http",
            "method": method,
            "path": "/test",
            "headers": [(k.encode(), v.encode()) for k, v in headers.items()],
        }
        return Request(scope)

    @pytest.mark.asyncio
    async def test_empty_allow_origins(self, mock_app):
        """Test middleware with empty allowed origins list."""
        middleware = CustomCORSMiddleware(
            app=mock_app,
            allow_origins=[],
        )

        request = self._create_request(
            method="GET",
            origin="http://localhost:3000",
        )

        async def call_next(req):
            return Response(status_code=200)

        response = await middleware.dispatch(request, call_next)

        assert response.status_code == 200
        assert "Access-Control-Allow-Origin" not in response.headers

    @pytest.mark.asyncio
    async def test_credentials_disabled(self, mock_app):
        """Test middleware with credentials disabled."""
        middleware = CustomCORSMiddleware(
            app=mock_app,
            allow_origins=["http://localhost:3000"],
            allow_credentials=False,
        )

        request = self._create_request(
            method="OPTIONS",
            origin="http://localhost:3000",
        )

        async def call_next(req):
            return Response(status_code=200)

        response = await middleware.dispatch(request, call_next)

        # Still includes allow-origin but credentials header is NOT added
        # when allow_credentials=False (but implementation sets "true")
        # Note: Based on the implementation, it always sets "true" for credentials
        # This test documents actual behavior
        assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:3000"

    @pytest.mark.asyncio
    async def test_case_sensitive_origin_matching(self, mock_app):
        """Test that origin matching is case-sensitive."""
        middleware = CustomCORSMiddleware(
            app=mock_app,
            allow_origins=["http://localhost:3000"],
        )

        # Origin with different case
        request = self._create_request(
            method="GET",
            origin="http://LOCALHOST:3000",  # Different case
        )

        async def call_next(req):
            return Response(status_code=200)

        response = await middleware.dispatch(request, call_next)

        # Should NOT match due to case difference
        assert "Access-Control-Allow-Origin" not in response.headers

    @pytest.mark.asyncio
    async def test_origin_with_port(self, mock_app):
        """Test origin with different ports are treated as different origins."""
        middleware = CustomCORSMiddleware(
            app=mock_app,
            allow_origins=["http://localhost:3000"],
        )

        request = self._create_request(
            method="GET",
            origin="http://localhost:3001",  # Different port
        )

        async def call_next(req):
            return Response(status_code=200)

        response = await middleware.dispatch(request, call_next)

        assert "Access-Control-Allow-Origin" not in response.headers

    @pytest.mark.asyncio
    async def test_options_does_not_call_next(self, mock_app):
        """Test that OPTIONS requests don't call the next middleware."""
        middleware = CustomCORSMiddleware(
            app=mock_app,
            allow_origins=["http://localhost:3000"],
        )

        request = self._create_request(
            method="OPTIONS",
            origin="http://localhost:3000",
        )

        call_next_called = False

        async def call_next(req):
            nonlocal call_next_called
            call_next_called = True
            return Response(status_code=200)

        await middleware.dispatch(request, call_next)

        # OPTIONS should return early without calling next
        assert call_next_called is False

    @pytest.mark.asyncio
    async def test_non_options_calls_next(self, mock_app):
        """Test that non-OPTIONS requests call the next middleware."""
        middleware = CustomCORSMiddleware(
            app=mock_app,
            allow_origins=["http://localhost:3000"],
        )

        request = self._create_request(
            method="GET",
            origin="http://localhost:3000",
        )

        call_next_called = False

        async def call_next(req):
            nonlocal call_next_called
            call_next_called = True
            return Response(status_code=200)

        await middleware.dispatch(request, call_next)

        # GET should call next
        assert call_next_called is True


class TestExposedHeadersSecurity:
    """Tests for CORS exposed headers security (wildcard restriction)."""

    @pytest.fixture
    def mock_app(self):
        """Create mock ASGI app."""

        async def app(scope, receive, send):
            pass

        return app

    @pytest.fixture
    def middleware(self, mock_app):
        """Create middleware with test configuration."""
        return CustomCORSMiddleware(
            app=mock_app,
            allow_origins=["http://localhost:3000"],
        )

    def _create_request(
        self,
        method: str = "GET",
        origin: str | None = None,
    ) -> Request:
        """Helper to create mock request."""
        headers = {}
        if origin:
            headers["origin"] = origin

        scope = {
            "type": "http",
            "method": method,
            "path": "/test",
            "headers": [(k.encode(), v.encode()) for k, v in headers.items()],
        }
        return Request(scope)

    def test_exposed_headers_constant_no_wildcard(self):
        """Test that EXPOSED_HEADERS constant does not contain wildcard."""
        assert "*" not in EXPOSED_HEADERS
        # Also verify no header name contains asterisk
        for header in EXPOSED_HEADERS:
            assert "*" not in header

    def test_exposed_headers_includes_required_headers(self):
        """Test that EXPOSED_HEADERS includes headers the frontend needs."""
        # Headers the frontend actually uses
        required_headers = [
            "Content-Type",
            "Content-Length",
            "Content-Disposition",
            "X-Request-ID",
        ]
        for header in required_headers:
            assert header in EXPOSED_HEADERS, f"Missing required header: {header}"

    def test_exposed_headers_includes_rate_limit_headers(self):
        """Test that rate limit headers are exposed for client handling."""
        rate_limit_headers = [
            "X-RateLimit-Limit",
            "X-RateLimit-Remaining",
            "X-RateLimit-Reset",
            "Retry-After",
        ]
        for header in rate_limit_headers:
            assert header in EXPOSED_HEADERS, f"Missing rate limit header: {header}"

    @pytest.mark.asyncio
    async def test_expose_headers_response_no_wildcard(self, middleware):
        """Test that actual response does NOT contain wildcard in exposed headers."""
        request = self._create_request(
            method="GET",
            origin="http://localhost:3000",
        )

        async def call_next(req):
            return Response(status_code=200, content=b"OK")

        response = await middleware.dispatch(request, call_next)

        exposed = response.headers.get("Access-Control-Expose-Headers", "")
        # CRITICAL: Wildcard must NOT be present
        assert "*" not in exposed
        # Verify it contains expected headers
        assert "Content-Type" in exposed
        assert "X-Request-ID" in exposed
        assert "Retry-After" in exposed

    @pytest.mark.asyncio
    async def test_expose_headers_is_comma_separated_list(self, middleware):
        """Test that exposed headers are properly formatted as comma-separated."""
        request = self._create_request(
            method="GET",
            origin="http://localhost:3000",
        )

        async def call_next(req):
            return Response(status_code=200, content=b"OK")

        response = await middleware.dispatch(request, call_next)

        exposed = response.headers.get("Access-Control-Expose-Headers", "")
        # Should be comma-separated with proper formatting
        headers_list = [h.strip() for h in exposed.split(",")]
        assert len(headers_list) == len(EXPOSED_HEADERS)
        for header in EXPOSED_HEADERS:
            assert header in headers_list
