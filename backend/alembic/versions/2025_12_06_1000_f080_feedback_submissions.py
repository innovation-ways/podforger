"""F080: Add feedback_submissions table

Revision ID: f080_feedback
Revises: 60c2d23d56b4
Create Date: 2025-12-06

This migration creates the feedback_submissions table for F080: User Feedback
& Communication System. Supports feedback, newsletter signups, waitlist entries,
contact forms, and issue reports from both authenticated and anonymous users.

Features:
- Rate limiting support via ip_address + created_date index
- Optional user association (nullable user_id for anonymous submissions)
- Status workflow (new -> in_review -> responded -> resolved -> archived/spam)
- Admin notes for internal tracking

See: docs/design/DD-F080-Feedback-System.md
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f080_feedback'
down_revision = '60c2d23d56b4'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create feedback_submissions table with indexes and constraints."""
    op.create_table(
        'feedback_submissions',
        # Primary Key
        sa.Column('feedback_id', sa.Integer(), primary_key=True, autoincrement=True),

        # User Association (nullable for anonymous)
        sa.Column(
            'user_id',
            sa.Integer(),
            sa.ForeignKey('users.user_id', ondelete='SET NULL'),
            nullable=True
        ),

        # Core Fields
        sa.Column('feedback_type', sa.String(50), nullable=False),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('subject', sa.String(500), nullable=True),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('product_interest', sa.String(100), nullable=True),

        # Admin Management
        sa.Column('status', sa.String(20), nullable=False, server_default='new'),
        sa.Column('admin_notes', sa.Text(), nullable=True),

        # Rate Limiting & Debugging
        sa.Column('ip_address', sa.String(45), nullable=False),
        sa.Column('user_agent', sa.String(500), nullable=True),
        sa.Column('source_page', sa.String(500), nullable=True),

        # Timestamps
        sa.Column(
            'created_date',
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now()
        ),
        sa.Column(
            'updated_date',
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now()
        ),
    )

    # Create indexes for efficient queries
    op.create_index(
        'idx_feedback_user_id',
        'feedback_submissions',
        ['user_id'],
        postgresql_where=sa.text('user_id IS NOT NULL')
    )
    op.create_index(
        'idx_feedback_status',
        'feedback_submissions',
        ['status']
    )
    op.create_index(
        'idx_feedback_type',
        'feedback_submissions',
        ['feedback_type']
    )
    op.create_index(
        'idx_feedback_email',
        'feedback_submissions',
        ['email']
    )
    op.create_index(
        'idx_feedback_created',
        'feedback_submissions',
        [sa.text('created_date DESC')]
    )
    op.create_index(
        'idx_feedback_rate_limit',
        'feedback_submissions',
        ['ip_address', 'created_date']
    )

    # Status constraint - limit valid status values
    op.create_check_constraint(
        'ck_feedback_status',
        'feedback_submissions',
        "status IN ('new', 'in_review', 'responded', 'resolved', 'archived', 'spam')"
    )


def downgrade() -> None:
    """Drop feedback_submissions table."""
    op.drop_table('feedback_submissions')
