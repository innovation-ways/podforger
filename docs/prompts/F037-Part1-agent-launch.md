# Agent Launch Prompts: F037-Part1 - Episode Likes/Reactions (Backend)

**Feature ID**: F037-Part1
**Design Document**: `docs/design/F037-Part1-Backend-API.md`
**Created**: 2025-11-09

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing F037-Part1 (Episode Likes Backend).

**Workflow**:
1. Launch **Developer Agent** → Implements backend (database + API) → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement the complete backend infrastructure for episode likes/reactions following TDD and PodForger coding guidelines.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F037-Part1: Episode Likes/Reactions (Backend).

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F037-Part1-Backend-API.md
2. Implementation Prompt: docs/prompts/F037-Part1-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Database Schema: docs/db_datamodel.md
6. API Design: docs/api-design.md

YOUR MISSION:
Implement the backend infrastructure for episode likes/reactions:
- 1 new database table (episode_likes) with 4 indexes
- 5 new REST API endpoints
- Service layer (EpisodeLikeService)
- Pydantic schemas for request/response validation
- 73+ tests with 85%+ coverage

FOLLOW STRICT TDD (RED-GREEN-REFACTOR):
🔴 RED: Write tests FIRST - tests should FAIL initially
🟢 GREEN: Write minimal code to pass tests
🔵 REFACTOR: Improve code quality while tests still pass

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Create Alembic migration for episode_likes table
✅ Migration must have upgrade() AND downgrade() functions
✅ Update docs/db_datamodel.md (table count 42 → 43, add episode_likes documentation)
✅ Create 5 API endpoints (like, unlike, get status, liked episodes, popular)
✅ Update docs/api-design.md (document all 5 endpoints)
✅ Achieve 85%+ test coverage (73+ tests total)
✅ All tests must pass (100% pass rate)
✅ No linting errors (ruff check, mypy)
✅ No security issues (bandit -r backend/app/)
✅ Authentication/authorization enforced (cannot like private episodes)
✅ Rate limiting integrated (F022: 60/min writes, 300/min reads)

IMPLEMENTATION ORDER:
1. Create feature branch: git checkout -b feature/f037-part1-episode-likes-backend
2. Create Alembic migration (episode_likes table, indexes, foreign keys)
3. Test migration: alembic upgrade head && alembic downgrade -1 && alembic upgrade head
4. Write model tests (8+ tests) → Implement EpisodeLike model → Tests pass
5. Write service tests (25+ tests) → Implement EpisodeLikeService → Tests pass
6. Write Pydantic schemas (4 schemas for request/response)
7. Write API tests (30+ tests) → Implement API router (5 endpoints) → Tests pass
8. Write security tests (10+ tests) → Verify auth, authz, validation
9. Update existing episode endpoints (add like_count, user_has_liked fields)
10. Verify coverage: pytest --cov=backend --cov-report=term-missing (must be ≥85%)
11. Run linting: ruff check backend/ && mypy backend/
12. Run security scan: bandit -r backend/app/
13. Update docs/db_datamodel.md (episode_likes table, table count, referenced by)
14. Update docs/api-design.md (5 new endpoints, request/response examples)
15. Commit code with descriptive message
16. Generate implementation report: docs/reports/F037-Part1-implementation-report.md

FILE STRUCTURE TO CREATE:
- backend/app/models/episode_like.py (SQLAlchemy model)
- backend/app/services/episode_like_service.py (Service layer with 5 methods)
- backend/app/schemas/episode_like.py (4 Pydantic schemas)
- backend/app/api/v1/episode_likes.py (API router with 5 endpoints)
- backend/alembic/versions/YYYY_MM_DD_HHMM_f037_part1_episode_likes.py (Migration)
- backend/tests/unit/models/test_episode_like.py (8+ tests)
- backend/tests/unit/services/test_episode_like_service.py (25+ tests)
- backend/tests/integration/test_episode_likes_api.py (30+ tests)
- backend/tests/security/test_episode_likes_security.py (10+ tests)

KEY FEATURES TO IMPLEMENT:
- Like/unlike episodes (idempotent - multiple likes = 1 like)
- Get like count + user's like status
- Get user's liked episodes (paginated, sorted)
- Get popular episodes (sorted by likes, time windows, pagination)
- Authorization: Cannot like private episodes unless owner
- Rate limiting: 60/min for writes, 300/min for reads

