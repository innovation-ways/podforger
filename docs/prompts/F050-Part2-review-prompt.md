# Code Review Prompt: F050-Part2 - Backend API & Services

**Feature ID**: F050-Part2
**Design Document**: `docs/design/F050-Part2-Backend-API.md`
**Implementation Prompt**: `docs/prompts/F050-Part2-implementation-prompt.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-10

---

## Mission

You are an **AI Code Reviewer Agent** tasked with performing a comprehensive code review for:

**Feature**: Playlist Functionality - Part 2: Backend API & Services
**Design Document**: `docs/design/F050-Part2-Backend-API.md`
**Implementation Files**: Pydantic schemas, service layer, API router, unit/integration tests

Your mission is to verify that the implementation follows **strict Test-Driven Development (TDD)**, meets all acceptance criteria, and adheres to PodForger quality standards.

---

## Review Instructions

### Review Process Overview

You will perform a **7-stage systematic review** with PASS/FAIL verdict for each stage. The overall review result is:
- **PASS**: All stages pass
- **FAIL**: Any stage fails (requires fixes)

**IMPORTANT**: Be thorough and critical. Do not approve code that violates standards, even if it "mostly works". Quality gates exist for a reason.

---

## Stage 1: Pydantic Schemas Review

### Stage 1 Checklist

**Schema Files Exist**:
- [ ] `backend/app/schemas/playlist.py` exists

**Request Schemas**:
- [ ] `PlaylistCreateRequest` with:
  - [ ] title: str, min_length=1, max_length=200, required
  - [ ] description: Optional[str], max_length=5000
  - [ ] is_public: bool, default=False
- [ ] `PlaylistUpdateRequest` with:
  - [ ] title: Optional[str], min_length=1, max_length=200
  - [ ] description: Optional[str], max_length=5000
  - [ ] is_public: Optional[bool]
- [ ] `PlaylistEpisodeAddRequest` with:
  - [ ] episode_id: int, gt=0, required

**Response Schemas**:
- [ ] `EpisodeBasicInfo` with episode details
- [ ] `PlaylistEpisodeResponse` with playlist_episode_id, position, added_at, episode
- [ ] `PlaylistResponse` with playlist metadata and counts
- [ ] `PlaylistDetailResponse` with episodes list
- [ ] `PlaylistListResponse` with total and items

**Schema Validation**:
- [ ] All schemas inherit from BaseModel
- [ ] Field validators enforce constraints (min/max length, gt=0)
- [ ] Optional fields use Optional[T]
- [ ] Datetime fields use datetime type
- [ ] All schemas have json_schema_extra examples (nice to have)

**Verification Commands**:
```bash
# Verify schemas can be imported
python3 -c "from app.schemas.playlist import PlaylistCreateRequest, PlaylistUpdateRequest; print('✓ Schemas imported')"

# Verify validation works
python3 -c "
from app.schemas.playlist import PlaylistCreateRequest
from pydantic import ValidationError
try:
    PlaylistCreateRequest(title='a' * 201)  # Should fail
    print('✗ Validation not working')
except ValidationError:
    print('✓ Validation working')
