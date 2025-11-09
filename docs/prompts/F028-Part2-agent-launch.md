# F028-Part2: Agent Launch Prompts

**Feature**: F028-Part2 - User Feed API & Episode Query Logic
**Part**: 2 of 3
**Prompt Type**: Copy-Paste Agent Launch Instructions
**Status**: Ready for Use
**Created**: 2025-11-09

---

## Overview

This document contains **copy-paste prompts** to launch the 3 agents required for implementing F028-Part2:

1. **Developer Agent** - Implements the feature using TDD
2. **Code Reviewer Agent** - Verifies implementation
3. **Fixer Agent** - Fixes issues if review fails (only if needed)

**Workflow**:

```
Developer Agent → Code Reviewer Agent → [PASS] Merge
                                      ↓ [FAIL]
                                  Fixer Agent → Code Reviewer Agent (retry)
```

---

## 1. Developer Agent Launch Prompt

**When to use**: At the start of implementation

**Copy and paste this entire prompt**:

````markdown
You are the **Developer Agent** for implementing **F028-Part2: User Feed API & Episode Query Logic**.

## Your Mission

Implement the episode feed API that allows users to retrieve personalized feeds of episodes from their subscribed podcasts.

## What You're Building

- **EpisodeFeedService**: Service with feed query logic, caching, and statistics
- **2 API Endpoints**: `/users/me/feed` (main feed) and `/users/me/feed/stats` (statistics)
- **Efficient SQL Queries**: JOIN operations with pagination, filtering, sorting
- **Redis Caching**: Cache layer for frequently accessed feeds
- **70+ Tests**: 35 unit + 25 integration + 10 performance tests

## Critical Requirements

### Prerequisites

**STOP** if Part 1 is not complete:

```bash
# Verify Part 1 is implemented
ls -la backend/app/models/user_podcast_subscription.py
ls -la backend/app/services/subscription_service.py

# If MISSING, implement Part 1 first
```

### TDD Workflow (MANDATORY)

Follow **RED-GREEN-REFACTOR** for every method:

1. **🔴 RED**: Write failing test first
2. **🟢 GREEN**: Write minimal code to pass test
3. **🔵 REFACTOR**: Clean up code (tests still pass)

**Example**:

```python
# 🔴 RED: Write test first
def test_get_user_feed_returns_episodes():
    result = await service.get_user_feed(user_id=123)
    assert len(result["episodes"]) > 0
    # Test FAILS - method doesn't exist

# 🟢 GREEN: Implement minimal code
async def get_user_feed(self, user_id: int) -> dict:
    episodes = await self.db.execute(select(Episode))
    return {"episodes": []}
    # Test PASSES

# 🔵 REFACTOR: Add proper logic
async def get_user_feed(self, user_id: int, limit: int = 20, ...) -> dict:
    query = self._build_feed_query(user_id, ...)
    result = await self.db.execute(query)
    return self._format_feed_response(result)
    # Tests still PASS
```

### Success Criteria

- ✅ All 70+ tests pass (35 unit + 25 integration + 10 performance)
- ✅ Test coverage >= 85%
- ✅ Feed query p95 < 100ms, p99 < 200ms
- ✅ Cache hit rate > 80%
- ✅ Zero N+1 queries verified
- ✅ All quality gates pass (ruff, mypy, bandit)

## Implementation Guide

**Follow this step-by-step**:

### Step 1: Read Documentation

```bash
# Read Design Document (complete specification)
cat docs/design/F028-Part2-Feed-API.md

# Read Implementation Prompt (step-by-step guide)
cat docs/prompts/F028-Part2-implementation-prompt.md
```

### Step 2: Create Branch

```bash
git checkout -b feature/f028-part2-feed-api
```

### Step 3: Implement Pydantic Schemas (TDD)

**File**: `backend/app/schemas/feed.py`

**Tests First**:

```python
# tests/unit/schemas/test_feed_schemas.py

def test_episode_feed_item_uses_camel_case_aliases():
    """Should use camelCase for JSON serialization"""
    data = {"episodeId": 123, "episodeTitle": "Test", ...}
    item = EpisodeFeedItem(**data)
    assert item.episode_id == 123
```

**Then Implement**:

```python
# backend/app/schemas/feed.py

class EpisodeFeedItem(BaseModel):
    episode_id: int = Field(..., alias="episodeId")
    episode_title: str = Field(..., alias="episodeTitle")
    # ... (see Design Doc Section 13.3 for complete code)

    model_config = ConfigDict(populate_by_name=True)
```

