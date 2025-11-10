# Agent Launch Prompts: F027 - Podcast Subscription System

**Feature ID**: F027
**Design Document**: `docs/design/F027-Podcast-Subscription-System.md`
**Created**: 2025-11-10

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing feature F027.

**Workflow**:
1. Launch **Developer Agent** → Implements feature → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement the Podcast Subscription System following TDD (Test-Driven Development) and PodForger coding guidelines.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F027: Podcast Subscription System.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F027-Podcast-Subscription-System.md
2. Implementation Prompt: docs/prompts/F027-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Implement the Podcast Subscription System - a feature that allows users to subscribe to public podcasts (like YouTube channel subscriptions). Users can follow podcasts, receive notifications, and access a personalized feed of episodes.

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Database migration: Create podcast_subscriptions table with soft delete pattern (unsubscribed_at)
✅ Implement idempotency: Subscribe twice returns same subscription
✅ Implement reactivation: Resubscribe clears unsubscribed_at
✅ Partial indexes: WHERE unsubscribed_at IS NULL for performance
✅ Authorization: Users can only manage own subscriptions
✅ Cannot subscribe to private podcasts (is_public check)
✅ Update docs/db_datamodel.md (table count 42 → 43)
✅ Update docs/api-design.md (7 new endpoints)
✅ Achieve 85%+ test coverage (60+ tests)
✅ All tests must pass
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit)

