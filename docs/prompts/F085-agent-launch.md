# Agent Launch Prompts: F085 - Multiple TTS Provider Support

**Feature ID**: F085
**Design Document**: `docs/design/DD-F085-Multiple-TTS-Support.md`
**Created**: 2025-12-07
**Workflow**: Workflow A - Full Pipeline (9 phases)

---

## Overview

This document contains the launch prompts for implementing F085: Multiple TTS Provider Support.

**Feature Summary**: Enable PodForger to run multiple TTS provider containers (VibeVoice, Chatterbox) simultaneously, with each worker only processing jobs for its configured provider.

**Scope**:
- Database migration (add `tts_provider` to `tts_jobs`)
- TTS worker update (filter by provider)
- No new API endpoints
- No frontend changes

---

## Agent Workflow

```
┌──────────────────────────┐
│ 1. Developer Agent       │
│    (Backend + TTS)       │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Code Implemented         │
│ Report Generated         │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ 2. Code Reviewer Agent   │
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
    │     │ 3. Fixer Agent           │
    │     └─────────┬────────────────┘
    │               │
    │               └──────────┐
    │                          │
    ▼                          ▼
  MERGE              Return to Step 2
```

---

## Agent 1: Developer Agent

### Purpose

Implement F085 following TDD (Test-Driven Development) and PodForger coding guidelines.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F085: Multiple TTS Provider Support.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F085-Multiple-TTS-Support.md
2. Implementation Prompt: docs/prompts/F085-backend-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

FEATURE SUMMARY:
Enable multiple TTS provider containers to run simultaneously. Each worker filters jobs by its TTS_PROVIDER environment variable. New podcasts use the default provider from podforger_config.

IMPLEMENTATION SCOPE:
1. Database Migration:
   - Add tts_provider column to tts_jobs (VARCHAR(50), NOT NULL, DEFAULT 'vibevoice')
   - Add CHECK constraint for valid providers
   - Add composite index for worker polling
   - Update podcasts CHECK constraint to include 'chatterbox'

2. Backend Changes:
   - Update TTSJob model with tts_provider field
   - Update audio_generation_service to copy provider from podcast to job
   - Update podcast_service to read default provider from config

3. TTS Service Changes:
   - Add TTS_PROVIDER setting to config
   - Update poll query to filter by provider
   - Update segment_processor to pass provider to query

4. Seed Data:
   - Create database/seed/016_tts_default_provider.sql

5. Documentation:
   - Update docs/db_datamodel.md

TDD WORKFLOW (MANDATORY):
1. 🔴 RED: Write failing tests first
2. 🟢 GREEN: Write minimal code to pass
3. 🔵 REFACTOR: Improve code quality

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Create Alembic migration with upgrade AND downgrade functions
✅ Update docs/db_datamodel.md with new column, constraint, index
✅ Create idempotent seed file
✅ Achieve 85%+ test coverage
✅ All tests must pass
✅ No linting errors (ruff, mypy)

DELIVERABLES:
- Migration: backend/alembic/versions/2025_12_07_1500_f085_multiple_tts_support.py
- Model: backend/app/models/tts_job.py (updated)
- Services: audio_generation_service.py, podcast_service.py (updated)
- TTS: settings.py, queries.py, segment_processor.py (updated)
- Tests: 4 test files (unit models, unit services, integration, TTS service)
- Seed: database/seed/016_tts_default_provider.sql
- Docs: docs/db_datamodel.md (updated)
- Report: docs/reports/F085-backend-implementation-report.md

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Create new API endpoints (not in scope)
❌ Skip migration downgrade function
❌ Forget to update docs/db_datamodel.md

Start by reading the design document completely, then begin TDD implementation.
```

### Expected Output

- [ ] Working code with 85%+ test coverage
- [ ] All tests passing
- [ ] Database migration (upgrade + downgrade)
- [ ] Seed data file
- [ ] Updated documentation
- [ ] Implementation report: `docs/reports/F085-backend-implementation-report.md`

---

## Agent 2: Code Reviewer Agent

### Purpose

Review the implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F085: Multiple TTS Provider Support.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F085-Multiple-TTS-Support.md
2. Implementation Report: docs/reports/F085-backend-implementation-report.md
3. Review Prompt: docs/prompts/F085-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

FEATURE SUMMARY:
F085 adds tts_provider column to tts_jobs table, enabling multiple TTS worker containers to process jobs for their specific provider only.

REVIEW STAGES (follow in order):

1. Database Changes Verification ⚠️ CRITICAL
   - Migration file exists with upgrade AND downgrade
   - tts_provider column added to tts_jobs
   - CHECK constraint ck_tts_jobs_provider exists
   - Composite index idx_tts_jobs_provider_status_submitted exists
   - podcasts CHECK constraint updated to include 'chatterbox'
   - docs/db_datamodel.md updated with F085 changes
   - Seed file 016_tts_default_provider.sql is idempotent

2. API Alignment ⚠️ N/A
   - No new API endpoints (confirm no endpoints added)

3. TDD Compliance ⚠️ CRITICAL
   - All 4 test files exist
   - All tests pass (100% pass rate)
   - Coverage >= 85%

4. Security Review ⚠️ HIGH
   - CHECK constraint validates providers
   - TTS_PROVIDER env var validated
   - No SQL injection (parameterized queries)

5. Code Quality Review 📊 MEDIUM
   - Linting passes (ruff, mypy)
   - Type hints on new functions
   - Docstrings present

6. Performance Review 📊 MEDIUM
   - Index exists and is used by query
   - Query plan shows Index Scan

VERIFICATION COMMANDS:
```bash
# Migration
alembic upgrade head
alembic downgrade -1

