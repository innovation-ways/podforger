# Code Review Prompt: F045-Part1 - Spotify Integration: OAuth & Database Foundation

**Feature ID**: F045-Part1
**Type**: Code Review
**Target Agent**: Code Reviewer Agent
**Prerequisites**: Implementation complete, all tests passing

---

## Review Objective

You are conducting a **comprehensive code review** of the Spotify OAuth & Database Foundation implementation (F045-Part1). Your goal is to identify **security vulnerabilities**, **performance issues**, **code quality problems**, and **compliance gaps** before this code reaches production.

**Critical Focus Areas**:
1. **Security**: Token encryption, CSRF protection, subscription enforcement
2. **TDD Compliance**: Test coverage ≥ 85%, tests written before implementation
3. **Performance**: OAuth flow latency, database query optimization
4. **Code Quality**: Clean code, proper error handling, logging
5. **Database Integrity**: Schema correctness, constraints, indexes

---

## Review Process - 7 Stages

### Stage 1: Security Review (CRITICAL)

**OAuth Security**:
- [ ] CSRF state parameter generated with `secrets.token_hex(32)` (256-bit)
- [ ] State stored in Redis with 10-minute TTL (no longer)
- [ ] State validated on callback before processing code
- [ ] State deleted after use (one-time use only)
- [ ] Redirect URI validation (matches registered URI exactly)

**Token Encryption**:
- [ ] Access tokens encrypted with Fernet before database storage
- [ ] Refresh tokens encrypted with Fernet before database storage
- [ ] Encryption key loaded from environment variable (never hardcoded)
- [ ] Encryption key is 32-byte Fernet-compatible key
- [ ] Tokens never appear in logs (search for token values in log statements)
- [ ] Tokens never returned in API responses
- [ ] Tokens never sent to frontend

**Subscription Enforcement**:
- [ ] Free tier users blocked at `/connect` endpoint
- [ ] Free tier users blocked at `/callback` endpoint (defense in depth)
- [ ] Subscription tier checked using `user.subscription_tier`
- [ ] Clear error message for free users with upgrade link

**SQL Injection Prevention**:
- [ ] All queries use SQLAlchemy ORM (no raw SQL)
- [ ] No string concatenation in database queries
- [ ] All user inputs parameterized
- [ ] Verify: `grep -r "text(.*format\|f\"" backend/app` returns ZERO results

**Authentication & Authorization**:
- [ ] All endpoints (except `/callback`) require authentication
- [ ] Podcast ownership verified before OAuth initiation
- [ ] User cannot connect another user's podcast to Spotify
- [ ] Admin-only endpoints protected (token refresh endpoint)

**Sensitive Data Logging**:
```bash
# Run these checks - ALL should return ZERO results
grep -ri "access_token" backend/app --include="*.py" | grep -i "log\|print"
grep -ri "refresh_token" backend/app --include="*.py" | grep -i "log\|print"
grep -ri "client_secret" backend/app --include="*.py" | grep -i "log\|print"
```

**Security Test Coverage**:
- [ ] CSRF attack prevented (test with invalid state)
- [ ] Token encryption validated
- [ ] Free tier enforcement tested
- [ ] Unauthorized access blocked (test with wrong user)

**CRITICAL**: If ANY security issue found, mark as **CRITICAL** severity. Implementation MUST NOT proceed until fixed.

---

### Stage 2: Test Coverage & TDD Compliance

**Coverage Requirements**:
```bash
# Run coverage report
pytest --cov=backend/app/services/spotify_oauth_service \
       --cov=backend/app/api/v1/integrations/spotify \
       --cov=backend/app/models/spotify_connection \
       --cov-report=html \
       --cov-report=term-missing \
       --cov-fail-under=85
```

- [ ] Overall coverage ≥ 85%
- [ ] All critical paths covered (OAuth flow, token refresh, encryption)
- [ ] Error conditions tested (network failures, invalid tokens, etc.)
- [ ] Edge cases tested (expired tokens, duplicate connections, etc.)

