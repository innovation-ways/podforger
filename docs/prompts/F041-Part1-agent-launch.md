# Agent Launch Prompts: F041-Part1 - Listening History & Subscriptions

**Feature ID**: F041-Part1
**Design Document**: `docs/design/F041-Part1-Listening-History.md`
**Created**: 2025-11-09

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing F041-Part1: Listening History & Subscriptions.

**Workflow**:
1. Launch **Developer Agent** → Implements feature → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement listening history tracking, subscription management, and user interactions foundation for podcast recommendations.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F041-Part1: Listening History & Subscriptions.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F041-Part1-Listening-History.md
2. Implementation Prompt: docs/prompts/F041-Part1-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Database Schema: docs/db_datamodel.md (currently 42 tables, you'll add 3 more)

YOUR MISSION:
Implement Part 1 of the Podcast Recommendations feature - the data foundation layer that tracks user listening behavior, subscriptions, and interactions.

WHAT YOU'RE BUILDING:
- 3 database tables (listening_events, user_subscriptions, user_podcast_interactions)
- 5 API endpoints (track event, get history, subscribe, unsubscribe, list subscriptions)
- 2 service classes (ListeningHistoryService, SubscriptionService)
- 35+ tests (unit + integration)
- Database migration with rollback support
- Frontend API client functions

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Create Alembic migration (2025_11_09_1400_f041_part1_listening_history.py)
  - Test upgrade: alembic upgrade head
  - Test downgrade: alembic downgrade -1
  - Migration must be idempotent
✅ Update docs/db_datamodel.md:
  - Change table count: 42 → 45 tables
  - Add "Listening & Subscriptions Tables" section
  - Document all 3 tables with fields, indexes, foreign keys
✅ Update docs/api-design.md:
  - Add "Listening History & Subscriptions" section
  - Document all 5 endpoints with request/response examples
✅ Achieve 85%+ test coverage (target: 90%+)
✅ All tests must pass (100% pass rate)
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit - no HIGH/CRITICAL)
✅ Users can only access own data (authorization checks)

TDD WORKFLOW (MANDATORY):
1. 🔴 RED: Write test FIRST (test should FAIL)
2. 🟢 GREEN: Write minimal code to PASS test
3. 🔵 REFACTOR: Improve code quality (tests still pass)

IMPLEMENTATION STEPS:
1. Create feature branch: git checkout -b feature/F041-part1-listening-history

2. Create database models (TDD):
   - Write model tests first
   - Create ListeningEvent model (backend/app/models/listening_event.py)
   - Create UserSubscription model (backend/app/models/user_subscription.py)
   - Create UserPodcastInteraction model (backend/app/models/user_podcast_interaction.py)

3. Create Alembic migration:
   - alembic revision -m "F041-Part1: Add listening history and subscriptions"
   - Edit migration file with upgrade/downgrade logic
   - Test: alembic upgrade head && alembic downgrade -1 && alembic upgrade head

4. Create Pydantic schemas (TDD):
   - Write schema tests first
   - Create schemas in backend/app/schemas/listening_history.py

5. Create service layer (TDD):
   - Write 20+ service tests FIRST
   - Implement ListeningHistoryService (backend/app/services/listening_history_service.py)
   - Implement SubscriptionService (backend/app/services/subscription_service.py)

6. Create API endpoints (TDD):
   - Write 15+ integration tests FIRST
   - Implement router (backend/app/api/v1/listening_history.py)
   - Register router in backend/app/api/v1/__init__.py

7. Create frontend API client:
   - TypeScript types (frontend/types/listening-history.ts)
   - API functions (frontend/lib/api/listening-history.ts)
   - 5 API client tests

8. Verify coverage: pytest --cov=backend --cov-report=term-missing (must be ≥85%)

9. Run quality checks:
   - ruff check backend/
   - mypy backend/
   - bandit -r backend/app/services/ backend/app/api/v1/listening_history.py

