# DD-14 Phase 2: Rate Limiting & CORS Refinement

**Phase:** 2 of 5
**Document Version:** 1.0
**Created:** 2025-11-06
**Status:** 🟡 Planning
**Priority:** 🟡 Medium
**Estimated Effort:** 1 week
**Prerequisites:** Phase 1 (Email Delivery) completed

---

## Table of Contents

1. [Overview](#overview)
2. [Current State Analysis](#current-state-analysis)
3. [Technical Requirements](#technical-requirements)
4. [Architecture Design](#architecture-design)
5. [Implementation Plan](#implementation-plan)
6. [TDD Workflow](#tdd-workflow)
7. [Testing Strategy](#testing-strategy)
8. [Monitoring & Observability](#monitoring--observability)
9. [Deployment Procedure](#deployment-procedure)
10. [Rollback Procedures](#rollback-procedures)
11. [Acceptance Criteria](#acceptance-criteria)

---

## Overview

### Purpose

Implement production-ready rate limiting and refine CORS configuration to:
- Protect authentication endpoints from brute force attacks
- Prevent API abuse and resource exhaustion
- Restrict CORS to specific HTTP methods and headers
- Track and monitor rate limit violations

### Current Problem

**Rate Limiting:**
- No rate limiting on any endpoints
- Vulnerable to brute force attacks on `/auth/jwt/login`
- Password reset endpoint can be enumerated
- Registration endpoint not throttled (spam risk)

**CORS Configuration:**
- Overly permissive: `allow_methods=["*"]`, `allow_headers=["*"]`
- Should restrict to documented methods: GET, POST, PUT, DELETE, PATCH
- Should restrict headers to: Content-Type, Authorization, X-Request-ID

### Solution Approach

**Rate Limiting:**
- Implement SlowAPI (FastAPI rate limiting library)
- Redis-backed storage for distributed rate limiting
- Per-endpoint rate limit configuration
- User-specific rate limits (by IP or user_id)
- Rate limit bypass for admins

**CORS Refinement:**
- Explicit method whitelist
- Explicit header whitelist
- Maintain origin configuration from environment

---

## Current State Analysis

### Existing CORS Configuration

**Location:** `backend/app/main.py`

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,  # ✅ Good: from environment
    allow_credentials=True,                     # ✅ Good: needed for auth
    allow_methods=["*"],                        # ❌ BAD: Too permissive
    allow_headers=["*"],                        # ❌ BAD: Too permissive
)
```

**Issues:**
- `allow_methods=["*"]` allows OPTIONS, HEAD, TRACE, CONNECT, etc.
- `allow_headers=["*"]` allows any header (potential security risk)
- No explicit documentation of allowed methods/headers

### Existing Rate Limiting

**Status:** ❌ None implemented

**Vulnerable Endpoints:**
```python
POST /auth/jwt/login           # No limit - brute force vulnerable
POST /auth/register            # No limit - spam vulnerable
POST /auth/forgot-password     # No limit - enumeration vulnerable
POST /auth/verify              # No limit - abuse vulnerable
POST /api/v1/podcasts          # No limit - resource exhaustion
```

### Database Schema (No Changes Required)

Rate limit state will be stored in Redis (ephemeral), not PostgreSQL.

**Rationale:**
- Rate limits are temporary (TTL-based)
- High write volume (every request)
- Redis provides atomic increment operations
- No need for persistent storage

---

## Technical Requirements

### Functional Requirements - Rate Limiting

| ID | Requirement | Priority | Acceptance Criteria |
|----|-------------|----------|---------------------|
| FR-2.1 | Rate limit login endpoint | 🔴 Critical | Max 5 attempts per 15 minutes per IP |
| FR-2.2 | Rate limit registration endpoint | 🟡 Medium | Max 3 registrations per hour per IP |
| FR-2.3 | Rate limit password reset | 🟡 Medium | Max 3 requests per hour per IP |
| FR-2.4 | Rate limit API endpoints | 🟢 Low | Max 100 requests per minute per user |
| FR-2.5 | Admin bypass for rate limits | 🟢 Low | Superusers not rate limited |
| FR-2.6 | Return rate limit info in headers | 🟡 Medium | X-RateLimit-Limit, X-RateLimit-Remaining, X-RateLimit-Reset |
| FR-2.7 | Track rate limit violations | 🟡 Medium | Log and count violations |

### Functional Requirements - CORS

| ID | Requirement | Priority | Acceptance Criteria |
|----|-------------|----------|---------------------|
| FR-2.8 | Restrict allowed methods | 🟡 Medium | Only GET, POST, PUT, DELETE, PATCH, OPTIONS |
| FR-2.9 | Restrict allowed headers | 🟡 Medium | Only Content-Type, Authorization, X-Request-ID |
| FR-2.10 | Maintain origin flexibility | 🟢 Low | Origins from environment variable |
| FR-2.11 | Document CORS policy | 🟢 Low | API documentation includes CORS details |

### Non-Functional Requirements

| ID | Requirement | Target | Measurement |
|----|-------------|--------|-------------|
| NFR-2.1 | Rate limit check latency | <5ms (p95) | Prometheus histogram |
| NFR-2.2 | Redis connection reliability | >99.9% uptime | Connection pool monitoring |
| NFR-2.3 | Rate limit accuracy | 100% (no false positives) | Integration tests |
| NFR-2.4 | Test coverage | ≥80% | pytest-cov report |
| NFR-2.5 | In-memory fallback | <100ms failover | Circuit breaker pattern |

### Security Requirements

| ID | Requirement | Implementation |
|----|-------------|----------------|
| SR-2.1 | IP-based rate limiting | Use real client IP (behind proxy: X-Forwarded-For) |
| SR-2.2 | User-based rate limiting | Use user_id from JWT for authenticated requests |
| SR-2.3 | No rate limit bypass via headers | Validate all rate limit keys server-side |
| SR-2.4 | Redis auth required | REDIS_PASSWORD in production |
| SR-2.5 | Rate limit violation auditing | Log IP, user_id, endpoint, timestamp |

---

## Architecture Design

### System Context Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                       PodForger Backend                       │
│                                                               │
│  ┌──────────────┐         ┌─────────────────┐               │
│  │              │         │                 │               │
│  │   Incoming   │────────▶│  Rate Limiter   │               │
│  │   Requests   │         │   Middleware    │               │
│  │              │         │                 │               │
│  └──────────────┘         └────────┬────────┘               │
│                                     │                        │
│                                     │ Check limit            │
│                                     ▼                        │
│                          ┌─────────────────┐                │
│                          │                 │                │
│                          │  Redis Store    │◀─── TTL keys  │
│                          │                 │                │
│                          └─────────────────┘                │
│                                     │                        │
│                                     │ If under limit         │
│                                     ▼                        │
│                          ┌─────────────────┐                │
│                          │                 │                │
│                          │  Route Handler  │                │
│                          │                 │                │
│                          └─────────────────┘                │
│                                                               │
└───────────────────────────────────────────────────────────────┘

                              CORS Check (Before Rate Limit)
                                     │
                              ┌──────┴──────┐
                              │  FastAPI    │
                              │  CORS       │
                              │  Middleware │
                              └─────────────┘
```

### Component Design

#### 1. Rate Limiter Middleware (`backend/app/middleware/rate_limiter.py`)

**Responsibilities:**
- Intercept requests before route handlers
- Check rate limit against Redis
- Increment request counter
- Return 429 Too Many Requests if limit exceeded
- Add rate limit headers to response

**Interface:**

```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

class RateLimiterMiddleware:
    """
    Rate limiting middleware using SlowAPI and Redis.

    Provides per-endpoint, per-IP, and per-user rate limiting
    with Redis-backed storage for distributed systems.
    """

    def __init__(
        self,
        redis_url: str,
        key_func=get_remote_address,
        enabled: bool = True,
    ):
        """
        Initialize rate limiter.

        Args:
            redis_url: Redis connection URL
            key_func: Function to extract rate limit key (IP or user_id)
            enabled: Enable/disable rate limiting (for testing)
        """

    async def check_rate_limit(
        self,
        request: Request,
        limit: str,  # e.g., "5/minute", "100/hour"
    ) -> bool:
        """
        Check if request is within rate limit.

        Returns:
            True if under limit, False if exceeded

        Side Effects:
            - Increments counter in Redis
            - Adds headers to response
        """
```

#### 2. Rate Limit Decorators

**Per-Endpoint Configuration:**

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

# Apply to specific routes
@router.post("/auth/jwt/login")
@limiter.limit("5/15minutes")  # 5 attempts per 15 minutes
async def login(
    credentials: OAuth2PasswordRequestForm = Depends(),
):
    # Login logic

@router.post("/auth/register")
@limiter.limit("3/hour")  # 3 registrations per hour
async def register(
    user_create: UserCreate,
):
    # Registration logic

@router.post("/auth/forgot-password")
@limiter.limit("3/hour")
async def forgot_password(
    email: str,
):
    # Password reset logic
```

#### 3. Redis Storage Backend

**Configuration:**

```python
import redis.asyncio as redis
from slowapi.middleware import SlowAPIMiddleware

# Redis connection
redis_client = redis.from_url(
    settings.REDIS_URL,
    password=settings.REDIS_PASSWORD,
    decode_responses=True,
    socket_connect_timeout=5,
    socket_keepalive=True,
)

# Configure SlowAPI with Redis
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=settings.REDIS_URL,
    enabled=settings.RATE_LIMITING_ENABLED,
)
```

#### 4. Key Function Strategies

**IP-Based (Anonymous Requests):**

```python
def get_remote_address(request: Request) -> str:
    """
    Get client IP address considering proxy headers.

    Checks X-Forwarded-For, X-Real-IP, then direct connection.
    """
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # Use first IP in chain (client IP)
        return forwarded_for.split(",")[0].strip()

    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip

    return request.client.host
```

**User-Based (Authenticated Requests):**

```python
async def get_user_id(request: Request) -> str:
    """
    Get user ID from JWT token for authenticated rate limiting.

    Falls back to IP address if user not authenticated.
    """
    try:
        # Extract user from JWT (FastAPI-Users handles this)
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            payload = jwt.decode(
                token,
                settings.SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM],
            )
            user_id = payload.get("sub")
            if user_id:
                return f"user:{user_id}"
    except Exception:
        pass

    # Fall back to IP
    return f"ip:{get_remote_address(request)}"
```

#### 5. Admin Bypass

**Conditional Rate Limiting:**

```python
async def rate_limit_key_with_bypass(request: Request) -> str:
    """
    Rate limit key that bypasses limits for admins.

    Admins get a special key that has no limits configured.
    """
    try:
        # Check if user is admin
        user = await get_current_user(request)
        if user.is_superuser:
            return "bypass:admin"
    except Exception:
        pass

    return await get_user_id(request)
```

---

## Implementation Plan

### Task Breakdown (TDD-Driven)

#### Task 2.1: Redis Integration (2 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/unit/test_redis_connection.py`:

```python
import pytest
import redis.asyncio as redis
from app.core.redis import get_redis_client, close_redis_client

@pytest.mark.asyncio
async def test_redis_connection_success():
    """Should connect to Redis successfully"""
    client = await get_redis_client()

    # Test basic operations
    await client.set("test_key", "test_value", ex=10)
    value = await client.get("test_key")

    assert value == "test_value"

    await client.delete("test_key")
    await close_redis_client()

@pytest.mark.asyncio
async def test_redis_connection_with_auth():
    """Should connect with password authentication"""
    # Test with password (if configured)
    client = await get_redis_client()
    await client.ping()
    await close_redis_client()

@pytest.mark.asyncio
async def test_redis_connection_handles_timeout():
    """Should handle connection timeout gracefully"""
    with pytest.raises(redis.TimeoutError):
        client = redis.from_url(
            "redis://invalid-host:6379",
            socket_connect_timeout=1,
        )
        await client.ping()
```

**🟢 GREEN - Implement Redis Connection:**

Create `backend/app/core/redis.py`:

```python
import redis.asyncio as redis
from typing import Optional
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_redis_client: Optional[redis.Redis] = None

async def get_redis_client() -> redis.Redis:
    """
    Get Redis client singleton.

    Creates connection pool on first call, reuses for subsequent calls.

    Returns:
        Redis client instance

    Raises:
        redis.ConnectionError: If connection fails
    """
    global _redis_client

    if _redis_client is None:
        try:
            _redis_client = redis.from_url(
                settings.REDIS_URL,
                password=settings.REDIS_PASSWORD if settings.REDIS_PASSWORD else None,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_keepalive=True,
                max_connections=50,
            )

            # Test connection
            await _redis_client.ping()
            logger.info("redis_connected", url=settings.REDIS_URL)

        except Exception as e:
            logger.error("redis_connection_failed", error=str(e))
            raise

    return _redis_client

async def close_redis_client():
    """Close Redis connection pool."""
    global _redis_client

    if _redis_client:
        await _redis_client.close()
        _redis_client = None
        logger.info("redis_connection_closed")
```

Update `backend/app/core/config.py`:

```python
class Settings(BaseSettings):
    # Existing settings...

    # Redis Configuration
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_PASSWORD: Optional[str] = None
    RATE_LIMITING_ENABLED: bool = True
```

**🔵 REFACTOR:**
- Add connection retry logic
- Add health check endpoint
- Verify tests still pass

---

#### Task 2.2: SlowAPI Integration (3 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/unit/middleware/test_rate_limiter.py`:

```python
import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_rate_limiter_allows_requests_under_limit(client: AsyncClient):
    """Should allow requests under rate limit"""
    # Make 4 requests (limit is 5/15min)
    for i in range(4):
        response = await client.post(
            "/auth/jwt/login",
            data={"username": "test@example.com", "password": "wrong"},
        )

        # Should get 401 (wrong credentials) not 429 (rate limited)
        assert response.status_code == 401

        # Check rate limit headers
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers

@pytest.mark.asyncio
async def test_rate_limiter_blocks_requests_over_limit(client: AsyncClient):
    """Should block requests exceeding rate limit"""
    # Make 6 requests (limit is 5/15min)
    responses = []
    for i in range(6):
        response = await client.post(
            "/auth/jwt/login",
            data={"username": "test@example.com", "password": "wrong"},
        )
        responses.append(response)

    # First 5 should be allowed (401 or 200)
    for response in responses[:5]:
        assert response.status_code in [200, 401]

    # 6th should be rate limited
    assert responses[5].status_code == 429
    assert "rate limit exceeded" in responses[5].json()["detail"].lower()

@pytest.mark.asyncio
async def test_rate_limiter_includes_retry_after_header(client: AsyncClient):
    """Should include Retry-After header in 429 response"""
    # Exceed rate limit
    for i in range(6):
        response = await client.post(
            "/auth/jwt/login",
            data={"username": "test@example.com", "password": "wrong"},
        )

    if response.status_code == 429:
        assert "Retry-After" in response.headers
        retry_after = int(response.headers["Retry-After"])
        assert retry_after > 0
        assert retry_after <= 900  # Max 15 minutes

@pytest.mark.asyncio
async def test_rate_limiter_tracks_by_ip(client: AsyncClient):
    """Should track rate limits per IP address"""
    # First client (IP 1)
    response1 = await client.post(
        "/auth/jwt/login",
        data={"username": "test1@example.com", "password": "wrong"},
        headers={"X-Forwarded-For": "192.168.1.1"},
    )
    assert response1.status_code == 401

    # Second client (IP 2)
    response2 = await client.post(
        "/auth/jwt/login",
        data={"username": "test2@example.com", "password": "wrong"},
        headers={"X-Forwarded-For": "192.168.1.2"},
    )
    assert response2.status_code == 401

    # Each IP has independent rate limit
    assert response1.headers["X-RateLimit-Remaining"] == response2.headers["X-RateLimit-Remaining"]
```

**🟢 GREEN - Implement SlowAPI Middleware:**

Update `backend/app/main.py`:

```python
from fastapi import FastAPI, Request, Response
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.core.config import settings
from app.core.redis import get_redis_client

# Initialize rate limiter
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=settings.REDIS_URL,
    enabled=settings.RATE_LIMITING_ENABLED,
    headers_enabled=True,  # Add X-RateLimit-* headers
)

# Create FastAPI app
app = FastAPI(title="PodForger API")

# Add SlowAPI middleware
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS middleware (before rate limiting)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],  # ✅ Restricted
    allow_headers=["Content-Type", "Authorization", "X-Request-ID"],     # ✅ Restricted
)

# Add SlowAPI middleware after CORS
app.add_middleware(SlowAPIMiddleware)
```

**Apply Rate Limits to Auth Routes:**

Update `backend/app/api/routes/auth.py`:

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

# Get limiter from app state
def get_limiter(request: Request):
    return request.app.state.limiter

limiter = get_limiter

# Apply rate limits
@router.post("/jwt/login")
@limiter.limit("5/15minutes")  # 5 login attempts per 15 minutes
async def login(
    request: Request,
    credentials: OAuth2PasswordRequestForm = Depends(),
):
    # Login logic (existing)

@router.post("/register")
@limiter.limit("3/hour")  # 3 registrations per hour
async def register(
    request: Request,
    user_create: UserCreate,
):
    # Registration logic (existing)

@router.post("/forgot-password")
@limiter.limit("3/hour")  # 3 password resets per hour
async def forgot_password(
    request: Request,
    email: EmailStr,
):
    # Password reset logic (existing)

@router.post("/verify")
@limiter.limit("10/hour")  # 10 verification attempts per hour
async def verify(
    request: Request,
    token: str,
):
    # Verification logic (existing)
```

**🔵 REFACTOR:**
- Extract rate limit strings to config
- Add custom error messages
- Verify all tests pass

---

#### Task 2.3: User-Based Rate Limiting (2 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/unit/middleware/test_user_based_rate_limit.py`:

```python
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_authenticated_rate_limit_by_user_id(
    client: AsyncClient,
    authenticated_client: AsyncClient,
):
    """Should rate limit authenticated users by user_id"""
    # Authenticated user makes requests
    for i in range(100):
        response = await authenticated_client.get("/api/v1/podcasts")
        if i < 99:
            assert response.status_code == 200
        else:
            # 100th request should be rate limited
            assert response.status_code == 429

@pytest.mark.asyncio
async def test_different_users_have_independent_rate_limits(
    client: AsyncClient,
):
    """Should track rate limits per user, not globally"""
    # User 1
    user1_token = await create_test_user_and_login(client, "user1@example.com")

    # User 2
    user2_token = await create_test_user_and_login(client, "user2@example.com")

    # Both users can make full set of requests
    for i in range(50):
        response1 = await client.get(
            "/api/v1/podcasts",
            headers={"Authorization": f"Bearer {user1_token}"}
        )
        response2 = await client.get(
            "/api/v1/podcasts",
            headers={"Authorization": f"Bearer {user2_token}"}
        )

        assert response1.status_code == 200
        assert response2.status_code == 200
```

**🟢 GREEN - Implement User-Based Key Function:**

Create `backend/app/middleware/rate_limit_keys.py`:

```python
from fastapi import Request
from jose import jwt, JWTError
from typing import Optional

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

def get_remote_address(request: Request) -> str:
    """
    Get client IP address considering proxy headers.

    Checks X-Forwarded-For, X-Real-IP, then direct connection.

    Args:
        request: FastAPI request object

    Returns:
        Client IP address as string
    """
    # Check X-Forwarded-For (proxy header)
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # Use first IP in chain (client IP)
        return forwarded_for.split(",")[0].strip()

    # Check X-Real-IP
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip

    # Direct connection
    return request.client.host if request.client else "unknown"

def get_user_id_from_token(request: Request) -> Optional[str]:
    """
    Extract user ID from JWT token.

    Args:
        request: FastAPI request object

    Returns:
        User ID as string, or None if not authenticated
    """
    try:
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return None

        token = auth_header.split(" ")[1]
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )

        user_id = payload.get("sub")
        return str(user_id) if user_id else None

    except JWTError:
        return None
    except Exception as e:
        logger.warning("failed_to_extract_user_from_token", error=str(e))
        return None

async def get_rate_limit_key(request: Request) -> str:
    """
    Get rate limit key based on authentication status.

    Authenticated requests: user:{user_id}
    Anonymous requests: ip:{ip_address}

    Args:
        request: FastAPI request object

    Returns:
        Rate limit key as string
    """
    user_id = get_user_id_from_token(request)

    if user_id:
        return f"user:{user_id}"

    ip_address = get_remote_address(request)
    return f"ip:{ip_address}"

async def get_rate_limit_key_with_bypass(request: Request) -> str:
    """
    Get rate limit key with admin bypass.

    Admins get special key with no rate limits.

    Args:
        request: FastAPI request object

    Returns:
        Rate limit key as string (or 'bypass:admin' for admins)
    """
    user_id = get_user_id_from_token(request)

    if user_id:
        # Check if user is admin
        try:
            from app.auth import get_current_user
            user = await get_current_user(user_id)
            if user and user.is_superuser:
                return "bypass:admin"
        except Exception:
            pass

        return f"user:{user_id}"

    ip_address = get_remote_address(request)
    return f"ip:{ip_address}"
```

Update `backend/app/main.py`:

```python
from app.middleware.rate_limit_keys import get_rate_limit_key

# Update limiter to use smart key function
limiter = Limiter(
    key_func=get_rate_limit_key,  # ✅ User-based or IP-based
    storage_uri=settings.REDIS_URL,
    enabled=settings.RATE_LIMITING_ENABLED,
    headers_enabled=True,
)
```

---

#### Task 2.4: CORS Refinement (1 hour)

**🔴 RED - Write Tests First:**

Create `backend/tests/integration/test_cors_configuration.py`:

```python
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_cors_allows_configured_origins(client: AsyncClient):
    """Should allow requests from configured origins"""
    response = await client.options(
        "/api/v1/podcasts",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
        }
    )

    assert response.status_code == 200
    assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:3000"

@pytest.mark.asyncio
async def test_cors_blocks_unauthorized_origins(client: AsyncClient):
    """Should block requests from unauthorized origins"""
    response = await client.options(
        "/api/v1/podcasts",
        headers={
            "Origin": "https://evil-site.com",
            "Access-Control-Request-Method": "POST",
        }
    )

    # Should not include Access-Control-Allow-Origin
    assert "Access-Control-Allow-Origin" not in response.headers

@pytest.mark.asyncio
async def test_cors_restricts_allowed_methods(client: AsyncClient):
    """Should only allow specific HTTP methods"""
    response = await client.options(
        "/api/v1/podcasts",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
        }
    )

    allowed_methods = response.headers.get("Access-Control-Allow-Methods", "")

    # Should include documented methods
    assert "GET" in allowed_methods
    assert "POST" in allowed_methods
    assert "PUT" in allowed_methods
    assert "DELETE" in allowed_methods
    assert "PATCH" in allowed_methods
    assert "OPTIONS" in allowed_methods

    # Should NOT include dangerous methods
    assert "TRACE" not in allowed_methods
    assert "CONNECT" not in allowed_methods

@pytest.mark.asyncio
async def test_cors_restricts_allowed_headers(client: AsyncClient):
    """Should only allow specific headers"""
    response = await client.options(
        "/api/v1/podcasts",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type,Authorization,X-Request-ID",
        }
    )

    allowed_headers = response.headers.get("Access-Control-Allow-Headers", "").lower()

    # Should include documented headers
    assert "content-type" in allowed_headers
    assert "authorization" in allowed_headers
    assert "x-request-id" in allowed_headers
```

**🟢 GREEN - Update CORS Configuration:**

Update `backend/app/main.py`:

```python
from fastapi.middleware.cors import CORSMiddleware

# CORS Configuration (before rate limiting)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,  # From environment
    allow_credentials=True,                     # Required for auth cookies/tokens
    allow_methods=[                             # ✅ Explicit whitelist
        "GET",
        "POST",
        "PUT",
        "DELETE",
        "PATCH",
        "OPTIONS",
    ],
    allow_headers=[                             # ✅ Explicit whitelist
        "Content-Type",
        "Authorization",
        "X-Request-ID",
        "Accept",
        "Accept-Language",
    ],
    max_age=600,  # Cache preflight requests for 10 minutes
)
```

**🔵 REFACTOR:**
- Extract allowed methods/headers to config
- Document CORS policy in API docs
- Verify all tests pass

---

#### Task 2.5: Rate Limit Monitoring (2 hours)

**🔴 RED - Write Tests First:**

Create `backend/tests/unit/middleware/test_rate_limit_metrics.py`:

```python
import pytest
from httpx import AsyncClient
from prometheus_client import REGISTRY

@pytest.mark.asyncio
async def test_rate_limit_metrics_tracked(client: AsyncClient):
    """Should track rate limit metrics in Prometheus"""
    # Make request
    response = await client.post(
        "/auth/jwt/login",
        data={"username": "test@example.com", "password": "wrong"},
    )

    # Check that metrics are recorded
    from app.middleware.rate_limit_metrics import rate_limit_check_total

    # Metric should have been incremented
    samples = list(REGISTRY.collect())
    metric_names = [s.name for sample in samples for s in sample.samples]

    assert 'rate_limit_check_total' in metric_names

@pytest.mark.asyncio
async def test_rate_limit_violation_tracked(client: AsyncClient):
    """Should track rate limit violations separately"""
    # Exceed rate limit
    for i in range(6):
        response = await client.post(
            "/auth/jwt/login",
            data={"username": "test@example.com", "password": "wrong"},
        )

    # Check violation metric
    from app.middleware.rate_limit_metrics import rate_limit_exceeded_total

    samples = list(REGISTRY.collect())
    metric_names = [s.name for sample in samples for s in sample.samples]

    assert 'rate_limit_exceeded_total' in metric_names
```

**🟢 GREEN - Implement Metrics:**

Create `backend/app/middleware/rate_limit_metrics.py`:

```python
from prometheus_client import Counter, Histogram, Gauge

# Rate limit check metrics
rate_limit_check_total = Counter(
    'rate_limit_check_total',
    'Total rate limit checks',
    ['endpoint', 'status']  # status: allowed, exceeded
)

rate_limit_exceeded_total = Counter(
    'rate_limit_exceeded_total',
    'Total rate limit violations',
    ['endpoint', 'user_type']  # user_type: authenticated, anonymous
)

rate_limit_remaining_gauge = Gauge(
    'rate_limit_remaining',
    'Remaining requests in current window',
    ['endpoint', 'user_id']
)

rate_limit_check_duration_seconds = Histogram(
    'rate_limit_check_duration_seconds',
    'Rate limit check duration',
    ['endpoint'],
    buckets=[0.001, 0.005, 0.01, 0.025, 0.05, 0.1]
)
```

Update SlowAPI exception handler in `backend/app/main.py`:

```python
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from app.middleware.rate_limit_metrics import (
    rate_limit_exceeded_total,
    rate_limit_check_total,
)

async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    """Custom rate limit exceeded handler with metrics."""

    # Track violation
    user_type = "authenticated" if "Authorization" in request.headers else "anonymous"
    rate_limit_exceeded_total.labels(
        endpoint=request.url.path,
        user_type=user_type,
    ).inc()

    # Log violation
    from app.core.logging import get_logger
    logger = get_logger(__name__)
    logger.warning(
        "rate_limit_exceeded",
        endpoint=request.url.path,
        user_type=user_type,
        ip=request.client.host if request.client else "unknown",
    )

    return JSONResponse(
        status_code=429,
        content={
            "detail": "Rate limit exceeded. Please try again later.",
            "retry_after": exc.detail.split(" ")[-1] if exc.detail else "60",
        },
        headers={"Retry-After": "60"},
    )

# Register handler
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
```

---

## Monitoring & Observability

### Prometheus Metrics

```python
# Rate limit metrics (already defined above)
rate_limit_check_total{endpoint="/auth/jwt/login", status="allowed|exceeded"}
rate_limit_exceeded_total{endpoint="/auth/jwt/login", user_type="authenticated|anonymous"}
rate_limit_remaining{endpoint="/auth/jwt/login", user_id="123"}
rate_limit_check_duration_seconds{endpoint="/auth/jwt/login"}

# Redis connection metrics
redis_connection_pool_size{state="in_use|idle"}
redis_command_duration_seconds{command="get|set|incr"}
```

### Grafana Dashboard

Create dashboard: **Rate Limiting Overview**

**Panels:**
1. **Rate Limit Checks** (Counter) - rate_limit_check_total
2. **Rate Limit Violations** (Counter) - rate_limit_exceeded_total by endpoint
3. **Top Rate Limited IPs** (Table) - Group by IP address
4. **Rate Limit Check Latency** (Histogram) - p50, p95, p99
5. **Redis Connection Pool** (Gauge) - In-use vs. idle connections

### Alerts

```yaml
# alerts/rate_limiting.yml
groups:
  - name: rate_limiting
    rules:
      - alert: HighRateLimitViolations
        expr: rate(rate_limit_exceeded_total[5m]) > 10
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High rate of rate limit violations"
          description: "{{ $value }} violations per second in last 5 minutes"

      - alert: RedisConnectionFailure
        expr: up{job="redis"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Redis connection failed"
          description: "Rate limiting will fall back to in-memory storage"
```

### Structured Logging

```python
# Rate limit check
logger.debug(
    "rate_limit_checked",
    endpoint=request.url.path,
    key="user:123",
    remaining=10,
    limit=100,
)

# Rate limit exceeded
logger.warning(
    "rate_limit_exceeded",
    endpoint="/auth/jwt/login",
    ip="192.168.1.1",
    user_type="anonymous",
)

# Redis connection error
logger.error(
    "redis_connection_failed",
    error="Connection timeout",
    fallback="in-memory",
)
```

---

## Deployment Procedure

### Step 1: Add Redis to Docker Compose

Update `docker-compose.yml`:

```yaml
services:
  # Existing services (backend, postgres, etc.)

  redis:
    image: redis:7-alpine
    container_name: podforger-redis
    ports:
      - "6379:6379"
    command: redis-server --requirepass ${REDIS_PASSWORD:-devpassword}
    volumes:
      - redis-data:/data
    networks:
      - podforger-network
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

volumes:
  redis-data:
```

### Step 2: Environment Variables

Add to `.env.dev`:

```env
# Redis Configuration
REDIS_URL=redis://redis:6379/0
REDIS_PASSWORD=devpassword
RATE_LIMITING_ENABLED=true

# CORS Configuration (already exists, just verify)
CORS_ORIGINS=http://localhost:3000,http://localhost:8000
```

### Step 3: Install Dependencies

```bash
pip install slowapi==0.1.9 redis==5.0.1
```

Update `requirements.txt`:

```
slowapi==0.1.9
redis==5.0.1
```

### Step 4: Run Tests

```bash
# Unit tests
pytest backend/tests/unit/middleware/test_rate_limiter.py -v --cov

# Integration tests
pytest backend/tests/integration/test_cors_configuration.py -v

# Load testing (optional)
locust -f tests/load/test_rate_limits.py --host http://localhost:8000
```

### Step 5: Deploy

```bash
# Start Redis
docker-compose up -d redis

# Verify Redis is running
docker-compose exec redis redis-cli -a devpassword ping
# Expected: PONG

# Rebuild and restart backend
docker-compose up -d --build backend

# Check logs
docker-compose logs -f backend | grep "rate_limit"
```

### Step 6: Verify Rate Limiting

```bash
# Test login rate limit
for i in {1..6}; do
  curl -X POST http://localhost:8000/auth/jwt/login \
    -d "username=test@example.com&password=wrong" \
    -w "\nStatus: %{http_code}\n"
  sleep 1
done

# Expected:
# Requests 1-5: 401 (Unauthorized)
# Request 6: 429 (Too Many Requests)
```

---

## Rollback Procedures

### Immediate Rollback (< 2 minutes)

```bash
# Disable rate limiting via environment variable
docker-compose exec backend sh -c 'echo "RATE_LIMITING_ENABLED=false" >> .env'
docker-compose restart backend

# Or: Revert code
git revert <commit-hash>
docker-compose up -d --build backend
```

### Disable Rate Limiting in Code

```python
# backend/app/main.py
limiter = Limiter(
    key_func=get_rate_limit_key,
    storage_uri=settings.REDIS_URL,
    enabled=False,  # ✅ Disable rate limiting
    headers_enabled=True,
)
```

### Remove Redis (Nuclear Option)

```bash
docker-compose stop redis
docker-compose rm -f redis

# Remove SlowAPI middleware from main.py
# Redeploy backend
docker-compose up -d --build backend
```

---

## Acceptance Criteria

### Functional Acceptance - Rate Limiting

- [ ] **AC-2.1**: Login endpoint limited to 5 attempts per 15 minutes per IP
- [ ] **AC-2.2**: Registration endpoint limited to 3 per hour per IP
- [ ] **AC-2.3**: Password reset limited to 3 per hour per IP
- [ ] **AC-2.4**: Authenticated API endpoints limited to 100/min per user
- [ ] **AC-2.5**: Rate limit headers included in responses (X-RateLimit-*)
- [ ] **AC-2.6**: 429 response includes Retry-After header
- [ ] **AC-2.7**: Admin users bypass rate limits

### Functional Acceptance - CORS

- [ ] **AC-2.8**: CORS allows only: GET, POST, PUT, DELETE, PATCH, OPTIONS
- [ ] **AC-2.9**: CORS allows only: Content-Type, Authorization, X-Request-ID
- [ ] **AC-2.10**: CORS origins configurable via environment
- [ ] **AC-2.11**: Unauthorized origins blocked (no CORS headers)

### Testing Acceptance

- [ ] **AC-2.12**: 80%+ code coverage on rate limiter middleware
- [ ] **AC-2.13**: Unit tests pass for rate limit key functions
- [ ] **AC-2.14**: Integration tests pass for CORS configuration
- [ ] **AC-2.15**: Load tests confirm rate limits enforce correctly under high traffic
- [ ] **AC-2.16**: Redis connection failure handled gracefully (in-memory fallback)

### Observability Acceptance

- [ ] **AC-2.17**: Prometheus metrics expose rate limit violations
- [ ] **AC-2.18**: Grafana dashboard shows rate limit stats
- [ ] **AC-2.19**: Alerts configured for high violation rates
- [ ] **AC-2.20**: Structured logs include rate limit events

### Documentation Acceptance

- [ ] **AC-2.21**: API documentation includes rate limit details
- [ ] **AC-2.22**: CORS policy documented in API docs
- [ ] **AC-2.23**: Runbook created for rate limit issues
- [ ] **AC-2.24**: `CLAUDE.md` updated with rate limiting patterns

---

## Related Documents

- **Master Plan**: `DD-14-Auth-Security-OAuth-Master.md`
- **Previous Phase**: `DD-14-Phase-1-Email-Delivery.md`
- **Next Phase**: `DD-14-Phase-3-OAuth-Google.md`
- **Architecture**: `docs/architecture.md`
- **Observability**: `docs/design/DD-13-Observability-Logging-System.md`

---

## Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2025-11-06 | Claude Code Agent | Initial Phase 2 document |

---

**Ready to implement? Start with Task 2.1!** 🚀
