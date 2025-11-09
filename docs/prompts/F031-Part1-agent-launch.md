# Agent Launch Prompts: F031-Part1 - Playback History Database & Services

**Feature ID**: F031-Part1
**Design Document**: `docs/design/F031-Part1-Database-Services.md`
**Created**: 2025-11-09

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing F031-Part1: Playback History and Resume - Database Schema & Backend Core Services.

**Workflow**:
1. Launch **Developer Agent** → Implements database schema + services → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement the database schema and service layer for playback tracking following TDD (Test-Driven Development) and PodForger coding guidelines.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing F031-Part1: Playback History and Resume - Database Schema & Backend Core Services.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F031-Part1-Database-Services.md
2. Implementation Prompt: docs/prompts/F031-Part1-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Current Database Schema: docs/db_datamodel.md

YOUR MISSION:
Implement the foundational database schema and service layer for playback tracking following strict Test-Driven Development (TDD):
- Write tests FIRST (RED phase)
- Write minimal code to pass (GREEN phase)
- Refactor for quality (BLUE phase)

WHAT YOU'RE BUILDING:
✅ playback_history table (12 fields, 5 indexes, 3 FKs, 1 trigger, 2 constraints)
✅ playback_progress table (7 fields, 3 indexes, 2 FKs, 2 constraints)
✅ PlaybackHistory SQLAlchemy model with relationships
✅ PlaybackProgress SQLAlchemy model with relationships
✅ PlaybackHistoryService (record_playback, get_user_history, mark_as_completed, toggle_favorite)
✅ PlaybackProgressService (update_progress, get_resume_position, delete_progress)
✅ Alembic migration (upgrade + downgrade)
✅ Unit tests (30+ tests, 85%+ coverage)
✅ Integration tests (10+ tests for constraints, cascade deletes, trigger)

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Create Alembic migration in backend/alembic/versions/
   - File: 2025_11_09_XXXX_f031_part1_playback_tracking.py
   - upgrade() creates both tables + all indexes + trigger
   - downgrade() drops trigger + indexes + tables (not just pass)
✅ Test migration: alembic upgrade head (must work)
✅ Test rollback: alembic downgrade -1 (must work)
✅ Update docs/db_datamodel.md:
   - Increment table count by 2
   - Add "Playback Tracking Tables" section
   - Document playback_history (fields, indexes, FKs, constraints, trigger)
   - Document playback_progress (fields, indexes, FKs, constraints)
   - Update "Referenced By" for users, episodes, podcasts tables
✅ Achieve 85%+ test coverage (target: 90%+)
✅ All tests must pass (100% pass rate)
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit)

WORKFLOW:
1. Create feature branch (already exists): claude/f031-playback-history-docs-011CUxyzSMWPMHthdarXhryZ
2. 🔴 RED: Write test for PlaybackHistory model → Test FAILS
3. 🟢 GREEN: Create minimal PlaybackHistory model → Test PASSES
4. 🔵 REFACTOR: Add relationships, constraints → Tests still PASS
5. Repeat for PlaybackProgress model
6. Create Alembic migration:
   - alembic revision -m "F031-Part1: Add playback tracking tables"
   - Copy SQL from design doc Section 2.1
   - Test: alembic upgrade head && alembic downgrade -1
7. 🔴 RED: Write tests for PlaybackHistoryService methods
8. 🟢 GREEN: Implement minimal service methods
9. 🔵 REFACTOR: Add upsert logic, validation, error handling
10. Repeat for PlaybackProgressService
11. Write integration tests (cascade deletes, constraints, trigger)
12. Verify coverage: pytest --cov (must be ≥ 85%)
13. Run linting: ruff check && mypy
14. Run security scan: bandit -r backend/app/
15. Update docs/db_datamodel.md (copy from design doc Section 2.3)
16. Commit with descriptive message
17. Generate implementation report: docs/reports/F031-Part1-implementation-report.md

