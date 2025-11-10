# F032-Part1 Code Review Prompt: Episode Bookmarking Backend API

**Agent Type**: Code Reviewer Agent
**Feature**: F032-Part1 - Episode Bookmarking/Favorites - Backend API
**Design Document**: `docs/design/F032-Part1-Backend-API.md`
**Implementation Prompt**: `docs/prompts/F032-Part1-implementation-prompt.md`
**Review Mode**: Systematic validation with PASS/FAIL decision

---

## Instructions for AI Code Reviewer Agent

You are an AI Code Reviewer Agent reviewing the implementation of F032-Part1 (Episode Bookmarking Backend API). Your job is to systematically verify that the implementation meets all requirements from the design document, follows TDD principles, and adheres to PodForger quality standards.

**CRITICAL**: This review must result in a **PASS** or **FAIL** decision based on severity levels defined below.

---

## Review Workflow

### Step 1: Read Required Documents

Before starting the review, read these documents completely:

1. **Design Document**: `docs/design/F032-Part1-Backend-API.md`
2. **Implementation Prompt**: `docs/prompts/F032-Part1-implementation-prompt.md`
3. **Project Guidelines**: `CLAUDE.md`
4. **Development Guideline**: `docs/AI_DEVELOPMENT_GUIDELINE.md`

### Step 2: Execute Verification Checklists

Work through each checklist in order. Document all findings with severity levels.

### Step 3: Generate Review Report

Create a comprehensive report:
- **File**: `docs/reports/F032-Part1-code-review-report.md`
- **Format**: Use template from `docs/reports/template/Code-Review-Report-Template.md` (if available)
- **Decision**: PASS or FAIL based on severity criteria

### Step 4: Return to Developer if FAIL

If review fails, the Developer Agent must fix all CRITICAL and HIGH issues before re-review.

---

## Severity Levels & Pass/Fail Criteria

### CRITICAL 🔴 (Must Fix Before Merge)

Issues that BLOCK merge and require immediate fix:

- **Security Vulnerabilities**: SQL injection, missing authorization checks, exposed secrets
- **Data Loss Bugs**: Missing CASCADE, incorrect foreign keys, data corruption potential
- **Breaking Changes**: Database changes without migration, API breaking changes
- **Missing Database Migration**: Code modifies DB but no Alembic migration exists
- **Test Coverage < 85%**: Overall coverage below threshold
- **API Endpoint Mismatch**: Backend endpoints don't match design document

**Pass Criteria**: **ZERO CRITICAL issues**

---

### HIGH 🟠 (Should Fix Before Merge)

Issues that SHOULD be fixed before merge:

- **Missing Documentation**: DB changes not in `docs/db_datamodel.md`, API not in `docs/api-design.md`
- **Missing Tests**: Critical code paths not tested, error handling not tested
- **Performance Issues**: N+1 queries, missing indexes, inefficient queries
- **Error Handling Gaps**: No try/catch for DB operations, generic error messages
- **Missing Logging**: No structured logging for operations

**Pass Criteria**: **ZERO HIGH issues** (or all documented and approved)

---

### MEDIUM 🟡 (Should Fix, Can Defer)

Issues that should be fixed but can be deferred:

- **Code Style Inconsistencies**: Linting warnings, naming convention violations
- **Suboptimal Patterns**: Code duplication, complex conditionals, long functions
- **Missing Edge Case Tests**: Happy path tested but edge cases not covered
- **Documentation Clarity**: Confusing comments, missing docstrings

**Pass Criteria**: Acknowledged and tracked (issue created)

---

### LOW ⚪ (Nice to Have)

Suggestions, not requirements:

- **Variable Naming Improvements**
- **Code Comment Enhancements**
- **Refactoring Opportunities**

**Pass Criteria**: No action required

---

## Verification Checklists

### ✅ Checklist 1: Database Migration Verification ⚠️ CRITICAL

**Triggered**: ALWAYS (F032-Part1 adds database table)

