# Code Review Prompt: F031-Part2 - Playback History Backend API Endpoints

**Feature ID**: F031-Part2
**Design Document**: `docs/design/F031-Part2-Backend-API.md`
**Implementation Report**: `docs/reports/F031-Part2-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: F031-Part2 - Playback History and Resume: Backend API Endpoints
**Design Document**: `docs/design/F031-Part2-Backend-API.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [x] Design document: `docs/design/F031-Part2-Backend-API.md`
- [x] Implementation report: `docs/reports/F031-Part2-implementation-report.md`
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/api-design.md` (verify updates with 8 new endpoints)

**Understand**:
- What was supposed to be implemented? (8 API endpoints, Pydantic schemas, integration tests)
- What was actually implemented (per implementation report)?
- What are the critical verification points? (API alignment, authentication, authorization, tests)
- What are the acceptance criteria? (See design doc Section 10)

---

### 2. Review Process

You will review the code in **6 stages**, each with specific checklists and verification steps:

```
Stage 1: Database Changes Verification ⚠️ CRITICAL (N/A for Part 2)
Stage 2: API Endpoint Alignment ⚠️ CRITICAL
Stage 3: TDD Compliance ⚠️ CRITICAL
Stage 4: Security Review ⚠️ HIGH
Stage 5: Code Quality Review 📊 MEDIUM
Stage 6: Performance Review 📊 MEDIUM
```

For each stage, you will:
1. Run verification commands
2. Check against checklists
3. Document findings with severity levels
4. Make PASS/FAIL determination

---

## Stage 1: Database Changes Verification ⚠️ CRITICAL

### 1.1 Check If Database Changes Were Expected

**Question**: Does the design document (Section 2) indicate database schema changes?

- [x] **NO** - No database changes expected (Part 2 uses schema from Part 1) → Skip to Stage 2

---

### Stage 1 Summary

**Database Changes Review Result**: [x] N/A - No database changes in Part 2

---

## Stage 2: API Endpoint Alignment Verification ⚠️ CRITICAL

### 2.1 Check If API Changes Were Expected

**Question**: Does the design document (Section 3) indicate API endpoint changes?

- [x] **YES** - API changes expected (8 new endpoints) → Proceed with verification below

---

### 2.2 API Endpoint Existence Verification

**Commands to Run**:
```bash
# Check if router file exists
ls -la backend/app/api/v1/playback.py

# Check endpoint definitions
rg "@router\.(post|get|patch|delete)" backend/app/api/v1/playback.py

# Count endpoints
rg "@router\.(post|get|patch|delete)" backend/app/api/v1/playback.py | wc -l
```

**Checklist**:
- [ ] Router file exists: `backend/app/api/v1/playback.py`
- [ ] 8 endpoints defined (not more, not less)
- [ ] Endpoints are:
  - [ ] POST /progress
  - [ ] GET /progress/{episode_id}
  - [ ] DELETE /progress/{episode_id}
  - [ ] GET /history
  - [ ] PATCH /history/{episode_id}/complete
  - [ ] PATCH /history/{episode_id}/favorite
  - [ ] GET /continue-listening
  - [ ] GET /stats

**Critical Issues** (FAIL if any found):
- ❌ **Router file does not exist**
- ❌ **Fewer than 8 endpoints implemented**
- ❌ **Endpoint URLs don't match design doc**

---

### 2.3 Backend/Frontend URL Alignment

**Commands to Run**:
```bash
# Extract all endpoint paths
rg '@router\.(post|get|patch|delete)\("([^"]+)"' backend/app/api/v1/playback.py -o

