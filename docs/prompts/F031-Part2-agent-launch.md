# Agent Launch Prompts: F031-Part2 - Playback History Backend API Endpoints

**Feature ID**: F031-Part2
**Design Document**: `docs/design/F031-Part2-Backend-API.md`
**Created**: 2025-11-09

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing F031-Part2: Playback History and Resume - Backend API Endpoints.

**Workflow**:
1. Launch **Developer Agent** → Implements API endpoints + schemas → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement the REST API endpoints that expose playback tracking functionality from Part 1, following TDD (Test-Driven Development) and PodForger coding guidelines.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing F031-Part2: Playback History and Resume - Backend API Endpoints.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F031-Part2-Backend-API.md
2. Implementation Prompt: docs/prompts/F031-Part2-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Current API Design: docs/api-design.md

YOUR MISSION:
Implement the REST API layer that exposes playback tracking functionality to the frontend following strict Test-Driven Development (TDD):
- Write integration tests FIRST (RED phase)
- Write minimal endpoint code to pass (GREEN phase)
- Refactor for quality (BLUE phase)

WHAT YOU'RE BUILDING:
✅ 8 REST API endpoints with authentication/authorization
✅ Pydantic request/response schemas (camelCase for JSON)
✅ Integration tests (40+ tests, 85%+ coverage)
✅ Updated API documentation (docs/api-design.md)

ENDPOINTS TO IMPLEMENT:
1. POST /api/v1/playback/progress - Record playback progress
2. GET /api/v1/playback/progress/{episode_id} - Get resume position
3. DELETE /api/v1/playback/progress/{episode_id} - Delete progress
4. GET /api/v1/playback/history - Get listening history (paginated)
5. PATCH /api/v1/playback/history/{episode_id}/complete - Mark completed
6. PATCH /api/v1/playback/history/{episode_id}/favorite - Toggle favorite
7. GET /api/v1/playback/continue-listening - Continue listening widget
8. GET /api/v1/playback/stats - Playback statistics

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Create Pydantic schemas in backend/app/schemas/playback.py:
   - PlaybackProgressRequest (with Field validators)
   - PlaybackProgressResponse
   - PlaybackHistoryResponse
   - PlaybackHistoryListResponse
   - ContinueListeningResponse
   - PlaybackStatsResponse
✅ All schemas use camelCase aliases (episodeId not episode_id in JSON)
✅ All schemas have Config with populate_by_name = True
✅ Create API router in backend/app/api/v1/playback.py:
   - Router prefix = "/playback"
   - All 8 endpoints implemented
   - All endpoints require authentication (Depends(get_current_user))
   - user_id from JWT token, NOT from request body
✅ Update docs/api-design.md:
   - Add "Playback Tracking Endpoints" section
   - Document all 8 endpoints with examples
   - Include authentication/authorization requirements
✅ Achieve 85%+ test coverage (target: 90%+)
✅ All tests must pass (100% pass rate)
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit)

WORKFLOW:
1. Feature branch already exists: claude/f031-playback-history-docs-011CUxyzSMWPMHthdarXhryZ
2. 🔴 RED: Write integration test for POST /progress → Test FAILS
3. 🟢 GREEN: Create PlaybackProgressRequest schema → Test still FAILS
4. 🟢 GREEN: Implement POST /progress endpoint → Test PASSES
5. 🔵 REFACTOR: Add validation, error handling → Tests still PASS
6. Repeat for remaining 7 endpoints
7. 🔴 RED: Write authentication test (401 Unauthorized) → Test FAILS
8. 🟢 GREEN: Add Depends(get_current_user) → Test PASSES
9. 🔴 RED: Write authorization test (user A can't see user B's data) → Test FAILS
10. 🟢 GREEN: Use user_id from JWT token → Test PASSES
11. Verify coverage: pytest --cov (must be ≥ 85%)
12. Run linting: ruff check && mypy
13. Run security scan: bandit -r backend/app/
14. Update docs/api-design.md (copy from design doc Section 3.3)
15. Commit with descriptive message
16. Generate implementation report: docs/reports/F031-Part2-implementation-report.md