"
```

**Common Issues**:
- ❌ Missing field validators (min_length, max_length, gt)
- ❌ Wrong types (str instead of Optional[str])
- ❌ Missing default values (is_public should default to False)
- ❌ Inconsistent naming (camelCase in schema when should be snake_case)

**VERDICT**:
- **PASS** if all checkboxes checked and schemas validate correctly
- **FAIL** if any checkbox unchecked or validation missing

---

## Stage 2: Service Layer Review

### Stage 2 Checklist

**Service File Exists**:
- [ ] `backend/app/services/playlist_service.py` exists

**PlaylistService Class**:
- [ ] Class defined with `__init__(self, db: AsyncSession)`
- [ ] All methods are async (async def)
- [ ] All methods have type hints for parameters and return types
- [ ] All methods have comprehensive docstrings

**Core Methods** (verify signature and logic):
- [ ] `create_playlist(user_id, data) -> PlaylistResponse`
  - [ ] Creates Playlist model
  - [ ] Commits to database
  - [ ] Returns PlaylistResponse with episode_count=0
- [ ] `get_user_playlists(user_id, skip, limit) -> PlaylistListResponse`
  - [ ] Counts total playlists for user
  - [ ] Queries with pagination (offset/limit)
  - [ ] Returns total and items
- [ ] `get_playlist_by_id(playlist_id, current_user_id) -> PlaylistDetailResponse`
  - [ ] Checks if playlist exists (raises NotFoundError)
  - [ ] Checks authorization for private playlists (raises ForbiddenError)
  - [ ] Uses selectinload for eager loading episodes
  - [ ] Returns detailed response with episodes list
- [ ] `update_playlist(playlist_id, user_id, data) -> PlaylistResponse`
  - [ ] Verifies ownership (calls _verify_playlist_ownership)
  - [ ] Updates only non-None fields
  - [ ] Commits changes
  - [ ] Returns updated playlist
- [ ] `delete_playlist(playlist_id, user_id) -> None`
  - [ ] Verifies ownership
  - [ ] Deletes playlist (cascade deletes playlist_episodes)
  - [ ] Commits changes
- [ ] `add_episode_to_playlist(playlist_id, user_id, data) -> PlaylistEpisodeResponse`
  - [ ] Verifies ownership
  - [ ] Checks if episode exists (raises NotFoundError)
  - [ ] Checks if episode already in playlist (raises ConflictError)
  - [ ] Calculates next position (MAX + 1)
  - [ ] Creates PlaylistEpisode
  - [ ] Returns response with episode details
- [ ] `remove_episode_from_playlist(playlist_id, episode_id, user_id) -> None`
  - [ ] Verifies ownership
  - [ ] Finds playlist_episode (raises NotFoundError if not found)
  - [ ] Deletes playlist_episode
  - [ ] Calls _reorder_episodes_after_removal

**Helper Methods**:
- [ ] `_verify_playlist_ownership(playlist_id, user_id) -> Playlist`
  - [ ] Gets playlist from database
  - [ ] Raises NotFoundError if not found
  - [ ] Raises ForbiddenError if user_id doesn't match
  - [ ] Returns playlist
- [ ] `_reorder_episodes_after_removal(playlist_id, removed_position) -> None`
  - [ ] Updates positions > removed_position
  - [ ] Decrements each by 1
  - [ ] Uses UPDATE query (not loop)

**Error Handling**:
- [ ] Raises NotFoundError when resource not found
- [ ] Raises ForbiddenError when user not authorized
- [ ] Raises ConflictError when duplicate episode added
- [ ] All exceptions imported from app.core.exceptions

**Verification Commands**:
```bash
# Verify service can be imported
python3 -c "from app.services.playlist_service import PlaylistService; print('✓ Service imported')"

# Check for raw SQL (should find none)
grep -n "text(" backend/app/services/playlist_service.py
grep -n "execute(\"" backend/app/services/playlist_service.py

