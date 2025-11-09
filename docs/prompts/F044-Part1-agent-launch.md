# Agent Launch Prompts: F044-Part1 - YouTube Integration: Database Schema & OAuth Foundation

**Feature ID**: F044-Part1
**Design Document**: `docs/design/F044-Part1-Database-OAuth.md`
**Created**: 2025-11-09

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing F044-Part1.

**Workflow**:
1. Launch **Developer Agent** → Implements YouTube OAuth + Database → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement YouTube OAuth foundation and database schema following TDD (Test-Driven Development).

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F044-Part1: YouTube Integration - Database Schema & OAuth Foundation.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F044-Part1-Database-OAuth.md
2. Implementation Prompt: docs/prompts/F044-Part1-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Implement the foundational database layer and YouTube OAuth 2.0 authentication system described in the design document following strict Test-Driven Development (TDD):
- Write tests FIRST (RED phase)
- Write minimal code to pass (GREEN phase)
- Refactor for quality (BLUE phase)

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Database migration: Create youtube_channels table + add YouTube columns to episodes
✅ Update docs/db_datamodel.md with new schema
✅ Create seed data: database/seed/F044_part1_youtube_config_seed.sql
✅ Update docs/api-design.md with 4 YouTube endpoints
✅ Implement YouTubeOAuthService with OAuth 2.0 flow
✅ Implement TokenEncryptionService with Fernet encryption
✅ Create 4 API endpoints: /youtube/connect, /youtube/callback, /youtube/channel GET + DELETE
✅ Achieve 85%+ test coverage (30+ unit tests, 15+ integration tests)
✅ All tests must pass (100% pass rate)
✅ Encrypt all tokens at rest (NEVER store plaintext)
✅ CSRF protection via OAuth state token
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit)

KEY DELIVERABLES:
1. Database Migration:
   - File: backend/alembic/versions/2025_11_09_HHMM_f044_part1_add_youtube_integration.py
   - Create youtube_channels table (9 columns, 2 indexes, UNIQUE constraint, CASCADE delete)
   - Add 3 columns to episodes table (youtube_video_id, youtube_url, youtube_uploaded_at)
   - Create partial index on episodes.youtube_video_id
   - Complete upgrade() AND downgrade() functions

2. Models:
   - backend/app/models/youtube_channel.py (YouTubeChannel SQLAlchemy model)

3. Schemas:
   - backend/app/schemas/youtube.py (Pydantic schemas for OAuth responses)

4. Services:
   - backend/app/services/youtube_oauth_service.py (OAuth flow: connect, callback, token exchange, refresh)
   - backend/app/services/token_encryption_service.py (Fernet encryption/decryption)

5. API Endpoints:
   - backend/app/api/v1/youtube.py (4 endpoints)
     * GET /api/v1/youtube/connect (generate OAuth URL)
     * GET /api/v1/youtube/callback (OAuth redirect handler)
     * GET /api/v1/youtube/channel (get connected channel)
     * DELETE /api/v1/youtube/channel (disconnect)

6. Seed Data:
   - database/seed/F044_part1_youtube_config_seed.sql
   - Insert 6 YouTube config values into podforger_config
   - Idempotent (ON CONFLICT DO UPDATE)

7. Tests (85%+ coverage):
   - backend/tests/unit/services/test_youtube_oauth_service.py (30+ tests)
   - backend/tests/unit/services/test_token_encryption_service.py (10+ tests)
   - backend/tests/unit/api/test_youtube_endpoints.py (20+ tests)
   - backend/tests/integration/test_youtube_oauth_flow.py (15+ tests)

8. Documentation Updates:
   - docs/db_datamodel.md (youtube_channels table + episodes columns)
   - docs/api-design.md (4 YouTube endpoints)
   - .env.example (YouTube environment variables)

SECURITY REQUIREMENTS:
🔒 Encrypt access_token and refresh_token with Fernet BEFORE storing in database
🔒 Never expose tokens in API responses (return channel info only)
🔒 Validate OAuth state token for CSRF protection
🔒 Load secrets from environment variables (YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, ENCRYPTION_KEY)
🔒 Never log tokens (access_token, refresh_token)

