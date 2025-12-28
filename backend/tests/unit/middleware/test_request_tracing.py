"""
Unit tests for RequestTracingMiddleware.

Tests request ID generation, header handling, logging, and context management.
"""

import pytest
import uuid
from unittest.mock import AsyncMock, MagicMock, patch, call
from starlette.requests import Request
from starlette.responses import Response
from starlette.datastructures import Address

from app.middleware.request_tracing import RequestTracingMiddleware


class TestRequestTracingMiddlewareInit:
    """Tests for RequestTracingMiddleware initialization."""

    def test_init_stores_app(self):
        """Test that __init__ stores the ASGI app."""
        mock_app = AsyncMock()
        middleware = RequestTracingMiddleware(mock_app)

        # The app is stored via BaseHTTPMiddleware parent class
        assert middleware.app is mock_app

    def test_init_creates_logger(self):
        """Test that __init__ creates a structlog logger."""
        mock_app = AsyncMock()

        with patch("app.middleware.request_tracing.structlog.get_logger") as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger

            middleware = RequestTracingMiddleware(mock_app)

            mock_get_logger.assert_called_once_with("app.middleware.request_tracing")
            assert middleware.logger is mock_logger


class TestRequestIdGeneration:
    """Tests for request ID generation and handling."""

    @pytest.fixture
    def mock_app(self):
        """Create mock ASGI app."""

        async def app(scope, receive, send):
            pass

        return app

    @pytest.fixture
    def middleware(self, mock_app):
        """Create middleware instance."""
        with patch("app.middleware.request_tracing.structlog.get_logger") as mock_get_logger:
            mock_logger = MagicMock()
            mock_logger.info = MagicMock()
            mock_logger.exception = MagicMock()
            mock_get_logger.return_value = mock_logger
            return RequestTracingMiddleware(mock_app)

    def _create_request(
        self,
        method: str = "GET",
        path: str = "/test",
        request_id: str | None = None,
        client_host: str | None = "127.0.0.1",
    ) -> Request:
        """Helper to create mock request."""
        headers = []
        if request_id:
            headers.append((b"x-request-id", request_id.encode()))

        scope = {
            "type": "http",
            "method": method,
            "path": path,
            "headers": headers,
            "query_string": b"",
            "root_path": "",
            "scheme": "http",
            "server": ("localhost", 8000),
        }

        # Add client if specified
        if client_host:
            scope["client"] = (client_host, 12345)

        return Request(scope)

    @pytest.mark.asyncio
    async def test_generates_request_id_when_not_provided(self, middleware):
        """Test middleware generates UUID when X-Request-ID not in headers."""
        request = self._create_request()

        async def call_next(req):
            return Response(status_code=200)

        with patch("app.middleware.request_tracing.structlog.contextvars") as mock_ctx:
            with patch("app.middleware.request_tracing.uuid.uuid4") as mock_uuid:
                mock_uuid.return_value = uuid.UUID("12345678-1234-5678-1234-567812345678")

                response = await middleware.dispatch(request, call_next)

                # Verify UUID was generated
                mock_uuid.assert_called_once()
                # Verify context binding
                mock_ctx.bind_contextvars.assert_called_once_with(
                    request_id="12345678-1234-5678-1234-567812345678"
                )
                # Verify response header
                assert response.headers["X-Request-ID"] == "12345678-1234-5678-1234-567812345678"

    @pytest.mark.asyncio
    async def test_uses_existing_request_id(self, middleware):
        """Test middleware uses existing X-Request-ID from headers."""
        existing_id = "existing-request-id-123"
        request = self._create_request(request_id=existing_id)

        async def call_next(req):
            return Response(status_code=200)

        with patch("app.middleware.request_tracing.structlog.contextvars") as mock_ctx:
            with patch("app.middleware.request_tracing.uuid.uuid4") as mock_uuid:
                response = await middleware.dispatch(request, call_next)

                # Verify UUID was NOT generated
                mock_uuid.assert_not_called()
                # Verify context binding uses existing ID
                mock_ctx.bind_contextvars.assert_called_once_with(request_id=existing_id)
                # Verify response header
                assert response.headers["X-Request-ID"] == existing_id

    @pytest.mark.asyncio
    async def test_request_id_added_to_response(self, middleware):
        """Test request ID is added to response headers."""
        request = self._create_request()

        async def call_next(req):
            return Response(status_code=200)

        with patch("app.middleware.request_tracing.structlog.contextvars"):
            response = await middleware.dispatch(request, call_next)

            assert "X-Request-ID" in response.headers
            # Verify it's a valid UUID format
            uuid.UUID(response.headers["X-Request-ID"])


