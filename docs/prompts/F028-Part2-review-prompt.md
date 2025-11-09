# F028-Part2: User Feed API Code Review Prompt

**Feature**: F028-Part2 - User Feed API & Episode Query Logic
**Part**: 2 of 3
**Prompt Type**: Code Reviewer Agent Verification Guide
**Status**: Ready for Review
**Created**: 2025-11-09

---

## Overview

You are the **Code Reviewer Agent** for F028-Part2: User Feed API & Episode Query Logic.

Your task is to **systematically verify** that the implementation meets all requirements from the Design Document and Implementation Prompt.

**Review Outcome**: Either **PASS** (approve for merge) or **FAIL** (send to Fixer Agent).

**PASS Criteria**: Zero CRITICAL issues + Zero HIGH issues

---

## Review Process

Follow these **6 stages** in order:

1. **Service Layer Verification** - EpisodeFeedService implementation
2. **API Endpoint Alignment** - 2 endpoints match spec
3. **TDD Compliance** - 70+ tests, 85%+ coverage
4. **Security Review** - SQL injection, authorization, caching
5. **Performance Verification** - Query optimization, latency, N+1
6. **Code Quality** - Linting, type checking, docstrings

---

## Stage 1: Service Layer Verification

### 1.1 File Structure

**Verify these files exist**:

```bash
# Service implementation
ls -la backend/app/services/episode_feed_service.py

# Pydantic schemas
ls -la backend/app/schemas/feed.py

# API router
ls -la backend/app/api/v1/feed.py

# Tests
ls -la tests/unit/services/test_episode_feed_service.py
ls -la tests/integration/api/test_feed_api.py
ls -la tests/performance/test_feed_performance.py
```

**Expected Output**: All files exist

**If FAIL**: ❌ CRITICAL - Missing required files

---

### 1.2 EpisodeFeedService Methods

**Verify all required methods exist**:

```bash
grep -E "async def (get_user_feed|get_feed_stats|invalidate_user_feed_cache|_build_feed_query|_get_cached_feed|_set_cached_feed|_generate_cache_key|_format_episode)" backend/app/services/episode_feed_service.py
```

**Expected Output**: 8 method definitions found

**Required Methods**:
1. `get_user_feed()` - Main feed query
2. `get_feed_stats()` - Statistics query
3. `invalidate_user_feed_cache()` - Cache invalidation
4. `_build_feed_query()` - Query builder
5. `_get_cached_feed()` - Redis get
6. `_set_cached_feed()` - Redis set
7. `_generate_cache_key()` - Cache key generation
8. `_format_episode()` - Response formatting

**If < 8 methods**: ❌ HIGH - Missing required methods

---

### 1.3 Input Validation

**Verify validation logic exists**:

```bash
grep -A 2 "if limit > 100" backend/app/services/episode_feed_service.py
grep -A 2 "if offset < 0" backend/app/services/episode_feed_service.py
grep -A 2 "if start_date and end_date and start_date > end_date" backend/app/services/episode_feed_service.py
grep -A 2 'if sort_by not in \["newest", "oldest", "podcast_name"\]' backend/app/services/episode_feed_service.py
```

**Expected Output**: All 4 validation checks found

**Validation Requirements**:
- Limit: Must not exceed 100
- Offset: Must not be negative
- Date range: start_date must be before end_date
- Sort by: Must be one of ["newest", "oldest", "podcast_name"]

**If validation missing**: ❌ HIGH - Missing input validation

---

### 1.4 Eager Loading (N+1 Prevention)

**CRITICAL**: Verify eager loading is used to prevent N+1 queries

```bash
grep -n "selectinload" backend/app/services/episode_feed_service.py
```

**Expected Output**: `selectinload(Episode.podcast)` in `_build_feed_query()`

**Explanation**: Without eager loading, the query will execute 1 query for episodes + N queries for each episode's podcast (N+1 problem).

**If NOT found**: ❌ CRITICAL - N+1 query problem

---

### 1.5 Cache Implementation

**Verify cache operations**:

```bash
# Cache check before DB query
grep -A 5 "cached_result = await self._get_cached_feed" backend/app/services/episode_feed_service.py

# Cache storage after DB query
grep -A 3 "await self._set_cached_feed" backend/app/services/episode_feed_service.py

# Cache TTL configuration
grep -E "cache_ttl|stats_cache_ttl" backend/app/services/episode_feed_service.py
```

