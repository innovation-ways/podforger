# Implementation Prompt: F042-Part2 - Worker Integration & E2E Testing

**Feature ID**: F042-Part2
**Design Document**: `docs/design/F042-Part2-Worker-Integration-E2E.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: Email Notification Worker Integration & E2E Testing (F042-Part2)
**Design Document**: `docs/design/F042-Part2-Worker-Integration-E2E.md`
**Prerequisite**: F042-Part1 complete (Email service and templates exist)

Your mission is to integrate the email notification service into the worker and write comprehensive E2E tests.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F042-Part2-Worker-Integration-E2E.md`

**Required Reading**:
- [x] Design document (every section)
- [x] Part 1 Design: `docs/design/F042-Part1-Email-Service-Templates.md`
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [x] `backend/app/tasks/audio_tasks.py` (existing worker - integration point)
- [x] `backend/app/worker/task_registry.py` (task registration)

**Verify Understanding**:
- What is the feature trying to achieve? → Trigger emails when episodes complete/fail
- What modules are affected? → Worker, task queue, E2E tests (no DB/API changes)
- What are the acceptance criteria? → 35 tests, async email sending, retry logic
- What are the critical verification points? → Email doesn't block episode completion, preferences respected, retry works

---

### 2. Test-Driven Development (TDD) - MANDATORY

Follow the RED-GREEN-REFACTOR cycle:

#### 🔴 RED Phase: Write Failing Tests First

```python
# backend/tests/integration/worker/test_episode_email_notifications.py
import pytest
from backend.app.tasks.email_notification_tasks import enqueue_email_notification_task
from backend.app.models.task_queue import TaskQueue

class TestEpisodeCompletionEmailIntegration:
    """Test episode completion triggers email notification"""

    @pytest.mark.asyncio
    async def test_episode_complete_enqueues_email_task(
        self, test_db_session, sample_episode
    ):
        """🔴 RED: Episode completion should enqueue email task"""
        # This test will FAIL because enqueue_email_notification_task doesn't exist yet
        task_id = await enqueue_email_notification_task(
            db_session=test_db_session,
            user_id=sample_episode.podcast.user_id,
            episode_id=sample_episode.episode_id,
            notification_type="episode_complete",
        )

        # Verify task created in task_queue
        task = await test_db_session.get(TaskQueue, task_id)
        assert task is not None
        assert task.task_type == "send_episode_notification"
        assert task.task_payload["user_id"] == sample_episode.podcast.user_id
```

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass

```python
# backend/app/tasks/email_notification_tasks.py (minimal)
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.models.task_queue import TaskQueue
from datetime import datetime

async def enqueue_email_notification_task(
    db_session: AsyncSession,
    user_id: int,
    episode_id: int,
    notification_type: str,
) -> int:
    """Enqueue email notification task (minimal implementation)"""
    task = TaskQueue(
        task_type="send_episode_notification",
        task_payload={"user_id": user_id, "episode_id": episode_id, "notification_type": notification_type},
        status="pending",
        scheduled_at=datetime.utcnow(),
    )
    db_session.add(task)
    await db_session.commit()
    await db_session.refresh(task)
    return task.task_id
```

---

#### 🔵 REFACTOR Phase: Improve Code Quality

Add complete implementation with error handling, logging, retry logic (see design doc Section 6.2).

---

### 3. Critical Requirements

#### 3.1 Database Changes Checklist ⚠️

**FOR THIS FEATURE**: ✅ **NO DATABASE CHANGES REQUIRED**

Uses existing `task_queue` table.

---

#### 3.2 API Endpoint Alignment Checklist ⚠️

**FOR THIS FEATURE**: ✅ **NO API ENDPOINTS ADDED**

Worker integration, not API.

---

#### 3.3 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Achieve ≥ 85% test coverage
- [x] Write 20 integration tests (design doc Section 5.2)
- [x] Write 15 E2E tests (design doc Section 5.3)
- [x] **Total: 35 tests**
- [x] Test episode completion → email sent
- [x] Test episode failure → error email sent
- [x] Test preferences respected
- [x] Test retry logic (3 attempts)
- [x] Test email doesn't block episode completion