WORKFLOW:
1. Create feature branch: git checkout -b feature/F044-part1-youtube-oauth
2. Create migration: alembic revision -m "F044-Part1: Add YouTube integration"
3. Write model tests (RED) → Implement model (GREEN) → Refactor (BLUE)
4. Write service tests (RED) → Implement services (GREEN) → Refactor (BLUE)
5. Write API tests (RED) → Implement endpoints (GREEN) → Refactor (BLUE)
6. Verify coverage: pytest --cov=backend/app --cov-report=term-missing (must be ≥85%)
7. Run linting: ruff check backend/ && mypy backend/
8. Run security scan: bandit -r backend/app/
9. Test migration: alembic upgrade head && alembic downgrade -1 && alembic upgrade head
10. Create seed data + test idempotency
11. Update all documentation
12. Commit with descriptive message
13. Generate implementation report: docs/reports/F044-Part1-implementation-report.md

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Store tokens in plaintext
❌ Expose tokens in API responses
❌ Leave TODO comments
❌ Hardcode secrets (use environment variables)
❌ Commit broken code
❌ Skip migration downgrade() function

Start by reading the design document completely, then begin TDD implementation.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F044-Part1-implementation-report.md`
- All tests passing (100%)
- Coverage ≥ 85%
- OAuth flow works end-to-end
- Tokens encrypted at rest
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F044-Part1: YouTube Integration - Database Schema & OAuth Foundation.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F044-Part1-Database-OAuth.md
2. Implementation Report: docs/reports/F044-Part1-implementation-report.md
3. Review Prompt: docs/prompts/F044-Part1-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented code against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):
1. Database Changes Verification ⚠️ CRITICAL
   - Run: alembic upgrade head && alembic downgrade -1 && alembic upgrade head
   - Verify youtube_channels table created (9 columns, 2 indexes, UNIQUE constraint)
   - Verify episodes table modified (3 new YouTube columns, 1 partial index)
   - Verify docs/db_datamodel.md updated (table count +1, youtube_channels documented)
   - Verify seed data exists and is idempotent: database/seed/F044_part1_youtube_config_seed.sql

2. API Endpoint Alignment ⚠️ CRITICAL
   - Extract all backend endpoints: rg "@router\.(get|delete)" backend/app/api/v1/youtube.py
   - Verify 4 endpoints exist: /youtube/connect, /youtube/callback, /youtube/channel (GET + DELETE)
   - Verify docs/api-design.md updated with all endpoints
   - Verify request/response schemas match design doc

3. TDD Compliance ⚠️ CRITICAL
   - Run tests: pytest -v (must show 100% pass rate)
   - Check coverage: pytest --cov=backend/app --cov-report=term-missing (must be ≥85%)
   - Verify test count: 30+ unit tests, 15+ integration tests
   - Verify tests cover: OAuth flow, token encryption, CSRF protection, error cases

4. Security Review ⚠️ HIGH
   - Run bandit: bandit -r backend/app/ -ll
   - Verify tokens encrypted: rg "encrypt_token" backend/app/services/youtube_oauth_service.py
   - Verify no token exposure: rg "access_token|refresh_token" backend/app/api/v1/youtube.py
   - Verify CSRF protection: rg "validate.*state|verify.*state" backend/app/api/v1/youtube.py
   - Verify no hardcoded secrets: rg "(client_id|client_secret|encryption_key).*=.*['\"]" backend/

5. Code Quality Review 📊 MEDIUM
   - Run linting: ruff check backend/ && mypy backend/
   - Check code structure (separation of concerns, small functions)
   - Verify docstrings present (Google style)

6. Performance Review 📊 MEDIUM
   - Check for indexes on youtube_channels (user_id, channel_id)
   - Verify no N+1 queries

SEVERITY LEVELS:
🔴 CRITICAL: Missing migration, tokens in plaintext, API mismatch, no tests → MUST FIX
🟠 HIGH: Missing docs, seed data, CSRF protection, token exposure → SHOULD FIX
🟡 MEDIUM: Code style, missing docstrings → CAN DEFER
⚪ LOW: Suggestions only → NICE TO HAVE

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLES:
Generate code review report at: docs/reports/F044-Part1-code-review-report.md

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
- File created: `docs/reports/F044-Part1-code-review-report.md`
- Decision: PASS or FAIL
- If PASS: Part 1 ready for merge, proceed to Part 2
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F044-Part1: YouTube Integration - Database Schema & OAuth Foundation.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F044-Part1-Database-OAuth.md
2. Implementation Report: docs/reports/F044-Part1-implementation-report.md
3. Code Review Report: docs/reports/F044-Part1-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for F044-Part1 has FAILED. The code review report contains a list of CRITICAL and HIGH severity issues that MUST be fixed before the code can be merged.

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
   - Check coverage: pytest --cov=backend/app --cov-report=term-missing (must be ≥85%)
   - Run linting: ruff check backend/ && mypy backend/
   - Run security scan: bandit -r backend/app/
   - Test migration: alembic upgrade head && alembic downgrade -1 && alembic upgrade head
   - Verify all checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

COMMON CRITICAL ISSUES (examples):
- 🔴 Missing Alembic migration downgrade() function
- 🔴 Tokens stored in plaintext (not encrypted)
- 🔴 Tokens exposed in API responses
- 🔴 Missing docs/db_datamodel.md update
- 🔴 Test coverage < 85%
- 🔴 CSRF protection missing (no state validation)

COMMON HIGH ISSUES (examples):
- 🟠 Seed data not idempotent
- 🟠 docs/api-design.md not updated
- 🟠 Hardcoded secrets (client_id, client_secret)
- 🟠 Missing unit tests for error cases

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
- Migration still works (upgrade + downgrade)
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
│ YouTube OAuth Implemented│
│ Database Schema Created  │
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
  READY FOR PART 2   Return to Step 2
  (Video Upload)     (Re-review)
```

