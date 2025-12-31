# Security Critical Issues Fix - Agent Prompts

**Reference**: `claudedocs/SECURITY_AUDIT_REPORT.md`
**Audit Date**: 2025-12-30
**Priority**: CRITICAL - Must fix before production launch

---

## Overview

This document contains copy-paste ready prompts for 3 AI agents to fix the CRITICAL security issues identified in the security audit. These can be run in parallel as they target separate files with no dependencies.

### Issues to Fix

| # | Issue | Severity | File(s) |
|---|-------|----------|---------|
| 1 | Default secrets not validated in production | CRITICAL | `backend/app/core/config.py` |
| 2 | No API-wide rate limiting | CRITICAL | `backend/app/main.py`, new rate limiting module |
| 3 | Login brute force not protected | CRITICAL | `backend/app/api/routes/auth.py`, new lockout service |

---

## Agent 1: Default Secrets Validation

### Prompt (Copy-Paste Ready)

```
Fix CRITICAL security issue: Default secrets are accepted in production mode.

**Problem**: The application uses default placeholder secrets (`your-secret-key-here-change-in-production`) that would be accepted even in production, creating a severe security vulnerability.

**File to Modify**: `/backend/app/core/config.py`

**Current Code** (lines 55, 123):
```python
SECRET_KEY: str = "your-secret-key-here-change-in-production"
NEXTAUTH_SECRET: str = "your-nextauth-secret-change-in-production-32chars"
```

**Requirements**:

1. Add Pydantic field validators for `SECRET_KEY` and `NEXTAUTH_SECRET` that:
   - In production (`ENVIRONMENT == "production"`), REJECT default placeholder values
   - In production, REQUIRE minimum 32 character length
   - In development/test modes, allow defaults for convenience
   - Provide clear error messages with generation instructions

2. The validator should check for these dangerous patterns:
   - Contains "change-in-production"
   - Contains "your-secret"
   - Contains "placeholder"
   - Length < 32 characters

3. Error message should include: `"Generate a secure secret with: openssl rand -hex 32"`

**Implementation Pattern**:
```python
from pydantic import field_validator
from pydantic_settings import SettingsConfigDict

@field_validator("SECRET_KEY", "NEXTAUTH_SECRET", mode="after")
@classmethod
def validate_production_secrets(cls, v: str, info) -> str:
    # Implementation here
```

**Testing Requirements**:
- Add unit tests in `backend/tests/unit/core/test_config.py`
- Test that defaults work in development
- Test that defaults fail in production
- Test that proper secrets pass in all environments
- Test minimum length requirement

**DO NOT**:
- Change the default values (they're useful for development)
- Break existing tests that use development mode
- Add any other changes beyond this security fix

**Reference**: Section 1.2 of `claudedocs/SECURITY_AUDIT_REPORT.md`
```

---

## Agent 2: API-Wide Rate Limiting

### Prompt (Copy-Paste Ready)