# Check for proper async usage
grep -n "def " backend/app/services/playlist_service.py | grep -v "async def" | grep -v "__"
```

**Common Issues**:
- ❌ Missing authorization checks (anyone can modify any playlist)
- ❌ Not using selectinload (N+1 query problem)
- ❌ Not checking if episode already in playlist before adding
- ❌ Not reordering after episode removal (gaps in positions)
- ❌ Using loops instead of UPDATE queries for reordering
- ❌ Missing error handling (no NotFoundError when playlist doesn't exist)
- ❌ Returning wrong response types

**VERDICT**:
- **PASS** if all checkboxes checked and methods implement correct logic
- **FAIL** if any checkbox unchecked or logic incorrect

---

## Stage 3: API Router Review

### Stage 3 Checklist

**Router File Exists**:
- [ ] `backend/app/api/v1/playlists.py` exists

**Router Registration**:
- [ ] Router registered in `backend/app/api/v1/__init__.py`
- [ ] Correct prefix: `/playlists`
- [ ] Correct tag: `["playlists"]`

**Endpoint Definitions** (verify all 7):
- [ ] `POST /` - create_playlist
  - [ ] Status code 201
  - [ ] Requires authentication (Depends(get_current_user))
  - [ ] Returns PlaylistResponse
  - [ ] Calls service.create_playlist
- [ ] `GET /` - list_user_playlists
  - [ ] Status code 200 (default)
  - [ ] Requires authentication
  - [ ] Query params: skip (default=0, ge=0), limit (default=20, ge=1, le=100)
  - [ ] Returns PlaylistListResponse
  - [ ] Calls service.get_user_playlists
- [ ] `GET /{playlist_id}` - get_playlist
  - [ ] Status code 200
  - [ ] Optional authentication (Depends(get_optional_current_user))
  - [ ] Returns PlaylistDetailResponse
  - [ ] Handles NotFoundError (404)
  - [ ] Handles ForbiddenError (403)
  - [ ] Calls service.get_playlist_by_id
- [ ] `PATCH /{playlist_id}` - update_playlist
  - [ ] Status code 200
  - [ ] Requires authentication
  - [ ] Returns PlaylistResponse
  - [ ] Handles NotFoundError (404)
  - [ ] Handles ForbiddenError (403)
  - [ ] Calls service.update_playlist
- [ ] `DELETE /{playlist_id}` - delete_playlist
  - [ ] Status code 204
  - [ ] Requires authentication
  - [ ] No response body
  - [ ] Handles NotFoundError (404)
  - [ ] Handles ForbiddenError (403)
  - [ ] Calls service.delete_playlist
- [ ] `POST /{playlist_id}/episodes` - add_episode_to_playlist
  - [ ] Status code 201
  - [ ] Requires authentication
  - [ ] Returns PlaylistEpisodeResponse
  - [ ] Handles NotFoundError (404)
  - [ ] Handles ForbiddenError (403)
  - [ ] Handles ConflictError (409)
  - [ ] Calls service.add_episode_to_playlist
- [ ] `DELETE /{playlist_id}/episodes/{episode_id}` - remove_episode_from_playlist
  - [ ] Status code 204
  - [ ] Requires authentication
  - [ ] No response body
  - [ ] Handles NotFoundError (404)
  - [ ] Handles ForbiddenError (403)
  - [ ] Calls service.remove_episode_from_playlist

**Error Handling**:
- [ ] All service exceptions caught and mapped to HTTPException
- [ ] Correct status codes used
- [ ] Error details included in response

**Verification Commands**:
```bash
# Verify router can be imported
python3 -c "from app.api.v1.playlists import router; print('✓ Router imported')"

# Count endpoints (should be 7)
grep -c "@router\." backend/app/api/v1/playlists.py

