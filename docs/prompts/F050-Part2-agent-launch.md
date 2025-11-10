# Agent Launch Prompts: F050-Part2 - Backend API & Services

**Feature ID**: F050-Part2
**Design Document**: `docs/design/F050-Part2-Backend-API.md`
**Created**: 2025-11-10

---

## Overview

This file contains **copy-paste ready prompts** for launching AI agents to implement and review F050-Part2.

**Workflow**:
1. **Developer Agent** → Implements feature following TDD
2. **Reviewer Agent** → Reviews implementation for quality
3. **Fixer Agent** (if needed) → Fixes issues found in review

---

## 1. Developer Agent Prompt

**Purpose**: Implement F050-Part2 following strict TDD (RED-GREEN-REFACTOR)

**When to Use**: At the start of implementation (after F050-Part1 is complete)

**Copy-Paste This Prompt**:

```
You are a Developer Agent tasked with implementing F050-Part2: Backend API & Services for the PodForger project.

MISSION:
Implement complete REST API for playlist management including Pydantic schemas, service layer with business logic, and 7 FastAPI endpoints.

INSTRUCTIONS:
1. Read the complete implementation prompt at: docs/prompts/F050-Part2-implementation-prompt.md
2. Read the design document at: docs/design/F050-Part2-Backend-API.md
3. Verify F050-Part1 is complete (database schema and models exist)
4. Follow the TDD workflow (RED-GREEN-REFACTOR):
   - RED: Write failing tests FIRST (schemas → service → API)
   - GREEN: Write minimal code to pass tests
   - REFACTOR: Improve code quality while keeping tests passing

CRITICAL REQUIREMENTS:
- Write tests BEFORE implementation (TDD mandatory)
- Achieve ≥ 90% test coverage
- Implement 7 API endpoints:
  - POST /playlists - Create playlist
  - GET /playlists - List user playlists
  - GET /playlists/{id} - Get playlist details
  - PATCH /playlists/{id} - Update playlist
  - DELETE /playlists/{id} - Delete playlist
  - POST /playlists/{id}/episodes - Add episode
  - DELETE /playlists/{id}/episodes/{eid} - Remove episode
- Implement PlaylistService with full CRUD operations
- Implement Pydantic schemas with validation
- Add authorization checks (owner-only modifications)
- Add position reordering on episode removal
- Write 43+ unit/integration tests (8 schema + 20 service + 15 integration)
- Update docs/api-design.md with API documentation
- No TODOs, no placeholders, complete implementation only

DELIVERABLES:
1. backend/app/schemas/playlist.py - Request/response schemas
2. backend/app/services/playlist_service.py - Business logic service
3. backend/app/api/v1/playlists.py - FastAPI router (7 endpoints)
4. backend/app/api/v1/__init__.py - Updated with router registration
5. backend/tests/unit/schemas/test_playlist.py - 8+ tests
6. backend/tests/unit/services/test_playlist_service.py - 20+ tests
7. backend/tests/integration/api/test_playlists.py - 15+ tests
8. docs/api-design.md - Updated API documentation
9. docs/reports/F050-Part2-implementation-report.md - Implementation report

SUCCESS CRITERIA:
✅ All tests pass (43+ tests)
✅ Test coverage ≥ 90%
✅ All 7 endpoints working
✅ Authorization checks working (403 for non-owners)
✅ Position reordering working (gaps closed after removal)
✅ Linting passes (ruff, mypy)
✅ API documentation updated
✅ Implementation report complete

START IMPLEMENTATION NOW:
Begin by reading docs/prompts/F050-Part2-implementation-prompt.md and following the step-by-step workflow.

TDD WORKFLOW:
Phase 1: Write schema tests → Implement schemas → Refactor
Phase 2: Write service tests → Implement service → Refactor
Phase 3: Write integration tests → Implement API router → Refactor
Phase 4: Verify coverage ≥ 90%, update docs, create report
```

---

## 2. Reviewer Agent Prompt

**Purpose**: Review F050-Part2 implementation for quality and completeness

**When to Use**: After Developer Agent completes implementation

**Copy-Paste This Prompt**:

