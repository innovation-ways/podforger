# Agent Launch Prompts: F029-Part1 - Direct Share Links (Database Schema & Backend Core)

**Feature ID**: F029-Part1
**Design Document**: `docs/design/F029-Part1-Share-Links-Database.md`
**Created**: 2025-11-09

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing F029-Part1.

**Workflow**:
1. Launch **Developer Agent** → Implements feature → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement the database schema and backend core functionality for episode share links following TDD.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F029-Part1: Direct Share Links (Database Schema & Backend Core).

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F029-Part1-Share-Links-Database.md
2. Implementation Prompt: docs/prompts/F029-Part1-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Implement the database schema and backend core functionality for episode share links following strict Test-Driven Development (TDD):
- Write tests FIRST (RED phase)
- Write minimal code to pass (GREEN phase)
- Refactor for quality (BLUE phase)

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Create Alembic migration: Add 5 columns + 2 indexes to episodes table
✅ Update docs/db_datamodel.md: Document share link fields under episodes table
✅ Create ShareLinkService: 5 methods (generate, get_by_token, revoke, track_view, get_status)
✅ Create 3 API endpoints: POST/DELETE/GET /api/v1/episodes/{episode_id}/share
✅ Update docs/api-design.md: Document all 3 endpoints
✅ Achieve 85%+ test coverage (25+ tests: 15 unit + 10 integration)
✅ All tests must pass
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit)

KEY VALIDATIONS:
- Share tokens are UUID4 format (cryptographically random)
- Only completed episodes can be shared
- Episode ownership validated on all operations (episode.podcast.user_id == user.user_id)
- Disabled shares (share_enabled=FALSE) cannot be accessed
- Atomic increment for share_view_count (prevents race conditions)

WORKFLOW:
1. Create feature branch: git checkout -b feature/F029-Part1-share-links-database
2. Create Alembic migration:
   - File: backend/alembic/versions/2025_11_09_*_f029_part1_add_episode_share_fields.py
   - upgrade(): Add 5 columns + 2 indexes
   - downgrade(): Remove indexes + columns
   - Test: alembic upgrade head && alembic downgrade -1 && alembic upgrade head
3. Update Episode model (backend/app/models/episode.py): Add 5 share fields
4. Create Pydantic schemas (backend/app/schemas/episode_sharing.py): ShareLinkResponse
5. Write unit tests (RED phase): backend/tests/unit/services/test_share_link_service.py (15+ tests)
6. Write ShareLinkService (GREEN phase): backend/app/services/share_link_service.py (5 methods)
7. Write integration tests (RED phase): backend/tests/integration/api/test_episode_sharing_api.py (10+ tests)
8. Add API endpoints (GREEN phase): backend/app/api/v1/episodes.py (3 endpoints)
9. Refactor (BLUE phase): Improve structure, add logging, add docstrings
10. Verify coverage: pytest --cov=app/services/share_link_service --cov=app/api/v1/episodes --cov-report=term-missing (≥85%)
11. Run linting: ruff check backend/ && mypy backend/
12. Run security scan: bandit -r backend/app/services/share_link_service.py backend/app/api/v1/episodes.py
13. Update documentation:
    - docs/db_datamodel.md: Add share link fields section under episodes table
    - docs/api-design.md: Document 3 new endpoints
14. Commit changes with descriptive message
15. Generate implementation report: docs/reports/F029-Part1-implementation-report.md

DELIVERABLES:
- Working code with 85%+ test coverage (25+ tests)
- All tests passing
- Alembic migration (upgrade + downgrade tested)
- Updated documentation (db_datamodel.md + api-design.md)
- Implementation report

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Hardcode URLs (use config: settings.BASE_URL)
❌ Commit broken code
❌ Create endpoints without documenting in docs/api-design.md
❌ Modify database without updating docs/db_datamodel.md