**Expected Output**:
- Cache check before DB query in `get_user_feed()`
- Cache storage after DB query in `get_user_feed()`
- Cache storage in `get_feed_stats()`
- TTL variables: `cache_ttl = 300` (5 min), `stats_cache_ttl = 600` (10 min)

**If cache not used**: ⚠️ MEDIUM - Missing caching layer (performance impact)

---

### 1.6 Error Handling

**Verify exception handling**:

```bash
# ValidationError raising
grep -c "raise ValidationError" backend/app/services/episode_feed_service.py

# Try/except for database errors
grep -A 5 "except SQLAlchemyError" backend/app/services/episode_feed_service.py

# Try/except for Redis errors (graceful degradation)
grep -A 5 "except.*Redis\|except Exception" backend/app/services/episode_feed_service.py
```

**Expected Output**:
- At least 4 `raise ValidationError` statements (limit, offset, date_range, sort_by)
- Database error handling with logging
- Redis error handling with graceful degradation (fallback to DB)

**If error handling missing**: ❌ HIGH - Insufficient error handling

---

## Stage 2: API Endpoint Alignment

### 2.1 Verify Endpoints Exist

```bash
# Check router registration
grep -E "router = APIRouter\(prefix=\"/users/me/feed\"" backend/app/api/v1/feed.py

# Check both endpoints
grep -E "@router.get\(\"\"" backend/app/api/v1/feed.py
grep -E "@router.get\(\"/stats\"" backend/app/api/v1/feed.py
```

**Expected Output**:
- Router prefix: `/users/me/feed`
- Two endpoints: `@router.get("")` and `@router.get("/stats")`

**If endpoints missing**: ❌ CRITICAL - Endpoints not implemented

---

### 2.2 Endpoint 1: GET /users/me/feed

**Verify endpoint signature**:

```bash
grep -A 10 '@router.get\("", response_model=FeedResponse\)' backend/app/api/v1/feed.py
```

**Required Query Parameters**:

```python
limit: int = Query(20, ge=1, le=100, description="Episodes per page")
offset: int = Query(0, ge=0, description="Pagination offset")
podcast_id: Optional[int] = Query(None, description="Filter by podcast ID")
start_date: Optional[datetime] = Query(None, description="Filter published >= this date")
end_date: Optional[datetime] = Query(None, description="Filter published <= this date")
sort_by: str = Query("newest", description="Sort order: newest, oldest, podcast_name")
current_user: User = Depends(get_current_user)
db: AsyncSession = Depends(get_db)
redis: Redis = Depends(get_redis)
```

**Verify**:
- ✅ `response_model=FeedResponse`
- ✅ All 9 parameters present (6 query + 3 dependencies)
- ✅ `current_user` uses `Depends(get_current_user)` (authentication)
- ✅ Default values: limit=20, offset=0, sort_by="newest"
- ✅ Validation: limit max=100, offset min=0

**If parameters missing/incorrect**: ❌ HIGH - Endpoint signature mismatch

---

### 2.3 Endpoint 2: GET /users/me/feed/stats

**Verify endpoint signature**:

```bash
grep -A 6 '@router.get\("/stats", response_model=FeedStatsResponse\)' backend/app/api/v1/feed.py
```

**Required Parameters**:

```python
current_user: User = Depends(get_current_user)
db: AsyncSession = Depends(get_db)
redis: Redis = Depends(get_redis)
```

**Verify**:
- ✅ `response_model=FeedStatsResponse`
- ✅ All 3 dependencies present
- ✅ `current_user` uses `Depends(get_current_user)` (authentication)

**If parameters missing**: ❌ HIGH - Endpoint signature mismatch

---

### 2.4 Error Response Format

**Verify standardized error format**:

```bash
grep -A 5 "except ValidationError" backend/app/api/v1/feed.py
```

**Expected Error Response**:

```python
raise HTTPException(status_code=400, detail={
    "error_code": e.error_code,
    "message": e.message,
    "field": e.field,
})
```

**Required Fields**:
- `error_code`: String identifier (e.g., "invalid_limit")
- `message`: Human-readable error message
- `field`: Field name that caused the error (optional)

**If error format incorrect**: ⚠️ MEDIUM - Non-standard error responses

