# Agent Launch Prompts: F036-Part1 - RSS Feed Database Schema & Metadata Service

**Feature ID**: F036-Part1
**Design Document**: `docs/design/F036-Part1-Database-RSS-Metadata.md`
**Created**: 2025-11-09

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing feature F036-Part1.

**Workflow**:
1. Launch **Developer Agent** → Implements feature → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement the RSS Feed Database Schema & Metadata Service following TDD (Test-Driven Development) and PodForger coding guidelines.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F036-Part1.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F036-Part1-Database-RSS-Metadata.md
2. Implementation Prompt: docs/prompts/F036-Part1-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Database Schema Reference: docs/db_datamodel.md

YOUR MISSION:
Implement the RSS Feed Database Schema & Metadata Service described in the design document following strict Test-Driven Development (TDD):
- Write tests FIRST (RED phase)
- Write minimal code to pass (GREEN phase)
- Refactor for quality (BLUE phase)

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Create Alembic migration for podcast_rss_config table
✅ Update docs/db_datamodel.md (increment table count + document new table)
✅ Create PodcastRSSConfig SQLAlchemy model with all iTunes fields
✅ Create Pydantic schemas (RSSConfigCreate, Update, Response)
✅ Create RSSMetadataService with CRUD operations
✅ Achieve 85%+ test coverage (50+ tests total)
✅ All tests must pass (100% pass rate)
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit)

WORKFLOW:
1. Create feature branch: git checkout -b feature/F036-part1-database-rss-metadata
2. Write model tests (RED phase) - tests should FAIL initially
3. Create Alembic migration for podcast_rss_config table
4. Write SQLAlchemy model (GREEN phase) - tests now PASS
5. Write schema tests (RED phase) - tests should FAIL
6. Create Pydantic schemas (GREEN phase) - tests now PASS
7. Write service tests (RED phase) - tests should FAIL
8. Create RSSMetadataService (GREEN phase) - tests now PASS
9. Write integration tests
10. Refactor (BLUE phase) - tests still PASS
11. Verify coverage: pytest --cov=backend --cov-report=term-missing (must be ≥85%)
12. Run linting: ruff check backend/ && mypy backend/
13. Run security scan: bandit -r backend/app/
14. Update docs/db_datamodel.md (add podcast_rss_config table, increment count)
15. Test migration: alembic upgrade head && alembic downgrade -1
16. Commit changes with descriptive message
17. Generate implementation report: docs/reports/F036-Part1-implementation-report.md

DELIVERABLES:
- Working code with 85%+ test coverage (50+ tests)
- All tests passing (100% pass rate)
- Alembic migration (upgrade + downgrade working)
- Updated docs/db_datamodel.md
- Implementation report

DATABASE SCHEMA (podcast_rss_config table):
- id (SERIAL PRIMARY KEY)
- podcast_id (INTEGER NOT NULL UNIQUE, FK → podcasts.id)
- iTunes fields: category, subcategory, explicit, author, owner_name, owner_email, type, copyright, subtitle, summary, keywords
- RSS fields: language_code, managing_editor, web_master
- Timestamps: created_at, updated_at
- Indexes: podcast_id, itunes_explicit, itunes_category
- Constraints: CHECK (itunes_explicit IN ('yes', 'no', 'clean'))
- Constraints: CHECK (itunes_type IN ('episodic', 'serial'))

TEST FILES TO CREATE (50+ tests total):
1. backend/tests/unit/models/test_podcast_rss_config.py (15+ tests)
   - Model creation, validation, constraints, FK, cascade delete
2. backend/tests/unit/schemas/test_podcast_rss_schemas.py (10+ tests)
   - Schema validation, email format, enum values
3. backend/tests/unit/services/test_rss_metadata_service.py (20+ tests)
   - CRUD operations, error handling, filters
4. backend/tests/integration/test_podcast_rss_config_integration.py (5+ tests)
   - Database integration, cascade behavior

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Hardcode values that should be config
❌ Commit broken code
❌ Skip migration downgrade() function
❌ Forget to update docs/db_datamodel.md

Start by reading the design document completely, then begin TDD implementation.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F036-Part1-implementation-report.md`
- All tests passing (50+ tests, 85%+ coverage)
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F036-Part1.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F036-Part1-Database-RSS-Metadata.md
2. Implementation Report: docs/reports/F036-Part1-implementation-report.md
3. Review Prompt: docs/prompts/F036-Part1-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Database Schema Reference: docs/db_datamodel.md

YOUR MISSION:
Review the implemented code against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):
1. Database Changes Verification ⚠️ CRITICAL
   - Check Alembic migration exists: 2025_11_09_HHMM_f036_part1_add_podcast_rss_config.py
   - Verify migration upgrade/downgrade work: alembic upgrade head && alembic downgrade -1
   - Verify docs/db_datamodel.md updated (table count incremented, new table documented)
   - Verify test database updated (tests run successfully)
   - Verify table has all 17 fields, 3 indexes, 2 CHECK constraints, 1 FK

2. API Endpoint Alignment ⚠️ CRITICAL
   - N/A for Part 1 (no API endpoints in this phase)

3. TDD Compliance ⚠️ CRITICAL
   - Run tests: pytest -v (must show 100% pass rate)
   - Check coverage: pytest --cov=backend/app/models/podcast_rss_config --cov=backend/app/schemas/podcast_rss --cov=backend/app/services/rss_metadata_service --cov-report=term-missing (must be ≥85%)
   - Verify 50+ tests exist (15 model + 10 schema + 20 service + 5 integration)
   - Verify tests cover happy path + error cases + edge cases
   - Verify tests cover DB constraints (FK, unique, CHECK)

4. Security Review ⚠️ HIGH
   - Run bandit: bandit -r backend/app/models/podcast_rss_config.py backend/app/schemas/podcast_rss.py backend/app/services/rss_metadata_service.py -ll
   - Check for SQL injection (no string interpolation in queries)
   - Verify input validation (EmailStr, Literal types, max_length, regex)
   - Verify no hardcoded secrets

5. Code Quality Review 📊 MEDIUM
   - Run linting: ruff check backend/ && mypy backend/
   - Check code structure (separation of Model/Schema/Service)
   - Verify docstrings present (Google style)

6. Performance Review 📊 MEDIUM
   - Check for N+1 queries (should use indexed columns)
   - Verify indexes defined (podcast_id, itunes_explicit, itunes_category)
   - Verify pagination on list queries (limit/offset)

SEVERITY LEVELS:
🔴 CRITICAL: Security, data loss, missing migrations, broken tests → MUST FIX
🟠 HIGH: Missing docs, poor test coverage, performance issues → SHOULD FIX
🟡 MEDIUM: Code style, minor improvements → CAN DEFER
⚪ LOW: Suggestions only → NICE TO HAVE

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLES:
Generate code review report at: docs/reports/F036-Part1-code-review-report.md

The report must include:
- Review summary (all 6 stages)
- Issues found (categorized by severity: CRITICAL, HIGH, MEDIUM, LOW)
- PASS/FAIL decision with justification
- Verification commands used
- Test coverage percentage (must be ≥85%)
- Database schema verification (table structure, indexes, constraints)
- Next steps (merge if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review.
```

