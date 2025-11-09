# Code Review Prompt: F022 - Rate Limiting Implementation

**Feature ID**: F022
**Design Document**: `docs/design/F022-Rate-Limiting.md`
**Implementation Report**: `docs/reports/F022-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: Rate Limiting Implementation
**Design Document**: `docs/design/F022-Rate-Limiting.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [x] Design document: `docs/design/F022-Rate-Limiting.md`
- [x] Implementation report: `docs/reports/F022-implementation-report.md`
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/api-design.md` (verify rate limits documented)

**Understand**:
- What was supposed to be implemented?
- What was actually implemented (per implementation report)?
- What are the critical verification points?
- What are the acceptance criteria?

---

## 2. Review Process

You will review the code in **6 stages**, each with specific checklists and verification steps:

```
Stage 1: Database Changes Verification → N/A (no database changes)
Stage 2: API Endpoint Alignment → N/A (middleware only, no new endpoints)
Stage 3: TDD Compliance ⚠️ CRITICAL
Stage 4: Security Review ⚠️ HIGH
Stage 5: Code Quality Review 📊 MEDIUM
Stage 6: Performance Review ⚠️ CRITICAL (< 5ms overhead requirement)
```

For each stage, you will:
1. Run verification commands
2. Check against checklists
3. Document findings with severity levels
4. Make PASS/FAIL determination

---

## Stage 1: Database Changes Verification

**Status**: N/A (No database changes)

Rate limiting uses Redis for storage, not PostgreSQL. No Alembic migration required.

**Skip to Stage 2.**

---

## Stage 2: API Endpoint Alignment Verification

**Status**: N/A (No new endpoints)

Rate limiting is middleware applied to existing endpoints. No new API endpoints created.

**Skip to Stage 3.**

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Existence Verification

**Commands to Run**:
```bash
# Find all rate limiting test files
find backend/tests -name "*rate*" -o -name "*limit*"

# Count test cases
pytest --collect-only backend/tests/ | grep -i "rate\|limit"
```

**Checklist**:
- [ ] Test file exists: `backend/tests/unit/core/test_rate_limiter.py`
- [ ] Test file exists: `backend/tests/integration/test_rate_limiting_e2e.py`
- [ ] Tests cover:
  - Per-IP rate limits (login, register, password reset)
  - Per-user rate limits (podcast creation, episode generation)
  - Multiple limits on same endpoint (5/min AND 20/hour)
  - Rate limit reset after time window
  - Admin bypass
  - Different users have separate limits
  - Different IPs have separate limits
  - 429 error response format
  - Rate limit headers (X-RateLimit-*)
  - Retry-After header
  - Fail-open (Redis down = allow requests)
  - Concurrent requests counted correctly

**Critical Issues** (FAIL if any found):
- ❌ **No tests exist for rate limiting**
- ❌ **No tests for Redis integration**
- ❌ **No tests for fail-open behavior**
- ❌ **No tests for admin bypass**

---

### 3.2 Test Execution Verification

**Commands to Run**:
```bash
# Run all tests
cd backend
pytest -v

# Run rate limiting specific tests
pytest -v -k "rate"

# Check for skipped tests
pytest -v | grep "SKIPPED"

# Check for test failures
pytest -v | grep "FAILED"
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] No skipped tests (unless explicitly justified)
- [ ] No test failures
- [ ] Tests execute quickly (< 60 seconds total for rate limit tests)

**Critical Issues** (FAIL if any found):
- ❌ **Any tests failing**
- ❌ **Tests skipped without justification**

---

### 3.3 Test Coverage Verification

**Commands to Run**:
```bash
# Run coverage analysis
cd backend
pytest --cov=app/core/rate_limiter --cov-report=term-missing
pytest --cov=app/middleware/rate_limit_middleware --cov-report=term-missing

# Check overall coverage percentage
pytest --cov=backend --cov-report=term | grep "TOTAL"
```

**Checklist**:
- [ ] Rate limiter module coverage ≥ 85%
- [ ] Rate limit middleware coverage ≥ 85%
- [ ] Overall test coverage ≥ 85%
- [ ] Critical paths covered:
  - Per-IP rate limiting
  - Per-user rate limiting
  - Multiple limits (AND condition)
  - Rate limit reset
  - Admin bypass
  - Fail-open
  - 429 error response
  - Rate limit headers

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85%**
- ❌ **Rate limit reset not tested**
- ❌ **Fail-open not tested**
- ❌ **Admin bypass not tested**

**Coverage Analysis**:
- Rate Limiter Coverage: XX%
- Middleware Coverage: XX%
- Overall Coverage: XX%
- Uncovered Lines: [List files with uncovered lines]