DELIVERABLES:
- backend/app/schemas/playback.py (NEW - 6 schemas)
- backend/app/api/v1/playback.py (NEW - 8 endpoints)
- backend/tests/integration/test_playback_api.py (40+ tests)
- docs/api-design.md (UPDATED - add Playback Tracking Endpoints section)
- docs/reports/F031-Part2-implementation-report.md (NEW)

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Use snake_case in JSON responses (must be camelCase)
❌ Accept user_id from request body (security issue)
❌ Skip authentication on any endpoint
❌ Leave TODO comments
❌ Hardcode values
❌ Commit broken code
❌ Forget to update docs/api-design.md

SECURITY REQUIREMENTS (CRITICAL):
✅ ALL endpoints must use Depends(get_current_user)
✅ user_id MUST come from JWT token (current_user.user_id)
✅ NEVER accept user_id from request body
✅ Service layer called with user_id from JWT (user-scoped queries)
✅ Tests verify 401 Unauthorized when not authenticated
✅ Tests verify user A cannot access user B's data

SCHEMA REQUIREMENTS (CRITICAL):
✅ Use camelCase aliases:
   - episode_id: int = Field(..., gt=0, alias="episodeId")
   - current_position_seconds: int = Field(..., ge=0, alias="currentPositionSeconds")
✅ Add Field validators:
   - episodeId: gt=0 (must be positive)
   - currentPositionSeconds: ge=0 (cannot be negative)
   - completionPercentage: ge=0, le=100 (0-100 range)
✅ Add Config to all schemas:
   - populate_by_name = True (allows both snake_case and camelCase)
   - from_attributes = True (for response schemas with ORM models)

TEST REQUIREMENTS (CRITICAL):
✅ 40+ integration tests covering:
   - POST /progress: 8 tests (create, update, auth, validation, etc.)
   - GET /progress/{id}: 5 tests (retrieve, auth, 404, etc.)
   - DELETE /progress/{id}: 4 tests (delete, auth, 404, 204 status)
   - GET /history: 10 tests (pagination, filtering, auth, metadata)
   - PATCH /history/{id}/complete: 4 tests (mark complete, auth, 404)
   - PATCH /history/{id}/favorite: 4 tests (toggle, auth, 404)
   - GET /continue-listening: 5 tests (incomplete episodes, auth, limit)
   - GET /stats: 5 tests (aggregation, auth, calculations)

EXAMPLE TEST PATTERN:
```python
@pytest.mark.asyncio
async def test_record_progress_requires_authentication(client):
    """POST /progress without auth token returns 401"""
    response = await client.post("/api/v1/playback/progress", json={
        "episodeId": 123,
        "currentPositionSeconds": 180,
        "completionPercentage": 15
    })
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_record_progress_creates_new_progress(client, auth_headers, test_episode):
    """POST /progress creates new progress record"""
    response = await client.post(
        "/api/v1/playback/progress",
        json={
            "episodeId": test_episode.episode_id,
            "currentPositionSeconds": 180,
            "episodeDurationSeconds": 1200,
            "completionPercentage": 15,
            "listenTimeSeconds": 60,
            "device": "web"
        },
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["episodeId"] == test_episode.episode_id  # ✅ camelCase in response
    assert data["currentPositionSeconds"] == 180
```

EXAMPLE ENDPOINT PATTERN:
```python
@router.post("/progress", response_model=PlaybackProgressResponse, status_code=status.HTTP_200_OK)
async def record_progress(
    request: PlaybackProgressRequest,
    current_user: User = Depends(get_current_user),  # ✅ Authentication
    db: AsyncSession = Depends(get_db)
):
    """
    Record playback progress (position + completion percentage)

    Call this endpoint every 30 seconds during playback to save user's position.
    This endpoint is idempotent - sending the same position multiple times is safe.
    """
    user_id = current_user.user_id  # ✅ Authorization: user_id from JWT

    # Update progress
    progress_service = PlaybackProgressService(db)
    progress = await progress_service.update_progress(
        user_id=user_id,  # ✅ From JWT, not from request body
        episode_id=request.episode_id,
        current_position_seconds=request.current_position_seconds,
        episode_duration_seconds=request.episode_duration_seconds,
        device=request.device
    )

    return progress
```