**VERIFICATION**:
```bash
# Run tests with coverage
pytest tests/integration/worker/test_episode_email_notifications.py \
       tests/e2e/test_episode_generation_email_flow.py \
       --cov=backend/app/tasks/email_notification_tasks \
       --cov-report=term-missing

# Must show ≥ 85% coverage
```

---

### 4. Implementation Workflow

#### Step 1: Create Feature Branch
```bash
git checkout -b feature/F042-part2-worker-integration
```

#### Step 2: Create Task Handler (RED → GREEN → REFACTOR)

**File**: `backend/app/tasks/email_notification_tasks.py`

Implement:
1. `enqueue_email_notification_task()` - Add task to queue
2. `process_email_notification_task()` - Process task from queue
3. `process_email_notification_task_with_retry()` - Retry logic

Write tests first (RED), then implementation (GREEN), then refactor (BLUE).

---

#### Step 3: Integrate with Worker (RED → GREEN → REFACTOR)

**File**: `backend/app/tasks/audio_tasks.py` (modify existing)

Add email trigger on episode completion:

```python
# After episode.status = "completed"
await enqueue_email_notification_task(
    db_session=session,
    user_id=episode.podcast.user_id,
    episode_id=episode_id,
    notification_type="episode_complete",
)
```

Add email trigger on episode failure:

```python
# In exception handler
await enqueue_email_notification_task(
    db_session=session,
    user_id=episode.podcast.user_id,
    episode_id=episode_id,
    notification_type="episode_error",
    error_message=str(e),
    failed_stage="audio_generation",  # or whatever stage failed
)
```

---

#### Step 4: Register Task Handler

**File**: `backend/app/worker/task_registry.py` (modify existing)

```python
from backend.app.tasks.email_notification_tasks import process_email_notification_task_with_retry

TASK_HANDLERS = {
    # ... existing handlers
    "send_episode_notification": process_email_notification_task_with_retry,
}
```

---

#### Step 5: Write Integration Tests (20 tests)

**File**: `backend/tests/integration/worker/test_episode_email_notifications.py`

Tests (see design doc Section 5.2):
- Episode completion → email enqueued (10 tests)
- Episode failure → error email enqueued (10 tests)

---

#### Step 6: Write E2E Tests (15 tests)

**File**: `backend/tests/e2e/test_episode_generation_email_flow.py`

Tests (see design doc Section 5.3):
- Full episode generation flow → email sent (8 tests)
- Preference handling E2E (4 tests)
- Error handling E2E (3 tests)

---

#### Step 7: Verify Coverage

```bash
pytest tests/integration/worker/test_episode_email_notifications.py \
       tests/e2e/test_episode_generation_email_flow.py \
       --cov=backend/app/tasks/email_notification_tasks \
       --cov-report=term-missing

# Must show ≥ 85% coverage
```

---

#### Step 8: Run Linting & Type Checking

```bash
ruff check backend/app/tasks/email_notification_tasks.py
mypy backend/app/tasks/email_notification_tasks.py
```

---

#### Step 9: Run Security Scan

```bash
bandit -r backend/app/tasks/email_notification_tasks.py
```

---

#### Step 10: Commit Code

```bash
git add backend/app/tasks/email_notification_tasks.py
git add backend/app/tasks/audio_tasks.py
git add backend/app/worker/task_registry.py
git add backend/tests/integration/worker/test_episode_email_notifications.py
git add backend/tests/e2e/test_episode_generation_email_flow.py

git commit -m "Implement F042-Part2: Worker Integration & E2E Testing

- Add email_notification_tasks.py with task enqueuing/processing
- Integrate email notifications into episode generation worker
- Add email trigger on episode completion (respects user preferences)
- Add email trigger on episode failure (with error details)
- Register email notification task handler in task registry
- Add retry logic (3 attempts with exponential backoff)
- Add 20 integration tests for worker integration
- Add 15 E2E tests for full episode → email flow
- Achieve 85%+ test coverage
- Email sending is asynchronous (doesn't block episode completion)

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

### 5. Code Quality Standards

**Async/Await**:
```python
async def process_email_notification_task(
    db_session: AsyncSession,
    task: TaskQueue,
) -> bool:
    """Process email notification task"""
    # Use async for all I/O