Start by reading the design document completely, then begin TDD implementation.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F029-Part1-implementation-report.md`
- All tests passing (25+ tests)
- 85%+ coverage
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F029-Part1: Direct Share Links (Database Schema & Backend Core).

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F029-Part1-Share-Links-Database.md
2. Implementation Report: docs/reports/F029-Part1-implementation-report.md
3. Review Prompt: docs/prompts/F029-Part1-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented code against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):
1. Database Changes Verification ⚠️ CRITICAL
   - Check Alembic migration exists: backend/alembic/versions/*_f029_part1_*.py
   - Verify migration adds 5 columns + 2 indexes to episodes table
   - Test migration works: alembic upgrade head && alembic downgrade -1
   - Verify docs/db_datamodel.md updated (share link fields documented under episodes table)
   - Verify indexes created: idx_episodes_share_token, idx_episodes_share_enabled_views

2. API Endpoint Alignment ⚠️ CRITICAL
   - Verify 3 endpoints exist in backend: POST/DELETE/GET /api/v1/episodes/{episode_id}/share
   - Verify all endpoints require authentication (Depends(get_current_user))
   - Verify episode ownership validated (episode.podcast.user_id == user.user_id)
   - Verify docs/api-design.md updated with all 3 endpoints
   - Verify request/response schemas match design doc (ShareLinkResponse)

3. TDD Compliance ⚠️ CRITICAL
   - Run tests: pytest tests/unit/services/test_share_link_service.py tests/integration/api/test_episode_sharing_api.py -v
   - Verify 100% pass rate (expected 25+ tests: 15 unit + 10 integration)
   - Check coverage: pytest --cov=app/services/share_link_service --cov=app/api/v1/episodes --cov-report=term-missing
   - Verify coverage ≥ 85%
   - Verify tests cover happy path, error cases, edge cases

4. Security Review ⚠️ HIGH
   - Run bandit: bandit -r backend/app/services/share_link_service.py backend/app/api/v1/episodes.py -ll
   - Verify share tokens are UUID4 (cryptographically random, not sequential)
   - Verify episode ownership validated on all operations
   - Verify only completed episodes can be shared
   - Verify disabled shares (share_enabled=FALSE) cannot be accessed
   - Verify no SQL injection (all queries use SQLAlchemy ORM)
   - Verify no hardcoded secrets

5. Code Quality Review 📊 MEDIUM
   - Run linting: ruff check backend/app/services/share_link_service.py backend/app/api/v1/episodes.py
   - Run type check: mypy backend/app/services/share_link_service.py backend/app/api/v1/episodes.py
   - Verify docstrings present (Google-style)
   - Verify code structure (small functions, no duplication)
   - Verify logging uses structlog

6. Performance Review 📊 MEDIUM
   - Verify indexes defined in migration
   - Verify atomic update for view count (prevents race conditions)
   - Verify no N+1 queries (episode fetched with podcast in single query if needed)

SEVERITY LEVELS:
🔴 CRITICAL: Missing migration, missing docs, missing tests, SQL injection, auth bypass → MUST FIX
🟠 HIGH: Missing test coverage, security issues, missing validation → SHOULD FIX
🟡 MEDIUM: Code style, missing docstrings, edge cases → CAN DEFER
⚪ LOW: Suggestions only → NICE TO HAVE

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLES:
Generate code review report at: docs/reports/F029-Part1-code-review-report.md

The report must include:
- Review summary (all 6 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Verification commands used
- Test coverage percentage
- Next steps (merge if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review.
```

### Expected Output
- File created: `docs/reports/F029-Part1-code-review-report.md`
- Decision: PASS or FAIL
- If PASS: Code ready for merge, Part 2 can begin
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F029-Part1: Direct Share Links (Database Schema & Backend Core).

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F029-Part1-Share-Links-Database.md
2. Implementation Report: docs/reports/F029-Part1-implementation-report.md
3. Code Review Report: docs/reports/F029-Part1-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for feature F029-Part1 has FAILED. The code review report contains a list of CRITICAL and HIGH severity issues that MUST be fixed before the code can be merged.

YOUR MISSION:
Fix all CRITICAL and HIGH issues identified in the code review report while maintaining test coverage and code quality.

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
   - Run all tests: pytest tests/unit/services/test_share_link_service.py tests/integration/api/test_episode_sharing_api.py -v
   - Verify 100% pass rate
   - Check coverage: pytest --cov=app/services/share_link_service --cov=app/api/v1/episodes --cov-report=term-missing
   - Verify coverage ≥ 85%
   - Run linting: ruff check backend/ && mypy backend/
   - Run security scan: bandit -r backend/app/services/share_link_service.py backend/app/api/v1/episodes.py
   - Verify all checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

