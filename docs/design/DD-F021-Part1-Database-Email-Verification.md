# DD-F021-Part1: Email Verification Enforcement - Database Schema

**Status**: Phase 0 - Design & Specification
**Created**: 2025-11-18
**Author**: AI Development (Workflow A)
**Priority**: CRITICAL (Launch Critical Path F021)
**Complexity**: MEDIUM (Risk Score: 18/50)
**Part**: 1 of 3 (Database Layer)

---

## Executive Summary

This document specifies the database schema changes required for **F021: Email Verification Enforcement** feature. Email verification is mandatory for preventing abuse through fake accounts that could consume expensive TTS and LLM resources.

### Scope of Part 1

**Database Changes:**
- ✅ New table: `email_verification_events` (audit trail for verification attempts)
- ✅ New table: `email_change_requests` (pending email change tracking)
- ✅ Configuration entries in `podforger_config` (rate limits, timeouts)
- ✅ Alembic migration: `021_add_email_verification_tables.py`

**Out of Scope (Parts 2 & 3):**
- Backend email service implementation (Part 2)
- Frontend UI components (Part 3)
- Brevo API integration (Part 2)

### Key Decisions

1. **Token Storage**: Use FastAPI-Users' existing JWT-based verification tokens (no database storage needed)
2. **Audit Trail**: Track all verification attempts in `email_verification_events` for security monitoring
3. **Email Change Flow**: "Double Verification" approach (verify new email + notify old email)
4. **Rate Limiting**: Configurable via `podforger_config` table (default: 5 emails/day per user)

### Success Metrics

- Migration applies cleanly on PostgreSQL 15+
- No data loss during migration
- All foreign key relationships validated
- Indexes optimized for verification queries
- 100% alignment with `db_datamodel.md`

---

## Table of Contents

