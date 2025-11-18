"""Add email verification tables and configuration

Revision ID: 021emailverif
Revises: b72d1944fce6
Create Date: 2025-11-18 16:50:00.000000

F021: Email Verification Enforcement (Part 1 - Database Schema)
Creates email_verification_events and email_change_requests tables
for tracking verification attempts and managing secure email changes.
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "021emailverif"
down_revision = "f058_episode_soft_delete"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    Add tables and configuration for email verification enforcement.

    This migration creates:
    1. email_verification_events table - Audit trail for all verification attempts
    2. email_change_requests table - Manage secure email change workflow
    3. 8 configuration entries in podforger_config - Runtime-editable rate limits

    Performance: Estimated <5 seconds on 100K users table (no data migration)
    Downtime: Zero (new tables not yet used by application)
    """

    # ===================================================================
    # 1. Create email_verification_events table
    # ===================================================================
    # Purpose: Track all email verification attempts for abuse detection and auditing
    # Expected volume: ~10-50 events per user (rate-limited to 5/day)
    # Retention: 90 days (configured in podforger_config)
    op.create_table(
        "email_verification_events",
        sa.Column("event_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("email_address", sa.String(255), nullable=False),
        sa.Column("event_type", sa.String(50), nullable=False),
        sa.Column("event_status", sa.String(20), nullable=False),
        sa.Column("source_ip", sa.String(45), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("brevo_message_id", sa.String(255), nullable=True),
        sa.Column("brevo_event_data", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("event_id", name="pk_email_verification_events"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.user_id"],
            name="fk_email_verification_events_user_id",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "event_type IN ('verification_email_sent', 'verification_email_resent', 'verification_completed', "
            "'verification_failed', 'email_change_verification_sent', 'email_change_notification_sent', "
            "'email_change_completed', 'email_change_cancelled')",
            name="ck_email_verification_events_event_type",
        ),
        sa.CheckConstraint(
            "event_status IN ('success', 'failure', 'rate_limited', 'bounced', 'delivered', 'opened')",
            name="ck_email_verification_events_event_status",
        ),
    )

    # Indexes for email_verification_events
    # idx_email_verification_events_user_id: Lookup all events for a user
    op.create_index(
        "ix_email_verification_events_user_id", "email_verification_events", ["user_id"]
    )

    # ix_email_verification_events_user_created: Rate limiting queries (last 24 hours)
    # DESC index for efficient time-based queries
    op.create_index(
        "ix_email_verification_events_user_created",
        "email_verification_events",
        ["user_id", sa.text("created_at DESC")],
    )

    # ix_email_verification_events_email_address: Track verification by email address
    op.create_index(
        "ix_email_verification_events_email_address", "email_verification_events", ["email_address"]
    )

    # ix_email_verification_events_created_at: For audit queries and cleanup tasks
    op.create_index(
        "ix_email_verification_events_created_at", "email_verification_events", ["created_at"]
    )

    # ===================================================================
    # 2. Create email_change_requests table
    # ===================================================================
    # Purpose: Track pending email change requests (before new email is verified)
    # Security: "Double Verification" - verify new email + notify old email
    # Expected volume: 1-3 pending requests per user (rate-limited to 3/week)
    # Retention: 180 days after completion/cancellation (configured)
    op.create_table(
        "email_change_requests",
        sa.Column("request_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("old_email", sa.String(255), nullable=False),
        sa.Column("new_email", sa.String(255), nullable=False),
        sa.Column("verification_token", sa.String(255), nullable=False),
        sa.Column("cancellation_token", sa.String(255), nullable=False),
        sa.Column("status", sa.String(20), server_default="pending", nullable=False),
        sa.Column(
            "requested_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("verified_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("cancelled_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("expires_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("source_ip", sa.String(45), nullable=True),
        sa.Column("completed_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("request_id", name="pk_email_change_requests"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.user_id"],
            name="fk_email_change_requests_user_id",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'verified', 'cancelled', 'expired')",
            name="ck_email_change_requests_status",
        ),
        sa.CheckConstraint(
            "old_email <> new_email", name="ck_email_change_requests_emails_different"
        ),
    )

    # Indexes for email_change_requests
    # ix_email_change_requests_user_id: Lookup requests for a user
    op.create_index("ix_email_change_requests_user_id", "email_change_requests", ["user_id"])

    # ix_email_change_requests_verification_token: Fast lookup during verification
    op.create_index(
        "ix_email_change_requests_verification_token",
        "email_change_requests",
        ["verification_token"],
    )

    # ix_email_change_requests_cancellation_token: Fast lookup during cancellation
    op.create_index(
        "ix_email_change_requests_cancellation_token",
        "email_change_requests",
        ["cancellation_token"],
    )

    # ix_email_change_requests_expires: Find expired requests for cleanup (partial index)
    op.create_index(
        "ix_email_change_requests_expires",
        "email_change_requests",
        ["expires_at"],
        postgresql_where=sa.text("status = 'pending'"),
    )

    # ix_email_change_requests_active: Enforce only one pending request per user (partial unique index)
    op.create_index(
        "ix_email_change_requests_active",
        "email_change_requests",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("status = 'pending'"),
    )

    # ===================================================================
    # 3. Insert configuration entries
    # ===================================================================
    # Purpose: Runtime-configurable rate limits and timeouts (editable by admin)
    # Module: 'email_verification' for easy admin UI filtering
    # Idempotency: ON CONFLICT DO NOTHING allows safe re-run of migration
    # Defaults: Conservative limits (5/day emails, 24h expiry, 90d retention)
    op.execute("""
        INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
        VALUES
            ('email_verification', 'email_verification_rate_limit_per_day', '5', 'integer', 'Maximum verification emails per user per day', true),
            ('email_verification', 'email_verification_rate_limit_window_hours', '24', 'integer', 'Time window for rate limiting (hours)', true),
            ('email_verification', 'email_change_rate_limit_per_week', '3', 'integer', 'Maximum email change requests per user per week', true),
            ('email_verification', 'email_verification_token_expiry_hours', '24', 'integer', 'Verification token expiration (hours)', true),
            ('email_verification', 'email_change_request_expiry_hours', '48', 'integer', 'Email change request expiration (hours)', true),
            ('email_verification', 'email_verification_events_retention_days', '90', 'integer', 'Days to retain verification events for audit', true),
            ('email_verification', 'email_change_requests_retention_days', '180', 'integer', 'Days to retain completed/cancelled requests', true),
            ('email_verification', 'email_verification_max_failures_before_lockout', '5', 'integer', 'Max failed verifications before account review', true)
        ON CONFLICT (module, config_key) DO NOTHING;
    """)


def downgrade() -> None:
    """
    Remove email verification tables and configuration.

    WARNING: This will delete all verification audit data and pending email changes.
    Safe to run: Yes (tables are new, no production data yet)
    Data loss: Minimal (only audit events and pending requests)
    Downtime: Zero (feature not yet enabled in application)
    """

    # Drop indexes first (in reverse order of creation)
    # Required: PostgreSQL requires dropping indexes before dropping tables
    op.drop_index("ix_email_change_requests_active", table_name="email_change_requests")
    op.drop_index("ix_email_change_requests_expires", table_name="email_change_requests")
    op.drop_index("ix_email_change_requests_cancellation_token", table_name="email_change_requests")
    op.drop_index("ix_email_change_requests_verification_token", table_name="email_change_requests")
    op.drop_index("ix_email_change_requests_user_id", table_name="email_change_requests")

    op.drop_index("ix_email_verification_events_created_at", table_name="email_verification_events")
    op.drop_index(
        "ix_email_verification_events_email_address", table_name="email_verification_events"
    )
    op.drop_index(
        "ix_email_verification_events_user_created", table_name="email_verification_events"
    )
    op.drop_index("ix_email_verification_events_user_id", table_name="email_verification_events")

    # Drop tables (CASCADE will remove foreign keys)
    op.drop_table("email_change_requests")
    op.drop_table("email_verification_events")

    # Remove configuration entries
    op.execute("""
        DELETE FROM podforger_config
        WHERE module = 'email_verification'
        AND config_key IN (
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