10. Update documentation:
    - docs/db_datamodel.md (3 new tables)
    - docs/api-design.md (5 new endpoints)
    - backend/tests/conftest.py (test fixtures)

11. Manual API testing (all 5 endpoints with curl)

12. Commit changes with descriptive message

13. Generate implementation report: docs/reports/F041-Part1-implementation-report.md

SECURITY REQUIREMENTS:
✅ All endpoints require authentication (JWT)
✅ Users can only access own data (user_id from JWT, not request)
✅ No SQL injection (use SQLAlchemy ORM)
✅ Input validation (Pydantic schemas)
✅ No hardcoded secrets

DELIVERABLES:
- Working code with 85%+ test coverage
- All 35+ tests passing
- Database migration (upgrade + downgrade tested)
- Updated docs/db_datamodel.md and docs/api-design.md
- Implementation report
- Manual API testing successful

DO NOT:
❌ Skip tests (TDD is MANDATORY)
❌ Write implementation before tests
❌ Leave TODO comments in code
❌ Commit broken code (tests must pass)
❌ Allow users to access other users' data
❌ Use user-provided user_id (always get from JWT)

Start by reading the design document completely, then begin TDD implementation.
```

### Expected Output
- Implementation complete with 35+ tests passing
- File created: `docs/reports/F041-Part1-implementation-report.md`
- Coverage ≥ 85% (target 90%+)
- Database migration tested (upgrade + downgrade)
- Documentation updated
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document, verify all critical checkpoints, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F041-Part1: Listening History & Subscriptions.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F041-Part1-Listening-History.md
2. Implementation Report: docs/reports/F041-Part1-implementation-report.md
3. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
4. PodForger Guidelines: CLAUDE.md

YOUR MISSION:
Review the implemented code against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):

1. DATABASE CHANGES VERIFICATION ⚠️ CRITICAL
   Commands to run:
   - alembic current  # Check current revision
   - alembic upgrade head  # Test migration
   - alembic downgrade -1  # Test rollback
   - alembic upgrade head  # Re-apply migration
   - psql -d podforger -c "\dt listening_events"  # Verify tables created
   - psql -d podforger -c "\d listening_events"  # Check schema

   Verify:
   ✅ Migration file exists: backend/alembic/versions/*_f041_part1_listening_history.py
   ✅ upgrade() creates 3 tables (listening_events, user_subscriptions, user_podcast_interactions)
   ✅ downgrade() drops 3 tables (reverse order)
   ✅ All 11 indexes created
   ✅ All 9 foreign keys defined with CASCADE
   ✅ Check constraints defined (duration ≥ 0, completion_rate 0-100, interaction_type enum)
   ✅ docs/db_datamodel.md updated:
     - Table count changed: 42 → 45
     - "Listening & Subscriptions Tables" section added
     - All 3 tables documented with fields, indexes, foreign keys
   ✅ Test fixtures added to backend/tests/conftest.py

2. API ENDPOINT ALIGNMENT ⚠️ CRITICAL
   Commands to run:
   - rg "@router\.(post|get|delete)" backend/app/api/v1/listening_history.py
   - cat docs/api-design.md | grep -A 20 "Listening History"

   Verify:
   ✅ 5 endpoints implemented:
     - POST /api/v1/listening-events
     - GET /api/v1/users/me/listening-history
     - POST /api/v1/subscriptions
     - DELETE /api/v1/subscriptions/{podcast_id}
     - GET /api/v1/users/me/subscriptions
   ✅ Backend URLs match design document exactly
   ✅ All endpoints require authentication (Depends(get_current_user))
   ✅ Users can only access own data (user_id from JWT)
   ✅ docs/api-design.md updated with all 5 endpoints
   ✅ Request/response schemas match design

3. TDD COMPLIANCE ⚠️ CRITICAL
   Commands to run:
   - pytest -v  # All tests must pass
   - pytest --cov=backend/app/services/listening_history_service.py \
            --cov=backend/app/services/subscription_service.py \
            --cov=backend/app/api/v1/listening_history.py \
            --cov=backend/app/models/listening_event.py \
            --cov=backend/app/models/user_subscription.py \
            --cov=backend/app/models/user_podcast_interaction.py \
            --cov-report=term-missing

   Verify:
   ✅ All tests pass (100% pass rate)
   ✅ Test coverage ≥ 85% (target 90%+)
   ✅ 20+ unit tests for services
   ✅ 15+ integration tests for API endpoints
   ✅ Tests cover:
     - Happy path (valid input → success)
     - Error cases (invalid input → exceptions)
     - Edge cases (duration=0, completion_rate=100, etc.)
     - Authentication (unauthorized access blocked)
     - Authorization (users can't access other users' data)
     - Foreign key constraints (cascade deletes)
   ✅ No skipped tests

4. SECURITY REVIEW ⚠️ HIGH
   Commands to run:
   - bandit -r backend/app/services/listening_history_service.py \
            backend/app/services/subscription_service.py \
            backend/app/api/v1/listening_history.py -ll

   Verify:
   ✅ No SQL injection (SQLAlchemy ORM used, no string interpolation)
   ✅ Input validation (Pydantic schemas on all endpoints)
   ✅ Authentication checks (Depends(get_current_user) on all endpoints)
   ✅ Authorization checks (user_id from JWT, not request body)
   ✅ Example authorization pattern:
     ```python
     @router.post("/listening-events")
     async def track_event(
         data: ListeningEventCreate,
         current_user: User = Depends(get_current_user)  # From JWT
     ):
         event = await service.track_listening_event(
             user_id=current_user.user_id,  # Secure - from JWT
             data=data
         )
     ```
   ✅ No hardcoded secrets
   ✅ Bandit scan clean (no HIGH/CRITICAL issues)

5. CODE QUALITY REVIEW 📊 MEDIUM
   Commands to run:
   - ruff check backend/app/services/ backend/app/api/v1/listening_history.py
   - mypy backend/app/services/ backend/app/api/v1/listening_history.py

   Verify:
   ✅ No linting errors (ruff clean)
   ✅ No type errors (mypy clean)
   ✅ Type hints on all functions
   ✅ Docstrings on all public functions (Google style)
   ✅ Async/await used for DB operations
   ✅ Error handling with specific exceptions
   ✅ Structured logging with structlog

6. PERFORMANCE REVIEW 📊 MEDIUM
   Commands to run:
   - psql -d podforger -c "EXPLAIN ANALYZE SELECT * FROM listening_events WHERE user_id = 1 ORDER BY listen_date DESC LIMIT 20"

   Verify:
   ✅ No N+1 queries (joins used in get_listening_history)
   ✅ Indexes defined on foreign keys
   ✅ Composite index on (user_id, listen_date) for fast queries
   ✅ Pagination implemented (limit, offset)
   ✅ Query EXPLAIN shows index usage

SEVERITY LEVELS:
🔴 CRITICAL: Security, data loss, missing migration, API mismatch → MUST FIX
🟠 HIGH: Missing docs, poor authorization, performance issues → SHOULD FIX
🟡 MEDIUM: Code style, missing edge case tests → CAN DEFER
⚪ LOW: Suggestions only → NICE TO HAVE

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLES:
Generate code review report at: docs/reports/F041-Part1-code-review-report.md

The report must include:
- Review summary (all 6 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Verification commands used
- Test coverage percentage
- Next steps (merge if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review of all 6 stages.
```