class TestLogging:
    """Tests for request logging functionality."""

    @pytest.fixture
    def mock_app(self):
        """Create mock ASGI app."""

        async def app(scope, receive, send):
            pass

        return app

    def _create_request(
        self,
        method: str = "GET",
        path: str = "/test",
        client_host: str | None = "127.0.0.1",
    ) -> Request:
        """Helper to create mock request."""
        scope = {
            "type": "http",
            "method": method,
            "path": path,
            "headers": [],
            "query_string": b"",
            "root_path": "",
            "scheme": "http",
            "server": ("localhost", 8000),
        }

        if client_host:
            scope["client"] = (client_host, 12345)

        return Request(scope)

    @pytest.mark.asyncio
    async def test_logs_request_started(self, mock_app):
        """Test middleware logs request_started event."""
        mock_logger = MagicMock()
        mock_logger.info = MagicMock()
        mock_logger.exception = MagicMock()

        with patch("app.middleware.request_tracing.structlog.get_logger", return_value=mock_logger):
            middleware = RequestTracingMiddleware(mock_app)

            request = self._create_request(method="POST", path="/api/users")

            async def call_next(req):
                return Response(status_code=201)

            with patch("app.middleware.request_tracing.structlog.contextvars"):
                await middleware.dispatch(request, call_next)

                # Verify request_started was logged
                started_call = mock_logger.info.call_args_list[0]
                assert started_call[0][0] == "request_started"
                assert started_call[1]["method"] == "POST"
                assert started_call[1]["path"] == "/api/users"
                assert started_call[1]["client"] == "127.0.0.1"

    @pytest.mark.asyncio
    async def test_logs_request_completed(self, mock_app):
        """Test middleware logs request_completed with duration."""
        mock_logger = MagicMock()
        mock_logger.info = MagicMock()
        mock_logger.exception = MagicMock()

        with patch("app.middleware.request_tracing.structlog.get_logger", return_value=mock_logger):
            middleware = RequestTracingMiddleware(mock_app)

            request = self._create_request(method="GET", path="/api/health")

            async def call_next(req):
                return Response(status_code=200)

            with patch("app.middleware.request_tracing.structlog.contextvars"):
                await middleware.dispatch(request, call_next)

                # Verify request_completed was logged
                completed_call = mock_logger.info.call_args_list[1]
                assert completed_call[0][0] == "request_completed"
                assert completed_call[1]["method"] == "GET"
                assert completed_call[1]["path"] == "/api/health"
                assert completed_call[1]["status_code"] == 200
                assert "duration_ms" in completed_call[1]
                assert isinstance(completed_call[1]["duration_ms"], (int, float))

    @pytest.mark.asyncio
    async def test_logs_request_failed_on_exception(self, mock_app):
        """Test middleware logs request_failed when exception occurs."""
        mock_logger = MagicMock()
        mock_logger.info = MagicMock()
        mock_logger.exception = MagicMock()

        with patch("app.middleware.request_tracing.structlog.get_logger", return_value=mock_logger):
            middleware = RequestTracingMiddleware(mock_app)

            request = self._create_request(method="POST", path="/api/error")

            async def call_next(req):
                raise ValueError("Test error")

            with patch("app.middleware.request_tracing.structlog.contextvars"):
                with pytest.raises(ValueError, match="Test error"):
                    await middleware.dispatch(request, call_next)

                # Verify request_failed was logged
                mock_logger.exception.assert_called_once()
                failed_call = mock_logger.exception.call_args
                assert failed_call[0][0] == "request_failed"
                assert failed_call[1]["method"] == "POST"
                assert failed_call[1]["path"] == "/api/error"
                assert failed_call[1]["error"] == "Test error"
                assert "duration_ms" in failed_call[1]

    @pytest.mark.asyncio
    async def test_logs_client_none_when_no_client(self, mock_app):
        """Test middleware handles missing client info."""
        mock_logger = MagicMock()
        mock_logger.info = MagicMock()

        with patch("app.middleware.request_tracing.structlog.get_logger", return_value=mock_logger):
            middleware = RequestTracingMiddleware(mock_app)

            request = self._create_request(client_host=None)

            async def call_next(req):
                return Response(status_code=200)

            with patch("app.middleware.request_tracing.structlog.contextvars"):
                await middleware.dispatch(request, call_next)

                started_call = mock_logger.info.call_args_list[0]
                assert started_call[1]["client"] is None


