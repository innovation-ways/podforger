# Agent Launch Prompts: F042-Part2 - Worker Integration & E2E Testing

**Feature ID**: F042-Part2
**Design Document**: `docs/design/F042-Part2-Worker-Integration-E2E.md`
**Created**: 2025-11-09

---

## Overview

Copy-paste prompts to launch AI agents for F042-Part2 implementation.

**Workflow**:
1. Launch **Developer Agent** → Implements worker integration → Generates report
2. Launch **Code Reviewer Agent** → Reviews code → Generates report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F042-Part2.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F042-Part2-Worker-Integration-E2E.md
2. Implementation Prompt: docs/prompts/F042-Part2-implementation-prompt.md
3. Part 1 Design: docs/design/F042-Part1-Email-Service-Templates.md
4. PodForger Guidelines: CLAUDE.md
5. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
6. Existing Worker: backend/app/tasks/audio_tasks.py (integration point)

YOUR MISSION:
Integrate Email Notification Service into episode generation worker. Trigger emails when episodes complete/fail.

PREREQUISITE:
F042-Part1 MUST be complete (EmailNotificationService exists).

CRITICAL REQUIREMENTS:
✅ No database changes
✅ No API endpoints
✅ Achieve 85%+ test coverage (35 tests: 20 integration + 15 E2E)
✅ All tests must pass (100% pass rate)
✅ Email sending is asynchronous (doesn't block episode completion)
✅ Retry logic works (3 attempts with exponential backoff)
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit)

WHAT TO IMPLEMENT:
1. Task Handler (backend/app/tasks/email_notification_tasks.py):
   - enqueue_email_notification_task() - Add task to queue
   - process_email_notification_task() - Process task from queue
   - process_email_notification_task_with_retry() - Retry logic (3 attempts)

