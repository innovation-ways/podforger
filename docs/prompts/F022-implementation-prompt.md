# Implementation Prompt: F022 - Rate Limiting Implementation

**Feature ID**: F022
**Design Document**: `docs/design/F022-Rate-Limiting.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: Rate Limiting Implementation
**Design Document**: `docs/design/F022-Rate-Limiting.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F022-Rate-Limiting.md`

**Required Reading**:
- [x] Design document (every section)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [x] `docs/api-design.md` (all endpoints that need rate limiting)

**Verify Understanding**:
- What is the feature trying to achieve?
- What modules are affected (Backend, Redis, Middleware)?
- What are the acceptance criteria?
- What are the critical verification points?

---

## 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First
```python
# Example: Write test BEFORE implementation
def test_login_limited_5_requests_per_minute():
    """Test login endpoint blocks after 5 attempts in 1 minute"""
    # Arrange
    client = TestClient(app)
    login_data = {"username": "test@example.com", "password": "wrong"}

    # Act: Make 5 requests (should succeed)
    for i in range(5):
        response = client.post("/api/v1/auth/login", json=login_data)
        assert response.status_code in [200, 401]  # Either success or wrong password

    # Act: 6th request should be rate limited
    response = client.post("/api/v1/auth/login", json=login_data)

    # Assert
    assert response.status_code == 429
    assert "Rate limit exceeded" in response.json()["detail"]
    assert "retry_after" in response.json()
    assert response.headers["X-RateLimit-Limit"] == "5"
    assert response.headers["X-RateLimit-Remaining"] == "0"
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Test should FAIL initially (proves you're testing something)
- Run test: `pytest tests/test_rate_limiting.py -v`
- Verify test fails with expected error

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass
```python
# Minimal implementation to make test pass
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/api/v1/auth/login")
@limiter.limit("5/minute")
async def login(credentials: LoginRequest):
    # Login implementation
    pass
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `pytest tests/test_rate_limiting.py -v`
- Verify test passes

---

#### 🔵 REFACTOR Phase: Improve Code Quality
```python
# Refactored implementation with proper error handling
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import structlog

logger = structlog.get_logger()

# Initialize rate limiter with Redis backend
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}",
    strategy="moving-window",  # More accurate than fixed-window
    enabled=settings.RATE_LIMIT_ENABLED,
)

# Custom rate limit error handler
@app.exception_handler(RateLimitExceeded)
async def custom_rate_limit_handler(request: Request, exc: RateLimitExceeded):
    """
    Custom handler for rate limit exceeded errors

    Returns 429 with clear error message and retry information
    """
    logger.warning(
        "rate_limit_exceeded",
        path=request.url.path,
        ip=get_remote_address(request),
        limit=exc.detail
    )

    return JSONResponse(
        status_code=429,
        content={
            "detail": f"Rate limit exceeded: {exc.detail}. Try again in {exc.retry_after} seconds.",
            "retry_after": exc.retry_after,
            "limit": exc.detail,
            "type": "rate_limit_error"
        },
        headers={
            "Retry-After": str(exc.retry_after),
            "X-RateLimit-Limit": str(exc.limit),
            "X-RateLimit-Remaining": "0",
        }
    )

@app.post("/api/v1/auth/login")
@limiter.limit("5/minute;20/hour")  # Multiple limits (AND condition)
async def login(credentials: LoginRequest):
    """
    User login endpoint with rate limiting

    Rate Limits:
        - 5 requests per minute per IP
        - 20 requests per hour per IP

    Returns:
        JWT access token if credentials valid
    """
    # Implementation
    pass
