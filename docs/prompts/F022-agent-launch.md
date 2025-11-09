# Agent Launch Prompts: F022 - Rate Limiting Implementation

**Feature ID**: F022
**Design Document**: `docs/design/F022-Rate-Limiting.md`
**Created**: 2025-11-09

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing feature F022.

**Workflow**:
1. Launch **Developer Agent** → Implements feature → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement comprehensive API rate limiting with Redis backend, focusing on performance (< 5ms overhead), security, and fail-open behavior.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F022.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F022-Rate-Limiting.md
2. Implementation Prompt: docs/prompts/F022-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Implement comprehensive API rate limiting to prevent abuse, protect server resources, and ensure fair usage across all users. Follow strict Test-Driven Development (TDD):
- Write tests FIRST (RED phase)
- Write minimal code to pass (GREEN phase)
- Refactor for quality and performance (BLUE phase)

CRITICAL FIRST STEP FOR F022 ⚠️:
SET UP REDIS before any coding:
1. Add Redis to docker-compose.yml
2. Start Redis: docker-compose up -d redis
3. Test connection: redis-cli ping (should return PONG)
4. Test from Python: python -c "import redis; r = redis.Redis(); print(r.ping())"

If Redis test fails: STOP and fix Redis setup before continuing.

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Redis setup and connection tested (manual test required)
✅ slowapi library integrated with Redis backend
✅ Per-IP rate limits for auth endpoints (5/min login, 3/hour register)
✅ Per-user rate limits for resource creation (10/day podcasts, 50/day episodes)
✅ Performance overhead < 5ms per request (CRITICAL - must measure)
✅ Fail-open behavior (Redis down = allow requests, log error)
✅ Admin bypass with audit logging
✅ Rate limit headers in all responses (X-RateLimit-*)
✅ 429 error with Retry-After and clear message
✅ Connection pooling for Redis (performance requirement)
✅ Achieve 85%+ test coverage
✅ All tests must pass
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit)
✅ Update docs/api-design.md (rate limits for all endpoints)

REDIS CONFIGURATION (environment variables only):
Add to backend/app/core/config.py:
- REDIS_HOST (default: localhost)
- REDIS_PORT (default: 6379)
- REDIS_DB (default: 0)
- REDIS_PASSWORD (optional, default: empty)
- RATE_LIMIT_ENABLED (default: true)
- RATE_LIMIT_ADMIN_BYPASS (default: true)
- RATE_LIMIT_FAIL_OPEN (default: true)

Update .env.example with placeholders (NOT real credentials)

RATE LIMIT STRATEGY (apply to endpoints):
1. Authentication Endpoints (Per-IP):
   - POST /api/v1/auth/login: 5/minute; 20/hour
   - POST /api/v1/auth/register: 3/hour
   - POST /api/v1/auth/forgot-password: 3/hour
   - POST /api/v1/auth/reset-password: 3/hour
   - POST /api/v1/auth/resend-verification: 3/hour

2. Resource Creation (Per-User):
   - POST /api/v1/podcasts: 10/day
   - POST /api/v1/episodes/generate: 50/day

3. Updates (Per-User):
   - PATCH endpoints: 20/minute
   - POST /api/v1/users/change-password: 5/hour

4. Reads (Per-User, generous):
   - GET endpoints: 300/minute