SUCCESS CRITERIA:
✅ All 8 endpoints implemented with correct URLs
✅ All schemas use camelCase in JSON
✅ All endpoints require authentication
✅ All endpoints enforce authorization (user-scoped data)
✅ All tests pass (100% pass rate, 40+ tests)
✅ Test coverage ≥ 85%
✅ docs/api-design.md updated
✅ No linting errors
✅ No security issues
✅ Implementation report complete

Start by reading the design document completely, then begin TDD implementation with POST /progress endpoint.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F031-Part2-implementation-report.md`
- All tests passing (40+ tests)
- Coverage ≥ 85%
- docs/api-design.md updated with 8 endpoints
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing F031-Part2: Playback History and Resume - Backend API Endpoints.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F031-Part2-Backend-API.md
2. Implementation Report: docs/reports/F031-Part2-implementation-report.md
3. Review Prompt: docs/prompts/F031-Part2-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented API endpoints against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):
1. Database Changes Verification ⚠️ CRITICAL
   - N/A (Part 2 has no database changes)

2. API Endpoint Alignment ⚠️ CRITICAL
   - Check router file exists: backend/app/api/v1/playback.py
   - Verify all 8 endpoints implemented:
     * POST /progress
     * GET /progress/{episode_id}
     * DELETE /progress/{episode_id}
     * GET /history
     * PATCH /history/{episode_id}/complete
     * PATCH /history/{episode_id}/favorite
     * GET /continue-listening
     * GET /stats
   - Verify backend URLs match design doc Section 3.2 (URL comparison table)
   - Check Pydantic schemas file: backend/app/schemas/playback.py
   - Verify all schemas use camelCase aliases (episodeId not episode_id)
   - Verify all schemas have populate_by_name = True
   - Verify docs/api-design.md updated with all 8 endpoints

3. TDD Compliance ⚠️ CRITICAL
   - Run tests: pytest -v tests/integration/test_playback_api.py (must show 100% pass rate, 40+ tests)
   - Check coverage: pytest --cov=app/api/v1/playback --cov=app/schemas/playback (must be ≥85%)
   - Verify tests cover:
     * All 8 endpoints (happy path)
     * Authentication (401 Unauthorized)
     * Authorization (user-scoped data)
     * Error cases (400, 404)
     * Pagination (limit, offset)

4. Security Review ⚠️ HIGH
   - Run bandit: bandit -r backend/app/api/v1/playback.py backend/app/schemas/playback.py
   - Verify authentication: ALL 8 endpoints use Depends(get_current_user)
   - Verify authorization: user_id from JWT token (current_user.user_id), NOT from request body
   - Check for user_id in request body: rg "request\.user_id" (must return ZERO results)
   - Verify input validation via Pydantic Field constraints (gt, ge, le)
   - Check HTTPException used for errors (not generic exceptions)

5. Code Quality Review 📊 MEDIUM
   - Run linting: ruff check && mypy
   - Check code structure (small endpoints, service layer used)
   - Verify docstrings present on all endpoints
   - Verify camelCase in JSON responses (not snake_case)

6. Performance Review 📊 MEDIUM
   - Check pagination implemented for GET /history (limit, offset)
   - Verify service layer queries use indexes from Part 1
   - Check for N+1 queries (should be single query with JOINs)

CRITICAL VERIFICATION POINTS:
✅ All 8 endpoints exist with correct URLs (match design doc Section 3.2)
✅ All endpoints use Depends(get_current_user) (authentication)
✅ user_id from JWT token, NOT from request body (authorization)
✅ All Pydantic schemas use camelCase aliases
✅ All schemas have populate_by_name = True
✅ 40+ tests passing (100% pass rate)
✅ Coverage ≥ 85%
✅ docs/api-design.md updated with all 8 endpoints
✅ Request/response examples in docs match implementation
✅ No user_id accepted from request body (security issue)

SEVERITY LEVELS:
🔴 CRITICAL: Missing authentication, user_id from request body, < 85% coverage, tests failing, snake_case in JSON
🟠 HIGH: Missing authorization tests, missing Field validators, docs not updated
🟡 MEDIUM: Code style, missing docstrings
⚪ LOW: Suggestions only

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLES:
Generate code review report at: docs/reports/F031-Part2-code-review-report.md

The report must include:
- Review summary (all 6 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Verification commands used
- Test coverage percentage (exact number)
- API endpoint alignment verification table
- Next steps (proceed to Part 3 if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review.
```

