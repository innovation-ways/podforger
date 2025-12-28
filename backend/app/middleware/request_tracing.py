"""
Request Tracing Middleware

Adds unique request IDs to all HTTP requests for distributed tracing.
Automatically binds request_id to structlog context variables.
"""

import time
import uuid
from collections.abc import Awaitable, Callable
from typing import cast

import structlog
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp


class RequestTracingMiddleware(BaseHTTPMiddleware):
    """
    Middleware for request tracing and correlation ID management.

    Generates or uses existing request_id from X-Request-ID header.
    Binds request_id to structlog context for automatic inclusion in all logs.
    Adds request_id to response headers for client-side correlation.

    Logs:
        - request_started: When request begins processing
        - request_completed: When request completes successfully
        - request_failed: When request raises an exception

    Context Variables:
        - request_id: Unique identifier for the request (UUID format)

    Example:
        >>> app = FastAPI()
        >>> app.add_middleware(RequestTracingMiddleware)
    """

    def __init__(self, app: ASGIApp):
        """Initialize middleware with FastAPI app"""
        super().__init__(app)
        self.logger = structlog.get_logger(__name__)

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        """
        Process HTTP request with tracing.

        Args:
            request: Incoming HTTP request
            call_next: Next middleware/endpoint in chain

        Returns:
            HTTP response with X-Request-ID header

        Side Effects:
            - Binds request_id to structlog contextvars
            - Logs request start, completion, or failure
            - Clears contextvars after request
        """
        # Generate or use existing request_id
        request_id = request.headers.get("X-Request-ID")
        if not request_id:
            request_id = str(uuid.uuid4())

        # Bind request_id to context for automatic inclusion in all logs
        structlog.contextvars.bind_contextvars(request_id=request_id)

        # Record start time
        start_time = time.time()

        # Log request start
        self.logger.info(
            "request_started",
            method=request.method,
            path=request.url.path,
            client=request.client.host if request.client else None,
        )

        try:
            # Process request
            response = await call_next(request)

            # Calculate duration
            duration_ms = (time.time() - start_time) * 1000

            # Log successful completion
            self.logger.info(
                "request_completed",
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration_ms=round(duration_ms, 2),
            )

            # Add request_id to response headers
            response.headers["X-Request-ID"] = request_id

            return response

        except Exception as exc:
            # Calculate duration
            duration_ms = (time.time() - start_time) * 1000

            # Log failure with exception info
            self.logger.exception(
                "request_failed",
                method=request.method,
                path=request.url.path,
                duration_ms=round(duration_ms, 2),
                error=str(exc),
            )

            # Re-raise exception to be handled by error handlers
            raise

        finally:
            # Clear context variables after request
            structlog.contextvars.clear_contextvars()