# Compare with design doc Section 3.1
```

**Verification Table** (from design doc Section 3.2):
| Backend URL | Expected URL | Match? |
|-------------|--------------|--------|
| POST /progress | POST /playback/progress | [ ] |
| GET /progress/{episode_id} | GET /playback/progress/{episode_id} | [ ] |
| DELETE /progress/{episode_id} | DELETE /playback/progress/{episode_id} | [ ] |
| GET /history | GET /playback/history | [ ] |
| PATCH /history/{episode_id}/complete | PATCH /playback/history/{episode_id}/complete | [ ] |
| PATCH /history/{episode_id}/favorite | PATCH /playback/history/{episode_id}/favorite | [ ] |
| GET /continue-listening | GET /playback/continue-listening | [ ] |
| GET /stats | GET /playback/stats | [ ] |

**Checklist**:
- [ ] All 8 backend URLs match design doc exactly
- [ ] Path parameters consistent (`{episode_id}` not `{id}`)
- [ ] Router prefix is `/playback` (check `APIRouter(prefix="/playback")`)
- [ ] No typos in endpoint paths

**Critical Issues** (FAIL if any found):
- ❌ **Backend URL does not match design doc**
- ❌ **Path parameter name mismatch (e.g., `{id}` instead of `{episode_id}`)**

---

### 2.4 Pydantic Schema Verification

**Commands to Run**:
```bash
# Check if schemas file exists
ls -la backend/app/schemas/playback.py

# List all schema classes
rg "^class.*\(BaseModel\)" backend/app/schemas/playback.py

# Check for camelCase aliases
rg "alias=" backend/app/schemas/playback.py
```

**Checklist**:
- [ ] Schemas file exists: `backend/app/schemas/playback.py`
- [ ] Request schemas defined:
  - [ ] PlaybackProgressRequest
- [ ] Response schemas defined:
  - [ ] PlaybackProgressResponse
  - [ ] PlaybackHistoryResponse
  - [ ] PlaybackHistoryListResponse
  - [ ] ContinueListeningResponse
  - [ ] PlaybackStatsResponse
- [ ] All schemas use camelCase aliases for JSON (e.g., `alias="episodeId"`)
- [ ] All schemas have `Config` with `populate_by_name = True`
- [ ] Request schemas use Pydantic validators (Field constraints: gt, ge, le)

**Critical Issues** (FAIL if any found):
- ❌ **Schemas file does not exist**
- ❌ **Missing required schemas**
- ❌ **Schemas use snake_case in JSON (not camelCase)**

**High Issues** (should fix):
- 🟠 **Missing Field validators (e.g., episode_id not > 0)**
- 🟠 **Missing `populate_by_name = True` (breaks frontend compatibility)**

---

### 2.5 Request/Response Schema Validation

**Manual Review**: Check each endpoint against design doc Section 3.1

**Endpoint 1: POST /progress**
- [ ] Request schema: PlaybackProgressRequest
- [ ] Request fields match design doc:
  - [ ] episodeId (int, > 0)
  - [ ] currentPositionSeconds (int, >= 0)
  - [ ] episodeDurationSeconds (int | None, >= 0)
  - [ ] completionPercentage (int, 0-100)
  - [ ] listenTimeSeconds (int, >= 0)
  - [ ] device (str | None, max 100 chars)
- [ ] Response schema: PlaybackProgressResponse
- [ ] Response fields match design doc (progressId, userId, episodeId, etc.)

**Endpoint 2: GET /progress/{episode_id}**
- [ ] Response schema: PlaybackProgressResponse
- [ ] 404 error when no progress exists

**Endpoint 3: DELETE /progress/{episode_id}**
- [ ] Returns 204 No Content on success
- [ ] Returns 404 when no record exists

**Endpoint 4: GET /history**
- [ ] Query parameters: limit, offset, includeCompleted, podcastId
- [ ] Response schema: PlaybackHistoryListResponse
- [ ] Response has total, limit, offset, history fields
- [ ] History items have episode/podcast metadata (titles, cover images)

**Endpoint 5: PATCH /history/{episode_id}/complete**
- [ ] Response includes isCompleted, completionPercentage fields

**Endpoint 6: PATCH /history/{episode_id}/favorite**
- [ ] Response includes isFavorite field

**Endpoint 7: GET /continue-listening**
- [ ] Query parameter: limit (default 5, max 10)
- [ ] Response schema: ContinueListeningResponse
- [ ] Response includes currentPositionSeconds, episodeDurationSeconds

**Endpoint 8: GET /stats**
- [ ] Response schema: PlaybackStatsResponse
- [ ] Response has totalEpisodesPlayed, totalListenTimeHours, mostPlayedPodcast fields

**Critical Issues** (FAIL if any found):
- ❌ **Request/response schema doesn't match design doc**
- ❌ **Missing required fields**
- ❌ **Field types don't match (e.g., string instead of int)**

---

### 2.6 docs/api-design.md Update Verification

**Commands to Run**:
```bash
# Check if api-design.md was modified
git diff docs/api-design.md