# Tests
pytest -k "f085 or multi_provider" -v
pytest --cov=backend --cov-report=term-missing

# Linting
ruff check backend/
mypy backend/

# Index
psql -c "EXPLAIN ANALYZE SELECT * FROM tts_jobs WHERE tts_provider='vibevoice' AND status='pending' ORDER BY submitted_at LIMIT 1;"
```

SEVERITY LEVELS:
🔴 CRITICAL: Must fix before merge
🟠 HIGH: Should fix before merge
🟡 MEDIUM: Can defer
⚪ LOW: Nice to have

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLE:
Generate code review report at: docs/reports/F085-code-review-report.md

Start by reading the design document and implementation report, then proceed with systematic review.
```

### Expected Output

- [ ] Code review report: `docs/reports/F085-code-review-report.md`
- [ ] Decision: PASS or FAIL
- [ ] If PASS: Code ready for merge
- [ ] If FAIL: Launch Fixer Agent

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose

Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch

**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F085: Multiple TTS Provider Support.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F085-Multiple-TTS-Support.md
2. Implementation Report: docs/reports/F085-backend-implementation-report.md
3. Code Review Report: docs/reports/F085-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for F085 has FAILED. The code review report contains CRITICAL and/or HIGH severity issues that must be fixed before merge.

YOUR MISSION:
Fix all CRITICAL and HIGH issues while maintaining test coverage and code quality.

WORKFLOW:
1. Read the code review report completely
2. Identify all CRITICAL issues (🔴)
3. Identify all HIGH issues (🟠)
4. For each issue:
   a. Understand what's wrong
   b. Fix the issue following TDD
   c. Verify the fix works
   d. Document what you changed

5. After all fixes:
   - Run all tests: pytest -k "f085 or multi_provider" -v
   - Check coverage: pytest --cov=backend --cov-report=term-missing
   - Run linting: ruff check backend/ && mypy backend/
   - Verify migration works: alembic upgrade head && alembic downgrade -1

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

COMMON F085 ISSUES TO CHECK:
- Migration downgrade() function incomplete
- docs/db_datamodel.md not updated
- Seed file not idempotent
- Test coverage below 85%
- Missing type hints
- Provider validation missing

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests
❌ Reduce test coverage
❌ Introduce new issues
❌ Leave TODO comments

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again.

Start by reading the code review report, identify all issues, then fix them systematically.
```

### Expected Output

- [ ] All CRITICAL issues fixed
- [ ] All HIGH issues fixed
- [ ] Tests still passing (100%)
- [ ] Coverage still >= 85%
- [ ] Ready for re-review

### Next Step After Fixing

**Return to Agent 2** (Code Reviewer) to re-review with fixes applied.

---

## Implementation Checklist

Track progress with this checklist:

### Pre-Implementation
- [ ] Design document reviewed: `docs/design/DD-F085-Multiple-TTS-Support.md`
- [ ] Implementation prompt reviewed: `docs/prompts/F085-backend-implementation-prompt.md`
- [ ] Review prompt created: `docs/prompts/F085-review-prompt.md`
- [ ] Agent launch prompts created: `docs/prompts/F085-agent-launch.md` (this file)

### Implementation Phase
- [ ] Launched Developer Agent
- [ ] Migration created and tested
- [ ] Model updated with tts_provider
- [ ] Services updated
- [ ] TTS service updated
- [ ] Tests written and passing
- [ ] Seed data created
- [ ] docs/db_datamodel.md updated
- [ ] Implementation report generated

### Review Phase
- [ ] Launched Code Reviewer Agent
- [ ] Code review report generated
- [ ] If FAILED: Launched Fixer Agent
- [ ] If FAILED: Issues fixed and re-reviewed
- [ ] Final PASS received

### Merge Phase
- [ ] PR created with F085 summary
- [ ] Human approval received
- [ ] Merged to main

---

## Files Created/Modified Summary

### New Files
| File | Purpose |
|------|---------|
| `backend/alembic/versions/2025_12_07_1500_f085_*.py` | Database migration |
| `database/seed/016_tts_default_provider.sql` | Seed data |
| `backend/tests/unit/models/test_tts_job_f085.py` | Model tests |
| `backend/tests/unit/services/test_audio_generation_service_f085.py` | Service tests |
| `backend/tests/integration/services/test_tts_multi_provider.py` | Integration tests |
| `tts_service/tests/unit/test_segment_processor_f085.py` | TTS tests |
| `docs/reports/F085-backend-implementation-report.md` | Implementation report |
| `docs/reports/F085-code-review-report.md` | Review report |

### Modified Files
| File | Changes |
|------|---------|
| `backend/app/models/tts_job.py` | Add tts_provider column |
| `backend/app/services/audio_generation_service.py` | Copy provider to job |
| `backend/app/services/podcast_service.py` | Read default from config |
| `tts_service/config/settings.py` | Add TTS_PROVIDER setting |
| `tts_service/db/queries.py` | Update poll query |
| `tts_service/worker/segment_processor.py` | Pass provider to query |
| `docs/db_datamodel.md` | Document new column/constraint |

---

## Success Criteria

**Feature is complete when**:

- [ ] All tests pass (100% pass rate)
- [ ] Test coverage >= 85%
- [ ] Migration works (upgrade + downgrade)
- [ ] Seed data is idempotent
- [ ] Documentation updated
- [ ] Code review PASSED
- [ ] PR approved and merged

---

**Document End**
