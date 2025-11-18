# F021: Email Verification Enforcement - Implementation Checklist

**Feature ID**: F021
**Feature Name**: Email Verification Enforcement
**Workflow**: Workflow A (Full Pipeline - 9 Phases)
**Estimated Duration**: 2-4 hours (wall-clock time)
**Agent Calls**: 7-10 (depends on failures and auto-fixes)
**Human Checkpoints**: Phase 0 (required), Phase 1 (high risk), Phase 8 (required)

---

## Table of Contents

1. [Overview](#overview)
2. [Prerequisites](#prerequisites)
3. [Phase 0: Task Analysis & Risk Assessment](#phase-0-task-analysis--risk-assessment)
4. [Phase 1: Database Implementation](#phase-1-database-implementation)
5. [Phase 2: Backend Services Implementation](#phase-2-backend-services-implementation)
6. [Phase 3: Backend API Endpoints](#phase-3-backend-api-endpoints)
7. [Phase 4: Frontend Components](#phase-4-frontend-components)
8. [Phase 5: Integration Testing](#phase-5-integration-testing)
9. [Phase 6: Code Review](#phase-6-code-review)
10. [Phase 7: E2E Testing](#phase-7-e2e-testing)
11. [Phase 8: Human Approval & Merge](#phase-8-human-approval--merge)
12. [Rollback Procedures](#rollback-procedures)

---

## Overview

### Feature Description

Implement email verification enforcement to prevent abuse through multiple account creation. Users must verify their email before creating podcasts or generating episodes. Includes secure email change flow with re-verification.

### Implementation Parts

This feature is split into 3 sequential parts with clear dependencies:

```
Part 1: Database Schema & Configuration (Foundation)
    ↓
Part 2: Backend Services & Enforcement (Business Logic)
    ↓
Part 3: Frontend UI & User Experience (User Interface)
```

### Risk Assessment

**Risk Score**: 8/10 (High Risk)

**Risk Factors**:
- ✅ Database schema modifications (2 new tables, 8 config entries)
- ✅ Public API changes (5 new endpoints)
- ✅ Authentication/authorization logic (verification enforcement)
- ✅ External API integration (Brevo email service)
- ✅ Multi-component coordination (Backend + Frontend + Database)
- ✅ Security-sensitive operations (token management, rate limiting)
- ⬜ Payment processing (not applicable)
- ⬜ Data migration (not applicable - new tables only)
- ⬜ Performance-critical code (rate limiting is simple query)
- ⬜ Breaking changes (backward compatible)

**Workflow**: Workflow A REQUIRED (high risk + schema changes + API changes)

---

## Prerequisites

### Documents Required

Before starting implementation, ensure these documents exist and have been reviewed:

- ✅ `docs/design/DD-F021-Part1-Database-Email-Verification.md` (~450 lines)
- ✅ `docs/design/DD-F021-Part2-Backend-Email-Service.md` (~800 lines)
- ✅ `docs/design/DD-F021-Part3-Frontend-Verification-UI.md` (~400 lines)
- ✅ `docs/design/F021-Implementation-Checklist.md` (this document)

### Environment Setup

```bash
# 1. Get Brevo API key (during testing phase)
# Sign up at https://www.brevo.com/ (300 emails/day free tier)
# Navigate to: Settings → SMTP & API → API Keys → Create new key
# Copy key and store securely

# 2. Add to backend/.env
BREVO_API_KEY=your_api_key_here
BREVO_SENDER_EMAIL=noreply@podforger.com
BREVO_SENDER_NAME="PodForger Team"

# 3. Verify environment
cd backend
source venv/bin/activate  # or activate.bat on Windows
python -c "from app.core.config import settings; print(f'Brevo API Key: {settings.BREVO_API_KEY[:10]}...')"

# 4. Install any missing dependencies
pip install httpx  # For Brevo API calls (should already be installed)
```

### Database Access

```bash
# Verify database connection
docker compose exec postgres psql -U podforger -d podforger -c "SELECT version();"

# Verify Alembic is ready
alembic current
alembic history
```

### Testing Environment

```bash
# Backend tests
pytest --version
pytest -v backend/tests/  # Verify existing tests pass

# Frontend tests
cd frontend
npm run test -- --version
npm run type-check
```

---

## Phase 0: Task Analysis & Risk Assessment

**Agent**: Task Analyzer
**Model**: Haiku (cost-effective)
**Duration**: 2-5 minutes
**Human Checkpoint**: ✅ REQUIRED

### Task 0.1: Verify Design Documents

**Goal**: Confirm all design documents are complete and consistent

**Agent Prompt**:
```
You are the Task Analyzer Agent for PodForger.

TASK: Verify completeness of F021 Email Verification Enforcement design documents.

DESIGN DOCUMENTS:
- docs/design/DD-F021-Part1-Database-Email-Verification.md
- docs/design/DD-F021-Part2-Backend-Email-Service.md
- docs/design/DD-F021-Part3-Frontend-Verification-UI.md

VERIFICATION CHECKLIST:
1. Database Schema:
   - [ ] email_verification_events table fully specified
   - [ ] email_change_requests table fully specified
   - [ ] 8 configuration entries defined
   - [ ] Alembic migration script complete
   - [ ] Indexes and constraints defined

2. Backend Services:
   - [ ] BrevoEmailService class specified
   - [ ] EmailVerificationRateLimiter service specified
   - [ ] EmailChangeService specified
   - [ ] @require_verified_email decorator specified
   - [ ] 6 API endpoints defined (request/response schemas)
   - [ ] UserManager integration specified
   - [ ] Security patterns (token handling, rate limiting)

3. Frontend Components:
   - [ ] VerificationBanner component specified
   - [ ] VerificationRequiredModal specified
   - [ ] EmailChangeForm specified
   - [ ] 3 verification pages specified
   - [ ] TanStack Query hooks specified
   - [ ] Error interceptor logic specified

4. Cross-Document Consistency:
   - [ ] Database tables match backend service expectations
   - [ ] API endpoints match frontend hooks
   - [ ] Configuration keys consistent across all documents
   - [ ] Security patterns aligned

OUTPUT: Report on completeness with any gaps or inconsistencies found.
```

**Acceptance Criteria**:
- All design documents exist and are readable
- No gaps or inconsistencies identified
- Database schema matches backend requirements
- API contracts align with frontend expectations

**Dependencies**: None (first task)

**Risk Level**: Low

---

### Task 0.2: Environment & Dependency Check

**Goal**: Verify development environment is ready for implementation

**Manual Steps**:
```bash
# 1. Check Python version and dependencies
python --version  # Should be 3.11+
pip list | grep -E "(fastapi|sqlalchemy|pydantic|pytest|httpx|alembic)"

# 2. Check Node version and frontend dependencies
node --version  # Should be 18+
cd frontend && npm list | grep -E "(next|react|@tanstack/react-query)"

# 3. Verify database is accessible
docker compose ps | grep postgres
docker compose exec postgres psql -U podforger -d podforger -c "SELECT COUNT(*) FROM users;"

# 4. Run existing test suite to ensure baseline
cd backend
pytest --tb=short --no-header -q
cd ../frontend
npm run test
```

**Acceptance Criteria**:
- All dependencies installed
- Database accessible
- Existing tests pass (baseline quality)
- No version conflicts

**Dependencies**: None

**Risk Level**: Low

---

### Task 0.3: Risk Assessment & Workflow Confirmation

**Goal**: Confirm Workflow A is appropriate and identify additional checkpoints

**Agent Prompt**:
```
You are the Task Analyzer Agent for PodForger.

TASK: Assess risk level for F021 Email Verification Enforcement.

RISK FACTORS ANALYSIS:
- Database Changes: 2 new tables (email_verification_events, email_change_requests)
- API Changes: 5 new endpoints + 2 decorator modifications
- External Integration: Brevo email API (new third-party service)
- Security: Email verification tokens, rate limiting, security incident logging
- Multi-Component: Database + Backend + Frontend coordination
- User Impact: Blocks podcast/episode creation for unverified users

CALCULATE RISK SCORE (0-10):
- Database schema: +2 (new tables with foreign keys)
- API changes: +1 (new endpoints, no breaking changes)
- External integration: +2 (new third-party dependency)
- Security-sensitive: +2 (token handling, rate limiting)
- Multi-component: +1 (coordination required)

TOTAL RISK SCORE: 8/10 (High Risk)

WORKFLOW SELECTION:
✅ Workflow A (Full Pipeline) - REQUIRED for:
  - High risk score (8/10)
  - Database schema changes
  - New API endpoints
  - External integration

HUMAN CHECKPOINTS REQUIRED:
1. Phase 0: Task analysis approval (ALWAYS required)
2. Phase 1: Design review before database migration (HIGH RISK)
3. Phase 4: Code review (security-sensitive code)
4. Phase 8: Final approval before merge (ALWAYS required)

OUTPUT: Risk assessment report with workflow confirmation.
```

**Acceptance Criteria**:
- Risk score calculated: 8/10 (High Risk)
- Workflow A confirmed as appropriate
- Human checkpoints identified (Phases 0, 1, 4, 8)
- No blockers to proceeding

**Dependencies**: Tasks 0.1, 0.2 complete

**Risk Level**: Low (just analysis)

---

### Phase 0 Human Checkpoint

**Reviewer**: Technical Lead or Senior Developer

**Review Checklist**:
- [ ] All design documents verified complete and consistent
- [ ] Environment setup verified (Brevo API key NOT YET REQUIRED)
- [ ] Risk assessment reasonable (8/10 High Risk)
- [ ] Workflow A confirmed appropriate
- [ ] Dependencies and execution order clear
- [ ] Team has capacity for 2-4 hour implementation

**Approval Required**: YES (Phase 0 always requires human approval)

**If Approved**: Proceed to Phase 1
**If Rejected**: Address gaps/concerns, re-submit Phase 0

---

## Phase 1: Database Implementation

**Agent**: Backend Implementation Agent (Database focus)
**Model**: Sonnet (complex schema work)
**Duration**: 30-45 minutes
**Human Checkpoint**: ✅ REQUIRED (high risk - schema changes)

### Task 1.1: Create Alembic Migration (TDD Phase: RED)

**Goal**: Write database migration with tests that verify schema correctness

**TDD Approach**: Write migration tests FIRST, then create migration

**Agent Prompt**:
```
You are the Backend Implementation Agent with database expertise.

TASK: Implement F021 Part 1 - Database Schema & Configuration

DESIGN DOCUMENT: docs/design/DD-F021-Part1-Database-Email-Verification.md

IMPLEMENTATION ORDER (TDD):

1. 🔴 RED: Write Migration Tests (tests/migration/test_migration_021.py)

```python
"""
Test migration 021: Email verification tables and configuration
"""
import pytest
from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_migration_021_creates_email_verification_events_table(db_session: AsyncSession):
    """Verify email_verification_events table exists with correct schema"""
    inspector = inspect(db_session.bind)

    # Table should exist
    assert 'email_verification_events' in inspector.get_table_names()

    # Verify columns
    columns = {col['name']: col for col in inspector.get_columns('email_verification_events')}

    assert 'event_id' in columns
    assert columns['event_id']['autoincrement'] is True
    assert columns['event_id']['nullable'] is False

    assert 'user_id' in columns
    assert columns['user_id']['nullable'] is False

    assert 'email_address' in columns
    assert columns['email_address']['type'].length == 255

    assert 'event_type' in columns
    assert 'event_status' in columns
    assert 'created_at' in columns
    assert 'brevo_message_id' in columns
    assert 'brevo_event_data' in columns  # JSONB type


@pytest.mark.asyncio
async def test_migration_021_creates_email_change_requests_table(db_session: AsyncSession):
    """Verify email_change_requests table exists with correct schema"""
    inspector = inspect(db_session.bind)

    assert 'email_change_requests' in inspector.get_table_names()

    columns = {col['name']: col for col in inspector.get_columns('email_change_requests')}

    assert 'request_id' in columns
    assert 'user_id' in columns
    assert 'old_email' in columns
    assert 'new_email' in columns
    assert 'verification_token' in columns
    assert 'cancellation_token' in columns
    assert 'status' in columns
    assert 'expires_at' in columns


@pytest.mark.asyncio
async def test_migration_021_creates_foreign_keys(db_session: AsyncSession):
    """Verify foreign key constraints exist"""
    inspector = inspect(db_session.bind)

    # email_verification_events.user_id → users.user_id
    fks = inspector.get_foreign_keys('email_verification_events')
    user_fk = next((fk for fk in fks if 'user_id' in fk['constrained_columns']), None)
    assert user_fk is not None
    assert user_fk['referred_table'] == 'users'
    assert user_fk['referred_columns'] == ['user_id']
    assert user_fk['options']['ondelete'] == 'CASCADE'

    # email_change_requests.user_id → users.user_id
    fks = inspector.get_foreign_keys('email_change_requests')
    user_fk = next((fk for fk in fks if 'user_id' in fk['constrained_columns']), None)
    assert user_fk is not None
    assert user_fk['referred_table'] == 'users'


@pytest.mark.asyncio
async def test_migration_021_creates_indexes(db_session: AsyncSession):
    """Verify indexes exist for performance"""
    inspector = inspect(db_session.bind)

    # email_verification_events indexes
    indexes = {idx['name']: idx for idx in inspector.get_indexes('email_verification_events')}
    assert 'ix_email_verification_events_user_id' in indexes
    assert 'ix_email_verification_events_email_address' in indexes
    assert 'ix_email_verification_events_created_at' in indexes

    # email_change_requests indexes
    indexes = {idx['name']: idx for idx in inspector.get_indexes('email_change_requests')}
    assert 'ix_email_change_requests_user_id' in indexes
    assert 'ix_email_change_requests_verification_token' in indexes
    assert 'ix_email_change_requests_cancellation_token' in indexes


@pytest.mark.asyncio
async def test_migration_021_creates_unique_constraints(db_session: AsyncSession):
    """Verify unique constraint on pending email change requests"""
    inspector = inspect(db_session.bind)

    constraints = inspector.get_unique_constraints('email_change_requests')

    # Should have unique constraint on (user_id, status) WHERE status = 'pending'
    # Note: Partial unique constraints may not be fully introspectable, verify in migration
    assert len(constraints) > 0


@pytest.mark.asyncio
async def test_migration_021_seeds_configuration(db_session: AsyncSession):
    """Verify configuration entries are seeded"""

    result = await db_session.execute(
        text("SELECT config_key, config_value FROM podforger_config WHERE config_key LIKE 'email_%'")
    )
    config = {row[0]: row[1] for row in result.fetchall()}

    # Verify all 8 configuration keys exist
    assert 'email_verification_rate_limit_per_day' in config
    assert config['email_verification_rate_limit_per_day'] == '5'

    assert 'email_verification_rate_limit_window_hours' in config
    assert config['email_verification_rate_limit_window_hours'] == '24'

    assert 'email_change_rate_limit_per_week' in config
    assert config['email_change_rate_limit_per_week'] == '3'

    assert 'email_verification_token_expiry_hours' in config
    assert config['email_verification_token_expiry_hours'] == '24'

    assert 'email_change_request_expiry_hours' in config
    assert 'email_verification_events_retention_days' in config
    assert 'email_change_requests_retention_days' in config
    assert 'email_verification_max_failures_before_lockout' in config


@pytest.mark.asyncio
async def test_migration_021_downgrade_removes_tables(db_session: AsyncSession):
    """Test that downgrade properly removes all objects"""
    # This test would run migration down, verify tables gone, then re-apply
    # Implementation depends on test framework setup
    pass
```

RUN TESTS (should FAIL - migration doesn't exist yet):
```bash
pytest tests/migration/test_migration_021.py -v
# EXPECTED: All tests fail with "table does not exist"
```

2. 🟢 GREEN: Create Alembic Migration

```bash
cd backend
alembic revision -m "Add email verification tables and configuration"
# Creates: backend/alembic/versions/XXXX_add_email_verification_tables.py
```

Implement migration following DD-F021-Part1 specifications:
- Create email_verification_events table
- Create email_change_requests table
- Create all indexes and constraints
- Seed 8 configuration entries
- Implement downgrade (drop tables, delete config)

RUN TESTS (should PASS):
```bash
pytest tests/migration/test_migration_021.py -v
# EXPECTED: All tests pass
```

3. 🔵 REFACTOR: Optimize Migration

- Add comments explaining complex constraints
- Verify index choices for query patterns
- Ensure downgrade is complete and safe

TESTING REQUIREMENTS:
- Migration applies cleanly: `alembic upgrade head`
- Migration downgrades cleanly: `alembic downgrade -1`
- All migration tests pass
- No schema drift warnings

ACCEPTANCE CRITERIA:
- ✅ Migration tests written and fail initially (RED)
- ✅ Migration implemented and tests pass (GREEN)
- ✅ Migration refactored with comments (REFACTOR)
- ✅ `alembic upgrade head` succeeds
- ✅ `alembic downgrade -1` succeeds
- ✅ Schema matches DD-F021-Part1 exactly
- ✅ All 8 config entries present in database
```

**Acceptance Criteria**:
- Migration file created in `backend/alembic/versions/`
- Migration tests pass (100% coverage of schema)
- `alembic upgrade head` succeeds without errors
- `alembic downgrade -1` succeeds without errors
- Database schema verified with `psql -U podforger -d podforger -c "\dt email_*"`
- Configuration seeded: `SELECT * FROM podforger_config WHERE config_key LIKE 'email_%';`

**Dependencies**: Phase 0 approved

**Risk Level**: HIGH (schema changes are risky)

---

### Task 1.2: Update Database Datamodel Documentation

**Goal**: Update `docs/db_datamodel.md` to reflect new tables

**Manual Steps**:
```bash
# 1. Read current datamodel
cat docs/db_datamodel.md | head -50

# 2. Update table count in header (42 tables → 44 tables)

# 3. Add email_verification_events table documentation
# Insert after users table section

# 4. Add email_change_requests table documentation
# Insert after email_verification_events

# 5. Update configuration section with 8 new email_* keys

# 6. Verify markdown formatting
# Use markdown linter or preview

# 7. Commit with migration in SAME commit
git add docs/db_datamodel.md backend/alembic/versions/XXXX_add_email_verification_tables.py
git commit -m "Add email verification tables and update datamodel

- Add email_verification_events table (track email sending and delivery)
- Add email_change_requests table (manage secure email change flow)
- Add 8 configuration entries for rate limiting and token expiry
- Update db_datamodel.md (42 → 44 tables)

Migration: XXXX_add_email_verification_tables.py"
```

**Acceptance Criteria**:
- `docs/db_datamodel.md` updated with both new tables
- Table count updated in header (44 tables)
- Configuration section includes 8 new keys
- Committed in SAME commit as migration
- Markdown formatting valid

**Dependencies**: Task 1.1 complete

**Risk Level**: Low (documentation only)

---

### Phase 1 Human Checkpoint

**Reviewer**: Technical Lead or Senior Developer with Database Expertise

**Review Checklist**:
- [ ] Migration file reviewed (schema correctness)
- [ ] Migration tests comprehensive (all columns, constraints, indexes)
- [ ] Foreign keys have ON DELETE CASCADE where appropriate
- [ ] Indexes match expected query patterns
- [ ] Configuration defaults reasonable
- [ ] Downgrade migration complete and safe
- [ ] `db_datamodel.md` updated correctly
- [ ] Migration and docs in same commit

**Database Verification**:
```bash
# Apply migration to test database
alembic upgrade head

# Verify schema
psql -U podforger -d podforger -c "\d email_verification_events"
psql -U podforger -d podforger -c "\d email_change_requests"

# Verify configuration
psql -U podforger -d podforger -c "SELECT * FROM podforger_config WHERE config_key LIKE 'email_%';"

# Test downgrade
alembic downgrade -1
alembic upgrade head
```

**Approval Required**: YES (High risk - schema changes)

**If Approved**: Proceed to Phase 2
**If Rejected**: Fix issues, re-test, re-submit for Phase 1 approval

---

## Phase 2: Backend Services Implementation

**Agent**: Backend Implementation Agent
**Model**: Sonnet
**Duration**: 45-60 minutes
**Human Checkpoint**: ⬜ Optional (proceed unless issues)

### Task 2.1: Implement BrevoEmailService (TDD)

**Goal**: Create email sending service with Brevo API integration

**TDD Approach**: Tests → Implementation → Refactor

**Agent Prompt**:
```
You are the Backend Implementation Agent.

TASK: Implement BrevoEmailService following TDD

DESIGN DOCUMENT: docs/design/DD-F021-Part2-Backend-Email-Service.md (Section 2)

1. 🔴 RED: Write Service Tests

File: backend/tests/unit/services/test_brevo_email_service.py

```python
"""
Unit tests for BrevoEmailService

Uses mocked httpx client to avoid real API calls during testing.
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.services.brevo_email_service import BrevoEmailService
from backend.app.core.config import settings


@pytest.fixture
def brevo_service():
    """Fixture for BrevoEmailService instance"""
    return BrevoEmailService()


@pytest.mark.asyncio
async def test_send_verification_email_success(brevo_service, db_session: AsyncSession):
    """Test successful verification email sending"""

    # Mock httpx.AsyncClient.post
    with patch('httpx.AsyncClient.post') as mock_post:
        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_response.json.return_value = {"messageId": "test-message-id-123"}
        mock_post.return_value = mock_response

        # Call service
        result = await brevo_service.send_verification_email(
            user_id=1,
            email="test@example.com",
            verification_url="https://podforger.com/verify?token=abc123",
            db=db_session,
            source_ip="192.168.1.1"
        )

        # Verify API called correctly
        mock_post.assert_called_once()
        call_kwargs = mock_post.call_args[1]
        assert call_kwargs['json']['to'][0]['email'] == "test@example.com"
        assert "verify your email" in call_kwargs['json']['htmlContent'].lower()
        assert "https://podforger.com/verify?token=abc123" in call_kwargs['json']['htmlContent']

        # Verify event logged
        from backend.app.models.email_verification_event import EmailVerificationEvent
        event = await db_session.get(EmailVerificationEvent, 1)  # Assuming first event
        assert event is not None
        assert event.user_id == 1
        assert event.email_address == "test@example.com"
        assert event.event_type == "verification_email_sent"
        assert event.event_status == "success"
        assert event.brevo_message_id == "test-message-id-123"
        assert event.source_ip == "192.168.1.1"

        # Verify return value
        assert result is True


@pytest.mark.asyncio
async def test_send_verification_email_api_failure(brevo_service, db_session: AsyncSession):
    """Test handling of Brevo API failure"""

    with patch('httpx.AsyncClient.post') as mock_post:
        # Simulate API error
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_post.return_value = mock_response

        result = await brevo_service.send_verification_email(
            user_id=1,
            email="test@example.com",
            verification_url="https://podforger.com/verify?token=abc123",
            db=db_session
        )

        # Should return False but not raise exception
        assert result is False

        # Verify failure event logged
        from backend.app.models.email_verification_event import EmailVerificationEvent
        from sqlalchemy import select

        stmt = select(EmailVerificationEvent).where(EmailVerificationEvent.user_id == 1)
        event = (await db_session.execute(stmt)).scalar_one()

        assert event.event_status == "failure"
        assert "500" in event.error_message


@pytest.mark.asyncio
async def test_send_verification_email_network_error(brevo_service, db_session: AsyncSession):
    """Test handling of network errors"""

    with patch('httpx.AsyncClient.post') as mock_post:
        # Simulate network timeout
        import httpx
        mock_post.side_effect = httpx.TimeoutException("Request timeout")

        result = await brevo_service.send_verification_email(
            user_id=1,
            email="test@example.com",
            verification_url="https://podforger.com/verify?token=abc123",
            db=db_session
        )

        assert result is False

        # Verify failure logged
        from backend.app.models.email_verification_event import EmailVerificationEvent
        from sqlalchemy import select

        stmt = select(EmailVerificationEvent).where(EmailVerificationEvent.user_id == 1)
        event = (await db_session.execute(stmt)).scalar_one()

        assert event.event_status == "failure"
        assert "timeout" in event.error_message.lower()


@pytest.mark.asyncio
async def test_send_email_change_verification_success(brevo_service, db_session: AsyncSession):
    """Test sending email change verification to new address"""

    with patch('httpx.AsyncClient.post') as mock_post:
        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_response.json.return_value = {"messageId": "msg-456"}
        mock_post.return_value = mock_response

        result = await brevo_service.send_email_change_verification(
            user_id=2,
            new_email="newemail@example.com",
            verification_url="https://podforger.com/email-change/verify?token=xyz789",
            db=db_session
        )

        assert result is True

        # Verify content mentions email change
        call_kwargs = mock_post.call_args[1]
        html_content = call_kwargs['json']['htmlContent']
        assert "email address change" in html_content.lower()
        assert "newemail@example.com" in html_content


@pytest.mark.asyncio
async def test_send_email_change_notification_success(brevo_service, db_session: AsyncSession):
    """Test sending email change notification to old address"""

    with patch('httpx.AsyncClient.post') as mock_post:
        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_response.json.return_value = {"messageId": "msg-789"}
        mock_post.return_value = mock_response

        result = await brevo_service.send_email_change_notification(
            user_id=2,
            old_email="oldemail@example.com",
            new_email="newemail@example.com",
            cancellation_url="https://podforger.com/email-change/cancel?token=cancel123",
            db=db_session
        )

        assert result is True

        # Verify content has security warning and cancel link
        call_kwargs = mock_post.call_args[1]
        html_content = call_kwargs['json']['htmlContent']
        assert "security" in html_content.lower() or "changed" in html_content.lower()
        assert "cancel" in html_content.lower()
        assert "https://podforger.com/email-change/cancel?token=cancel123" in html_content


@pytest.mark.asyncio
async def test_handle_brevo_webhook_delivered(brevo_service, db_session: AsyncSession):
    """Test processing Brevo webhook for delivered event"""

    webhook_data = {
        "event": "delivered",
        "message-id": "msg-123",
        "email": "user@example.com",
        "date": "2025-11-18 10:30:00",
        "tag": "verification_email"
    }

    # Assume event exists with brevo_message_id = "msg-123"
    from backend.app.models.email_verification_event import EmailVerificationEvent
    event = EmailVerificationEvent(
        user_id=3,
        email_address="user@example.com",
        event_type="verification_email_sent",
        event_status="success",
        brevo_message_id="msg-123"
    )
    db_session.add(event)
    await db_session.commit()

    # Process webhook
    await brevo_service.handle_webhook(webhook_data, db=db_session)

    # Verify event updated
    await db_session.refresh(event)
    assert event.event_status == "delivered"
    assert event.brevo_event_data is not None
    assert event.brevo_event_data['event'] == "delivered"


@pytest.mark.asyncio
async def test_handle_brevo_webhook_bounced(brevo_service, db_session: AsyncSession):
    """Test processing Brevo webhook for bounced email"""

    webhook_data = {
        "event": "hard_bounce",
        "message-id": "msg-456",
        "email": "invalid@example.com",
        "reason": "Mailbox does not exist"
    }

    from backend.app.models.email_verification_event import EmailVerificationEvent
    event = EmailVerificationEvent(
        user_id=4,
        email_address="invalid@example.com",
        event_type="verification_email_sent",
        event_status="success",
        brevo_message_id="msg-456"
    )
    db_session.add(event)
    await db_session.commit()

    await brevo_service.handle_webhook(webhook_data, db=db_session)

    await db_session.refresh(event)
    assert event.event_status == "bounced"
    assert "Mailbox does not exist" in event.error_message
```

RUN TESTS (should FAIL - service doesn't exist):
```bash
pytest backend/tests/unit/services/test_brevo_email_service.py -v
# EXPECTED: ImportError or AttributeError (service not implemented)
```

2. 🟢 GREEN: Implement BrevoEmailService

File: backend/app/services/brevo_email_service.py

Follow DD-F021-Part2 Section 2 specifications exactly:
- BrevoEmailService class
- send_verification_email() method
- send_email_change_verification() method
- send_email_change_notification() method
- handle_webhook() method
- HTML email templates inline
- Event logging to email_verification_events

RUN TESTS (should PASS):
```bash
pytest backend/tests/unit/services/test_brevo_email_service.py -v
# EXPECTED: All tests pass
```

3. 🔵 REFACTOR: Improve Service Quality

- Extract email templates to separate functions
- Add type hints for all parameters
- Add docstrings following Google style
- Add structured logging (structlog)
- Handle edge cases (empty strings, None values)

COVERAGE REQUIREMENT: 80%+ for this service

ACCEPTANCE CRITERIA:
- ✅ All tests pass
- ✅ Coverage ≥ 80%
- ✅ Type hints on all public methods
- ✅ Docstrings complete
- ✅ No TODOs or placeholders
```

**Acceptance Criteria**:
- Service file created: `backend/app/services/brevo_email_service.py`
- Test file created: `backend/tests/unit/services/test_brevo_email_service.py`
- All tests pass
- Coverage ≥ 80% (`pytest --cov=backend/app/services/brevo_email_service.py`)
- Type checking passes (`mypy backend/app/services/brevo_email_service.py`)
- Service handles all error cases gracefully

**Dependencies**: Task 1.1 complete (database tables exist)

**Risk Level**: MEDIUM (external API integration)

---

### Task 2.2: Implement EmailVerificationRateLimiter (TDD)

**Goal**: Implement rate limiting service to prevent abuse

**Agent Prompt**:
```
You are the Backend Implementation Agent.

TASK: Implement EmailVerificationRateLimiter following TDD

DESIGN DOCUMENT: docs/design/DD-F021-Part2-Backend-Email-Service.md (Section 3)

Follow same TDD process as Task 2.1:

1. 🔴 RED: Write rate limiter tests
   - Test check_verification_rate_limit() allows within limit
   - Test check_verification_rate_limit() blocks over limit
   - Test check_email_change_rate_limit() weekly limit
   - Test admin override bypasses limits
   - Test security incident logging when limits exceeded
   - Test different source IPs treated separately

2. 🟢 GREEN: Implement EmailVerificationRateLimiter
   - Query email_verification_events for counts
   - Read limits from podforger_config
   - Log security incidents on violations
   - Handle admin override flag

3. 🔵 REFACTOR: Optimize and document
   - Add query optimization (indexes already exist)
   - Add comprehensive docstrings
   - Add type hints

COVERAGE REQUIREMENT: 85%+ (security-critical code)
```

**Acceptance Criteria**:
- Service: `backend/app/services/email_verification_rate_limiter.py`
- Tests: `backend/tests/unit/services/test_email_verification_rate_limiter.py`
- All tests pass
- Coverage ≥ 85%
- Security incidents logged correctly
- Admin override works

**Dependencies**: Task 2.1 complete

**Risk Level**: MEDIUM (security-sensitive)

---

### Task 2.3: Implement EmailChangeService (TDD)

**Goal**: Implement email change workflow with double verification

**Agent Prompt**:
```
You are the Backend Implementation Agent.

TASK: Implement EmailChangeService following TDD

DESIGN DOCUMENT: docs/design/DD-F021-Part2-Backend-Email-Service.md (Section 4)

Follow TDD process:

1. 🔴 RED: Write email change service tests
   - Test request_email_change() creates record, sends 2 emails
   - Test request_email_change() sets user.is_verified = False
   - Test verify_email_change() updates email, sets is_verified = True
   - Test verify_email_change() fails on expired token
   - Test cancel_email_change() restores verification
   - Test cancel_email_change() logs security incident
   - Test only one pending request per user (unique constraint)

2. 🟢 GREEN: Implement EmailChangeService
   - request_email_change() method
   - verify_email_change() method
   - cancel_email_change() method
   - UUID token generation
   - Expiry checking (24 hours configurable)
   - Integration with BrevoEmailService

3. 🔵 REFACTOR: Optimize
   - Handle race conditions (unique constraint violations)
   - Add comprehensive error messages
   - Add audit logging

COVERAGE REQUIREMENT: 85%+ (security-critical)
```

**Acceptance Criteria**:
- Service: `backend/app/services/email_change_service.py`
- Tests: `backend/tests/unit/services/test_email_change_service.py`
- All tests pass
- Coverage ≥ 85%
- Double verification flow works
- Security incidents logged

**Dependencies**: Tasks 2.1, 2.2 complete

**Risk Level**: HIGH (security-critical, user account access)

---

### Phase 2 Summary

After Phase 2 completion, you should have:

- ✅ BrevoEmailService (email sending)
- ✅ EmailVerificationRateLimiter (abuse prevention)
- ✅ EmailChangeService (secure email change)
- ✅ All unit tests passing (80-85% coverage)
- ✅ Type checking passing
- ✅ No TODOs or placeholders

**Next**: Phase 3 will use these services in API endpoints.

---

## Phase 3: Backend API Endpoints

**Agent**: Backend Implementation Agent
**Model**: Sonnet
**Duration**: 45-60 minutes
**Human Checkpoint**: ⬜ Optional

### Task 3.1: Implement @require_verified_email Decorator (TDD)

**Goal**: Create enforcement decorator to block unverified users

**Agent Prompt**:
```
You are the Backend Implementation Agent.

TASK: Implement @require_verified_email decorator

DESIGN DOCUMENT: docs/design/DD-F021-Part2-Backend-Email-Service.md (Section 5)

1. 🔴 RED: Write decorator tests

File: backend/tests/unit/api/test_verification_decorator.py

```python
import pytest
from fastapi import HTTPException, Depends
from fastapi.testclient import TestClient

from backend.app.api.dependencies import require_verified_email, get_current_active_user
from backend.app.models.user import User


@pytest.fixture
def verified_user():
    """Mock verified user"""
    return User(
        user_id=1,
        email="verified@example.com",
        is_verified=True,
        is_active=True
    )


@pytest.fixture
def unverified_user():
    """Mock unverified user"""
    return User(
        user_id=2,
        email="unverified@example.com",
        is_verified=False,
        is_active=True
    )


def test_require_verified_email_allows_verified_user(verified_user):
    """Verified users should pass through decorator"""
    result = require_verified_email(current_user=verified_user)
    assert result == verified_user


def test_require_verified_email_blocks_unverified_user(unverified_user):
    """Unverified users should get 403 Forbidden"""
    with pytest.raises(HTTPException) as exc_info:
        require_verified_email(current_user=unverified_user)

    assert exc_info.value.status_code == 403
    assert exc_info.value.detail['error'] == 'email_not_verified'
    assert 'verify your email' in exc_info.value.detail['message'].lower()
    assert exc_info.value.detail['action'] == 'resend_verification'
    assert exc_info.value.detail['user_email'] == 'unverified@example.com'
```

RUN TESTS (should FAIL):
```bash
pytest backend/tests/unit/api/test_verification_decorator.py -v
```

2. 🟢 GREEN: Implement Decorator

File: backend/app/api/dependencies.py

```python
from fastapi import HTTPException, Depends
from backend.app.models.user import User
from backend.app.api.dependencies import get_current_active_user


def require_verified_email(
    current_user: User = Depends(get_current_active_user),
) -> User:
    """
    Require that the current user has a verified email address.

    Raises HTTPException 403 if user is not verified.

    Args:
        current_user: Current authenticated user (from get_current_active_user)

    Returns:
        User: The verified user

    Raises:
        HTTPException: 403 Forbidden if user is not verified
    """
    if not current_user.is_verified:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "email_not_verified",
                "message": "Please verify your email address before creating content",
                "action": "resend_verification",
                "user_email": current_user.email,
            }
        )
    return current_user
```

RUN TESTS (should PASS)

3. 🔵 REFACTOR: Add logging

ACCEPTANCE CRITERIA:
- ✅ Decorator implemented in backend/app/api/dependencies.py
- ✅ All tests pass
- ✅ HTTPException has structured error detail
- ✅ Type hints correct
```

**Acceptance Criteria**:
- Decorator exists in `backend/app/api/dependencies.py`
- Tests in `backend/tests/unit/api/test_verification_decorator.py`
- All tests pass
- Error response matches specification (structured detail)

**Dependencies**: Phase 2 complete

**Risk Level**: MEDIUM (blocks user actions)

---

### Task 3.2: Apply Decorator to Podcast/Episode Endpoints

**Goal**: Enforce verification on content creation endpoints

**Agent Prompt**:
```
You are the Backend Implementation Agent.

TASK: Apply @require_verified_email decorator to podcast and episode endpoints

ENDPOINTS TO MODIFY:
1. POST /api/v1/podcasts (create podcast)
2. POST /api/v1/episodes/generate (generate episode)

IMPLEMENTATION:

1. 🔴 RED: Write integration tests

File: backend/tests/integration/api/test_verification_enforcement.py

```python
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.user import User


@pytest.mark.asyncio
async def test_unverified_user_cannot_create_podcast(
    client: AsyncClient,
    unverified_user: User,
    db_session: AsyncSession
):
    """Unverified users should get 403 when creating podcast"""

    # Login as unverified user
    # ... (use existing auth fixtures)

    response = await client.post(
        "/api/v1/podcasts",
        json={
            "name": "Test Podcast",
            "description": "Test Description"
        }
    )

    assert response.status_code == 403
    data = response.json()
    assert data['detail']['error'] == 'email_not_verified'
    assert 'verify' in data['detail']['message'].lower()


@pytest.mark.asyncio
async def test_verified_user_can_create_podcast(
    client: AsyncClient,
    verified_user: User,
    db_session: AsyncSession
):
    """Verified users should successfully create podcast"""

    response = await client.post(
        "/api/v1/podcasts",
        json={
            "name": "Test Podcast",
            "description": "Test Description"
        }
    )

    assert response.status_code == 201
    assert response.json()['name'] == "Test Podcast"


@pytest.mark.asyncio
async def test_unverified_user_cannot_generate_episode(
    client: AsyncClient,
    unverified_user: User,
    sample_podcast
):
    """Unverified users should get 403 when generating episode"""

    response = await client.post(
        "/api/v1/episodes/generate",
        json={
            "podcast_id": sample_podcast.podcast_id,
            "date": "2025-11-18"
        }
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_verified_user_can_generate_episode(
    client: AsyncClient,
    verified_user: User,
    sample_podcast
):
    """Verified users should successfully generate episode"""

    response = await client.post(
        "/api/v1/episodes/generate",
        json={
            "podcast_id": sample_podcast.podcast_id,
            "date": "2025-11-18"
        }
    )

    assert response.status_code == 202  # Accepted (async job)
```

RUN TESTS (should FAIL - decorator not applied yet)

2. 🟢 GREEN: Apply Decorator

File: backend/app/api/v1/podcasts.py

```python
from backend.app.api.dependencies import require_verified_email

# BEFORE:
@router.post("/", response_model=PodcastResponse, status_code=201)
async def create_podcast(
    podcast_in: PodcastCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    ...

# AFTER:
@router.post("/", response_model=PodcastResponse, status_code=201)
async def create_podcast(
    podcast_in: PodcastCreate,
    current_user: User = Depends(require_verified_email),  # CHANGED
    db: AsyncSession = Depends(get_db),
):
    ...
```

File: backend/app/api/v1/episodes.py

```python
# Similar change for POST /episodes/generate
@router.post("/generate", response_model=EpisodeGenerateResponse, status_code=202)
async def generate_episode(
    episode_in: EpisodeGenerateRequest,
    current_user: User = Depends(require_verified_email),  # CHANGED
    db: AsyncSession = Depends(get_db),
):
    ...
```

RUN TESTS (should PASS)

3. 🔵 REFACTOR: Update OpenAPI docs

Add description to endpoint explaining verification requirement.

ACCEPTANCE CRITERIA:
- ✅ Decorator applied to both endpoints
- ✅ Integration tests pass
- ✅ Unverified users get 403
- ✅ Verified users can proceed
- ✅ OpenAPI docs updated
```

**Acceptance Criteria**:
- Decorator applied to POST /api/v1/podcasts
- Decorator applied to POST /api/v1/episodes/generate
- Integration tests pass
- Manual testing: Unverified user gets 403
- Manual testing: Verified user succeeds

**Dependencies**: Task 3.1 complete

**Risk Level**: HIGH (changes production endpoints)

---

### Task 3.3: Implement Resend Verification Endpoint (TDD)

**Goal**: Allow users to request new verification email

**Agent Prompt**:
```
You are the Backend Implementation Agent.

TASK: Implement POST /api/v1/auth/resend-verification endpoint

DESIGN DOCUMENT: docs/design/DD-F021-Part2-Backend-Email-Service.md (Section 6.1)

Follow TDD for new endpoint:

1. 🔴 RED: Write endpoint tests
   - Test successful resend (rate limit not exceeded)
   - Test rate limit exceeded (5 emails/day)
   - Test already verified user (returns 400)
   - Test unauthenticated request (401)

2. 🟢 GREEN: Implement endpoint
   - Check if user already verified (400 Bad Request)
   - Check rate limit (EmailVerificationRateLimiter)
   - Generate new token (FastAPI-Users backend)
   - Send email (BrevoEmailService)
   - Return success message

3. 🔵 REFACTOR: Add structured logging

ENDPOINT SPECIFICATION:
- Method: POST
- Path: /api/v1/auth/resend-verification
- Auth: Required (current user)
- Request: No body
- Response 200: {"message": "Verification email sent", "email": "user@example.com"}
- Response 400: User already verified
- Response 429: Rate limit exceeded
- Response 401: Not authenticated
```

**Acceptance Criteria**:
- Endpoint created in `backend/app/api/v1/auth.py`
- Tests in `backend/tests/integration/api/test_auth_resend.py`
- All tests pass
- Rate limiting works
- Email sent successfully (mocked in tests)

**Dependencies**: Tasks 2.1, 2.2, 3.1 complete

**Risk Level**: MEDIUM

---

### Task 3.4: Implement Email Change Endpoints (TDD)

**Goal**: Create endpoints for email change workflow

**Agent Prompt**:
```
You are the Backend Implementation Agent.

TASK: Implement email change endpoints (3 endpoints)

DESIGN DOCUMENT: docs/design/DD-F021-Part2-Backend-Email-Service.md (Section 6.2-6.4)

ENDPOINTS:
1. POST /api/v1/users/me/change-email (request email change)
2. GET /api/v1/users/email-change/verify/{token} (verify new email)
3. GET /api/v1/users/email-change/cancel/{token} (cancel from old email)

Follow TDD for each endpoint:

1. 🔴 RED: Write tests for all 3 endpoints
   - Request: success, rate limit, duplicate email, invalid format
   - Verify: success, expired token, invalid token, already verified
   - Cancel: success, invalid token, security incident logging

2. 🟢 GREEN: Implement all 3 endpoints
   - Use EmailChangeService
   - Use EmailVerificationRateLimiter (3 changes/week)
   - Return appropriate status codes
   - Handle all error cases

3. 🔵 REFACTOR: Add logging and error handling

COVERAGE: 85%+ (security-critical)
```

**Acceptance Criteria**:
- 3 endpoints implemented in `backend/app/api/v1/users.py`
- Tests in `backend/tests/integration/api/test_email_change.py`
- All tests pass
- Double verification flow works
- Security incidents logged on cancel

**Dependencies**: Tasks 2.1, 2.2, 2.3 complete

**Risk Level**: HIGH (user account security)

---

### Task 3.5: Implement Admin Override Endpoint (TDD)

**Goal**: Allow admins to manually verify users

**Agent Prompt**:
```
You are the Backend Implementation Agent.

TASK: Implement POST /api/v1/admin/users/{id}/verify endpoint

DESIGN DOCUMENT: docs/design/DD-F021-Part2-Backend-Email-Service.md (Section 6.5)

1. 🔴 RED: Write tests
   - Test admin can verify user
   - Test non-admin gets 403
   - Test verification logged to email_verification_events
   - Test already verified user (idempotent)

2. 🟢 GREEN: Implement endpoint
   - Check admin role (use existing is_superuser check)
   - Set user.is_verified = True
   - Log event to email_verification_events (event_type: admin_manual_verification)
   - Return success

3. 🔵 REFACTOR: Add audit logging

SECURITY: Admin-only endpoint, log all uses
```

**Acceptance Criteria**:
- Endpoint in `backend/app/api/v1/admin/users.py`
- Tests in `backend/tests/integration/api/test_admin_verify.py`
- All tests pass
- Only admins can access
- All verifications logged

**Dependencies**: Phase 2 complete

**Risk Level**: MEDIUM (admin-only, well-defined)

---

### Task 3.6: Implement Brevo Webhook Endpoint

**Goal**: Handle webhook callbacks from Brevo for email delivery status

**Agent Prompt**:
```
You are the Backend Implementation Agent.

TASK: Implement POST /api/v1/webhooks/brevo endpoint

DESIGN DOCUMENT: docs/design/DD-F021-Part2-Backend-Email-Service.md (Section 6.6)

1. 🔴 RED: Write tests
   - Test delivered event updates email_verification_events
   - Test bounced event marks as bounced
   - Test opened event (optional tracking)
   - Test invalid signature (if Brevo signature verification implemented)
   - Test unknown message ID (ignore gracefully)

2. 🟢 GREEN: Implement endpoint
   - Parse webhook JSON
   - Call BrevoEmailService.handle_webhook()
   - Update email_verification_events.event_status
   - Return 200 OK (Brevo expects 2xx)

3. 🔵 REFACTOR: Add webhook signature verification (optional, Phase 2)

SECURITY: Validate webhook is from Brevo (signature or IP whitelist)
```

**Acceptance Criteria**:
- Endpoint in `backend/app/api/v1/webhooks.py`
- Tests in `backend/tests/integration/api/test_brevo_webhook.py`
- All tests pass
- Events updated correctly
- Always returns 200 OK (even on errors, to avoid Brevo retries)

**Dependencies**: Task 2.1 complete

**Risk Level**: LOW (read-only, updates non-critical status)

---

### Phase 3 Summary

After Phase 3 completion, you should have:

- ✅ @require_verified_email decorator
- ✅ Decorator applied to podcast/episode endpoints
- ✅ POST /api/v1/auth/resend-verification
- ✅ POST /api/v1/users/me/change-email
- ✅ GET /api/v1/users/email-change/verify/{token}
- ✅ GET /api/v1/users/email-change/cancel/{token}
- ✅ POST /api/v1/admin/users/{id}/verify
- ✅ POST /api/v1/webhooks/brevo
- ✅ All integration tests passing (85%+ coverage)

**Backend Complete**: Ready for frontend integration.

---

## Phase 4: Frontend Components

**Agent**: Frontend Implementation Agent
**Model**: Sonnet
**Duration**: 45-60 minutes
**Human Checkpoint**: ⬜ Optional

### Task 4.1: Create VerificationBanner Component (TDD)

**Goal**: Persistent banner for unverified users

**Agent Prompt**:
```
You are the Frontend Implementation Agent.

TASK: Implement VerificationBanner component

DESIGN DOCUMENT: docs/design/DD-F021-Part3-Frontend-Verification-UI.md (Section 2.1)

1. 🔴 RED: Write component tests

File: frontend/tests/components/auth/VerificationBanner.test.tsx

```typescript
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { VerificationBanner } from '@/components/auth/VerificationBanner'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

const queryClient = new QueryClient()

const wrapper = ({ children }: { children: React.ReactNode }) => (
  <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
)

describe('VerificationBanner', () => {
  it('renders banner with email address', () => {
    render(<VerificationBanner />, { wrapper })

    expect(screen.getByText(/verify your email/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /resend/i })).toBeInTheDocument()
  })

  it('shows cooldown timer after resend', async () => {
    render(<VerificationBanner />, { wrapper })

    const resendButton = screen.getByRole('button', { name: /resend/i })
    fireEvent.click(resendButton)

    await waitFor(() => {
      expect(screen.getByText(/60/)).toBeInTheDocument()
    })

    expect(resendButton).toBeDisabled()
  })

  it('can be dismissed for session', () => {
    render(<VerificationBanner />, { wrapper })

    const dismissButton = screen.getByRole('button', { name: /dismiss/i })
    fireEvent.click(dismissButton)

    expect(screen.queryByText(/verify your email/i)).not.toBeInTheDocument()
  })

  it('shows error toast on resend failure', async () => {
    // Mock API failure
    // ... test error handling
  })
})
```

RUN TESTS (should FAIL)

2. 🟢 GREEN: Implement VerificationBanner

File: frontend/components/auth/VerificationBanner.tsx

Follow DD-F021-Part3 Section 2.1 exactly:
- Use shadcn/ui Alert component
- Resend button with useResendVerificationEmail hook
- 60-second cooldown timer
- Dismissible (sessionStorage)
- Toast notifications

RUN TESTS (should PASS)

3. 🔵 REFACTOR: Improve accessibility
   - Add ARIA labels
   - Keyboard navigation
   - Screen reader announcements

ACCESSIBILITY: WCAG 2.1 AA compliant
```

**Acceptance Criteria**:
- Component: `frontend/components/auth/VerificationBanner.tsx`
- Tests: `frontend/tests/components/auth/VerificationBanner.test.tsx`
- All tests pass
- Dismissible works (sessionStorage)
- Cooldown timer works
- WCAG 2.1 AA compliant

**Dependencies**: Phase 3 complete (backend endpoints exist)

**Risk Level**: LOW (UI only, no security impact)

---

### Task 4.2: Create VerificationRequiredModal Component (TDD)

**Goal**: Modal shown when unverified user tries to create content

**Agent Prompt**:
```
You are the Frontend Implementation Agent.

TASK: Implement VerificationRequiredModal component

DESIGN DOCUMENT: docs/design/DD-F021-Part3-Frontend-Verification-UI.md (Section 2.2)

Follow TDD:
1. 🔴 RED: Write component tests
   - Renders when isOpen=true
   - Displays user email
   - Resend button works
   - Close button works
   - Shows link to settings

2. 🟢 GREEN: Implement modal
   - Use shadcn/ui Dialog component
   - useResendVerificationEmail hook
   - Controlled open state
   - Toast notifications

3. 🔵 REFACTOR: Accessibility
   - Focus trap
   - Escape key closes
   - Focus management
```

**Acceptance Criteria**:
- Component: `frontend/components/auth/VerificationRequiredModal.tsx`
- Tests pass
- Modal triggered by 403 error (see Task 4.4)
- WCAG compliant

**Dependencies**: Phase 3 complete

**Risk Level**: LOW

---

### Task 4.3: Create EmailChangeForm Component (TDD)

**Goal**: Form for changing email address

**Agent Prompt**:
```
You are the Frontend Implementation Agent.

TASK: Implement EmailChangeForm component

DESIGN DOCUMENT: docs/design/DD-F021-Part3-Frontend-Verification-UI.md (Section 2.3)

Follow TDD:
1. 🔴 RED: Write form tests
   - Validates email format (Zod schema)
   - Shows confirmation modal
   - Handles rate limit errors
   - Shows success toast
   - Disables submit during loading

2. 🟢 GREEN: Implement form
   - Use react-hook-form + Zod
   - shadcn/ui Form components
   - useRequestEmailChange hook
   - Confirmation modal

3. 🔵 REFACTOR: UX improvements
   - Loading states
   - Error messages
   - Email format hints
```

**Acceptance Criteria**:
- Component: `frontend/components/settings/EmailChangeForm.tsx`
- Tests pass
- Email validation works
- Confirmation modal shown
- Rate limit errors handled

**Dependencies**: Phase 3 complete

**Risk Level**: MEDIUM (user account change)

---

### Task 4.4: Implement API Error Interceptor

**Goal**: Catch 403 email_not_verified errors and show modal

**Agent Prompt**:
```
You are the Frontend Implementation Agent.

TASK: Implement error interceptor for verification enforcement

DESIGN DOCUMENT: docs/design/DD-F021-Part3-Frontend-Verification-UI.md (Section 3)

1. Modify API client interceptor

File: frontend/lib/api/client.ts

```typescript
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (
      error.response?.status === 403 &&
      error.response?.data?.detail?.error === 'email_not_verified'
    ) {
      // Dispatch custom event to show modal
      window.dispatchEvent(
        new CustomEvent('show-verification-modal', {
          detail: { userEmail: error.response.data.detail.user_email },
        })
      )
    }
    return Promise.reject(error)
  }
)
```

2. Add event listener in root layout

File: frontend/app/layout.tsx

Listen for 'show-verification-modal' event and set modal state.

3. Test interceptor
   - Mock 403 response
   - Verify event dispatched
   - Verify modal shown
```

**Acceptance Criteria**:
- Interceptor added to `frontend/lib/api/client.ts`
- Event listener in layout
- Modal shows on 403 email_not_verified
- Tests pass

**Dependencies**: Tasks 4.2 complete

**Risk Level**: MEDIUM (affects all API calls)

---

### Task 4.5: Create Verification Pages

**Goal**: Create 3 Next.js pages for verification flows

**Agent Prompt**:
```
You are the Frontend Implementation Agent.

TASK: Create 3 verification pages

DESIGN DOCUMENT: docs/design/DD-F021-Part3-Frontend-Verification-UI.md (Section 4)

PAGES TO CREATE:

1. /auth/verify
   - Parse token from query params
   - Call FastAPI-Users verify endpoint
   - Show success/error message
   - Redirect to dashboard on success

2. /email-change/verify/[token]
   - Parse token from dynamic route
   - Call GET /api/v1/users/email-change/verify/{token}
   - Show success message
   - Redirect to settings

3. /email-change/cancel/[token]
   - Parse token from dynamic route
   - Call GET /api/v1/users/email-change/cancel/{token}
   - Show security warning
   - Redirect to settings

Follow Next.js 16 App Router patterns:
- Server components where possible
- Loading states
- Error boundaries
- SEO metadata
```

**Acceptance Criteria**:
- Page: `frontend/app/(auth)/auth/verify/page.tsx`
- Page: `frontend/app/(auth)/email-change/verify/[token]/page.tsx`
- Page: `frontend/app/(auth)/email-change/cancel/[token]/page.tsx`
- All pages functional
- Success/error states handled
- Redirects work

**Dependencies**: Phase 3 complete

**Risk Level**: LOW (read-only pages)

---

### Task 4.6: Create TanStack Query Hooks

**Goal**: Create React Query hooks for API integration

**Agent Prompt**:
```
You are the Frontend Implementation Agent.

TASK: Create TanStack Query hooks for email verification APIs

DESIGN DOCUMENT: docs/design/DD-F021-Part3-Frontend-Verification-UI.md (Section 5)

HOOKS TO CREATE:

File: frontend/lib/api/hooks/useAuth.ts

```typescript
export function useResendVerificationEmail() {
  return useMutation({
    mutationFn: async () => {
      const response = await apiClient.post('/api/v1/auth/resend-verification')
      return response.data
    },
    onSuccess: () => {
      toast.success('Verification email sent!')
    },
    onError: (error) => {
      if (error.response?.status === 429) {
        toast.error('Rate limit exceeded. Please try again later.')
      } else {
        toast.error('Failed to send verification email.')
      }
    },
  })
}
```

File: frontend/lib/api/hooks/useUsers.ts

```typescript
export function useRequestEmailChange() { ... }
export function useVerifyEmailChange() { ... }
export function useCancelEmailChange() { ... }
```

Write tests for all hooks.
```

**Acceptance Criteria**:
- Hooks in `frontend/lib/api/hooks/useAuth.ts`
- Hooks in `frontend/lib/api/hooks/useUsers.ts`
- Tests pass
- Error handling works
- Toast notifications work

**Dependencies**: Phase 3 complete

**Risk Level**: LOW (utility functions)

---

### Task 4.7: Admin Manual Verification UI

**Goal**: Add manual verification button to admin user detail page

**Agent Prompt**:
```
You are the Frontend Implementation Agent.

TASK: Add manual verification button to admin panel

DESIGN DOCUMENT: docs/design/DD-F021-Part3-Frontend-Verification-UI.md (Section 6)

1. Find admin user detail page (likely /admin/users/[id])

2. Add verification section:
   - Show is_verified status (badge)
   - If not verified: "Manually Verify" button
   - Confirmation dialog before verification
   - Call POST /api/v1/admin/users/{id}/verify
   - Show success toast

3. Only show to admin users (is_superuser check)

4. Write tests for button visibility and functionality
```

**Acceptance Criteria**:
- Button added to admin user page
- Confirmation dialog works
- API call succeeds
- Only visible to admins
- Tests pass

**Dependencies**: Task 3.5 complete

**Risk Level**: LOW (admin-only)

---

### Phase 4 Summary

After Phase 4 completion, you should have:

- ✅ VerificationBanner component
- ✅ VerificationRequiredModal component
- ✅ EmailChangeForm component
- ✅ API error interceptor
- ✅ 3 verification pages
- ✅ TanStack Query hooks
- ✅ Admin manual verification UI
- ✅ All frontend tests passing

**Frontend Complete**: Ready for E2E testing.

---

## Phase 5: Integration Testing

**Agent**: Test Impact Analyzer Agent
**Model**: Sonnet
**Duration**: 20-30 minutes
**Human Checkpoint**: ⬜ Optional

### Task 5.1: Run Full Test Suite

**Goal**: Verify all tests pass with new code

**Manual Steps**:
```bash
# Backend tests
cd backend
pytest -v --cov=backend/app --cov-report=term-missing

# Expected: All tests pass, coverage ≥ 80%

# Frontend tests
cd frontend
npm run test

# Expected: All tests pass

# Type checking
cd backend
mypy backend/app

cd frontend
npm run type-check

# Expected: No type errors
```

**Acceptance Criteria**:
- All backend tests pass
- Backend coverage ≥ 80%
- All frontend tests pass
- No type errors (backend or frontend)

**Dependencies**: Phases 1-4 complete

**Risk Level**: LOW (just verification)

---

### Task 5.2: Manual Integration Testing

**Goal**: Manually test the complete user flow

**Test Scenarios**:

**Scenario 1: New User Registration**
```
1. Register new user
2. Verify email_verification_events has "verification_email_sent" record
3. Check email (or logs) for verification link
4. Click verification link
5. Verify user.is_verified = True
6. Verify email_verification_events has "verification_completed" record
```

**Scenario 2: Unverified User Blocked**
```
1. Register new user (do NOT verify)
2. Try to create podcast → Should get 403 error + modal
3. Try to generate episode → Should get 403 error
4. Verify VerificationBanner shows in UI
5. Click "Resend" → Check rate limiting works
```

**Scenario 3: Email Change Flow**
```
1. Login as verified user
2. Go to settings, request email change
3. Verify email_change_requests record created
4. Verify 2 emails sent (new email + old email)
5. Verify user.is_verified = False immediately
6. Try to create podcast → Should get 403
7. Click verify link in new email
8. Verify email changed and is_verified = True
9. Verify can now create podcast
```

**Scenario 4: Email Change Cancellation**
```
1-5. Same as Scenario 3
6. Click cancel link in old email
7. Verify email change cancelled
8. Verify is_verified = True (restored)
9. Verify security_incidents has cancellation record
```

**Scenario 5: Rate Limiting**
```
1. Login as unverified user
2. Click "Resend" 5 times quickly
3. 6th attempt should get 429 error
4. Verify security_incidents logged
```

**Scenario 6: Admin Override**
```
1. Login as admin
2. Go to user detail page
3. Click "Manually Verify"
4. Confirm action
5. Verify user.is_verified = True
6. Verify email_verification_events has admin_manual_verification event
```

**Documentation**:
Create test report documenting all scenarios and outcomes.

**Acceptance Criteria**:
- All 6 scenarios pass
- No unexpected errors
- UI behaves as specified
- Data logged correctly

**Dependencies**: Phase 4 complete

**Risk Level**: LOW (manual testing)

---

## Phase 6: Code Review

**Agent**: Code Reviewer Agent
**Model**: Sonnet
**Duration**: 30-45 minutes
**Human Checkpoint**: ✅ REQUIRED (security-sensitive code)

### Task 6.1: Automated Code Review

**Goal**: Run automated code quality checks

**Agent Prompt**:
```
You are the Code Reviewer Agent.

TASK: Perform automated code review for F021 Email Verification Enforcement

FILES TO REVIEW:
- backend/alembic/versions/*_add_email_verification_tables.py
- backend/app/services/brevo_email_service.py
- backend/app/services/email_verification_rate_limiter.py
- backend/app/services/email_change_service.py
- backend/app/api/dependencies.py (require_verified_email)
- backend/app/api/v1/auth.py (resend endpoint)
- backend/app/api/v1/users.py (email change endpoints)
- backend/app/api/v1/admin/users.py (manual verify)
- backend/app/api/v1/webhooks.py (Brevo webhook)
- frontend/components/auth/* (all components)
- frontend/app/(auth)/* (all pages)

AUTOMATED CHECKS:

1. **Security Review** (CRITICAL):
   - [ ] No hardcoded secrets or API keys
   - [ ] Email verification tokens are cryptographically secure (UUID v4)
   - [ ] Rate limiting implemented correctly
   - [ ] SQL injection prevented (SQLAlchemy parameterized queries)
   - [ ] XSS prevented (React auto-escaping, no dangerouslySetInnerHTML)
   - [ ] CSRF protection (FastAPI built-in)
   - [ ] Input validation (Pydantic for backend, Zod for frontend)
   - [ ] Email address validation (format + existence)
   - [ ] Token expiry checked (24 hours configurable)
   - [ ] Security incidents logged

2. **Code Quality**:
   - [ ] Type hints on all Python functions
   - [ ] TypeScript strict mode (no any types)
   - [ ] Docstrings on all public functions
   - [ ] No TODOs or placeholders
   - [ ] Error handling comprehensive
   - [ ] Logging structured (structlog)
   - [ ] No code duplication

3. **Testing**:
   - [ ] Test coverage ≥ 80% (backend)
   - [ ] All critical paths tested
   - [ ] Error cases tested
   - [ ] Edge cases covered
   - [ ] Integration tests exist
   - [ ] Frontend component tests exist

4. **Performance**:
   - [ ] Database queries optimized (indexes used)
   - [ ] No N+1 query problems
   - [ ] Async/await used correctly
   - [ ] Email sending non-blocking

5. **Architecture**:
   - [ ] Follows project patterns
   - [ ] Separation of concerns
   - [ ] DRY principle
   - [ ] SOLID principles
   - [ ] No tight coupling

OUTPUT: Comprehensive code review report with findings categorized by severity.
```

**Acceptance Criteria**:
- Code review report generated
- All CRITICAL issues resolved
- All HIGH issues resolved or documented
- MEDIUM/LOW issues tracked

**Dependencies**: Phase 5 complete

**Risk Level**: LOW (review only)

---

### Phase 6 Human Checkpoint

**Reviewer**: Senior Developer or Security Expert

**Review Focus**:
- Security patterns (token handling, rate limiting)
- Database schema correctness
- API contract compliance
- Error handling completeness
- Test coverage adequacy

**Approval Required**: YES (security-sensitive code)

**If Approved**: Proceed to Phase 7
**If Rejected**: Address issues, re-submit for review

---

## Phase 7: E2E Testing

**Agent**: Integration Fixer Agent (if failures)
**Model**: Sonnet
**Duration**: 30-45 minutes
**Human Checkpoint**: ⬜ Optional

### Task 7.1: Write Playwright E2E Tests

**Goal**: Create end-to-end tests for complete user flows

**Agent Prompt**:
```
You are the Frontend Implementation Agent (E2E focus).

TASK: Write Playwright E2E tests for email verification flows

DESIGN DOCUMENT: docs/design/DD-F021-Part3-Frontend-Verification-UI.md (Section 7)

E2E TESTS TO CREATE:

File: frontend/tests/e2e/email-verification.spec.ts

```typescript
import { test, expect } from '@playwright/test'

test.describe('Email Verification Enforcement', () => {
  test('unverified user sees banner and cannot create podcast', async ({ page }) => {
    // Register new user (or login as unverified fixture)
    await page.goto('/auth/register')
    await page.fill('[name="email"]', 'unverified@test.com')
    await page.fill('[name="password"]', 'Test123!')
    await page.click('button[type="submit"]')

    // Should see verification banner
    await expect(page.getByText(/verify your email/i)).toBeVisible()

    // Try to create podcast
    await page.goto('/podcasts/create')

    // Should see verification modal
    await expect(page.getByRole('dialog')).toBeVisible()
    await expect(page.getByText(/verify your email/i)).toBeVisible()

    // Podcast creation should be blocked
    await expect(page.getByRole('button', { name: /create podcast/i })).toBeDisabled()
  })

  test('verified user can create podcast', async ({ page }) => {
    // Login as verified user
    await page.goto('/auth/login')
    await page.fill('[name="email"]', 'verified@test.com')
    await page.fill('[name="password"]', 'Test123!')
    await page.click('button[type="submit"]')

    // Should NOT see verification banner
    await expect(page.getByText(/verify your email/i)).not.toBeVisible()

    // Can create podcast
    await page.goto('/podcasts/create')
    await page.fill('[name="name"]', 'E2E Test Podcast')
    await page.fill('[name="description"]', 'E2E Test Description')
    await page.click('button[type="submit"]')

    // Should succeed
    await expect(page.getByText(/podcast created/i)).toBeVisible()
  })

  test('resend verification email with cooldown', async ({ page }) => {
    // Login as unverified user
    await page.goto('/auth/login')
    await page.fill('[name="email"]', 'unverified@test.com')
    await page.fill('[name="password"]', 'Test123!')
    await page.click('button[type="submit"]')

    // Click resend on banner
    await page.click('button:has-text("Resend")')

    // Should show success toast
    await expect(page.getByText(/verification email sent/i)).toBeVisible()

    // Resend button should be disabled with timer
    const resendButton = page.getByRole('button', { name: /resend/i })
    await expect(resendButton).toBeDisabled()
    await expect(page.getByText(/60/)).toBeVisible()
  })

  test('email change flow completes successfully', async ({ page }) => {
    // Login as verified user
    await page.goto('/auth/login')
    await page.fill('[name="email"]', 'verified@test.com')
    await page.fill('[name="password"]', 'Test123!')
    await page.click('button[type="submit"]')

    // Go to settings
    await page.goto('/settings')

    // Request email change
    await page.fill('[name="newEmail"]', 'newemail@test.com')
    await page.click('button:has-text("Change Email")')

    // Confirm in modal
    await page.click('button:has-text("Confirm")')

    // Should show success message
    await expect(page.getByText(/verification email sent/i)).toBeVisible()

    // Should now be unverified
    await page.goto('/podcasts/create')
    await expect(page.getByRole('dialog')).toBeVisible()  // Verification modal
  })
})
```

RUN TESTS:
```bash
cd frontend
npx playwright test tests/e2e/email-verification.spec.ts
```

ACCEPTANCE CRITERIA:
- ✅ All E2E tests pass
- ✅ Tests cover happy path and error cases
- ✅ Tests run in CI/CD pipeline
- ✅ Screenshots captured on failures
```

**Acceptance Criteria**:
- E2E tests created in `frontend/tests/e2e/`
- All tests pass
- Tests cover main user flows
- Tests automated in CI/CD

**Dependencies**: Phase 6 approved

**Risk Level**: LOW (testing only)

---

### Task 7.2: Fix Any E2E Failures (if needed)

**Goal**: Address any issues found during E2E testing

**Agent Prompt** (if failures occur):
```
You are the Integration Fixer Agent.

TASK: Fix E2E test failures for F021

E2E TEST FAILURES:
[List failures from Task 7.1]

INVESTIGATION PROCESS:
1. Review test failure logs
2. Reproduce issue manually
3. Identify root cause (frontend, backend, or integration)
4. Implement fix following TDD
5. Re-run E2E tests
6. Maximum 2 fix attempts (escalate if still failing)

ACCEPTANCE CRITERIA:
- All E2E tests pass
- Root cause documented
- Fix follows project patterns
```

**Acceptance Criteria**:
- All E2E tests passing
- Fixes documented
- No regressions

**Dependencies**: Task 7.1 reveals failures

**Risk Level**: MEDIUM (fixing production code)

---

## Phase 8: Human Approval & Merge

**Agent**: N/A (human-only phase)
**Duration**: 5-30 minutes
**Human Checkpoint**: ✅ REQUIRED (ALWAYS)

### Task 8.1: Create Pull Request

**Goal**: Create comprehensive PR for review

**Manual Steps**:
```bash
# 1. Ensure all changes committed
git status

# 2. Create feature branch (if not already on one)
git checkout -b feature/F021-email-verification-enforcement

# 3. Push to remote
git push -u origin feature/F021-email-verification-enforcement

# 4. Create PR using GitHub CLI
gh pr create --title "F021: Email Verification Enforcement" --body "$(cat <<'EOF'
## Summary

Implements email verification enforcement to prevent abuse through multiple account creation.

**User Story**: Users must verify their email before creating podcasts or generating episodes. Includes secure email change flow with re-verification.

## Changes

### Database (Part 1)
- ✅ Add `email_verification_events` table (track email sending and delivery)
- ✅ Add `email_change_requests` table (manage secure email change flow)
- ✅ Add 8 configuration entries (rate limits, token expiry)
- ✅ Alembic migration: `XXXX_add_email_verification_tables.py`
- ✅ Update `db_datamodel.md` (42 → 44 tables)

### Backend (Part 2 & 3)
- ✅ BrevoEmailService (Brevo API integration with HTML templates)
- ✅ EmailVerificationRateLimiter (5 emails/day, configurable)
- ✅ EmailChangeService (double verification flow)
- ✅ @require_verified_email decorator
- ✅ POST /api/v1/auth/resend-verification
- ✅ POST /api/v1/users/me/change-email
- ✅ GET /api/v1/users/email-change/verify/{token}
- ✅ GET /api/v1/users/email-change/cancel/{token}
- ✅ POST /api/v1/admin/users/{id}/verify
- ✅ POST /api/v1/webhooks/brevo
- ✅ Applied decorator to POST /api/v1/podcasts and POST /api/v1/episodes/generate

### Frontend (Part 3)
- ✅ VerificationBanner component (persistent, dismissible)
- ✅ VerificationRequiredModal component (on 403 error)
- ✅ EmailChangeForm component (settings page)
- ✅ API error interceptor (catch verification errors)
- ✅ 3 verification pages (/auth/verify, /email-change/verify, /email-change/cancel)
- ✅ TanStack Query hooks (useResendVerificationEmail, useRequestEmailChange, etc.)
- ✅ Admin manual verification UI

## Testing

### Backend Tests
- ✅ Migration tests (100% schema coverage)
- ✅ Service unit tests (80-85% coverage)
- ✅ API integration tests (85% coverage)
- ✅ All tests passing: `pytest -v --cov=backend/app`

### Frontend Tests
- ✅ Component tests (React Testing Library)
- ✅ E2E tests (Playwright)
- ✅ All tests passing: `npm run test`

### Manual Testing
- ✅ New user registration → verification required
- ✅ Unverified user blocked from creating content → 403 error + modal
- ✅ Email change flow → double verification works
- ✅ Email change cancellation → security incident logged
- ✅ Rate limiting → 5 emails/day enforced
- ✅ Admin override → manual verification works

## Security Considerations

- ✅ Cryptographically secure tokens (UUID v4)
- ✅ Rate limiting to prevent abuse (5 emails/day, 3 email changes/week)
- ✅ Security incident logging (rate limit violations, cancellations)
- ✅ Token expiry (24 hours, configurable)
- ✅ Input validation (Pydantic + Zod)
- ✅ No hardcoded secrets (Brevo API key in environment)
- ✅ Email verification before content creation
- ✅ Double verification for email changes (verify new + notify old)

## Performance Impact

- ✅ Database indexes on frequently queried columns
- ✅ Async email sending (non-blocking)
- ✅ Rate limit queries optimized
- ✅ No N+1 query problems

## Deployment Checklist

- [ ] Set BREVO_API_KEY in production environment
- [ ] Set BREVO_SENDER_EMAIL in production environment
- [ ] Set BREVO_SENDER_NAME in production environment
- [ ] Run migration: `alembic upgrade head`
- [ ] Verify configuration seeded (8 email_* keys in podforger_config)
- [ ] Configure Brevo webhook URL: https://podforger.com/api/v1/webhooks/brevo
- [ ] Test email sending in production (manual verification)
- [ ] Monitor email_verification_events for delivery status

## Rollback Plan

If issues arise post-deployment:

1. **Disable Verification Enforcement** (IMMEDIATE):
   ```sql
   -- Temporarily verify all users
   UPDATE users SET is_verified = TRUE WHERE is_verified = FALSE;
   ```

2. **Rollback Migration** (if needed):
   ```bash
   alembic downgrade -1
   ```

3. **Revert Code** (if needed):
   ```bash
   git revert <commit-sha>
   git push
   ```

## Documentation

- ✅ DD-F021-Part1-Database-Email-Verification.md (~450 lines)
- ✅ DD-F021-Part2-Backend-Email-Service.md (~800 lines)
- ✅ DD-F021-Part3-Frontend-Verification-UI.md (~400 lines)
- ✅ F021-Implementation-Checklist.md (this document)
- ✅ db_datamodel.md updated (includes new tables)

## Risk Assessment

**Risk Score**: 8/10 (High Risk - requires thorough review)

**Risk Factors**:
- Database schema changes ✅ Mitigated (comprehensive tests, downgrade available)
- API changes ✅ Mitigated (backward compatible, no breaking changes)
- External integration ✅ Mitigated (error handling, fallback logging)
- Security-sensitive ✅ Mitigated (comprehensive security review, audit logging)
- Multi-component ✅ Mitigated (integration tests, E2E tests)

## Review Checklist

- [ ] Code review passed (security-focused)
- [ ] All tests passing (backend + frontend)
- [ ] Migration tested (upgrade + downgrade)
- [ ] Security review passed
- [ ] Documentation complete
- [ ] Environment variables documented
- [ ] Deployment plan clear
- [ ] Rollback plan tested

---

**Closes**: #F021 (or issue number)
**Workflow**: Workflow A (Full Pipeline)
**Estimated Effort**: 2-4 hours implementation + 1-2 hours testing/review

🤖 Generated following AI Development Strategy (Workflow A)
EOF
)"
```

**Acceptance Criteria**:
- PR created with comprehensive description
- All tests passing in CI/CD
- No merge conflicts
- Deployment checklist included

**Dependencies**: Phase 7 complete

**Risk Level**: LOW (PR creation only)

---

### Task 8.2: Human Code Review

**Reviewer**: Technical Lead + Security Expert

**Review Checklist**:

**Database**:
- [ ] Migration script correct and safe
- [ ] Downgrade tested and complete
- [ ] Foreign keys have appropriate ON DELETE
- [ ] Indexes match query patterns
- [ ] Configuration defaults reasonable
- [ ] db_datamodel.md updated correctly

**Backend**:
- [ ] BrevoEmailService handles all error cases
- [ ] Rate limiting logic correct (5/day, 3/week)
- [ ] Email change flow secure (double verification)
- [ ] Tokens cryptographically secure
- [ ] Security incidents logged appropriately
- [ ] @require_verified_email applied correctly
- [ ] API error responses match specification
- [ ] No hardcoded secrets
- [ ] Type hints complete
- [ ] Tests comprehensive (80%+ coverage)

**Frontend**:
- [ ] Components accessible (WCAG 2.1 AA)
- [ ] Error handling complete
- [ ] Loading states appropriate
- [ ] Forms validated (email format)
- [ ] API interceptor works correctly
- [ ] Modal triggered on 403 errors
- [ ] Admin UI restricted to admins only
- [ ] E2E tests cover main flows

**Security**:
- [ ] No SQL injection vulnerabilities
- [ ] No XSS vulnerabilities
- [ ] CSRF protection in place
- [ ] Input validation comprehensive
- [ ] Rate limiting prevents abuse
- [ ] Token expiry enforced
- [ ] Security incidents logged
- [ ] Admin actions audited

**Integration**:
- [ ] Backend and frontend aligned
- [ ] API contracts match
- [ ] Database schema matches backend expectations
- [ ] Configuration keys consistent
- [ ] Error handling end-to-end
- [ ] All user flows tested

**Documentation**:
- [ ] Design documents complete
- [ ] Implementation checklist followed
- [ ] db_datamodel.md updated
- [ ] Deployment instructions clear
- [ ] Rollback plan defined

**Approval Decision**:
- ✅ **Approve & Merge**: All checks pass
- ⚠️ **Request Changes**: Address specific issues
- ❌ **Reject**: Fundamental problems, require redesign

---

### Task 8.3: Merge to Main (if approved)

**Manual Steps**:
```bash
# 1. Squash and merge via GitHub UI
# Use descriptive commit message (auto-generated from PR)

# 2. Verify merge successful
git checkout main
git pull
git log --oneline -5

# 3. Verify CI/CD passes on main

# 4. Tag release (optional)
git tag -a v1.2.0-f021 -m "F021: Email Verification Enforcement"
git push origin v1.2.0-f021

# 5. Deploy to staging
# (Follow project deployment procedures)

# 6. Verify in staging
# Run through manual test scenarios

# 7. Monitor email_verification_events
# Check for any errors or issues
```

**Acceptance Criteria**:
- PR merged to main
- CI/CD passing on main
- Deployed to staging (if applicable)
- Manual smoke test passed
- No production issues

**Dependencies**: Task 8.2 approved

**Risk Level**: MEDIUM (production deployment)

---

## Rollback Procedures

### Emergency Rollback (Production Issues)

**Scenario**: Email verification causing user impact in production

**Immediate Actions** (within 5 minutes):

```bash
# Option 1: Disable verification enforcement (FASTEST)
# SSH to production database
psql -U podforger -d podforger

-- Temporarily verify all users
UPDATE users SET is_verified = TRUE WHERE is_verified = FALSE;

-- Verify count
SELECT COUNT(*) FROM users WHERE is_verified = FALSE;
-- Should return 0

# This allows all users to create content immediately
# Emails will still be sent but not required
```

**Rollback Code** (if needed):

```bash
# Option 2: Revert code changes
git revert <merge-commit-sha>
git push origin main

# Redeploy application
# (Follow project deployment procedures)
```

**Rollback Migration** (if database issues):

```bash
# Option 3: Rollback database migration
alembic downgrade -1

# Verify tables removed
psql -U podforger -d podforger -c "\dt email_*"
# Should return empty

# Note: This removes email verification tables
# Only do this if tables are causing issues
```

**Post-Rollback Actions**:

1. Notify team of rollback
2. Investigate root cause
3. Create incident report
4. Fix issues in new PR
5. Re-test thoroughly before re-deployment

---

## Success Metrics

### Implementation Success

- ✅ All 44 tasks completed
- ✅ All tests passing (backend + frontend)
- ✅ Coverage ≥ 80% (backend), ≥ 70% (frontend)
- ✅ Zero production incidents within 7 days
- ✅ Deployment completed successfully

### Feature Success

**Week 1 Post-Deployment**:
- ✅ Email delivery rate ≥ 95%
- ✅ Verification completion rate ≥ 70%
- ✅ Rate limit violations < 1% of users
- ✅ Zero email-related user complaints
- ✅ Admin override used < 5 times

**Month 1 Post-Deployment**:
- ✅ Abuse incidents reduced by ≥ 80%
- ✅ Duplicate account creation reduced by ≥ 90%
- ✅ Email change flow used by < 5% of users (as expected)
- ✅ Email bounce rate < 5%
- ✅ Zero security incidents related to email verification

### Monitoring Queries

```sql
-- Email delivery rate (should be ≥ 95%)
SELECT
  event_status,
  COUNT(*) as count,
  ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as percentage
FROM email_verification_events
WHERE created_at >= NOW() - INTERVAL '7 days'
GROUP BY event_status;

-- Verification completion rate
SELECT
  COUNT(DISTINCT CASE WHEN is_verified = TRUE THEN user_id END) * 100.0 /
  COUNT(DISTINCT user_id) as verification_rate
FROM users
WHERE created_at >= NOW() - INTERVAL '7 days';

-- Rate limit violations
SELECT COUNT(*)
FROM security_incidents
WHERE incident_type = 'rate_limit_exceeded'
AND created_at >= NOW() - INTERVAL '7 days';

-- Email change requests
SELECT
  status,
  COUNT(*) as count
FROM email_change_requests
WHERE requested_at >= NOW() - INTERVAL '7 days'
GROUP BY status;
```

---

## Summary

This implementation checklist provides a complete roadmap for implementing F021: Email Verification Enforcement following Workflow A (Full Pipeline).

**Total Tasks**: ~40 tasks across 9 phases
**Estimated Duration**: 2-4 hours (with parallelization)
**Human Checkpoints**: 4 (Phase 0, Phase 1, Phase 6, Phase 8)
**Risk Level**: High (8/10) - Requires thorough review and testing

**Key Features**:
- TDD-first approach (all tasks)
- Comprehensive testing (80%+ coverage)
- Security-focused implementation
- Complete rollback procedures
- Success metrics and monitoring

**Ready for Implementation**: All design documents complete, checklist provides step-by-step guidance for each phase.

---

**Document Version**: 1.0
**Last Updated**: 2025-11-18
**Status**: Ready for Implementation
**Next Step**: Begin Phase 0 Task 0.1 (Verify Design Documents)