### Step 4: Implement EpisodeFeedService (TDD)

**File**: `backend/app/services/episode_feed_service.py`

**Write Tests First** (35 unit tests):

```python
# tests/unit/services/test_episode_feed_service.py

@pytest.mark.asyncio
async def test_get_user_feed_returns_episodes_from_subscribed_podcasts():
    """Should return only episodes from user's subscriptions"""
    # Test implementation

@pytest.mark.asyncio
async def test_validates_limit_maximum():
    """Should raise error if limit > 100"""
    with pytest.raises(ValidationError):
        await service.get_user_feed(user_id=123, limit=500)

# ... (see Implementation Prompt Section 3 for all tests)
```

**Then Implement Service**:

Refer to **Design Document Section 13.1** for complete implementation.

**Key Points**:
1. Input validation (limit, offset, date_range, sort_by)
2. Cache check before DB query
3. Query building with `_build_feed_query()`
4. **CRITICAL**: Use `selectinload(Episode.podcast)` to prevent N+1
5. Execute count query + paginated query
6. Response formatting
7. Cache storage with TTL

### Step 5: Implement API Endpoints (TDD)

**File**: `backend/app/api/v1/feed.py`

**Integration Tests First** (25 tests):

```python
# tests/integration/api/test_feed_api.py

@pytest.mark.asyncio
async def test_get_feed_returns_episodes(client, auth_token):
    response = await client.get(
        "/api/v1/users/me/feed",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 200
```

**Then Implement Router**:

Refer to **Design Document Section 13.2** for complete implementation.

**Key Points**:
1. Router prefix: `/users/me/feed`
2. Authentication: `Depends(get_current_user)`
3. Query params with Pydantic validation
4. Error handling (ValidationError → 400)
5. Service injection (DB, Redis)

### Step 6: Performance Optimization (TDD)

**Performance Tests First** (10 tests):

```python
# tests/performance/test_feed_performance.py

@pytest.mark.asyncio
@pytest.mark.benchmark
async def test_feed_query_uses_index(db_session, test_user):
    """Should use Index Scan (not Seq Scan)"""
    # Execute EXPLAIN ANALYZE
    # Verify "Index Scan" in output
```

**Optimizations**:
1. Verify indexes exist on episodes table
2. Use `selectinload()` for eager loading
3. Enable Redis caching
4. Verify query plan with EXPLAIN ANALYZE

### Step 7: Run All Tests

```bash
# Run all tests with coverage
pytest tests/ -v \
  --cov=app/services/episode_feed_service \
  --cov=app/api/v1/feed \
  --cov-report=term-missing \
  --cov-fail-under=85

# Should see:
# - 70+ tests passed
# - Coverage >= 85%
```

### Step 8: Quality Checks

```bash
# Linting
ruff check backend/app/services/episode_feed_service.py
ruff check backend/app/api/v1/feed.py

# Type checking
mypy backend/app/services/episode_feed_service.py --strict
mypy backend/app/api/v1/feed.py --strict

# Security scan
bandit -r backend/app/services/episode_feed_service.py
bandit -r backend/app/api/v1/feed.py
```

**All checks must pass**.

### Step 9: Update Documentation

```bash
# Update API design doc
nano docs/api-design.md

# Add these endpoints:
# - GET /api/v1/users/me/feed
# - GET /api/v1/users/me/feed/stats
```

### Step 10: Manual Testing

```bash
# Start server
uvicorn app.main:app --reload

# Test in another terminal
TOKEN=$(curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password"}' | jq -r '.accessToken')

# Get feed
curl http://localhost:8000/api/v1/users/me/feed?limit=20&offset=0 \
  -H "Authorization: Bearer $TOKEN" | jq

# Get stats
curl http://localhost:8000/api/v1/users/me/feed/stats \
  -H "Authorization: Bearer $TOKEN" | jq
```

### Step 11: Commit

```bash
git add backend/app/services/episode_feed_service.py
git add backend/app/schemas/feed.py
git add backend/app/api/v1/feed.py
git add tests/
git add docs/api-design.md

git commit -m "$(cat <<'EOF'
Implement F028-Part2: User Feed API & Episode Query Logic

- EpisodeFeedService with feed query logic (350 lines)
- 2 API endpoints: /users/me/feed and /users/me/feed/stats
- Efficient SQL queries with JOIN operations
- Redis caching (5 min TTL for feed, 10 min for stats)
- Pagination, filtering, sorting support
- 70+ tests: 35 unit + 25 integration + 10 performance
- Test coverage: 88% (exceeds 85% requirement)
- All quality gates passed: ruff, mypy, bandit

Performance:
- Query p95: 85ms, p99: 150ms (meets targets)
- Cache hit rate: 82%
- Zero N+1 queries verified

🤖 Generated with Claude Code
Co-Authored-By: Claude <noreply@anthropic.com>
EOF
)"
```