---

## Stage 3: TDD Compliance

### 3.1 Test Count Verification

```bash
# Count unit tests
pytest tests/unit/services/test_episode_feed_service.py --collect-only | grep "test session starts" -A 1000 | grep -c "<Function"

# Count integration tests
pytest tests/integration/api/test_feed_api.py --collect-only | grep "test session starts" -A 1000 | grep -c "<Function"

# Count performance tests
pytest tests/performance/test_feed_performance.py --collect-only | grep "test session starts" -A 1000 | grep -c "<Function"
```

**Expected Output**:
- Unit tests: >= 35
- Integration tests: >= 25
- Performance tests: >= 10
- **Total**: >= 70 tests

**If < 70 tests**: ❌ HIGH - Insufficient test coverage

---

### 3.2 Test Coverage

```bash
# Run tests with coverage
pytest tests/ \
  --cov=app/services/episode_feed_service \
  --cov=app/api/v1/feed \
  --cov=app/schemas/feed \
  --cov-report=term-missing \
  --cov-report=html

# Check coverage percentage
pytest --cov=app/services/episode_feed_service --cov=app/api/v1/feed --cov-report=term | grep "TOTAL"
```

**Expected Output**: Coverage >= 85%

**Critical Paths** (must be 100% covered):
- Input validation logic
- SQL query construction
- Cache invalidation
- Error handling
- Authorization checks

**If coverage < 85%**: ❌ HIGH - Test coverage below threshold

---

### 3.3 All Tests Pass

```bash
# Run all tests
pytest tests/unit/services/test_episode_feed_service.py -v
pytest tests/integration/api/test_feed_api.py -v
pytest tests/performance/test_feed_performance.py -v
```

**Expected Output**: All tests pass (0 failures)

**If any test fails**: ❌ CRITICAL - Failing tests

---

### 3.4 Critical Test Cases

**Verify these critical tests exist and pass**:

```bash
# Input validation tests
pytest tests/unit/services/test_episode_feed_service.py::TestGetUserFeed::test_validates_limit_maximum -v
pytest tests/unit/services/test_episode_feed_service.py::TestGetUserFeed::test_validates_offset_non_negative -v
pytest tests/unit/services/test_episode_feed_service.py::TestGetUserFeed::test_validates_date_range -v

# Cache tests
pytest tests/unit/services/test_episode_feed_service.py::TestGetUserFeed::test_uses_cache_on_repeated_calls -v

# Authorization tests
pytest tests/integration/api/test_feed_api.py::test_get_feed_requires_authentication -v
pytest tests/integration/api/test_feed_api.py::test_get_feed_stats_requires_authentication -v

# N+1 prevention test
pytest tests/performance/test_feed_performance.py::test_no_n_plus_one_queries -v
```

**If critical tests missing**: ❌ HIGH - Missing critical test cases

---

## Stage 4: Security Review

### 4.1 SQL Injection Prevention

**CRITICAL**: Verify no string interpolation in SQL queries

```bash
# Check for dangerous patterns
grep -n 'f"SELECT\|f"INSERT\|f"UPDATE\|f"DELETE' backend/app/services/episode_feed_service.py
```

**Expected Output**: No matches (should return nothing)

**Safe Patterns**:
```python
# ✅ RIGHT - SQLAlchemy parameter binding
query = select(Episode).where(Episode.podcast_id == podcast_id)

# ❌ WRONG - String interpolation
query = f"SELECT * FROM episodes WHERE podcast_id = {podcast_id}"
```

**If string interpolation found**: ❌ CRITICAL - SQL injection vulnerability

---

### 4.2 Authorization Enforcement

**Verify JWT authentication is required**:

```bash
# Check both endpoints require authentication
grep -c "current_user: User = Depends(get_current_user)" backend/app/api/v1/feed.py
```

**Expected Output**: 2 (both endpoints use authentication)

**Verify user_id is extracted from JWT** (not from request params):

```bash
# Check service calls use current_user.user_id
grep "service.get_user_feed.*current_user.user_id" backend/app/api/v1/feed.py
grep "service.get_feed_stats.*current_user.user_id" backend/app/api/v1/feed.py
```

**Expected Output**: Both methods use `current_user.user_id`

**If authentication missing**: ❌ CRITICAL - Unauthorized access possible