DELIVERABLES:
- Working code with 85%+ test coverage
- All tests passing (73+ tests)
- Database migration tested (upgrade + downgrade)
- Updated documentation (db_datamodel.md, api-design.md)
- Implementation report

DO NOT:
❌ Skip tests or write implementation before tests
❌ Leave TODO comments in production code
❌ Hardcode values that should be config
❌ Commit broken code (tests failing)
❌ Create endpoints without documenting in docs/api-design.md
❌ Modify database without updating docs/db_datamodel.md
❌ Skip migration downgrade() function

Start by reading the design document completely, then begin TDD implementation with the database migration.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F037-Part1-implementation-report.md`
- All 73+ tests passing
- Coverage ≥ 85%
- Migration works (upgrade + downgrade)
- Documentation updated
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the backend implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F037-Part1: Episode Likes/Reactions (Backend).

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F037-Part1-Backend-API.md
2. Implementation Report: docs/reports/F037-Part1-implementation-report.md
3. Review Prompt: docs/prompts/F037-Part1-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented backend code against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):

**Stage 1: Database Changes Verification ⚠️ CRITICAL**
- Check Alembic migration exists: backend/alembic/versions/*f037_part1_episode_likes*.py
- Verify upgrade() creates: episode_likes table, 4 indexes, 2 foreign keys, unique constraint
- Verify downgrade() drops everything in reverse order (not just "pass")
- Test migration: alembic upgrade head && alembic downgrade -1 (both must succeed)
- Verify docs/db_datamodel.md updated:
  * Table count: 42 → 43 tables
  * episode_likes table fully documented
  * episodes "Referenced By" includes episode_likes
  * users "Referenced By" includes episode_likes

**Stage 2: API Endpoint Alignment ⚠️ CRITICAL**
- Extract all 5 backend endpoints (search for @router.post, @router.delete, @router.get)
- Verify exact URLs:
  * POST /api/v1/episodes/{episode_id}/like
  * DELETE /api/v1/episodes/{episode_id}/like
  * GET /api/v1/episodes/{episode_id}/likes
  * GET /api/v1/users/me/liked-episodes
  * GET /api/v1/episodes/popular
- Verify docs/api-design.md updated (all 5 endpoints documented with examples)
- Verify Pydantic schemas match design doc Section 3.3

**Stage 3: TDD Compliance ⚠️ CRITICAL**
- Run tests: pytest -v -k "episode_like" (must show 100% pass rate)
- Count tests: Must have 73+ tests total (8 model + 25 service + 30 API + 10 security)
- Check coverage: pytest --cov=backend --cov-report=term-missing (must be ≥85%)
- Verify tests cover:
  * Model creation, constraints, cascade deletes
  * Service methods (like, unlike, get status, liked episodes, popular)
  * API endpoints (success cases, error cases, authentication, authorization)
  * Security (auth required, authz checks, input validation)

**Stage 4: Security Review ⚠️ HIGH**
- Run bandit: bandit -r backend/app/models/episode_like.py backend/app/services/episode_like_service.py backend/app/api/v1/episode_likes.py
- Check SQL injection prevention (no string interpolation in queries)
- Verify authentication: Like/unlike require get_current_user dependency
- Verify authorization: Cannot like private episode unless owner
- Verify input validation: episode_id, limit, offset, order_by, time_window
- Verify rate limiting: 60/min for writes, 300/min for reads

**Stage 5: Code Quality Review 📊 MEDIUM**
- Run linting: ruff check backend/ && mypy backend/
- Check docstrings (all public functions have Google-style docstrings)
- Check error handling (specific exceptions, descriptive messages)
- Check no TODO comments in production code

**Stage 6: Performance Review 📊 MEDIUM**
- Check indexes defined (4 indexes in migration)
- Check no N+1 queries
- Check pagination implemented (limit/offset)
- Check queries use func.count() not len(results.all())

SEVERITY LEVELS:
🔴 CRITICAL: Security, missing migrations, API mismatch, test coverage < 85% → MUST FIX
🟠 HIGH: Missing docs, authorization gaps, performance issues → SHOULD FIX
🟡 MEDIUM: Code style, linting warnings → CAN DEFER
⚪ LOW: Suggestions only → NICE TO HAVE

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLES:
Generate code review report at: docs/reports/F037-Part1-code-review-report.md

The report must include:
- Review summary (all 6 stages with checklists)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Verification commands used
- Test coverage percentage
- Endpoint verification table
- Next steps (merge if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review of all 6 stages.
```

