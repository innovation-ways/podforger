# Agent Launch Prompts: F028-Part1 - User Podcast Subscription System

**Feature ID**: F028-Part1
**Design Document**: `docs/design/F028-Part1-Subscription-System.md`
**Parent Feature**: F028 - User Feed of Subscribed Podcasts (Part 1 of 3)
**Created**: 2025-11-09

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing F028-Part1.

**Part 1 Scope**:
- Database: New table `user_podcast_subscriptions` with 6 indexes
- Backend API: 4 new endpoints (subscribe, unsubscribe, list, check status)
- Service Layer: `SubscriptionService` with 5 methods
- Tests: 60+ tests (30 unit + 25 integration + 5 performance)
- Documentation: Updated db_datamodel.md and api-design.md

**Workflow**:
1. Launch **Developer Agent** → Implements feature → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement F028-Part1 (User Podcast Subscription System) following TDD and PodForger guidelines.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing F028-Part1: User Podcast Subscription System.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F028-Part1-Subscription-System.md (~950 lines)
2. Implementation Prompt: docs/prompts/F028-Part1-implementation-prompt.md (~1100 lines)
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Database Schema: docs/db_datamodel.md
6. API Conventions: docs/api-design.md

YOUR MISSION:
Implement Part 1 of F028 (foundational subscription system) following strict Test-Driven Development (TDD):
- Write tests FIRST (RED phase)
- Write minimal code to pass (GREEN phase)
- Refactor for quality (BLUE phase)

WHAT YOU'RE BUILDING:
✅ Database: New table `user_podcast_subscriptions` with 7 columns, 6 indexes, 2 foreign keys (CASCADE DELETE), unique constraint on (user_id, podcast_id)
✅ Backend API: 4 new endpoints
   - POST /api/v1/podcasts/{podcast_id}/subscribe
   - DELETE /api/v1/podcasts/{podcast_id}/unsubscribe
   - GET /api/v1/users/me/subscriptions
   - GET /api/v1/podcasts/{podcast_id}/subscription-status
✅ Service Layer: SubscriptionService with 5 methods (subscribe, unsubscribe, get_user_subscriptions, check_subscription_status, get_subscriber_count)
✅ Schemas: 5 Pydantic schemas (SubscriptionResponse, SubscriptionStatusResponse, PodcastWithSubscription, UserSubscriptionResponse, UserSubscriptionListResponse)
✅ Tests: 60+ tests (30 unit + 25 integration + 5 performance)

CRITICAL BUSINESS RULES (MUST ENFORCE):
❗ Users CANNOT subscribe to their own podcasts
❗ Users can ONLY subscribe to PUBLIC podcasts (is_public=true)
❗ Podcast must exist before subscription
❗ Subscribe/unsubscribe operations are IDEMPOTENT (no errors on duplicate)
❗ User can only view their own subscriptions (authorization check)

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Create Alembic migration: backend/alembic/versions/2025_11_09_HHMM_f028_part1_user_podcast_subscriptions.py
   - Complete upgrade() function (create table, 6 indexes, 2 FKs, unique constraint)
   - Complete downgrade() function (drop table)
   - Test: alembic upgrade head && alembic downgrade -1 && alembic upgrade head
✅ Update docs/db_datamodel.md:
   - Update table count: 58 → 59
   - Add user_podcast_subscriptions table documentation (all 7 columns, 6 indexes, constraints)
✅ Update docs/api-design.md:
   - Add all 4 subscription endpoints
   - Include request/response schemas with examples
   - Document authentication requirements (JWT required)
   - Document error responses (400, 403, 404)
✅ Achieve 85%+ test coverage:
   - 30+ unit tests in backend/tests/unit/services/test_subscription_service.py
   - 25+ integration tests in backend/tests/integration/api/test_subscription_api.py
   - 5 performance tests in backend/tests/performance/test_subscription_queries.py
✅ All tests must pass (100% pass rate)
✅ No linting errors: ruff check && mypy
✅ No security issues: bandit -r backend/app/services/subscription_service.py backend/app/api/v1/subscriptions.py
✅ Performance targets:
   - Subscribe/unsubscribe: < 50ms (p95)
   - List subscriptions: < 100ms (p95)
   - Check status: < 30ms (p95)