# Search for playback endpoints
rg "POST /api/v1/playback/progress" docs/api-design.md
rg "GET /api/v1/playback/history" docs/api-design.md
```

**Checklist**:
- [ ] `docs/api-design.md` has been modified (in git diff)
- [ ] All 8 endpoints documented in api-design.md
- [ ] Each endpoint has:
  - [ ] Description
  - [ ] Authentication requirements
  - [ ] Authorization requirements
  - [ ] Request body/parameters (with examples)
  - [ ] Response schemas (with examples)
  - [ ] Error codes (400, 401, 404, etc.)
- [ ] Examples use camelCase in JSON
- [ ] Examples match actual implementation

**Critical Issues** (FAIL if any found):
- ❌ **API endpoints implemented but `docs/api-design.md` NOT updated**
- ❌ **Missing endpoint documentation**
- ❌ **Documentation doesn't match implementation (examples wrong)**

---

### Stage 2 Summary

**API Alignment Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Existence Verification

**Commands to Run**:
```bash
# Find integration test file
find backend/tests -name "*playback*api*.py"

# Count test cases
pytest --collect-only backend/tests/integration/test_playback_api.py | grep "test_" | wc -l
```

**Checklist**:
- [ ] Integration test file exists: `backend/tests/integration/test_playback_api.py`
- [ ] Integration tests exist (≥40 tests total):
  - [ ] Record progress tests (≥8 tests)
  - [ ] Get resume position tests (≥5 tests)
  - [ ] Delete progress tests (≥4 tests)
  - [ ] Get history tests (≥10 tests)
  - [ ] Mark completed tests (≥4 tests)
  - [ ] Toggle favorite tests (≥4 tests)
  - [ ] Continue listening tests (≥5 tests)
  - [ ] Statistics tests (≥5 tests)
- [ ] Tests cover main functionality (all endpoints)
- [ ] Tests cover authentication (401 Unauthorized)
- [ ] Tests cover authorization (user-scoped data)
- [ ] Tests cover error cases (400, 404)
- [ ] Tests cover pagination (limit, offset)

**Critical Issues** (FAIL if any found):
- ❌ **No integration tests exist for implemented endpoints**
- ❌ **Tests only cover happy path, no error cases**
- ❌ **< 40 total tests (design doc requires 40+)**
- ❌ **No authentication tests (missing 401 checks)**

---

### 3.2 Test Execution Verification

**Commands to Run**:
```bash
# Run integration tests
cd backend
pytest -v tests/integration/test_playback_api.py

# Check for skipped tests
pytest -v tests/integration/test_playback_api.py | grep "SKIPPED"

# Check for test failures
pytest -v tests/integration/test_playback_api.py | grep "FAILED"
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] No skipped tests (unless explicitly justified)
- [ ] No test failures
- [ ] Tests execute in reasonable time (< 30 seconds total for Part 2)

**Critical Issues** (FAIL if any found):
- ❌ **Any tests failing**
- ❌ **Tests skipped without justification**

---

### 3.3 Test Coverage Verification

**Commands to Run**:
```bash
# Run coverage analysis
cd backend
pytest --cov=app/api/v1/playback --cov=app/schemas/playback \
       --cov-report=term-missing --cov-report=html \
       tests/integration/test_playback_api.py

# Check overall coverage percentage
pytest --cov=app/api/v1/playback --cov=app/schemas/playback \
       --cov-report=term tests/integration/test_playback_api.py | grep "TOTAL"
```

**Checklist**:
- [ ] Overall test coverage ≥ 85%
- [ ] API router coverage ≥ 85%
- [ ] Pydantic schemas coverage ≥ 85%
- [ ] All endpoints covered (8 endpoints tested)
- [ ] All error paths covered (401, 404, 400)
- [ ] Authentication logic covered (JWT dependency)
- [ ] Authorization logic covered (user-scoped queries)

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85%**
- ❌ **Critical endpoints not tested (POST /progress, GET /history)**
- ❌ **Authentication/authorization not tested**