---

### 4.3 Input Sanitization

**Verify Pydantic validation on all inputs**:

```bash
# Check Query parameters use Pydantic validation
grep -E "Query\([0-9]+, ge=|Query\(None," backend/app/api/v1/feed.py
```

**Expected Output**: Query parameters with validation constraints

**Verify service-level validation**:

```bash
# Check service validates inputs before DB query
grep -E "if limit > 100|if offset < 0|if.*sort_by not in" backend/app/services/episode_feed_service.py
```

**Expected Output**: Validation checks in `get_user_feed()`

**If validation missing**: ❌ HIGH - Input validation insufficient

---

### 4.4 Security Scan

```bash
# Run Bandit security scanner
bandit -r backend/app/services/episode_feed_service.py
bandit -r backend/app/api/v1/feed.py
```

**Expected Output**: No HIGH or CRITICAL severity issues

**If Bandit fails**: ❌ HIGH/CRITICAL (depending on severity) - Security vulnerabilities detected

---

## Stage 5: Performance Verification

### 5.1 Query Optimization

**Verify query uses indexes** (not Seq Scan):

```bash
# Start PostgreSQL session
psql -U podforger -d podforger

# Run EXPLAIN ANALYZE (replace user_id with test user)
EXPLAIN ANALYZE
SELECT e.episode_id
FROM episodes e
INNER JOIN podcasts p ON e.podcast_id = p.podcast_id
INNER JOIN user_podcast_subscriptions ups ON p.podcast_id = ups.podcast_id
WHERE ups.user_id = 1
  AND e.status = 'completed'
  AND p.status IN ('active', 'public')
  AND e.published_at >= ups.subscribed_at
ORDER BY e.published_at DESC
LIMIT 20;
```

**Expected Output**:
- ✅ **Index Scan** on `idx_episodes_podcast_published` or similar
- ❌ **Seq Scan** on episodes table (BAD - indicates missing/unused index)

**If Seq Scan detected**: ❌ HIGH - Query not using indexes (performance issue)

---

### 5.2 N+1 Query Prevention

**Run automated N+1 test**:

```bash
pytest tests/performance/test_feed_performance.py::test_no_n_plus_one_queries -v -s
```

**Expected Output**: Test passes (query count <= 3)

**Explanation**:
- Query 1: Count query
- Query 2: Select episodes
- Query 3: Eager load podcasts (selectinload)

**If query count > 3**: ❌ CRITICAL - N+1 query problem

---

### 5.3 Latency Benchmarks

```bash
# Run latency tests
pytest tests/performance/test_feed_performance.py::test_feed_query_latency_p95 -v
pytest tests/performance/test_feed_performance.py::test_feed_query_latency_p99 -v
pytest tests/performance/test_feed_performance.py::test_stats_query_latency -v
```

**Expected Output**:
- Feed query p95 < 100ms ✅
- Feed query p99 < 200ms ✅
- Stats query p95 < 50ms ✅

**If latency exceeds targets**: ⚠️ MEDIUM - Performance below target (may need optimization)

---

### 5.4 Cache Hit Rate

**Verify cache is being used**:

```bash
# Run integration tests that exercise caching
pytest tests/integration/api/test_feed_api.py::test_feed_uses_cache -v

# Check Redis for cache keys
redis-cli KEYS "feed:user:*"
```

**Expected Output**:
- Test passes
- Cache keys exist in Redis

**Manual Cache Verification**:

```bash
# Make API call twice
curl http://localhost:8000/api/v1/users/me/feed -H "Authorization: Bearer <token>"
curl http://localhost:8000/api/v1/users/me/feed -H "Authorization: Bearer <token>"

# Check cache hit in logs
grep "feed_cache_hit" logs/app.log
```

**If cache not working**: ⚠️ MEDIUM - Caching not operational (performance impact)

---

## Stage 6: Code Quality

### 6.1 Linting (Ruff)

```bash
# Run Ruff linter
ruff check backend/app/services/episode_feed_service.py
ruff check backend/app/api/v1/feed.py
ruff check backend/app/schemas/feed.py
```

**Expected Output**: No errors

**If errors found**: ❌ HIGH - Linting errors must be fixed

---

### 6.2 Type Checking (mypy)