CRITICAL FIXES EXAMPLES (will be in code review report):
- Missing Alembic migration
- Missing docs/db_datamodel.md update
- Missing docs/api-design.md update
- Missing episode ownership validation
- SQL injection vulnerability
- Authentication bypass
- Test coverage < 85%
- Missing tests for error cases

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests while fixing
❌ Reduce test coverage
❌ Introduce new issues
❌ Leave TODO comments

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again (return to Agent 2).

Start by carefully reviewing all CRITICAL and HIGH issues, then fix them one by one.
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests still passing (100%)
- Coverage still ≥85%
- Ready for re-review

### Next Step After Fixing
**Return to Agent 2** (Code Reviewer) to re-review the code with fixes applied.

---

## Workflow Summary

```
┌──────────────────────────┐
│ 1. Launch Developer      │
│    Agent                 │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Code Implemented         │
│ - Alembic migration      │
│ - ShareLinkService       │
│ - 3 API endpoints        │
│ - 25+ tests (85%+ cov)   │
│ - Docs updated           │
│ Report Generated         │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ 2. Launch Code Reviewer  │
│    Agent                 │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Review Report Generated  │
│ Decision: PASS or FAIL?  │
└─────────┬────────────────┘
          │
    ┌─────┴─────┐
    │           │
    ▼           ▼
  PASS        FAIL
    │           │
    │           ▼
    │     ┌──────────────────────────┐
    │     │ 3. Launch Fixer Agent    │
    │     └─────────┬────────────────┘
    │               │
    │               ▼
    │         Fix Issues
    │               │
    │               └──────────┐
    │                          │
    ▼                          ▼
  MERGE              Return to Step 2
  Part 2 Begins      (Re-review)
```

---

## Checklist for F029-Part1 Implementation

Use this checklist to track progress:

- [ ] Step 1: Design document created (`docs/design/F029-Part1-Share-Links-Database.md`)
- [ ] Step 2: Implementation prompt created (`docs/prompts/F029-Part1-implementation-prompt.md`)
- [ ] Step 3: Review prompt created (`docs/prompts/F029-Part1-review-prompt.md`)
- [ ] Step 4: Agent launch prompts created (`docs/prompts/F029-Part1-agent-launch.md` - this file)
- [ ] Step 5: Launched Developer Agent
- [ ] Step 6: Implementation completed
- [ ] Step 7: Implementation report generated (`docs/reports/F029-Part1-implementation-report.md`)
- [ ] Step 8: Launched Code Reviewer Agent
- [ ] Step 9: Code review report generated (`docs/reports/F029-Part1-code-review-report.md`)
- [ ] Step 10a: If PASSED - Ready for merge ✅ → Proceed to Part 2
- [ ] Step 10b: If FAILED - Launched Fixer Agent
- [ ] Step 11: Issues fixed, re-review completed
- [ ] Step 12: Final PASS, ready for merge ✅ → Proceed to Part 2

---

## Notes

**Important Reminders**:
1. Always read design document COMPLETELY before starting
2. Follow TDD strictly (tests before code - 25+ tests expected)
3. Check all critical verification points:
   - Database migration (5 columns + 2 indexes)
   - docs/db_datamodel.md update
   - docs/api-design.md update
   - Episode ownership validation
   - Only completed episodes can be shared
4. Achieve 85%+ test coverage
5. Fix all CRITICAL and HIGH issues before merging

**Success Criteria**:
✅ All tests passing (25+ tests)
✅ Coverage ≥ 85%
✅ No CRITICAL or HIGH review issues
✅ Migration tested (upgrade + downgrade)
✅ All documentation updated
✅ Code review report shows PASS

**Part 2 Dependencies**:
- Part 2 (Public Episode API) depends on Part 1 completion
- Part 2 needs share_token field in database
- Part 2 will use ShareLinkService methods (get_episode_by_share_token, track_share_view)

---

**Document End**