### Expected Output
- File created: `docs/reports/F031-Part2-code-review-report.md`
- Decision: PASS or FAIL
- Test coverage: XX%
- API endpoint alignment: All 8 ✅
- If PASS: Ready to proceed to F031-Part3
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for F031-Part2: Playback History and Resume - Backend API Endpoints.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F031-Part2-Backend-API.md
2. Implementation Report: docs/reports/F031-Part2-implementation-report.md
3. Code Review Report: docs/reports/F031-Part2-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for F031-Part2 has FAILED. The code review report contains a list of CRITICAL and HIGH severity issues that MUST be fixed before the code can be merged.

YOUR MISSION:
Fix all CRITICAL and HIGH issues identified in the code review report while maintaining test coverage and code quality.

COMMON CRITICAL ISSUES (check review report for specifics):
🔴 Endpoint missing authentication (no Depends(get_current_user))
🔴 user_id accepted from request body (security issue - must come from JWT)
🔴 Schemas use snake_case in JSON (must be camelCase with aliases)
🔴 Missing populate_by_name = True in schema Config (breaks frontend)
🔴 Backend URL doesn't match design doc (typo in endpoint path)
🔴 docs/api-design.md not updated (must document all 8 endpoints)
🔴 Test coverage < 85% (must add more tests)
🔴 Tests failing (must fix failing tests)