DELIVERABLES:
- backend/app/models/playback_history.py (NEW)
- backend/app/models/playback_progress.py (NEW)
- backend/app/services/playback_history_service.py (NEW)
- backend/app/services/playback_progress_service.py (NEW)
- backend/alembic/versions/2025_11_09_*_f031_part1_*.py (NEW)
- backend/tests/unit/services/test_playback_history_service.py (15+ tests)
- backend/tests/unit/services/test_playback_progress_service.py (15+ tests)
- backend/tests/integration/test_playback_tracking_integration.py (10+ tests)
- docs/db_datamodel.md (UPDATED)
- docs/reports/F031-Part1-implementation-report.md (NEW)

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Hardcode values
❌ Commit broken code
❌ Skip migration
❌ Forget to update docs/db_datamodel.md
❌ Skip indexes (especially partial index for incomplete episodes)
❌ Skip trigger for updated_at

TEST REQUIREMENTS (CRITICAL):
✅ 15+ tests for PlaybackHistoryService:
   - test_record_playback_creates_history_entry
   - test_record_playback_updates_existing_entry
   - test_record_playback_increments_listen_count
   - test_record_playback_updates_total_listen_time
   - test_record_playback_calculates_completion_percentage
   - test_mark_as_completed_sets_percentage_to_100
   - test_get_user_history_returns_recent_episodes
   - test_get_user_history_pagination_works
   - test_record_playback_invalid_user_raises_error
   - test_record_playback_invalid_episode_raises_error
   - ... (see design doc Section 5.1)

✅ 15+ tests for PlaybackProgressService:
   - test_update_progress_creates_new_record
   - test_update_progress_updates_existing_record
   - test_update_progress_same_position_twice_is_idempotent
   - test_get_resume_position_returns_saved_position
   - test_delete_progress_removes_record
   - test_update_progress_invalid_user_raises_error
   - test_update_progress_negative_position_raises_error
   - ... (see design doc Section 5.1)

✅ 10+ integration tests:
   - test_playback_history_cascade_delete_on_user_deletion
   - test_playback_history_cascade_delete_on_episode_deletion
   - test_playback_progress_unique_constraint_enforced
   - test_playback_history_completion_percentage_constraint
   - test_playback_history_updated_at_trigger_works
   - ... (see design doc Section 5.2)

SUCCESS CRITERIA:
✅ All tests pass (100% pass rate, 40+ tests)
✅ Test coverage ≥ 85%
✅ Migration upgrade works
✅ Migration downgrade works
✅ docs/db_datamodel.md updated
✅ No linting errors
✅ No security issues
✅ Implementation report complete