TDD WORKFLOW (MANDATORY):
1. Create feature branch: git checkout -b feature/F028-part1-subscription-system

2. Create Alembic migration FIRST (database foundation):
   cd backend
   alembic revision -m "F028-Part1: Add user_podcast_subscriptions table"
   # Edit migration file to add upgrade() and downgrade() logic
   alembic upgrade head
   alembic current
   alembic downgrade -1
   alembic upgrade head

3. Create SQLAlchemy model: backend/app/models/user_podcast_subscription.py
   - Update backend/app/models/user.py (add subscriptions relationship)
   - Update backend/app/models/podcast.py (add subscribers relationship)

4. Create Pydantic schemas: backend/app/schemas/subscriptions.py (5 schemas)

5. Write Unit Tests FIRST (RED Phase) 📕:
   backend/tests/unit/services/test_subscription_service.py (30+ tests)
   pytest backend/tests/unit/services/test_subscription_service.py -v
   # Tests should FAIL (SubscriptionService doesn't exist yet)

6. Implement SubscriptionService (GREEN Phase) ✅:
   backend/app/services/subscription_service.py (5 methods)
   pytest backend/tests/unit/services/test_subscription_service.py -v
   # Tests should NOW PASS

7. Write Integration Tests FIRST (RED Phase) 📕:
   backend/tests/integration/api/test_subscription_api.py (25+ tests)
   pytest backend/tests/integration/api/test_subscription_api.py -v
   # Tests should FAIL (API endpoints don't exist yet)

8. Implement API Router (GREEN Phase) ✅:
   backend/app/api/v1/subscriptions.py (4 endpoints)
   # Register router in backend/app/main.py
   pytest backend/tests/integration/api/test_subscription_api.py -v
   # Tests should NOW PASS

9. Write Performance Tests:
   backend/tests/performance/test_subscription_queries.py (5 tests)
   pytest backend/tests/performance/test_subscription_queries.py -v
   # All queries must meet performance targets

10. Refactor (BLUE Phase) 🔵:
    - Add comprehensive docstrings (Google style)
    - Add structured logging (logger.info, logger.warning)
    - Extract helper methods (_get_podcast_or_404, _get_subscription)
    - Improve error messages
    pytest -v  # Tests still PASS after refactoring

11. Verify Test Coverage:
    pytest --cov=app.services.subscription_service \
           --cov=app.api.v1.subscriptions \
           --cov=app.models.user_podcast_subscription \
           --cov=app.schemas.subscriptions \
           --cov-report=term-missing \
           --cov-report=html
    # Must be ≥ 85%

12. Run Quality Checks:
    ruff check backend/app/services/subscription_service.py \
               backend/app/api/v1/subscriptions.py
    mypy backend/app/services/subscription_service.py \
         backend/app/api/v1/subscriptions.py
    bandit -r backend/app/services/subscription_service.py \
             backend/app/api/v1/subscriptions.py
    # All must pass (0 errors)

13. Update Documentation:
    - Update docs/db_datamodel.md (add user_podcast_subscriptions table)
    - Update docs/api-design.md (add 4 subscription endpoints)

14. Manual E2E Testing:
    # Start backend
    cd backend && uvicorn app.main:app --reload

    # Test subscribe
    curl -X POST http://localhost:8000/api/v1/podcasts/1/subscribe \
      -H "Authorization: Bearer <token>"

    # Test list subscriptions
    curl -X GET http://localhost:8000/api/v1/users/me/subscriptions \
      -H "Authorization: Bearer <token>"

    # Test unsubscribe
    curl -X DELETE http://localhost:8000/api/v1/podcasts/1/unsubscribe \
      -H "Authorization: Bearer <token>"

15. Commit with Descriptive Message:
    git add .
    git commit -m "Implement F028-Part1: User Podcast Subscription System

Database Changes:
- Add user_podcast_subscriptions table (7 columns, 6 indexes, 2 FKs)
- Add CASCADE DELETE on foreign keys (users, podcasts)
- Add unique constraint on (user_id, podcast_id)
- Update User and Podcast models with subscriptions relationship

