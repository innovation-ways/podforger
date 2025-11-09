# Design Document: F042-Part2 - Worker Integration & E2E Testing

**Feature ID**: F042-Part2
**Feature Name**: Email Notification Worker Integration & E2E Testing
**Priority**: HIGH
**Effort Estimate**: Small (1-2 days)
**Dependencies**: F042-Part1 complete (Email service and templates exist)
**Phase**: 2 Completion
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Integrate the email notification service (from Part 1) into the episode generation worker to automatically send emails when episodes complete or fail, with comprehensive E2E testing to verify the full flow.

### 1.2 Problem Statement

**Current State**:
- Email notification service exists (Part 1) but not integrated
- Worker completes episode generation but doesn't notify users
- Users must manually check dashboard to see if episodes are ready
- No automated testing of email notification flow

**Consequences Without Worker Integration**:
1. **Unused Service**: Email service exists but is never called
2. **Poor UX**: Users don't know when episodes complete
3. **No Notifications**: `email_on_episode_complete` preferences not respected
4. **Untested Flow**: E2E flow from episode completion → email sending not tested

### 1.3 Goals

**Primary Goals**:
- Trigger email when episode status transitions to "completed"
- Trigger email when episode status transitions to "failed"
- Enqueue email sending via task queue (async, non-blocking)
- Ensure email failures don't block episode completion
- Write E2E tests for full episode generation → email flow

**Secondary Goals**:
- Add retry logic for email sending failures
- Log email sending attempts for monitoring
- Make email sending optional (can be disabled via feature flag)

### 1.4 Non-Goals

- **Email tracking** (open rates, click rates) - future enhancement
- **Email bounces/unsubscribes** - future enhancement
- **Multiple notification types** (weekly digest, etc.) - future enhancement
- **Custom email templates per user** - future enhancement

### 1.5 Success Criteria