**TDD Compliance**:
- [ ] Tests written BEFORE implementation (verify git history or ask developer)
- [ ] RED-GREEN-REFACTOR workflow followed
- [ ] No tests skipped (`@pytest.mark.skip`)
- [ ] No tests disabled
- [ ] All tests passing (100% pass rate)

**Test Quality**:
- [ ] Test names descriptive (e.g., `test_oauth_blocks_free_tier_users`)
- [ ] Tests isolated (no interdependencies)
- [ ] Tests use factories/fixtures (no hardcoded data)
- [ ] Integration tests cover end-to-end flows
- [ ] Security tests cover attack scenarios

**Missing Test Coverage** (check these are tested):
- [ ] OAuth state expired (> 10 minutes)
- [ ] Spotify API timeout
- [ ] Invalid authorization code
- [ ] User denies access on Spotify consent screen
- [ ] Refresh token expired
- [ ] Duplicate connection attempt
- [ ] Non-owner tries to connect podcast
- [ ] Encryption key missing from environment

---

### Stage 3: Database Schema Review

**Schema Correctness**:
- [ ] All 3 tables created (`spotify_connections`, `spotify_distribution_jobs`, `spotify_webhook_events`)
- [ ] Column types match design doc exactly
- [ ] Foreign keys defined with `ON DELETE CASCADE`
- [ ] Unique constraints applied (`unique_podcast_spotify`)
- [ ] Check constraints applied (status values)
- [ ] Indexes created on:
  - [ ] `user_id`
  - [ ] `podcast_id`
  - [ ] `status`
  - [ ] `token_expires_at` (partial index where status='active')

**Migration Quality**:
- [ ] Migration reversible (`downgrade()` function works)
- [ ] Migration idempotent (can run multiple times safely)
- [ ] Migration tested (upgrade + downgrade)
- [ ] No data loss on downgrade (acceptable for new tables)

**Data Integrity**:
- [ ] Cascade deletes configured (user/podcast deletion)
- [ ] Default values set appropriately
- [ ] Timestamps auto-populated (`created_at`, `updated_at`)
- [ ] `updated_at` updates on row modification

**Performance**:
- [ ] Indexes on foreign keys (user_id, podcast_id)
- [ ] Indexes on frequent query columns (status, token_expires_at)
- [ ] Partial index for active token expiry lookups

---

### Stage 4: API Design Review

**Endpoint Correctness**:
- [ ] 5 endpoints implemented:
  - [ ] `GET /api/v1/integrations/spotify/connect`
  - [ ] `GET /api/v1/integrations/spotify/callback`
  - [ ] `GET /api/v1/integrations/spotify/{podcast_id}/status`
  - [ ] `POST /api/v1/integrations/spotify/{podcast_id}/disconnect`
  - [ ] `POST /api/v1/integrations/spotify/refresh-tokens`

**Request Validation**:
- [ ] All inputs validated with Pydantic schemas
- [ ] Required fields enforced
- [ ] Type validation (int, str, etc.)
- [ ] Query parameters validated

**Response Schemas**:
- [ ] Consistent response format (JSON)
- [ ] camelCase for frontend consumption (if using aliases)
- [ ] Error responses include `detail` and `type`
- [ ] HTTP status codes correct:
  - [ ] 302 for OAuth redirects
  - [ ] 200 for successful status queries
  - [ ] 403 for authorization failures
  - [ ] 404 for not found
  - [ ] 409 for conflicts (duplicate connection)

**Error Handling**:
- [ ] All exceptions caught and handled
- [ ] User-friendly error messages
- [ ] Error messages actionable (e.g., "upgrade your account")
- [ ] Errors logged with context (user_id, podcast_id)
- [ ] No stack traces exposed to frontend

---

### Stage 5: Code Quality Review