---

### 3.4 Test Quality Review

**Manual Review**: Read test code for quality

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on each other)
- [ ] Tests use descriptive names:
  - `test_login_limited_5_requests_per_minute`
  - `test_podcast_creation_limited_10_per_day`
  - `test_rate_limit_resets_after_time_window`
  - `test_admin_can_bypass_rate_limits`
  - `test_redis_down_allows_requests_fail_open`
- [ ] Tests cover happy path AND error cases
- [ ] Mocks/fakes used appropriately (fakeredis for tests)
- [ ] No hardcoded values (use fixtures or constants)

**Medium Issues** (can defer):
- 🟡 **Tests don't follow AAA pattern**
- 🟡 **Test names not descriptive**
- 🟡 **Tests not isolated (order-dependent)**

---

### Stage 3 Summary

**TDD Compliance Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**Test Coverage**: XX%

---

## Stage 4: Security Review ⚠️ HIGH

### 4.1 Security Scan

**Commands to Run**:
```bash
# Run Bandit security scanner
cd backend
bandit -r app/ -f json -o bandit_report.json

# Show high/critical issues only
bandit -r app/ -ll
```

**Checklist**:
- [ ] Bandit scan executed
- [ ] No CRITICAL severity issues
- [ ] No HIGH severity issues
- [ ] Medium/Low issues documented and justified (if any)

**Critical Issues** (FAIL if any found):
- ❌ **Bandit reports CRITICAL severity issues**

**High Issues** (should fix):
- 🟠 **Bandit reports HIGH severity issues**

---

### 4.2 Redis Credentials Security ⚠️

**Commands to Run**:
```bash
# Search for hardcoded Redis credentials
rg "(redis.*password).*=.*['\"]" backend/ --iglob "!*.md"

# Check environment variable usage
rg "settings\.REDIS|os\.getenv\(.*REDIS" backend/

# Verify .env not committed
git log --all --full-history -- ".env"
```

**Checklist**:
- [ ] Redis host loaded from environment (settings.REDIS_HOST)
- [ ] Redis port loaded from environment (settings.REDIS_PORT)
- [ ] Redis password loaded from environment (settings.REDIS_PASSWORD)
- [ ] No hardcoded Redis credentials anywhere
- [ ] `.env` file NOT committed to git
- [ ] `.env.example` updated with Redis variables (placeholders only)

**Critical Issues** (FAIL if any found):
- ❌ **Hardcoded Redis password found**
- ❌ **Hardcoded Redis host/port found**
- ❌ **`.env` file committed to git with real credentials**

---

### 4.3 IP Spoofing Protection ⚠️

**Commands to Run**:
```bash
# Check IP address extraction
rg "def get_ip_address|X-Forwarded-For" backend/app/

# Verify IP validation
rg "ip_address\(|ipaddress" backend/app/
```

**Checklist**:
- [ ] X-Forwarded-For header validated (not blindly trusted)
- [ ] IP format validated (ipaddress.ip_address)
- [ ] Falls back to request.client.host if header invalid
- [ ] Logs suspicious IP addresses

**Critical Issues** (FAIL if any found):
- ❌ **X-Forwarded-For used without validation** (spoofing risk)
- ❌ **No IP format validation**

**High Issues** (should fix):
- 🟠 **No logging of invalid IPs**

---

### 4.4 Fail-Open Behavior ⚠️

**Commands to Run**:
```bash
# Check fail-open implementation
rg "RATE_LIMIT_FAIL_OPEN|ConnectionError" backend/app/

# Verify Redis error handling
rg "redis.*exception|ConnectionError" backend/app/
```

**Checklist**:
- [ ] Fail-open configured (RATE_LIMIT_FAIL_OPEN=true)
- [ ] Redis connection errors caught
- [ ] Requests allowed if Redis unavailable (when fail-open enabled)
- [ ] Redis errors logged

**Critical Issues** (FAIL if any found):
- ❌ **No fail-open implementation** (Redis down = app broken)
- ❌ **Redis errors not caught** (cascading failures)

**High Issues** (should fix):
- 🟠 **Redis errors not logged**

---

### 4.5 Admin Bypass Security ⚠️

**Commands to Run**:
```bash
# Check admin bypass implementation
rg "admin_bypass|ADMIN_BYPASS" backend/app/

# Verify audit logging
rg "rate_limit_admin_bypass" backend/app/
```