COMMON HIGH ISSUES (check review report for specifics):
🟠 Missing authorization tests (user A accessing user B's data)
🟠 Missing Field validators in Pydantic schemas (gt, ge, le)
🟠 Missing authentication tests (401 Unauthorized)
🟠 Missing error case tests (400, 404)
🟠 Missing docstrings on endpoints
🟠 Missing pagination on GET /history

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
   - Run all tests: pytest -v tests/integration/test_playback_api.py (must pass 100%)
   - Check coverage: pytest --cov=app/api/v1/playback --cov=app/schemas/playback (must be ≥85%)
   - Run linting: ruff check && mypy
   - Run security scan: bandit -r backend/app/
   - Verify all checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

CRITICAL FIXES REQUIRED:
[Copy CRITICAL issues from code review report here]

HIGH FIXES REQUIRED:
[Copy HIGH issues from code review report here]

SECURITY FIX PATTERN:
Before (❌ WRONG):
```python
@router.post("/progress")
async def record_progress(
    request: PlaybackProgressRequest,
    db: AsyncSession = Depends(get_db)
):
    user_id = request.user_id  # ❌ Security issue!
```

After (✅ RIGHT):
```python
@router.post("/progress")
async def record_progress(
    request: PlaybackProgressRequest,
    current_user: User = Depends(get_current_user),  # ✅ Authentication
    db: AsyncSession = Depends(get_db)
):
    user_id = current_user.user_id  # ✅ Authorization: from JWT
```

SCHEMA FIX PATTERN:
Before (❌ WRONG):
```python
class PlaybackProgressRequest(BaseModel):
    episode_id: int
    current_position_seconds: int
```

After (✅ RIGHT):
```python
class PlaybackProgressRequest(BaseModel):
    episode_id: int = Field(..., gt=0, alias="episodeId")
    current_position_seconds: int = Field(..., ge=0, alias="currentPositionSeconds")

    class Config:
        populate_by_name = True
```

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests while fixing
❌ Reduce test coverage
❌ Introduce new security issues
❌ Leave TODO comments
❌ Commit code that still uses snake_case in JSON

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again (return to Agent 2).

Start by carefully reviewing all CRITICAL and HIGH issues, then fix them one by one using TDD.
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests still passing (100%)
- Coverage still ≥85%
- All endpoints authenticated
- All schemas use camelCase
- docs/api-design.md complete
- Ready for re-review

### Next Step After Fixing
**Return to Agent 2** (Code Reviewer) to re-review the code with fixes applied.

---

## Workflow Summary

```
┌──────────────────────────────────┐
│ 1. Launch Developer Agent        │
│    (Implement API endpoints)     │
└────────────┬─────────────────────┘
             │
             ▼
┌──────────────────────────────────┐
│ Code Implemented:                │
│ - 8 API endpoints                │
│ - Pydantic schemas (camelCase)   │
│ - 40+ tests, 85%+ coverage       │
│ - Authentication/authorization   │
│ - docs/api-design.md updated     │
└────────────┬─────────────────────┘
             │
             ▼
┌──────────────────────────────────┐
│ 2. Launch Code Reviewer Agent    │
│    (Review code + generate report)│
└────────────┬─────────────────────┘
             │
             ▼
┌──────────────────────────────────┐
│ Review Report Generated          │
│ Decision: PASS or FAIL?          │
└────────────┬─────────────────────┘
             │
       ┌─────┴─────┐
       │           │
       ▼           ▼
     PASS        FAIL
       │           │
       │           ▼
       │     ┌──────────────────────────┐
       │     │ 3. Launch Fixer Agent    │
       │     │    (Fix CRITICAL + HIGH)  │
       │     └─────────┬────────────────┘
       │               │
       │               ▼
       │         Fix Issues
       │               │
       │               └──────────┐
       │                          │
       ▼                          ▼
  Proceed to               Return to Step 2
  F031-Part3               (Re-review)
  (Frontend Integration)
```

---

## Checklist for F031-Part2 Implementation

Use this checklist to track progress:

- [ ] Step 1: Design document created (`docs/design/F031-Part2-Backend-API.md`)
- [ ] Step 2: Implementation prompt created (`docs/prompts/F031-Part2-implementation-prompt.md`)
- [ ] Step 3: Review prompt created (`docs/prompts/F031-Part2-review-prompt.md`)
- [ ] Step 4: Agent launch prompts created (`docs/prompts/F031-Part2-agent-launch.md` - this file)
- [ ] Step 5: Launched Developer Agent
- [ ] Step 6: Implementation completed
- [ ] Step 7: Files created:
  - [ ] backend/app/schemas/playback.py
  - [ ] backend/app/api/v1/playback.py
  - [ ] backend/tests/integration/test_playback_api.py
  - [ ] docs/api-design.md (UPDATED)
  - [ ] docs/reports/F031-Part2-implementation-report.md
- [ ] Step 8: Launched Code Reviewer Agent
- [ ] Step 9: Code review report generated (`docs/reports/F031-Part2-code-review-report.md`)
- [ ] Step 10a: If PASSED - Ready to proceed to F031-Part3 ✅
- [ ] Step 10b: If FAILED - Launched Fixer Agent
- [ ] Step 11: Issues fixed, re-review completed
- [ ] Step 12: Final PASS, ready to proceed to F031-Part3 ✅

---

## Notes

**Important Reminders**:
1. Always read design document COMPLETELY before starting
2. Follow TDD strictly (tests before code)
3. Check all critical verification points:
   - All 8 endpoints implemented with correct URLs
   - All endpoints use Depends(get_current_user)
   - user_id from JWT token, NOT from request body
   - All schemas use camelCase in JSON
   - All schemas have populate_by_name = True
   - docs/api-design.md updated
   - 40+ tests, 85%+ coverage
4. Security is CRITICAL: Never accept user_id from request body
5. Fix all CRITICAL and HIGH issues before proceeding to Part 3

**Success Criteria for Part 2**:
✅ All 8 endpoints implemented with authentication/authorization
✅ All schemas use camelCase in JSON
✅ All tests passing (40+ tests, 100% pass rate)
✅ Coverage ≥ 85%
✅ docs/api-design.md updated
✅ No CRITICAL or HIGH review issues
✅ Code review report shows PASS

**After Part 2 PASSES**:
→ Proceed to F031-Part3: Frontend Integration
→ Part 3 will add React components using the API endpoints from Part 2

---

**Document End**