### Expected Output
- File created: `docs/reports/F036-Part1-code-review-report.md`
- Decision: PASS or FAIL
- If PASS: Code ready for merge
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F036-Part1.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F036-Part1-Database-RSS-Metadata.md
2. Implementation Report: docs/reports/F036-Part1-implementation-report.md
3. Code Review Report: docs/reports/F036-Part1-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for feature F036-Part1 has FAILED. The code review report contains a list of CRITICAL and HIGH severity issues that MUST be fixed before the code can be merged.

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
   - Check coverage: pytest --cov=backend/app/models/podcast_rss_config --cov=backend/app/schemas/podcast_rss --cov=backend/app/services/rss_metadata_service --cov-report=term-missing (must be ≥85%)
   - Run linting: ruff check backend/ && mypy backend/
   - Run security scan: bandit -r backend/app/
   - Test migration: alembic upgrade head && alembic downgrade -1
   - Verify all checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

COMMON CRITICAL FIXES:
- Missing Alembic migration → Create migration file
- Migration downgrade() empty → Implement full rollback
- docs/db_datamodel.md not updated → Add table documentation + increment count
- Test coverage < 85% → Add missing tests
- SQL injection vulnerability → Use SQLAlchemy ORM, no string interpolation
- Missing input validation → Add Pydantic validators

COMMON HIGH FIXES:
- Missing indexes → Add to migration
- Missing CHECK constraints → Add to migration
- Foreign key not ON DELETE CASCADE → Fix in migration
- Missing error handling tests → Add test cases
- No email validation → Use EmailStr type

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
│ - Migration created      │
│ - Models/Schemas/Service │
│ - 50+ tests (85%+ cov)   │
│ - docs updated           │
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
                     (Re-review)
```

---

## Checklist for Feature Implementation

Use this checklist to track progress:

- [ ] Step 1: Design document created (`docs/design/F036-Part1-Database-RSS-Metadata.md`)
- [ ] Step 2: Implementation prompt created (`docs/prompts/F036-Part1-implementation-prompt.md`)
- [ ] Step 3: Review prompt created (`docs/prompts/F036-Part1-review-prompt.md`)
- [ ] Step 4: Agent launch prompts created (`docs/prompts/F036-Part1-agent-launch.md` - this file)
- [ ] Step 5: Launched Developer Agent
- [ ] Step 6: Implementation completed
- [ ] Step 7: Implementation report generated (`docs/reports/F036-Part1-implementation-report.md`)
- [ ] Step 8: Launched Code Reviewer Agent
- [ ] Step 9: Code review report generated (`docs/reports/F036-Part1-code-review-report.md`)
- [ ] Step 10a: If PASSED - Ready for merge ✅
- [ ] Step 10b: If FAILED - Launched Fixer Agent
- [ ] Step 11: Issues fixed, re-review completed
- [ ] Step 12: Final PASS, ready for merge ✅
- [ ] Step 13: Proceed to Part 2 (F036-Part2: RSS Generation API)

---

## Notes

**Important Reminders**:
1. Always read design document COMPLETELY before starting
2. Follow TDD strictly (tests before code)
3. Check all critical verification points:
   - Database migration (upgrade + downgrade working)
   - docs/db_datamodel.md updated (table count + new table)
   - 50+ tests with 85%+ coverage
   - All indexes, constraints, foreign keys created
4. Achieve 85%+ test coverage
5. Fix all CRITICAL and HIGH issues before merging

**Success Criteria**:
✅ All tests passing (50+ tests, 100% pass rate)
✅ Coverage ≥ 85%
✅ No CRITICAL or HIGH review issues
✅ Migration works (upgrade + downgrade)
✅ docs/db_datamodel.md updated
✅ Code review report shows PASS

**Part 1 Deliverables**:
- `backend/app/models/podcast_rss_config.py`
- `backend/app/schemas/podcast_rss.py`
- `backend/app/services/rss_metadata_service.py`
- `backend/alembic/versions/2025_11_09_*_f036_part1_add_podcast_rss_config.py`
- 50+ tests (4 test files)
- Updated `docs/db_datamodel.md`

**Next Phase**: F036-Part2 (RSS Generation API)

---

**Document End**