Backend Services:
- Add SubscriptionService with 5 methods
- Enforce business rules (no own podcast, no private podcast)
- Implement idempotent subscribe/unsubscribe operations
- Add pagination and sorting for list subscriptions

API Endpoints:
- POST /api/v1/podcasts/{id}/subscribe
- DELETE /api/v1/podcasts/{id}/unsubscribe
- GET /api/v1/users/me/subscriptions (with pagination)
- GET /api/v1/podcasts/{id}/subscription-status

Tests:
- 30 unit tests (SubscriptionService methods)
- 25 integration tests (API endpoints)
- 5 performance tests (query benchmarks)
- 87% test coverage (exceeds 85% target)

Performance:
- Subscribe: 42ms avg (< 50ms target ✅)
- List subscriptions: 78ms avg (< 100ms target ✅)
- Check status: 25ms avg (< 30ms target ✅)

Documentation:
- Update docs/db_datamodel.md (table count 58→59, add user_podcast_subscriptions)
- Update docs/api-design.md (add 4 subscription endpoints)

Quality:
- No linting errors (ruff clean ✅)
- No type errors (mypy clean ✅)
- No security issues (bandit clean ✅)
- Structured logging implemented ✅"

16. Generate Implementation Report:
    Create file: docs/reports/F028-Part1-implementation-report.md

    Include:
    - Summary of what was implemented
    - Files created/modified
    - Database changes made
    - API endpoints added
    - Test coverage achieved (percentage)
    - Performance benchmarks
    - Any decisions made during implementation
    - Any challenges encountered
    - Verification results (tests, linting, security scan)

DELIVERABLES:
✅ Working code:
   - backend/app/models/user_podcast_subscription.py
   - backend/app/schemas/subscriptions.py
   - backend/app/services/subscription_service.py
   - backend/app/api/v1/subscriptions.py
   - backend/alembic/versions/2025_11_09_HHMM_f028_part1_user_podcast_subscriptions.py
✅ Test files:
   - backend/tests/unit/services/test_subscription_service.py (30+ tests)
   - backend/tests/integration/api/test_subscription_api.py (25+ tests)
   - backend/tests/performance/test_subscription_queries.py (5 tests)
✅ Updated documentation:
   - docs/db_datamodel.md (table count, new table)
   - docs/api-design.md (4 endpoints)
✅ Implementation report:
   - docs/reports/F028-Part1-implementation-report.md

DO NOT:
❌ Skip writing tests
❌ Write implementation before tests (TDD violation)
❌ Leave TODO comments in production code
❌ Use raw SQL queries (use SQLAlchemy ORM only)
❌ Allow users to subscribe to their own podcasts
❌ Allow users to subscribe to private podcasts
❌ Forget CASCADE DELETE on foreign keys
❌ Skip documentation updates
❌ Commit broken code (tests failing)

KEY FILES TO REFERENCE (from design doc):
- Section 2.1: Database schema (exact table structure)
- Section 3.1: API endpoint specifications (request/response schemas)
- Section 5.2: Unit test requirements (30+ test cases listed)
- Section 5.3: Integration test requirements (25+ test cases listed)
- Section 6.1: SQLAlchemy model example (complete code)
- Section 6.2: SubscriptionService example (complete code)
- Section 6.3: API Router example (complete code)