### Expected Output
- File created: `docs/reports/F041-Part1-code-review-report.md`
- Decision: PASS or FAIL
- If PASS: Code ready for merge into feature branch
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F041-Part1: Listening History & Subscriptions.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F041-Part1-Listening-History.md
2. Implementation Report: docs/reports/F041-Part1-implementation-report.md
3. Code Review Report: docs/reports/F041-Part1-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for feature F041-Part1 has FAILED. The code review report contains CRITICAL and/or HIGH severity issues that MUST be fixed before the code can be merged.

YOUR MISSION:
Fix all CRITICAL and HIGH issues identified in the code review report while maintaining test coverage (≥85%) and code quality.

WORKFLOW:
1. Read the code review report completely
2. List all CRITICAL issues (🔴) - these MUST be fixed
3. List all HIGH issues (🟠) - these SHOULD be fixed
4. For each CRITICAL/HIGH issue:
   a. Understand the root cause
   b. Write/update tests if needed (TDD)
   c. Fix the issue
   d. Verify the fix works
   e. Document what you changed

5. After all fixes:
   - pytest -v  # All tests must pass
   - pytest --cov=backend --cov-report=term-missing  # Coverage ≥85%
   - ruff check backend/
   - mypy backend/
   - bandit -r backend/app/
   - Verify all checklists now pass