KEY IMPLEMENTATION DETAILS:
🔑 Soft Delete Pattern: Use unsubscribed_at IS NULL for active subscriptions
🔑 Idempotency: Subscribe endpoint returns existing subscription if already subscribed
🔑 Reactivation: Resubscribing clears unsubscribed_at (doesn't create new record)
🔑 Partial Indexes: Create indexes with WHERE unsubscribed_at IS NULL for performance
🔑 No N+1 Queries: Join podcasts table when fetching subscription list
🔑 Authorization: Verify subscription belongs to current_user before updates

WORKFLOW:
1. Create feature branch: git checkout -b feature/F027-podcast-subscription-system
2. Write tests FIRST (RED phase) - 60+ tests should FAIL initially:
   - 40 unit tests for SubscriptionService
   - 20 integration tests for API endpoints
3. Create Alembic migration for podcast_subscriptions table
   - All columns, foreign keys, indexes, trigger
4. Implement SQLAlchemy model (PodcastSubscription)
5. Implement Pydantic schemas (SubscribeRequest, SubscriptionResponse, etc.)
6. Write implementation (GREEN phase):
   - SubscriptionService with 8 methods
   - 7 API endpoints in subscriptions.py router
7. Tests now PASS (verify 60+ passing)
8. Refactor (BLUE phase) - tests still PASS
9. Implement frontend components (optional):
   - SubscribeButton component
   - Subscriptions page
   - Subscription feed page
10. Verify coverage: pytest --cov=backend --cov-report=term-missing
    - Must achieve ≥85% coverage
11. Run linting: ruff check backend/ && mypy backend/
12. Run security scan: bandit -r backend/app/
13. Update documentation:
    - docs/db_datamodel.md (add podcast_subscriptions table section)
    - docs/api-design.md (add 7 subscription endpoints)
14. Commit changes with descriptive message
15. Generate implementation report: docs/reports/F027-implementation-report.md

DELIVERABLES:
- Working code with 85%+ test coverage
- 60+ tests passing (40 unit + 20 integration)
- Database migration (podcast_subscriptions table with 4 indexes)
- No seed data required (user-driven feature)
- Updated documentation (db_datamodel.md, api-design.md)
- Implementation report

7 API ENDPOINTS TO IMPLEMENT:
1. POST /api/v1/podcasts/{podcast_id}/subscribe - Subscribe to podcast
2. DELETE /api/v1/podcasts/{podcast_id}/subscribe - Unsubscribe from podcast
3. GET /api/v1/subscriptions - Get user's subscriptions
4. GET /api/v1/podcasts/{podcast_id}/subscribers/count - Get subscriber count
5. PATCH /api/v1/subscriptions/{subscription_id}/notifications - Toggle notifications
6. GET /api/v1/subscriptions/feed - Get subscription feed (recent episodes)
7. POST /api/v1/subscriptions/{subscription_id}/mark-viewed - Mark episode viewed

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Use hard delete (must use soft delete with unsubscribed_at)
❌ Allow subscribing to private podcasts
❌ Create new subscription on resubscribe (must reactivate existing)
❌ Forget partial indexes (WHERE unsubscribed_at IS NULL)
❌ Use N+1 queries (must join podcasts table)
❌ Leave TODO comments
❌ Skip authorization checks
❌ Forget to update docs/db_datamodel.md and docs/api-design.md

Start by reading the design document completely, then begin TDD implementation.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F027-implementation-report.md`
- All tests passing (60+)
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F027: Podcast Subscription System.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F027-Podcast-Subscription-System.md
2. Implementation Report: docs/reports/F027-implementation-report.md
3. Review Prompt: docs/prompts/F027-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented Podcast Subscription System against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):
1. Database Migration Verification ⚠️ CRITICAL
   - Check Alembic migration creates podcast_subscriptions table
   - Verify all columns, foreign keys, unique constraints
   - Verify 4 indexes created (2 partial indexes with WHERE unsubscribed_at IS NULL)
   - Verify trigger for updated_at auto-update
   - Test migration: alembic upgrade head && alembic downgrade -1
   - Verify docs/db_datamodel.md updated (table count 42 → 43)

2. Soft Delete Pattern Verification ⚠️ CRITICAL
   - All queries use WHERE unsubscribed_at IS NULL for active subscriptions
   - Unsubscribe sets unsubscribed_at = CURRENT_TIMESTAMP (not DELETE)
   - Resubscribe clears unsubscribed_at (doesn't create new record)
   - Subscriber count excludes soft-deleted subscriptions
   - Partial indexes include WHERE unsubscribed_at IS NULL

3. Idempotency Verification ⚠️ CRITICAL
   - Subscribe endpoint returns existing subscription if already subscribed
   - Subscribe twice with same user + podcast returns same subscription_id
   - Test: test_subscribe_idempotent_returns_existing passes

4. Authorization Verification ⚠️ CRITICAL
   - Cannot subscribe to private podcasts (is_public check)
   - User can only manage own subscriptions
   - Toggle notifications requires subscription ownership
   - Mark viewed requires subscription ownership
   - Tests verify 403 Forbidden for unauthorized access

5. API Endpoint Alignment ⚠️ CRITICAL
   - 7 endpoints implemented correctly
   - Frontend URLs match backend URLs exactly
   - docs/api-design.md updated with all endpoints
   - All endpoints have proper request/response schemas

6. TDD Compliance ⚠️ CRITICAL
   - Run tests: pytest -v (must show 100% pass rate)
   - Check coverage: pytest --cov=backend --cov-report=term-missing (must be ≥85%)
   - Verify 60+ tests (40 unit + 20 integration)
   - Tests cover soft delete, idempotency, reactivation, authorization

7. Security Review ⚠️ HIGH
   - Run bandit: bandit -r backend/app/ -ll
   - JWT authentication on protected endpoints
   - Authorization checks before subscription updates
   - Cannot subscribe to private podcasts
   - Input validation with Pydantic
   - No sensitive data in logs

8. Performance Review 📊 MEDIUM
   - Partial indexes used for active subscriptions
   - No N+1 queries (joins used for podcast details)
   - Subscriber count query uses partial index
   - Check EXPLAIN plans for key queries

9. Code Quality Review 📊 MEDIUM
   - Run linting: ruff check backend/ && mypy backend/
   - Type hints on all functions
   - Docstrings on all public methods
   - No TODO comments
   - Proper error handling

CRITICAL VERIFICATION COMMANDS:
```bash
# 1. Migration verification
alembic upgrade head
psql -d podforger -c "\d podcast_subscriptions"
psql -d podforger -c "\di podcast_subscriptions*"
alembic downgrade -1

# 2. Test verification
pytest backend/tests/ -v --cov=backend --cov-report=term-missing

# 3. Linting verification
ruff check backend/
mypy backend/

# 4. Security verification
bandit -r backend/app/ -ll

# 5. Functional verification
curl -X POST http://localhost:8000/api/v1/podcasts/1/subscribe \
  -H "Authorization: Bearer <token>" \
  -d '{"notification_enabled": true}'
```

SEVERITY LEVELS:
🔴 CRITICAL: Soft delete not used, no idempotency, missing indexes, can subscribe to private podcasts → MUST FIX
🟠 HIGH: Missing authorization, N+1 queries, docs not updated, test coverage <85% → SHOULD FIX
🟡 MEDIUM: Missing docstrings, code style issues → CAN DEFER
⚪ LOW: Suggestions only → NICE TO HAVE

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

SPECIAL FOCUS AREAS FOR F027:
🔍 Soft Delete Pattern: Verify unsubscribed_at used consistently
🔍 Idempotency: Verify subscribe twice returns same subscription
🔍 Reactivation: Verify resubscribe clears unsubscribed_at
🔍 Partial Indexes: Verify WHERE unsubscribed_at IS NULL in indexes
🔍 Authorization: Verify user can only manage own subscriptions
🔍 Private Podcast Check: Verify is_public validation

DELIVERABLES:
Generate code review report at: docs/reports/F027-code-review-report.md

The report must include:
- Review summary (all 9 stages)
- Issues found (categorized by severity: CRITICAL/HIGH/MEDIUM/LOW)
- PASS/FAIL decision with justification
- Verification commands used with output
- Test coverage percentage
- Database schema verification results
- Next steps (merge if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review.
```

### Expected Output
- File created: `docs/reports/F027-code-review-report.md`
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
You are an AI Fixer Agent resolving code review issues for feature F027: Podcast Subscription System.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F027-Podcast-Subscription-System.md
2. Implementation Report: docs/reports/F027-implementation-report.md
3. Code Review Report: docs/reports/F027-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for feature F027 has FAILED. The code review report contains a list of CRITICAL and HIGH severity issues that MUST be fixed before the code can be merged.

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
   - Check coverage: pytest --cov=backend --cov-report=term-missing (must be ≥85%)
   - Run linting: ruff check backend/ && mypy backend/
   - Run security scan: bandit -r backend/app/
   - Verify all checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

COMMON CRITICAL ISSUES TO CHECK:
🔴 Hard delete instead of soft delete (unsubscribed_at)
   - Fix: Change DELETE to SET unsubscribed_at = CURRENT_TIMESTAMP
   - Verify: All queries use WHERE unsubscribed_at IS NULL

🔴 No idempotency (duplicate subscriptions created)
   - Fix: Check for existing subscription before creating
   - Verify: test_subscribe_idempotent_returns_existing passes

🔴 No reactivation (new record on resubscribe)
   - Fix: Clear unsubscribed_at instead of creating new subscription
   - Verify: test_resubscribe_after_unsubscribe_reactivates passes

🔴 Missing partial indexes (performance issue)
   - Fix: Add WHERE unsubscribed_at IS NULL to indexes
   - Verify: psql -c "\di podcast_subscriptions*" shows partial indexes

🔴 Can subscribe to private podcasts
   - Fix: Add if not podcast.is_public: raise PermissionError
   - Verify: test_subscribe_to_private_podcast_fails passes

🔴 Missing authorization checks
   - Fix: Verify subscription.user_id == current_user.user_id
   - Verify: test_cannot_access_other_user_subscription passes

🔴 N+1 queries in subscription list
   - Fix: Use join(Podcast) in query
   - Verify: EXPLAIN shows single query with join

🔴 Documentation not updated
   - Fix: Update docs/db_datamodel.md (table count, new table section)
   - Fix: Update docs/api-design.md (7 endpoints)
   - Verify: grep "podcast_subscriptions" docs/db_datamodel.md

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests while fixing
❌ Reduce test coverage
❌ Introduce new issues
❌ Leave TODO comments

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again (return to Agent 2).

Start by carefully reviewing all CRITICAL and HIGH issues, then fix them one by one following TDD.
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests still passing (100%, 60+)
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
│ - Database migration     │
│ - SQLAlchemy model       │
│ - Pydantic schemas       │
│ - SubscriptionService    │
│ - 7 API endpoints        │
│ - 60+ tests              │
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
    │     │ - Fix soft delete        │
    │     │ - Fix idempotency        │
    │     │ - Fix reactivation       │
    │     │ - Fix authorization      │
    │     │ - Fix indexes            │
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

- [ ] Step 1: Design document created (`docs/design/F027-Podcast-Subscription-System.md`) ✅
- [ ] Step 2: Implementation prompt created (`docs/prompts/F027-implementation-prompt.md`) ✅
- [ ] Step 3: Review prompt created (`docs/prompts/F027-review-prompt.md`) ✅
- [ ] Step 4: Agent launch prompts created (`docs/prompts/F027-agent-launch.md` - this file) ✅
- [ ] Step 5: Launched Developer Agent
- [ ] Step 6: Implementation completed
- [ ] Step 7: Implementation report generated (`docs/reports/F027-implementation-report.md`)
- [ ] Step 8: Launched Code Reviewer Agent
- [ ] Step 9: Code review report generated (`docs/reports/F027-code-review-report.md`)
- [ ] Step 10a: If PASSED - Ready for merge ✅
- [ ] Step 10b: If FAILED - Launched Fixer Agent
- [ ] Step 11: Issues fixed, re-review completed
- [ ] Step 12: Final PASS, ready for merge ✅

---

## Feature-Specific Testing Scenarios

### Critical Test Scenarios for F027

**Scenario 1: Subscribe to Public Podcast**
```bash
# User subscribes to public podcast
curl -X POST http://localhost:8000/api/v1/podcasts/1/subscribe \
  -H "Authorization: Bearer <user1_token>" \
  -d '{"notification_enabled": true}'

# Expected: 201 Created, subscription_id returned
```

**Scenario 2: Idempotency (Subscribe Twice)**
```bash
# User subscribes again to same podcast
curl -X POST http://localhost:8000/api/v1/podcasts/1/subscribe \
  -H "Authorization: Bearer <user1_token>" \
  -d '{"notification_enabled": true}'

# Expected: 200 OK, same subscription_id returned (idempotent)
```

**Scenario 3: Unsubscribe (Soft Delete)**
```bash
# User unsubscribes
curl -X DELETE http://localhost:8000/api/v1/podcasts/1/subscribe \
  -H "Authorization: Bearer <user1_token>"

# Expected: 200 OK

# Verify soft delete in database:
psql -c "SELECT subscription_id, unsubscribed_at FROM podcast_subscriptions WHERE user_id = 1 AND podcast_id = 1"
# Expected: unsubscribed_at IS NOT NULL
```

**Scenario 4: Reactivation (Resubscribe)**
```bash
# User resubscribes after unsubscribing
curl -X POST http://localhost:8000/api/v1/podcasts/1/subscribe \
  -H "Authorization: Bearer <user1_token>" \
  -d '{"notification_enabled": true}'

# Expected: 200 OK, same subscription_id, unsubscribed_at = NULL

# Verify reactivation in database:
psql -c "SELECT subscription_id, unsubscribed_at FROM podcast_subscriptions WHERE user_id = 1 AND podcast_id = 1"
# Expected: Same subscription_id, unsubscribed_at IS NULL
```

**Scenario 5: Cannot Subscribe to Private Podcast**
```bash
# User tries to subscribe to private podcast
curl -X POST http://localhost:8000/api/v1/podcasts/999/subscribe \
  -H "Authorization: Bearer <user1_token>" \
  -d '{"notification_enabled": true}'

# Expected: 403 Forbidden, "Podcast is not public"
```

**Scenario 6: Authorization (Cannot Manage Other User's Subscription)**
```bash
# User2 tries to toggle User1's subscription notifications
curl -X PATCH http://localhost:8000/api/v1/subscriptions/1/notifications \
  -H "Authorization: Bearer <user2_token>" \
  -d '{"notification_enabled": false}'

# Expected: 403 Forbidden
```

**Scenario 7: Subscriber Count Excludes Soft-Deleted**
```bash
# Get subscriber count
curl http://localhost:8000/api/v1/podcasts/1/subscribers/count

# Expected: Count only includes active subscriptions (unsubscribed_at IS NULL)
```

**Scenario 8: Subscription List Uses Partial Index**
```bash
# Get user's subscriptions
curl http://localhost:8000/api/v1/subscriptions \
  -H "Authorization: Bearer <user1_token>"

# Verify in postgres logs/EXPLAIN:
EXPLAIN SELECT * FROM podcast_subscriptions
WHERE user_id = 1 AND unsubscribed_at IS NULL;

# Expected: Index Scan using idx_podcast_subscriptions_active (partial index)
```

---

## Notes

**Important Reminders**:
1. Always read design document COMPLETELY before starting
2. Follow TDD strictly (tests before code)
3. Implement soft delete pattern (unsubscribed_at, not DELETE)
4. Ensure idempotency (subscribe twice returns same subscription)
5. Implement reactivation (resubscribe clears unsubscribed_at)
6. Use partial indexes (WHERE unsubscribed_at IS NULL)
7. Check all critical verification points (DB migration, soft delete, idempotency)
8. Achieve 85%+ test coverage (60+ tests)
9. Fix all CRITICAL and HIGH issues before merging

**Success Criteria**:
✅ All tests passing (60+)
✅ Coverage ≥ 85%
✅ Soft delete pattern used correctly
✅ Idempotency implemented
✅ Reactivation implemented
✅ Partial indexes created
✅ Authorization checks present
✅ No CRITICAL or HIGH review issues
✅ All documentation updated
✅ Code review report shows PASS

---

**Document End**