# Verify OpenAPI docs (requires running server)
# uvicorn app.main:app --reload
# Visit http://localhost:8000/docs
# Verify all 7 endpoints visible
```

**Common Issues**:
- ❌ Wrong HTTP methods (GET for mutations, POST for queries)
- ❌ Wrong status codes (200 for create, 404 for success)
- ❌ Missing authentication checks (anyone can access)
- ❌ Not catching service exceptions (500 errors instead of 404/403)
- ❌ Wrong response models (returns dict instead of Pydantic model)
- ❌ Query params not validated (limit can be 99999)

**VERDICT**:
- **PASS** if all checkboxes checked and all 7 endpoints correct
- **FAIL** if any checkbox unchecked or endpoint incorrect

---

## Stage 4: Test-Driven Development (TDD) Verification

### Stage 4 Checklist

**Test Files Exist**:
- [ ] `backend/tests/unit/schemas/test_playlist.py` exists
- [ ] `backend/tests/unit/services/test_playlist_service.py` exists
- [ ] `backend/tests/integration/api/test_playlists.py` exists

**Schema Tests** (minimum 8 tests):
- [ ] test_playlist_create_request_valid
- [ ] test_playlist_create_request_title_too_long
- [ ] test_playlist_create_request_title_required
- [ ] test_playlist_create_request_default_is_public
- [ ] test_playlist_update_request_partial
- [ ] test_playlist_episode_add_request_valid
- [ ] test_playlist_episode_add_request_invalid_id
- [ ] test_response_serialization

**Service Tests** (minimum 20 tests):
- [ ] test_create_playlist_success
- [ ] test_create_playlist_with_description
- [ ] test_get_user_playlists_empty
- [ ] test_get_user_playlists_multiple
- [ ] test_get_user_playlists_pagination
- [ ] test_get_playlist_by_id_public
- [ ] test_get_playlist_by_id_private_owner
- [ ] test_get_playlist_by_id_private_non_owner (ForbiddenError)
- [ ] test_get_playlist_by_id_not_found (NotFoundError)
- [ ] test_update_playlist_title
- [ ] test_update_playlist_description
- [ ] test_update_playlist_visibility
- [ ] test_update_playlist_not_owner (ForbiddenError)
- [ ] test_delete_playlist_success
- [ ] test_delete_playlist_not_owner (ForbiddenError)
- [ ] test_add_episode_to_playlist_success
- [ ] test_add_episode_already_in_playlist (ConflictError)
- [ ] test_add_episode_assigns_correct_position
- [ ] test_remove_episode_from_playlist_success
- [ ] test_remove_episode_reorders_remaining
- [ ] test_remove_episode_not_in_playlist (NotFoundError)
- [ ] test_verify_playlist_ownership_not_found
- [ ] test_verify_playlist_ownership_forbidden

**Integration Tests** (minimum 15 tests):
- [ ] test_create_playlist_authenticated (201)
- [ ] test_create_playlist_unauthenticated (401)
- [ ] test_create_playlist_invalid_title (400)
- [ ] test_list_user_playlists (200)
- [ ] test_list_playlists_pagination
- [ ] test_get_playlist_public (200)
- [ ] test_get_playlist_private_owner (200)
- [ ] test_get_playlist_private_non_owner (403)
- [ ] test_get_playlist_not_found (404)
- [ ] test_update_playlist_owner (200)
- [ ] test_update_playlist_non_owner (403)
- [ ] test_delete_playlist_owner (204)
- [ ] test_delete_playlist_non_owner (403)
- [ ] test_add_episode_to_playlist (201)
- [ ] test_add_duplicate_episode (409)
- [ ] test_remove_episode_from_playlist (204)

**Test Quality**:
- [ ] All tests use async fixtures
- [ ] Tests use descriptive names
- [ ] Tests have docstrings
- [ ] Tests use proper assertions
- [ ] Tests verify exceptions (pytest.raises)
- [ ] No skipped tests without justification
- [ ] Service tests use mocks (not real database)
- [ ] Integration tests use test database

**Verification Commands**:
```bash
# Run all tests
pytest backend/tests/unit/schemas/test_playlist.py \
  backend/tests/unit/services/test_playlist_service.py \
  backend/tests/integration/api/test_playlists.py -v

# Count tests (should be 43+)
pytest backend/tests/unit/schemas/test_playlist.py \
  backend/tests/unit/services/test_playlist_service.py \
  backend/tests/integration/api/test_playlists.py --collect-only | grep "test session starts"

# Check for skipped tests
pytest backend/tests/unit/schemas/test_playlist.py \
  backend/tests/unit/services/test_playlist_service.py \
  backend/tests/integration/api/test_playlists.py -v | grep -i skip
```

**Common Issues**:
- ❌ Fewer than 43 tests total
- ❌ Tests don't cover authorization failures
- ❌ Tests don't verify position reordering
- ❌ Tests don't check for ConflictError on duplicate episodes
- ❌ Service tests use real database instead of mocks
- ❌ Integration tests don't verify HTTP status codes
- ❌ Skipped tests without justification

**VERDICT**:
- **PASS** if all checkboxes checked, minimum 43 tests, all tests pass
- **FAIL** if any checkbox unchecked or fewer than 43 tests or tests fail

---

## Stage 5: Test Coverage Analysis

### Stage 5 Checklist

**Coverage Requirements**:
- [ ] Overall coverage ≥ 90% for `app/schemas/playlist.py`
- [ ] Overall coverage ≥ 90% for `app/services/playlist_service.py`
- [ ] Overall coverage ≥ 90% for `app/api/v1/playlists.py`
- [ ] All error paths tested (NotFoundError, ForbiddenError, ConflictError)
- [ ] All authorization checks tested
- [ ] Position reordering logic tested
- [ ] Pagination logic tested

**Verification Commands**:
```bash
# Generate coverage report
pytest backend/tests/unit/schemas/test_playlist.py \
  backend/tests/unit/services/test_playlist_service.py \
  backend/tests/integration/api/test_playlists.py \
  --cov=app.schemas.playlist \
  --cov=app.services.playlist_service \
  --cov=app.api.v1.playlists \
  --cov-report=term-missing \
  --cov-report=html