6. Commit fixes: git commit -m "Fix code review issues for F041-Part1"
7. Update implementation report with fixes made

COMMON CRITICAL ISSUES TO FIX:
- Missing Alembic migration or broken upgrade/downgrade
- docs/db_datamodel.md not updated
- API endpoints missing authentication
- Users can access other users' data (authorization bug)
- SQL injection vulnerability
- Tests not passing or coverage < 85%

COMMON HIGH ISSUES TO FIX:
- docs/api-design.md not updated
- Missing test cases (error cases, edge cases)
- No input validation on endpoints
- Performance issues (N+1 queries, missing indexes)
- Hardcoded values that should be config

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests while fixing
❌ Reduce test coverage
❌ Introduce new security vulnerabilities
❌ Leave TODO comments

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again (return to Agent 2).

Verify fixes with these commands before re-review:
- pytest -v
- pytest --cov=backend --cov-report=term-missing
- alembic upgrade head && alembic downgrade -1 && alembic upgrade head
- ruff check backend/
- mypy backend/
- bandit -r backend/app/

Start by carefully reviewing all CRITICAL and HIGH issues, then fix them systematically.
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests still passing (100% pass rate)
- Coverage still ≥85%
- All quality checks passing
- Ready for re-review

### Next Step After Fixing
**Return to Agent 2** (Code Reviewer) to re-review the code with fixes applied.

---

## Workflow Summary

```
┌──────────────────────────┐
│ 1. Launch Developer      │
│    Agent                 │
│                          │
│ Implements:              │
│ - 3 database tables      │
│ - 5 API endpoints        │
│ - 35+ tests (85%+ cov)   │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Implementation Complete  │
│ Report Generated         │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ 2. Launch Code Reviewer  │
│    Agent                 │
│                          │
│ Reviews:                 │
│ - DB migration           │
│ - API alignment          │
│ - TDD compliance         │
│ - Security               │
│ - Code quality           │
│ - Performance            │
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
    │     │                          │
    │     │ Fixes:                   │
    │     │ - CRITICAL issues        │
    │     │ - HIGH issues            │
    │     └─────────┬────────────────┘
    │               │
    │               ▼
    │         Fix Issues
    │               │
    │               └──────────┐
    │                          │
    ▼                          ▼
  MERGE              Return to Step 2
  (into feature     (Re-review with fixes)
   branch for
   Part 2)
```

---

## Checklist for F041-Part1 Implementation

Use this checklist to track progress:

- [ ] Design document created (`docs/design/F041-Part1-Listening-History.md`) ✅
- [ ] Implementation prompt created (`docs/prompts/F041-Part1-implementation-prompt.md`) ✅
- [ ] Agent launch prompts created (`docs/prompts/F041-Part1-agent-launch.md` - this file) ✅
- [ ] Launched Developer Agent
- [ ] Implementation completed:
  - [ ] 3 database tables created
  - [ ] 5 API endpoints working
  - [ ] 35+ tests passing
  - [ ] 85%+ coverage achieved
  - [ ] Migration tested (upgrade + downgrade)
  - [ ] Documentation updated
