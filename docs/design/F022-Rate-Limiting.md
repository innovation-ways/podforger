# Design Document: F022 - Rate Limiting Implementation

**Feature ID**: F022
**Feature Name**: Rate Limiting Implementation
**Priority**: HIGH
**Effort Estimate**: Medium (2-3 days)
**Dependencies**: F020 (Complete Phase 2 API Integration)
**Phase**: 2 Completion
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Implement comprehensive API rate limiting to prevent abuse, protect server resources, ensure fair usage across all users, and maintain system stability under high load.

### 1.2 Problem Statement

**Current State**:
- Backend has 197 API endpoints with NO rate limiting
- Vulnerable to brute-force attacks (login, password reset)
- Vulnerable to resource exhaustion (create many podcasts)
- No protection against DDoS or bot activity
- No fair usage enforcement
- Potential for abuse of free tier

**Consequences Without Rate Limiting**:
1. **Security Risk**: Brute-force password attacks unlimited
2. **Resource Abuse**: Single user could create 1000s of podcasts
3. **Cost Risk**: Unlimited LLM API calls → unexpected bills
4. **Performance**: Server overwhelmed by rapid requests
5. **Unfair Usage**: Power users starve casual users of resources

### 1.3 Goals

**Primary Goals**:
- Protect authentication endpoints from brute-force attacks
- Prevent resource exhaustion (podcast/episode creation abuse)
- Ensure fair resource distribution across users
- Provide clear error responses with retry information
- Enable monitoring of rate limit violations

**Secondary Goals**:
- Admin bypass for testing and maintenance
- Configurable limits without code deployment
- Distributed rate limiting (multi-worker support)
- Performance overhead < 5ms per request

### 1.4 Non-Goals

- **Usage quota enforcement** (F046 - separate from rate limiting)
- **DDoS mitigation** (handled by Cloudflare/nginx upstream)
- **Payment tier limits** (F046 - tied to subscription tier)
- **Geographic blocking** (not required for MVP)

### 1.5 Success Criteria

✅ All public endpoints have appropriate rate limits
✅ Login attempts limited to prevent brute-force (5/min, 20/hour per IP)
✅ Registration limited to prevent bot signups (3/hour per IP)
✅ Users receive clear 429 responses with retry-after headers
✅ Rate limit headers in all responses (X-RateLimit-*)
✅ Admin users can bypass rate limits
✅ Rate limit violations logged for monitoring
✅ Redis-backed for distributed operation
✅ Performance overhead < 5ms per request
✅ Configurable limits via environment variables

---

## 2. Database Changes

### 2.1 New Tables

**No new database tables required.**

Rate limiting uses **Redis** for storage (in-memory, fast, distributed), not PostgreSQL.

### 2.2 Modified Tables

**No database table modifications required.**

### 2.3 Seed Data

**No seed data required** (rate limits configured via environment variables).

### 2.4 Migration Required

**No Alembic migration required** (no database schema changes).

---

## 3. API Changes

### 3.1 New Endpoints

**No new endpoints.** Rate limiting is middleware applied to existing endpoints.

### 3.2 Modified Endpoints

**All existing endpoints** will have rate limiting applied based on endpoint type.

### 3.3 Rate Limit Strategy

#### Unauthenticated Endpoints (Per-IP Limits)

| Endpoint | Rate Limit | Reason |
|----------|------------|--------|
| POST `/api/v1/auth/login` | 5/minute, 20/hour | Brute-force protection |
| POST `/api/v1/auth/register` | 3/hour | Bot signup prevention |
| POST `/api/v1/auth/forgot-password` | 3/hour | Abuse prevention |
| POST `/api/v1/auth/reset-password` | 3/hour | Abuse prevention |
| POST `/api/v1/auth/resend-verification` | 3/hour | F021 integration |
| GET `/api/v1/public/podcasts` | 100/minute | Public browsing (generous) |
| GET `/api/v1/public/episodes/{id}` | 100/minute | Public episode access |

#### Authenticated Endpoints (Per-User Limits)

| Endpoint Category | Rate Limit | Reason |
|-------------------|------------|--------|
| **Podcast Management** | | |
| POST `/api/v1/podcasts` | 10/day | Prevent spam podcasts |
| PATCH `/api/v1/podcasts/{id}` | 20/minute | Normal editing usage |
| DELETE `/api/v1/podcasts/{id}` | 20/minute | Normal deletion usage |
| **Episode Management** | | |
| POST `/api/v1/episodes/generate` | 50/day | Prevent excessive generation |
| GET `/api/v1/episodes` | 300/minute | High read limits |
| GET `/api/v1/episodes/{id}` | 300/minute | High read limits |
| **User Profile** | | |
| PATCH `/api/v1/users/me` | 20/minute | Profile updates |
| POST `/api/v1/users/change-password` | 5/hour | Security measure |
| **API Reads (General)** | 300/minute | Generous for normal usage |
| **API Writes (General)** | 60/minute | Standard write limit |