```
Fix CRITICAL security issue: No API-wide rate limiting exists.

**Problem**: The API has no global rate limiting, making it vulnerable to denial-of-service attacks and API abuse. Only specific endpoints (feedback, email verification) have rate limiting.

**Files to Create/Modify**:
1. `backend/app/middleware/rate_limiting.py` (NEW)
2. `backend/app/main.py` (MODIFY - add rate limiter)
3. `backend/pyproject.toml` or `requirements.txt` (ADD slowapi dependency)

**Requirements**:

1. Install and configure `slowapi` for rate limiting:
   ```bash
   pip install slowapi
   ```

2. Create rate limiting middleware with these tiers:
   - **Global default**: 100 requests/minute per IP
   - **Authentication endpoints** (`/api/v1/auth/*`): 10 requests/minute per IP
   - **Sensitive operations** (create podcast, generate episode): 20 requests/minute per user
   - **Public endpoints** (`/api/v1/public/*`): 60 requests/minute per IP

3. Key function should:
   - Use IP address for unauthenticated requests
   - Use user ID for authenticated requests (when available)
   - Handle X-Forwarded-For header for proxy scenarios

4. Rate limit response should:
   - Return HTTP 429 Too Many Requests
   - Include `Retry-After` header
   - Return JSON error body: `{"detail": "Rate limit exceeded. Try again in X seconds."}`

**Implementation Structure**:

```python
# backend/app/middleware/rate_limiting.py
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request
from starlette.responses import JSONResponse

def get_identifier(request: Request) -> str:
    """Get rate limit key - user_id if authenticated, IP otherwise."""
    # Check for authenticated user first
    # Fall back to IP address
    pass

limiter = Limiter(
    key_func=get_identifier,
    default_limits=["100/minute"],
    storage_uri="memory://",  # Use Redis in production: "redis://localhost:6379"
)

async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    # Return proper 429 response
    pass
```

```python
# In backend/app/main.py
from app.middleware.rate_limiting import limiter, rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
```

5. Apply specific limits to sensitive routes:
   ```python
   @router.post("/login")
   @limiter.limit("10/minute")
   async def login(request: Request, ...):
   ```

**Testing Requirements**:
- Add unit tests in `backend/tests/unit/middleware/test_rate_limiting.py`
- Test that rate limits are enforced
- Test that 429 responses include proper headers
- Test IP-based and user-based limiting
- Add integration test that verifies limits work end-to-end

**Configuration**:
Add to `backend/app/core/config.py`:
```python
# Rate Limiting
RATE_LIMIT_ENABLED: bool = True
RATE_LIMIT_DEFAULT: str = "100/minute"
RATE_LIMIT_AUTH: str = "10/minute"
RATE_LIMIT_STORAGE: str = "memory://"  # Use redis:// in production
```

**DO NOT**:
- Remove existing endpoint-specific rate limiting (feedback, email verification)
- Break existing tests
- Add rate limiting to health check endpoints (`/health`, `/ready`)

**Reference**: Section 2.3 of `claudedocs/SECURITY_AUDIT_REPORT.md`
```

---

## Agent 3: Login Brute Force Protection

### Prompt (Copy-Paste Ready)

```
Fix CRITICAL security issue: Login endpoint lacks brute force protection.

**Problem**: The login endpoint has no protection against brute force attacks. An attacker can make unlimited login attempts to guess user passwords.

**Files to Create/Modify**:
1. `backend/app/services/login_attempt_service.py` (NEW)
2. `backend/app/api/routes/auth.py` (MODIFY - add lockout check)
3. `backend/app/models/login_attempt.py` (NEW - optional, for persistent tracking)

**Requirements**:

1. Create a login attempt tracking service that:
   - Tracks failed login attempts by email AND by IP address
   - Implements progressive lockout: 5 failed attempts = 15 min lockout
   - Clears attempt count on successful login
   - Uses in-memory cache (can upgrade to Redis later)

2. Lockout tiers:
   - 5 failed attempts: 15-minute lockout
   - 10 failed attempts: 1-hour lockout
   - 20 failed attempts: 24-hour lockout (requires admin unlock or email verification)

3. Track attempts by BOTH:
   - Email address (prevents attacks on single account)
   - IP address (prevents distributed attacks from same source)

4. The login endpoint should:
   - Check lockout status BEFORE password verification
   - Return generic error on lockout (don't reveal if account exists)
   - Log lockout events for security monitoring

**Implementation Structure**:

```python
# backend/app/services/login_attempt_service.py
from datetime import datetime, timedelta
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class LoginAttemptService:
    """Track and manage login attempts for brute force protection."""

    # In-memory storage (use Redis in production)
    _attempts: dict[str, list[datetime]] = {}
    _lockouts: dict[str, datetime] = {}

    LOCKOUT_THRESHOLDS = [
        (5, timedelta(minutes=15)),
        (10, timedelta(hours=1)),
        (20, timedelta(hours=24)),
    ]

    @classmethod
    def record_failed_attempt(cls, identifier: str) -> None:
        """Record a failed login attempt."""
        pass

    @classmethod
    def is_locked_out(cls, identifier: str) -> tuple[bool, Optional[int]]:
        """Check if identifier is locked out. Returns (is_locked, seconds_remaining)."""
        pass

    @classmethod
    def clear_attempts(cls, identifier: str) -> None:
        """Clear attempts after successful login."""
        pass

    @classmethod
    def get_remaining_attempts(cls, identifier: str) -> int:
        """Get remaining attempts before lockout."""
        pass
```

```python
# In backend/app/api/routes/auth.py - login endpoint
from app.services.login_attempt_service import LoginAttemptService

@router.post("/jwt/login")
async def login(...):
    client_ip = request.client.host

    # Check IP lockout
    is_locked, seconds = LoginAttemptService.is_locked_out(f"ip:{client_ip}")
    if is_locked:
        raise HTTPException(
            status_code=429,
            detail=f"Too many login attempts. Try again in {seconds} seconds.",
            headers={"Retry-After": str(seconds)}
        )

    # Check email lockout (after validating email format)
    is_locked, seconds = LoginAttemptService.is_locked_out(f"email:{email}")
    if is_locked:
        raise HTTPException(
            status_code=429,
            detail=f"Too many login attempts. Try again in {seconds} seconds.",
            headers={"Retry-After": str(seconds)}
        )

    # ... existing login logic ...

    # On failed login:
    LoginAttemptService.record_failed_attempt(f"ip:{client_ip}")
    LoginAttemptService.record_failed_attempt(f"email:{email}")

    # On successful login:
    LoginAttemptService.clear_attempts(f"ip:{client_ip}")
    LoginAttemptService.clear_attempts(f"email:{email}")
```

5. Add logging for security monitoring:
   ```python
   logger.warning(
       "login_lockout_triggered",
       extra={
           "identifier_type": "email" or "ip",
           "attempt_count": count,
           "lockout_duration_minutes": duration.total_seconds() / 60
       }
   )
   ```

**Testing Requirements**:
- Add unit tests in `backend/tests/unit/services/test_login_attempt_service.py`
- Test attempt counting
- Test lockout thresholds (5, 10, 20 attempts)
- Test lockout expiration
- Test clearing attempts on success
- Test both IP and email tracking
- Add integration test in `backend/tests/integration/api/test_auth_brute_force.py`

**Security Response Headers**:
On lockout, include:
```
HTTP/1.1 429 Too Many Requests
Retry-After: 900
Content-Type: application/json

{"detail": "Too many login attempts. Try again in 900 seconds."}
```

**DO NOT**:
- Reveal whether an email exists in lockout messages
- Store plaintext passwords or email addresses in logs
- Break existing authentication tests
- Remove or modify existing auth logic beyond adding lockout checks

**Reference**: Section 2.3 of `claudedocs/SECURITY_AUDIT_REPORT.md`
```

---

## Execution Instructions

### Running Agents in Parallel

1. **Open 3 terminal windows** or use Claude Code's parallel task feature
2. **Copy each prompt** into a separate Claude Code session
3. **Each agent works independently** - no dependencies between them
4. **Verify after completion**:
   - Run `ruff check backend/` for linting
   - Run `mypy backend/` for type checking
   - Run `pytest backend/tests/unit/` for unit tests

### Post-Fix Verification

After all 3 agents complete, verify the fixes:

```bash
# 1. Test secret validation
ENVIRONMENT=production SECRET_KEY="short" python -c "from app.core.config import settings"
# Should fail with validation error

# 2. Test rate limiting
# Start server and run:
for i in {1..150}; do curl -s http://localhost:8000/api/v1/health; done
# Should see 429 responses after 100 requests

# 3. Test brute force protection
for i in {1..6}; do
  curl -X POST http://localhost:8000/api/v1/auth/jwt/login \
    -H "Content-Type: application/json" \
    -d '{"email": "test@test.com", "password": "wrong"}'
done
# 6th attempt should return 429 with Retry-After header
```

### Update Security Checklist

After fixes are verified, update `claudedocs/SECURITY_AUDIT_REPORT.md`:

```markdown
### CRITICAL (Must Fix Before Launch)

- [x] Add production validation for SECRET_KEY and NEXTAUTH_SECRET to reject defaults
- [x] Implement API-wide rate limiting using slowapi
- [x] Add brute force protection for login endpoint (account lockout)
```

---

## Files Created/Modified Summary

| Agent | New Files | Modified Files |
|-------|-----------|----------------|
| 1 | - | `backend/app/core/config.py`, `backend/tests/unit/core/test_config.py` |
| 2 | `backend/app/middleware/rate_limiting.py`, `backend/tests/unit/middleware/test_rate_limiting.py` | `backend/app/main.py`, `backend/pyproject.toml` |
| 3 | `backend/app/services/login_attempt_service.py`, `backend/tests/unit/services/test_login_attempt_service.py`, `backend/tests/integration/api/test_auth_brute_force.py` | `backend/app/api/routes/auth.py` |

---

**Document Version**: 1.0
**Created**: 2025-12-30
**Author**: Claude Code
**Status**: Ready for agent execution