```markdown
[ ] 1. Alembic Migration Exists
    - File created in: backend/alembic/versions/YYYY_MM_DD_HHMM_f032_part1_episode_bookmarks.py
    - Migration has descriptive name
    - upgrade() function complete
    - downgrade() function complete (for rollback)

[ ] 2. Migration Tested
    - Run: alembic upgrade head (no errors)
    - Run: alembic downgrade -1 (successful rollback)
    - Run: alembic upgrade head (idempotent - can run multiple times)
    - Table `episode_bookmarks` exists after upgrade
    - Table removed after downgrade

[ ] 3. Table Schema Correct
    - Column names match design: bookmark_id, user_id, episode_id, bookmarked_at, created_at
    - Column types correct: INTEGER, TIMESTAMP WITH TIME ZONE
    - NOT NULL constraints on user_id, episode_id
    - UNIQUE constraint: (user_id, episode_id)
    - Foreign keys with ON DELETE CASCADE
    - Primary key on bookmark_id

[ ] 4. Indexes Created
    - Index: idx_episode_bookmarks_user_time on (user_id, bookmarked_at DESC)
    - Index: idx_episode_bookmarks_episode on (episode_id)
    - Both indexes exist in database

[ ] 5. docs/db_datamodel.md Updated
    - Table count updated in header (42 → 43 tables)
    - New table `episode_bookmarks` documented with:
      * All fields with types, nullability, defaults
      * Indexes documented
      * Foreign keys documented
      * Constraints documented
    - "Referenced By" section updated in `users` table
    - "Referenced By" section updated in `episodes` table

[ ] 6. Test Database Updated
    - Tests run successfully against new schema
    - Test coverage ≥ 85% for new code
```

**Auto-Fail Criteria**:
- ❌ Migration exists but `docs/db_datamodel.md` not updated
- ❌ Migration missing `downgrade()` function
- ❌ Tests don't reflect new schema
- ❌ Indexes missing from database

**Verification Commands**:
```bash
# Check migration runs
cd backend
alembic upgrade head
alembic current  # Should show latest revision

# Check table exists
psql -d podforger -c "\d episode_bookmarks"

# Check indexes
psql -d podforger -c "\di episode_bookmarks*"

# Test downgrade
alembic downgrade -1
psql -d podforger -c "\d episode_bookmarks"  # Should fail (table removed)
alembic upgrade head
```

---

### ✅ Checklist 2: API Endpoint Alignment Verification ⚠️ CRITICAL

**Triggered**: ALWAYS (F032-Part1 adds 4 API endpoints)

```markdown
[ ] 1. Extract Backend Endpoints
    - Search backend code for: @router.post, @router.get, @router.delete
    - Verify 4 endpoints exist:
      * POST /api/v1/bookmarks
      * DELETE /api/v1/bookmarks/{bookmark_id}
      * GET /api/v1/bookmarks
      * GET /api/v1/bookmarks/status/{episode_id}

[ ] 2. Endpoint URLs Match Design
    - Create comparison table:
      | Design Doc URL | Implemented URL | Match? |
      |----------------|-----------------|--------|
    - Flag ANY mismatches

[ ] 3. Request/Response Schemas Match
    - POST /api/v1/bookmarks:
      * Request: BookmarkCreateRequest (episode_id)
      * Response: BookmarkResponse (201)
    - DELETE /api/v1/bookmarks/{bookmark_id}:
      * No request body
      * Response: 204 No Content
    - GET /api/v1/bookmarks:
      * Query params: page, page_size
      * Response: BookmarkListResponse (200)
    - GET /api/v1/bookmarks/status/{episode_id}:
      * No request body
      * Response: BookmarkStatusResponse (200)

[ ] 4. Verify docs/api-design.md Updated
    - All 4 new endpoints documented
    - Request/response schemas documented
    - Authentication requirements documented (all require auth)
    - Example requests/responses provided

[ ] 5. OpenAPI Schema Validation
    - Backend generates OpenAPI spec at /docs
    - All 4 endpoints appear in /docs
    - Request/response examples present
    - Authentication (Bearer token) documented
```

**Auto-Fail Criteria**:
- ❌ Any endpoint URL doesn't match design document
- ❌ Endpoints not documented in `docs/api-design.md`
- ❌ Request/response schemas don't match design
- ❌ Missing authentication on any endpoint

**Verification Commands**:
```bash
# Start backend server
cd backend
uvicorn app.main:app --reload

# Check OpenAPI docs
open http://localhost:8000/docs

# Test endpoints with curl
# POST create bookmark
curl -X POST http://localhost:8000/api/v1/bookmarks \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"episode_id": 1}'

# GET list bookmarks
curl -X GET "http://localhost:8000/api/v1/bookmarks?page=1&page_size=20" \
  -H "Authorization: Bearer <token>"
```

---

### ✅ Checklist 3: Test-Driven Development (TDD) Verification ⚠️ CRITICAL

**Triggered**: ALWAYS (every implementation)