**Checklist**:
- [ ] Admin bypass is configurable (RATE_LIMIT_ADMIN_BYPASS)
- [ ] Admin bypass checks user.is_admin
- [ ] All admin bypass usage logged (audit trail)
- [ ] Admin bypass can be disabled (security requirement)

**Critical Issues** (FAIL if any found):
- ❌ **Admin bypass always enabled** (cannot be disabled)
- ❌ **Admin bypass not logged** (no audit trail)

**High Issues** (should fix):
- 🟠 **Admin bypass checks missing or weak**

---

### 4.6 Rate Limit Violations Logging

**Commands to Run**:
```bash
# Check rate limit violation logging
rg "rate_limit_exceeded|logger.*rate" backend/app/

# Verify structured logging
rg "structlog" backend/app/core/rate_limiter.py
```

**Checklist**:
- [ ] Rate limit violations logged
- [ ] Logs include: path, IP, user_id, limit
- [ ] Uses structlog (structured logging)
- [ ] No sensitive data in logs

**High Issues** (should fix):
- 🟠 **Rate limit violations not logged** (no monitoring)
- 🟠 **Logs include sensitive data** (passwords, tokens)

---

### Stage 4 Summary

**Security Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 5: Code Quality Review 📊 MEDIUM

### 5.1 Linting

**Commands to Run**:
```bash
# Run Ruff linter
cd backend
ruff check app/

# Run MyPy type checker
mypy app/
```

**Checklist**:
- [ ] Ruff check passes (no errors)
- [ ] MyPy check passes (no errors)
- [ ] Code follows PEP 8 style guidelines
- [ ] Type hints present on all functions

**Medium Issues** (can defer):
- 🟡 **Linting errors found**
- 🟡 **Type hints missing**

---

### 5.2 Code Structure

**Manual Review**: Examine rate limiter code organization

**Checklist**:
- [ ] Rate limiter in separate module (`app/core/rate_limiter.py`)
- [ ] Middleware in separate module (`app/middleware/rate_limit_middleware.py`)
- [ ] Redis configuration in settings (`app/core/config.py`)
- [ ] Functions are small and focused (< 50 lines ideally)
- [ ] No code duplication
- [ ] Clear separation of concerns (limiter/middleware/handlers)

**Medium Issues** (can defer):
- 🟡 **Code duplication found**
- 🟡 **Functions too long (> 100 lines)**
- 🟡 **Poor separation of concerns**

---

### 5.3 Documentation

**Manual Review**: Check code comments and docstrings

**Checklist**:
- [ ] Limiter class has docstring
- [ ] get_ip_address() has Google-style docstring
- [ ] get_user_id() has Google-style docstring
- [ ] admin_bypass_rate_limit() has docstring
- [ ] Complex Redis logic has explanatory comments
- [ ] No commented-out code
- [ ] No TODO comments in production code

**Medium Issues** (can defer):
- 🟡 **Missing docstrings**
- 🟡 **Commented-out code found**
- 🟡 **TODO comments in production code**

---

### Stage 5 Summary

**Code Quality Review Result**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Medium Issues Found**: [List any medium issues]

---

## Stage 6: Performance Review ⚠️ CRITICAL (< 5ms REQUIREMENT)

### 6.1 Redis Connection Pooling ⚠️

**Manual Review**: Check Redis connection setup

**Commands to Run**:
```bash
# Find Redis connection configuration
rg "ConnectionPool|redis.*pool" backend/app/

# Verify pool size
rg "max_connections" backend/app/
```

**Checklist**:
- [ ] Redis connection pool configured
- [ ] Pool size appropriate (50+ connections)
- [ ] Pool shared across requests (not created per request)
- [ ] decode_responses=True set (avoid decode overhead)

**Critical Issues** (FAIL if any found):
- ❌ **No connection pooling** (creates new connection per request)

**High Issues** (should fix):
- 🟠 **Pool size too small** (< 10 connections)
- 🟠 **Connection pool created per request** (memory leak)

---

### 6.2 Performance Overhead Test ⚠️ **CRITICAL**

**Commands to Run**:
```bash
# Run performance tests
cd backend
pytest tests/performance/test_rate_limiter_overhead.py -v

# Check implementation report for results
cat docs/reports/F022-implementation-report.md | grep -A 10 "Performance"
```

**Checklist**:
- [ ] Performance test exists
- [ ] Performance test passing
- [ ] Overhead < 5ms per request (CRITICAL REQUIREMENT)
- [ ] Test measured with realistic load (100+ requests)

**Critical Issues** (FAIL if any found):
- ❌ **No performance test** (cannot verify overhead)
- ❌ **Overhead ≥ 5ms** (exceeds requirement)