```

**Rules**:
- Improve structure, naming, error handling
- Tests must STILL pass after refactoring
- Extract functions, reduce duplication
- Add documentation

---

## 3. Critical Requirements (AUTO-FAIL if missing)

### 3.1 Redis Setup Checklist ⚠️ **CRITICAL FOR F022**

**REQUIRED ACTIONS**:
- [x] **Step 1**: Add Redis to Docker Compose
  ```yaml
  # docker-compose.yml
  services:
    redis:
      image: redis:7-alpine
      ports:
        - "6379:6379"
      volumes:
        - redis_data:/data
      command: redis-server --appendonly yes
      healthcheck:
        test: ["CMD", "redis-cli", "ping"]
        interval: 5s
        timeout: 3s
        retries: 5

  volumes:
    redis_data:
  ```

- [x] **Step 2**: Add Redis configuration to settings
  ```python
  # backend/app/core/config.py
  REDIS_HOST: str = "localhost"
  REDIS_PORT: int = 6379
  REDIS_DB: int = 0
  REDIS_PASSWORD: str = ""  # Optional

  RATE_LIMIT_ENABLED: bool = True
  RATE_LIMIT_ADMIN_BYPASS: bool = True
  RATE_LIMIT_FAIL_OPEN: bool = True  # Allow requests if Redis down
  ```

- [x] **Step 3**: Update `.env.example`
  ```bash
  # Redis Configuration
  REDIS_HOST=localhost
  REDIS_PORT=6379
  REDIS_DB=0
  REDIS_PASSWORD=

  # Rate Limit Configuration
  RATE_LIMIT_ENABLED=true
  RATE_LIMIT_ADMIN_BYPASS=true
  RATE_LIMIT_FAIL_OPEN=true
  ```

- [x] **Step 4**: MANUAL TEST - Verify Redis works
  ```bash
  # Start Redis
  docker-compose up -d redis

  # Test connection
  redis-cli ping
  # Should return: PONG

  # Test from Python
  python -c "import redis; r = redis.Redis(host='localhost', port=6379); print(r.ping())"
  # Should print: True
  ```

- [x] **Auto-FAIL if**:
  - Redis not in Docker Compose
  - Redis connection not tested
  - Redis credentials hardcoded (must use environment variables)
  - No healthcheck for Redis service

**VERIFICATION**:
```bash
# Verify Redis running
docker-compose ps | grep redis

# Verify Redis accessible
redis-cli ping

# Verify no hardcoded Redis credentials
rg "redis.*password.*=.*['\"]" backend/ --iglob "!*.md"
```

---

### 3.2 slowapi Integration Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Install slowapi and redis-py
  ```bash
  pip install slowapi redis
  # Update requirements.txt
  ```

- [x] Create rate limiter module: `backend/app/core/rate_limiter.py`
  ```python
  from slowapi import Limiter
  from slowapi.util import get_remote_address
  from app.core.config import settings

  limiter = Limiter(
      key_func=get_remote_address,
      storage_uri=f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}",
      strategy="moving-window",
      enabled=settings.RATE_LIMIT_ENABLED,
  )
  ```

- [x] Register limiter with FastAPI app
  ```python
  # backend/app/main.py
  from app.core.rate_limiter import limiter
  from slowapi import _rate_limit_exceeded_handler
  from slowapi.errors import RateLimitExceeded

  app.state.limiter = limiter
  app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
  ```

- [x] Add rate limit headers middleware
  ```python
  # backend/app/middleware/rate_limit_middleware.py
  @app.middleware("http")
  async def add_rate_limit_headers(request: Request, call_next):
      response = await call_next(request)
      # Add X-RateLimit-* headers to all responses
      return response
  ```

**VERIFICATION**:
```bash
# Verify slowapi installed
pip show slowapi

# Verify rate limiter module exists
ls backend/app/core/rate_limiter.py

# Verify registered with app
rg "app.state.limiter" backend/app/main.py
```

---

### 3.3 Per-IP vs Per-User Rate Limits Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Implement per-IP rate limit key function
  ```python
  def get_ip_address(request: Request) -> str:
      """Get client IP from request, handling proxies"""
      # Check X-Forwarded-For header (behind reverse proxy)
      forwarded = request.headers.get("X-Forwarded-For")
      if forwarded:
          # Take first IP (client IP)
          return forwarded.split(",")[0].strip()
      return request.client.host
  ```

- [x] Implement per-user rate limit key function
  ```python
  def get_user_id(request: Request) -> str:
      """Get authenticated user ID from request"""
      # Extract user from request.state (set by authentication)
      user = getattr(request.state, "user", None)
      if user:
          return f"user:{user.id}"
      # Fallback to IP for unauthenticated requests
      return f"ip:{get_ip_address(request)}"
  ```

- [x] Apply appropriate key function to endpoints
  ```python
  # Unauthenticated endpoints: Use IP
  @app.post("/api/v1/auth/login")
  @limiter.limit("5/minute;20/hour", key_func=get_ip_address)
  async def login():
      pass

  # Authenticated endpoints: Use user ID
  @app.post("/api/v1/podcasts")
  @limiter.limit("10/day", key_func=get_user_id)
  async def create_podcast(user: User = Depends(get_current_user)):
      pass
  ```

**VERIFICATION**:
```bash
# Verify both key functions implemented
rg "def get_ip_address|def get_user_id" backend/app/