class TestContextManagement:
    """Tests for structlog context variable management."""

    @pytest.fixture
    def mock_app(self):
        """Create mock ASGI app."""

        async def app(scope, receive, send):
            pass

        return app

    def _create_request(self) -> Request:
        """Create simple mock request."""
        scope = {
            "type": "http",
            "method": "GET",
            "path": "/test",
            "headers": [],
            "query_string": b"",
            "root_path": "",
            "scheme": "http",
            "server": ("localhost", 8000),
            "client": ("127.0.0.1", 12345),
        }
        return Request(scope)

    @pytest.mark.asyncio
    async def test_clears_context_on_success(self, mock_app):
        """Test context variables are cleared after successful request."""
        with patch("app.middleware.request_tracing.structlog.get_logger") as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger
            middleware = RequestTracingMiddleware(mock_app)

            request = self._create_request()

            async def call_next(req):
                return Response(status_code=200)

            with patch("app.middleware.request_tracing.structlog.contextvars") as mock_ctx:
                await middleware.dispatch(request, call_next)

                # Verify clear_contextvars was called
                mock_ctx.clear_contextvars.assert_called_once()

    @pytest.mark.asyncio
    async def test_clears_context_on_failure(self, mock_app):
        """Test context variables are cleared even when exception occurs."""
        with patch("app.middleware.request_tracing.structlog.get_logger") as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger
            middleware = RequestTracingMiddleware(mock_app)

            request = self._create_request()

            async def call_next(req):
                raise RuntimeError("Boom!")

            with patch("app.middleware.request_tracing.structlog.contextvars") as mock_ctx:
                with pytest.raises(RuntimeError):
                    await middleware.dispatch(request, call_next)

                # Verify clear_contextvars was called despite exception
                mock_ctx.clear_contextvars.assert_called_once()

    @pytest.mark.asyncio
    async def test_binds_context_before_processing(self, mock_app):
        """Test context binding happens before request processing."""
        with patch("app.middleware.request_tracing.structlog.get_logger") as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger
            middleware = RequestTracingMiddleware(mock_app)

            request = self._create_request()

            context_bound_during_call = False

            async def call_next(req):
                nonlocal context_bound_during_call
                # Check if context was bound (by checking mock was called)
                context_bound_during_call = mock_ctx.bind_contextvars.called
                return Response(status_code=200)

            with patch("app.middleware.request_tracing.structlog.contextvars") as mock_ctx:
                await middleware.dispatch(request, call_next)

                assert context_bound_during_call is True


class TestDurationTracking:
    """Tests for request duration tracking."""

    @pytest.fixture
    def mock_app(self):
        """Create mock ASGI app."""

        async def app(scope, receive, send):
            pass

        return app

    def _create_request(self) -> Request:
        """Create simple mock request."""
        scope = {
            "type": "http",
            "method": "GET",
            "path": "/test",
            "headers": [],
            "query_string": b"",
            "root_path": "",
            "scheme": "http",
            "server": ("localhost", 8000),
            "client": ("127.0.0.1", 12345),
        }
        return Request(scope)

    @pytest.mark.asyncio
    async def test_duration_is_positive(self, mock_app):
        """Test duration is calculated as positive number."""
        mock_logger = MagicMock()
        mock_logger.info = MagicMock()

        with patch("app.middleware.request_tracing.structlog.get_logger", return_value=mock_logger):
            middleware = RequestTracingMiddleware(mock_app)

            request = self._create_request()

            async def call_next(req):
                return Response(status_code=200)

            with patch("app.middleware.request_tracing.structlog.contextvars"):
                await middleware.dispatch(request, call_next)

                completed_call = mock_logger.info.call_args_list[1]
                assert completed_call[1]["duration_ms"] >= 0

    @pytest.mark.asyncio
    async def test_duration_is_rounded(self, mock_app):
        """Test duration is rounded to 2 decimal places."""
        mock_logger = MagicMock()
        mock_logger.info = MagicMock()

        with patch("app.middleware.request_tracing.structlog.get_logger", return_value=mock_logger):
            middleware = RequestTracingMiddleware(mock_app)

            request = self._create_request()

            async def call_next(req):
                return Response(status_code=200)

            with patch("app.middleware.request_tracing.structlog.contextvars"):
                await middleware.dispatch(request, call_next)

                completed_call = mock_logger.info.call_args_list[1]
                duration = completed_call[1]["duration_ms"]
                # Check it's rounded (at most 2 decimal places)
                assert duration == round(duration, 2)


