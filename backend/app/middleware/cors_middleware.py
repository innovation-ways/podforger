"""
Custom CORS middleware for PodForger.

Provides more permissive CORS handling where OPTIONS requests always succeed
but only authorized origins receive the allow-origin header.
"""

from collections.abc import Awaitable, Callable
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp


class CustomCORSMiddleware(BaseHTTPMiddleware):
    """
    Custom CORS middleware that handles unauthorized origins gracefully.

    Unlike the standard CORSMiddleware which returns 400 for unauthorized origins,
    this middleware:
    - Always returns 200 for OPTIONS requests
    - Only includes allow-origin header for authorized origins
    - Lets the browser enforce CORS policy based on missing headers
    """

    def __init__(
        self,
        app: ASGIApp,
        allow_origins: list[str],
        allow_credentials: bool = True,
        allow_methods: list[str] | None = None,
        allow_headers: list[str] | None = None,
    ) -> None:
        super().__init__(app)
        self.allow_origins = allow_origins
        self.allow_credentials = allow_credentials
        self.allow_methods = allow_methods or ["*"]
        self.allow_headers = allow_headers or ["*"]

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """Process request and add CORS headers for authorized origins."""
        origin = request.headers.get("origin")

        # Handle preflight OPTIONS requests
        if request.method == "OPTIONS":
            response = Response(status_code=200)

            # Only add CORS headers if origin is authorized
            if origin and origin in self.allow_origins:
                response.headers["Access-Control-Allow-Origin"] = origin
                response.headers["Access-Control-Allow-Credentials"] = "true"

                # Handle requested method
                requested_method = request.headers.get("access-control-request-method")
                if requested_method:
                    # Allow all methods or specific ones
                    if "*" in self.allow_methods:
                        response.headers["Access-Control-Allow-Methods"] = requested_method
                    else:
                        response.headers["Access-Control-Allow-Methods"] = ", ".join(
                            self.allow_methods
                        )

                # Handle requested headers
                requested_headers = request.headers.get("access-control-request-headers")
                if requested_headers:
                    # Allow all headers or specific ones
                    if "*" in self.allow_headers:
                        response.headers["Access-Control-Allow-Headers"] = requested_headers
                    else:
                        response.headers["Access-Control-Allow-Headers"] = ", ".join(
                            self.allow_headers
                        )

                # Add max age for caching preflight
                response.headers["Access-Control-Max-Age"] = "600"

            # Return 200 even for unauthorized origins (but without CORS headers)
            return response

        # Handle actual requests
        response = await call_next(request)

        # Add CORS headers to response if origin is authorized
        if origin and origin in self.allow_origins:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Credentials"] = "true"
            response.headers["Access-Control-Expose-Headers"] = "*"

        return response
