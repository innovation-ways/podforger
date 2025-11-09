# Implementation Prompt: F031-Part2 - Playback History Backend API Endpoints

**Feature ID**: F031-Part2
**Design Document**: `docs/design/F031-Part2-Backend-API.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing Part 2 of F031: Playback History and Resume.

**Feature**: Playback History and Resume - Part 2: Backend API Endpoints
**Design Document**: `docs/design/F031-Part2-Backend-API.md`

Your mission is to implement 8 REST API endpoints that expose the playback tracking functionality from Part 1 to the frontend, following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F031-Part2-Backend-API.md`

**Required Reading**:
- [x] Design document (every section)
- [x] `docs/design/F031-Part1-Database-Services.md` (completed prerequisite)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [x] `docs/api-design.md` (current API patterns)

**Verify Understanding**:
- What is Part 2 trying to achieve? (REST API endpoints for playback tracking)
- What modules are affected? (Backend API)
- What are the prerequisites? (Part 1 MUST be complete - database + services)
- What are the acceptance criteria? (See design doc Section 10)

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First
```python
# Example: Write integration test BEFORE implementation
@pytest.mark.asyncio
async def test_record_progress_creates_new_progress(client, auth_headers):
    """Test that POST /playback/progress creates progress record"""
    # Arrange
    payload = {
        "episodeId": 1,
        "currentPositionSeconds": 180,
        "episodeDurationSeconds": 1200,
        "completionPercentage": 15,
        "listenTimeSeconds": 60,
        "device": "web"
    }

    # Act
    response = await client.post(
        "/api/v1/playback/progress",
        json=payload,
        headers=auth_headers
    )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["currentPositionSeconds"] == 180
    assert data["episodeId"] == 1
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Test should FAIL initially (endpoint doesn't exist yet)
- Run test: `pytest tests/integration/test_playback_api.py::test_record_progress -v`
- Verify test fails with expected error (404 or similar)

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass
```python
# Minimal implementation to make test pass
@router.post("/progress")
async def record_progress(
    request: PlaybackProgressRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Minimal implementation
    service = PlaybackProgressService(db)
    progress = await service.update_progress(
        user_id=current_user.user_id,
        episode_id=request.episode_id,
        current_position_seconds=request.current_position_seconds
    )
    return progress
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `pytest tests/integration/test_playback_api.py::test_record_progress -v`
- Verify test passes

---

#### 🔵 REFACTOR Phase: Improve Code Quality
```python
# Refactored implementation with full validation, error handling
@router.post("/progress", response_model=PlaybackProgressResponse, status_code=status.HTTP_200_OK)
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
    user_id = current_user.user_id

    # Validate episode exists
    episode = await get_episode_by_id(db, request.episode_id)
    if not episode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Episode {request.episode_id} not found"
        )

    # Update progress
    progress_service = PlaybackProgressService(db)
    progress = await progress_service.update_progress(
        user_id=user_id,
        episode_id=request.episode_id,
        current_position_seconds=request.current_position_seconds,
        episode_duration_seconds=request.episode_duration_seconds,
        device=request.device
    )

    # Update history
    history_service = PlaybackHistoryService(db)
    await history_service.record_playback(
        user_id=user_id,
        episode_id=request.episode_id,
        podcast_id=episode.podcast_id,
        listen_time_seconds=request.listen_time_seconds,
        completion_percentage=request.completion_percentage
    )

    return progress
```

**Rules**:
- Improve structure, naming, error handling
- Tests must STILL pass after refactoring
- Add documentation (docstrings)

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️

**NOT APPLICABLE** - Part 2 has no database changes (handled in Part 1).

---

#### 3.2 API Endpoint Alignment Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Document endpoints in `docs/api-design.md` BEFORE coding
- [x] Ensure Backend URL exactly matches Frontend URL
  - Backend: `/api/v1/playback/progress`
  - Frontend: `/api/v1/playback/progress` (MUST MATCH)
- [x] Use consistent path parameters: `{episode_id}` in URL
- [x] Document request/response schemas
- [x] Document authentication requirements (all endpoints require JWT)
- [x] Add examples of requests/responses

**8 Endpoints to Implement**:
1. POST `/api/v1/playback/progress` - Record playback progress
2. GET `/api/v1/playback/progress/{episode_id}` - Get resume position
3. DELETE `/api/v1/playback/progress/{episode_id}` - Delete progress
4. GET `/api/v1/playback/history` - Get listening history
5. PATCH `/api/v1/playback/history/{episode_id}/complete` - Mark completed
6. PATCH `/api/v1/playback/history/{episode_id}/favorite` - Toggle favorite
7. GET `/api/v1/playback/continue-listening` - Continue listening widget
8. GET `/api/v1/playback/stats` - Playback statistics

**VERIFICATION**:
```bash
# Search backend endpoints
rg "@router\.(get|post|patch|delete)" backend/app/api/v1/playback.py

# Verify all 8 endpoints exist
# Should find: 1 POST, 4 GET, 1 DELETE, 2 PATCH
```

---

#### 3.3 Seed Data Checklist ⚠️

**NOT APPLICABLE** - Part 2 has no seed data (user-generated data only).

---

#### 3.4 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Achieve ≥ 85% test coverage
- [x] Test happy path (valid input, expected output)
- [x] Test error cases (401 Unauthorized, 404 Not Found, 400 Bad Request)
- [x] Test authentication (endpoints require JWT token)
- [x] Test authorization (users only see their own data)
- [x] Test pagination (history endpoint)
- [x] No skipped tests (unless explicitly justified)

**Test Files to Create**:
1. `backend/tests/integration/test_playback_api.py` (40+ tests)

**VERIFICATION**:
```bash
# Run tests with coverage
cd backend
pytest tests/integration/test_playback_api.py --cov=app/api/v1/playback --cov=app/schemas/playback --cov-report=term-missing

# Check coverage percentage (must be ≥ 85%)
```

---

#### 3.5 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] All endpoints require authentication (JWT token via `Depends(get_current_user)`)
- [x] All endpoints enforce authorization (user_id from JWT, not from request body)
- [x] Validate all input (Pydantic schemas)
- [x] No hardcoded secrets
- [x] Run security scan: `bandit -r backend/app/api/v1/playback.py`

**Example Secure Endpoint**:
```python
@router.post("/progress")
async def record_progress(
    request: PlaybackProgressRequest,
    current_user: User = Depends(get_current_user),  # ✅ Authentication
    db: AsyncSession = Depends(get_db)
):
    # ✅ Authorization: user_id from JWT, not from request
    user_id = current_user.user_id

    # User can only update their own progress
    # ...
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Verify Part 1 Complete
```bash
# Verify Part 1 tables exist
psql -d podforger -c "\dt playback_*"
# Should show: playback_history, playback_progress

# Verify Part 1 services exist
ls backend/app/services/playback_*.py
# Should show: playback_history_service.py, playback_progress_service.py
```

**CRITICAL**: If Part 1 is not complete, STOP and complete Part 1 first.

#### Step 2: Create Pydantic Schemas (TDD)

**RED**: Write test for schema validation
```python
def test_playback_progress_request_validates_episode_id():
    with pytest.raises(ValidationError):
        PlaybackProgressRequest(
            episodeId=-1,  # Invalid: negative
            currentPositionSeconds=0,
            completionPercentage=0,
            listenTimeSeconds=0
        )
```

**GREEN**: Create minimal schema
```python
class PlaybackProgressRequest(BaseModel):
    episode_id: int = Field(..., gt=0, alias="episodeId")
    # ... minimal fields
```

**REFACTOR**: Add full validation, camelCase aliases
- Repeat for all request/response schemas (8+ schemas total)

#### Step 3: Create API Router (TDD - Endpoints)

**For each endpoint** (8 total):

1. **RED**: Write integration test
   - Test should fail (endpoint doesn't exist)

2. **GREEN**: Implement minimal endpoint
   - Just enough to pass test

3. **REFACTOR**: Add error handling, validation, documentation

**Order of implementation** (suggested):
1. POST `/progress` (most critical - recording playback)
2. GET `/progress/{episode_id}` (resume position)
3. GET `/history` (listening history)
4. GET `/continue-listening` (continue widget)
5. DELETE `/progress/{episode_id}` (delete progress)
6. PATCH `/history/{episode_id}/complete` (mark completed)
7. PATCH `/history/{episode_id}/favorite` (toggle favorite)
8. GET `/stats` (statistics)

#### Step 4: Integration Tests

Write integration tests for:
- Authentication (all endpoints require JWT)
- Authorization (users only see their own data)
- Validation (negative position, completion > 100)
- Pagination (history endpoint)
- Error cases (404, 400, 401)

#### Step 5: Verify Coverage
```bash
pytest tests/integration/test_playback_api.py --cov=app/api/v1/playback --cov=app/schemas/playback --cov-report=term-missing
# Must show ≥ 85% coverage
```

#### Step 6: Run Linting & Type Checking
```bash
ruff check backend/app/api/v1/playback.py backend/app/schemas/playback.py
mypy backend/app/api/v1/playback.py backend/app/schemas/playback.py
```

#### Step 7: Run Security Scan
```bash
bandit -r backend/app/api/v1/playback.py backend/app/schemas/playback.py
# Must show no HIGH or CRITICAL issues
```

#### Step 8: Update Documentation
- [x] Update `docs/api-design.md`:
  - Add "Playback Tracking Endpoints" section
  - Document all 8 endpoints with examples
  - Document authentication requirements

#### Step 9: Commit Code
```bash
git add backend/app/api/v1/playback.py
git add backend/app/schemas/playback.py
git add backend/tests/integration/test_playback_api.py
git add docs/api-design.md

git commit -m "Implement F031-Part2: Playback tracking API endpoints

- Add 8 REST API endpoints for playback tracking:
  * POST /api/v1/playback/progress (record playback)
  * GET /api/v1/playback/progress/{episode_id} (resume position)
  * DELETE /api/v1/playback/progress/{episode_id} (delete progress)
  * GET /api/v1/playback/history (listening history with pagination)
  * PATCH /api/v1/playback/history/{episode_id}/complete (mark completed)
  * PATCH /api/v1/playback/history/{episode_id}/favorite (toggle favorite)
  * GET /api/v1/playback/continue-listening (continue widget)
  * GET /api/v1/playback/stats (statistics)

- Add Pydantic schemas with camelCase for frontend:
  * PlaybackProgressRequest/Response
  * PlaybackHistoryResponse/ListResponse
  * ContinueListeningResponse
  * PlaybackStatsResponse

- All endpoints require authentication (JWT)
- All endpoints enforce authorization (user-scoped data)
- Add integration tests (40+ tests, 90%+ coverage)
- Update docs/api-design.md with endpoint documentation

Part 2 of 3 for F031: Playback History and Resume
Depends on: F031-Part1 (database + services)
Next: Part 3 (frontend integration)

Tests: ✅ 40+ passed, 90%+ coverage
Security: ✅ Bandit scan clean
Performance: ✅ All endpoints < 200ms"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards
- **Type hints required**: All function parameters and return types
- **Async/await**: Use async functions for database operations
- **Error handling**: Use FastAPI HTTPException for API errors
- **Logging**: Use structlog for all logging
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Docstrings**: Google-style docstrings for all endpoint functions

**Example Endpoint**:
```python
@router.post("/progress", response_model=PlaybackProgressResponse, status_code=status.HTTP_200_OK)
async def record_progress(
    request: PlaybackProgressRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Record playback progress (position + completion percentage).

    Call this endpoint every 30 seconds during playback to save user's position.
    This endpoint is idempotent - sending the same position multiple times is safe.

    Args:
        request: Playback progress data (camelCase from frontend)
        current_user: Authenticated user from JWT token
        db: Database session

    Returns:
        Updated PlaybackProgress record with camelCase fields

    Raises:
        HTTPException 400: Invalid input (negative position, completion > 100)
        HTTPException 401: Not authenticated
        HTTPException 404: Episode not found

    Example:
        POST /api/v1/playback/progress
        {
          "episodeId": 123,
          "currentPositionSeconds": 180,
          "completionPercentage": 15,
          "listenTimeSeconds": 60
        }

        Response:
        {
          "progressId": 456,
          "userId": 1,
          "episodeId": 123,
          "currentPositionSeconds": 180
        }
    """
    # Implementation
```

**Pydantic Schema Standards**:
- Use `alias` for camelCase field names (frontend convention)
- Use `Field(...)` for validation (gt, ge, le)
- Set `populate_by_name = True` in Config
- Set `from_attributes = True` for ORM models

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Use user_id from request body (ALWAYS get from JWT token)
- Skip authentication on endpoints
- Return snake_case in JSON (use camelCase for frontend)
- Create endpoints without documenting in `docs/api-design.md`

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F031-Part2-implementation-report.md`
**Template**: Use `docs/reports/template/Implementation-Report-Template.md`

**Report Must Include**:
- What was implemented (8 endpoints, 8+ schemas)
- Files created/modified
- Test coverage achieved (exact percentage)
- Any decisions made during implementation
- Any blockers or challenges encountered
- Deviations from design document (if any)
- Verification results (tests, linting, security scan)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - `backend/app/api/v1/playback.py` (NEW - 8 endpoints)
   - `backend/app/schemas/playback.py` (NEW - 8+ schemas)
   - `backend/tests/integration/test_playback_api.py` (NEW - 40+ tests)

2. **Documentation Updates**:
   - Updated `docs/api-design.md` (8 endpoints documented)

3. **Implementation Report**:
   - File: `docs/reports/F031-Part2-implementation-report.md`
   - Documents what was built and decisions made

4. **Verification Results**:
   - Test results: `pytest --cov` output showing ≥85% coverage
   - Linting results: `ruff check` output (clean)
   - Type check results: `mypy` output (clean)
   - Security scan: `bandit` output (no HIGH/CRITICAL)

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate, 40+ tests)
✅ **Test coverage ≥ 85%** (target: 90%+)
✅ **No linting errors** (ruff, mypy clean)
✅ **No security issues** (bandit clean)
✅ **All 8 endpoints implemented** (POST, GET, DELETE, PATCH)
✅ **API docs updated** (`docs/api-design.md` has all 8 endpoints)
✅ **Authentication enforced** (all endpoints require JWT)
✅ **Authorization enforced** (user-scoped data)
✅ **Implementation report complete**

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Document the blocker** in implementation report
2. **Describe what you tried** to resolve it
3. **Ask specific questions** about the blocker
4. **Do not leave broken code** - ensure tests pass for what IS implemented
5. **Mark incomplete parts clearly** in the report

---

## Summary

**Your Task**: Implement F031-Part2 (8 REST API endpoints) following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Tests before code (TDD mandatory)
- ✅ 85%+ test coverage (40+ integration tests)
- ✅ API documentation updated (docs/api-design.md)
- ✅ All endpoints require authentication (JWT)
- ✅ User-scoped authorization (user_id from JWT)
- ✅ camelCase in JSON responses (frontend convention)
- ✅ Security best practices (HTTPException, validation)
- ✅ Implementation report

**Success = All tests pass + All 8 endpoints working + Coverage ≥85% + Docs updated**

Good luck! 🚀

---

**Prompt End**
