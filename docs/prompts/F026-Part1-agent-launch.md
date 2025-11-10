# Agent Launch Prompts: F026-Part1 - Public Library Browsing Page (Backend API)

**Feature ID**: F026-Part1
**Design Document**: `docs/design/F026-Part1-Backend-API.md`
**Created**: 2025-11-10

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing F026-Part1 (Backend API for Public Library Browsing).

**Feature**: Public Library Browsing Page - Part 1 (Backend API)
**Scope**: Backend API endpoints only (no frontend in Part 1)

**Workflow**:
1. Launch **Developer Agent** → Implements backend APIs → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2
4. If PASS: Part 2 (Frontend) can proceed

---

## Agent 1: Developer Agent

### Purpose
Implement the backend API endpoints for public episode browsing following TDD (Test-Driven Development).

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F026-Part1: Public Library Browsing Page (Backend API).

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F026-Part1-Backend-API.md
2. Implementation Prompt: docs/prompts/F026-Part1-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Implement the backend API endpoints for browsing public podcast episodes:
- GET /api/v1/public/episodes (list with filters, sorting, pagination)
- GET /api/v1/public/episodes/{episode_id} (episode details)
- GET /api/v1/public/content-areas (filtering options)

This is Part 1 of F026 - BACKEND ONLY (no frontend work).

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ NO database migration needed (uses existing episodes.is_public from F025)
✅ Update docs/api-design.md with new endpoints
✅ Achieve 85%+ test coverage
✅ All tests must pass
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit)
✅ Public endpoints ONLY return is_public=TRUE episodes (CRITICAL SECURITY)

WORKFLOW:
1. Create feature branch: git checkout -b feature/F026-part1-public-library-api
2. Create Pydantic schemas first (backend/app/schemas/public_library.py)
3. Write tests (RED phase) - tests should FAIL initially
   - Unit tests for API endpoints
   - Unit tests for service layer
   - Integration tests for end-to-end flows
