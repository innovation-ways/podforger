# Implementation Prompt: F043-Part1 - Email Infrastructure

**Feature**: F043-Part1 - Email Infrastructure (Database Schema & Email Service)
**Design Document**: `docs/design/F043-Part1-Email-Infrastructure.md`
**Developer Agent**: TDD/Backend Developer
**Estimated Effort**: 2-3 days

---

## Your Mission

You are implementing the foundational email infrastructure for PodForger. This includes creating the database schema for email logging, building a robust email service with SMTP support, creating an email template engine, and implementing admin API endpoints for email management.

**CRITICAL**: Follow **strict TDD (Test-Driven Development)** discipline:
1. **🔴 RED**: Write failing tests FIRST
2. **🟢 GREEN**: Write minimal code to pass tests
3. **🔵 REFACTOR**: Clean up code while keeping tests green

---

## Prerequisites

Before you begin, verify:
- [ ] Read `docs/design/F043-Part1-Email-Infrastructure.md` completely
- [ ] Read `docs/AI_DEVELOPMENT_GUIDELINE.md` for TDD workflow
- [ ] Read `CLAUDE.md` for project conventions
- [ ] Database is running (PostgreSQL)
- [ ] Backend environment set up (`poetry install`)

---

## Implementation Steps

### STEP 1: Database Schema (TDD Required)

#### 1.1 Write Migration Tests FIRST (🔴 RED)

Create `backend/tests/migrations/test_f043_part1_migration.py`:

```python
import pytest
from sqlalchemy import inspect, text
from app.core.database import engine

def test_email_logs_table_exists():
    """Test that email_logs table was created"""
    inspector = inspect(engine)
    assert 'email_logs' in inspector.get_table_names()

def test_email_logs_has_all_columns():
    """Test that email_logs has all required columns"""
    inspector = inspect(engine)
    columns = {col['name']: col for col in inspector.get_columns('email_logs')}

    required_columns = [
        'email_log_id', 'user_id', 'recipient_email', 'email_type',
        'subject', 'template_name', 'template_variables', 'status',
        'smtp_message_id', 'error_message', 'retry_count', 'max_retries',
        'sent_at', 'created_at', 'updated_at'
    ]

    for col_name in required_columns:
        assert col_name in columns, f"Missing column: {col_name}"

def test_email_logs_has_indexes():
    """Test that email_logs has required indexes"""
    inspector = inspect(engine)
    indexes = {idx['name'] for idx in inspector.get_indexes('email_logs')}

    required_indexes = [
        'idx_email_logs_user_id',
        'idx_email_logs_status',
        'idx_email_logs_email_type',
        'idx_email_logs_created_at',
        'idx_email_logs_pending'
    ]

    for idx_name in required_indexes:
        assert idx_name in indexes, f"Missing index: {idx_name}"

def test_email_logs_has_check_constraints():
    """Test that email_logs has check constraints"""
    # Query check constraints
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT conname FROM pg_constraint
            WHERE conrelid = 'email_logs'::regclass
            AND contype = 'c'
        """))
        constraints = {row[0] for row in result}

    assert 'ck_email_logs_status' in constraints
    assert 'ck_email_logs_email_type' in constraints
    assert 'ck_email_logs_retry_count' in constraints
```

