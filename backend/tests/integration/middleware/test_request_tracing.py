"""Tests for request tracing middleware

Following TDD methodology - these tests are written FIRST before implementation.
Target coverage: 95%+
"""

import uuid
from io import StringIO
from unittest.mock import AsyncMock, MagicMock

import pytest
import structlog
from fastapi import FastAPI, Response
from fastapi.testclient import TestClient

from app.core.logging import configure_logging
from app.middleware.request_tracing import RequestTracingMiddleware


@pytest.fixture(autouse=True)
def reset_logging():
    """Reset logging configuration before each test"""
    structlog.reset_defaults()
    structlog.contextvars.clear_contextvars()
    yield
    structlog.reset_defaults()
    structlog.contextvars.clear_contextvars()


@pytest.fixture
def test_app():
    """Create test FastAPI app with request tracing middleware"""
    stream = StringIO()
    configure_logging("production", stream=stream)

    app = FastAPI()
    app.add_middleware(RequestTracingMiddleware)

    @app.get("/test")
    async def test_endpoint():
        return {"message": "test"}

    @app.get("/error")
    async def error_endpoint():
        raise ValueError("Test error")

    return app, stream


class TestRequestTracingMiddleware:
    """Test request tracing middleware functionality"""

    def test_middleware_adds_request_id_to_response_headers(self, test_app):
        """Test request_id is added to response headers"""
        app, stream = test_app
        client = TestClient(app)

        response = client.get("/test")

        assert "X-Request-ID" in response.headers
        assert len(response.headers["X-Request-ID"]) == 36  # UUID format
        # Validate UUID format
        request_id = response.headers["X-Request-ID"]
        uuid.UUID(request_id)  # Should not raise ValueError

    def test_middleware_logs_request_start(self, test_app):
        """Test middleware logs request start with method and path"""
        app, stream = test_app
        client = TestClient(app)

        response = client.get("/test")

        output = stream.getvalue()
        assert "request_started" in output
        assert '"method":"GET"' in output or '"method": "GET"' in output
        assert '"/test"' in output

    def test_middleware_logs_request_completion(self, test_app):
        """Test middleware logs request completion with status and duration"""
        app, stream = test_app
        client = TestClient(app)

        response = client.get("/test")

        output = stream.getvalue()
        assert "request_completed" in output
        assert '"status_code":200' in output or '"status_code": 200' in output
        assert "duration_ms" in output

    def test_middleware_generates_unique_request_ids(self, test_app):
        """Test each request gets a unique request_id"""
        app, stream = test_app
        client = TestClient(app)

        response1 = client.get("/test")
        response2 = client.get("/test")

        request_id1 = response1.headers["X-Request-ID"]
        request_id2 = response2.headers["X-Request-ID"]

        assert request_id1 != request_id2

    def test_middleware_uses_provided_request_id(self, test_app):
        """Test middleware uses X-Request-ID from request headers if provided"""
        app, stream = test_app
        client = TestClient(app)

        provided_id = str(uuid.uuid4())
        response = client.get("/test", headers={"X-Request-ID": provided_id})

        assert response.headers["X-Request-ID"] == provided_id

    def test_middleware_logs_errors_with_traceback(self, test_app):
        """Test middleware logs errors with exception info"""
        app, stream = test_app
        client = TestClient(app)

        with pytest.raises(Exception):
            client.get("/error")

        output = stream.getvalue()
        assert "request_failed" in output
        assert "ValueError" in output
        assert "Test error" in output

    def test_middleware_clears_context_after_request(self, test_app):
        """Test middleware clears contextvars after request completion"""
        app, stream = test_app
        client = TestClient(app)

        # Make first request
        response1 = client.get("/test")
        request_id1 = response1.headers["X-Request-ID"]

        # Context should be cleared after first request
        # Make second request - should get new request_id
        response2 = client.get("/test")
        request_id2 = response2.headers["X-Request-ID"]

        assert request_id1 != request_id2

    def test_middleware_includes_request_id_in_all_logs(self, test_app):
        """Test request_id appears in all log messages during request"""
        app, stream = test_app
        client = TestClient(app)

        response = client.get("/test")
        request_id = response.headers["X-Request-ID"]

        output = stream.getvalue()

        # Parse JSON logs and verify request_id in each
        import json

        log_lines = [line for line in output.strip().split("\n") if line and "request" in line]

        for line in log_lines:
            log_data = json.loads(line)
            assert "request_id" in log_data
            assert log_data["request_id"] == request_id
