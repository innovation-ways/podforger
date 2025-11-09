# Implementation Prompt: F042-Part1 - Email Notification Service & Templates

**Feature ID**: F042-Part1
**Design Document**: `docs/design/F042-Part1-Email-Service-Templates.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: Email Notification Service & Templates (F042-Part1)
**Design Document**: `docs/design/F042-Part1-Email-Service-Templates.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F042-Part1-Email-Service-Templates.md`

**Required Reading**:
- [x] Design document (every section)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [x] `backend/app/services/email_alerting.py` (existing admin email service - reuse SMTP logic)
- [x] `backend/app/models/user_preference.py` (user preferences model)

**Verify Understanding**:
- What is the feature trying to achieve? → Send email notifications to podcast creators when episodes complete or fail
- What modules are affected? → Backend service + email templates (no DB changes, no API endpoints)
- What are the acceptance criteria? → 85%+ test coverage, preference checking, template rendering, SMTP sending
- What are the critical verification points? → Service can be mocked, templates render correctly, preferences respected

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First

**Start with Unit Tests**:

```python
# backend/tests/unit/services/test_email_notification_service.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from backend.app.services.email_notification_service import EmailNotificationService
from backend.app.models.user import User
from backend.app.models.user_preference import UserPreference
from backend.app.models.episode import Episode
from backend.app.models.podcast import Podcast

