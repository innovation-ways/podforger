# Agent Launch Prompts: F034-Part1 - Database Schema & Backend Search Service

**Feature ID**: F034-Part1
**Design Document**: `docs/design/F034-Part1-Database-Search-Service.md`
**Created**: 2025-11-09

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing F034-Part1: Database Schema & Backend Search Service.

**Workflow**:
1. Launch **Developer Agent** → Implements feature → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement PostgreSQL full-text search infrastructure and SearchService following TDD.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing F034-Part1: Database Schema & Backend Search Service.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F034-Part1-Database-Search-Service.md
2. Implementation Prompt: docs/prompts/F034-Part1-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Database Schema: docs/db_datamodel.md

YOUR MISSION:
Implement full-text search infrastructure in PostgreSQL and SearchService following strict Test-Driven Development (TDD):
- Create Alembic migration (add search_vector columns, GIN indexes, triggers)
- Write tests FIRST (RED phase) - 30+ unit tests, 10+ integration tests
- Write minimal code to pass (GREEN phase)
- Refactor for quality (BLUE phase)

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Create Alembic migration: add search_vector columns to podcasts, episodes, topics
✅ Create GIN indexes for fast full-text search
✅ Create trigger functions to auto-update search vectors
✅ Implement SearchService with methods:
   - search_podcasts(query, user, limit, offset)
   - search_episodes(query, podcast_id, limit, offset)
   - search_topics(query, limit, offset)
   - search_all(query, user, limit, offset)
   - _parse_query(query) - sanitize and convert to tsquery format
✅ Update docs/db_datamodel.md with full-text search documentation
✅ Achieve 85%+ test coverage (40+ tests total)
✅ All tests must pass (100% pass rate)
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit)
✅ SQL injection prevention (sanitize queries, parameterized statements)
✅ Privacy filtering (public/private podcasts)