1. [Background & Context](#1-background--context)
2. [Current State Analysis](#2-current-state-analysis)
3. [Requirements](#3-requirements)
4. [Database Schema Design](#4-database-schema-design)
5. [Alembic Migration Specification](#5-alembic-migration-specification)
6. [Configuration Schema](#6-configuration-schema)
7. [Testing Strategy](#7-testing-strategy)
8. [Rollback Procedure](#8-rollback-procedure)
9. [Documentation Updates](#9-documentation-updates)
10. [Risks & Mitigations](#10-risks--mitigations)

---

## 1. Background & Context

### 1.1 Business Problem

**Abuse Prevention**: Without email verification enforcement, malicious users can:
- Create unlimited fake accounts
- Generate expensive podcast episodes (TTS costs ~$0.10-0.50 per episode)
- Consume LLM API credits (classification, script generation)
- Pollute public library with spam content

**Cost Impact**: A single bad actor creating 100 fake accounts could cost ~$50-500/day in API costs.

### 1.2 User Requirements

From LAUNCH_CRITICAL_PATH.md (F021):
1. Users must verify email before creating podcasts
2. Email change requires re-verification
3. Rate limiting prevents verification email spam (5/day configurable)
4. Admin can manually verify users (override rate limits)
5. Security incident logging for suspicious verification patterns

### 1.3 Technical Context

**Current State:**
- FastAPI-Users integrated with verification routes (`/auth/request-verify-token`, `/auth/verify`)
- `users.is_verified` column exists but NOT enforced
- `UserManager.on_after_request_verify()` hook exists but only logs (doesn't send email)
- No audit trail for verification attempts
- No email change flow

**Dependencies:**
- PostgreSQL 15+
- SQLAlchemy 2.0 (async)
- Alembic migrations
- FastAPI-Users 13.0+

---

## 2. Current State Analysis

### 2.1 Existing User Table Schema

**File**: `backend/app/models/user.py`

```python
class User(SQLAlchemyBaseUserTable[int], Base):
    __tablename__ = "users"

    id = Column("user_id", Integer, primary_key=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    hashed_password = Column(String(1024), nullable=False)
    is_active = Column(Boolean, nullable=False, server_default="true")
    is_verified = Column(Boolean, nullable=False, server_default="false")  # ✅ EXISTS
    is_superuser = Column(Boolean, nullable=False, server_default="false")

    # Profile fields
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    role = Column(String(20), nullable=False, server_default="user")

    # Timestamps
    last_login = Column(TIMESTAMP(timezone=True), nullable=True)
    created_date = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_date = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Legacy fields (kept for compatibility)
    verification_token = Column(String(255), nullable=True)  # ⚠️ NOT USED (FastAPI-Users uses JWT)
    reset_token = Column(String(255), nullable=True)
    reset_token_exp = Column(TIMESTAMP(timezone=True), nullable=True)
```

**Analysis:**
- ✅ `is_verified` column exists
- ⚠️ `verification_token` column exists but NOT used by FastAPI-Users (uses JWT instead)
- ❌ No tracking of verification attempts
- ❌ No email change request tracking
- ❌ No rate limiting data

### 2.2 Existing Security Incidents Table

**File**: `docs/db_datamodel.md` (lines 1264-1282)

```sql
CREATE TABLE security_incidents (
    incident_id SERIAL PRIMARY KEY,
    incident_type VARCHAR(100) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    description TEXT NOT NULL,
    source_ip VARCHAR(45),
    user_id INTEGER REFERENCES users(user_id),
    status VARCHAR(20) NOT NULL DEFAULT 'open',
    resolved_by INTEGER REFERENCES users(user_id),
    resolved_date TIMESTAMP WITH TIME ZONE,
    resolution_notes TEXT,
    detected_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);
```

**Analysis:**
- ✅ Can be used for logging suspicious verification patterns
- ✅ Supports user association
- ✅ Has severity levels
- Need new incident_type values: `email_verification_rate_limit`, `email_verification_suspicious`, `email_change_suspicious`

### 2.3 Existing PodForger Config Table

**File**: `docs/db_datamodel.md` (Configuration section)

```sql
CREATE TABLE podforger_config (
    config_key VARCHAR(100) PRIMARY KEY,
    config_value TEXT NOT NULL,
    data_type VARCHAR(20) NOT NULL,  -- 'string', 'integer', 'boolean', 'json'
    description TEXT,
    is_sensitive BOOLEAN NOT NULL DEFAULT false,
    category VARCHAR(50),
    last_updated TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_by INTEGER REFERENCES users(user_id)
);
```

**Analysis:**
- ✅ Perfect for runtime-configurable rate limits
- ✅ Supports integers for numeric values
- ✅ Has category for grouping (use `email_verification`)

---

## 3. Requirements

### 3.1 Functional Requirements

**FR-1: Email Verification Event Tracking**
- Track all verification email sends (success, failure, rate-limited)
- Link events to users and IP addresses
- Store email delivery status (sent, delivered, bounced, opened)
- Support querying for rate limiting and abuse detection

**FR-2: Email Change Request Management**
- Store pending email change requests
- Track old email → new email transitions
- Support cancellation from old email notification
- Expire old requests after 24 hours

**FR-3: Rate Limiting Configuration**
- Store configurable rate limits in `podforger_config`
- Default: 5 verification emails per day per user
- Admin can adjust without code deployment
- Separate limits for initial verification vs email change

**FR-4: Security Incident Integration**
- Log rate limit violations
- Log suspicious patterns (e.g., 10 failed verifications in 1 hour)
- Log email change cancellations (potential account takeover attempts)

### 3.2 Non-Functional Requirements

**NFR-1: Performance**
- Verification event insert: <10ms (p95)
- Rate limit query: <50ms (p95)
- Index on `(user_id, created_at)` for efficient rate limit checks

**NFR-2: Data Retention**
- Keep verification events for 90 days (audit compliance)
- Keep email change requests for 30 days after completion/expiration
- Automatic cleanup via scheduled task (not in Part 1 scope)

**NFR-3: Migration Safety**
- Zero downtime migration
- Backward compatible (no breaking changes)
- Rollback procedure tested

---

## 4. Database Schema Design

### 4.1 Table: `email_verification_events`

**Purpose**: Audit trail for all email verification attempts (sends, deliveries, bounces, opens)

**Schema**:
```sql
CREATE TABLE email_verification_events (
    event_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    email_address VARCHAR(255) NOT NULL,
    event_type VARCHAR(50) NOT NULL,
    event_status VARCHAR(20) NOT NULL,
    source_ip VARCHAR(45),
    user_agent TEXT,
    error_message TEXT,
    brevo_message_id VARCHAR(255),
    brevo_event_data JSONB,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

CREATE INDEX idx_email_verification_events_user_id ON email_verification_events(user_id);
CREATE INDEX idx_email_verification_events_user_created ON email_verification_events(user_id, created_at DESC);
CREATE INDEX idx_email_verification_events_email ON email_verification_events(email_address);
CREATE INDEX idx_email_verification_events_type ON email_verification_events(event_type);
```

**Columns**:

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| event_id | INTEGER (PK) | NO | auto | Primary key |
| user_id | INTEGER (FK) | NO | - | User who triggered the event |
| email_address | VARCHAR(255) | NO | - | Email address where verification was sent |
| event_type | VARCHAR(50) | NO | - | Event type (see enum below) |
| event_status | VARCHAR(20) | NO | - | Status: `success`, `failure`, `rate_limited`, `bounced`, `delivered`, `opened` |
| source_ip | VARCHAR(45) | YES | NULL | IP address of request (for abuse detection) |
| user_agent | TEXT | YES | NULL | User agent string (for bot detection) |
| error_message | TEXT | YES | NULL | Error message if `event_status = 'failure'` |
| brevo_message_id | VARCHAR(255) | YES | NULL | Brevo API message ID for tracking |
| brevo_event_data | JSONB | YES | NULL | Raw Brevo webhook event data |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Event timestamp |

**Event Types** (event_type values):
- `verification_email_sent` - Initial verification email sent
- `verification_email_resent` - User clicked "Resend verification email"
- `verification_completed` - User clicked verification link successfully
- `verification_failed` - Verification link expired or invalid
- `email_change_verification_sent` - Verification email sent to new email address
- `email_change_notification_sent` - Notification sent to old email address
- `email_change_completed` - Email change verified successfully
- `email_change_cancelled` - User cancelled email change from old email link

**Constraints**:
```sql
ALTER TABLE email_verification_events
    ADD CONSTRAINT ck_email_verification_events_event_type
    CHECK (event_type IN (
        'verification_email_sent',
        'verification_email_resent',
        'verification_completed',
        'verification_failed',
        'email_change_verification_sent',
        'email_change_notification_sent',
        'email_change_completed',
        'email_change_cancelled'
    ));

ALTER TABLE email_verification_events
    ADD CONSTRAINT ck_email_verification_events_event_status
    CHECK (event_status IN (
        'success',
        'failure',
        'rate_limited',
        'bounced',
        'delivered',
        'opened'
    ));
```

**Foreign Keys**:
- `user_id → users(user_id) ON DELETE CASCADE`

**Indexes Justification**:
- `idx_email_verification_events_user_id`: Lookup all events for a user
- `idx_email_verification_events_user_created`: Rate limiting queries (last 24 hours)
- `idx_email_verification_events_email`: Track verification by email address
- `idx_email_verification_events_type`: Filter by event type for analytics

---

### 4.2 Table: `email_change_requests`

**Purpose**: Track pending email change requests (before new email is verified)

**Schema**:
```sql
CREATE TABLE email_change_requests (
    request_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    old_email VARCHAR(255) NOT NULL,
    new_email VARCHAR(255) NOT NULL,
    verification_token VARCHAR(255) NOT NULL,
    cancellation_token VARCHAR(255) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    requested_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    verified_at TIMESTAMP WITH TIME ZONE,
    cancelled_at TIMESTAMP WITH TIME ZONE,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    source_ip VARCHAR(45),
    UNIQUE(user_id, status) WHERE status = 'pending'
);

CREATE INDEX idx_email_change_requests_user_id ON email_change_requests(user_id);
CREATE INDEX idx_email_change_requests_status ON email_change_requests(status);
CREATE INDEX idx_email_change_requests_expires ON email_change_requests(expires_at) WHERE status = 'pending';
CREATE UNIQUE INDEX idx_email_change_requests_active ON email_change_requests(user_id) WHERE status = 'pending';
```

**Columns**:

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| request_id | INTEGER (PK) | NO | auto | Primary key |
| user_id | INTEGER (FK) | NO | - | User requesting email change |
| old_email | VARCHAR(255) | NO | - | Current email address |
| new_email | VARCHAR(255) | NO | - | Requested new email address |
| verification_token | VARCHAR(255) | NO | - | Token for verifying new email (UUID) |
| cancellation_token | VARCHAR(255) | NO | - | Token for cancelling from old email (UUID) |
| status | VARCHAR(20) | NO | `pending` | Status: `pending`, `verified`, `cancelled`, `expired` |
| requested_at | TIMESTAMP WITH TIME ZONE | NO | now() | When request was created |
| verified_at | TIMESTAMP WITH TIME ZONE | YES | NULL | When new email was verified |
| cancelled_at | TIMESTAMP WITH TIME ZONE | YES | NULL | When request was cancelled |
| expires_at | TIMESTAMP WITH TIME ZONE | NO | - | When request expires (24 hours from requested_at) |
| source_ip | VARCHAR(45) | YES | NULL | IP address of request |

**Constraints**:
```sql
ALTER TABLE email_change_requests
    ADD CONSTRAINT ck_email_change_requests_status
    CHECK (status IN ('pending', 'verified', 'cancelled', 'expired'));

ALTER TABLE email_change_requests
    ADD CONSTRAINT ck_email_change_requests_emails_different
    CHECK (old_email <> new_email);
```

**Foreign Keys**:
- `user_id → users(user_id) ON DELETE CASCADE`

**Unique Constraints**:
- `UNIQUE(user_id, status) WHERE status = 'pending'` - Only one pending email change per user

**Indexes Justification**:
- `idx_email_change_requests_user_id`: Lookup requests for a user
- `idx_email_change_requests_status`: Filter by status for cleanup tasks
- `idx_email_change_requests_expires`: Find expired requests to clean up
- `idx_email_change_requests_active`: Enforce only one active request per user

**Token Security**:
- `verification_token`: UUID v4 (36 chars) for verifying new email
- `cancellation_token`: Different UUID v4 for cancelling from old email
- Tokens stored as plain UUIDs (not hashed) for simplicity
- Single-use: consumed when request moves to `verified` or `cancelled` status

---

### 4.3 Configuration Entries in `podforger_config`

**Purpose**: Runtime-configurable rate limits and timeouts

**New Config Keys**:

```sql
-- Rate Limits
INSERT INTO podforger_config (config_key, config_value, data_type, description, category, is_sensitive)
VALUES
    ('email_verification_rate_limit_per_day', '5', 'integer', 'Maximum verification emails per user per day', 'email_verification', false),
    ('email_verification_rate_limit_window_hours', '24', 'integer', 'Time window for rate limiting (hours)', 'email_verification', false),
    ('email_change_rate_limit_per_week', '3', 'integer', 'Maximum email change requests per user per week', 'email_verification', false),

-- Timeouts
    ('email_verification_token_expiry_hours', '24', 'integer', 'Verification token expiration (hours)', 'email_verification', false),
    ('email_change_request_expiry_hours', '24', 'integer', 'Email change request expiration (hours)', 'email_verification', false),

-- Cleanup
    ('email_verification_events_retention_days', '90', 'integer', 'Days to retain verification events for audit', 'email_verification', false),
    ('email_change_requests_retention_days', '30', 'integer', 'Days to retain completed/cancelled requests', 'email_verification', false),

-- Security
    ('email_verification_max_failures_before_lockout', '10', 'integer', 'Max failed verifications before account review', 'email_verification', false);
```

**Configuration Schema** (already exists in `podforger_config`):

| Column | Type | Example Value | Description |
|--------|------|---------------|-------------|
| config_key | VARCHAR(100) (PK) | `email_verification_rate_limit_per_day` | Unique key |
| config_value | TEXT | `'5'` | Value as string |
| data_type | VARCHAR(20) | `'integer'` | Type for parsing |
| description | TEXT | `'Maximum verification emails...'` | Human-readable description |
| is_sensitive | BOOLEAN | `false` | Not a secret |
| category | VARCHAR(50) | `'email_verification'` | Grouping |
| last_updated | TIMESTAMP WITH TIME ZONE | `now()` | Auto-updated |
| updated_by | INTEGER (FK) | `NULL` | Admin user ID (optional) |

**Usage in Backend**:
```python
# Example: Get rate limit
async def get_verification_rate_limit(db: AsyncSession) -> int:
    result = await db.execute(
        select(PodForgerConfig.config_value)
        .where(PodForgerConfig.config_key == 'email_verification_rate_limit_per_day')
    )
    config = result.scalar_one_or_none()
    return int(config) if config else 5  # Default fallback
```

---

## 5. Alembic Migration Specification

### 5.1 Migration File

**Filename**: `backend/alembic/versions/021_add_email_verification_tables.py`

**Revision ID**: `021_email_verification`

**Down Revision**: `<current_head>` (to be determined at implementation time)

**Migration Script**:

```python
"""Add email verification tables

Revision ID: 021_email_verification
Revises: <previous_revision>
Create Date: 2025-11-18

F021: Email Verification Enforcement (Part 1 - Database)
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '021_email_verification'
down_revision = '<previous_revision>'  # Replace with actual current head
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add tables and configuration for email verification enforcement."""

    # ===================================================================
    # 1. Create email_verification_events table
    # ===================================================================
    op.create_table(
        'email_verification_events',
        sa.Column('event_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('email_address', sa.String(255), nullable=False),
        sa.Column('event_type', sa.String(50), nullable=False),
        sa.Column('event_status', sa.String(20), nullable=False),
        sa.Column('source_ip', sa.String(45), nullable=True),
        sa.Column('user_agent', sa.Text(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('brevo_message_id', sa.String(255), nullable=True),
        sa.Column('brevo_event_data', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('event_id', name='pk_email_verification_events'),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], name='fk_email_verification_events_user_id', ondelete='CASCADE'),
        sa.CheckConstraint(
            "event_type IN ('verification_email_sent', 'verification_email_resent', 'verification_completed', "
            "'verification_failed', 'email_change_verification_sent', 'email_change_notification_sent', "
            "'email_change_completed', 'email_change_cancelled')",
            name='ck_email_verification_events_event_type'
        ),
        sa.CheckConstraint(
            "event_status IN ('success', 'failure', 'rate_limited', 'bounced', 'delivered', 'opened')",
            name='ck_email_verification_events_event_status'
        )
    )

    # Indexes for email_verification_events
    op.create_index('idx_email_verification_events_user_id', 'email_verification_events', ['user_id'])
    op.create_index('idx_email_verification_events_user_created', 'email_verification_events', ['user_id', sa.text('created_at DESC')])
    op.create_index('idx_email_verification_events_email', 'email_verification_events', ['email_address'])
    op.create_index('idx_email_verification_events_type', 'email_verification_events', ['event_type'])

    # ===================================================================
    # 2. Create email_change_requests table
    # ===================================================================
    op.create_table(
        'email_change_requests',
        sa.Column('request_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('old_email', sa.String(255), nullable=False),
        sa.Column('new_email', sa.String(255), nullable=False),
        sa.Column('verification_token', sa.String(255), nullable=False),
        sa.Column('cancellation_token', sa.String(255), nullable=False),
        sa.Column('status', sa.String(20), server_default='pending', nullable=False),
        sa.Column('requested_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('verified_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('cancelled_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('expires_at', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('source_ip', sa.String(45), nullable=True),
        sa.PrimaryKeyConstraint('request_id', name='pk_email_change_requests'),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], name='fk_email_change_requests_user_id', ondelete='CASCADE'),
        sa.CheckConstraint(
            "status IN ('pending', 'verified', 'cancelled', 'expired')",
            name='ck_email_change_requests_status'
        ),
        sa.CheckConstraint(
            "old_email <> new_email",
            name='ck_email_change_requests_emails_different'
        )
    )

    # Indexes for email_change_requests
    op.create_index('idx_email_change_requests_user_id', 'email_change_requests', ['user_id'])
    op.create_index('idx_email_change_requests_status', 'email_change_requests', ['status'])
    op.create_index(
        'idx_email_change_requests_expires',
        'email_change_requests',
        ['expires_at'],
        postgresql_where=sa.text("status = 'pending'")
    )
    op.create_index(
        'idx_email_change_requests_active',
        'email_change_requests',
        ['user_id'],
        unique=True,
        postgresql_where=sa.text("status = 'pending'")
    )

    # ===================================================================
    # 3. Insert configuration entries
    # ===================================================================
    op.execute("""
        INSERT INTO podforger_config (config_key, config_value, data_type, description, category, is_sensitive)
        VALUES
            ('email_verification_rate_limit_per_day', '5', 'integer', 'Maximum verification emails per user per day', 'email_verification', false),
            ('email_verification_rate_limit_window_hours', '24', 'integer', 'Time window for rate limiting (hours)', 'email_verification', false),
            ('email_change_rate_limit_per_week', '3', 'integer', 'Maximum email change requests per user per week', 'email_verification', false),
            ('email_verification_token_expiry_hours', '24', 'integer', 'Verification token expiration (hours)', 'email_verification', false),
            ('email_change_request_expiry_hours', '24', 'integer', 'Email change request expiration (hours)', 'email_verification', false),
            ('email_verification_events_retention_days', '90', 'integer', 'Days to retain verification events for audit', 'email_verification', false),
            ('email_change_requests_retention_days', '30', 'integer', 'Days to retain completed/cancelled requests', 'email_verification', false),
            ('email_verification_max_failures_before_lockout', '10', 'integer', 'Max failed verifications before account review', 'email_verification', false)
        ON CONFLICT (config_key) DO NOTHING;
    """)


def downgrade() -> None:
    """Remove email verification tables and configuration."""

    # Drop indexes first
    op.drop_index('idx_email_change_requests_active', table_name='email_change_requests')
    op.drop_index('idx_email_change_requests_expires', table_name='email_change_requests')
    op.drop_index('idx_email_change_requests_status', table_name='email_change_requests')
    op.drop_index('idx_email_change_requests_user_id', table_name='email_change_requests')

    op.drop_index('idx_email_verification_events_type', table_name='email_verification_events')
    op.drop_index('idx_email_verification_events_email', table_name='email_verification_events')
    op.drop_index('idx_email_verification_events_user_created', table_name='email_verification_events')
    op.drop_index('idx_email_verification_events_user_id', table_name='email_verification_events')

    # Drop tables
    op.drop_table('email_change_requests')
    op.drop_table('email_verification_events')

    # Remove configuration entries
    op.execute("""
        DELETE FROM podforger_config
        WHERE config_key IN (
            'email_verification_rate_limit_per_day',
            'email_verification_rate_limit_window_hours',
            'email_change_rate_limit_per_week',
            'email_verification_token_expiry_hours',
            'email_change_request_expiry_hours',
            'email_verification_events_retention_days',
            'email_change_requests_retention_days',
            'email_verification_max_failures_before_lockout'
        );
    """)
```

### 5.2 Migration Testing Checklist

**Pre-Migration Validation:**
- [ ] Backup production database
- [ ] Run migration on staging environment
- [ ] Verify all foreign keys valid
- [ ] Check index creation time (<30 seconds on 100K users table)
- [ ] Validate configuration inserts (no duplicates)

**Post-Migration Validation:**
- [ ] Verify table creation: `SELECT * FROM email_verification_events LIMIT 1;`
- [ ] Verify table creation: `SELECT * FROM email_change_requests LIMIT 1;`
- [ ] Verify indexes exist: `\d email_verification_events` (psql)
- [ ] Verify constraints: Try inserting invalid event_type (should fail)
- [ ] Verify config entries: `SELECT * FROM podforger_config WHERE category = 'email_verification';`
- [ ] Run downgrade migration on staging (verify rollback works)

---

## 6. Configuration Schema

### 6.1 Configuration Keys Reference

| Config Key | Default Value | Data Type | Editable by Admin | Description |
|------------|---------------|-----------|-------------------|-------------|
| `email_verification_rate_limit_per_day` | `5` | integer | ✅ Yes | Max verification emails per user per day |
| `email_verification_rate_limit_window_hours` | `24` | integer | ✅ Yes | Time window for rate limiting |
| `email_change_rate_limit_per_week` | `3` | integer | ✅ Yes | Max email change requests per user per week |
| `email_verification_token_expiry_hours` | `24` | integer | ⚠️ Caution | Token expiration time (affects UX) |
| `email_change_request_expiry_hours` | `24` | integer | ⚠️ Caution | Email change request expiration |
| `email_verification_events_retention_days` | `90` | integer | ✅ Yes | Audit trail retention period |
| `email_change_requests_retention_days` | `30` | integer | ✅ Yes | Completed requests retention |
| `email_verification_max_failures_before_lockout` | `10` | integer | ✅ Yes | Security threshold for account review |

### 6.2 Admin Configuration UI (Out of Scope - Part 3)

**Location**: `frontend/app/admin/config/email-verification/page.tsx`

**Features** (to be implemented in Part 3):
- Form for editing rate limits
- Real-time validation (min/max values)
- Change history tracking
- "Reset to defaults" button

---

## 7. Testing Strategy

### 7.1 Migration Tests

**File**: `backend/tests/alembic/test_migration_021_email_verification.py`

**Test Cases**:

```python
import pytest
from sqlalchemy import select, inspect
from sqlalchemy.ext.asyncio import AsyncSession

@pytest.mark.asyncio
async def test_migration_021_creates_email_verification_events_table(db: AsyncSession):
    """Test that migration creates email_verification_events table with correct schema."""
    inspector = inspect(db.bind)
    tables = await inspector.get_table_names()

    assert 'email_verification_events' in tables

    # Verify columns
    columns = {col['name']: col for col in await inspector.get_columns('email_verification_events')}
    assert 'event_id' in columns
    assert 'user_id' in columns
    assert 'email_address' in columns
    assert 'event_type' in columns
    assert 'brevo_event_data' in columns  # JSONB column

@pytest.mark.asyncio
async def test_migration_021_creates_email_change_requests_table(db: AsyncSession):
    """Test that migration creates email_change_requests table with correct schema."""
    inspector = inspect(db.bind)
    tables = await inspector.get_table_names()

    assert 'email_change_requests' in tables

    # Verify unique constraint on (user_id) WHERE status='pending'
    indexes = await inspector.get_indexes('email_change_requests')
    active_index = [idx for idx in indexes if idx['name'] == 'idx_email_change_requests_active']
    assert len(active_index) == 1
    assert active_index[0]['unique'] is True

@pytest.mark.asyncio
async def test_migration_021_inserts_config_entries(db: AsyncSession):
    """Test that migration inserts email verification config entries."""
    from app.models.podforger_config import PodForgerConfig

    result = await db.execute(
        select(PodForgerConfig)
        .where(PodForgerConfig.category == 'email_verification')
    )
    configs = result.scalars().all()

    assert len(configs) >= 8  # At least 8 config keys

    # Verify specific keys exist
    config_keys = {c.config_key for c in configs}
    assert 'email_verification_rate_limit_per_day' in config_keys
    assert 'email_change_request_expiry_hours' in config_keys

@pytest.mark.asyncio
async def test_migration_021_downgrade_removes_tables(db: AsyncSession):
    """Test that downgrade removes created tables and config."""
    # This test would run downgrade migration and verify cleanup
    # Implementation depends on test infrastructure setup
    pass
```

### 7.2 Schema Constraint Tests

**File**: `backend/tests/unit/models/test_email_verification_models.py`

**Test Cases**:

```python
import pytest
from sqlalchemy.exc import IntegrityError, CheckViolation
from app.models.email_verification_event import EmailVerificationEvent
from app.models.email_change_request import EmailChangeRequest

@pytest.mark.asyncio
async def test_email_verification_event_invalid_event_type_rejected(db: AsyncSession, user_factory):
    """Test that invalid event_type values are rejected by CHECK constraint."""
    user = await user_factory()

    event = EmailVerificationEvent(
        user_id=user.id,
        email_address=user.email,
        event_type='INVALID_TYPE',  # Invalid value
        event_status='success'
    )
    db.add(event)

    with pytest.raises(CheckViolation):
        await db.commit()

@pytest.mark.asyncio
async def test_email_change_request_same_email_rejected(db: AsyncSession, user_factory):
    """Test that email change to same email is rejected."""
    user = await user_factory()

    request = EmailChangeRequest(
        user_id=user.id,
        old_email=user.email,
        new_email=user.email,  # Same as old email
        verification_token='abc',
        cancellation_token='def',
        expires_at=datetime.utcnow() + timedelta(hours=24)
    )
    db.add(request)

    with pytest.raises(CheckViolation, match='emails_different'):
        await db.commit()

@pytest.mark.asyncio
async def test_email_change_request_one_pending_per_user(db: AsyncSession, user_factory):
    """Test that only one pending email change request allowed per user."""
    user = await user_factory()

    # Create first pending request
    request1 = EmailChangeRequest(
        user_id=user.id,
        old_email=user.email,
        new_email='new1@example.com',
        verification_token='abc',
        cancellation_token='def',
        status='pending',
        expires_at=datetime.utcnow() + timedelta(hours=24)
    )
    db.add(request1)
    await db.commit()

    # Try to create second pending request for same user
    request2 = EmailChangeRequest(
        user_id=user.id,
        old_email=user.email,
        new_email='new2@example.com',
        verification_token='ghi',
        cancellation_token='jkl',
        status='pending',
        expires_at=datetime.utcnow() + timedelta(hours=24)
    )
    db.add(request2)

    with pytest.raises(IntegrityError, match='idx_email_change_requests_active'):
        await db.commit()
```

### 7.3 Performance Tests

**File**: `backend/tests/performance/test_email_verification_queries.py`

**Test Cases**:

```python
import pytest
import time
from sqlalchemy import select, func
from app.models.email_verification_event import EmailVerificationEvent

@pytest.mark.asyncio
async def test_rate_limit_query_performance(db: AsyncSession, user_factory):
    """Test that rate limit query completes in <50ms even with 1000 events."""
    user = await user_factory()

    # Insert 1000 verification events for user
    for i in range(1000):
        event = EmailVerificationEvent(
            user_id=user.id,
            email_address=user.email,
            event_type='verification_email_sent',
            event_status='success'
        )
        db.add(event)
    await db.commit()

    # Measure rate limit query performance
    start_time = time.time()

    # Typical rate limit query: count events in last 24 hours
    cutoff_time = datetime.utcnow() - timedelta(hours=24)
    result = await db.execute(
        select(func.count())
        .select_from(EmailVerificationEvent)
        .where(EmailVerificationEvent.user_id == user.id)
        .where(EmailVerificationEvent.created_at >= cutoff_time)
        .where(EmailVerificationEvent.event_type == 'verification_email_sent')
    )
    count = result.scalar()

    elapsed_ms = (time.time() - start_time) * 1000

    assert count == 1000
    assert elapsed_ms < 50, f"Rate limit query took {elapsed_ms}ms (threshold: 50ms)"
```

---

## 8. Rollback Procedure

### 8.1 Automated Rollback

**Command**: `alembic downgrade -1`

**What It Does**:
1. Drops `email_change_requests` table (with CASCADE)
2. Drops `email_verification_events` table (with CASCADE)
3. Deletes configuration entries from `podforger_config`

**Data Loss**: ✅ **NO** - These are new tables with no existing data

**Downtime**: ✅ **ZERO** - Tables not yet used by application

### 8.2 Manual Rollback (Emergency)

If automated rollback fails:

```sql
-- 1. Drop tables
DROP TABLE IF EXISTS email_change_requests CASCADE;
DROP TABLE IF EXISTS email_verification_events CASCADE;

-- 2. Remove config entries
DELETE FROM podforger_config
WHERE category = 'email_verification';

-- 3. Verify cleanup
SELECT tablename FROM pg_tables WHERE tablename LIKE '%email_%';
-- Should not show email_verification_events or email_change_requests
```

### 8.3 Rollback Validation

**After Rollback:**
- [ ] Verify tables dropped: `\dt email_*` (should return no results)
- [ ] Verify config removed: `SELECT * FROM podforger_config WHERE category = 'email_verification';` (should return 0 rows)
- [ ] Verify application still starts (no broken foreign keys)
- [ ] Run test suite: `pytest backend/tests/` (all tests pass)

---

## 9. Documentation Updates

### 9.1 Update `docs/db_datamodel.md`

**Location**: After `security_incidents` table (line ~1282)

**Add Section**:

```markdown
---

#### Table: `email_verification_events`
- **Type**: Table
- **Description**: Audit trail for email verification attempts and deliveries

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| event_id | INTEGER (PK) | NO | auto | Primary key |
| user_id | INTEGER (FK) | NO | - | User who triggered event |
| email_address | VARCHAR(255) | NO | - | Target email address |
| event_type | VARCHAR(50) | NO | - | Type of verification event |
| event_status | VARCHAR(20) | NO | - | Status: success/failure/rate_limited |
| source_ip | VARCHAR(45) | YES | NULL | Request IP address |
| user_agent | TEXT | YES | NULL | User agent string |
| error_message | TEXT | YES | NULL | Error details if failed |
| brevo_message_id | VARCHAR(255) | YES | NULL | Brevo API message ID |
| brevo_event_data | JSONB | YES | NULL | Raw Brevo webhook data |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Event timestamp |

**Indexes**:
- PRIMARY KEY: `pk_email_verification_events` on (event_id)
- INDEX: `idx_email_verification_events_user_id` on (user_id)
- INDEX: `idx_email_verification_events_user_created` on (user_id, created_at DESC)
- INDEX: `idx_email_verification_events_email` on (email_address)
- INDEX: `idx_email_verification_events_type` on (event_type)

**Constraints**:
- CHECK: `ck_email_verification_events_event_type` - event_type IN ('verification_email_sent', ...)
- CHECK: `ck_email_verification_events_event_status` - event_status IN ('success', 'failure', ...)

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE

---

#### Table: `email_change_requests`
- **Type**: Table
- **Description**: Pending email change requests (before verification)

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| request_id | INTEGER (PK) | NO | auto | Primary key |
| user_id | INTEGER (FK) | NO | - | User requesting change |
| old_email | VARCHAR(255) | NO | - | Current email |
| new_email | VARCHAR(255) | NO | - | Requested new email |
| verification_token | VARCHAR(255) | NO | - | UUID for verifying new email |
| cancellation_token | VARCHAR(255) | NO | - | UUID for cancelling from old email |
| status | VARCHAR(20) | NO | 'pending' | pending/verified/cancelled/expired |
| requested_at | TIMESTAMP WITH TIME ZONE | NO | now() | Request timestamp |
| verified_at | TIMESTAMP WITH TIME ZONE | YES | NULL | Verification timestamp |
| cancelled_at | TIMESTAMP WITH TIME ZONE | YES | NULL | Cancellation timestamp |
| expires_at | TIMESTAMP WITH TIME ZONE | NO | - | Expiration timestamp (24h) |
| source_ip | VARCHAR(45) | YES | NULL | Request IP address |

**Indexes**:
- PRIMARY KEY: `pk_email_change_requests` on (request_id)
- INDEX: `idx_email_change_requests_user_id` on (user_id)
- INDEX: `idx_email_change_requests_status` on (status)
- INDEX: `idx_email_change_requests_expires` on (expires_at) WHERE status='pending'
- UNIQUE INDEX: `idx_email_change_requests_active` on (user_id) WHERE status='pending'

**Constraints**:
- CHECK: `ck_email_change_requests_status` - status IN ('pending', 'verified', 'cancelled', 'expired')
- CHECK: `ck_email_change_requests_emails_different` - old_email <> new_email
- UNIQUE: Only one pending request per user

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE
```

### 9.2 Update Table Count in `db_datamodel.md` Header

**Current** (line 8):
```markdown
**Table Count**: 43 tables (excluding alembic_version)
```

**New**:
```markdown
**Table Count**: 45 tables (excluding alembic_version)
```

**Update Category Counts** (line 8-17):
```markdown
- Authentication & User Management: 7 tables (was 5)
  * Added: email_verification_events, email_change_requests
```

### 9.3 Update `CLAUDE.md`

**Add to "Database-First Design" section**:

```markdown
### Email Verification Tables (F021)
- `email_verification_events`: Audit trail for verification emails (sent, delivered, opened)
- `email_change_requests`: Pending email changes awaiting verification
- Rate limits configured in `podforger_config` table (runtime editable)
```

---

## 10. Risks & Mitigations

### 10.1 Database Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| **Migration fails on production** | LOW | HIGH | • Test migration on staging first<br>• Backup database before migration<br>• Run during low-traffic window<br>• Have rollback script ready |
| **Index creation causes downtime** | LOW | MEDIUM | • Indexes created AFTER table creation<br>• Use CONCURRENTLY option for large tables<br>• Estimated index creation: <30s for 100K users |
| **Foreign key constraint violation** | VERY LOW | HIGH | • Users table already exists<br>• ON DELETE CASCADE prevents orphans<br>• Pre-migration validation checks FK integrity |
| **Config key conflicts** | LOW | LOW | • Use ON CONFLICT DO NOTHING in INSERT<br>• Migration is idempotent (can run multiple times) |

### 10.2 Data Integrity Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| **Multiple pending email changes** | MEDIUM | MEDIUM | • UNIQUE constraint on (user_id) WHERE status='pending'<br>• Database enforces at schema level<br>• Application cannot bypass |
| **Email change to same address** | LOW | LOW | • CHECK constraint: old_email <> new_email<br>• Prevented at database level |
| **Expired tokens not cleaned up** | MEDIUM | LOW | • Scheduled cleanup task (Part 2 scope)<br>• Partial index on expires_at for efficient queries<br>• 30-day retention configurable |

### 10.3 Performance Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| **Rate limit query slow** | LOW | MEDIUM | • Composite index: (user_id, created_at DESC)<br>• Query uses index efficiently<br>• Performance test validates <50ms @ 1000 events |
| **JSONB column slows inserts** | VERY LOW | LOW | • JSONB only for Brevo webhook data (optional)<br>• Majority of events won't have JSONB data<br>• PostgreSQL JSONB is optimized for inserts |
| **Table bloat from audit trail** | MEDIUM | LOW | • 90-day retention limit<br>• Scheduled cleanup (VACUUM ANALYZE)<br>• Partition table by month if >1M events (future) |

### 10.4 Security Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| **Token leakage in logs** | LOW | HIGH | • Tokens NOT logged in application code<br>• Stored only in email_change_requests table<br>• Transmitted only in email links (HTTPS) |
| **Rate limit bypass** | LOW | MEDIUM | • Database-level tracking (cannot bypass)<br>• Admin override logged to security_incidents<br>• IP address tracking for abuse detection |
| **SQL injection in event_type** | VERY LOW | HIGH | • CHECK constraint limits valid values<br>• SQLAlchemy ORM (not raw SQL)<br>• Parameterized queries only |

---

## 11. Open Questions

**Q1: Should we add a `verified_by_admin` field to `users` table?**
- **Answer**: ❌ NO - Use `email_verification_events` with `event_type='admin_manual_verification'`
- **Rationale**: Keeps audit trail in events table, no schema change to users table

**Q2: Should verification tokens have a separate table?**
- **Answer**: ❌ NO - Use FastAPI-Users' existing JWT-based tokens (no storage needed)
- **Rationale**: Simpler implementation, tokens are self-contained and signed

**Q3: Should we track email bounces/opens in separate tables?**
- **Answer**: ❌ NO - Use `email_verification_events` with `event_status='bounced'/'opened'`
- **Rationale**: Single audit trail, simpler queries, Brevo webhook data stored in JSONB

**Q4: How to handle users with pending email changes during migration?**
- **Answer**: ✅ N/A - Feature not yet implemented, no existing pending changes
- **Rationale**: This is a new feature, no backward compatibility needed

---

## Appendix A: Sample Data

### A.1 Email Verification Events Sample

```sql
-- Successful verification email send
INSERT INTO email_verification_events (user_id, email_address, event_type, event_status, source_ip)
VALUES (123, 'user@example.com', 'verification_email_sent', 'success', '192.168.1.1');

-- Rate limited attempt
INSERT INTO email_verification_events (user_id, email_address, event_type, event_status, source_ip, error_message)
VALUES (123, 'user@example.com', 'verification_email_resent', 'rate_limited', '192.168.1.1', 'Exceeded 5 emails per day limit');

-- Brevo webhook: email delivered
INSERT INTO email_verification_events (user_id, email_address, event_type, event_status, brevo_message_id, brevo_event_data)
VALUES (123, 'user@example.com', 'verification_email_sent', 'delivered', 'brevo-msg-abc123', '{"event": "delivered", "ts": 1700000000}');
```

### A.2 Email Change Request Sample

```sql
-- Pending email change request
INSERT INTO email_change_requests (user_id, old_email, new_email, verification_token, cancellation_token, expires_at)
VALUES (
    123,
    'old@example.com',
    'new@example.com',
    'a1b2c3d4-e5f6-4g7h-8i9j-0k1l2m3n4o5p',  -- UUID v4
    'p5o4n3m2-l1k0-j9i8-h7g6-f5e4d3c2b1a0',  -- Different UUID v4
    NOW() + INTERVAL '24 hours'
);
```

---

## Appendix B: ERD Diagram (ASCII)

```
┌─────────────────────────┐
│       users             │
│ ─────────────────────── │
│ PK user_id              │
│    email (UNIQUE)       │
│    is_verified          │◄──────┐
│    ...                  │       │
└─────────────────────────┘       │
                                  │
                                  │ FK user_id
                                  │
        ┌─────────────────────────┴───────────────────────┐
        │                                                 │
        │                                                 │
┌───────▼─────────────────────────┐   ┌─────────────────▼──────────────────┐
│ email_verification_events       │   │ email_change_requests              │
│ ─────────────────────────────── │   │ ────────────────────────────────── │
│ PK event_id                     │   │ PK request_id                      │
│ FK user_id                      │   │ FK user_id                         │
│    email_address                │   │    old_email                       │
│    event_type                   │   │    new_email                       │
│    event_status                 │   │    verification_token (UUID)       │
│    source_ip                    │   │    cancellation_token (UUID)       │
│    brevo_message_id             │   │    status (pending/verified/...)   │
│    brevo_event_data (JSONB)     │   │    expires_at                      │
│    created_at                   │   │    requested_at                    │
└─────────────────────────────────┘   └────────────────────────────────────┘

                    ┌─────────────────────────────┐
                    │   podforger_config          │
                    │ ─────────────────────────── │
                    │ PK config_key               │
                    │    config_value             │
                    │    data_type                │
                    │    category                 │
                    │ ─────────────────────────── │
                    │ email_verification_*        │ (8 config keys)
                    └─────────────────────────────┘
```

---

**Document Version**: 1.0
**Last Updated**: 2025-11-18
**Review Status**: Pending
**Next Steps**: Proceed to Part 2 (Backend Implementation) after database approval