**Run tests** → Should FAIL (table doesn't exist yet)

#### 1.2 Create Migration (🟢 GREEN)

```bash
alembic revision -m "f043_part1_email_infrastructure"
```

Edit the generated migration file:

```python
"""f043_part1_email_infrastructure

Revision ID: <auto_generated>
Revises: <previous_revision>
Create Date: <auto_generated>
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '<auto_generated>'
down_revision = '<previous_revision>'
branch_labels = None
depends_on = None

def upgrade():
    # Create email_logs table
    op.create_table(
        'email_logs',
        sa.Column('email_log_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('recipient_email', sa.String(255), nullable=False),
        sa.Column('email_type', sa.String(50), nullable=False),
        sa.Column('subject', sa.String(500), nullable=False),
        sa.Column('template_name', sa.String(100), nullable=False),
        sa.Column('template_variables', postgresql.JSONB(), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default='pending'),
        sa.Column('smtp_message_id', sa.String(255), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('max_retries', sa.Integer(), nullable=False, server_default='3'),
        sa.Column('sent_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('email_log_id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='SET NULL'),
        sa.CheckConstraint(
            "status IN ('pending', 'sent', 'failed', 'bounced', 'complained')",
            name='ck_email_logs_status'
        ),
        sa.CheckConstraint(
            "email_type IN ('welcome', 'email_verification', 'password_reset', 'episode_complete', 'episode_failed', 'weekly_digest', 'marketing')",
            name='ck_email_logs_email_type'
        ),
        sa.CheckConstraint(
            'retry_count >= 0 AND retry_count <= max_retries',
            name='ck_email_logs_retry_count'
        )
    )

    # Create indexes
    op.create_index('idx_email_logs_user_id', 'email_logs', ['user_id'])
    op.create_index('idx_email_logs_status', 'email_logs', ['status'])
    op.create_index('idx_email_logs_email_type', 'email_logs', ['email_type'])
    op.create_index('idx_email_logs_created_at', 'email_logs', ['created_at'], postgresql_ops={'created_at': 'DESC'})
    op.create_index(
        'idx_email_logs_pending',
        'email_logs',
        ['status', 'retry_count', 'created_at'],
        postgresql_where=sa.text("status='pending'")
    )

    # Create trigger for updated_at
    op.execute("""
        CREATE OR REPLACE FUNCTION update_email_logs_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = NOW();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)

    op.execute("""
        CREATE TRIGGER trigger_update_email_logs_updated_at
        BEFORE UPDATE ON email_logs
        FOR EACH ROW
        EXECUTE FUNCTION update_email_logs_updated_at();
    """)

def downgrade():
    op.execute("DROP TRIGGER IF EXISTS trigger_update_email_logs_updated_at ON email_logs")
    op.execute("DROP FUNCTION IF EXISTS update_email_logs_updated_at()")
    op.drop_index('idx_email_logs_pending', table_name='email_logs')
    op.drop_index('idx_email_logs_created_at', table_name='email_logs')
    op.drop_index('idx_email_logs_email_type', table_name='email_logs')
    op.drop_index('idx_email_logs_status', table_name='email_logs')
    op.drop_index('idx_email_logs_user_id', table_name='email_logs')
    op.drop_table('email_logs')
```

**Apply migration**:
```bash
alembic upgrade head
```

**Run tests** → Should PASS

#### 1.3 Create SQLAlchemy Model (🟢 GREEN)

Create `backend/app/models/email_log.py`:

```python
from sqlalchemy import Column, Integer, String, Text, TIMESTAMP, ForeignKey, CheckConstraint, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from app.core.database import Base

class EmailLog(Base):
    __tablename__ = "email_logs"

    email_log_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    recipient_email = Column(String(255), nullable=False)
    email_type = Column(String(50), nullable=False)
    subject = Column(String(500), nullable=False)
    template_name = Column(String(100), nullable=False)
    template_variables = Column(JSONB, nullable=True)
    status = Column(String(20), nullable=False, server_default='pending')
    smtp_message_id = Column(String(255), nullable=True)
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, nullable=False, server_default='0')
    max_retries = Column(Integer, nullable=False, server_default='3')
    sent_at = Column(TIMESTAMP(timezone=True), nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default='now()')
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default='now()')

    # Relationships
    user = relationship("User", backref="email_logs")

    # Table constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'sent', 'failed', 'bounced', 'complained')",
            name='ck_email_logs_status'
        ),
        CheckConstraint(
            "email_type IN ('welcome', 'email_verification', 'password_reset', 'episode_complete', 'episode_failed', 'weekly_digest', 'marketing')",
            name='ck_email_logs_email_type'
        ),
        CheckConstraint(
            'retry_count >= 0 AND retry_count <= max_retries',
            name='ck_email_logs_retry_count'
        ),
        Index('idx_email_logs_user_id', 'user_id'),
        Index('idx_email_logs_status', 'status'),
        Index('idx_email_logs_email_type', 'email_type'),
        Index('idx_email_logs_created_at', 'created_at'),
        Index('idx_email_logs_pending', 'status', 'retry_count', 'created_at',
              postgresql_where="status='pending'"),
    )

    def __repr__(self):
        return f"<EmailLog(id={self.email_log_id}, type={self.email_type}, status={self.status})>"
```

Update `backend/app/models/__init__.py`:
```python
from .email_log import EmailLog
```

---

### STEP 2: Email Service Core (TDD Required)

#### 2.1 Write Email Service Tests FIRST (🔴 RED)

Create `backend/tests/unit/services/test_email_service.py`:

```python
import pytest
from unittest.mock import AsyncMock, Mock, patch
from app.services.email_service import EmailService
from app.models.email_log import EmailLog

@pytest.fixture
def email_service():
    """Fixture for EmailService"""
    return EmailService()

@pytest.fixture
def mock_smtp():
    """Mock SMTP client"""
    return AsyncMock()

class TestEmailServiceInitialization:
    def test_loads_smtp_config_from_environment(self, email_service):
        """Should load SMTP config from environment variables"""
        assert email_service.smtp_host is not None
        assert email_service.smtp_port is not None

    def test_validates_smtp_config(self):
        """Should fail if SMTP config invalid"""
        with patch.dict('os.environ', {}, clear=True):
            with pytest.raises(ValueError, match="SMTP configuration"):
                EmailService()

class TestEmailSending:
    @pytest.mark.asyncio
    async def test_send_email_creates_email_log_record(self, email_service, mock_smtp, db_session):
        """Should create EmailLog record before sending"""
        with patch.object(email_service, 'smtp_client', mock_smtp):
            await email_service.send_email(
                recipient="user@example.com",
                template_name="welcome",
                variables={"user_name": "John"}
            )

        email_log = db_session.query(EmailLog).first()
        assert email_log is not None
        assert email_log.recipient_email == "user@example.com"
        assert email_log.template_name == "welcome"

    @pytest.mark.asyncio
    async def test_send_email_sets_status_to_sent_on_success(self, email_service, mock_smtp, db_session):
        """Should mark email as 'sent' after successful delivery"""
        mock_smtp.send_message.return_value = {"message_id": "msg123"}

        with patch.object(email_service, 'smtp_client', mock_smtp):
            email_log_id = await email_service.send_email(
                recipient="user@example.com",
                template_name="welcome",
                variables={"user_name": "John"}
            )

        email_log = db_session.query(EmailLog).filter_by(email_log_id=email_log_id).first()
        assert email_log.status == "sent"
        assert email_log.smtp_message_id == "msg123"
        assert email_log.sent_at is not None

    @pytest.mark.asyncio
    async def test_send_email_sets_status_to_failed_on_error(self, email_service, mock_smtp, db_session):
        """Should mark email as 'failed' on SMTP error"""
        mock_smtp.send_message.side_effect = Exception("SMTP connection failed")

        with patch.object(email_service, 'smtp_client', mock_smtp):
            email_log_id = await email_service.send_email(
                recipient="user@example.com",
                template_name="welcome",
                variables={"user_name": "John"}
            )

        email_log = db_session.query(EmailLog).filter_by(email_log_id=email_log_id).first()
        assert email_log.status == "pending"  # Still pending for retry
        assert email_log.error_message is not None
        assert email_log.retry_count == 0  # Will be incremented on retry

    @pytest.mark.asyncio
    async def test_respects_user_preferences(self, email_service, mock_smtp, db_session, sample_user):
        """Should skip email if user disabled email type"""
        # Disable welcome emails for user
        sample_user.preferences.email_weekly_digest = False
        db_session.commit()

        with patch.object(email_service, 'smtp_client', mock_smtp):
            result = await email_service.send_email(
                user_id=sample_user.user_id,
                recipient=sample_user.email,
                template_name="weekly_digest",
                variables={}
            )

        assert result is None  # Email skipped
        mock_smtp.send_message.assert_not_called()

# Add 25+ more test cases covering:
# - Template rendering
# - Retry logic
# - Error handling
# - Unsubscribe links
# - User preferences
```

**Run tests** → Should FAIL (EmailService doesn't exist yet)

#### 2.2 Implement EmailService (🟢 GREEN)

Create `backend/app/services/email_service.py`:

```python
import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.logger import get_logger
from app.models.email_log import EmailLog
from app.models.user import User
from app.services.email_template_service import EmailTemplateService

logger = get_logger(__name__)

class EmailService:
    """Service for sending emails via SMTP"""

    def __init__(self):
        # Validate SMTP configuration
        if not all([settings.SMTP_HOST, settings.SMTP_PORT]):
            raise ValueError("SMTP configuration incomplete. Check environment variables.")

        self.smtp_host = settings.SMTP_HOST
        self.smtp_port = settings.SMTP_PORT
        self.smtp_username = settings.SMTP_USERNAME
        self.smtp_password = settings.SMTP_PASSWORD
        self.smtp_use_tls = settings.SMTP_USE_TLS
        self.from_email = settings.SMTP_FROM_EMAIL
        self.from_name = settings.SMTP_FROM_NAME

        self.template_service = EmailTemplateService()

    async def send_email(
        self,
        recipient: str,
        template_name: str,
        variables: Dict[str, Any],
        user_id: Optional[int] = None,
        db: Optional[AsyncSession] = None
    ) -> Optional[int]:
        """
        Send email using template.

        Args:
            recipient: Recipient email address
            template_name: Template name (e.g., "welcome", "password_reset")
            variables: Variables to pass to template
            user_id: Optional user ID for preference checking
            db: Database session

        Returns:
            Email log ID if sent/queued, None if skipped
        """
        # Check user preferences if user_id provided
        if user_id and db:
            should_send = await self._check_user_preferences(user_id, template_name, db)
            if not should_send:
                logger.info(f"Email skipped for user {user_id} (preferences disabled)")
                return None

        # Render email template
        html_content, plaintext_content, subject = await self.template_service.render_template(
            template_name, variables
        )

        # Create email log record
        email_log = EmailLog(
            user_id=user_id,
            recipient_email=recipient,
            email_type=template_name,
            subject=subject,
            template_name=template_name,
            template_variables=variables,
            status='pending'
        )

        if db:
            db.add(email_log)
            await db.commit()
            await db.refresh(email_log)

        # Send email via SMTP
        try:
            message_id = await self._send_smtp(
                recipient=recipient,
                subject=subject,
                html_content=html_content,
                plaintext_content=plaintext_content
            )

            # Update email log
            email_log.status = 'sent'
            email_log.smtp_message_id = message_id
            email_log.sent_at = datetime.utcnow()

            if db:
                await db.commit()

            logger.info(f"Email sent successfully: {email_log.email_log_id}")
            return email_log.email_log_id

        except Exception as e:
            logger.error(f"Failed to send email: {str(e)}")
            email_log.error_message = str(e)

            if db:
                await db.commit()

            return email_log.email_log_id

    async def _send_smtp(
        self,
        recipient: str,
        subject: str,
        html_content: str,
        plaintext_content: str
    ) -> str:
        """Send email via SMTP"""
        # Create multipart message
        message = MIMEMultipart('alternative')
        message['From'] = f"{self.from_name} <{self.from_email}>"
        message['To'] = recipient
        message['Subject'] = subject

        # Attach plaintext and HTML parts
        message.attach(MIMEText(plaintext_content, 'plain'))
        message.attach(MIMEText(html_content, 'html'))

        # Send via SMTP
        async with aiosmtplib.SMTP(
            hostname=self.smtp_host,
            port=self.smtp_port,
            use_tls=self.smtp_use_tls
        ) as smtp:
            if self.smtp_username and self.smtp_password:
                await smtp.login(self.smtp_username, self.smtp_password)

            response = await smtp.send_message(message)

        # Extract message ID from response
        message_id = message['Message-ID'] or f"<{response}>"
        return message_id

    async def _check_user_preferences(
        self,
        user_id: int,
        email_type: str,
        db: AsyncSession
    ) -> bool:
        """Check if user enabled email type"""
        user = await db.get(User, user_id)
        if not user or not user.preferences:
            return True  # Send if preferences not found

        # Map email type to preference field
        preference_map = {
            'episode_complete': user.preferences.email_on_episode_complete,
            'episode_failed': user.preferences.email_on_episode_error,
            'weekly_digest': user.preferences.email_weekly_digest,
            'marketing': user.preferences.email_marketing,
        }

        return preference_map.get(email_type, True)
```

**Run tests** → Should PASS

---

### STEP 3: Email Template Engine (TDD Required)

#### 3.1 Write Template Service Tests FIRST (🔴 RED)

Create `backend/tests/unit/services/test_email_template_service.py`:

```python
import pytest
from app.services.email_template_service import EmailTemplateService

@pytest.fixture
def template_service():
    return EmailTemplateService()

class TestTemplateRendering:
    @pytest.mark.asyncio
    async def test_render_welcome_template(self, template_service):
        """Should render welcome email template"""
        html, text, subject = await template_service.render_template(
            'welcome',
            {'user_name': 'John', 'verify_email_url': 'https://example.com/verify'}
        )

        assert 'John' in html
        assert 'John' in text
        assert subject is not None

    @pytest.mark.asyncio
    async def test_template_includes_unsubscribe_link(self, template_service):
        """Should include unsubscribe link in all emails"""
        html, text, subject = await template_service.render_template(
            'weekly_digest',
            {'user_name': 'John', 'episodes': []}
        )

        assert 'unsubscribe' in html.lower()
        assert 'unsubscribe' in text.lower()

    @pytest.mark.asyncio
    async def test_handles_missing_template(self, template_service):
        """Should raise error for invalid template"""
        with pytest.raises(ValueError, match="Template not found"):
            await template_service.render_template('invalid_template', {})
```

**Run tests** → Should FAIL

#### 3.2 Implement Template Service (🟢 GREEN)

Create `backend/app/services/email_template_service.py` and template files.

(Full implementation provided in design doc)

**Run tests** → Should PASS

---

### STEP 4: Admin API Endpoints (TDD Required)

Follow same TDD process:
1. Write endpoint tests FIRST (🔴 RED)
2. Implement endpoints (🟢 GREEN)
3. Refactor if needed (🔵 REFACTOR)

---

## Quality Gates (Must Pass Before Completion)

### Gate 1: Test Coverage
```bash
pytest --cov=backend/app/services/email_service --cov=backend/app/services/email_template_service --cov-report=term-missing
```
**Requirement**: ≥ 85% coverage

### Gate 2: All Tests Pass
```bash
pytest backend/tests/ -v
```
**Requirement**: 100% pass rate

### Gate 3: Linting
```bash
ruff check backend/app/services/email_service.py
ruff check backend/app/services/email_template_service.py
```
**Requirement**: 0 errors

### Gate 4: Type Checking
```bash
mypy backend/app/services/email_service.py
mypy backend/app/services/email_template_service.py
```
**Requirement**: 0 errors

### Gate 5: Security Scan
```bash
bandit -r backend/app/services/email_service.py
```
**Requirement**: 0 high/medium issues

---

## Definition of Done

- [ ] Database migration applied successfully
- [ ] EmailLog model created
- [ ] EmailService implemented with all methods
- [ ] EmailTemplateService implemented
- [ ] Email templates created (welcome, password_reset, episode_complete, episode_failed)
- [ ] Admin API endpoints implemented
- [ ] All tests passing (≥ 85% coverage)
- [ ] No linting errors
- [ ] No type errors
- [ ] No security issues
- [ ] Documentation updated
- [ ] Code committed to git

---

**Good luck! Remember: Tests first, implementation second. Always. 🔴🟢🔵**
