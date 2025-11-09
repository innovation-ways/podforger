# Code Review Prompt: F042-Part2 - Worker Integration & E2E Testing

**Feature ID**: F042-Part2
**Design Document**: `docs/design/F042-Part2-Worker-Integration-E2E.md`
**Implementation Report**: `docs/reports/F042-Part2-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Code Reviewer Agent** reviewing the implementation of:

**Feature**: Email Notification Worker Integration & E2E Testing (F042-Part2)
**Design Document**: `docs/design/F042-Part2-Worker-Integration-E2E.md`
**Prerequisite**: F042-Part1 complete

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**Required Reading**:
- [x] Design document: `docs/design/F042-Part2-Worker-Integration-E2E.md`
- [x] Implementation report: `docs/reports/F042-Part2-implementation-report.md`
- [x] Part 1 Design: `docs/design/F042-Part1-Email-Service-Templates.md`
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md`
- [x] `CLAUDE.md`

---

### 2. Review Process

Review stages (Stage 1 & 2 skipped - no DB or API changes):

```
Stage 1: Database Changes ⚠️ N/A (No DB changes in Part 2)
Stage 2: API Alignment ⚠️ N/A (No API endpoints in Part 2)
Stage 3: TDD Compliance ⚠️ CRITICAL
Stage 4: Integration Testing ⚠️ CRITICAL
Stage 5: Security Review ⚠️ HIGH
Stage 6: Code Quality 📊 MEDIUM
```

---

## Stage 1 & 2: Database/API - N/A

**Verification**:
```bash
# Verify no migrations created
git status backend/alembic/versions/ | grep "F042"
# Should return nothing

# Verify no new endpoints
rg "@router\.(get|post|put|patch|delete)" backend/app/tasks/email_notification_tasks.py
# Should return nothing
```

---

## Stage 3: TDD Compliance ⚠️ CRITICAL

### 3.1 Test Existence

**Commands**:
```bash
ls -la backend/tests/integration/worker/test_episode_email_notifications.py
ls -la backend/tests/e2e/test_episode_generation_email_flow.py

# Count tests
pytest --collect-only backend/tests/integration/worker/test_episode_email_notifications.py | grep "test_"
pytest --collect-only backend/tests/e2e/test_episode_generation_email_flow.py | grep "test_"
```

**Checklist**:
- [ ] `test_episode_email_notifications.py` exists with 20 tests
- [ ] `test_episode_generation_email_flow.py` exists with 15 tests
- [ ] **Total: 35 tests** (matches design doc)

**CRITICAL Issues** (FAIL if found):
- ❌ **Fewer than 35 tests**
- ❌ **Missing integration tests or E2E tests**

---

### 3.2 Test Execution

**Commands**:
```bash
pytest backend/tests/integration/worker/test_episode_email_notifications.py \
       backend/tests/e2e/test_episode_generation_email_flow.py \
       -v
```

**Checklist**:
- [ ] All 35 tests pass (100% pass rate)
- [ ] No skipped tests
- [ ] Tests execute in < 120 seconds

**CRITICAL Issues** (FAIL if found):
- ❌ **Any tests failing**

---

### 3.3 Test Coverage

**Commands**:
```bash
pytest backend/tests/integration/worker/test_episode_email_notifications.py \
       backend/tests/e2e/test_episode_generation_email_flow.py \
       --cov=backend/app/tasks/email_notification_tasks \
       --cov-report=term-missing
```

**Checklist**:
- [ ] Coverage ≥ 85%
- [ ] `enqueue_email_notification_task` covered
- [ ] `process_email_notification_task` covered
- [ ] Retry logic covered

**CRITICAL Issues** (FAIL if found):
- ❌ **Coverage < 85%**

---

## Stage 4: Integration Testing ⚠️ CRITICAL

### 4.1 Worker Integration Verification

**Manual Review**:

Check `backend/app/tasks/audio_tasks.py`:

