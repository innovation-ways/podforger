"""
API-wide rate limiting middleware using slowapi.

Provides tiered rate limiting:
- Global default: 100 requests/minute per IP
- Authentication endpoints: 10 requests/minute per IP
- Sensitive operations: 20 requests/minute per user
- Public endpoints: 60 requests/minute per IP

See: claudedocs/SECURITY_AUDIT_REPORT.md Section 2.3
"""

import structlog
from fastapi import Request
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from starlette.responses import JSONResponse

from app.core.config import settings

logger = structlog.get_logger(__name__)


def get_real_ip(request: Request) -> str:
    """
    Get client IP address, handling X-Forwarded-For for proxy scenarios.

    Args:
        request: FastAPI request object

    Returns:
        Client IP address string
    """
    # Check for X-Forwarded-For header (common in reverse proxy setups)
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # X-Forwarded-For can contain multiple IPs: client, proxy1, proxy2, ...
        # The first one is the original client
        client_ip = forwarded_for.split(",")[0].strip()
        return client_ip

    # Check for X-Real-IP header (used by some proxies like nginx)
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()

    # Fall back to direct client address
    return get_remote_address(request)


def get_identifier(request: Request) -> str:
    """
    Get rate limit key - user_id if authenticated, IP otherwise.

    For authenticated requests, uses user ID to allow proper per-user limiting.
    For unauthenticated requests, uses IP address.

    Args:
        request: FastAPI request object

    Returns:
        Rate limit key string (either "user:{id}" or IP address)
    """
    # Try to get user from request state (set by auth dependency)
    user = getattr(request.state, "user", None)
    if user and hasattr(user, "id"):
        return f"user:{user.id}"

    # Fall back to IP address
    return get_real_ip(request)


def get_ip_identifier(request: Request) -> str:
    """
    Get rate limit key based on IP address only.

    Used for endpoints where IP-based limiting is preferred
    regardless of authentication status.

    Args:
        request: FastAPI request object

    Returns:
        Client IP address string
    """
    return get_real_ip(request)


# Create the limiter instance with configuration
# Note: storage_uri must be set before any limits are evaluated
# When rate limiting is disabled (e.g., tests), create a limiter that won't limit
if settings.RATE_LIMIT_ENABLED:
    limiter = Limiter(
        key_func=get_identifier,
        default_limits=[settings.RATE_LIMIT_DEFAULT],
        storage_uri=settings.RATE_LIMIT_STORAGE,
        strategy="fixed-window",
        headers_enabled=True,
    )
else:
    # Create a disabled limiter - still functional but with no limits applied
    limiter = Limiter(
        key_func=get_identifier,
        default_limits=[],
        storage_uri=settings.RATE_LIMIT_STORAGE,
        strategy="fixed-window",
        headers_enabled=True,
        enabled=False,  # Disables all rate limiting
    )


async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    """
    Handle rate limit exceeded errors.

    Returns proper 429 response with Retry-After header.

    Args:
        request: FastAPI request object
        exc: Rate limit exceeded exception

    Returns:
        JSONResponse with 429 status and retry information
    """
    # Extract retry time from exception message
    # slowapi format: "Rate limit exceeded: X per Y"
    retry_after = 60  # Default to 60 seconds
    try:
        # Parse the limit to extract time window
        if hasattr(exc, "detail"):
            detail_str = str(exc.detail)
            if "per minute" in detail_str.lower():
                retry_after = 60
            elif "per hour" in detail_str.lower():
                retry_after = 3600
            elif "per second" in detail_str.lower():
                retry_after = 1
    except Exception:
        pass  # Use default retry_after

    # Log the rate limit event
    client_ip = get_real_ip(request)
    identifier = get_identifier(request)
    logger.warning(
        "rate_limit_exceeded",
        path=request.url.path,
        method=request.method,
        client_ip=client_ip,
        identifier=identifier,
        retry_after=retry_after,
    )

    return JSONResponse(
        status_code=429,
        content={
            "detail": f"Rate limit exceeded. Try again in {retry_after} seconds.",
            "retry_after": retry_after,
        },
        headers={
            "Retry-After": str(retry_after),
            "X-RateLimit-Limit": str(exc.detail) if hasattr(exc, "detail") else "unknown",
        },
    )


# Pre-defined rate limit decorators for common use cases
# These can be imported and applied to specific endpoints

# For authentication endpoints (login, register, password reset)
auth_limit = limiter.limit(
    settings.RATE_LIMIT_AUTH,
    key_func=get_ip_identifier,
)

# For sensitive operations (create podcast, generate episode)
sensitive_limit = limiter.limit(
    settings.RATE_LIMIT_SENSITIVE,
    key_func=get_identifier,
)

# For public endpoints
public_limit = limiter.limit(
    settings.RATE_LIMIT_PUBLIC,
    key_func=get_ip_identifier,
)