Start by reading the design document completely, then begin TDD implementation with PlaybackHistory model tests.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F031-Part1-implementation-report.md`
- All tests passing (40+ tests)
- Coverage ≥ 85%
- Migration tested (upgrade + downgrade)
- docs/db_datamodel.md updated
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing F031-Part1: Playback History and Resume - Database Schema & Backend Core Services.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F031-Part1-Database-Services.md
2. Implementation Report: docs/reports/F031-Part1-implementation-report.md
3. Review Prompt: docs/prompts/F031-Part1-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented code against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):
1. Database Changes Verification ⚠️ CRITICAL
   - Check Alembic migration exists: 2025_11_09_*_f031_part1_*.py
   - Verify migration upgrade() creates both tables + 9 indexes + trigger
   - Verify migration downgrade() drops trigger + indexes + tables
   - Test: alembic upgrade head (must work)
   - Test: alembic downgrade -1 (must work)
   - Verify docs/db_datamodel.md updated:
     * Table count incremented by 2
     * playback_history documented (12 fields, 5 indexes, 3 FKs, 2 constraints, 1 trigger)
     * playback_progress documented (7 fields, 3 indexes, 2 FKs, 2 constraints)
     * "Referenced By" updated for users, episodes, podcasts

2. API Endpoint Alignment ⚠️ CRITICAL
   - N/A (Part 1 has no API endpoints)

3. TDD Compliance ⚠️ CRITICAL
   - Run tests: pytest -v (must show 100% pass rate, 40+ tests)
   - Check coverage: pytest --cov (must be ≥85%)
   - Verify tests exist:
     * backend/tests/unit/services/test_playback_history_service.py (15+ tests)
     * backend/tests/unit/services/test_playback_progress_service.py (15+ tests)
     * backend/tests/integration/test_playback_tracking_integration.py (10+ tests)
   - Verify tests cover:
     * Happy path (record_playback, update_progress, get_user_history)
     * Error cases (invalid user_id, invalid episode_id)
     * Edge cases (upsert behavior, cascade deletes, constraints)

4. Security Review ⚠️ HIGH
   - Run bandit: bandit -r backend/app/models/playback_*.py backend/app/services/playback_*.py
   - Check for SQL injection (no string interpolation in queries)
   - Verify input validation in service methods:
     * completion_percentage in 0-100 range
     * current_position_seconds >= 0
     * user_id, episode_id, podcast_id > 0

5. Code Quality Review 📊 MEDIUM
   - Run linting: ruff check && mypy
   - Check code structure (small functions, no duplication)
   - Verify docstrings present (Google style)

6. Performance Review 📊 MEDIUM
   - Check indexes defined:
     * user_id indexed in both tables
     * episode_id indexed in both tables
     * Composite index: (user_id, last_played_at DESC)
     * Partial index: WHERE is_completed = FALSE
   - Verify upsert pattern used (no N+1 queries)
   - Check pagination in get_user_history()

CRITICAL VERIFICATION POINTS:
✅ Migration upgrade creates: playback_history + playback_progress + 9 indexes + trigger
✅ Migration downgrade drops: trigger + 9 indexes + playback_progress + playback_history
✅ docs/db_datamodel.md table count incremented by 2
✅ Both tables fully documented in docs/db_datamodel.md
✅ 40+ tests passing (100% pass rate)
✅ Coverage ≥ 85%
✅ All critical indexes present (especially partial index for incomplete episodes)
✅ Trigger for updated_at works (test: playback_history_updated_at_trigger_works)
✅ Unique constraint enforced (test: playback_progress_unique_constraint_enforced)
✅ Cascade deletes work (tests: cascade_delete_on_user_deletion, cascade_delete_on_episode_deletion)

SEVERITY LEVELS:
🔴 CRITICAL: Missing migration, missing docs update, < 85% coverage, tests failing
🟠 HIGH: Missing indexes, missing constraints, missing tests for error cases
🟡 MEDIUM: Code style, missing docstrings
⚪ LOW: Suggestions only

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLES:
Generate code review report at: docs/reports/F031-Part1-code-review-report.md

The report must include:
- Review summary (all 6 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Verification commands used
- Test coverage percentage (exact number)
- Migration test results (upgrade + downgrade)
- Next steps (proceed to Part 2 if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review.
```

### Expected Output
- File created: `docs/reports/F031-Part1-code-review-report.md`
- Decision: PASS or FAIL
- Test coverage: XX%
- Migration status: Upgrade ✅ Downgrade ✅
- If PASS: Ready to proceed to F031-Part2
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for F031-Part1: Playback History and Resume - Database Schema & Backend Core Services.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F031-Part1-Database-Services.md
2. Implementation Report: docs/reports/F031-Part1-implementation-report.md
3. Code Review Report: docs/reports/F031-Part1-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for F031-Part1 has FAILED. The code review report contains a list of CRITICAL and HIGH severity issues that MUST be fixed before the code can be merged.

YOUR MISSION:
Fix all CRITICAL and HIGH issues identified in the code review report while maintaining test coverage and code quality.

COMMON CRITICAL ISSUES (check review report for specifics):
🔴 Migration downgrade() is just pass (must drop trigger + indexes + tables)
🔴 docs/db_datamodel.md not updated (must increment table count, document both tables)
🔴 Test coverage < 85% (must add more tests)
🔴 Tests failing (must fix failing tests)
🔴 Missing indexes (especially partial index for incomplete episodes)
🔴 Missing trigger for updated_at
🔴 Missing constraints (completion_percentage 0-100, current_position >= 0, unique user+episode)

COMMON HIGH ISSUES (check review report for specifics):
🟠 Missing tests for error cases (invalid user_id, invalid episode_id)
🟠 Missing tests for edge cases (cascade deletes, constraint violations)
🟠 Missing input validation in service methods
🟠 Missing docstrings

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
   - Run all tests: pytest -v (must pass 100%)
   - Check coverage: pytest --cov (must be ≥85%)
   - Test migration: alembic upgrade head && alembic downgrade -1
   - Run linting: ruff check && mypy
   - Run security scan: bandit -r backend/app/
   - Verify all checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