2. Worker Integration (modify backend/app/tasks/audio_tasks.py):
   - Trigger email on episode.status = "completed"
   - Trigger email on episode exception/failure
   - Email sending must be async (don't block episode completion)

3. Task Registration (modify backend/app/worker/task_registry.py):
   - Register "send_episode_notification" task handler

4. Tests (35 total):
   - backend/tests/integration/worker/test_episode_email_notifications.py (20 tests)
   - backend/tests/e2e/test_episode_generation_email_flow.py (15 tests)

WORKFLOW:
1. Create feature branch: git checkout -b feature/F042-part2-worker-integration
2. Write integration tests (RED phase) - tests should FAIL
3. Write task handler (GREEN phase) - tests now PASS
4. Integrate with worker (email triggers)
5. Register task handler
6. Write E2E tests (RED → GREEN)
7. Refactor (BLUE phase)
8. Verify coverage: pytest --cov (must be ≥85%)
9. Run linting: ruff check && mypy
10. Run security scan: bandit
11. Commit changes
12. Generate implementation report: docs/reports/F042-Part2-implementation-report.md

KEY FEATURES:
- Email sending is ASYNCHRONOUS (doesn't block episode completion)
- Retry logic (3 attempts: 0s, 120s, 300s delays)
- User preferences checked (via Part 1 service)
- Feature flag (ENABLE_EMAIL_NOTIFICATIONS_WORKER)
- Full E2E testing (create episode → generate → email sent)

CRITICAL:
- Episode completion MUST NOT wait for email sending
- Email failures MUST NOT prevent episode from completing
- All exceptions in email sending MUST be caught and logged

DELIVERABLES:
- Task handler with retry logic
- Worker integration (2 email triggers)
- Task registration
- 35 tests passing (100% pass rate)
- 85%+ test coverage
- Implementation report

DO NOT:
❌ Block episode completion on email sending (CRITICAL)
❌ Raise exceptions from email task (catch and log)
❌ Skip tests
❌ Leave TODO comments
❌ Create database migrations
❌ Create API endpoints

Start by reading the design document, then begin TDD implementation.
```

---

## Agent 2: Code Reviewer Agent

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F042-Part2.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F042-Part2-Worker-Integration-E2E.md
2. Implementation Report: docs/reports/F042-Part2-implementation-report.md
3. Review Prompt: docs/prompts/F042-Part2-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review worker integration and E2E tests against design document. Generate PASS/FAIL report.

REVIEW STAGES:
1. Database Changes ⚠️ N/A
   - ✅ No database changes expected

2. API Alignment ⚠️ N/A
   - ✅ No API endpoints expected

3. TDD Compliance ⚠️ CRITICAL
   - Run tests: pytest backend/tests/integration/worker/test_episode_email_notifications.py backend/tests/e2e/test_episode_generation_email_flow.py -v
   - Check coverage: pytest --cov=backend/app/tasks/email_notification_tasks --cov-report=term-missing
   - Verify 35 tests exist and pass (100% pass rate)
   - Verify coverage ≥85%

4. Integration Testing ⚠️ CRITICAL
   - Verify email triggered on episode completion (async)
   - Verify email triggered on episode failure (async)
   - Verify task handler registered
   - Verify email doesn't block episode completion (CRITICAL CHECK)

5. Security Review ⚠️ HIGH
   - Run bandit: bandit -r backend/app/tasks/email_notification_tasks.py
   - Verify all exceptions caught (no unhandled exceptions)
   - Verify exceptions logged (don't crash worker)

6. Code Quality 📊 MEDIUM
   - Run linting: ruff check && mypy
   - Check docstrings present
   - Verify retry logic documented

CRITICAL CHECKS:
- [ ] 35 tests exist (20 integration + 15 E2E)
- [ ] All tests pass (100% pass rate)
- [ ] Coverage ≥ 85%
- [ ] Email triggered on episode completion
- [ ] Email triggered on episode failure
- [ ] Email sending is ASYNCHRONOUS (doesn't block episode completion)
- [ ] Episode completion doesn't wait for email
- [ ] Task handler registered in task_registry.py
- [ ] Retry logic works (3 attempts tested)
- [ ] All exceptions caught and logged

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLES:
Generate code review report at: docs/reports/F042-Part2-code-review-report.md

Report must include:
- Review summary (all stages)
- Issues found (CRITICAL, HIGH, MEDIUM, LOW)
- PASS/FAIL decision with justification
- Test coverage percentage
- Next steps

Start by reading design document and implementation report, then proceed with review.
```

---

## Agent 3: Fixer Agent (Only If Review FAILED)

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F042-Part2.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F042-Part2-Worker-Integration-E2E.md
2. Implementation Report: docs/reports/F042-Part2-implementation-report.md
3. Code Review Report: docs/reports/F042-Part2-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
Code review for F042-Part2 has FAILED. CRITICAL and HIGH issues must be fixed before merge.

YOUR MISSION:
Fix all CRITICAL and HIGH issues while maintaining test coverage and code quality.

WORKFLOW:
1. Read code review report completely
2. Identify all CRITICAL issues (🔴)
3. Identify all HIGH issues (🟠)
4. For each issue:
   a. Understand what's wrong
   b. Fix the issue following TDD
   c. Verify the fix works
   d. Document what you changed

5. After all fixes:
   - Run all tests: pytest -v (must pass 100%)
   - Check coverage: pytest --cov (must be ≥85%)
   - Run linting: ruff check && mypy
   - Run security scan: bandit
   - Verify all checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

COMMON ISSUES TO FIX:
- Email blocks episode completion → Make email async (enqueue task, don't wait)
- Test coverage < 85% → Add more tests for uncovered code
- Task handler not registered → Add to task_registry.py
- Unhandled exceptions → Add try/except with logging
- Email not triggered on failure → Add trigger in exception handler

CRITICAL:
- Episode completion MUST NOT wait for email
- Email failures MUST NOT raise exceptions
- All exceptions MUST be caught and logged

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests
❌ Reduce test coverage
❌ Introduce new issues

AFTER FIXING:
Request NEW code review by launching Code Reviewer Agent again (return to Agent 2).

Start by reviewing all CRITICAL and HIGH issues, then fix them one by one.
```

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
│ - Task Handler           │
│ - Worker Integration     │
│ - 35 Tests Written       │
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
  DEPLOY              Return to Step 2
  TO PRODUCTION       (Re-review)
```

---

## Checklist

- [ ] Part 1 complete ✅ (EmailNotificationService exists)
- [ ] Part 2 design document created ✅
- [ ] Part 2 implementation prompt created ✅
- [ ] Part 2 review prompt created ✅
- [ ] Part 2 agent launch prompts created ✅ (this file)
- [ ] Launched Developer Agent
- [ ] Implementation completed
- [ ] Implementation report generated
- [ ] Launched Code Reviewer Agent
- [ ] Code review report generated
- [ ] If PASSED - Ready for deployment ✅
- [ ] If FAILED - Launched Fixer Agent
- [ ] Issues fixed, re-review completed
- [ ] Final PASS, deploy to production ✅

---

## Success Criteria

✅ 35 tests passing (100% pass rate)
✅ Coverage ≥ 85%
✅ Email triggered on episode completion/failure
✅ Email sending is async (doesn't block episodes)
✅ Retry logic works (3 attempts)
✅ Preferences respected
✅ Code review report shows PASS

---

**Document End**