**Code Style**:
```bash
# Run linters
ruff check backend/app
mypy backend/app
bandit -r backend/app
```

- [ ] No ruff errors
- [ ] No mypy type errors
- [ ] No bandit security warnings
- [ ] Code formatted with black/ruff format

**Clean Code Principles**:
- [ ] Functions do one thing (Single Responsibility)
- [ ] Function names descriptive (e.g., `_exchange_code_for_tokens()`)
- [ ] No magic numbers (use constants)
- [ ] No deeply nested code (max 3 levels)
- [ ] No long functions (max 50 lines)
- [ ] No duplicate code (DRY principle)

**Documentation**:
- [ ] All public functions have docstrings (Google style)
- [ ] Docstrings include:
  - [ ] Purpose
  - [ ] Args with types
  - [ ] Returns with type
  - [ ] Raises (exceptions)
  - [ ] Example (for complex functions)
- [ ] Inline comments for complex logic only
- [ ] No commented-out code

**Error Handling**:
- [ ] Try-except blocks used appropriately
- [ ] Specific exceptions caught (not bare `except`)
- [ ] Exceptions logged with context
- [ ] Exceptions re-raised or converted to HTTP exceptions
- [ ] No silent failures

**Logging**:
- [ ] Structured logging with structlog
- [ ] Log levels appropriate (INFO, WARNING, ERROR)
- [ ] Security events logged (OAuth success/failure)
- [ ] No sensitive data in logs (tokens, secrets)
- [ ] Log messages actionable

---

### Stage 6: Performance Review

**Performance Targets** (from design doc):
- OAuth initiation: < 200ms (P95)
- OAuth callback: < 1.5s (P95)
- Token refresh: < 500ms per connection (P95)
- Connection status query: < 50ms (P95)
- Encryption overhead: < 10ms (P95)

**Database Performance**:
- [ ] Queries use indexes (check `EXPLAIN ANALYZE`)
- [ ] No N+1 queries
- [ ] Batch operations where possible (token refresh)
- [ ] Connection pooling configured

**API Performance**:
- [ ] Async/await used throughout (no blocking I/O)
- [ ] HTTP client connection pooling (`httpx.AsyncClient`)
- [ ] Spotify API calls have timeouts (5-10 seconds)
- [ ] Redis operations have timeouts

**Caching**:
- [ ] OAuth state cached in Redis (not database)
- [ ] Connection status can be cached (optional, Part 4)

**Performance Testing**:
```bash
# Run performance tests
pytest backend/tests/performance/test_spotify_oauth_performance.py
```

- [ ] Performance tests exist
- [ ] Performance tests pass
- [ ] Latency targets met

---

### Stage 7: Integration & Documentation Review

**Integration Points**:
- [ ] Router registered in main app (`app.include_router`)
- [ ] Dependencies injected correctly (`get_db`, `get_redis`, `get_current_user`)
- [ ] Background task scheduled (APScheduler)
- [ ] Configuration loaded from environment variables

**Environment Variables**:
```bash
# Verify all required variables in .env.example
SPOTIFY_CLIENT_ID
SPOTIFY_CLIENT_SECRET
SPOTIFY_REDIRECT_URI
SPOTIFY_TOKEN_ENCRYPTION_KEY
```

- [ ] All variables documented in `.env.example`
- [ ] Variables loaded in `config.py`
- [ ] Variables validated on startup (not None)

**Documentation Updates**:
- [ ] `docs/db_datamodel.md` updated with 3 new tables
- [ ] `docs/api-design.md` updated with 5 new endpoints
- [ ] `.env.example` updated with Spotify configuration
- [ ] `README.md` updated with Spotify setup instructions

**Dependency Management**:
- [ ] New dependencies added to `pyproject.toml`:
  - [ ] `cryptography` (for Fernet encryption)
  - [ ] `httpx` (for async Spotify API calls)
- [ ] Dependencies pinned with versions
- [ ] Dependencies installed and tested