```

**Error Handling**:
```python
try:
    success = await email_service.send_episode_complete_email(...)
except Exception as e:
    logger.error("email_notification_task_failed", error=str(e))
    return False
```

**Structured Logging**:
```python
logger.info(
    "email_notification_task_enqueued",
    task_id=task_id,
    user_id=user_id,
    episode_id=episode_id,
)
```

---

### 6. Forbidden Practices

❌ **NEVER**:
- Block episode completion on email sending (email must be async)
- Raise exceptions from email sending (catch and log)
- Skip tests
- Leave TODO comments
- Hardcode retry delays (use environment variables)

---

### 7. Implementation Report

**File**: `docs/reports/F042-Part2-implementation-report.md`

**Template**:
```markdown
# Implementation Report: F042-Part2 - Worker Integration & E2E Testing

**Feature ID**: F042-Part2
**Implemented By**: AI Developer Agent
**Date**: 2025-11-09
**Status**: COMPLETE

## Summary

Integrated EmailNotificationService into episode generation worker. Episodes now trigger email notifications on completion/failure.

## Files Created

**Task Handler**:
- `backend/app/tasks/email_notification_tasks.py` (180 lines)

**Tests**:
- `backend/tests/integration/worker/test_episode_email_notifications.py` (420 lines, 20 tests)
- `backend/tests/e2e/test_episode_generation_email_flow.py` (380 lines, 15 tests)

## Files Modified

**Worker Integration**:
- `backend/app/tasks/audio_tasks.py` (added email triggers)
- `backend/app/worker/task_registry.py` (registered task handler)

## Test Coverage

- **Integration Tests**: 20 tests, 100% pass rate
- **E2E Tests**: 15 tests, 100% pass rate
- **Total**: 35 tests, 100% pass rate
- **Coverage**: 87% (target: 85%)

## Verification Results

✅ All tests passing (35/35)
✅ Test coverage 87% (≥ 85%)
✅ No linting errors (ruff check clean)
✅ No type errors (mypy clean)
✅ No security issues (bandit clean)

## Decisions Made

1. **Retry Logic**: 3 attempts with [0, 120, 300] second delays
2. **Feature Flag**: Email notifications can be disabled via ENABLE_EMAIL_NOTIFICATIONS_WORKER
3. **Priority**: Email tasks priority 5 (medium)

## Challenges Encountered

None - implementation straightforward with Part 1 service in place.

## Next Steps

- Deploy to staging for testing
- Monitor email sending in production
- Collect user feedback on notification timing
```

---

### 8. Output Deliverables

1. **Working Code**:
   - `backend/app/tasks/email_notification_tasks.py`
   - Modified `backend/app/tasks/audio_tasks.py`
   - Modified `backend/app/worker/task_registry.py`
   - Test files (35 tests)

2. **Implementation Report**:
   - `docs/reports/F042-Part2-implementation-report.md`

3. **Verification Results**:
   - Test results: 35 tests, 100% pass, coverage ≥85%
   - Linting: clean
   - Security: clean

---

### 9. Success Criteria

✅ **All tests pass** (35/35, 100% pass rate)
✅ **Test coverage ≥ 85%**
✅ **Email triggered on episode completion**
✅ **Email triggered on episode failure**
✅ **Email sending is asynchronous** (doesn't block episode completion)
✅ **Retry logic works** (3 attempts)
✅ **Preferences respected** (email skipped if disabled)
✅ **Implementation report complete**

---

## Summary

**Your Task**: Implement F042-Part2 following TDD

**Critical Requirements**:
- ✅ Tests before code (TDD)
- ✅ 35 tests (20 integration + 15 E2E)
- ✅ 85%+ coverage
- ✅ Async email sending (non-blocking)
- ✅ Retry logic (3 attempts)
- ✅ No DB/API changes
- ✅ Implementation report

**Success = All tests pass + Coverage ≥85% + Email doesn't block episodes**

Good luck! 🚀

---

**Prompt End**