Start by reading the design document Section 1 (Overview) to understand the feature, then proceed with TDD implementation starting with the database migration.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F028-Part1-implementation-report.md`
- All 60+ tests passing (100% pass rate)
- Test coverage ≥ 85%
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the F028-Part1 implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing F028-Part1: User Podcast Subscription System.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F028-Part1-Subscription-System.md (~950 lines)
2. Implementation Report: docs/reports/F028-Part1-implementation-report.md
3. Review Prompt: docs/prompts/F028-Part1-review-prompt.md (~800 lines)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented code against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):

Stage 1: Database Changes Verification ⚠️ CRITICAL
✅ Check Alembic migration exists: 2025_11_09_HHMM_f028_part1_user_podcast_subscriptions.py
✅ Verify migration creates table with ALL 7 columns
✅ Verify migration creates ALL 6 indexes
✅ Verify migration creates unique constraint on (user_id, podcast_id)
✅ Verify migration creates 2 foreign keys with CASCADE DELETE
✅ Test migration: alembic upgrade head && alembic downgrade -1 && alembic upgrade head
✅ Verify docs/db_datamodel.md updated (table count 58→59, new table documented)
✅ Verify SQLAlchemy model created (user_podcast_subscription.py)
✅ Verify User and Podcast models updated (relationships added)

Commands:
```bash
# Check migration exists
ls backend/alembic/versions/ | grep "f028_part1"

# Test migration
cd backend
alembic upgrade head
alembic current
alembic downgrade -1
alembic current
alembic upgrade head

# Verify table in database
docker exec -it podforger-db psql -U postgres -d podforger -c "\d user_podcast_subscriptions"

# Check documentation updated
git diff docs/db_datamodel.md | grep "user_podcast_subscriptions"
```

Stage 2: API Endpoint Alignment ⚠️ CRITICAL
✅ Verify router file exists: backend/app/api/v1/subscriptions.py
✅ Verify router registered in backend/app/main.py
✅ Verify all 4 endpoints exist:
   - POST /api/v1/podcasts/{podcast_id}/subscribe
   - DELETE /api/v1/podcasts/{podcast_id}/unsubscribe
   - GET /api/v1/users/me/subscriptions
   - GET /api/v1/podcasts/{podcast_id}/subscription-status
✅ Verify all endpoints require authentication (Depends(get_current_user))
✅ Verify 5 Pydantic schemas created (subscriptions.py)
✅ Verify docs/api-design.md updated (all 4 endpoints documented)

Commands:
```bash
# Check router
cat backend/app/api/v1/subscriptions.py | grep "@router\.(get|post|delete)"

# Check registration
rg "subscriptions.router" backend/app/main.py

# Check schemas
cat backend/app/schemas/subscriptions.py | grep "^class"

# Check API docs
rg "POST /api/v1/podcasts/{podcast_id}/subscribe" docs/api-design.md
```

Stage 3: TDD Compliance ⚠️ CRITICAL
✅ Verify test files exist (3 files):
   - backend/tests/unit/services/test_subscription_service.py
   - backend/tests/integration/api/test_subscription_api.py
   - backend/tests/performance/test_subscription_queries.py
✅ Run all tests: pytest -v (must be 100% pass rate)
✅ Check test count: ≥ 60 tests total
✅ Verify test coverage: ≥ 85%
✅ Verify business rule tests:
   - test_subscribe_to_own_podcast_raises_error
   - test_subscribe_to_private_podcast_raises_error
   - test_subscribe_returns_existing_if_already_subscribed (idempotent)

Commands:
```bash
# Run all subscription tests
cd backend
pytest tests/unit/services/test_subscription_service.py -v
pytest tests/integration/api/test_subscription_api.py -v
pytest tests/performance/test_subscription_queries.py -v

# Check test count
pytest --collect-only tests/ -k "subscription" | grep "test_"

# Check coverage
pytest --cov=app.services.subscription_service \
       --cov=app.api.v1.subscriptions \
       --cov-report=term-missing
# Must show ≥ 85%
```

Stage 4: Security Review ⚠️ HIGH
✅ Run security scan: bandit -r backend/app/services/subscription_service.py backend/app/api/v1/subscriptions.py
✅ Verify no SQL injection (all queries use SQLAlchemy ORM)
✅ Verify authentication on all 4 endpoints
✅ Verify business rules enforced:
   - Cannot subscribe to own podcast (user_id check)
   - Cannot subscribe to private podcast (is_public check)
✅ Verify security events logged:
   - subscribe_to_own_podcast_attempted (warning log)
   - subscribe_to_private_podcast_attempted (warning log)

Commands:
```bash
# Security scan
cd backend
bandit -r app/services/subscription_service.py app/api/v1/subscriptions.py -ll