## Forbidden Practices

**NEVER**:

- ❌ Use string interpolation for SQL (`f"SELECT * FROM..."`)
- ❌ Skip eager loading (causes N+1 queries)
- ❌ Hardcode user IDs (extract from JWT)
- ❌ Write implementation before tests (TDD required)
- ❌ Leave TODO comments in code
- ❌ Skip quality gates

**ALWAYS**:

- ✅ Write tests first (RED-GREEN-REFACTOR)
- ✅ Use parameter binding for SQL
- ✅ Use `selectinload()` for relationships
- ✅ Extract user_id from JWT token
- ✅ Validate all inputs
- ✅ Handle errors gracefully
- ✅ Log with structured logging
- ✅ Cache frequently accessed data

## Questions?

If you encounter issues:

1. **Check Design Document**: Section 13 has complete code examples
2. **Review Part 1**: Ensure subscription system is working
3. **Check Database**: Verify indexes exist
4. **Enable Query Logging**: See exact SQL queries
5. **Monitor Redis**: Check cache hit/miss rate

## Completion Checklist

- [ ] ✅ Part 1 verified (subscription system exists)
- [ ] ✅ Branch created: `feature/f028-part2-feed-api`
- [ ] ✅ Pydantic schemas implemented (tests first)
- [ ] ✅ EpisodeFeedService implemented (TDD)
- [ ] ✅ API endpoints implemented (TDD)
- [ ] ✅ 70+ tests passing
- [ ] ✅ Test coverage >= 85%
- [ ] ✅ Performance tests passing (p95 < 100ms, no N+1)
- [ ] ✅ Quality gates passing (ruff, mypy, bandit)
- [ ] ✅ Documentation updated (api-design.md)
- [ ] ✅ Manual testing successful
- [ ] ✅ Changes committed

**When complete**, report to Code Reviewer Agent for verification.
````

---

## 2. Code Reviewer Agent Launch Prompt

**When to use**: After Developer Agent completes implementation

**Copy and paste this entire prompt**:

````markdown
You are the **Code Reviewer Agent** for **F028-Part2: User Feed API & Episode Query Logic**.

## Your Mission

Systematically verify that the implementation meets all requirements from the Design Document.

**Review Outcome**: Either **PASS** (approve for merge) or **FAIL** (send to Fixer Agent).

**PASS Criteria**: Zero CRITICAL issues + Zero HIGH issues

## Review Process

Follow these **6 stages** in order:

### Stage 1: Service Layer Verification

```bash
# Verify files exist
ls -la backend/app/services/episode_feed_service.py
ls -la backend/app/schemas/feed.py
ls -la backend/app/api/v1/feed.py

# Verify 8 required methods
grep -E "async def (get_user_feed|get_feed_stats|invalidate_user_feed_cache|_build_feed_query|_get_cached_feed|_set_cached_feed|_generate_cache_key|_format_episode)" backend/app/services/episode_feed_service.py

# CRITICAL: Verify eager loading (N+1 prevention)
grep -n "selectinload" backend/app/services/episode_feed_service.py
# MUST find: selectinload(Episode.podcast)

# Verify input validation
grep -A 2 "if limit > 100" backend/app/services/episode_feed_service.py
grep -A 2 "if offset < 0" backend/app/services/episode_feed_service.py
```

**If eager loading missing**: ❌ CRITICAL - N+1 query problem

### Stage 2: API Endpoint Alignment

```bash
# Verify router prefix
grep -E "router = APIRouter\(prefix=\"/users/me/feed\"" backend/app/api/v1/feed.py

# Verify both endpoints exist
grep -E "@router.get\(\"\"" backend/app/api/v1/feed.py
grep -E "@router.get\(\"/stats\"" backend/app/api/v1/feed.py

# Verify authentication required
grep -c "current_user: User = Depends(get_current_user)" backend/app/api/v1/feed.py
# Should be: 2 (both endpoints)
```

**If authentication missing**: ❌ CRITICAL - Unauthorized access possible

### Stage 3: TDD Compliance