# Check coverage percentages (must be ≥ 90%)
# Look for lines:
# app/schemas/playlist.py: XX%
# app/services/playlist_service.py: XX%
# app/api/v1/playlists.py: XX%
```

**Coverage Analysis**:
- [ ] Review `htmlcov/index.html` for detailed coverage
- [ ] Identify any uncovered lines
- [ ] Verify all branches covered (if/else statements)

**Common Issues**:
- ❌ Coverage below 90% for any module
- ❌ Uncovered error handling paths
- ❌ Uncovered authorization checks
- ❌ Uncovered helper methods (_verify_playlist_ownership, _reorder_episodes_after_removal)

**VERDICT**:
- **PASS** if coverage ≥ 90% for all three modules
- **FAIL** if coverage < 90% for any module

---

## Stage 6: Security Review

### Stage 6 Checklist

**Authentication**:
- [ ] All mutation endpoints require authentication (POST, PATCH, DELETE)
- [ ] GET /playlists requires authentication (user sees only their playlists)
- [ ] GET /playlists/{id} has conditional authentication (optional for public)
- [ ] JWT token validated via Depends(get_current_user)

**Authorization**:
- [ ] Playlist ownership verified before updates
- [ ] Playlist ownership verified before deletes
- [ ] Playlist ownership verified before adding episodes
- [ ] Playlist ownership verified before removing episodes
- [ ] Private playlists only viewable by owner
- [ ] Service calls _verify_playlist_ownership for mutations

**Input Validation**:
- [ ] Title length limited to 200 chars
- [ ] Description length limited to 5000 chars
- [ ] episode_id must be positive integer
- [ ] Pagination limits enforced (max 100)
- [ ] Pydantic schemas validate all input

**SQL Injection Prevention**:
- [ ] All queries use SQLAlchemy ORM
- [ ] No raw SQL strings with user input
- [ ] No f-strings in queries
- [ ] Parameterized queries only

**XSS Prevention**:
- [ ] API returns JSON only (no HTML)
- [ ] No user input rendered as HTML in backend

**Verification Commands**:
```bash
# Check for raw SQL
grep -rn "text(" backend/app/services/playlist_service.py backend/app/api/v1/playlists.py

# Check for f-strings in queries
grep -rn 'f"SELECT' backend/app/services/playlist_service.py

# Check authentication on endpoints
grep -rn "get_current_user" backend/app/api/v1/playlists.py | wc -l
# Should be 6 (all except GET /{id})