✅ Email sent when episode transitions to "completed" status
✅ Email sent when episode transitions to "failed" status
✅ Email sending is asynchronous (doesn't block episode completion)
✅ Email sending failures don't prevent episode from completing
✅ Task queue handles email sending with retry logic (3 attempts)
✅ 35+ tests written (integration + E2E)
✅ Full E2E test: create episode → generate → receive email
✅ Email sending can be disabled via environment variable

---

## 2. Database Changes

### 2.1 New Tables

**No new database tables required.**

**Rationale**: Use existing `task_queue` table for email sending tasks.

### 2.2 Modified Tables

**No database table modifications required.**

### 2.3 Seed Data

**No seed data required.**

### 2.4 Migration Required

**No Alembic migration required** (no database schema changes).

---

## 3. API Changes

### 3.1 New Endpoints

**No new API endpoints in Part 2.**

### 3.2 Modified Endpoints

**No API endpoint modifications in Part 2.**

---

## 4. Seed Data Requirements

**Not applicable.**

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ test coverage for worker integration and email notification flow.

### 5.2 Integration Tests

**File**: `backend/tests/integration/worker/test_episode_email_notifications.py`

**Test Cases** (20 tests):

#### Episode Completion → Email Integration (10 tests)
1. `test_episode_complete_enqueues_email_task`
2. `test_episode_complete_task_contains_correct_user_id`
3. `test_episode_complete_task_contains_correct_episode_id`
4. `test_episode_complete_email_sent_if_preference_enabled`
5. `test_episode_complete_email_skipped_if_preference_disabled`
6. `test_episode_complete_email_failure_doesnt_block_completion`
7. `test_episode_complete_logs_email_sent`
8. `test_episode_complete_logs_email_skipped`
9. `test_episode_complete_email_retry_on_smtp_failure`
10. `test_episode_complete_multiple_episodes_multiple_emails`

#### Episode Failure → Email Integration (10 tests)
11. `test_episode_failed_enqueues_email_task`
12. `test_episode_failed_task_contains_error_message`
13. `test_episode_failed_task_contains_failed_stage`
14. `test_episode_failed_email_sent_if_preference_enabled`
15. `test_episode_failed_email_skipped_if_preference_disabled`
16. `test_episode_failed_email_includes_support_link`
17. `test_episode_failed_email_includes_retry_instructions`
18. `test_episode_failed_logs_email_sent`
19. `test_episode_failed_logs_email_skipped`
20. `test_episode_failed_email_retry_on_smtp_failure`

---

### 5.3 E2E Tests

**File**: `backend/tests/e2e/test_episode_generation_email_flow.py`

**Test Cases** (15 tests):

#### Full Episode Generation Flow (8 tests)
1. `test_full_flow_create_podcast_generate_episode_receive_email`
2. `test_full_flow_episode_completes_email_contains_listen_link`
3. `test_full_flow_episode_completes_email_contains_episode_title`
4. `test_full_flow_episode_completes_email_sent_to_correct_user`
5. `test_full_flow_multiple_podcasts_multiple_users_correct_emails`
6. `test_full_flow_episode_fails_error_email_sent`
7. `test_full_flow_episode_fails_email_contains_error_message`
8. `test_full_flow_episode_fails_email_contains_support_link`

#### Preference Handling E2E (4 tests)
9. `test_e2e_user_disables_preference_no_email_sent`
10. `test_e2e_user_enables_preference_email_sent`
11. `test_e2e_user_disables_error_email_still_receives_complete_email`
12. `test_e2e_user_disables_complete_email_still_receives_error_email`

#### Error Handling E2E (3 tests)
13. `test_e2e_smtp_failure_task_retries_3_times`
14. `test_e2e_smtp_failure_doesnt_prevent_episode_completion`
15. `test_e2e_email_service_disabled_no_emails_sent`

---

## 6. Worker Integration

### 6.1 Integration Point

**File**: `backend/app/tasks/audio_tasks.py` (or equivalent episode generation worker file)

**Location**: Episode completion/failure handling

**Current Flow** (simplified):
```python
# Existing worker logic
async def process_episode_generation(episode_id: int):
    # 1. Fetch articles
    # 2. Generate topics
    # 3. Generate scripts
    # 4. Generate audio
    # 5. Concatenate audio
    # 6. Update episode status to "completed"
    episode.status = "completed"
    await session.commit()
```

**New Flow** (with email notifications):
```python
# Updated worker logic
async def process_episode_generation(episode_id: int):
    # 1. Fetch articles
    # 2. Generate topics
    # 3. Generate scripts
    # 4. Generate audio
    # 5. Concatenate audio
    # 6. Update episode status to "completed"
    episode.status = "completed"
    await session.commit()

    # 7. Enqueue email notification (NEW)
    await enqueue_email_notification_task(
        user_id=episode.podcast.user_id,
        episode_id=episode_id,
        notification_type="episode_complete",
    )
```

### 6.2 Task Queue Integration

**Task Type**: `send_episode_notification`

**Task Payload**:
```python
{
    "user_id": 123,
    "episode_id": 456,
    "notification_type": "episode_complete",  # or "episode_error"
    "error_message": "LLM API timeout",  # only for error notifications
    "failed_stage": "script_generation",  # only for error notifications
}
```

**Task Handler** (new file):

**File**: `backend/app/tasks/email_notification_tasks.py`

```python
import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.services.email_notification_service import EmailNotificationService

logger = structlog.get_logger(__name__)

async def enqueue_email_notification_task(
    db_session: AsyncSession,
    user_id: int,
    episode_id: int,
    notification_type: str,
    error_message: str | None = None,
    failed_stage: str | None = None,
    priority: int = 5,
) -> int:
    """
    Enqueue email notification task in task queue.

    Args:
        db_session: Database session
        user_id: User ID to notify
        episode_id: Episode ID
        notification_type: "episode_complete" or "episode_error"
        error_message: Error message (for error notifications)
        failed_stage: Failed stage (for error notifications)
        priority: Task priority (default: 5)

    Returns:
        int: Task ID from task_queue
    """
    task_payload = {
        "user_id": user_id,
        "episode_id": episode_id,
        "notification_type": notification_type,
    }

    if notification_type == "episode_error":
        task_payload["error_message"] = error_message
        task_payload["failed_stage"] = failed_stage

    task = TaskQueue(
        task_type="send_episode_notification",
        task_payload=task_payload,
        priority=priority,
        status="pending",
        scheduled_at=datetime.utcnow(),
    )

    db_session.add(task)
    await db_session.commit()
    await db_session.refresh(task)

    logger.info(
        "email_notification_task_enqueued",
        task_id=task.task_id,
        user_id=user_id,
        episode_id=episode_id,
        notification_type=notification_type,
    )

    return task.task_id


async def process_email_notification_task(
    db_session: AsyncSession,
    task: TaskQueue,
) -> bool:
    """
    Process email notification task from task queue.

    Args:
        db_session: Database session
        task: Task from task_queue

    Returns:
        bool: True if email sent successfully, False if failed
    """
    payload = task.task_payload
    user_id = payload["user_id"]
    episode_id = payload["episode_id"]
    notification_type = payload["notification_type"]

    email_service = EmailNotificationService(db_session=db_session)

    try:
        if notification_type == "episode_complete":
            success = await email_service.send_episode_complete_email(
                user_id=user_id,
                episode_id=episode_id,
            )
        elif notification_type == "episode_error":
            success = await email_service.send_episode_error_email(
                user_id=user_id,
                episode_id=episode_id,
                error_message=payload["error_message"],
                failed_stage=payload["failed_stage"],
            )
        else:
            logger.error(
                "unknown_notification_type",
                notification_type=notification_type,
                task_id=task.task_id,
            )
            return False

        return success

    except Exception as e:
        logger.error(
            "email_notification_task_failed",
            task_id=task.task_id,
            user_id=user_id,
            episode_id=episode_id,
            error=str(e),
        )
        return False
```

### 6.3 Task Registration

**File**: `backend/app/worker/task_registry.py` (or equivalent)

Register new task handler:

```python
# Add to task registry
TASK_HANDLERS = {
    "rss_fetch": process_rss_fetch_task,
    "classify_articles": process_classification_task,
    "generate_episode": process_episode_generation_task,
    "send_episode_notification": process_email_notification_task,  # NEW
    # ... other task handlers
}
```

---

## 7. Retry Logic

### 7.1 Email Sending Retry Strategy

**Strategy**: Exponential backoff with 3 attempts

**Retry Delays**:
- 1st attempt: Immediate
- 2nd attempt: +2 minutes (if SMTP fails)
- 3rd attempt: +5 minutes (if SMTP still fails)

**Implementation** (in worker task processing):

```python
async def process_email_notification_task_with_retry(
    db_session: AsyncSession,
    task: TaskQueue,
) -> bool:
    """
    Process email notification task with retry logic.

    Args:
        db_session: Database session
        task: Task from task_queue

    Returns:
        bool: True if email sent successfully, False if all retries exhausted
    """
    max_retries = 3
    retry_delays = [0, 120, 300]  # seconds

    for attempt in range(max_retries):
        success = await process_email_notification_task(db_session, task)

        if success:
            logger.info(
                "email_notification_sent",
                task_id=task.task_id,
                attempt=attempt + 1,
            )
            return True

        if attempt < max_retries - 1:
            delay = retry_delays[attempt + 1]
            logger.warning(
                "email_notification_retry_scheduled",
                task_id=task.task_id,
                attempt=attempt + 1,
                retry_delay_seconds=delay,
            )
            # Reschedule task
            task.status = "pending"
            task.scheduled_at = datetime.utcnow() + timedelta(seconds=delay)
            await db_session.commit()
            return False  # Will retry later

    logger.error(
        "email_notification_all_retries_exhausted",
        task_id=task.task_id,
        max_retries=max_retries,
    )
    return False
```

---

## 8. Implementation Files

### 8.1 New Files

**Task Handler**:
- `backend/app/tasks/email_notification_tasks.py` - Email notification task logic

**Tests**:
- `backend/tests/integration/worker/test_episode_email_notifications.py` - Integration tests (20 tests)
- `backend/tests/e2e/test_episode_generation_email_flow.py` - E2E tests (15 tests)

**Total New Files**: 3 files

### 8.2 Modified Files

**Worker**:
- `backend/app/tasks/audio_tasks.py` - Add email notification trigger on episode completion/failure

**Task Registry**:
- `backend/app/worker/task_registry.py` - Register email notification task handler

**Total Modified Files**: 2 files

---

## 9. Configuration

### 9.1 Environment Variables

Add to `.env` file:

```bash
# Email Notification Worker Settings
ENABLE_EMAIL_NOTIFICATIONS_WORKER=true  # Enable/disable email notifications from worker
EMAIL_NOTIFICATION_RETRY_MAX=3  # Max retries for email sending
EMAIL_NOTIFICATION_RETRY_DELAYS=0,120,300  # Retry delays in seconds (comma-separated)
```

### 9.2 Feature Flag

**Environment Variable**: `ENABLE_EMAIL_NOTIFICATIONS_WORKER`

**Purpose**: Allow disabling email notifications without removing code (useful for testing, debugging, or staged rollout)

**Usage in Worker**:
```python
if os.getenv("ENABLE_EMAIL_NOTIFICATIONS_WORKER", "true").lower() == "true":
    await enqueue_email_notification_task(...)
else:
    logger.info("email_notifications_disabled", episode_id=episode_id)
```

---

## 10. Security Considerations

### 10.1 No Additional Security Concerns

Email notification service (Part 1) already handles security:
- SMTP credentials from environment variables
- User preferences respected
- Templates auto-escape variables

Part 2 integration inherits these security measures.

---

## 11. Logging & Observability

### 11.1 Structured Logging

Add logging for email notification events:

```python
logger.info(
    "email_notification_task_enqueued",
    task_id=task_id,
    user_id=user_id,
    episode_id=episode_id,
    notification_type="episode_complete",
)

logger.info(
    "email_notification_sent",
    task_id=task_id,
    user_id=user_id,
    episode_id=episode_id,
    attempt=1,
    smtp_success=True,
)

logger.error(
    "email_notification_all_retries_exhausted",
    task_id=task_id,
    user_id=user_id,
    episode_id=episode_id,
    max_retries=3,
)
```

### 11.2 Metrics (Future)

Track metrics for monitoring:
- Email notifications sent (by type: complete, error)
- Email notification failures (by reason: SMTP, preference disabled)
- Email notification retry rate
- Email notification task queue depth

---

## 12. Testing Strategy

### 12.1 Integration Test Strategy

**Approach**: Test worker integration with mocked email service

**Mocks**:
- Email service (mock send_episode_complete_email, send_episode_error_email)
- SMTP client (mock aiosmtplib)

**Coverage**:
- Task enqueuing (correct payload, correct priority)
- Task processing (calls email service with correct params)
- Preference checking (email skipped if disabled)
- Error handling (SMTP failure doesn't block completion)
- Retry logic (task rescheduled on failure)

### 12.2 E2E Test Strategy

**Approach**: Test full flow from episode creation to email sending

**Real Components**:
- Database (test database with real User, Episode, Podcast records)
- Worker (real task processing logic)
- Email service (real service with mocked SMTP)

**Mocked Components**:
- SMTP (mock email sending to avoid real emails)
- LLM (mock topic/script generation)
- TTS (mock audio generation)

**Coverage**:
- Full episode generation flow → email sent
- Episode failure flow → error email sent
- Preference disabled → no email
- SMTP failure → retry 3 times
- Multiple users → correct emails to correct users

### 12.3 Test Database Setup

**Fixture** (`backend/tests/e2e/conftest.py`):

```python
@pytest.fixture
async def e2e_test_db():
    """Provide test database for E2E tests"""
    # Create test database
    engine = create_async_engine(TEST_DATABASE_URL)

    # Run migrations
    await run_alembic_migrations(engine)

    # Create session
    async with AsyncSession(engine) as session:
        yield session

    # Cleanup
    await drop_test_database(engine)
```

---

## 13. Rollout Plan

### Phase 1: Task Handler Implementation
1. Create `email_notification_tasks.py` with task enqueuing/processing
2. Write 10 unit tests for task handler
3. Achieve 85%+ test coverage

### Phase 2: Worker Integration
1. Modify `audio_tasks.py` to trigger email notifications
2. Register task handler in task registry
3. Write 20 integration tests
4. Achieve 85%+ test coverage

### Phase 3: E2E Testing
1. Write 15 E2E tests for full flow
2. Test with mocked SMTP
3. Verify emails sent to correct users
4. Verify preferences respected

### Phase 4: Staging Deployment
1. Deploy to staging environment
2. Test with real SMTP (Mailhog or test email service)
3. Verify emails received
4. Monitor logs for errors

### Phase 5: Production Deployment
1. Deploy to production with `ENABLE_EMAIL_NOTIFICATIONS_WORKER=false` (disabled)
2. Monitor episode generation (ensure no regressions)
3. Enable email notifications: `ENABLE_EMAIL_NOTIFICATIONS_WORKER=true`
4. Monitor email sending logs
5. Collect user feedback

---

## 14. Future Enhancements (Out of Scope)

### 14.1 Email Analytics
- Track email open rates (via tracking pixel)
- Track link click rates (via tracking redirects)
- Dashboard for email engagement metrics

### 14.2 Advanced Retry Logic
- Per-user retry limits (to prevent spam)
- Retry based on SMTP error type (permanent vs temporary)
- Exponential backoff with jitter (to avoid thundering herd)

### 14.3 Email Batching
- Batch multiple notifications into single email (weekly digest)
- Configurable batching window
- User preference for immediate vs batched notifications

### 14.4 Notification Preferences UI
- Allow users to configure notification frequency
- Allow users to configure notification types
- Allow users to test email notifications

---

## 15. Acceptance Criteria

### 15.1 Functional Requirements

✅ Email notification task handler created and registered
✅ Episode completion triggers email notification task
✅ Episode failure triggers error email notification task
✅ Email sending is asynchronous (doesn't block episode completion)
✅ User preferences checked before sending (respect opt-out)
✅ SMTP failures don't prevent episode completion
✅ Retry logic works (3 attempts with exponential backoff)
✅ Feature flag allows disabling email notifications

### 15.2 Test Requirements

✅ 20 integration tests written and passing
✅ 15 E2E tests written and passing
✅ **Total: 35 tests** (all passing, 100% pass rate)
✅ Test coverage ≥ 85%
✅ All tests follow TDD (written before implementation)
✅ E2E tests cover full episode generation → email flow

### 15.3 Code Quality Requirements

✅ Code follows PodForger coding guidelines (CLAUDE.md)
✅ All functions have Google-style docstrings
✅ Type hints on all function parameters and returns
✅ Structured logging with structlog
✅ No linting errors (ruff check passes)
✅ No type errors (mypy passes)
✅ No security issues (bandit scan clean)

### 15.4 Documentation Requirements

✅ Task handler documented with docstrings
✅ Worker integration documented
✅ Retry logic documented
✅ Configuration documented (environment variables)
✅ Implementation report generated

---

## 16. Risks & Mitigations

### Risk 1: Email Notifications Block Episode Completion
**Impact**: Episode generation fails if email fails
**Mitigation**:
- Enqueue email task asynchronously (non-blocking)
- Catch all exceptions in email sending
- Log failures but don't raise exceptions

### Risk 2: Task Queue Overwhelmed by Email Tasks
**Impact**: Email tasks delay other tasks
**Mitigation**:
- Set appropriate priority (5 - medium)
- Monitor task queue depth
- Can increase worker count if needed

### Risk 3: SMTP Rate Limiting
**Impact**: Many emails rejected by SMTP provider
**Mitigation**:
- Use reliable SMTP provider (Postmark/Mailgun)
- Implement retry logic with exponential backoff
- Monitor email sending rates

### Risk 4: Duplicate Emails Sent
**Impact**: Users receive multiple emails for same episode
**Mitigation**:
- Only enqueue email task on status transition (not on every save)
- Task queue ensures each task processed once
- Log task ID to track duplicates

---

## 17. Related Documentation

- **Part 1 Design**: `docs/design/F042-Part1-Email-Service-Templates.md` (prerequisite)
- **Task Queue**: `docs/db_datamodel.md` (task_queue table)
- **Worker Architecture**: `docs/architecture.md` (worker process)
- **Existing Tasks**: `backend/app/tasks/audio_tasks.py` (episode generation)
- **Coding Guidelines**: `CLAUDE.md`

---

**Document End**