**Checklist**:
- [ ] Email triggered on episode completion (status = "completed")
- [ ] Email triggered on episode failure (exception handler)
- [ ] Email task enqueued (not sent directly - async)
- [ ] Episode completion doesn't wait for email sending

**CRITICAL Issues** (FAIL if found):
- ❌ **Email sent synchronously** (blocks episode completion)
- ❌ **Episode completion waits for email** (performance issue)
- ❌ **Email not triggered on failure**

---

### 4.2 Task Handler Registration

**Commands**:
```bash
rg "send_episode_notification" backend/app/worker/task_registry.py
```

**Checklist**:
- [ ] `send_episode_notification` task registered
- [ ] Points to `process_email_notification_task_with_retry`

**CRITICAL Issues** (FAIL if found):
- ❌ **Task handler not registered**

---

### 4.3 E2E Flow Verification

**Manual Review of E2E Tests**:

**Checklist**:
- [ ] Full flow tested: create episode → generate → email sent
- [ ] Preference disabled → no email (tested)
- [ ] Episode failure → error email (tested)
- [ ] SMTP failure → retry 3 times (tested)
- [ ] Multiple users → correct emails (tested)

**HIGH Issues** (should fix):
- 🟠 **E2E tests missing critical flows** (e.g., preference checking)

---

## Stage 5: Security Review ⚠️ HIGH

### 5.1 Security Scan

**Commands**:
```bash
bandit -r backend/app/tasks/email_notification_tasks.py -ll
```

**Checklist**:
- [ ] No CRITICAL issues
- [ ] No HIGH issues

**CRITICAL Issues** (FAIL if found):
- ❌ **Bandit reports CRITICAL issues**

---

### 5.2 Error Handling

**Manual Review**:

Check `process_email_notification_task()`:

**Checklist**:
- [ ] All exceptions caught (no unhandled exceptions)
- [ ] Exceptions don't propagate to worker
- [ ] Exceptions logged with structlog

**HIGH Issues** (should fix):
- 🟠 **Unhandled exceptions** (can crash worker)

---

## Stage 6: Code Quality 📊 MEDIUM

### 6.1 Linting

**Commands**:
```bash
ruff check backend/app/tasks/email_notification_tasks.py
mypy backend/app/tasks/email_notification_tasks.py
```

**Checklist**:
- [ ] Ruff clean
- [ ] MyPy clean
- [ ] Type hints present

---

### 6.2 Documentation

**Checklist**:
- [ ] All functions have docstrings
- [ ] Docstrings follow Google style
- [ ] Retry logic documented

---

## Final Decision

**Decision Criteria**:
- **PASS**: Zero CRITICAL + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

**FINAL DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

---

## Output: Code Review Report

**File**: `docs/reports/F042-Part2-code-review-report.md`

**Template**:
```markdown
# Code Review Report: F042-Part2 - Worker Integration & E2E Testing

**Status**: [PASS / FAIL]
**Reviewed By**: AI Code Reviewer Agent
**Date**: 2025-11-09

## Summary

[Brief summary]

## Stage 3: TDD Compliance - [PASS / FAIL]

- Tests: 35 tests (20 integration + 15 E2E)
- Pass rate: XX%
- Coverage: XX%

## Stage 4: Integration Testing - [PASS / FAIL]

- Worker integration: [verified / not verified]
- Email async: [yes / no]
- Task handler registered: [yes / no]

## Stage 5: Security - [PASS / FAIL]

- Bandit: [clean / issues found]
- Error handling: [complete / incomplete]

## Stage 6: Code Quality - [PASS / ACCEPTABLE]

- Linting: [clean / issues]
- Documentation: [complete / incomplete]

## Issues Found

### CRITICAL
1. [Issue]

### HIGH
1. [Issue]

## Final Decision

**DECISION**: [✅ PASS / ❌ FAIL]

**Justification**: [Explain]

## Next Steps

- If PASS: Ready for merge and deployment
- If FAIL: Launch Fixer Agent
```

---

**Review Prompt End**