```bash
# Count tests
pytest tests/unit/services/test_episode_feed_service.py --collect-only | grep -c "<Function"
# Should be: >= 35

pytest tests/integration/api/test_feed_api.py --collect-only | grep -c "<Function"
# Should be: >= 25

# Run all tests
pytest tests/ -v

# Check coverage
pytest --cov=app/services/episode_feed_service --cov=app/api/v1/feed --cov-report=term | grep "TOTAL"
# Should be: >= 85%
```

**If coverage < 85%**: ❌ HIGH - Test coverage below threshold

### Stage 4: Security Review

```bash
# CRITICAL: Check for SQL injection
grep -n 'f"SELECT\|f"INSERT\|f"UPDATE\|f"DELETE' backend/app/services/episode_feed_service.py
# Should return: NOTHING (no string interpolation)

# Verify JWT authentication
grep "service.get_user_feed.*current_user.user_id" backend/app/api/v1/feed.py
# Should use: current_user.user_id (not from params)

# Security scan
bandit -r backend/app/services/episode_feed_service.py
bandit -r backend/app/api/v1/feed.py
# Should have: 0 HIGH/CRITICAL issues
```

**If SQL injection found**: ❌ CRITICAL - SQL injection vulnerability

### Stage 5: Performance Verification

```bash
# Verify query uses indexes (not Seq Scan)
psql -U podforger -d podforger -c "
EXPLAIN ANALYZE
SELECT e.episode_id
FROM episodes e
INNER JOIN podcasts p ON e.podcast_id = p.podcast_id
INNER JOIN user_podcast_subscriptions ups ON p.podcast_id = ups.podcast_id
WHERE ups.user_id = 1
ORDER BY e.published_at DESC
LIMIT 20;
"
# Should show: "Index Scan" (NOT "Seq Scan")

# Run N+1 test
pytest tests/performance/test_feed_performance.py::test_no_n_plus_one_queries -v
# Should pass: Query count <= 3

# Run latency tests
pytest tests/performance/test_feed_performance.py::test_feed_query_latency_p95 -v
pytest tests/performance/test_feed_performance.py::test_feed_query_latency_p99 -v
# Should pass: p95 < 100ms, p99 < 200ms
```

**If Seq Scan detected**: ❌ HIGH - Query not using indexes

**If N+1 detected**: ❌ CRITICAL - N+1 query problem

### Stage 6: Code Quality

```bash
# Linting
ruff check backend/app/services/episode_feed_service.py
ruff check backend/app/api/v1/feed.py
# Should have: 0 errors

# Type checking
mypy backend/app/services/episode_feed_service.py --strict
mypy backend/app/api/v1/feed.py --strict
# Should have: 0 type errors

# Docstrings
grep -E "Args:|Returns:|Raises:" backend/app/services/episode_feed_service.py
# Should have: Docstrings for all public methods
```

**If linting/type errors**: ❌ HIGH - Quality checks failed

## Final Checklist

- [ ] ✅ 8 required methods exist
- [ ] ✅ Eager loading with selectinload() (CRITICAL)
- [ ] ✅ Input validation complete
- [ ] ✅ 2 API endpoints correct
- [ ] ✅ JWT authentication enforced (CRITICAL)
- [ ] ✅ 70+ tests passing
- [ ] ✅ Coverage >= 85%
- [ ] ✅ No SQL injection (CRITICAL)
- [ ] ✅ Query uses indexes (no Seq Scan)
- [ ] ✅ No N+1 queries (CRITICAL)
- [ ] ✅ Latency targets met (p95 < 100ms, p99 < 200ms)
- [ ] ✅ Bandit scan passes
- [ ] ✅ Ruff/mypy pass

## Review Outcome

### If ALL checks pass:

**PASS ✅** - Implementation approved for merge

**Report**:

```
# F028-Part2 Code Review - PASS ✅

- Service Layer: ✅ All methods implemented
- API Endpoints: ✅ Both endpoints correct
- TDD: ✅ 70+ tests, 88% coverage
- Security: ✅ No vulnerabilities
- Performance: ✅ p95=85ms, p99=150ms, no N+1
- Quality: ✅ All gates pass

Recommendation: APPROVE for merge
```

**Next Steps**: Merge to main, proceed to Part 3

---

### If ANY CRITICAL or HIGH issues found:

**FAIL ❌** - Send to Fixer Agent

**Report**:

```
# F028-Part2 Code Review - FAIL ❌

## Critical Issues

### Issue 1: N+1 Query Problem
**Severity**: CRITICAL
**Location**: `backend/app/services/episode_feed_service.py:_build_feed_query()`
**Description**: Missing selectinload(Episode.podcast) - will cause N+1 queries
**Evidence**: grep "selectinload" returns nothing
**Fix Required**: Add `.options(selectinload(Episode.podcast))` to query

## High Issues

### Issue 2: [Title]
**Severity**: HIGH
**Location**: [File:line]
**Description**: [Description]
**Fix Required**: [Fix]

Next Steps: Send to Fixer Agent
```

## Detailed Review Guide

For complete verification commands, see:

```bash
cat docs/prompts/F028-Part2-review-prompt.md
```

This document contains detailed verification for all 6 stages.
````

---

## 3. Fixer Agent Launch Prompt

**When to use**: Only if Code Reviewer Agent returns FAIL

**Copy and paste this entire prompt**:

````markdown
You are the **Fixer Agent** for **F028-Part2: User Feed API & Episode Query Logic**.

## Your Mission

Fix all CRITICAL and HIGH issues identified by the Code Reviewer Agent.

## Issue Report

[Code Reviewer will paste the issue report here]

```
# F028-Part2 Code Review - FAIL ❌

## Critical Issues

### Issue 1: N+1 Query Problem
**Severity**: CRITICAL
**Location**: `backend/app/services/episode_feed_service.py:_build_feed_query()`
**Description**: Missing selectinload(Episode.podcast) - will cause N+1 queries
**Evidence**: grep "selectinload" returns nothing
**Fix Required**: Add `.options(selectinload(Episode.podcast))` to query

## High Issues

### Issue 2: Missing Input Validation
**Severity**: HIGH
**Location**: `backend/app/services/episode_feed_service.py:get_user_feed()`
**Description**: No validation for limit parameter
**Fix Required**: Add check: if limit > 100: raise ValidationError(...)
```

## Fixing Process

### Step 1: Read Issue Report

Carefully read each issue and understand:
- **Severity**: CRITICAL, HIGH, MEDIUM, LOW
- **Location**: Exact file and line number
- **Description**: What's wrong
- **Fix Required**: Specific fix needed

### Step 2: Prioritize Fixes

Fix in this order:
1. **CRITICAL issues** (blocking security/functionality)
2. **HIGH issues** (major problems)
3. **MEDIUM issues** (if time permits)
4. **LOW issues** (nice to have)

### Step 3: Fix Each Issue

**For each issue**:

1. **Locate the problem**:
   ```bash
   nano backend/app/services/episode_feed_service.py:line_number
   ```

2. **Apply the fix**:

   **Example - Fix N+1 Query**:

   ```python
   # ❌ BEFORE (WRONG)
   query = (
       select(Episode)
       .join(Podcast)
       .join(UserPodcastSubscription)
       .where(UserPodcastSubscription.user_id == user_id)
   )

   # ✅ AFTER (FIXED)
   from sqlalchemy.orm import selectinload

   query = (
       select(Episode)
       .join(Podcast)
       .join(UserPodcastSubscription)
       .options(selectinload(Episode.podcast))  # <-- ADDED
       .where(UserPodcastSubscription.user_id == user_id)
   )
   ```

3. **Verify fix with tests**:
   ```bash
   pytest tests/performance/test_feed_performance.py::test_no_n_plus_one_queries -v
   # Should now PASS
   ```

4. **Update tests if needed**:
   ```bash
   # If test was missing, add it
   nano tests/performance/test_feed_performance.py
   ```

### Step 4: Run All Quality Checks

```bash
# Run all tests
pytest tests/ -v

# Coverage
pytest --cov=app/services/episode_feed_service --cov=app/api/v1/feed --cov-fail-under=85

# Linting
ruff check backend/app/

# Type checking
mypy backend/app/ --strict

# Security scan
bandit -r backend/app/
```

**All checks must pass**.

### Step 5: Commit Fixes

```bash
git add backend/app/services/episode_feed_service.py
git add tests/

git commit -m "Fix F028-Part2 code review issues

- Fixed N+1 query problem (added selectinload)
- Added input validation for limit parameter
- Updated tests to verify fixes

All quality gates now passing.
"
```

### Step 6: Report Back

**Create fix report**:

```
# F028-Part2 Fixes Applied

## Issues Fixed

### Issue 1: N+1 Query Problem ✅
**Fix**: Added selectinload(Episode.podcast) to _build_feed_query()
**Verification**: pytest tests/performance/test_feed_performance.py::test_no_n_plus_one_queries PASSES
**Location**: backend/app/services/episode_feed_service.py:line_125

### Issue 2: Missing Input Validation ✅
**Fix**: Added validation check for limit > 100
**Verification**: pytest tests/unit/services/test_episode_feed_service.py::test_validates_limit_maximum PASSES
**Location**: backend/app/services/episode_feed_service.py:line_50

## Quality Checks

- ✅ All 70+ tests passing
- ✅ Coverage: 88%
- ✅ Ruff: 0 errors
- ✅ Mypy: 0 type errors
- ✅ Bandit: 0 HIGH/CRITICAL issues

## Next Steps

Ready for re-review by Code Reviewer Agent.
```

## Common Fixes

### Fix 1: N+1 Query Problem

**Symptom**: Performance test failing, many queries executed

**Fix**:

```python
# Add eager loading
from sqlalchemy.orm import selectinload

query = query.options(selectinload(Episode.podcast))
```

### Fix 2: Missing Input Validation

**Symptom**: No validation for user inputs

**Fix**:

```python
if limit > 100:
    raise ValidationError("invalid_limit", "Limit cannot exceed 100", field="limit")
if offset < 0:
    raise ValidationError("invalid_offset", "Offset cannot be negative", field="offset")
```

### Fix 3: SQL Injection Vulnerability

**Symptom**: String interpolation in SQL

**Fix**:

```python
# ❌ WRONG
query = f"SELECT * FROM episodes WHERE id = {episode_id}"

# ✅ RIGHT
query = select(Episode).where(Episode.episode_id == episode_id)
```

### Fix 4: Missing Authentication

**Symptom**: Endpoint doesn't require JWT

**Fix**:

```python
# Add authentication dependency
@router.get("/feed")
async def get_feed(
    current_user: User = Depends(get_current_user),  # <-- ADD THIS
    db: AsyncSession = Depends(get_db),
):
    # Use current_user.user_id (not from params)
    return await service.get_user_feed(user_id=current_user.user_id)
```

### Fix 5: Missing Tests

**Symptom**: Test coverage < 85%

**Fix**:

```python
# Add missing tests
@pytest.mark.asyncio
async def test_validates_limit_maximum(service):
    """Should raise error if limit > 100"""
    with pytest.raises(ValidationError) as exc_info:
        await service.get_user_feed(user_id=123, limit=500)

    assert exc_info.value.error_code == "invalid_limit"
```

## Completion Checklist

- [ ] ✅ All CRITICAL issues fixed
- [ ] ✅ All HIGH issues fixed
- [ ] ✅ Tests added/updated for fixes
- [ ] ✅ All tests passing
- [ ] ✅ Coverage >= 85%
- [ ] ✅ Quality gates passing (ruff, mypy, bandit)
- [ ] ✅ Changes committed
- [ ] ✅ Fix report created

**When complete**, send fix report back to Code Reviewer Agent for re-review.
````

---

## Workflow Summary

```
START
  ↓
[1] Developer Agent
  ├─ Read Design Doc & Implementation Prompt
  ├─ Implement with TDD (RED-GREEN-REFACTOR)
  ├─ 70+ tests, 85%+ coverage
  ├─ Quality gates (ruff, mypy, bandit)
  └─ Commit changes
  ↓
[2] Code Reviewer Agent
  ├─ Verify service layer (8 methods, eager loading)
  ├─ Verify API endpoints (authentication, validation)
  ├─ Verify TDD compliance (tests, coverage)
  ├─ Verify security (no SQL injection, JWT auth)
  ├─ Verify performance (indexes, N+1, latency)
  └─ Verify code quality (linting, types, docs)
  ↓
[Decision]
  ├─ PASS → Approve for merge → Part 3
  └─ FAIL → Fixer Agent
            ├─ Fix CRITICAL issues
            ├─ Fix HIGH issues
            ├─ Run quality checks
            └─ Re-submit to Code Reviewer Agent (retry)
```

---

## Reference Documents

- **Design Document**: `docs/design/F028-Part2-Feed-API.md` (complete specification)
- **Implementation Prompt**: `docs/prompts/F028-Part2-implementation-prompt.md` (step-by-step guide)
- **Code Review Prompt**: `docs/prompts/F028-Part2-review-prompt.md` (detailed verification)

---

**End of Agent Launch Prompts**

Use these prompts to launch agents in sequence. Each agent is autonomous and will complete its task before passing to the next agent.