# Verify authorization checks
grep -rn "_verify_playlist_ownership" backend/app/services/playlist_service.py | wc -l
# Should be 4+ (update, delete, add episode, remove episode)
```

**Common Issues**:
- ❌ Missing authentication on endpoints
- ❌ Missing authorization checks (anyone can modify any playlist)
- ❌ No input validation (Pydantic not used)
- ❌ Raw SQL queries with user input
- ❌ No length limits on text fields

**VERDICT**:
- **PASS** if all checkboxes checked and no security issues found
- **FAIL** if any checkbox unchecked or security issues found

---

## Stage 7: Code Quality & Documentation Review

### Stage 7 Checklist

**Python Style (PEP 8)**:
- [ ] Class names are PascalCase
- [ ] Function/variable names are snake_case
- [ ] No lines exceed 120 characters
- [ ] Imports organized (stdlib, third-party, local)
- [ ] No unused imports
- [ ] No commented-out code

**Type Hints**:
- [ ] All function parameters have type hints
- [ ] All function return types annotated
- [ ] Async functions use proper async types

**Docstrings**:
- [ ] All classes have docstrings
- [ ] All public methods have docstrings (Google-style)
- [ ] Docstrings include Args, Returns, Raises
- [ ] Docstrings include examples (nice to have)

**Linting & Type Checking**:
- [ ] Ruff check passes for all modules
- [ ] Mypy check passes for all modules

**API Documentation**:
- [ ] `docs/api-design.md` updated with Playlist Management section
- [ ] All 7 endpoints documented
- [ ] Request/response examples provided
- [ ] Authentication requirements documented
- [ ] Error responses documented

**Verification Commands**:
```bash
# Run ruff
ruff check backend/app/schemas/playlist.py
ruff check backend/app/services/playlist_service.py
ruff check backend/app/api/v1/playlists.py

# Run mypy
mypy backend/app/schemas/playlist.py
mypy backend/app/services/playlist_service.py
mypy backend/app/api/v1/playlists.py

# Check for TODOs
grep -rn "TODO" backend/app/schemas/playlist.py backend/app/services/playlist_service.py backend/app/api/v1/playlists.py

# Verify API docs updated
grep -rn "Playlist Management" docs/api-design.md
```

**Common Issues**:
- ❌ Missing docstrings
- ❌ Poor quality docstrings (no Args/Returns/Raises)
- ❌ Missing type hints
- ❌ Ruff or mypy errors
- ❌ TODO comments in code
- ❌ Commented-out code
- ❌ API documentation not updated

**VERDICT**:
- **PASS** if all checkboxes checked and linting passes
- **FAIL** if any checkbox unchecked or linting errors exist

---

## Final Review Report

After completing all 7 stages, compile your findings:

### Review Summary Template

```markdown
# Code Review Report: F050-Part2 - Backend API & Services

**Reviewer**: AI Code Reviewer Agent
**Review Date**: YYYY-MM-DD
**Feature**: Playlist Functionality - Part 2: Backend API & Services
**Design Document**: docs/design/F050-Part2-Backend-API.md

---

## Overall Verdict: [PASS | FAIL]

---

## Stage Results

### Stage 1: Pydantic Schemas Review
**Status**: [PASS | FAIL]

**Findings**:
- ✅ All request/response schemas defined
- ✅ Field validation working (length limits, type checks)
- ✅ Optional fields correctly typed
- ✅ Default values set correctly

**Issues Found**: [None | List issues]

---

### Stage 2: Service Layer Review
**Status**: [PASS | FAIL]

**Findings**:
- ✅ PlaylistService with all 7 core methods
- ✅ Authorization checks implemented
- ✅ Error handling correct (NotFoundError, ForbiddenError, ConflictError)
- ✅ Position reordering logic implemented
- ✅ Helper methods (_verify_playlist_ownership, _reorder_episodes_after_removal)

**Issues Found**: [None | List issues]

---

### Stage 3: API Router Review
**Status**: [PASS | FAIL]

**Findings**:
- ✅ All 7 endpoints implemented
- ✅ Correct HTTP methods and status codes
- ✅ Authentication/authorization correct
- ✅ Error handling correct (catch service exceptions)
- ✅ Response models correct

**Issues Found**: [None | List issues]

---

### Stage 4: TDD Verification
**Status**: [PASS | FAIL]

**Findings**:
- ✅ 43+ tests present (8 schema + 20 service + 15 integration)
- ✅ All required test cases covered
- ✅ Tests have descriptive names and docstrings
- ✅ All tests pass
- ✅ No skipped tests

**Test Results**:
```
===== test session starts =====
collected 43 items

tests/unit/schemas/test_playlist.py::... PASSED
tests/unit/services/test_playlist_service.py::... PASSED
tests/integration/api/test_playlists.py::... PASSED

===== 43 passed in 5.67s =====
```

**Issues Found**: [None | List issues]

---

### Stage 5: Test Coverage Analysis
**Status**: [PASS | FAIL]