---

## Review Severity Levels

Use these severity levels when reporting issues:

**CRITICAL** (Block deployment):
- Security vulnerabilities
- Data loss risks
- Authentication bypass
- SQL injection
- Unencrypted tokens

**HIGH** (Must fix before merge):
- Test coverage < 85%
- Missing error handling
- Performance issues (not meeting targets)
- Missing database indexes
- Unhandled edge cases

**MEDIUM** (Should fix):
- Code quality issues
- Missing documentation
- Suboptimal code (but functional)
- Inconsistent naming
- Missing type hints

**LOW** (Nice to have):
- Code style inconsistencies
- Minor optimizations
- Redundant code
- Verbose logging

---

## Review Checklist Summary

**Before approving this code review, ALL items must be checked**:

### Security (CRITICAL)
- [ ] Token encryption verified
- [ ] CSRF protection verified
- [ ] Subscription enforcement verified
- [ ] No sensitive data in logs
- [ ] All security tests passing

### Tests
- [ ] Coverage ≥ 85%
- [ ] All tests passing
- [ ] TDD workflow followed
- [ ] Critical paths tested

### Database
- [ ] Schema correct
- [ ] Migration tested
- [ ] Indexes created
- [ ] Constraints enforced

### API
- [ ] 5 endpoints implemented
- [ ] Error handling correct
- [ ] Response schemas consistent

### Code Quality
- [ ] No linting errors
- [ ] Docstrings present
- [ ] Error handling robust
- [ ] Logging appropriate

### Performance
- [ ] Latency targets met
- [ ] Queries optimized
- [ ] Async/await used

### Documentation
- [ ] Database docs updated
- [ ] API docs updated
- [ ] .env.example updated

---

## Review Report Template

Use this template for your review report:

```markdown
# Code Review Report: F045-Part1 - Spotify OAuth & Database

## Review Summary
- **Reviewer**: [Your name]
- **Date**: [Date]
- **Commit**: [Git commit hash]
- **Overall Status**: ✅ APPROVED / ⚠️ NEEDS CHANGES / ❌ REJECTED

## Severity Breakdown
- **CRITICAL**: [count]
- **HIGH**: [count]
- **MEDIUM**: [count]
- **LOW**: [count]

## Issues Found

### CRITICAL Issues
1. [Issue description]
   - **File**: `backend/app/services/spotify_oauth_service.py:42`
   - **Impact**: [Security/Data loss/etc.]
   - **Fix**: [How to fix]

### HIGH Issues
1. [Issue description]
   - **File**: [file path]
   - **Fix**: [How to fix]

### MEDIUM Issues
[... list issues ...]

### LOW Issues
[... list issues ...]

## Test Coverage Report
- **Overall**: [X]%
- **Models**: [X]%
- **Services**: [X]%
- **API**: [X]%
- **Status**: ✅ PASS / ❌ FAIL (must be ≥ 85%)

## Performance Report
- **OAuth initiation**: [X]ms (target < 200ms)
- **OAuth callback**: [X]s (target < 1.5s)
- **Token refresh**: [X]ms (target < 500ms)
- **Status**: ✅ PASS / ❌ FAIL

## Security Audit
- [✅/❌] Token encryption
- [✅/❌] CSRF protection
- [✅/❌] Subscription enforcement
- [✅/❌] No tokens in logs
- [✅/❌] SQL injection prevention
- **Status**: ✅ PASS / ❌ FAIL

## Recommendations
1. [Recommendation for improvement]
2. [Recommendation for improvement]

## Final Verdict
[Detailed explanation of approval/rejection decision]

**Next Steps**: [What developer should do next]
```

---

## Questions During Review?

If you find something unclear or potentially problematic:
1. Mark as issue in review report
2. Request clarification from developer
3. Suggest specific fix or test case
4. Don't approve if uncertain - better safe than sorry

**Remember**: Your review protects PodForger users and data. Be thorough!