**Coverage Analysis**:
- Overall Coverage: XX%
- API Router: XX%
- Pydantic Schemas: XX%
- Uncovered Lines: [List files with uncovered lines]

---

### 3.4 Test Quality Review

**Manual Review**: Read test code for quality

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on each other)
- [ ] Tests use descriptive names:
  - [ ] `test_record_progress_creates_new_progress`
  - [ ] `test_record_progress_requires_authentication`
  - [ ] `test_get_history_pagination_works`
  - [ ] `test_toggle_favorite_returns_404_if_no_history`
- [ ] Tests cover happy path AND error cases
- [ ] Tests use test database session (AsyncSession fixture)
- [ ] Tests create test users and episodes (fixtures)
- [ ] Async tests use `@pytest.mark.asyncio`
- [ ] No hardcoded values (use factories or fixtures)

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
bandit -r app/api/v1/playback.py app/schemas/playback.py -f json -o bandit_report.json

# Show high/critical issues only
bandit -r app/api/v1/playback.py app/schemas/playback.py -ll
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

### 4.2 Authentication Verification

**Manual Review**: Check all endpoints require authentication

**Commands to Run**:
```bash
# Search for get_current_user dependency
rg "get_current_user" backend/app/api/v1/playback.py

# Count how many endpoints use get_current_user
rg "Depends\(get_current_user\)" backend/app/api/v1/playback.py | wc -l
```

**Checklist**:
- [ ] All 8 endpoints use `Depends(get_current_user)` parameter
- [ ] No endpoints bypass authentication
- [ ] JWT token extracted from Authorization header (via dependency)
- [ ] Invalid/missing token returns 401 Unauthorized

**Pattern to Verify**:
```python
@router.post("/progress")
async def record_progress(
    request: PlaybackProgressRequest,
    current_user: User = Depends(get_current_user),  # ✅ Authentication
    db: AsyncSession = Depends(get_db)
):
    user_id = current_user.user_id
    # ...
```

**Critical Issues** (FAIL if any found):
- ❌ **Endpoint does not require authentication (missing get_current_user)**
- ❌ **< 8 endpoints with get_current_user (some endpoints unprotected)**

---

### 4.3 Authorization Verification

**Manual Review**: Check user can only access their own data

**Commands to Run**:
```bash
# Search for user_id usage
rg "user_id = current_user\.user_id" backend/app/api/v1/playback.py

# Verify no user_id from request body
rg "request\.user_id" backend/app/api/v1/playback.py
```