### Expected Output
- File created: `docs/reports/F037-Part1-code-review-report.md`
- Decision: PASS or FAIL
- If PASS: Code ready for merge, proceed to F037-Part2 (Frontend)
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F037-Part1: Episode Likes/Reactions (Backend).

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F037-Part1-Backend-API.md
2. Implementation Report: docs/reports/F037-Part1-implementation-report.md
3. Code Review Report: docs/reports/F037-Part1-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for F037-Part1 has FAILED. The code review report contains CRITICAL and/or HIGH severity issues that MUST be fixed before the code can be merged.

YOUR MISSION:
Fix all CRITICAL and HIGH issues identified in the code review report while maintaining test coverage and code quality.

WORKFLOW:
1. Read the code review report completely
2. Identify all CRITICAL issues (🔴) - these BLOCK merge
3. Identify all HIGH issues (🟠) - these SHOULD be fixed
4. For each issue:
   a. Understand what's wrong
   b. Fix the issue following TDD:
      - If test missing: Write test first (RED) → Implement fix (GREEN) → Refactor (BLUE)
      - If implementation wrong: Fix code → Ensure tests pass
   c. Verify the fix works
   d. Document what you changed

5. After all fixes:
   - Run all tests: pytest -v (must pass 100%)
   - Check coverage: pytest --cov=backend --cov-report=term-missing (must be ≥85%)
   - Run linting: ruff check backend/ && mypy backend/
   - Run security scan: bandit -r backend/app/
   - Verify all review stage checklists now pass

6. Commit fixes: git commit -m "Fix F037-Part1 review issues: [list issues fixed]"
7. Update implementation report with fixes made

COMMON CRITICAL ISSUES TO WATCH FOR:
- ❌ Migration missing downgrade() function → Add complete downgrade logic
- ❌ docs/db_datamodel.md not updated → Add episode_likes documentation, update table count
- ❌ Endpoints not documented in docs/api-design.md → Add all 5 endpoints with examples
- ❌ Test coverage < 85% → Add missing tests to reach 85%
- ❌ Tests failing → Fix implementation bugs
- ❌ Authorization missing → Add check for private episode access
- ❌ Input validation missing → Add validation for episode_id, limit, offset, etc.

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests while fixing
❌ Reduce test coverage
❌ Introduce new issues
❌ Leave TODO comments
❌ Commit code with failing tests

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again (return to Agent 2).

Start by carefully reviewing all CRITICAL and HIGH issues in the code review report, then fix them one by one following TDD.
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests still passing (100%)
- Coverage still ≥85%
- Documentation complete
- Ready for re-review

### Next Step After Fixing
**Return to Agent 2** (Code Reviewer) to re-review the code with fixes applied.

---

## Workflow Summary

```
┌──────────────────────────────────────┐
│ 1. Launch Developer Agent            │
│    Implements backend (DB + API)     │
└───────────────┬──────────────────────┘
                │
                ▼
┌──────────────────────────────────────┐
│ Backend Implemented:                 │
│ - episode_likes table                │
│ - 5 API endpoints                    │
│ - 73+ tests (85%+ coverage)          │
│ - Implementation report generated    │
└───────────────┬──────────────────────┘
                │
                ▼
┌──────────────────────────────────────┐
│ 2. Launch Code Reviewer Agent        │
│    Reviews 6 stages systematically   │
└───────────────┬──────────────────────┘
                │
                ▼
┌──────────────────────────────────────┐
│ Review Report Generated              │
│ Decision: PASS or FAIL?              │
└───────────────┬──────────────────────┘
                │
          ┌─────┴─────┐
          │           │
          ▼           ▼
        PASS        FAIL
          │           │
          │           ▼
          │     ┌──────────────────────────┐
          │     │ 3. Launch Fixer Agent    │
          │     │    Fix CRITICAL + HIGH   │
          │     └─────────┬────────────────┘
          │               │
          │               ▼
          │         Fix Issues
          │               │
          │               └──────────┐
          │                          │
          ▼                          ▼
    MERGE & PROCEED         Return to Step 2
    TO PART 2              (Re-review)
```