class TestEmailNotificationServiceInit:
    """Test service initialization"""

    def test_service_initializes_with_default_smtp_config(self, mock_db_session):
        """🔴 RED: Service should initialize with default SMTP config from env"""
        # This test will FAIL because EmailNotificationService doesn't exist yet
        service = EmailNotificationService(db_session=mock_db_session)

        assert service.smtp_host == "localhost"
        assert service.smtp_port == 587
        assert service.enabled is True

    # Write more tests...
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Test should FAIL initially (proves you're testing something)
- Run test: `pytest tests/unit/services/test_email_notification_service.py -v`
- Verify test fails with expected error (e.g., `ImportError: cannot import name 'EmailNotificationService'`)

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass

```python
# backend/app/services/email_notification_service.py
import os
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

logger = structlog.get_logger(__name__)

class EmailNotificationService:
    """Service for sending email notifications to podcast creators"""

    def __init__(
        self,
        db_session: AsyncSession,
        enabled: Optional[bool] = None,
        smtp_host: Optional[str] = None,
        smtp_port: Optional[int] = None,
    ):
        self.db_session = db_session
        self.enabled = enabled if enabled is not None else os.getenv("ENABLE_USER_EMAIL_NOTIFICATIONS", "true").lower() == "true"
        self.smtp_host = smtp_host or os.getenv("SMTP_HOST", "localhost")
        self.smtp_port = smtp_port or int(os.getenv("SMTP_PORT", "587"))

    # Minimal implementation to make test pass
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `pytest tests/unit/services/test_email_notification_service.py -v`
- Verify test passes

---

#### 🔵 REFACTOR Phase: Improve Code Quality

```python
# backend/app/services/email_notification_service.py (refactored)
import os
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

logger = structlog.get_logger(__name__)

class EmailNotificationService:
    """
    Service for sending email notifications to podcast creators.

    Supports sending notifications for:
    - Episode generation complete (with listen link)
    - Episode generation error (with support link)

    Checks user preferences before sending to respect opt-out.
    """

    def __init__(
        self,
        db_session: AsyncSession,
        enabled: Optional[bool] = None,
        smtp_host: Optional[str] = None,
        smtp_port: Optional[int] = None,
        smtp_username: Optional[str] = None,
        smtp_password: Optional[str] = None,
        from_email: Optional[str] = None,
        dashboard_base_url: Optional[str] = None,
    ):
        """
        Initialize Email Notification Service.

        Args:
            db_session: Database session for fetching user/episode data
            enabled: Whether user email notifications are enabled (default: from env)
            smtp_host: SMTP server hostname (default: from env)
            smtp_port: SMTP server port (default: from env)
            smtp_username: SMTP authentication username (default: from env)
            smtp_password: SMTP authentication password (default: from env)
            from_email: Sender email address (default: from env)
            dashboard_base_url: Base URL for dashboard links (default: from env)
        """
        self.db_session = db_session
        self.enabled = enabled if enabled is not None else os.getenv("ENABLE_USER_EMAIL_NOTIFICATIONS", "true").lower() == "true"
        self.smtp_host = smtp_host or os.getenv("SMTP_HOST", "localhost")
        self.smtp_port = smtp_port or int(os.getenv("SMTP_PORT", "587"))
        self.smtp_username = smtp_username or os.getenv("SMTP_USERNAME")
        self.smtp_password = smtp_password or os.getenv("SMTP_PASSWORD")
        self.from_email = from_email or os.getenv("FROM_EMAIL", "noreply@podforger.com")
        self.dashboard_base_url = dashboard_base_url or os.getenv("DASHBOARD_BASE_URL", "http://localhost:3000")

        logger.info(
            "email_notification_service_initialized",
            enabled=self.enabled,
            smtp_host=self.smtp_host,
            smtp_port=self.smtp_port,
            from_email=self.from_email,
        )

    # Add more methods...
```

**Rules**:
- Improve structure, naming, error handling
- Tests must STILL pass after refactoring
- Extract functions, reduce duplication
- Add documentation

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️

**FOR THIS FEATURE**: ✅ **NO DATABASE CHANGES REQUIRED**

This feature uses existing tables:
- `users` (for user email address)
- `user_preferences` (for email opt-in/opt-out flags)
- `episodes` (for episode metadata)
- `podcasts` (for podcast metadata)

**VERIFICATION**:
```bash
# Verify no migration needed
git status alembic/versions/
# Should show no changes
```

---

#### 3.2 API Endpoint Alignment Checklist ⚠️

**FOR THIS FEATURE**: ✅ **NO API ENDPOINTS ADDED**

This feature is internal (service called by worker, not exposed via API).

**VERIFICATION**:
```bash
# Verify no new endpoints added
rg "@router\.(get|post|put|patch|delete)" backend/app/services/email_notification_service.py
# Should return no results (service, not API)
```

---

#### 3.3 Seed Data Checklist ⚠️

**FOR THIS FEATURE**: ✅ **NO SEED DATA REQUIRED**

Email service configured via environment variables, not database config.

---

#### 3.4 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Achieve ≥ 85% test coverage
- [x] Write 50+ unit tests (design doc Section 5.2)
- [x] Write 10+ integration tests (design doc Section 5.3)
- [x] Write 10+ template tests (design doc Section 5.4)
- [x] Test happy path (preference enabled, email sent)
- [x] Test error cases (preference disabled, SMTP failure, missing user)
- [x] Test edge cases (missing preferences, missing episode data)
- [x] No skipped tests

**VERIFICATION**:
```bash
# Run tests with coverage
pytest tests/unit/services/test_email_notification_service.py --cov=backend/app/services/email_notification_service --cov-report=term-missing

# Must show ≥ 85% coverage
```

---

#### 3.5 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] No hardcoded SMTP credentials (use environment variables)
- [x] HTML templates auto-escape variables (Jinja2 default)
- [x] No user-generated content in email body (only DB-sourced titles)
- [x] No executable content in emails (no JavaScript)
- [x] SMTP uses TLS (port 587)
- [x] Run security scan: `bandit -r backend/app/services/email_notification_service.py`

**Example Secure Code**:
```python
# GOOD: Load from environment
smtp_username = os.getenv("SMTP_USERNAME")

# BAD: Hardcoded secret
smtp_username = "hardcoded_user@example.com"  # ❌ NEVER DO THIS
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Create Feature Branch
```bash
git checkout -b feature/F042-part1-email-service
```

#### Step 2: Write Unit Tests (RED Phase)

**Test File 1**: `backend/tests/unit/services/test_email_notification_service.py`

Write tests for:
1. Service initialization (5 tests)
2. Episode complete email - preference checking (10 tests)
3. Episode complete email - template rendering (8 tests)
4. Episode complete email - SMTP sending (7 tests)
5. Episode error email - preference checking (6 tests)
6. Episode error email - template rendering (6 tests)
7. Edge cases & error handling (5 tests)
8. Logging & observability (3 tests)

**Total: 50 unit tests**

Run tests: `pytest tests/unit/services/test_email_notification_service.py -v`
**Expected**: All tests FAIL (service doesn't exist yet)

---

#### Step 3: Write Implementation (GREEN Phase)

**Implementation File**: `backend/app/services/email_notification_service.py`

Implement methods:
1. `__init__()` - Initialize service with SMTP config
2. `send_episode_complete_email()` - Main method for success notifications
3. `send_episode_error_email()` - Main method for error notifications
4. `_check_user_preferences()` - Check if user wants emails
5. `_get_user_and_episode_data()` - Fetch data from database
6. `_render_template()` - Render Jinja2 template
7. `_send_email()` - Send via SMTP

Run tests: `pytest tests/unit/services/test_email_notification_service.py -v`
**Expected**: Tests now PASS

---

#### Step 4: Create Email Templates

**Template 1**: `backend/app/templates/emails/episode_complete.html`
- Copy structure from design doc Section 6.2
- Include all required variables
- Make mobile-responsive

**Template 2**: `backend/app/templates/emails/episode_error.html`
- Copy structure from design doc Section 6.3
- Include all required variables
- Make mobile-responsive

---

#### Step 5: Write Template Tests (RED → GREEN)

**Test File 2**: `backend/tests/unit/templates/test_email_templates.py`

Write tests for:
1. Template file existence (2 tests)
2. Template placeholders (2 tests)
3. Template rendering (2 tests)
4. Mobile responsiveness (1 test)
5. Branding and unsubscribe (3 tests)

**Total: 10 template tests**

Run tests: `pytest tests/unit/templates/test_email_templates.py -v`
**Expected**: Tests PASS after templates created

---

#### Step 6: Write Integration Tests (RED → GREEN)

**Test File 3**: `backend/tests/integration/services/test_email_notification_integration.py`

Write tests for:
1. Database integration (4 tests)
2. SMTP integration (mocked) (3 tests)
3. End-to-end template rendering (3 tests)

**Total: 10 integration tests**

Run tests: `pytest tests/integration/services/test_email_notification_integration.py -v`
**Expected**: Tests PASS with test database

---

#### Step 7: Refactor (BLUE Phase)

- Improve code structure
- Add comprehensive docstrings
- Extract helper functions if needed
- Add structured logging everywhere
- Run tests again: `pytest -v`
- **Expected**: Tests still PASS

---

#### Step 8: Verify Coverage

```bash
# Run all tests with coverage
pytest tests/unit/services/test_email_notification_service.py \
       tests/unit/templates/test_email_templates.py \
       tests/integration/services/test_email_notification_integration.py \
       --cov=backend/app/services/email_notification_service \
       --cov=backend/app/templates/emails \
       --cov-report=term-missing \
       --cov-report=html

# Must show ≥ 85% coverage
```

---

#### Step 9: Run Linting & Type Checking

```bash
# Run Ruff linter
ruff check backend/app/services/email_notification_service.py

# Run MyPy type checker
mypy backend/app/services/email_notification_service.py

# Both must pass with no errors
```

---

#### Step 10: Run Security Scan

```bash
# Run Bandit security scanner
bandit -r backend/app/services/email_notification_service.py

# Must show no HIGH or CRITICAL issues
```

---

#### Step 11: Update Configuration (if needed)

If adding new environment variables, document in:
- `backend/app/core/config.py` (add new settings)
- `.env.example` (add example values)
- Design document already has configuration documented (Section 9)

---

#### Step 12: Commit Code

```bash
git add backend/app/services/email_notification_service.py
git add backend/app/templates/emails/episode_complete.html
git add backend/app/templates/emails/episode_error.html
git add backend/tests/unit/services/test_email_notification_service.py
git add backend/tests/unit/templates/test_email_templates.py
git add backend/tests/integration/services/test_email_notification_integration.py

git commit -m "Implement F042-Part1: Email Notification Service & Templates

- Add EmailNotificationService for user-facing notifications
- Add episode_complete.html template with listen link
- Add episode_error.html template with support link
- Add 50 unit tests for service methods
- Add 10 template tests for rendering
- Add 10 integration tests for database/SMTP
- Achieve 85%+ test coverage
- Service checks user preferences before sending
- Templates are mobile-responsive
- SMTP configuration reused from environment variables

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards

**Type Hints Required**:
```python
async def send_episode_complete_email(
    self,
    user_id: int,
    episode_id: int,
) -> bool:
    """Send episode complete email notification"""
```

**Async/Await**:
```python
# Use async for I/O operations
async def _send_email(self, to_email: str, subject: str, body: str) -> bool:
    async with aiosmtplib.SMTP(hostname=self.smtp_host, port=self.smtp_port) as smtp:
        await smtp.send_message(message)
```

**Error Handling**:
```python
try:
    await self._send_email(...)
except aiosmtplib.SMTPException as e:
    logger.error("smtp_send_failed", error=str(e))
    return False
```

**Logging** (Structured):
```python
logger.info(
    "episode_complete_email_sent",
    user_id=user_id,
    episode_id=episode_id,
    to_email=user.email,
)
```

**Naming**:
- snake_case for functions/variables: `send_episode_complete_email`
- PascalCase for classes: `EmailNotificationService`

**Docstrings** (Google-style):
```python
async def send_episode_complete_email(
    self,
    user_id: int,
    episode_id: int,
) -> bool:
    """
    Send email notification when episode generation completes.

    Checks user preferences before sending. If user has disabled
    episode complete notifications, email is skipped.

    Args:
        user_id: User ID (podcast owner)
        episode_id: Episode ID that completed

    Returns:
        bool: True if email sent or disabled, False if failed

    Raises:
        ValueError: If user or episode not found

    Example:
        >>> service = EmailNotificationService(db_session)
        >>> success = await service.send_episode_complete_email(
        ...     user_id=123,
        ...     episode_id=456,
        ... )
    """
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Hardcode SMTP credentials
- Use string interpolation for SQL queries (not applicable here, but general rule)
- Commit secrets or API keys
- Create endpoints without documenting (not applicable - no endpoints in Part 1)
- Modify database without migration (not applicable - no DB changes)

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F042-Part1-implementation-report.md`

**Report Must Include**:
- What was implemented (summary)
- Files created/modified (list all)
- Test coverage achieved (percentage)
- Any decisions made during implementation
- Any challenges encountered
- Deviations from design document (if any - should be none)
- Next steps (Part 2 integration)

**Template**:
```markdown
# Implementation Report: F042-Part1 - Email Notification Service & Templates

**Feature ID**: F042-Part1
**Implemented By**: AI Developer Agent
**Date**: 2025-11-09
**Status**: COMPLETE

## Summary

Implemented EmailNotificationService for sending user-facing email notifications when podcast episodes complete generation or encounter errors.

## Files Created

**Service**:
- `backend/app/services/email_notification_service.py` (320 lines)

**Templates**:
- `backend/app/templates/emails/episode_complete.html` (95 lines)
- `backend/app/templates/emails/episode_error.html` (105 lines)

**Tests**:
- `backend/tests/unit/services/test_email_notification_service.py` (850 lines, 50 tests)
- `backend/tests/unit/templates/test_email_templates.py` (180 lines, 10 tests)
- `backend/tests/integration/services/test_email_notification_integration.py` (220 lines, 10 tests)

**Total**: 6 new files

## Test Coverage

- **Unit Tests**: 50 tests, 100% pass rate
- **Integration Tests**: 10 tests, 100% pass rate
- **Template Tests**: 10 tests, 100% pass rate
- **Total Coverage**: 87% (target: 85%)

## Verification Results

✅ All tests passing (70/70)
✅ Test coverage 87% (≥ 85%)
✅ No linting errors (ruff check clean)
✅ No type errors (mypy clean)
✅ No security issues (bandit clean)

## Decisions Made

1. **Jinja2 for Templates**: Used Jinja2 for HTML template rendering (standard Python templating)
2. **Default to Sending**: If user preferences missing, default to sending email (opt-out model)
3. **Graceful Failures**: SMTP failures logged but don't raise exceptions (don't block caller)

## Challenges Encountered

None - implementation straightforward.

## Deviations from Design

None - implemented exactly as specified in design document.

## Next Steps

Part 2 (F042-Part2):
- Integrate service into episode generation worker
- Trigger emails on episode status transitions
- Add task queue integration for async email sending
- Write E2E tests for full flow
```

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - `backend/app/services/email_notification_service.py`
   - `backend/app/templates/emails/episode_complete.html`
   - `backend/app/templates/emails/episode_error.html`
   - Test files (70 total tests)

2. **Documentation Updates**:
   - Not applicable (no DB or API changes)

3. **Implementation Report**:
   - File: `docs/reports/F042-Part1-implementation-report.md`
   - Documents what was built and decisions made

4. **Verification Results**:
   - Test results: `pytest --cov` output showing ≥85%
   - Linting results: `ruff check` output (clean)
   - Security scan: `bandit` output (clean)

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (70/70 tests, 100% pass rate)
✅ **Test coverage ≥ 85%**
✅ **No linting errors** (ruff, mypy clean)
✅ **No security issues** (bandit clean)
✅ **Service can be mocked** (for Part 2 testing)
✅ **Templates render correctly** (with all variables)
✅ **Preferences respected** (email skipped if disabled)
✅ **Implementation report complete**

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Document the blocker** in implementation report
2. **Describe what you tried** to resolve it
3. **Ask specific questions** about the blocker
4. **Do not leave broken code** - ensure tests pass for what IS implemented
5. **Mark incomplete parts clearly** in the report

---

## Summary

**Your Task**: Implement F042-Part1 following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Tests before code (TDD mandatory)
- ✅ 85%+ test coverage (70 tests total)
- ✅ No database changes (use existing tables)
- ✅ No API endpoints (internal service)
- ✅ No seed data (env variable config)
- ✅ Security best practices (no hardcoded secrets)
- ✅ Implementation report

**Success = All tests pass + Coverage ≥85% + All checklists complete**

Good luck! 🚀

---

**Prompt End**