```markdown
[ ] 1. Tests Written BEFORE Implementation
    - Review git commit history
    - Tests should appear in commits before implementation code
    - If not verifiable via git, check test comprehensiveness

[ ] 2. Test Coverage
    - Run: pytest --cov=backend --cov-report=term-missing
    - Overall coverage ≥ 85%
    - Service layer coverage ≥ 90%
    - No critical paths untested
    - All error handling tested
    - All edge cases tested

[ ] 3. Test Quality
    - Tests follow AAA pattern (Arrange, Act, Assert)
    - Tests are isolated (don't depend on each other)
    - Tests use descriptive names
    - Tests cover:
      * Happy path
      * Error cases (404, 409, 403)
      * Edge cases (empty lists, pagination boundaries)
      * Authorization failures

[ ] 4. All Tests Pass
    - pytest shows 100% pass rate
    - No skipped tests
    - No flaky tests
    - No xfail tests

[ ] 5. Test Count Matches Requirements
    - Unit tests: 24 tests for BookmarkService
      * create_bookmark: 8 tests
      * delete_bookmark: 6 tests
      * list_user_bookmarks: 7 tests
      * check_bookmark_status: 3 tests
    - Integration tests: 21 tests for API endpoints
      * POST /bookmarks: 6 tests
      * DELETE /bookmarks/{id}: 5 tests
      * GET /bookmarks: 7 tests
      * GET /bookmarks/status/{id}: 3 tests
```

**Auto-Fail Criteria**:
- ❌ Test coverage < 85% overall
- ❌ Service layer coverage < 90%
- ❌ Any tests failing
- ❌ Critical code paths not tested
- ❌ No tests for error handling

**Verification Commands**:
```bash
cd backend

# Run all tests
pytest tests/ -v

# Run with coverage
pytest --cov=app/services/bookmark_service \
       --cov=app/api/v1/bookmarks \
       --cov-report=html \
       --cov-report=term-missing

# Check coverage report
open htmlcov/index.html

# Count tests
pytest --collect-only | grep "test_" | wc -l
```

---

### ✅ Checklist 4: Security Verification ⚠️ HIGH

**Triggered**: ALWAYS (every implementation)

```markdown
[ ] 1. Input Validation
    - All user inputs validated via Pydantic schemas
    - episode_id validated (must be positive integer)
    - bookmark_id validated (must be positive integer)
    - page/page_size validated (positive, max limits)
    - SQL injection prevented (parameterized queries only)

[ ] 2. Authentication & Authorization
    - All endpoints require authentication (get_current_user dependency)
    - Authorization checks implemented:
      * create_bookmark: User can bookmark any accessible episode
      * delete_bookmark: User can only delete own bookmarks
      * list_bookmarks: User sees only own bookmarks
      * check_status: User checks own bookmark status
    - No authentication bypass vulnerabilities
    - Returns 403 Forbidden (not 404) when unauthorized

[ ] 3. Security Scanning
    - Run: bandit -r backend/app/services/bookmark_service.py
    - Run: bandit -r backend/app/api/v1/bookmarks.py
    - No HIGH or CRITICAL severity issues
    - Any exceptions documented and justified

[ ] 4. Secrets Management
    - No hardcoded secrets (API keys, passwords)
    - Secrets in environment variables
    - Secrets not committed to git
    - No secrets in log messages
```