#### Admin Endpoints (Per-User Limits)

| Endpoint Category | Rate Limit | Reason |
|-------------------|------------|--------|
| Admin CRUD operations | 1000/minute | Very high (admin work) |
| Admin can bypass limits | Configurable | For maintenance |

### 3.4 Response Headers

All responses include rate limit headers:

```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 73
X-RateLimit-Reset: 1699564800
```

### 3.5 Error Response

When rate limit exceeded (HTTP 429):

```json
{
  "detail": "Rate limit exceeded: 5 requests per minute. Try again in 42 seconds.",
  "retry_after": 42,
  "limit": "5/minute",
  "type": "rate_limit_error"
}
```

Headers:
```http
HTTP/1.1 429 Too Many Requests
Content-Type: application/json
Retry-After: 42
X-RateLimit-Limit: 5
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1699564842
```

---

## 4. Seed Data Requirements

**Not applicable** (rate limits configured via environment variables, not database).

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ test coverage for rate limiting middleware and decorators.

### 5.2 Unit Tests

**File**: `backend/tests/unit/middleware/test_rate_limiter.py`

**Test Cases** (20+ tests):

1. **Basic Rate Limiting**:
   - `test_allows_requests_within_limit`
   - `test_blocks_requests_exceeding_limit`
   - `test_returns_429_when_limit_exceeded`
   - `test_includes_rate_limit_headers`
   - `test_includes_retry_after_in_response`

2. **Per-IP Limits (Unauthenticated)**:
   - `test_login_limited_5_per_minute`
   - `test_login_limited_20_per_hour`
   - `test_registration_limited_3_per_hour`
   - `test_password_reset_limited_3_per_hour`
   - `test_different_ips_have_separate_limits`

3. **Per-User Limits (Authenticated)**:
   - `test_podcast_creation_limited_10_per_day`
   - `test_episode_generation_limited_50_per_day`
   - `test_api_reads_limited_300_per_minute`
   - `test_different_users_have_separate_limits`

4. **Admin Bypass**:
   - `test_admin_can_bypass_rate_limits`
   - `test_admin_bypass_configurable`

5. **Edge Cases**:
   - `test_limit_resets_after_window`
   - `test_concurrent_requests_counted_correctly`
   - `test_redis_unavailable_allows_requests` (fail-open)
   - `test_rate_limit_headers_always_present`

### 5.3 Integration Tests

**File**: `backend/tests/integration/test_rate_limiting_e2e.py`

**Test Cases** (10+ tests):

1. `test_login_brute_force_blocked_after_5_attempts`
2. `test_registration_spam_blocked_after_3_per_hour`
3. `test_podcast_creation_blocked_after_10_per_day`
4. `test_rate_limit_error_message_includes_retry_time`
5. `test_authenticated_user_separate_limits_from_ip`
6. `test_admin_user_no_rate_limits`
7. `test_rate_limit_resets_after_time_window`
8. `test_multiple_workers_share_rate_limit_state` (Redis)
9. `test_rate_limit_headers_accurate`
10. `test_public_browsing_allows_100_per_minute`

### 5.4 Performance Tests

**File**: `backend/tests/performance/test_rate_limiter_overhead.py`

**Test Cases**:

1. `test_rate_limiter_overhead_less_than_5ms`
2. `test_redis_connection_pool_efficient`
3. `test_handles_1000_requests_per_second`

---

## 6. Security Considerations

### 6.1 Threat Mitigation

| Threat | Mitigation | Rate Limit |
|--------|------------|------------|
| **Brute-force password attack** | Limit login attempts per IP | 5/min, 20/hour |
| **Credential stuffing** | Same as above | 5/min, 20/hour |
| **Bot account creation** | Limit registration per IP | 3/hour |
| **Resource exhaustion** | Limit podcast/episode creation | 10/day, 50/day |
| **DDoS amplification** | Limit public endpoint access | 100/min |
| **API scraping** | Limit read requests | 300/min |

### 6.2 Security Best Practices

✅ **Fail-open**: If Redis unavailable, allow requests (with logging)
✅ **No sensitive data in logs**: Log only IP, user_id, endpoint
✅ **Admin bypass audited**: Log all admin bypass usage
✅ **Rate limit headers**: Always include (prevent client confusion)
✅ **Retry-After header**: Help clients implement backoff
✅ **IP detection**: Use X-Forwarded-For with validation (behind proxy)

### 6.3 Privacy Considerations