class TestExceptionHandling:
    """Tests for exception handling and re-raising."""

    @pytest.fixture
    def mock_app(self):
        """Create mock ASGI app."""

        async def app(scope, receive, send):
            pass

        return app

    def _create_request(self) -> Request:
        """Create simple mock request."""
        scope = {
            "type": "http",
            "method": "GET",
            "path": "/test",
            "headers": [],
            "query_string": b"",
            "root_path": "",
            "scheme": "http",
            "server": ("localhost", 8000),
            "client": ("127.0.0.1", 12345),
        }
        return Request(scope)

    @pytest.mark.asyncio
    async def test_reraises_exception(self, mock_app):
        """Test that exceptions are re-raised after logging."""
        with patch("app.middleware.request_tracing.structlog.get_logger") as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger
            middleware = RequestTracingMiddleware(mock_app)

            request = self._create_request()

            async def call_next(req):
                raise ValueError("Original error")

            with patch("app.middleware.request_tracing.structlog.contextvars"):
                with pytest.raises(ValueError, match="Original error"):
                    await middleware.dispatch(request, call_next)

    @pytest.mark.asyncio
    async def test_logs_exception_type(self, mock_app):
        """Test that exception type is logged."""
        mock_logger = MagicMock()
        mock_logger.info = MagicMock()
        mock_logger.exception = MagicMock()

        with patch("app.middleware.request_tracing.structlog.get_logger", return_value=mock_logger):
            middleware = RequestTracingMiddleware(mock_app)

            request = self._create_request()

            async def call_next(req):
                raise KeyError("missing_key")

            with patch("app.middleware.request_tracing.structlog.contextvars"):
                with pytest.raises(KeyError):
                    await middleware.dispatch(request, call_next)

                failed_call = mock_logger.exception.call_args
                assert "missing_key" in failed_call[1]["error"]


class TestDifferentHttpMethods:
    """Tests for various HTTP methods."""

    @pytest.fixture
    def mock_app(self):
        """Create mock ASGI app."""

        async def app(scope, receive, send):
            pass

        return app

    def _create_request(self, method: str, path: str = "/test") -> Request:
        """Create request with specified method."""
        scope = {
            "type": "http",
            "method": method,
            "path": path,
            "headers": [],
            "query_string": b"",
            "root_path": "",
            "scheme": "http",
            "server": ("localhost", 8000),
            "client": ("127.0.0.1", 12345),
        }
        return Request(scope)

    @pytest.mark.asyncio
    @pytest.mark.parametrize("method", ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"])
    async def test_handles_all_http_methods(self, mock_app, method):
        """Test middleware handles all HTTP methods."""
        mock_logger = MagicMock()
        mock_logger.info = MagicMock()

        with patch("app.middleware.request_tracing.structlog.get_logger", return_value=mock_logger):
            middleware = RequestTracingMiddleware(mock_app)

            request = self._create_request(method=method)

            async def call_next(req):
                return Response(status_code=200)

            with patch("app.middleware.request_tracing.structlog.contextvars"):
                response = await middleware.dispatch(request, call_next)

                assert response.status_code == 200
                assert "X-Request-ID" in response.headers

                # Verify method was logged
                started_call = mock_logger.info.call_args_list[0]
                assert started_call[1]["method"] == method