**Checklist**:
- [ ] User ID extracted from JWT token (`user_id = current_user.user_id`)
- [ ] User ID NOT accepted from request body
- [ ] Service layer called with user_id from JWT
- [ ] No endpoint allows user to access other users' data
- [ ] Tests verify authorization (user A cannot see user B's data)

**Pattern to Verify**:
```python
@router.get("/history")
async def get_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    user_id = current_user.user_id  # ✅ From JWT, not from request

    service = PlaybackHistoryService(db)
    history = await service.get_user_history(user_id=user_id)  # ✅ User-scoped
    return history
```

**Critical Issues** (FAIL if any found):
- ❌ **user_id accepted from request body (authorization bypass)**
- ❌ **User can access other users' data**
- ❌ **No authorization tests (user A accessing user B's data)**

---

### 4.4 Input Validation

**Manual Review**: Check all inputs validated via Pydantic

**Checklist**:
- [ ] POST /progress validates:
  - [ ] episodeId > 0
  - [ ] currentPositionSeconds >= 0
  - [ ] completionPercentage 0-100
  - [ ] listenTimeSeconds >= 0
  - [ ] device max length 100
- [ ] GET /history validates:
  - [ ] limit 1-100
  - [ ] offset >= 0
- [ ] GET /continue-listening validates:
  - [ ] limit 1-10
- [ ] Episode existence checked (404 if not found)
- [ ] Validation errors return 422 Unprocessable Entity (Pydantic default)

**High Issues** (should fix):
- 🟠 **Missing input validation (no Field constraints)**
- 🟠 **Validation allows negative values**
- 🟠 **Episode existence not checked (allows invalid episode_id)**

---

### 4.5 SQL Injection Prevention

**Manual Review**: Check database queries

**Commands to Run**:
```bash
# Search for string interpolation in SQL
rg "f\".*SELECT|INSERT|UPDATE|DELETE" backend/app/api/v1/playback.py

# Search for direct SQL execution
rg "execute\(f\"" backend/app/api/v1/playback.py
```

**Checklist**:
- [ ] All queries use SQLAlchemy ORM via service layer
- [ ] No string interpolation in SQL
- [ ] No raw SQL execution in API layer
- [ ] Service layer methods used (PlaybackHistoryService, PlaybackProgressService)

**Critical Issues** (FAIL if any found):
- ❌ **SQL injection vulnerability found**
- ❌ **String interpolation used in SQL queries**

---

### 4.6 Error Disclosure

**Manual Review**: Check error responses don't leak sensitive information

**Checklist**:
- [ ] Error responses use generic messages ("Episode not found", not "Episode 123 doesn't exist in production database")
- [ ] No stack traces in production errors
- [ ] No database error messages exposed to user
- [ ] HTTPException used with appropriate status codes (400, 401, 404)

**Example**:
```python
if not progress:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="No playback progress found for this episode"  # ✅ Generic message
    )
```

**Medium Issues** (can defer):
- 🟡 **Error messages too verbose (leak implementation details)**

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
ruff check app/api/v1/playback.py app/schemas/playback.py

# Run MyPy type checker
mypy app/api/v1/playback.py app/schemas/playback.py
```

**Checklist**:
- [ ] Ruff check passes (no errors)
- [ ] MyPy check passes (no errors)
- [ ] Code follows PEP 8 style guidelines
- [ ] Type hints present on all function parameters and return types
- [ ] Async functions properly annotated

**Medium Issues** (can defer):
- 🟡 **Linting errors found**
- 🟡 **Type hints missing**

---

### 5.2 Code Structure

**Manual Review**: Examine code organization

**Checklist**:
- [ ] API endpoints in `app/api/v1/playback.py`
- [ ] Pydantic schemas in `app/schemas/playback.py`
- [ ] Integration tests in `tests/integration/test_playback_api.py`
- [ ] Endpoints are small and focused (< 30 lines ideally)
- [ ] No code duplication between endpoints
- [ ] Proper separation of concerns (router calls service layer)
- [ ] Clear naming conventions followed (snake_case for Python, camelCase for JSON)

**Medium Issues** (can defer):
- 🟡 **Code duplication found**
- 🟡 **Endpoints too long (> 50 lines)**
- 🟡 **Business logic in router (should be in service layer)**

---

### 5.3 Documentation

**Manual Review**: Check code comments and docstrings

**Checklist**:
- [ ] All endpoints have docstrings
- [ ] Docstrings explain what endpoint does (purpose)
- [ ] Complex logic has explanatory comments
- [ ] No commented-out code
- [ ] No TODO comments in production code
- [ ] Pydantic schemas have class docstrings

**Example**:
```python
@router.post("/progress", response_model=PlaybackProgressResponse)
async def record_progress(
    request: PlaybackProgressRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Record playback progress (position + completion percentage)

    Call this endpoint every 30 seconds during playback to save user's position.
    This endpoint is idempotent - sending the same position multiple times is safe.
    """
    # Implementation...
```

**Medium Issues** (can defer):
- 🟡 **Missing docstrings**
- 🟡 **Commented-out code found**
- 🟡 **TODO comments in production code**

---

### 5.4 Pydantic Schema Quality

**Manual Review**: Check schema design

**Checklist**:
- [ ] Schemas use proper Field validators (gt, ge, le)
- [ ] Schemas use descriptive field names
- [ ] camelCase aliases match design doc exactly
- [ ] `Config.populate_by_name = True` in all schemas
- [ ] `Config.from_attributes = True` in response schemas (for ORM models)
- [ ] Optional fields properly typed (int | None)

**Example**:
```python
class PlaybackProgressRequest(BaseModel):
    episode_id: int = Field(..., gt=0, alias="episodeId")
    current_position_seconds: int = Field(..., ge=0, alias="currentPositionSeconds")

    class Config:
        populate_by_name = True  # ✅ Allow both snake_case and camelCase
```

**High Issues** (should fix):
- 🟠 **Missing `populate_by_name = True` (breaks frontend compatibility)**

**Medium Issues** (can defer):
- 🟡 **Missing Field validators**
- 🟡 **Alias names don't match design doc**

---

### Stage 5 Summary

**Code Quality Review Result**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Medium Issues Found**: [List any medium issues]

---

## Stage 6: Performance Review 📊 MEDIUM

### 6.1 API Response Time

**Manual Review**: Check for performance bottlenecks

**Checklist**:
- [ ] Endpoints use service layer (no inline database queries)
- [ ] Service layer queries are optimized (use indexes from Part 1)
- [ ] Pagination implemented for GET /history (limit/offset)
- [ ] Pagination implemented for GET /continue-listening (limit)
- [ ] No N+1 queries (single query with JOINs for history)
- [ ] Async/await used correctly for I/O operations

**Example Optimized Query** (GET /history):
```python
# ✅ Single query with joins (no N+1)
history = await service.get_user_history(user_id, limit, offset)
# Service layer uses JOIN to get episode and podcast metadata
```

**High Issues** (should fix):
- 🟠 **N+1 query detected (history endpoint)**
- 🟠 **Missing pagination (unbounded query)**

**Medium Issues** (can defer):
- 🟡 **Query could be optimized**

---

### 6.2 Caching

**Manual Review**: Check if caching is needed

**Question**: Does the design doc (Section 7.2) indicate caching required?

- [x] **YES** - Caching strategy specified (Redis, 1-5 min TTL)

**Checklist**:
- [ ] Caching implemented for GET /history (1 min TTL)
- [ ] Caching implemented for GET /stats (5 min TTL)
- [ ] Caching implemented for GET /continue-listening (1 min TTL)
- [ ] Cache invalidation on POST /progress
- [ ] Cache keys use consistent pattern

**Medium Issues** (can defer):
- 🟡 **Caching not implemented (design doc requires it)**
- 🟡 **Cache invalidation missing**

**Note**: Caching can be implemented in a follow-up PR if not critical for MVP.

---

### 6.3 Database Query Performance

**Manual Review**: Verify indexes are used

**Checklist**:
- [ ] GET /history uses index: `idx_playback_history_last_played` (user_id, last_played_at DESC)
- [ ] GET /continue-listening uses partial index: `idx_playback_history_incomplete` (WHERE is_completed = FALSE)
- [ ] GET /progress/{episode_id} uses index: `idx_playback_progress_user_id`
- [ ] Service layer queries use WHERE clauses that match indexes

**Medium Issues** (can defer):
- 🟡 **Query doesn't use available index**

---

### Stage 6 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Performance Issues Found**: [List any performance issues]

---

## Final Review Decision

### Review Summary

**Stage 1: Database Changes**: [x] N/A

**Stage 2: API Alignment**: [ ] PASS  [ ] FAIL

**Stage 3: TDD Compliance**: [ ] PASS  [ ] FAIL

**Stage 4: Security**: [ ] PASS  [ ] FAIL

**Stage 5: Code Quality**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Stage 6: Performance**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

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
- **PASS**: Zero CRITICAL issues + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

**FINAL DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

**Justification**: [Explain why PASS or FAIL]

---

## Output: Code Review Report

Generate a comprehensive code review report:

**File**: `docs/reports/F031-Part2-code-review-report.md`
**Template**: Use `docs/reports/template/Code-Review-Report-Template.md`

**Report Must Include**:
- Review summary (all stages)
- Issues found (categorized by severity)
- PASS/FAIL decision
- Recommendations for next steps
- Verification commands used
- Test coverage results (exact percentage)
- Security scan results
- API endpoint alignment verification table

---

## If Review FAILS

If the review results in **FAIL**, the next step is:

1. **Launch Fixer Agent** to resolve CRITICAL and HIGH issues
2. **Provide Code Review Report** to Fixer Agent
3. **Re-run Code Review** after fixes are applied

---

## If Review PASSES

If the review results in **PASS**:

1. **Generate Final Code Review Report** with PASS status
2. **F031-Part2 is ready for merge** (pending human approval if needed)
3. **Proceed to F031-Part3** (Frontend Integration)

---

**Review Prompt End**