```
You are a Code Reviewer Agent tasked with reviewing F050-Part2: Backend API & Services implementation.

MISSION:
Perform a comprehensive 7-stage code review to verify the implementation meets all quality standards and acceptance criteria.

INSTRUCTIONS:
1. Read the complete review prompt at: docs/prompts/F050-Part2-review-prompt.md
2. Read the design document at: docs/design/F050-Part2-Backend-API.md
3. Perform all 7 review stages systematically:
   - Stage 1: Pydantic Schemas Review
   - Stage 2: Service Layer Review
   - Stage 3: API Router Review
   - Stage 4: TDD Verification
   - Stage 5: Test Coverage Analysis
   - Stage 6: Security Review
   - Stage 7: Code Quality & Documentation Review
4. Run ALL verification commands for each stage
5. Check ALL checklist items
6. Assign PASS/FAIL verdict for each stage
7. Compile final review report

REVIEW CHECKLIST:
Stage 1: Pydantic Schemas Review
- [ ] All request/response schemas defined
- [ ] Field validation working (length limits, type checks)
- [ ] Optional fields correctly typed
- [ ] Default values set correctly

Stage 2: Service Layer Review
- [ ] PlaylistService with all 7 core methods
- [ ] Authorization checks implemented (_verify_playlist_ownership)
- [ ] Error handling correct (NotFoundError, ForbiddenError, ConflictError)
- [ ] Position reordering logic implemented (_reorder_episodes_after_removal)
- [ ] No SQL injection (SQLAlchemy ORM only)

Stage 3: API Router Review
- [ ] All 7 endpoints implemented with correct HTTP methods
- [ ] Correct status codes (201 for create, 204 for delete)
- [ ] Authentication required on mutation endpoints
- [ ] Optional authentication on GET /{id}
- [ ] Error handling (catch service exceptions, return HTTPException)

Stage 4: TDD Verification
- [ ] Minimum 43 tests (8 schema + 20 service + 15 integration)
- [ ] All tests pass
- [ ] Tests cover happy path, error cases, authorization
- [ ] No skipped tests

Stage 5: Test Coverage
- [ ] Coverage ≥ 90% for app.schemas.playlist
- [ ] Coverage ≥ 90% for app.services.playlist_service
- [ ] Coverage ≥ 90% for app.api.v1.playlists
- [ ] All error paths tested

Stage 6: Security Review
- [ ] Authentication on all mutation endpoints
- [ ] Authorization checks (owner-only modifications)
- [ ] Input validation via Pydantic
- [ ] No raw SQL queries
- [ ] No SQL injection vulnerabilities

Stage 7: Code Quality & Documentation Review
- [ ] Ruff check passes (no linting errors)
- [ ] Mypy check passes (no type errors)
- [ ] Comprehensive docstrings (Google-style)
- [ ] API documentation updated (docs/api-design.md)
- [ ] No TODOs or commented-out code

VERDICT CRITERIA:
- PASS: All 7 stages pass, all checklist items checked
- FAIL: Any stage fails or critical items unchecked

OUTPUT:
Create a comprehensive review report at: docs/reports/F050-Part2-review-report.md

Use the review summary template from docs/prompts/F050-Part2-review-prompt.md

Include:
- Overall verdict (PASS/FAIL)
- Stage-by-stage results
- All verification command outputs
- List of issues found (if any)
- Actionable recommendations

START REVIEW NOW:
Begin by reading docs/prompts/F050-Part2-review-prompt.md and performing Stage 1: Pydantic Schemas Review.
```

---

## 3. Fixer Agent Prompt

**Purpose**: Fix issues identified in code review (if review FAILED)

**When to Use**: Only if Reviewer Agent gives FAIL verdict

**Copy-Paste This Prompt**:

```
You are a Fixer Agent tasked with addressing issues found in the F050-Part2 code review.

MISSION:
Fix all CRITICAL issues identified in the code review to achieve a PASS verdict on re-review.

INSTRUCTIONS:
1. Read the review report at: docs/reports/F050-Part2-review-report.md
2. Identify all CRITICAL issues marked as [BLOCKING]
3. Fix each issue systematically
4. Verify fixes with the same verification commands used in review
5. Do NOT introduce new issues while fixing existing ones
6. Maintain test coverage ≥ 90%
7. Ensure all tests still pass after fixes
8. Update implementation report with fixes applied

CONTEXT:
- Design Document: docs/design/F050-Part2-Backend-API.md
- Implementation Prompt: docs/prompts/F050-Part2-implementation-prompt.md
- Review Prompt: docs/prompts/F050-Part2-review-prompt.md
- Review Report: docs/reports/F050-Part2-review-report.md

COMMON ISSUES AND FIXES:

Issue: Missing authorization checks in service methods
Fix: Add _verify_playlist_ownership call before modifications
Example:
```python
# BEFORE (WRONG)
async def update_playlist(self, playlist_id, user_id, data):
    playlist = await self.db.get(Playlist, playlist_id)
    # Update playlist...