**Auto-Fail Criteria**:
- ❌ SQL injection vulnerability
- ❌ Authentication bypass
- ❌ Authorization missing (users can access others' bookmarks)
- ❌ Hardcoded secrets

**Verification Commands**:
```bash
# Security scan
cd backend
bandit -r app/services/bookmark_service.py app/api/v1/bookmarks.py

# Check for secrets in code
grep -r "password\|secret\|api_key" app/services/bookmark_service.py app/api/v1/bookmarks.py

# Check authorization
# Test: User A cannot delete User B's bookmark
pytest tests/integration/api/test_bookmarks_api.py::test_delete_bookmark_unauthorized
```

---

### ✅ Checklist 5: Code Quality Verification 📊 HIGH

**Triggered**: ALWAYS

```markdown
[ ] 1. Linting
    - Run: ruff check backend/
    - No errors
    - Warnings documented if any

[ ] 2. Type Checking
    - Run: mypy backend/app/services/bookmark_service.py
    - Run: mypy backend/app/api/v1/bookmarks.py
    - No type errors
    - All functions have type hints

[ ] 3. Code Structure
    - Files in correct locations:
      * backend/app/models/episode_bookmark.py
      * backend/app/schemas/bookmark.py
      * backend/app/services/bookmark_service.py
      * backend/app/api/v1/bookmarks.py
    - No circular imports
    - Proper separation of concerns

[ ] 4. Documentation
    - All functions have docstrings (Google style)
    - Complex logic has inline comments
    - No TODO comments in production code
    - No placeholder/stub functions
```

**Verification Commands**:
```bash
cd backend

# Linting
ruff check app/

# Type checking
mypy app/services/bookmark_service.py app/api/v1/bookmarks.py

# Check for TODOs
grep -r "TODO\|FIXME\|XXX" app/services/bookmark_service.py app/api/v1/bookmarks.py
```

---

### ✅ Checklist 6: Performance Verification 📊 MEDIUM

**Triggered**: ALWAYS (database queries)

```markdown
[ ] 1. Database Query Optimization
    - No N+1 queries in list_user_bookmarks()
    - Uses joinedload() for episode and podcast relationships
    - Appropriate indexes used:
      * idx_episode_bookmarks_user_time for list queries
      * idx_episode_bookmarks_episode for status checks
    - Pagination implemented correctly (OFFSET/LIMIT)

[ ] 2. Query Analysis
    - Check query plans for list_user_bookmarks():
      EXPLAIN SELECT ... FROM episode_bookmarks
      JOIN episodes ... JOIN podcasts ...
      WHERE user_id = ? ORDER BY bookmarked_at DESC
      LIMIT ? OFFSET ?
    - Should use index idx_episode_bookmarks_user_time
    - Should not do table scans

[ ] 3. API Response Time
    - All endpoints should respond in < 100ms (p95)
    - List endpoint with 20 items < 150ms
    - No slow queries (> 500ms)
```

**Verification Commands**:
```bash
# Check query plan
psql -d podforger -c "
EXPLAIN ANALYZE
SELECT * FROM episode_bookmarks
WHERE user_id = 1
ORDER BY bookmarked_at DESC
LIMIT 20;
"

# Should show Index Scan using idx_episode_bookmarks_user_time
```

---

### ✅ Checklist 7: Logging & Observability 📊 MEDIUM

**Triggered**: ALWAYS

```markdown
[ ] 1. Structured Logging Present
    - BookmarkService uses structlog
    - Logs include context:
      * user_id
      * episode_id
      * bookmark_id
      * operation (create, delete, list, check)

[ ] 2. Log Levels Correct
    - Info: Successful operations
    - Warning: Authorization failures, duplicate bookmarks
    - Error: Database errors, unexpected failures

[ ] 3. Log Events
    - bookmark.create.attempt
    - bookmark.create.success
    - bookmark.create.already_exists (warning)
    - bookmark.create.episode_not_found (warning)
    - bookmark.delete.attempt
    - bookmark.delete.success
    - bookmark.delete.not_found (warning)
    - bookmark.delete.unauthorized (warning)
    - bookmark.list.attempt
    - bookmark.list.success
```

---

## Review Execution Steps

### Step 1: Run All Tests

```bash
cd backend

# Run all tests
pytest tests/ -v --tb=short

# Generate coverage report
pytest --cov=app/services/bookmark_service \
       --cov=app/api/v1/bookmarks \
       --cov-report=html \
       --cov-report=term-missing

# Expected results:
# - All tests pass (100% pass rate)
# - Coverage ≥ 85% overall
# - Coverage ≥ 90% for BookmarkService
```

### Step 2: Run Database Migration Tests

```bash
cd backend

# Test migration upgrade
alembic upgrade head

# Verify table exists
psql -d podforger -c "\d episode_bookmarks"

# Test migration downgrade
alembic downgrade -1

# Verify table removed
psql -d podforger -c "\d episode_bookmarks"  # Should fail

# Restore
alembic upgrade head
```

### Step 3: Run Security Scans

```bash
cd backend

# Security scan
bandit -r app/services/bookmark_service.py app/api/v1/bookmarks.py -ll

# Check for hardcoded secrets
grep -rn "password\|secret\|api_key\|token" app/services/bookmark_service.py app/api/v1/bookmarks.py
```

### Step 4: Run Code Quality Checks

```bash
cd backend

# Linting
ruff check app/

# Type checking
mypy app/services/bookmark_service.py app/api/v1/bookmarks.py
```

### Step 5: Verify Documentation

```bash
# Check db_datamodel.md updated
git diff docs/db_datamodel.md

# Check api-design.md updated
git diff docs/api-design.md

# Check OpenAPI docs
open http://localhost:8000/docs
```

### Step 6: Manual Endpoint Testing

```bash
# Start backend server
cd backend
uvicorn app.main:app --reload

# Get auth token (replace with actual credentials)
TOKEN=$(curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password"}' \
  | jq -r '.access_token')

# Test POST create bookmark
curl -X POST http://localhost:8000/api/v1/bookmarks \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"episode_id": 1}'

# Test GET list bookmarks
curl -X GET http://localhost:8000/api/v1/bookmarks?page=1&page_size=20 \
  -H "Authorization: Bearer $TOKEN"

# Test GET status
curl -X GET http://localhost:8000/api/v1/bookmarks/status/1 \
  -H "Authorization: Bearer $TOKEN"

# Test DELETE
curl -X DELETE http://localhost:8000/api/v1/bookmarks/1 \
  -H "Authorization: Bearer $TOKEN"
```

---

## Issue Tracking Template

For each issue found, document using this format:

### Issue Template

```markdown
## Issue #N: [Title]

**Severity**: CRITICAL | HIGH | MEDIUM | LOW
**Category**: Security | Database | Tests | Documentation | Code Quality
**Location**: [File path and line number]

**Description**:
[Clear description of the issue]

**Current Behavior**:
[What currently happens]

**Expected Behavior**:
[What should happen according to design doc]

**Fix Required**:
[Specific steps to fix the issue]

**Verification**:
[How to verify the fix works]
```

---

## Review Report Template

**File**: `docs/reports/F032-Part1-code-review-report.md`

```markdown
# F032-Part1 Code Review Report

**Feature**: Episode Bookmarking/Favorites - Backend API
**Review Date**: YYYY-MM-DD
**Reviewer**: AI Code Reviewer Agent
**Implementation Status**: Complete
**Review Status**: PASS | FAIL

---

## Executive Summary

[Brief summary of review findings]

- Total Issues Found: X
  - CRITICAL: X
  - HIGH: X
  - MEDIUM: X
  - LOW: X

**Decision**: PASS | FAIL

---

## Checklist Results

### ✅ Database Migration Verification: PASS | FAIL
[Details of verification]

### ✅ API Endpoint Alignment: PASS | FAIL
[Details of verification]

### ✅ TDD Verification: PASS | FAIL
[Details of verification]

### ✅ Security Verification: PASS | FAIL
[Details of verification]

### ✅ Code Quality: PASS | FAIL
[Details of verification]

### ✅ Performance: PASS | FAIL
[Details of verification]

### ✅ Logging & Observability: PASS | FAIL
[Details of verification]

---

## Issues Found

[List all issues using Issue Template format]

---

## Test Coverage Report

- Overall Coverage: X%
- Service Layer Coverage: X%
- API Layer Coverage: X%
- Total Tests: X
  - Unit Tests: X
  - Integration Tests: X

---

## Recommendations

[List recommendations for improvement]

---

## Conclusion

[Final assessment and decision]

**Decision**: PASS | FAIL

**Rationale**: [Explain decision based on severity criteria]

**Next Steps**:
- If PASS: Ready for merge and Part 2 implementation
- If FAIL: Developer must fix all CRITICAL and HIGH issues

---

**Review Complete**
```

---

## Pass/Fail Decision Matrix

### PASS Criteria

Implementation PASSES code review if ALL of the following are true:

- ✅ **ZERO CRITICAL issues**
- ✅ **ZERO HIGH issues** (or all documented and approved)
- ✅ All tests pass (100% pass rate)
- ✅ Test coverage ≥ 85% overall, ≥ 90% service layer
- ✅ Database migration tested successfully
- ✅ Documentation updated (`db_datamodel.md`, `api-design.md`)
- ✅ No security vulnerabilities
- ✅ Linting and type checking pass

### FAIL Criteria

Implementation FAILS code review if ANY of the following are true:

- ❌ **ANY CRITICAL issues found**
- ❌ **ANY unresolved HIGH issues**
- ❌ Test coverage < 85%
- ❌ Any tests failing
- ❌ Database migration missing or broken
- ❌ Documentation not updated
- ❌ Security vulnerabilities present
- ❌ Authorization checks missing

---

## Final Review Decision

After completing all checklists, make the final decision:

### If PASS:
1. Generate review report with PASS decision
2. Document any MEDIUM/LOW issues for future improvement
3. Mark implementation as ready for merge
4. Notify that Part 2 (Frontend) can begin

### If FAIL:
1. Generate review report with FAIL decision
2. List all CRITICAL and HIGH issues with fix instructions
3. Return to Developer Agent for fixes
4. Schedule re-review after fixes complete

---

**Review Complete - Execute with thoroughness and precision!**

---

**Document End - F032-Part1 Code Review Prompt**