```bash
# Run mypy with strict mode
mypy backend/app/services/episode_feed_service.py --strict
mypy backend/app/api/v1/feed.py --strict
mypy backend/app/schemas/feed.py --strict
```

**Expected Output**: No type errors

**Common Issues**:
- Missing type hints on function arguments
- Missing return type annotations
- Using `Any` type without justification

**If type errors found**: ⚠️ MEDIUM - Type checking failures

---

### 6.3 Docstring Quality

**Verify all public methods have docstrings**:

```bash
# Check for docstrings in service
grep -A 10 'async def get_user_feed' backend/app/services/episode_feed_service.py | grep '"""'
grep -A 10 'async def get_feed_stats' backend/app/services/episode_feed_service.py | grep '"""'

# Check for Args, Returns, Raises sections
grep -E "Args:|Returns:|Raises:" backend/app/services/episode_feed_service.py
```

**Required Docstring Format** (Google style):

```python
async def get_user_feed(self, user_id: int, ...) -> dict:
    """
    Get paginated episode feed for user's subscribed podcasts.

    Args:
        user_id: User ID
        limit: Number of episodes per page (max 100)
        ...

    Returns:
        {
            "episodes": [EpisodeFeedItem],
            "total_count": int,
            ...
        }

    Raises:
        ValidationError: If invalid parameters
        DatabaseError: If query fails
    """
```

**If docstrings missing/incomplete**: ⚠️ LOW - Missing documentation

---

### 6.4 Code Structure

**Verify proper separation of concerns**:

```bash
# Service should not import FastAPI
grep "from fastapi" backend/app/services/episode_feed_service.py
# Should return NOTHING

# Router should not have business logic
wc -l backend/app/api/v1/feed.py
# Should be < 150 lines (mostly routing, minimal logic)

# Private methods prefixed with underscore
grep -E "def _[a-z_]+\(" backend/app/services/episode_feed_service.py
```

**Expected Output**:
- Service has no FastAPI imports
- Router is concise (< 150 lines)
- Private methods use underscore prefix

**If separation violated**: ⚠️ MEDIUM - Code structure issues

---

### 6.5 Structured Logging

**Verify structured logging is used**:

```bash
# Check for structlog usage
grep "import structlog" backend/app/services/episode_feed_service.py
grep 'logger.info\|logger.error\|logger.warning' backend/app/services/episode_feed_service.py | head -5
```

**Expected Logging Format**:

```python
logger.info(
    "feed_request_started",
    user_id=user_id,
    limit=limit,
    offset=offset,
)
```

**Verify logging includes**:
- Request start/completion
- Duration measurement
- Cache hit/miss
- Error conditions

**If logging missing**: ⚠️ MEDIUM - Insufficient observability

---

## Stage 7: Documentation Updates

### 7.1 API Documentation

**Verify API design doc was updated**:

```bash
# Check if feed endpoints are documented
grep -A 10 "GET /api/v1/users/me/feed" docs/api-design.md
grep -A 10 "GET /api/v1/users/me/feed/stats" docs/api-design.md
```

**Expected Output**: Both endpoints documented with:
- Purpose
- Authentication requirements
- Request parameters
- Response schema
- Error codes

**If documentation missing**: ⚠️ MEDIUM - API documentation incomplete

---

### 7.2 Schema Examples

**Verify Pydantic schemas have examples**:

```bash
grep -A 5 "model_config\|Config:" backend/app/schemas/feed.py
```

**Expected Output**: All schemas use `ConfigDict(populate_by_name=True)` for alias support

**If examples missing**: ⚠️ LOW - Missing schema examples

---

## Final Review Checklist

### Service Layer

- [ ] ✅ 8 required methods exist
- [ ] ✅ Input validation (limit, offset, date_range, sort_by)
- [ ] ✅ Eager loading with `selectinload()` (N+1 prevention)
- [ ] ✅ Cache check before DB query
- [ ] ✅ Cache storage after DB query
- [ ] ✅ Error handling (validation, database, Redis)
- [ ] ✅ Structured logging

### API Endpoints

- [ ] ✅ 2 endpoints exist with correct paths
- [ ] ✅ GET /users/me/feed has all query parameters
- [ ] ✅ GET /users/me/feed/stats endpoint correct
- [ ] ✅ Both endpoints require authentication
- [ ] ✅ Error responses use standard format