DELIVERABLES:
1. Migration file: backend/alembic/versions/*_f034_part1_add_full_text_search.py
2. SearchService: backend/app/services/search_service.py
3. Search schemas: backend/app/schemas/search.py
4. Unit tests: backend/tests/unit/services/test_search_service.py (30+ tests)
5. Integration tests: backend/tests/integration/test_search_integration.py (10+ tests)
6. Updated docs: docs/db_datamodel.md
7. Implementation report: docs/reports/F034-Part1-implementation-report.md

WORKFLOW:
1. Create feature branch: git checkout -b feature/F034-part1-database-search-service
2. Create Alembic migration (upgrade + downgrade functions)
3. Test migration: alembic upgrade head && alembic downgrade -1 && alembic upgrade head
4. Write tests (RED phase) - tests should FAIL initially
5. Write SearchService implementation (GREEN phase) - tests now PASS
6. Refactor (BLUE phase) - tests still PASS
7. Verify coverage: pytest --cov=app.services.search_service --cov-report=term-missing (must be ≥85%)
8. Run linting: ruff check backend/ && mypy backend/
9. Run security scan: bandit -r backend/app/services/
10. Update docs/db_datamodel.md
11. Commit with descriptive message
12. Generate implementation report

VERIFICATION CHECKLIST:
□ Migration runs successfully (alembic upgrade head)
□ Rollback works (alembic downgrade -1)
□ search_vector columns exist on podcasts, episodes, topics
□ GIN indexes exist (verify with: psql -c "\di" | grep search_vector)
□ Triggers exist and fire correctly
□ All 40+ tests pass (pytest -v)
□ Test coverage ≥ 85%
□ No linting errors
□ No security issues
□ docs/db_datamodel.md updated

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Use string interpolation in SQL queries
❌ Commit broken code
❌ Skip migration downgrade function
❌ Skip documentation updates

Start by reading the design document completely, then begin TDD implementation.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F034-Part1-implementation-report.md`
- All tests passing (40+ tests, 85%+ coverage)
- Migration tested (upgrade + downgrade)
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing F034-Part1: Database Schema & Backend Search Service.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F034-Part1-Database-Search-Service.md
2. Implementation Report: docs/reports/F034-Part1-implementation-report.md
3. Review Prompt: docs/prompts/F034-Part1-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented code against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):

1. Database Changes Verification ⚠️ CRITICAL
   - Run: ls -la backend/alembic/versions/ | grep f034_part1
   - Verify migration file exists with complete upgrade() and downgrade()
   - Run: alembic upgrade head (must succeed)
   - Verify columns: psql -d podforger -c "\d podcasts" | grep search_vector
   - Verify indexes: psql -d podforger -c "SELECT indexname FROM pg_indexes WHERE indexname LIKE '%search_vector%';"
   - Verify triggers: psql -d podforger -c "SELECT tgname FROM pg_trigger WHERE tgname LIKE '%search_vector%';"
   - Run: alembic downgrade -1 (must succeed, rollback test)
   - Verify docs/db_datamodel.md updated (git diff docs/db_datamodel.md)

2. TDD Compliance ⚠️ CRITICAL
   - Run: pytest tests/unit/services/test_search_service.py -v
   - Run: pytest tests/integration/test_search_integration.py -v
   - Verify: All tests pass (100% pass rate)
   - Verify: At least 30 unit tests + 10 integration tests
   - Run: pytest --cov=app.services.search_service --cov-report=term-missing
   - Verify: Coverage ≥ 85%

3. Security Review ⚠️ HIGH
   - Run: bandit -r backend/app/services/search_service.py -ll
   - Verify: No CRITICAL or HIGH severity issues
   - Check: No SQL injection (no f-strings in queries)
   - Check: Query sanitization in _parse_query method
   - Check: Limit/offset validation (1-1000, ≥0)
   - Check: Privacy filtering (public/private podcasts)

4. Code Quality Review 📊 MEDIUM
   - Run: ruff check backend/app/services/search_service.py
   - Run: mypy backend/app/services/search_service.py
   - Verify: No linting or type errors
   - Check: All public methods have docstrings
   - Check: No TODO comments

5. Performance Review 📊 MEDIUM
   - Check: GIN indexes used
   - Check: ts_rank_cd used for ranking
   - Check: Pagination implemented
   - Check: Only first 5000 chars of script_content indexed

6. Integration Testing 📊 MEDIUM
   - Manual test: Insert test podcast, verify search_vector populated
   - Manual test: Update podcast title, verify search_vector updated

SEVERITY LEVELS:
🔴 CRITICAL: Migration fails, tests fail, SQL injection → MUST FIX
🟠 HIGH: Missing docs, security issues, <85% coverage → SHOULD FIX
🟡 MEDIUM: Code style, missing docstrings → CAN DEFER
⚪ LOW: Suggestions only → NICE TO HAVE

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLES:
Generate code review report at: docs/reports/F034-Part1-code-review-report.md

The report must include:
- Review summary (all 6 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Verification commands used
- Test coverage percentage
- Migration test results
- Next steps (ready for Part 2 if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review.
```

### Expected Output
- File created: `docs/reports/F034-Part1-code-review-report.md`
- Decision: PASS or FAIL
- If PASS: Ready for F034-Part2
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for F034-Part1: Database Schema & Backend Search Service.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F034-Part1-Database-Search-Service.md
2. Implementation Report: docs/reports/F034-Part1-implementation-report.md
3. Code Review Report: docs/reports/F034-Part1-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for F034-Part1 has FAILED. The code review report contains a list of CRITICAL and HIGH severity issues that MUST be fixed before the code can proceed to Part 2.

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
   - Run all tests: pytest -v (must pass 100%)
   - Check coverage: pytest --cov=app.services.search_service --cov-report=term-missing (must be ≥85%)
   - Run linting: ruff check backend/ && mypy backend/
   - Run security scan: bandit -r backend/app/services/
   - Test migration: alembic upgrade head && alembic downgrade -1 && alembic upgrade head
   - Verify all checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

COMMON CRITICAL ISSUES (check for these):
□ Migration upgrade() fails → Fix SQL syntax, missing columns, etc.
□ Migration downgrade() empty → Implement complete rollback
□ Tests failing → Fix SearchService implementation
□ Test coverage < 85% → Add more tests for uncovered lines
□ SQL injection vulnerability → Add query sanitization
□ docs/db_datamodel.md not updated → Add full-text search documentation

COMMON HIGH ISSUES (check for these):
□ Missing input validation → Add limit/offset validation
□ No privacy filtering → Add is_public filter for unauthenticated users
□ Security scan issues → Fix bandit warnings
□ Missing docstrings → Add Google-style docstrings to all public methods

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
- Migration still working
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
│ Implementation Complete  │
│ - Migration created      │
│ - SearchService built    │
│ - 40+ tests passing      │
│ - 85%+ coverage          │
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
READY FOR           Return to Step 2
F034-PART2          (Re-review)
```

---

## Checklist for F034-Part1 Implementation

Use this checklist to track progress:

- [ ] Step 1: Design document created (`docs/design/F034-Part1-Database-Search-Service.md`) ✅
- [ ] Step 2: Implementation prompt created (`docs/prompts/F034-Part1-implementation-prompt.md`) ✅
- [ ] Step 3: Review prompt created (`docs/prompts/F034-Part1-review-prompt.md`) ✅
- [ ] Step 4: Agent launch prompts created (`docs/prompts/F034-Part1-agent-launch.md` - this file) ✅
- [ ] Step 5: Launched Developer Agent
- [ ] Step 6: Implementation completed
- [ ] Step 7: Implementation report generated (`docs/reports/F034-Part1-implementation-report.md`)
- [ ] Step 8: Launched Code Reviewer Agent
- [ ] Step 9: Code review report generated (`docs/reports/F034-Part1-code-review-report.md`)
- [ ] Step 10a: If PASSED - Ready for F034-Part2 ✅
- [ ] Step 10b: If FAILED - Launched Fixer Agent
- [ ] Step 11: Issues fixed, re-review completed
- [ ] Step 12: Final PASS, proceed to F034-Part2 ✅

---

## Notes

**Important Reminders**:
1. Always read design document COMPLETELY before starting
2. Follow TDD strictly (tests before code)
3. Test migration both ways (upgrade AND downgrade)
4. Verify search vectors auto-populate via triggers
5. Check all critical verification points (migration, tests, coverage, security)
6. Achieve 85%+ test coverage
7. Fix all CRITICAL and HIGH issues before proceeding to Part 2

**Success Criteria**:
✅ All tests passing (40+ tests, 100% pass rate)
✅ Coverage ≥ 85%
✅ Migration works (upgrade + downgrade)
✅ Triggers fire correctly
✅ GIN indexes created
✅ No CRITICAL or HIGH review issues
✅ All documentation updated
✅ Code review report shows PASS

---

**Document End**