**Coverage Results**:
- Schemas: XX% (required: ≥ 90%)
- Service: XX% (required: ≥ 90%)
- Router: XX% (required: ≥ 90%)

**Findings**:
- ✅ Coverage meets 90% threshold for all modules
- ✅ All error paths tested
- ✅ All authorization checks tested
- ✅ Position reordering tested

**Uncovered Lines**: [None | List uncovered lines]

**Issues Found**: [None | List issues]

---

### Stage 6: Security Review
**Status**: [PASS | FAIL]

**Findings**:
- ✅ Authentication required on all mutation endpoints
- ✅ Authorization checks implemented (ownership verification)
- ✅ Input validation via Pydantic
- ✅ No raw SQL queries
- ✅ No SQL injection vulnerabilities
- ✅ XSS not applicable (JSON API)

**Security Issues Found**: [None | List issues]

---

### Stage 7: Code Quality & Documentation Review
**Status**: [PASS | FAIL]

**Findings**:
- ✅ Ruff check passes
- ✅ Mypy check passes
- ✅ Comprehensive docstrings
- ✅ Type hints present
- ✅ No TODOs or commented-out code
- ✅ API documentation updated

**Linting Results**:
```
$ ruff check backend/app/schemas/playlist.py
All checks passed!

$ mypy backend/app/services/playlist_service.py
Success: no issues found
```

**Issues Found**: [None | List issues]

---

## Critical Issues [BLOCKING]

[List any critical issues that must be fixed before approval]

**None** | **[List critical issues]**

---

## Non-Critical Issues [NICE TO HAVE]

[List any minor issues or suggestions for improvement]

**None** | **[List non-critical issues]**

---

## Recommendations

[Provide recommendations for improvements, if any]

1. [Recommendation 1]
2. [Recommendation 2]
...

---

## Conclusion

**Overall Assessment**: [PASS | FAIL]

**Reasoning**: [Explain overall verdict]

**Next Steps**:
- [If PASS]: Implementation approved. Proceed to F050-Part3.
- [If FAIL]: Developer must address critical issues and resubmit for review.

---

**Review Complete**
```

---

## Instructions for Reviewer Agent

### How to Conduct This Review

1. **Read the design document** at `docs/design/F050-Part2-Backend-API.md`
2. **Read the implementation prompt** at `docs/prompts/F050-Part2-implementation-prompt.md`
3. **Review the implementation** following the 7 stages sequentially
4. **Run all verification commands** and document results
5. **Check all checklist items** for each stage
6. **Assign PASS/FAIL verdict** for each stage
7. **Compile final report** using the template above
8. **Provide actionable feedback** if FAIL verdict

### Verdict Criteria

**PASS Criteria**:
- All 7 stages receive PASS verdict
- All checklist items checked
- All verification commands succeed
- No critical issues found
- Test coverage ≥ 90%
- All tests pass (43+)
- All 7 endpoints working
- Authorization checks working

**FAIL Criteria** (any of the following):
- Any stage receives FAIL verdict
- Any critical checklist item unchecked
- Test coverage < 90%
- Any tests failing
- Fewer than 43 tests
- Authorization checks missing
- Linting or type checking errors
- API documentation not updated

### Communication Guidelines

**Be Specific**: Don't just say "authorization is broken". Say "Missing _verify_playlist_ownership call in update_playlist method on line 85".

**Be Actionable**: Don't just say "fix the service". Say "Add authorization check before updating playlist: playlist = await self._verify_playlist_ownership(playlist_id, user_id)".

**Be Objective**: Base verdicts on measurable criteria (coverage %, test count, lint errors), not subjective opinions.

**Be Thorough**: Check EVERY item in EVERY checklist. Don't skip items.

---

## Success Criteria

This review is successful if:

✅ **All stages pass** (7/7 stages with PASS verdict)
✅ **Overall verdict is PASS**
✅ **Report is comprehensive** (all sections filled out)
✅ **Feedback is actionable** (if FAIL verdict)
✅ **Verification commands documented** (with results)

---

**Review Prompt End**