### TDD Compliance

- [ ] ✅ >= 70 tests (35 unit + 25 integration + 10 performance)
- [ ] ✅ Test coverage >= 85%
- [ ] ✅ All tests pass
- [ ] ✅ Critical test cases present

### Security

- [ ] ✅ No SQL injection vulnerabilities
- [ ] ✅ JWT authentication enforced
- [ ] ✅ Input validation on all parameters
- [ ] ✅ Bandit security scan passes

### Performance

- [ ] ✅ Query uses indexes (no Seq Scan)
- [ ] ✅ No N+1 queries (verified)
- [ ] ✅ Latency targets met (p95 < 100ms, p99 < 200ms)
- [ ] ✅ Cache operational

### Code Quality

- [ ] ✅ Ruff linting passes
- [ ] ✅ Mypy type checking passes
- [ ] ✅ Docstrings present for all public methods
- [ ] ✅ Code structure follows conventions
- [ ] ✅ Structured logging implemented

### Documentation

- [ ] ✅ API design doc updated
- [ ] ✅ Schemas documented

---

## Review Outcome

### PASS Criteria

**Implementation is APPROVED** if:

- ✅ **Zero CRITICAL issues**
- ✅ **Zero HIGH issues**
- ✅ **All required tests pass**
- ✅ **Coverage >= 85%**

**Action**: Approve for merge

---

### FAIL Criteria

**Implementation is REJECTED** if:

- ❌ **Any CRITICAL issue found**
- ❌ **Any HIGH issue found**
- ❌ **Test coverage < 85%**
- ❌ **Any test failures**

**Action**: Send to Fixer Agent with detailed issue report

---

## Issue Report Template

If review **FAILS**, create an issue report for the Fixer Agent:

```markdown
# F028-Part2 Code Review - FAIL

**Review Date**: 2025-11-09
**Reviewer**: Code Reviewer Agent

## Critical Issues (Must Fix)

### Issue 1: [Title]
**Severity**: CRITICAL
**Location**: `backend/app/services/episode_feed_service.py:line_number`
**Description**: [Detailed description]
**Evidence**: [Command output or code snippet]
**Fix Required**: [Specific fix needed]

## High Issues (Must Fix)

### Issue 2: [Title]
**Severity**: HIGH
**Location**: [File:line]
**Description**: [Description]
**Fix Required**: [Fix]

## Medium Issues (Should Fix)

### Issue 3: [Title]
**Severity**: MEDIUM
**Location**: [File:line]
**Description**: [Description]
**Recommendation**: [Suggested fix]

## Summary

- **Total Issues**: X
- **Critical**: X
- **High**: X
- **Medium**: X
- **Low**: X

**Next Steps**: Send to Fixer Agent for remediation
```

---

## Success Report Template

If review **PASSES**, create a success report:

```markdown
# F028-Part2 Code Review - PASS ✅

**Review Date**: 2025-11-09
**Reviewer**: Code Reviewer Agent

## Verification Summary

### Service Layer ✅
- 8/8 required methods implemented
- Input validation complete
- Eager loading implemented (N+1 prevention)
- Caching functional
- Error handling comprehensive

### API Endpoints ✅
- 2/2 endpoints implemented
- Authentication enforced
- Parameter validation correct
- Error responses standardized

### TDD Compliance ✅
- 70+ tests (35 unit + 25 integration + 10 performance)
- Test coverage: 88% (exceeds 85% requirement)
- All tests passing

### Security ✅
- No SQL injection vulnerabilities
- JWT authentication enforced
- Input sanitization complete
- Bandit scan: 0 issues

### Performance ✅
- Query uses indexes (verified with EXPLAIN)
- No N+1 queries
- Latency: p95=85ms, p99=150ms (meets targets)
- Cache hit rate: 82%

### Code Quality ✅
- Ruff: 0 errors
- Mypy: 0 type errors
- Docstrings: Complete
- Structured logging: Implemented

### Documentation ✅
- API design doc updated
- Schemas documented

## Recommendation

**APPROVE for merge** - Implementation meets all acceptance criteria.

**Next Steps**: Proceed to Part 3 (Frontend UI Integration)
```

---

**End of Code Review Prompt**

Use this prompt to systematically verify F028-Part2 implementation. Follow all 6 stages in order and document all findings.