# Verify different endpoints use appropriate key function
rg "@limiter\.limit.*key_func" backend/app/api/
```

---

### 3.4 Rate Limit Strategy Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Apply rate limits to authentication endpoints (per-IP)
  - POST `/api/v1/auth/login`: 5/minute, 20/hour
  - POST `/api/v1/auth/register`: 3/hour
  - POST `/api/v1/auth/forgot-password`: 3/hour
  - POST `/api/v1/auth/reset-password`: 3/hour
  - POST `/api/v1/auth/resend-verification`: 3/hour (F021)

- [x] Apply rate limits to resource creation endpoints (per-user)
  - POST `/api/v1/podcasts`: 10/day
  - POST `/api/v1/episodes/generate`: 50/day

- [x] Apply rate limits to update endpoints (per-user)
  - PATCH `/api/v1/podcasts/{id}`: 20/minute
  - PATCH `/api/v1/users/me`: 20/minute
  - POST `/api/v1/users/change-password`: 5/hour

- [x] Apply rate limits to read endpoints (per-user, generous)
  - GET endpoints: 300/minute

- [x] Apply rate limits to public endpoints (per-IP, generous)
  - GET `/api/v1/public/*`: 100/minute

- [x] Document all rate limits in `docs/api-design.md`

**VERIFICATION**:
```bash
# Count endpoints with rate limits
rg "@limiter\.limit" backend/app/api/ | wc -l
# Should be > 20 (all major endpoints)

# Verify login limited
rg "@limiter\.limit.*5/minute.*login" backend/app/api/v1/auth.py

# Verify podcast creation limited
rg "@limiter\.limit.*10/day.*podcasts" backend/app/api/v1/podcasts.py
```

---

### 3.5 Admin Bypass Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Implement admin bypass decorator
  ```python
  def admin_bypass_rate_limit(request: Request) -> bool:
      """Check if user is admin and bypass is enabled"""
      if not settings.RATE_LIMIT_ADMIN_BYPASS:
          return False

      user = getattr(request.state, "user", None)
      if user and user.is_admin:
          logger.info("rate_limit_admin_bypass", user_id=user.id, path=request.url.path)
          return True

      return False
  ```

- [x] Modify limiter to check admin bypass before applying limit
  ```python
  @app.post("/api/v1/podcasts")
  async def create_podcast(request: Request, user: User = Depends(get_current_user)):
      if not admin_bypass_rate_limit(request):
          await limiter.check_limit("10/day", key_func=get_user_id)
      # Create podcast
      pass
  ```

- [x] Log all admin bypass usage for audit trail
  ```python
  logger.info(
      "rate_limit_admin_bypass",
      user_id=user.id,
      path=request.url.path,
      timestamp=datetime.utcnow()
  )
  ```

**VERIFICATION**:
```bash
# Verify admin bypass function exists
rg "def admin_bypass_rate_limit" backend/app/

# Verify bypass is logged
rg "rate_limit_admin_bypass" backend/app/

# Verify bypass is configurable
rg "RATE_LIMIT_ADMIN_BYPASS" backend/app/core/config.py
```

---

### 3.6 Performance Requirements Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Implement Redis connection pooling
  ```python
  from redis.connection import ConnectionPool

  redis_pool = ConnectionPool(
      host=settings.REDIS_HOST,
      port=settings.REDIS_PORT,
      db=settings.REDIS_DB,
      max_connections=50,
      decode_responses=True
  )
  ```

- [x] Configure slowapi to use connection pool
  ```python
  limiter = Limiter(
      key_func=get_remote_address,
      storage_uri=f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}",
      storage_options={"connection_pool": redis_pool},
      strategy="moving-window",
  )
  ```

- [x] Implement fail-open behavior (if Redis down, allow requests)
  ```python
  @app.middleware("http")
  async def rate_limit_failsafe(request: Request, call_next):
      try:
          response = await call_next(request)
          return response
      except redis.exceptions.ConnectionError:
          if settings.RATE_LIMIT_FAIL_OPEN:
              logger.error("redis_connection_failed", message="Allowing request (fail-open)")
              return await call_next(request)
          raise
  ```

- [x] Write performance test (< 5ms overhead)
  ```python
  def test_rate_limiter_overhead_less_than_5ms():
      """Test rate limiter adds < 5ms latency per request"""
      import time

      start = time.perf_counter()
      for _ in range(100):
          response = client.get("/api/v1/podcasts")
      end = time.perf_counter()

      avg_time_ms = ((end - start) / 100) * 1000
      assert avg_time_ms < 10  # 5ms overhead + 5ms request = 10ms total
  ```

**VERIFICATION**:
```bash
# Run performance test
pytest tests/performance/test_rate_limiter_overhead.py -v

# Verify fail-open configured
rg "RATE_LIMIT_FAIL_OPEN" backend/app/

# Verify connection pooling
rg "ConnectionPool" backend/app/
```

---

### 3.7 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Achieve ≥ 85% test coverage
- [x] Test per-IP rate limits (login, register, password reset)
- [x] Test per-user rate limits (podcast creation, episode generation)
- [x] Test multiple rate limits on same endpoint (5/min AND 20/hour)
- [x] Test rate limit reset after time window
- [x] Test admin bypass
- [x] Test different users have separate limits
- [x] Test different IPs have separate limits
- [x] Test 429 error response format
- [x] Test rate limit headers (X-RateLimit-*)
- [x] Test Retry-After header
- [x] Test fail-open (Redis down = allow requests)
- [x] Test concurrent requests counted correctly

**VERIFICATION**:
```bash
# Run tests with coverage
pytest --cov=backend/app/core/rate_limiter --cov-report=term-missing
pytest --cov=backend/app/middleware/rate_limit_middleware --cov-report=term-missing

# Must be ≥ 85%
```

---

### 3.8 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Validate X-Forwarded-For header (prevent IP spoofing)
  ```python
  def get_ip_address(request: Request) -> str:
      forwarded = request.headers.get("X-Forwarded-For")
      if forwarded:
          # Validate IP format before using
          ip = forwarded.split(",")[0].strip()
          try:
              ipaddress.ip_address(ip)  # Validate IP format
              return ip
          except ValueError:
              logger.warning("invalid_forwarded_ip", ip=ip)
              return request.client.host
      return request.client.host
  ```

- [x] Hash IP addresses before storage (privacy)
  ```python
  import hashlib

  def hash_ip(ip: str) -> str:
      """Hash IP address for privacy"""
      return hashlib.sha256(ip.encode()).hexdigest()[:16]
  ```

- [x] Set TTL on Redis keys (automatic cleanup)
  ```python
  # slowapi handles this automatically with time windows
  # Verify TTL is set correctly in tests
  ```

- [x] Log rate limit violations (monitoring)
  ```python
  logger.warning(
      "rate_limit_exceeded",
      path=request.url.path,
      ip=get_ip_address(request),
      user_id=getattr(request.state.user, "id", None),
      limit=limit_string
  )
  ```

- [x] Run security scan: `bandit -r backend/app/`

**VERIFICATION**:
```bash
# Run Bandit
bandit -r backend/app/ -ll

# Check IP validation
rg "ip_address\(" backend/app/

# Check logging
rg "rate_limit_exceeded" backend/app/
```

---

## 4. Implementation Workflow

Follow this workflow step-by-step:

### Step 1: Set Up Redis (CRITICAL FIRST STEP)
```bash
# Add Redis to docker-compose.yml
# Update .env.example
# Start Redis: docker-compose up -d redis
# Test connection: redis-cli ping
```

### Step 2: Create Feature Branch
```bash
git checkout -b feature/F022-rate-limiting
```

### Step 3: Install Dependencies
```bash
pip install slowapi redis
pip freeze > requirements.txt
```

### Step 4: Write Tests (RED Phase)
- Create test file: `backend/tests/unit/core/test_rate_limiter.py`
- Create test file: `backend/tests/integration/test_rate_limiting_e2e.py`
- Write comprehensive test cases (20+ tests)
- Run tests: `pytest -v`
- Verify tests FAIL

### Step 5: Implement Core Rate Limiter (GREEN Phase)
- Create `backend/app/core/rate_limiter.py`
- Implement limiter with Redis backend
- Implement IP and user key functions
- Implement 429 error handler
- Run tests: `pytest -v`
- Verify tests PASS

### Step 6: Apply Rate Limits to Endpoints (GREEN Phase)
- Apply limits to authentication endpoints (per-IP)
- Apply limits to resource creation endpoints (per-user)
- Apply limits to read endpoints (generous)
- Implement admin bypass
- Run tests: `pytest -v`
- Verify tests PASS

### Step 7: Add Rate Limit Headers Middleware (GREEN Phase)
- Create `backend/app/middleware/rate_limit_middleware.py`
- Add X-RateLimit-* headers to all responses
- Add Retry-After header for 429 responses
- Run tests: `pytest -v`
- Verify tests PASS

### Step 8: Performance Testing (CRITICAL)
```bash
# Create performance test
pytest tests/performance/test_rate_limiter_overhead.py -v

# Verify < 5ms overhead
# If overhead > 5ms: Optimize (connection pooling, caching)
```

### Step 9: Refactor (BLUE Phase)
- Improve code structure
- Add error handling
- Add documentation (docstrings)
- Run tests again: `pytest -v`
- Verify tests still PASS

### Step 10: Verify Coverage
```bash
pytest --cov=backend --cov-report=term-missing
# Must show ≥ 85% coverage
```

### Step 11: Run Linting & Type Checking
```bash
ruff check backend/
mypy backend/
```

### Step 12: Run Security Scan
```bash
bandit -r backend/app/
# Must show no HIGH or CRITICAL issues
```

### Step 13: Update Documentation
- [x] Update `docs/api-design.md` (add rate limits to all endpoints)
- [x] Update `docs/infrastructure.md` (Redis setup)
- [x] Update `.env.example` (Redis configuration)

### Step 14: Commit Code
```bash
git add .
git commit -m "Implement F022: Rate Limiting

- Add slowapi rate limiting library
- Add Redis for distributed rate limit storage
- Implement per-IP limits for authentication endpoints
- Implement per-user limits for authenticated endpoints
- Add 429 error handler with retry information
- Add rate limit headers (X-RateLimit-*) to all responses
- Implement admin bypass with audit logging
- Add fail-open behavior (Redis down = allow requests)
- Implement connection pooling for performance
- Add tests with 85%+ coverage
- Update API documentation with rate limits
- Add Redis to Docker Compose"
```

---

## 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

### Python/Backend Standards
- **Type hints required**: All function parameters and return types
- **Async/await**: Use async functions for I/O operations (Redis)
- **Error handling**: Use try/except, raise specific exceptions (RateLimitExceeded)
- **Logging**: Use structlog for all logging
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Docstrings**: Google-style docstrings for all public functions

### Example Rate Limiter Implementation

**backend/app/core/rate_limiter.py**:
```python
"""
Rate limiting module using slowapi and Redis

Provides per-IP and per-user rate limiting for API endpoints
"""
from typing import Callable
import ipaddress
import structlog
from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address
from redis.connection import ConnectionPool

from app.core.config import settings

logger = structlog.get_logger()

# Redis connection pool for performance
redis_pool = ConnectionPool(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    db=settings.REDIS_DB,
    max_connections=50,
    decode_responses=True
)

# Initialize rate limiter
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}",
    storage_options={"connection_pool": redis_pool},
    strategy="moving-window",  # More accurate than fixed-window
    enabled=settings.RATE_LIMIT_ENABLED,
)


def get_ip_address(request: Request) -> str:
    """
    Get client IP address from request, handling proxies

    Args:
        request: FastAPI request object

    Returns:
        Client IP address

    Notes:
        - Checks X-Forwarded-For header (behind reverse proxy)
        - Validates IP format to prevent spoofing
        - Falls back to request.client.host
    """
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        # Take first IP (client IP, before proxies)
        ip = forwarded.split(",")[0].strip()
        try:
            # Validate IP format
            ipaddress.ip_address(ip)
            return ip
        except ValueError:
            logger.warning("invalid_forwarded_ip", ip=ip)
            return request.client.host

    return request.client.host


def get_user_id(request: Request) -> str:
    """
    Get authenticated user ID from request for per-user rate limiting

    Args:
        request: FastAPI request object

    Returns:
        User identifier string (user:123 or ip:192.168.1.1)

    Notes:
        - Returns user:ID for authenticated requests
        - Falls back to ip:ADDRESS for unauthenticated requests
        - Ensures separate rate limits per user
    """
    user = getattr(request.state, "user", None)
    if user:
        return f"user:{user.id}"

    # Fallback to IP for unauthenticated requests
    return f"ip:{get_ip_address(request)}"


def admin_bypass_rate_limit(request: Request) -> bool:
    """
    Check if user is admin and rate limit bypass is enabled

    Args:
        request: FastAPI request object

    Returns:
        True if user can bypass rate limits, False otherwise

    Notes:
        - Only works if RATE_LIMIT_ADMIN_BYPASS=true
        - Logs all bypass usage for audit trail
        - Allows admins to perform maintenance without limits
    """
    if not settings.RATE_LIMIT_ADMIN_BYPASS:
        return False

    user = getattr(request.state, "user", None)
    if user and user.is_admin:
        logger.info(
            "rate_limit_admin_bypass",
            user_id=user.id,
            path=request.url.path
        )
        return True

    return False
```

**Custom 429 Error Handler**:
```python
# backend/app/core/exceptions.py
from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
import structlog

logger = structlog.get_logger()


async def rate_limit_error_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    """
    Custom handler for rate limit exceeded errors

    Args:
        request: FastAPI request object
        exc: RateLimitExceeded exception

    Returns:
        JSONResponse with 429 status and retry information

    Notes:
        - Logs all rate limit violations for monitoring
        - Returns clear error message with retry-after time
        - Includes rate limit headers for client backoff
    """
    from app.core.rate_limiter import get_ip_address

    logger.warning(
        "rate_limit_exceeded",
        path=request.url.path,
        ip=get_ip_address(request),
        user_id=getattr(request.state, "user", None),
        limit=exc.detail
    )

    return JSONResponse(
        status_code=429,
        content={
            "detail": f"Rate limit exceeded: {exc.detail}. Try again in {exc.retry_after} seconds.",
            "retry_after": exc.retry_after,
            "limit": exc.detail,
            "type": "rate_limit_error"
        },
        headers={
            "Retry-After": str(exc.retry_after),
            "X-RateLimit-Limit": str(exc.limit),
            "X-RateLimit-Remaining": "0",
        }
    )
```

**Apply to Endpoints**:
```python
# backend/app/api/v1/auth.py
from app.core.rate_limiter import limiter, get_ip_address

@router.post("/login")
@limiter.limit("5/minute;20/hour", key_func=get_ip_address)
async def login(credentials: LoginRequest):
    """
    User login endpoint

    Rate Limits:
        - 5 requests per minute per IP
        - 20 requests per hour per IP

    Args:
        credentials: Login credentials (email, password)

    Returns:
        JWT access token and refresh token

    Raises:
        RateLimitExceeded: If rate limit exceeded
    """
    # Login implementation
    pass
```

---

## 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip Redis setup (rate limiting requires Redis)
- Hardcode Redis credentials (use environment variables)
- Skip performance testing (< 5ms overhead requirement)
- Use fixed-window strategy (use moving-window for accuracy)
- Skip fail-open implementation (Redis down should not break app)
- Apply same rate limit to all endpoints (different endpoints need different limits)
- Skip admin bypass logging (audit trail required)
- Skip IP validation (prevent spoofing)
- Use synchronous Redis client (must use async)
- Skip tests for concurrent requests

---

## 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F022-implementation-report.md`
**Template**: Use `docs/reports/template/Implementation-Report-Template.md`

**Report Must Include**:
- What was implemented (summary)
- Redis setup (Docker Compose, connection tested)
- slowapi integration (version, configuration)
- Rate limits applied (list all endpoints with limits)
- Performance test results (< 5ms overhead achieved?)
- Admin bypass implementation
- Fail-open behavior verified
- Test coverage achieved
- Any decisions made during implementation
- Any blockers or challenges encountered
- Deviations from design document (if any)

---

## 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - Rate limiter module (`backend/app/core/rate_limiter.py`)
   - Rate limit middleware (`backend/app/middleware/rate_limit_middleware.py`)
   - Custom 429 error handler
   - Rate limits applied to all endpoints
   - Admin bypass implementation
   - Redis Docker Compose service

2. **Documentation Updates**:
   - Updated `docs/api-design.md` (rate limits for all endpoints)
   - Updated `docs/infrastructure.md` (Redis setup)
   - Updated `.env.example` (Redis configuration)

3. **Performance Test Results**:
   - Performance test passing (< 5ms overhead)
   - Redis connection pool verified
   - Fail-open behavior verified

4. **Implementation Report**:
   - File: `docs/reports/F022-implementation-report.md`
   - Documents what was built and decisions made

5. **Verification Results**:
   - Test results: `pytest --cov` output
   - Linting results: `ruff check` output
   - Security scan: `bandit` output
   - Performance test results

---

## 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate)
✅ **Test coverage ≥ 85%**
✅ **No linting errors** (ruff, mypy clean)
✅ **No security issues** (bandit clean)
✅ **Performance overhead < 5ms** per request
✅ **Redis running** in Docker Compose
✅ **Redis connection tested** (manual test passed)
✅ **Rate limits applied** to all major endpoints
✅ **429 responses** include retry-after information
✅ **Rate limit headers** in all responses
✅ **Admin bypass works** and is logged
✅ **Fail-open works** (Redis down = allow requests)
✅ **API documentation updated** with rate limits
✅ **Implementation report complete**

---

## 10. If You Get Stuck

If you encounter blockers:

1. **Redis Connection Issues**:
   - Verify Redis running: `docker-compose ps | grep redis`
   - Test connection: `redis-cli ping`
   - Check Redis logs: `docker-compose logs redis`
   - Verify REDIS_HOST/REDIS_PORT in .env

2. **Performance Issues**:
   - Verify connection pooling configured
   - Check Redis latency: `redis-cli --latency`
   - Profile slow endpoints
   - Consider Redis tuning (maxmemory, eviction policy)

3. **Test Issues**:
   - Use fakeredis for tests (faster, isolated)
   - Mock time for rate limit window testing
   - Use pytest-asyncio for async tests

4. **Document the blocker** in implementation report
5. **Describe what you tried** to resolve it
6. **Ask specific questions** about the blocker
7. **Do not leave broken code** - ensure tests pass for what IS implemented
8. **Mark incomplete parts clearly** in the report

---

## Summary

**Your Task**: Implement F022 Rate Limiting following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Redis setup and connection tested
- ✅ slowapi library integrated
- ✅ Per-IP limits for auth endpoints (5/min login)
- ✅ Per-user limits for resource creation (10/day podcasts)
- ✅ Performance < 5ms overhead
- ✅ Fail-open behavior (Redis down = allow)
- ✅ Admin bypass with logging
- ✅ Rate limit headers in responses
- ✅ Tests before code (TDD)
- ✅ 85%+ test coverage
- ✅ API documentation updated
- ✅ Implementation report

**Success = Rate limits working + Performance < 5ms + All tests pass + All checklists complete**

Good luck! 🚀

---

**Prompt End**