---

## Checklist for Feature Implementation

Use this checklist to track progress:

- [ ] Step 1: Design document created (`docs/design/F044-Part1-Database-OAuth.md`) ✅
- [ ] Step 2: Implementation prompt created (`docs/prompts/F044-Part1-implementation-prompt.md`) ✅
- [ ] Step 3: Review prompt created (`docs/prompts/F044-Part1-review-prompt.md`) ✅
- [ ] Step 4: Agent launch prompts created (`docs/prompts/F044-Part1-agent-launch.md` - this file) ✅
- [ ] Step 5: Launched Developer Agent
- [ ] Step 6: Implementation completed
- [ ] Step 7: Implementation report generated (`docs/reports/F044-Part1-implementation-report.md`)
- [ ] Step 8: Launched Code Reviewer Agent
- [ ] Step 9: Code review report generated (`docs/reports/F044-Part1-code-review-report.md`)
- [ ] Step 10a: If PASSED - Ready for Part 2 ✅
- [ ] Step 10b: If FAILED - Launched Fixer Agent
- [ ] Step 11: Issues fixed, re-review completed
- [ ] Step 12: Final PASS, proceed to F044-Part2 ✅

---

## Notes

**Important Reminders**:
1. Always read design document COMPLETELY before starting
2. Follow TDD strictly (tests before code)
3. Check all critical verification points:
   - Database migration works (upgrade + downgrade)
   - Tokens encrypted at rest (Fernet)
   - CSRF protection (state token validation)
   - No token exposure in API responses
   - Seed data idempotent
4. Achieve 85%+ test coverage
5. Fix all CRITICAL and HIGH issues before merging

**Success Criteria**:
✅ All tests passing (100%)
✅ Coverage ≥ 85%
✅ No CRITICAL or HIGH review issues
✅ OAuth flow works end-to-end
✅ Tokens encrypted and never exposed
✅ Migration works bidirectionally
✅ All documentation updated
✅ Code review report shows PASS

---

**Document End**