- [ ] Implementation report generated (`docs/reports/F041-Part1-implementation-report.md`)
- [ ] Launched Code Reviewer Agent
- [ ] Code review report generated (`docs/reports/F041-Part1-code-review-report.md`)
- [ ] If PASSED - Ready to proceed to F041-Part2 ✅
- [ ] If FAILED:
  - [ ] Launched Fixer Agent
  - [ ] Issues fixed
  - [ ] Re-review completed
  - [ ] Final PASS achieved
- [ ] F041-Part1 complete, ready for Part 2 ✅

---

## Critical Verification Points for Part 1

Before marking Part 1 as COMPLETE, verify all these points:

### Database Verification
```bash
# Verify migration
alembic current  # Should show latest revision
psql -d podforger -c "\dt" | grep listening_events  # Table exists
psql -d podforger -c "\dt" | grep user_subscriptions  # Table exists
psql -d podforger -c "\dt" | grep user_podcast_interactions  # Table exists

# Verify indexes
psql -d podforger -c "\di" | grep listening_events  # 5 indexes
psql -d podforger -c "\di" | grep user_subscriptions  # 3 indexes
psql -d podforger -c "\di" | grep user_podcast_interactions  # 3 indexes

# Verify docs updated
grep "45 tables" docs/db_datamodel.md
grep "listening_events" docs/db_datamodel.md
```

### API Verification
```bash
# Test each endpoint manually
# 1. Track listening event
curl -X POST http://localhost:8000/api/v1/listening-events \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"podcast_id": 1, "episode_id": 1, "duration_seconds": 300}'

# 2. Get listening history
curl -X GET http://localhost:8000/api/v1/users/me/listening-history \
  -H "Authorization: Bearer $JWT_TOKEN"

# 3. Subscribe
curl -X POST http://localhost:8000/api/v1/subscriptions \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"podcast_id": 1}'

# 4. Unsubscribe
curl -X DELETE http://localhost:8000/api/v1/subscriptions/1 \
  -H "Authorization: Bearer $JWT_TOKEN"

# 5. List subscriptions
curl -X GET http://localhost:8000/api/v1/users/me/subscriptions \
  -H "Authorization: Bearer $JWT_TOKEN"
```

### Test Verification
```bash
# All tests pass
pytest -v | grep "35 passed"

# Coverage ≥ 85%
pytest --cov=backend --cov-report=term | grep "TOTAL.*9[0-9]%"
```

### Security Verification
```bash
# No security issues
bandit -r backend/app/services/ backend/app/api/v1/listening_history.py -ll
# Expected: "No issues identified"

# Authorization check
# Verify users can't access other users' data
curl -X GET http://localhost:8000/api/v1/users/me/listening-history \
  -H "Authorization: Bearer $USER1_TOKEN"
# Should only return USER1's data, not USER2's
```

---

## Success Criteria for Part 1

Part 1 is COMPLETE when:

✅ **All tests passing** (35+ tests, 100% pass rate)
✅ **Test coverage ≥ 85%** (target 90%+)
✅ **Database migration works** (upgrade + downgrade tested)
✅ **3 tables created** (listening_events, user_subscriptions, user_podcast_interactions)
✅ **5 API endpoints working** (track, history, subscribe, unsubscribe, list)
✅ **Documentation updated** (db_datamodel.md, api-design.md)
✅ **Security verified** (authorization, no SQL injection)
✅ **Code review PASSED** (zero CRITICAL, zero HIGH issues)
✅ **Manual API testing successful** (all 5 endpoints tested with curl)

**Next Step**: Proceed to F041-Part2 (Recommendation Engine) - builds on Part 1 data foundation.

---

**Document End**