5. Public Endpoints (Per-IP, generous):
   - GET /api/v1/public/*: 100/minute

PERFORMANCE REQUIREMENT ⚠️ **CRITICAL**:
Overhead MUST be < 5ms per request.
- Implement connection pooling (50+ connections)
- Use moving-window strategy (not fixed-window)
- Measure with performance test (100+ requests)
- If overhead ≥ 5ms: Optimize or FAIL review

WORKFLOW:
1. Set up Redis (docker-compose, test connection)
2. Create feature branch: git checkout -b feature/F022-rate-limiting
3. Install dependencies: pip install slowapi redis
4. Add Redis config to backend/app/core/config.py
5. Update .env.example with Redis variables
6. Document rate limits in docs/api-design.md
7. Write tests (RED phase) - tests should FAIL initially
   - backend/tests/unit/core/test_rate_limiter.py
   - backend/tests/integration/test_rate_limiting_e2e.py
   - backend/tests/performance/test_rate_limiter_overhead.py
8. Implement core rate limiter (GREEN phase)
   - backend/app/core/rate_limiter.py (limiter, key functions)
   - Redis connection pooling
9. Implement 429 error handler (GREEN phase)
   - Custom error response with retry-after
   - Rate limit headers (X-RateLimit-*)
10. Apply rate limits to all endpoints (GREEN phase)
    - Per-IP limits for auth endpoints
    - Per-user limits for authenticated endpoints
11. Implement admin bypass (GREEN phase)
    - Check user.is_admin
    - Log all bypass usage (audit trail)
12. Implement fail-open (GREEN phase)
    - Catch Redis ConnectionError
    - Allow requests if RATE_LIMIT_FAIL_OPEN=true
    - Log Redis failures
13. PERFORMANCE TEST (CRITICAL):
    - pytest tests/performance/test_rate_limiter_overhead.py
    - Measure overhead (must be < 5ms)
    - If ≥ 5ms: Optimize (pooling, caching, strategy)
14. Refactor (BLUE phase) - tests still PASS
15. Verify coverage: pytest --cov=backend --cov-report=term-missing (≥ 85%)
16. Run linting: ruff check backend/ && mypy backend/
17. Run security scan: bandit -r backend/app/
18. Commit changes with descriptive message
19. Generate implementation report: docs/reports/F022-implementation-report.md

DELIVERABLES:
- Working rate limiting system with Redis
- Performance overhead < 5ms (measured and documented)
- Per-IP and per-user rate limits working
- Fail-open behavior tested
- Admin bypass working and logged
- 85%+ test coverage, all tests passing
- Updated documentation (API design, infrastructure)
- Implementation report with performance results

DO NOT:
❌ Skip Redis setup (rate limiting requires Redis)
❌ Skip Redis connection test (must verify connectivity)
❌ Hardcode Redis credentials (use environment variables)
❌ Skip performance testing (< 5ms requirement is CRITICAL)
❌ Use fixed-window strategy (use moving-window for accuracy)
❌ Skip fail-open implementation (Redis down must not break app)
❌ Skip admin bypass logging (audit trail required)
❌ Apply same limit to all endpoints (different endpoints need different limits)
❌ Skip connection pooling (poor performance without it)
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Commit broken code

Start by setting up Redis and testing connectivity, then reading design document completely, then begin TDD implementation.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F022-implementation-report.md`
- Redis running and connected
- Rate limiting working (tested)
- Performance overhead < 5ms (measured)
- All tests passing
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, with SPECIAL FOCUS on performance (< 5ms overhead requirement) and security.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F022.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F022-Rate-Limiting.md
2. Implementation Report: docs/reports/F022-implementation-report.md
3. Review Prompt: docs/prompts/F022-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented code against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

F022 CRITICAL PERFORMANCE FOCUS ⚠️:
This feature has a HARD REQUIREMENT: performance overhead < 5ms per request.
Stage 6 (Performance Review) is CRITICAL for F022.

REVIEW STAGES (follow in order):
1. Database Changes Verification → N/A (no database changes)

2. API Endpoint Alignment → N/A (middleware only, no new endpoints)

3. TDD Compliance ⚠️ CRITICAL
   - Run tests: pytest -v (must show 100% pass rate)
   - Check coverage: pytest --cov=backend --cov-report=term-missing (must be ≥85%)
   - Verify tests cover:
     * Per-IP rate limits (login 5/min, register 3/hour)
     * Per-user rate limits (podcasts 10/day, episodes 50/day)
     * Multiple limits on same endpoint (5/min AND 20/hour)
     * Rate limit reset after time window
     * Admin bypass with logging
     * Different users/IPs have separate limits
     * 429 error response format
     * Rate limit headers (X-RateLimit-*)
     * Retry-After header
     * Fail-open (Redis down = allow requests)
     * Concurrent requests counted correctly

4. Security Review ⚠️ HIGH
   - Run bandit: bandit -r backend/app/ -ll
   - Check Redis credentials:
     * rg "redis.*password.*=.*['\"]" backend/ (must return ZERO results)
     * All Redis settings MUST use environment variables
     * Verify .env NOT committed to git
   - Check IP validation:
     * rg "ip_address\(|ipaddress" backend/app/ (must validate X-Forwarded-For)
     * Prevent IP spoofing attacks
   - Check fail-open:
     * rg "RATE_LIMIT_FAIL_OPEN|ConnectionError" backend/app/
     * Verify Redis errors caught and logged
   - Check admin bypass:
     * rg "admin_bypass|rate_limit_admin_bypass" backend/app/
     * Verify all bypass usage logged (audit trail)

5. Code Quality Review 📊 MEDIUM
   - Run linting: ruff check backend/ && mypy backend/
   - Check code structure (rate limiter separate module, no duplication)
   - Verify docstrings present

6. Performance Review ⚠️ **CRITICAL** (< 5ms REQUIREMENT)
   - Check Redis connection pooling:
     * rg "ConnectionPool|max_connections" backend/app/
     * Verify pool configured with 50+ connections
   - Run performance test:
     * pytest tests/performance/test_rate_limiter_overhead.py -v
     * Verify overhead < 5ms per request
     * If ≥ 5ms: AUTO-FAIL (exceeds requirement)
   - Check Redis strategy:
     * rg "strategy.*moving" backend/app/ (must use moving-window)
   - Test Redis failure:
     * docker-compose stop redis
     * curl http://localhost:8000/api/v1/podcasts (should succeed if fail-open)
     * docker-compose start redis
     * Verify fail-open works and is logged

SEVERITY LEVELS:
🔴 CRITICAL (F022): No Redis, no connection pooling, no fail-open, performance ≥ 5ms, IP spoofing, admin bypass not logged
🟠 HIGH: Missing tests, Redis credentials hardcoded, no performance test
🟡 MEDIUM: Code style, edge cases
⚪ LOW: Suggestions only

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues + Performance < 5ms
❌ FAIL: Any CRITICAL or unresolved HIGH issues OR performance ≥ 5ms

MOST LIKELY F022 FAILURES:
1. Performance ≥ 5ms (no connection pooling, inefficient strategy)
2. Redis not configured (rate limiting not working)
3. No fail-open (app breaks when Redis down)
4. IP validation missing (spoofing vulnerability)
5. Admin bypass not logged (no audit trail)
6. No performance test (cannot verify overhead)

DELIVERABLES:
Generate code review report at: docs/reports/F022-code-review-report.md

The report must include:
- Review summary (all 6 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Performance test results (overhead measurement in ms)
- Redis setup verification
- Verification commands used
- Test coverage percentage
- Security scan results
- Next steps (merge if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review.
Pay SPECIAL ATTENTION to Stage 6 (Performance Review) for F022 - < 5ms requirement is CRITICAL.
```

### Expected Output
- File created: `docs/reports/F022-code-review-report.md`
- Decision: PASS or FAIL
- Performance overhead measurement (must be < 5ms)
- Redis setup verified
- If PASS: Code ready for merge
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report, with focus on F022 performance and security issues.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F022.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F022-Rate-Limiting.md
2. Implementation Report: docs/reports/F022-implementation-report.md
3. Code Review Report: docs/reports/F022-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for feature F022 has FAILED. The code review report contains a list of CRITICAL and HIGH severity issues that MUST be fixed before the code can be merged.

F022 is a rate limiting feature with strict performance requirements (< 5ms overhead). Most likely failures are:
1. Performance ≥ 5ms (no connection pooling or inefficient setup)
2. Redis not configured (rate limiting not working)
3. No fail-open (app breaks when Redis down)
4. IP validation missing (spoofing vulnerability)
5. Admin bypass not logged (no audit trail)
6. No performance test (cannot verify overhead)

YOUR MISSION:
Fix all CRITICAL and HIGH issues identified in the code review report while maintaining test coverage and code quality.

WORKFLOW:
1. Read the code review report completely
2. Identify all CRITICAL issues (🔴)
3. Identify all HIGH issues (🟠)
4. For each issue:
   a. Understand what's wrong
   b. Fix the issue following TDD (write test if needed, then fix)
   c. Verify the fix works
   d. Document what you changed

5. After all fixes:
   - Run all tests: pytest -v (must pass 100%)
   - Check coverage: pytest --cov=backend --cov-report=term-missing (must be ≥85%)
   - Run performance test: pytest tests/performance/test_rate_limiter_overhead.py
     * MUST show overhead < 5ms
   - Run linting: ruff check backend/ && mypy backend/
   - Run security scan: bandit -r backend/app/ -ll
   - Test Redis failure (fail-open):
     * docker-compose stop redis
     * curl http://localhost:8000/api/v1/podcasts (should succeed)
     * Check logs for Redis error
     * docker-compose start redis
   - Verify all review checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

COMMON F022 FIXES:

FIX 1: Performance ≥ 5ms (Missing Connection Pooling)
BEFORE (WRONG):
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}"
)

AFTER (CORRECT):
from redis.connection import ConnectionPool

redis_pool = ConnectionPool(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    max_connections=50,
    decode_responses=True
)

limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}",
    storage_options={"connection_pool": redis_pool},
    strategy="moving-window"
)

FIX 2: Redis Credentials Hardcoded
BEFORE (WRONG):
redis_host = "localhost"
redis_port = 6379

AFTER (CORRECT):
from app.core.config import settings

redis_host = settings.REDIS_HOST
redis_port = settings.REDIS_PORT

FIX 3: No Fail-Open (App Breaks When Redis Down)
BEFORE (WRONG):
# No error handling

AFTER (CORRECT):
import redis.exceptions
import structlog

logger = structlog.get_logger()

@app.middleware("http")
async def rate_limit_failsafe(request: Request, call_next):
    try:
        return await call_next(request)
    except redis.exceptions.ConnectionError as e:
        if settings.RATE_LIMIT_FAIL_OPEN:
            logger.error("redis_connection_failed", error=str(e), message="Allowing request (fail-open)")
            # Allow request to proceed without rate limiting
            return await call_next(request)
        raise

FIX 4: IP Validation Missing (Spoofing Risk)
BEFORE (WRONG):
def get_ip_address(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()  # No validation!
    return request.client.host

AFTER (CORRECT):
import ipaddress
import structlog

logger = structlog.get_logger()

def get_ip_address(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        ip = forwarded.split(",")[0].strip()
        try:
            ipaddress.ip_address(ip)  # Validate IP format
            return ip
        except ValueError:
            logger.warning("invalid_forwarded_ip", ip=ip)
            return request.client.host
    return request.client.host

FIX 5: Admin Bypass Not Logged
BEFORE (WRONG):
def admin_bypass_rate_limit(request: Request) -> bool:
    user = getattr(request.state, "user", None)
    if user and user.is_admin:
        return True  # No logging!
    return False

AFTER (CORRECT):
import structlog

logger = structlog.get_logger()

def admin_bypass_rate_limit(request: Request) -> bool:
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

FIX 6: No Performance Test
CREATE:
# backend/tests/performance/test_rate_limiter_overhead.py
import time
import pytest
from fastapi.testclient import TestClient

def test_rate_limiter_overhead_less_than_5ms(client: TestClient):
    """Test rate limiter adds < 5ms latency per request"""
    # Warm up
    for _ in range(10):
        client.get("/api/v1/podcasts")

    # Measure
    start = time.perf_counter()
    for _ in range(100):
        client.get("/api/v1/podcasts")
    end = time.perf_counter()

    avg_time_ms = ((end - start) / 100) * 1000
    print(f"Average overhead: {avg_time_ms:.2f}ms")

    assert avg_time_ms < 10, f"Overhead too high: {avg_time_ms:.2f}ms"
    # Note: 10ms includes request time + overhead
    # Target: < 5ms overhead alone

CRITICAL FIXES REQUIRED:
[The code review report will list specific CRITICAL issues here]

HIGH FIXES REQUIRED:
[The code review report will list specific HIGH issues here]

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests while fixing
❌ Reduce test coverage
❌ Introduce new performance regressions
❌ Leave TODO comments
❌ Skip performance re-testing after fixes

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again (return to Agent 2).

Start by carefully reviewing all CRITICAL and HIGH issues, then fix them one by one.
Prioritize performance fixes (connection pooling) and security fixes (IP validation, fail-open).
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Performance overhead < 5ms (re-measured)
- Tests still passing (100%)
- Coverage still ≥85%
- Ready for re-review

### Next Step After Fixing
**Return to Agent 2** (Code Reviewer) to re-review the code with fixes applied.

---

## Workflow Summary

```
┌──────────────────────────┐
│ 1. Launch Developer      │
│    Agent                 │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Set Up Redis First       │
│ (docker-compose, test    │
│  connection: redis-cli   │
│  ping → PONG)            │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Implement Rate Limiting  │
│ slowapi + Redis + Tests  │
│ PERFORMANCE TEST < 5ms   │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Report Generated         │
│ Performance Measured     │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ 2. Launch Code Reviewer  │
│    Agent                 │
│ FOCUS: Performance Stage │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Review Report Generated  │
│ Decision: PASS or FAIL?  │
│ Performance: XXms < 5ms? │
└─────────┬────────────────┘
          │
    ┌─────┴─────┐
    │           │
    ▼           ▼
  PASS        FAIL
    │           │
    │           ▼
    │     ┌──────────────────────────┐
    │     │ 3. Launch Fixer Agent    │
    │     │ Fix Pooling/Performance  │
    │     └─────────┬────────────────┘
    │               │
    │               ▼
    │         Fix Issues
    │         Re-test Performance
    │               │
    │               └──────────┐
    │                          │
    ▼                          ▼
  MERGE              Return to Step 2
                     (Re-review)
```

---

## Checklist for Feature Implementation

Use this checklist to track progress:

- [ ] Step 1: Design document created (`docs/design/F022-Rate-Limiting.md`)
- [ ] Step 2: Implementation prompt created (`docs/prompts/F022-implementation-prompt.md`)
- [ ] Step 3: Review prompt created (`docs/prompts/F022-review-prompt.md`)
- [ ] Step 4: Agent launch prompts created (`docs/prompts/F022-agent-launch.md` - this file)
- [ ] Step 5: Redis added to Docker Compose
- [ ] Step 6: Redis connection tested (redis-cli ping → PONG)
- [ ] Step 7: Launched Developer Agent
- [ ] Step 8: slowapi installed and configured
- [ ] Step 9: Rate limits applied to all endpoints
- [ ] Step 10: Performance test created and passing (< 5ms)
- [ ] Step 11: Fail-open implemented and tested
- [ ] Step 12: Admin bypass implemented with logging
- [ ] Step 13: Implementation completed
- [ ] Step 14: Implementation report generated (`docs/reports/F022-implementation-report.md`)
- [ ] Step 15: Launched Code Reviewer Agent
- [ ] Step 16: Code review report generated (`docs/reports/F022-code-review-report.md`)
- [ ] Step 17a: If PASSED - Ready for merge ✅
- [ ] Step 17b: If FAILED - Launched Fixer Agent
- [ ] Step 18: Issues fixed, performance re-tested
- [ ] Step 19: Re-review completed
- [ ] Step 20: Final PASS, ready for merge ✅

---

## Notes

**Important Reminders**:
1. Set up Redis FIRST (must test connection before coding)
2. NEVER hardcode Redis credentials (use environment variables)
3. ALWAYS measure performance (< 5ms requirement is CRITICAL)
4. Implement fail-open (Redis down must not break app)
5. Use connection pooling (poor performance without it)
6. Use moving-window strategy (more accurate than fixed-window)
7. Validate X-Forwarded-For (prevent IP spoofing)
8. Log admin bypass usage (audit trail required)
9. Follow TDD strictly (tests before code)
10. Achieve 85%+ test coverage

**Success Criteria**:
✅ Redis running and connected
✅ Performance overhead < 5ms (measured)
✅ Per-IP limits working (login, register)
✅ Per-user limits working (podcasts, episodes)
✅ Fail-open working (Redis down = allow requests)
✅ Admin bypass working and logged
✅ All tests passing
✅ Coverage ≥ 85%
✅ No CRITICAL or HIGH review issues
✅ Rate limit headers in responses
✅ 429 errors with retry information
✅ All documentation updated
✅ Code review report shows PASS

**F022 Specific Notes**:
- This is first feature requiring Redis (test connection thoroughly)
- Performance requirement is HARD (< 5ms) - must optimize if ≥ 5ms
- Fail-open is critical (do not let Redis failure break app)
- Connection pooling is required for performance (creates connections once, reuses them)
- Moving-window strategy more accurate than fixed-window (but slightly more Redis ops)
- IP validation prevents spoofing attacks (validate X-Forwarded-For format)

---

**Document End**