**High Issues** (should fix):
- 🟠 **Overhead 3-5ms** (acceptable but could be optimized)

---

### 6.3 Redis Performance

**Manual Review**: Check Redis usage patterns

**Commands to Run**:
```bash
# Check Redis operations per request
rg "redis\.|limiter\." backend/app/api/ -A 3

# Verify moving-window strategy
rg "strategy.*moving" backend/app/core/rate_limiter.py
```

**Checklist**:
- [ ] Uses moving-window strategy (more efficient than sliding)
- [ ] Single Redis operation per rate limit check (not multiple)
- [ ] TTL set on Redis keys (automatic cleanup)
- [ ] No unnecessary Redis operations

**High Issues** (should fix):
- 🟠 **Multiple Redis operations per request** (inefficient)
- 🟠 **No TTL on keys** (Redis memory grows indefinitely)

**Medium Issues** (can defer):
- 🟡 **Using fixed-window instead of moving-window** (less accurate)

---

### 6.4 Redis Availability Test

**Manual Review**: Test Redis failure scenarios

**Commands to Run**:
```bash
# Stop Redis
docker-compose stop redis

# Try making request (should succeed if fail-open enabled)
curl http://localhost:8000/api/v1/podcasts

# Check logs for Redis error
docker-compose logs backend | grep -i redis

# Start Redis again
docker-compose start redis
```

**Checklist**:
- [ ] Requests succeed when Redis down (fail-open)
- [ ] Redis errors logged
- [ ] Application doesn't crash when Redis unavailable
- [ ] Rate limiting resumes when Redis restored

**Critical Issues** (FAIL if any found):
- ❌ **Application crashes when Redis down**
- ❌ **Requests fail when Redis down** (no fail-open)

**High Issues** (should fix):
- 🟠 **No logging when Redis down**

---

### Stage 6 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Performance Overhead**: XX ms (target: < 5ms)

**Critical Performance Issues**: [List if overhead ≥ 5ms]

---

## Final Review Decision

### Review Summary

**Stage 1: Database Changes**: N/A (No database changes)

**Stage 2: API Alignment**: N/A (No new endpoints)

**Stage 3: TDD Compliance**: [ ] PASS  [ ] FAIL

**Stage 4: Security**: [ ] PASS  [ ] FAIL

**Stage 5: Code Quality**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Stage 6: Performance**: [ ] PASS  [ ] FAIL (< 5ms requirement)

---

### Issues Found

**CRITICAL Issues** (must fix before merge):
1. [Issue description]
2. [Issue description]

**HIGH Issues** (should fix before merge):
1. [Issue description]
2. [Issue description]

**MEDIUM Issues** (can defer to follow-up):
1. [Issue description]
2. [Issue description]

**LOW Issues** (nice to have):
1. [Issue description]
2. [Issue description]

---

### PASS/FAIL Decision

**Decision Criteria**:
- **PASS**: Zero CRITICAL issues + Zero HIGH issues + Performance < 5ms
- **FAIL**: Any CRITICAL or unresolved HIGH issues OR performance ≥ 5ms

**FINAL DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

**Justification**: [Explain why PASS or FAIL]

---

## Output: Code Review Report

Generate a comprehensive code review report:

**File**: `docs/reports/F022-code-review-report.md`
**Template**: Use `docs/reports/template/Code-Review-Report-Template.md`

**Report Must Include**:
- Review summary (all stages)
- Issues found (categorized by severity)
- PASS/FAIL decision
- Performance test results (overhead measurement)
- Redis setup verification
- Recommendations for next steps
- Verification commands used
- Test coverage results
- Security scan results

---

## If Review FAILS

If the review results in **FAIL**, the most likely issues for F022 are:

**Common F022 Failures**:
1. **Redis not configured** → Rate limiting not working
2. **No connection pooling** → Poor performance (> 5ms overhead)
3. **No fail-open** → App breaks when Redis down
4. **IP validation missing** → Spoofing vulnerability
5. **Admin bypass not logged** → No audit trail
6. **Performance > 5ms** → Exceeds requirement

**Next Steps**:
1. **Launch Fixer Agent** to resolve CRITICAL and HIGH issues
2. **Provide Code Review Report** to Fixer Agent
3. **Re-run Code Review** after fixes are applied

---

## If Review PASSES

If the review results in **PASS**:

1. **Generate Final Code Review Report** with PASS status
2. **Code is ready for merge** (pending human approval if needed)
3. **Rate limiting is live** - monitor for violations
4. **Monitor Redis** for first few days (memory usage, latency)

---

**Review Prompt End**