CRITICAL FIXES REQUIRED:
[Copy CRITICAL issues from code review report here]

HIGH FIXES REQUIRED:
[Copy HIGH issues from code review report here]

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests while fixing
❌ Reduce test coverage
❌ Introduce new issues
❌ Leave TODO comments
❌ Use incomplete migration downgrade (must fully reverse upgrade)

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again (return to Agent 2).

Start by carefully reviewing all CRITICAL and HIGH issues, then fix them one by one using TDD.
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests still passing (100%)
- Coverage still ≥85%
- Migration still works (upgrade + downgrade)
- docs/db_datamodel.md complete
- Ready for re-review

### Next Step After Fixing
**Return to Agent 2** (Code Reviewer) to re-review the code with fixes applied.

---

## Workflow Summary

```
┌──────────────────────────────────┐
│ 1. Launch Developer Agent        │
│    (Implement DB schema + svc)   │
└────────────┬─────────────────────┘
             │
             ▼
┌──────────────────────────────────┐
│ Code Implemented:                │
│ - playback_history table         │
│ - playback_progress table        │
│ - Models + Services              │
│ - 40+ tests, 85%+ coverage       │
│ - Migration (upgrade+downgrade)  │
│ - docs/db_datamodel.md updated   │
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
  F031-Part2               (Re-review)
  (Backend API)
```

---

## Checklist for F031-Part1 Implementation

Use this checklist to track progress:

- [ ] Step 1: Design document created (`docs/design/F031-Part1-Database-Services.md`)
- [ ] Step 2: Implementation prompt created (`docs/prompts/F031-Part1-implementation-prompt.md`)
- [ ] Step 3: Review prompt created (`docs/prompts/F031-Part1-review-prompt.md`)
- [ ] Step 4: Agent launch prompts created (`docs/prompts/F031-Part1-agent-launch.md` - this file)
- [ ] Step 5: Launched Developer Agent
- [ ] Step 6: Implementation completed
- [ ] Step 7: Files created:
  - [ ] backend/app/models/playback_history.py
  - [ ] backend/app/models/playback_progress.py
  - [ ] backend/app/services/playback_history_service.py
  - [ ] backend/app/services/playback_progress_service.py
  - [ ] backend/alembic/versions/2025_11_09_*_f031_part1_*.py
  - [ ] backend/tests/unit/services/test_playback_history_service.py
  - [ ] backend/tests/unit/services/test_playback_progress_service.py
  - [ ] backend/tests/integration/test_playback_tracking_integration.py
  - [ ] docs/db_datamodel.md (UPDATED)
  - [ ] docs/reports/F031-Part1-implementation-report.md
- [ ] Step 8: Launched Code Reviewer Agent
- [ ] Step 9: Code review report generated (`docs/reports/F031-Part1-code-review-report.md`)
- [ ] Step 10a: If PASSED - Ready to proceed to F031-Part2 ✅
- [ ] Step 10b: If FAILED - Launched Fixer Agent
- [ ] Step 11: Issues fixed, re-review completed
- [ ] Step 12: Final PASS, ready to proceed to F031-Part2 ✅

---

## Notes

**Important Reminders**:
1. Always read design document COMPLETELY before starting
2. Follow TDD strictly (tests before code)
3. Check all critical verification points:
   - Migration upgrade creates both tables + 9 indexes + trigger
   - Migration downgrade drops trigger + indexes + tables
   - docs/db_datamodel.md updated (table count + both tables documented)
   - 40+ tests, 85%+ coverage
4. Test migration thoroughly (upgrade + downgrade)
5. Fix all CRITICAL and HIGH issues before proceeding to Part 2

**Success Criteria for Part 1**:
✅ All tests passing (40+ tests, 100% pass rate)
✅ Coverage ≥ 85%
✅ Migration works (upgrade + downgrade)
✅ docs/db_datamodel.md updated
✅ No CRITICAL or HIGH review issues
✅ Code review report shows PASS

**After Part 1 PASSES**:
→ Proceed to F031-Part2: Backend API Endpoints
→ Part 2 will add REST API endpoints using the database schema from Part 1

---

**Document End**