---

## Checklist for F037-Part1 Implementation

Use this checklist to track progress:

**Documentation Phase** ✅:
- [x] Design document created: `docs/design/F037-Part1-Backend-API.md`
- [x] Implementation prompt created: `docs/prompts/F037-Part1-implementation-prompt.md`
- [x] Review prompt created: `docs/prompts/F037-Part1-review-prompt.md`
- [x] Agent launch prompts created: `docs/prompts/F037-Part1-agent-launch.md` (this file)

**Implementation Phase** (Agent 1):
- [ ] Step 5: Launched Developer Agent
- [ ] Step 6: Implementation completed
  - [ ] episode_likes table created (migration)
  - [ ] EpisodeLike model implemented
  - [ ] EpisodeLikeService implemented (5 methods)
  - [ ] 5 API endpoints implemented
  - [ ] 73+ tests written (85%+ coverage)
  - [ ] All tests passing
  - [ ] docs/db_datamodel.md updated
  - [ ] docs/api-design.md updated
- [ ] Step 7: Implementation report generated: `docs/reports/F037-Part1-implementation-report.md`

**Review Phase** (Agent 2):
- [ ] Step 8: Launched Code Reviewer Agent
- [ ] Step 9: Code review report generated: `docs/reports/F037-Part1-code-review-report.md`
- [ ] Step 10a: If PASSED - Ready for Part 2 ✅
- [ ] Step 10b: If FAILED - Launched Fixer Agent

**Fix Phase** (Agent 3, if needed):
- [ ] Step 11: Issues fixed, re-review completed
- [ ] Step 12: Final PASS, ready for Part 2 ✅

**Completion**:
- [ ] Step 13: Update `docs/project_roadmap.md` (mark F037-Part1 as ✅ Complete)
- [ ] Step 14: Proceed to F037-Part2 (Frontend Integration)

---

## Expected Deliverables (Part 1 Complete)

**Code**:
- ✅ `backend/app/models/episode_like.py` - SQLAlchemy model
- ✅ `backend/app/services/episode_like_service.py` - Service layer
- ✅ `backend/app/schemas/episode_like.py` - Pydantic schemas (4 schemas)
- ✅ `backend/app/api/v1/episode_likes.py` - API router (5 endpoints)
- ✅ `backend/alembic/versions/YYYY_MM_DD_HHMM_f037_part1_episode_likes.py` - Migration
- ✅ 4 test files (8 + 25 + 30 + 10 = 73+ tests)

**Documentation**:
- ✅ `docs/db_datamodel.md` updated (43 tables, episode_likes documented)
- ✅ `docs/api-design.md` updated (5 endpoints documented)
- ✅ `docs/reports/F037-Part1-implementation-report.md`
- ✅ `docs/reports/F037-Part1-code-review-report.md` (PASS status)

**Quality Metrics**:
- ✅ Test coverage: ≥85%
- ✅ All tests passing: 100%
- ✅ Linting: Clean (ruff, mypy)
- ✅ Security: Clean (bandit)
- ✅ Migration: Tested (upgrade + downgrade)

---

## Notes

**Important Reminders**:
1. Always read design document COMPLETELY before starting
2. Follow TDD strictly (tests before code, always)
3. Check all critical verification points:
   - Database migration (upgrade + downgrade)
   - docs/db_datamodel.md updated
   - docs/api-design.md updated
   - Test coverage ≥85%
   - Authentication/authorization enforced
4. Fix all CRITICAL and HIGH issues before merging

**Success Criteria for Part 1**:
✅ All tests passing (73+ tests)
✅ Coverage ≥ 85%
✅ Migration works (upgrade + downgrade)
✅ All 5 endpoints functional
✅ Documentation complete
✅ No CRITICAL or HIGH review issues
✅ Code review report shows PASS

**After Part 1 Complete**:
→ Proceed to F037-Part2 (Frontend Integration)
→ Frontend can consume backend APIs
→ Complete episode likes feature

---

**Document End**