- IP addresses logged for rate limiting are **hashed** before storage
- Rate limit data **expires automatically** (no indefinite storage)
- Redis data **not backed up** (transient rate limit state only)
- Admin logs **include only user_id**, not full user data

---

## 7. Performance Considerations

### 7.1 Performance Requirements

| Metric | Target | Measurement |
|--------|--------|-------------|
| **Latency overhead** | < 5ms | Per request |
| **Redis response time** | < 2ms | P95 |
| **Memory usage (Redis)** | < 100MB | For 10K users |
| **Throughput** | > 1000 req/s | Load test |

### 7.2 Optimization Strategies

**1. Redis Connection Pooling**:
```python
# Use connection pool to avoid reconnection overhead
redis_pool = ConnectionPool(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    max_connections=50,
    decode_responses=True
)
redis_client = Redis(connection_pool=redis_pool)
```

**2. Efficient Key Structure**:
```
rate_limit:{endpoint}:{identifier}:{window}
Example: rate_limit:login:192.168.1.1:minute:1699564800
```

**3. Sliding Window Algorithm**:
- More accurate than fixed window
- Prevents burst at window boundaries
- Slightly higher Redis operations (acceptable tradeoff)

**4. Caching Rate Limit Info**:
- Cache limit configuration (avoid repeated env lookups)
- TTL on Redis keys (automatic cleanup)

### 7.3 Scalability

**Multi-Worker Support**:
- Redis ensures rate limits work across multiple workers
- No shared state in application memory
- Horizontally scalable (add more workers)

**Redis Clustering** (Future):
- If Redis becomes bottleneck, use Redis Cluster
- Not needed for MVP (single Redis instance sufficient for 10K users)

---

## 8. Implementation Plan

### 8.1 Phase 1: Core Rate Limiter (Day 1)

**Tasks**:
1. Install and configure slowapi library
2. Set up Redis connection with connection pooling
3. Implement rate limit decorator
4. Add rate limit headers to responses
5. Implement 429 error handler
6. Write unit tests (85%+ coverage)

**Deliverables**:
- `backend/app/core/rate_limiter.py` (core implementation)
- `backend/app/middleware/rate_limit_middleware.py`
- Redis configuration in settings
- Unit tests passing

### 8.2 Phase 2: Apply Limits to Endpoints (Day 2)

**Tasks**:
1. Apply per-IP limits to authentication endpoints
2. Apply per-user limits to authenticated endpoints
3. Configure different limits for reads vs writes
4. Implement admin bypass
5. Add rate limit logging
6. Write integration tests

**Deliverables**:
- All endpoints have rate limits applied
- Integration tests passing
- Rate limit configuration documented

### 8.3 Phase 3: Monitoring & Polish (Day 3)

**Tasks**:
1. Add Prometheus metrics for rate limit violations
2. Create admin dashboard view for rate limit stats
3. Document rate limits in docs/api-design.md
4. Performance testing (verify < 5ms overhead)
5. Update environment variable documentation
6. Create implementation report

**Deliverables**:
- Monitoring in place
- Documentation updated
- Performance validated
- Implementation report

---

## 9. Dependencies

### 9.1 External Dependencies

**Required**:
- **Redis 6.0+**: In-memory data store for rate limit state
- **slowapi**: FastAPI rate limiting library (built on flask-limiter)
- **redis-py**: Python Redis client

**Installation**:
```bash
pip install slowapi redis
```

**Docker Compose** (add Redis service):
```yaml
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
```

### 9.2 Configuration Requirements

**Environment Variables** (add to `.env`):
```bash
# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=  # Optional, leave empty for development

# Rate Limit Configuration
RATE_LIMIT_ENABLED=true
RATE_LIMIT_ADMIN_BYPASS=true
RATE_LIMIT_FAIL_OPEN=true  # Allow requests if Redis down

# Per-Endpoint Limits (optional overrides)
RATE_LIMIT_LOGIN_MINUTE=5
RATE_LIMIT_LOGIN_HOUR=20
RATE_LIMIT_REGISTER_HOUR=3
RATE_LIMIT_PODCAST_CREATE_DAY=10
RATE_LIMIT_EPISODE_GENERATE_DAY=50
```

### 9.3 Code Dependencies

**Depends On**:
- F020 (API Integration) - must be complete first
- FastAPI application structure
- Authentication system (get_current_user dependency)

**Blocks**:
- None (rate limiting is foundational security)

---

## 10. Rollback Plan

### 10.1 Rollback Triggers

**When to rollback**:
- Rate limiter causes > 10ms latency overhead
- Redis connection issues cause cascading failures
- Legitimate users blocked due to misconfigured limits
- Critical bug in rate limit logic

### 10.2 Rollback Procedure

**Quick Rollback** (Environment Variable):
```bash
# Disable rate limiting without code deployment
RATE_LIMIT_ENABLED=false
```