4. Write service layer (GREEN phase) - backend/app/services/public_library_service.py
5. Write API router (GREEN phase) - backend/app/api/v1/public_library.py
6. Refactor (BLUE phase) - tests still PASS
7. Verify coverage: pytest --cov=... ≥ 85%
8. Run linting: ruff check && mypy
9. Run security scan: bandit -r backend/app/api/v1/public_library.py backend/app/services/public_library_service.py
10. Update docs/api-design.md with all 3 new endpoints
11. Manual testing via Swagger UI (http://localhost:8000/docs)
12. Commit changes
13. Generate implementation report: docs/reports/F026-Part1-implementation-report.md

DELIVERABLES:
- backend/app/api/v1/public_library.py (API router)
- backend/app/services/public_library_service.py (service layer)
- backend/app/schemas/public_library.py (Pydantic schemas)
- backend/tests/unit/api/v1/test_public_episodes.py (API tests)
- backend/tests/unit/services/test_public_library_service.py (service tests)
- backend/tests/integration/test_public_library_api.py (integration tests)
- Updated docs/api-design.md
- Implementation report

DO NOT:
❌ Create database migration (NOT needed)
❌ Modify docs/db_datamodel.md (NOT needed)
❌ Create frontend code (Part 2 only)
❌ Skip tests or write implementation before tests
❌ Return private episodes (is_public=FALSE) via public endpoints
❌ Leave TODO comments

SECURITY CRITICAL:
Public endpoints MUST filter by is_public = TRUE. Private episodes must return 404.
Verify this in service layer queries and tests.

Start by reading the design document completely, then begin TDD implementation with schemas first.
```

### Expected Output
- 3 API endpoints implemented
- PublicLibraryService with filtering, sorting, pagination
- 85%+ test coverage
- docs/api-design.md updated
- File created: `docs/reports/F026-Part1-implementation-report.md`
- All tests passing
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the backend API implementation against design document and quality standards.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F026-Part1: Public Library Browsing Page (Backend API).

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F026-Part1-Backend-API.md
2. Implementation Report: docs/reports/F026-Part1-implementation-report.md
3. Review Prompt: docs/prompts/F026-Part1-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the backend API implementation for public episode browsing. Generate a comprehensive code review report with PASS or FAIL decision.

This is Part 1 (Backend API only) - NO frontend code should exist yet.

REVIEW STAGES (follow in order):

1. Database Changes Verification ⚠️ CRITICAL
   - Verify NO new migration created (design says not needed)
   - Verify episodes.is_public column exists (from F025)
   - Verify docs/db_datamodel.md NOT modified
   - Check if recommended index exists (document if missing)

2. API Endpoint Alignment ⚠️ CRITICAL
   - Verify 3 endpoints exist: GET /api/v1/public/episodes, GET /api/v1/public/episodes/{episode_id}, GET /api/v1/public/content-areas
   - Verify docs/api-design.md updated with all endpoints
   - Verify query parameters match design doc
   - Verify response schemas match design doc
   - NO frontend calls to check (Part 1 is backend only)

3. TDD Compliance ⚠️ CRITICAL
   - Run tests: pytest backend/tests/unit/api/v1/test_public_episodes.py backend/tests/unit/services/test_public_library_service.py backend/tests/integration/test_public_library_api.py -v
   - Check coverage: pytest --cov=... --cov-report=term-missing (must be ≥85%)
   - Verify test cases from design doc Section 5.1 exist:
     * List episodes with filters (topic, content area, duration, date)
     * Sort options (recent, popular, top rated)
     * Pagination (offset/limit)
     * Invalid parameters (422 errors)
     * Episode details (public, private 404, not found 404)
     * Content areas list

4. Security Review ⚠️ HIGH
   - Run bandit: bandit -r backend/app/api/v1/public_library.py backend/app/services/public_library_service.py -ll
   - CRITICAL: Verify public endpoints filter by is_public = TRUE
   - Verify private episodes return 404 (not 403)
   - Verify input validation (Pydantic schemas)
   - Verify no SQL injection (SQLAlchemy ORM used)
   - Check tests verify private episodes not accessible

5. Code Quality Review 📊 MEDIUM
   - Run linting: ruff check && mypy
   - Verify service layer separated from API layer
   - Verify docstrings present
   - Verify no code duplication

6. Performance Review 📊 MEDIUM
   - Check for N+1 queries (use joinedload/selectinload)
   - Verify pagination implemented
   - Check if recommended indexes exist

SEVERITY LEVELS:
🔴 CRITICAL: Public endpoints returning private episodes, SQL injection, API mismatch
🟠 HIGH: Missing docs, performance issues, missing tests
🟡 MEDIUM: Code style, missing docstrings
⚪ LOW: Suggestions only

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues + Test coverage ≥ 85%
❌ FAIL: Any CRITICAL or unresolved HIGH issues OR coverage < 85%

CRITICAL SECURITY CHECK:
Verify service layer queries include:
- Episode.is_public == True
- Episode.status == 'completed'

Verify tests exist for:
- Private episode returns 404 (test_get_episode_details_not_public)
- Only public episodes in list (test_list_public_episodes_returns_only_public)

DELIVERABLES:
Generate code review report at: docs/reports/F026-Part1-code-review-report.md

The report must include:
- Review summary (all 6 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Test coverage percentage
- Security verification (is_public filter verified)
- Part 2 readiness assessment (are APIs ready for frontend?)

Start by reading the design document and implementation report, then proceed with systematic review.
```

### Expected Output
- File created: `docs/reports/F026-Part1-code-review-report.md`
- Decision: PASS or FAIL
- If PASS: APIs ready for Part 2 (Frontend)
- If FAIL: Launch Fixer Agent

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F026-Part1: Public Library Browsing Page (Backend API).

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F026-Part1-Backend-API.md
2. Implementation Report: docs/reports/F026-Part1-implementation-report.md
3. Code Review Report: docs/reports/F026-Part1-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for feature F026-Part1 has FAILED. The code review report contains CRITICAL and/or HIGH severity issues that MUST be fixed.

YOUR MISSION:
Fix all CRITICAL and HIGH issues while maintaining test coverage and code quality.

COMMON CRITICAL ISSUES FOR F026-Part1:
- Public endpoints returning private episodes (is_public=FALSE) → SECURITY VULNERABILITY
- Missing is_public filter in service layer queries
- API endpoints not documented in docs/api-design.md
- Test coverage < 85%
- Tests failing

WORKFLOW:
1. Read code review report completely
2. Identify all CRITICAL issues (🔴)
3. Identify all HIGH issues (🟠)
4. For each issue:
   a. Understand what's wrong
   b. Fix following TDD (write/update test first if needed)
   c. Verify fix works
   d. Document what you changed

5. After all fixes:
   - Run tests: pytest ... -v (must pass 100%)
   - Check coverage: pytest --cov=... (must be ≥85%)
   - Run linting: ruff check && mypy
   - Run security scan: bandit -r ...
   - Verify is_public filter exists in all queries

6. Commit fixes
7. Update implementation report with fixes made

CRITICAL SECURITY FIX (if applicable):
If review found missing is_public filter:

# In PublicLibraryService.list_public_episodes():
query = select(Episode).where(
    and_(
        Episode.is_public == True,  # MUST ADD THIS
        Episode.status == 'completed'
    )
)

# In PublicLibraryService.get_episode_details():
query = select(Episode).where(
    and_(
        Episode.episode_id == episode_id,
        Episode.is_public == True,  # MUST ADD THIS
        Episode.status == 'completed'
    )
)

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests
❌ Reduce test coverage below 85%
❌ Introduce new security vulnerabilities

AFTER FIXING:
Request NEW code review by launching Code Reviewer Agent again (return to Agent 2).

Start by carefully reviewing all CRITICAL and HIGH issues, then fix them systematically.
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests passing (100%)
- Coverage ≥85%
- Ready for re-review

### Next Step After Fixing
**Return to Agent 2** (Code Reviewer) to re-review with fixes applied.

---

## Workflow Summary for F026-Part1

```
┌──────────────────────────────────┐
│ 1. Launch Developer Agent        │
│    (Backend API Implementation)  │
└────────────┬─────────────────────┘
             │
             ▼
┌──────────────────────────────────┐
│ Backend API Implemented          │
│ - 3 endpoints                    │
│ - Service layer                  │
│ - Schemas                        │
│ - Tests (85%+ coverage)          │
│ - docs/api-design.md updated     │
└────────────┬─────────────────────┘
             │
             ▼
┌──────────────────────────────────┐
│ 2. Launch Code Reviewer Agent    │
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
       │   ┌───────────────────────┐
       │   │ 3. Launch Fixer Agent │
       │   └──────┬────────────────┘
       │          │
       │          ▼
       │    Fix Issues
       │          │
       │          └───────┐
       │                  │
       ▼                  ▼
┌──────────────┐   Return to Step 2
│ PART 1 DONE  │   (Re-review)
│ Ready for    │
│ Part 2       │
└──────────────┘
```

---

## Checklist for F026-Part1 Implementation

Use this checklist to track progress:

- [x] Design document created (`docs/design/F026-Part1-Backend-API.md`)
- [x] Implementation prompt created (`docs/prompts/F026-Part1-implementation-prompt.md`)
- [x] Review prompt created (`docs/prompts/F026-Part1-review-prompt.md`)
- [x] Agent launch prompts created (`docs/prompts/F026-Part1-agent-launch.md` - this file)
- [ ] Launched Developer Agent
- [ ] Implementation completed
- [ ] Implementation report generated (`docs/reports/F026-Part1-implementation-report.md`)
- [ ] Launched Code Reviewer Agent
- [ ] Code review report generated (`docs/reports/F026-Part1-code-review-report.md`)
- [ ] If PASSED - Part 1 complete, ready for Part 2 ✅
- [ ] If FAILED - Launched Fixer Agent
- [ ] Issues fixed, re-review completed
- [ ] Final PASS, Part 1 complete ✅

---

## Part 1 Success Criteria

**Backend APIs are ready for Part 2 when**:
✅ All 3 endpoints implemented and working
✅ Service layer complete with filtering, sorting, pagination
✅ Tests passing with 85%+ coverage
✅ docs/api-design.md updated
✅ Security verified (is_public filter present)
✅ Code review PASSED
✅ No CRITICAL or HIGH issues remaining

**Next Step**: Proceed to Part 2 (Frontend UI) implementation.

---

## Notes for F026-Part1

**Important Reminders**:
1. This is **backend only** - no frontend code
2. **NO database migration** - uses existing episodes.is_public
3. **NO seed data** - uses existing data
4. **Public endpoints** - no authentication required
5. **SECURITY CRITICAL**: is_public=TRUE filter mandatory in all queries
6. Part 2 depends on Part 1 - APIs must be stable before frontend work begins

**Common Pitfalls to Avoid**:
❌ Creating database migration (not needed)
❌ Returning private episodes via public endpoints (security issue)
❌ Skipping test coverage (must be ≥85%)
❌ Not documenting endpoints in docs/api-design.md
❌ Starting Part 2 before Part 1 review passes

---

**Document End**