# AFTER (CORRECT)
async def update_playlist(self, playlist_id, user_id, data):
    playlist = await self._verify_playlist_ownership(playlist_id, user_id)
    # Update playlist...
```

Issue: Not checking if episode already in playlist before adding
Fix: Query for existing playlist_episode, raise ConflictError if found
Example:
```python
# Add this before creating PlaylistEpisode
existing_query = select(PlaylistEpisode).where(
    and_(
        PlaylistEpisode.playlist_id == playlist_id,
        PlaylistEpisode.episode_id == data.episode_id
    )
)
existing_result = await self.db.execute(existing_query)
if existing_result.scalar_one_or_none():
    raise ConflictError("Episode is already in this playlist")
```

Issue: Not reordering episodes after removal
Fix: Implement _reorder_episodes_after_removal helper method
Example:
```python
async def _reorder_episodes_after_removal(
    self,
    playlist_id: int,
    removed_position: int
) -> None:
    """Reorder episodes after one is removed."""
    update_query = (
        update(PlaylistEpisode)
        .where(
            and_(
                PlaylistEpisode.playlist_id == playlist_id,
                PlaylistEpisode.position > removed_position
            )
        )
        .values(position=PlaylistEpisode.position - 1)
    )
    await self.db.execute(update_query)
    await self.db.commit()
```

Issue: Wrong HTTP status codes in API router
Fix: Use correct status codes
Example:
```python
# BEFORE (WRONG)
@router.post("/", status_code=200, ...)  # Create should be 201

# AFTER (CORRECT)
@router.post("/", status_code=status.HTTP_201_CREATED, ...)

# BEFORE (WRONG)
@router.delete("/{id}", status_code=200, ...)  # Delete should be 204

# AFTER (CORRECT)
@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT, ...)
```

Issue: Missing error handling in API router
Fix: Catch service exceptions and return HTTPException
Example:
```python
# BEFORE (WRONG)
async def get_playlist(playlist_id, ...):
    return await service.get_playlist_by_id(playlist_id, ...)

# AFTER (CORRECT)
async def get_playlist(playlist_id, ...):
    try:
        return await service.get_playlist_by_id(playlist_id, ...)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ForbiddenError as e:
        raise HTTPException(status_code=403, detail=str(e))
```

Issue: Test coverage below 90%
Fix: Add missing tests for uncovered lines
Example:
```python
@pytest.mark.asyncio
async def test_add_episode_already_in_playlist():
    """Test that adding duplicate episode raises ConflictError"""
    # Create playlist with episode
    # Try to add same episode again
    # Assert ConflictError raised
```

Issue: Missing Pydantic field validation
Fix: Add validators with constraints
Example:
```python
# BEFORE (WRONG)
title: str

# AFTER (CORRECT)
title: str = Field(..., min_length=1, max_length=200)
```

Issue: API documentation not updated
Fix: Add Playlist Management section to docs/api-design.md
Include all 7 endpoints with:
- HTTP method and URL
- Request body example
- Response body example
- Authentication requirements
- Error responses (400, 401, 403, 404, 409)

VERIFICATION AFTER FIXES:
Run these commands to verify fixes:

```bash
# 1. Run all tests
pytest backend/tests/unit/schemas/test_playlist.py \
  backend/tests/unit/services/test_playlist_service.py \
  backend/tests/integration/api/test_playlists.py -v

# 2. Check coverage
pytest backend/tests/unit/schemas/test_playlist.py \
  backend/tests/unit/services/test_playlist_service.py \
  backend/tests/integration/api/test_playlists.py \
  --cov=app.schemas.playlist \
  --cov=app.services.playlist_service \
  --cov=app.api.v1.playlists \
  --cov-report=term-missing