**Full Rollback** (Code):
1. Remove rate limit decorators from endpoints
2. Remove rate limit middleware
3. Redeploy application
4. Keep Redis running (no harm, just unused)

### 10.3 Rollback Testing

**Test Scenarios**:
1. Disable rate limiting → verify all endpoints work
2. Redis down + fail-open → verify requests succeed
3. Revert to previous deployment → verify functionality

---

## 11. Acceptance Criteria

### 11.1 Functional Acceptance

- [ ] Login endpoint limited to 5/minute, 20/hour per IP
- [ ] Registration endpoint limited to 3/hour per IP
- [ ] Password reset limited to 3/hour per IP
- [ ] Podcast creation limited to 10/day per user
- [ ] Episode generation limited to 50/day per user
- [ ] API reads limited to 300/minute per user
- [ ] Admin users can bypass all rate limits
- [ ] 429 responses include retry-after information
- [ ] Rate limit headers (X-RateLimit-*) in all responses
- [ ] Different IPs have separate rate limits
- [ ] Different users have separate rate limits
- [ ] Rate limits reset after time window

### 11.2 Technical Acceptance

- [ ] Test coverage ≥ 85%
- [ ] All tests passing (100% pass rate)
- [ ] No linting errors (ruff, mypy clean)
- [ ] No security issues (bandit clean)
- [ ] Performance overhead < 5ms per request
- [ ] Redis connection pooling configured
- [ ] Rate limit violations logged to structlog
- [ ] docs/api-design.md updated with rate limits

### 11.3 Security Acceptance

- [ ] Brute-force login attempts blocked after 5/minute
- [ ] Bot registrations blocked after 3/hour
- [ ] Resource exhaustion prevented (10 podcasts/day limit)
- [ ] IP spoofing protection (validate X-Forwarded-For)
- [ ] Fail-open implemented (Redis down = allow requests)
- [ ] Admin bypass audited (logged every time)

### 11.4 User Experience Acceptance

- [ ] Error messages clear and actionable
- [ ] Retry-after time accurate
- [ ] Legitimate users not impacted
- [ ] No false positives (normal usage not blocked)
- [ ] Rate limit headers help clients implement backoff

---

## 12. Definition of Done

**Feature F022 is considered DONE when**:

✅ **Implementation Complete**:
- slowapi integrated and configured
- Redis connected with connection pooling
- All endpoints have appropriate rate limits
- 429 error handler returns clear messages
- Rate limit headers in all responses
- Admin bypass implemented and tested

✅ **Tests Passing**:
- Unit tests written and passing (85%+ coverage)
- Integration tests written and passing
- Performance tests show < 5ms overhead
- All linting clean (ruff, mypy)
- Security scan clean (bandit)

✅ **Documentation Updated**:
- docs/api-design.md includes rate limits for all endpoints
- .env.example updated with Redis configuration
- Implementation report written

✅ **Production Ready**:
- Redis deployed (Docker Compose)
- Environment variables configured
- Rate limit violations monitored (Prometheus)
- Rollback plan tested and verified

✅ **Code Review PASSED**:
- Code review report generated
- Zero CRITICAL issues
- Zero HIGH issues
- Performance validated
- Security validated

---

## 13. References

- **slowapi Documentation**: https://github.com/laurentS/slowapi
- **Redis Documentation**: https://redis.io/docs/
- **OWASP Rate Limiting**: https://cheatsheetseries.owasp.org/cheatsheets/Denial_of_Service_Cheat_Sheet.html
- **FastAPI Middleware**: https://fastapi.tiangolo.com/tutorial/middleware/
- **docs/api-design.md**: API endpoint specifications
- **docs/infrastructure.md**: Redis deployment
- **F020 Design Document**: API Integration (dependency)
- **F021 Design Document**: Email Verification (uses rate limiting)

---

## 14. Open Questions

**Questions to resolve before implementation**:

1. ❓ **Redis hosting**: Self-hosted (Docker) or managed (Redis Cloud)?
   - **Recommendation**: Self-hosted for MVP, managed for production

2. ❓ **Rate limit per tier**: Should Pro users have higher limits?
   - **Recommendation**: Phase 1 = same limits for all, Phase 4 = tier-based limits

3. ❓ **Whitelist mechanism**: IP whitelist for partners/integrations?
   - **Recommendation**: Not needed for MVP, add in Phase 3 if needed

4. ❓ **Rate limit metrics**: Prometheus vs. custom dashboard?
   - **Recommendation**: Prometheus (integrates with existing observability)

5. ❓ **Geographic limits**: Different limits for different regions?
   - **Recommendation**: No, not needed for MVP

**Resolution Timeline**: Resolve before Phase 2 implementation starts.

---

**Document End**