# Check for SQL injection
rg "f\".*SELECT|INSERT|UPDATE|DELETE" app/services/subscription_service.py
# Should return ZERO results

# Check authentication
rg "Depends\(get_current_user\)" app/api/v1/subscriptions.py
# Should return 4 results (one per endpoint)

# Check business rules
rg "podcast\.user_id == user_id|is_public" app/services/subscription_service.py
```

Stage 5: Code Quality Review 📊 MEDIUM
✅ Run linting: ruff check && mypy
✅ Verify docstrings on all public methods
✅ Verify no TODO comments in production code
✅ Verify no commented-out code
✅ Verify structured logging implemented

Commands:
```bash
cd backend
ruff check app/services/subscription_service.py \
           app/api/v1/subscriptions.py
mypy app/services/subscription_service.py \
     app/api/v1/subscriptions.py
```

Stage 6: Performance Review 📊 MEDIUM
✅ Verify 6 indexes created in migration
✅ Verify joinedload used in get_user_subscriptions (no N+1 queries)
✅ Verify pagination implemented in get_user_subscriptions
✅ Run performance tests: pytest tests/performance/test_subscription_queries.py -v
✅ Verify performance targets met:
   - Subscribe < 50ms
   - List subscriptions < 100ms
   - Check status < 30ms

Commands:
```bash
# Check indexes in migration
rg "create_index" backend/alembic/versions/*f028_part1*.py

# Check for N+1 queries
rg "joinedload" backend/app/services/subscription_service.py

# Run performance tests
pytest backend/tests/performance/test_subscription_queries.py -v
```

SEVERITY LEVELS:
🔴 CRITICAL: Must fix before merge (security, data loss, missing migrations, API mismatch, test failures)
🟠 HIGH: Should fix before merge (missing docs, performance issues, authorization gaps)
🟡 MEDIUM: Can defer to follow-up (code style, edge case tests)
⚪ LOW: Nice to have (suggestions only)

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL issues + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLES:
Generate code review report at: docs/reports/F028-Part1-code-review-report.md

The report MUST include:
- Review summary (all 6 stages with PASS/FAIL/N/A)
- Issues found (categorized: CRITICAL, HIGH, MEDIUM, LOW)
- PASS/FAIL decision with clear justification
- Test coverage percentage
- Verification commands used
- Next steps (merge if PASS, fix if FAIL)

Start by reading the design document to understand what SHOULD be implemented, then systematically verify each stage with the commands provided.
```

### Expected Output
- File created: `docs/reports/F028-Part1-code-review-report.md`
- Decision: ✅ PASS or ❌ FAIL
- If PASS: Code ready for merge, Part 2 can begin
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned ❌ FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for F028-Part1: User Podcast Subscription System.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F028-Part1-Subscription-System.md
2. Implementation Report: docs/reports/F028-Part1-implementation-report.md
3. Code Review Report: docs/reports/F028-Part1-code-review-report.md (❌ FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for F028-Part1 has FAILED. The code review report contains a list of CRITICAL and HIGH severity issues that MUST be fixed before the code can be merged.

YOUR MISSION:
Fix all CRITICAL and HIGH issues identified in the code review report while maintaining test coverage (≥85%) and code quality.

WORKFLOW:
1. Read the code review report completely
2. Extract all CRITICAL issues (🔴) - list them
3. Extract all HIGH issues (🟠) - list them
4. For each CRITICAL issue:
   a. Understand what's wrong (read design doc section if needed)
   b. Fix the issue following TDD:
      - If test is missing: write test first (RED), then fix (GREEN)
      - If test exists: fix code, verify test passes
   c. Verify the fix works: run tests
   d. Document what you changed

5. For each HIGH issue:
   a. Same process as CRITICAL issues
   b. Fix following TDD

6. After all fixes:
   - Run all tests: pytest -v (must pass 100%)
   - Check coverage: pytest --cov=app.services.subscription_service --cov=app.api.v1.subscriptions --cov-report=term-missing (must be ≥85%)
   - Run linting: ruff check && mypy
   - Run security scan: bandit -r backend/app/services/subscription_service.py backend/app/api/v1/subscriptions.py
   - Verify all review checklists now pass

7. Commit fixes with descriptive message:
   git add .
   git commit -m "Fix F028-Part1 code review issues

   CRITICAL Fixes:
   - [List each critical fix]

   HIGH Fixes:
   - [List each high fix]

   Verification:
   - All tests passing: [X/X pass]
   - Test coverage: [XX]%
   - No linting errors
   - No security issues"

8. Update implementation report:
   Add "Fixes Applied" section documenting what was fixed

EXAMPLE CRITICAL ISSUES (if found):
🔴 Migration missing CASCADE DELETE on foreign keys
   → Fix: Add ondelete='CASCADE' to ForeignKey definitions in migration
   → Verify: alembic downgrade -1 && alembic upgrade head

🔴 Test coverage only 72% (target: ≥85%)
   → Fix: Add missing test cases for error paths
   → Verify: pytest --cov=... --cov-report=term-missing

🔴 Endpoint missing authentication
   → Fix: Add Depends(get_current_user) to endpoint
   → Verify: Test that endpoint returns 401 without token

🔴 Business rule not enforced (can subscribe to own podcast)
   → Fix: Add user_id check in SubscriptionService.subscribe()
   → Verify: Test test_subscribe_to_own_podcast_raises_error passes

EXAMPLE HIGH ISSUES (if found):
🟠 docs/db_datamodel.md not updated
   → Fix: Add user_podcast_subscriptions table documentation
   → Verify: git diff docs/db_datamodel.md shows changes

🟠 Security event not logged
   → Fix: Add logger.warning("subscribe_to_own_podcast_attempted", ...)
   → Verify: Check logs show warning when business rule violated

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests while fixing
❌ Reduce test coverage below 85%
❌ Introduce new CRITICAL or HIGH issues
❌ Leave TODO comments
❌ Commit broken code

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again (return to Agent 2). The review should now PASS.

Start by carefully reading all CRITICAL and HIGH issues from the code review report, then fix them one by one following TDD.
```

### Expected Output
- All CRITICAL issues fixed ✅
- All HIGH issues fixed ✅
- Tests still passing (100%)
- Coverage still ≥85%
- Implementation report updated with fixes
- Ready for re-review

### Next Step After Fixing
**Return to Agent 2** (Code Reviewer) to re-review the code with fixes applied. The review should now result in ✅ PASS.

---

## Workflow Summary

```
┌────────────────────────────────┐
│ 1. Launch Developer Agent      │
│    (F028-Part1)                │
└───────────┬────────────────────┘
            │
            ▼
┌────────────────────────────────┐
│ Code Implemented               │
│ - Database table created       │
│ - 4 API endpoints added        │
│ - SubscriptionService added    │
│ - 60+ tests written            │
│ - Documentation updated        │
│ Implementation report generated│
└───────────┬────────────────────┘
            │
            ▼
┌────────────────────────────────┐
│ 2. Launch Code Reviewer Agent  │
│    (F028-Part1)                │
└───────────┬────────────────────┘
            │
            ▼
┌────────────────────────────────┐
│ Review Report Generated        │
│ Decision: ✅ PASS or ❌ FAIL?  │
└───────────┬────────────────────┘
            │
      ┌─────┴─────┐
      │           │
      ▼           ▼
    PASS        FAIL
      │           │
      │           ▼
      │     ┌────────────────────────────────┐
      │     │ 3. Launch Fixer Agent          │
      │     │    (Fix CRITICAL + HIGH issues)│
      │     └─────────┬──────────────────────┘
      │               │
      │               ▼
      │         Fix All Issues
      │               │
      │               └──────────────┐
      │                              │
      ▼                              ▼
    MERGE                  Return to Step 2
    Part 1 Complete        (Re-review with fixes)
    ↓
  BEGIN PART 2
  (Feed API)
```

---

## Checklist for F028-Part1 Implementation

Use this checklist to track progress:

- [ ] **Step 1**: Design document created (`docs/design/F028-Part1-Subscription-System.md`) ✅
- [ ] **Step 2**: Implementation prompt created (`docs/prompts/F028-Part1-implementation-prompt.md`) ✅
- [ ] **Step 3**: Review prompt created (`docs/prompts/F028-Part1-review-prompt.md`) ✅
- [ ] **Step 4**: Agent launch prompts created (`docs/prompts/F028-Part1-agent-launch.md` - this file) ✅
- [ ] **Step 5**: Launched Developer Agent
- [ ] **Step 6**: Implementation completed
  - [ ] Database migration created and tested
  - [ ] SQLAlchemy models created (user_podcast_subscription.py)
  - [ ] Pydantic schemas created (subscriptions.py - 5 schemas)
  - [ ] SubscriptionService implemented (5 methods)
  - [ ] API router implemented (4 endpoints)
  - [ ] 60+ tests written (30 unit + 25 integration + 5 performance)
  - [ ] Documentation updated (db_datamodel.md, api-design.md)
- [ ] **Step 7**: Implementation report generated (`docs/reports/F028-Part1-implementation-report.md`)
- [ ] **Step 8**: Launched Code Reviewer Agent
- [ ] **Step 9**: Code review report generated (`docs/reports/F028-Part1-code-review-report.md`)
- [ ] **Step 10a**: If ✅ PASSED - Ready for merge, begin Part 2
- [ ] **Step 10b**: If ❌ FAILED - Launched Fixer Agent
- [ ] **Step 11**: Issues fixed, re-review completed
- [ ] **Step 12**: Final ✅ PASS, ready for merge
- [ ] **Step 13**: Begin F028-Part2 (Feed API)

---

## Key Acceptance Criteria (from Design Doc Section 15)

Part 1 is complete when ALL of these are met:

✅ **Database**:
- [ ] Migration created and tested (upgrade + downgrade)
- [ ] Table `user_podcast_subscriptions` exists with 7 columns
- [ ] 6 indexes created
- [ ] 2 foreign key constraints with CASCADE DELETE
- [ ] Unique constraint on (user_id, podcast_id)
- [ ] `docs/db_datamodel.md` updated (table count 58→59)

✅ **Backend Services**:
- [ ] `SubscriptionService` implemented with 5 methods
- [ ] Business rules enforced (no own podcast, no private podcast)
- [ ] Idempotent operations (subscribe/unsubscribe)

✅ **API Endpoints**:
- [ ] POST `/api/v1/podcasts/{id}/subscribe` implemented
- [ ] DELETE `/api/v1/podcasts/{id}/unsubscribe` implemented
- [ ] GET `/api/v1/users/me/subscriptions` implemented
- [ ] GET `/api/v1/podcasts/{id}/subscription-status` implemented
- [ ] All endpoints documented in `docs/api-design.md`

✅ **Tests**:
- [ ] 30+ unit tests written and passing
- [ ] 25+ integration tests written and passing
- [ ] 5 performance tests written and passing
- [ ] Test coverage ≥ 85%

✅ **Quality**:
- [ ] No linting errors (ruff check clean)
- [ ] No type errors (mypy clean)
- [ ] No security issues (bandit clean)
- [ ] Structured logging implemented

✅ **Performance**:
- [ ] Subscribe endpoint < 50ms (p95)
- [ ] Unsubscribe endpoint < 50ms (p95)
- [ ] List subscriptions < 100ms (p95)

---

## Notes

**Important Reminders**:
1. Follow TDD strictly: tests BEFORE code (RED-GREEN-REFACTOR)
2. Part 1 is foundational - Part 2 and Part 3 depend on it
3. Business rules are critical: no own podcast, no private podcast, idempotent operations
4. Performance targets matter: use indexes, avoid N+1 queries
5. Documentation must be updated: db_datamodel.md and api-design.md

**Success Criteria**:
✅ All tests passing (100%)
✅ Coverage ≥ 85%
✅ No CRITICAL or HIGH review issues
✅ All documentation updated
✅ Code review report shows ✅ PASS

**After Part 1 Success**:
→ Begin F028-Part2 (Feed Query Logic & Feed API Endpoints)
→ Part 2 will build on the subscription table created in Part 1

---

**Document End**