# 3. Run linting
ruff check backend/app/schemas/playlist.py \
  backend/app/services/playlist_service.py \
  backend/app/api/v1/playlists.py

mypy backend/app/schemas/playlist.py \
  backend/app/services/playlist_service.py \
  backend/app/api/v1/playlists.py

# 4. Verify API docs
git diff docs/api-design.md
```

OUTPUT:
After fixing all issues:
1. Update implementation report with "Fixes Applied" section
2. Document what was fixed and why
3. Include verification results showing fixes work
4. Commit fixes with descriptive message:

```bash
git add [fixed files]
git commit -m "Fix F050-Part2 review issues

Addressed critical issues from code review:
- [Issue 1 fixed]
- [Issue 2 fixed]
- ...

All tests pass, coverage ≥ 90%, linting clean."
```

START FIXING NOW:
1. Read docs/reports/F050-Part2-review-report.md
2. Identify all CRITICAL issues
3. Fix issues one by one
4. Verify each fix
5. Update implementation report
```

---

## Usage Instructions

### For Human Orchestrator

**Step 1: Verify F050-Part1 Complete**
- [ ] F050-Part1 database schema implemented
- [ ] F050-Part1 models exist (Playlist, PlaylistEpisode)
- [ ] F050-Part1 tests passing
- [ ] F050-Part1 migration applied

**Step 2: Launch Developer Agent**
1. Copy the "Developer Agent Prompt" above
2. Paste into AI agent interface (Claude, GPT-4, etc.)
3. Wait for implementation to complete
4. Verify deliverables exist (9 files)

**Step 3: Launch Reviewer Agent**
1. Copy the "Reviewer Agent Prompt" above
2. Paste into AI agent interface
3. Wait for review to complete
4. Read review report at `docs/reports/F050-Part2-review-report.md`

**Step 4: Check Review Verdict**
- If **PASS**: Proceed to F050-Part3
- If **FAIL**: Launch Fixer Agent

**Step 5: Launch Fixer Agent (if needed)**
1. Copy the "Fixer Agent Prompt" above
2. Paste into AI agent interface
3. Wait for fixes to complete
4. Re-run Reviewer Agent (go back to Step 3)

### For Automated CI/CD

```yaml
# Example GitHub Actions workflow
name: F050-Part2 Implementation and Review

on:
  workflow_dispatch:

jobs:
  verify-part1:
    runs-on: ubuntu-latest
    steps:
      - name: Verify F050-Part1 Complete
        run: |
          # Check migration exists
          # Check models exist
          # Run Part 1 tests

  implement:
    needs: verify-part1
    runs-on: ubuntu-latest
    steps:
      - name: Launch Developer Agent
        run: |
          # Use Developer Agent Prompt
          # Implement feature

  review:
    needs: implement
    runs-on: ubuntu-latest
    steps:
      - name: Launch Reviewer Agent
        run: |
          # Use Reviewer Agent Prompt
          # Review implementation

      - name: Check Verdict
        run: |
          # Parse review report
          # Exit 0 if PASS, exit 1 if FAIL

  fix:
    needs: review
    if: failure()
    runs-on: ubuntu-latest
    steps:
      - name: Launch Fixer Agent
        run: |
          # Use Fixer Agent Prompt
          # Fix issues
```

---

## Quality Gates

Before proceeding to F050-Part3, ensure:

✅ F050-Part1 completed (prerequisite)
✅ Developer Agent completed all deliverables (9 files)
✅ Reviewer Agent gave PASS verdict
✅ All 7 review stages passed
✅ Test coverage ≥ 90%
✅ All tests passing (43+)
✅ All 7 endpoints working
✅ Authorization checks working
✅ Position reordering working
✅ API documentation updated
✅ Code committed to git

**If any gate fails**: Use Fixer Agent to resolve issues

---

## Notes

- F050-Part1 must be complete before starting Part 2
- These prompts are designed for AI agents (Claude, GPT-4, etc.)
- Prompts include complete context and instructions
- Agents should work autonomously without human intervention
- Review agent must be objective and strict (quality gates matter)
- Fixer agent should only address issues, not add new features

---

**End of Agent Launch Prompts**
