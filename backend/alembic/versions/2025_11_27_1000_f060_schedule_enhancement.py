"""DD-F060: Podcast Episode Scheduling Enhancement

Revision ID: f060_schedule_enhancement
Revises: 17205d509735
Create Date: 2025-11-27

Changes:
1. Add schedule_run_history table - Track execution history (30-day retention)
2. Add user_notifications table - In-app notifications for badge system
3. Modify scheduled_tasks table - Add pause_reason, last_error_message, consecutive_failures, user_timezone
4. Modify user_preferences table - Add timezone column
5. Add rtf_schedule_value config to podforger_config
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB


# revision identifiers, used by Alembic.
revision: str = 'f060_schedule_enhancement'
down_revision: Union[str, None] = '17205d509735'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Apply DD-F060 database changes."""

    # ========== 1. Create schedule_run_history table ==========
    op.create_table(
        'schedule_run_history',
        sa.Column('run_id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            'schedule_id',
            sa.Integer(),
            sa.ForeignKey('scheduled_tasks.schedule_id', ondelete='CASCADE'),
            nullable=False
        ),
        sa.Column(
            'podcast_id',
            sa.Integer(),
            sa.ForeignKey('podcasts.podcast_id', ondelete='SET NULL'),
            nullable=True
        ),
        sa.Column(
            'episode_id',
            sa.Integer(),
            sa.ForeignKey('episodes.episode_id', ondelete='SET NULL'),
            nullable=True
        ),
        sa.Column('run_status', sa.String(20), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('duration_ms', sa.Integer(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('quota_info', JSONB, nullable=True),
        sa.Column('created_date', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "run_status IN ('success', 'failed', 'skipped_quota', 'skipped_paused')",
            name='ck_schedule_run_history_run_status'
        )
    )

    # Create indexes for schedule_run_history
    op.create_index(
        'idx_schedule_run_history_schedule_id',
        'schedule_run_history',
        ['schedule_id']
    )
    op.create_index(
        'idx_schedule_run_history_podcast_id',
        'schedule_run_history',
        ['podcast_id']
    )
    op.create_index(
        'idx_schedule_run_history_created_date',
        'schedule_run_history',
        ['created_date']
    )
    op.create_index(
        'idx_schedule_run_history_run_status',
        'schedule_run_history',
        ['run_status']
    )

    # ========== 2. Create user_notifications table ==========
    op.create_table(
        'user_notifications',
        sa.Column('notification_id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            'user_id',
            sa.Integer(),
            sa.ForeignKey('users.user_id', ondelete='CASCADE'),
            nullable=False
        ),
        sa.Column('notification_type', sa.String(50), nullable=False),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('related_entity_type', sa.String(50), nullable=True),
        sa.Column('related_entity_id', sa.Integer(), nullable=True),
        sa.Column('is_read', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('action_url', sa.String(500), nullable=True),
        sa.Column('created_date', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "notification_type IN ('schedule_paused', 'quota_insufficient', 'episode_failed', 'episode_completed')",
            name='ck_user_notifications_notification_type'
        )
    )

    # Create indexes for user_notifications
    op.create_index(
        'idx_user_notifications_user_id',
        'user_notifications',
        ['user_id']
    )
    op.create_index(
        'idx_user_notifications_unread',
        'user_notifications',
        ['user_id', 'is_read'],
        postgresql_where=sa.text('is_read = false')
    )
    op.create_index(
        'idx_user_notifications_created_date',
        'user_notifications',
        ['created_date']
    )

    # ========== 3. Modify scheduled_tasks table ==========
    op.add_column(
        'scheduled_tasks',
        sa.Column('pause_reason', sa.String(50), nullable=True)
    )
    op.add_column(
        'scheduled_tasks',
        sa.Column('last_error_message', sa.Text(), nullable=True)
    )
    op.add_column(
        'scheduled_tasks',
        sa.Column('consecutive_failures', sa.Integer(), nullable=False, server_default='0')
    )
    op.add_column(
        'scheduled_tasks',
        sa.Column('user_timezone', sa.String(50), nullable=True)
    )

    # Add constraint for pause_reason values
    op.create_check_constraint(
        'ck_scheduled_tasks_pause_reason',
        'scheduled_tasks',
        "pause_reason IS NULL OR pause_reason IN ('manual', 'failure', 'quota_exhausted')"
    )

    # ========== 4. Modify user_preferences table ==========
    op.add_column(
        'user_preferences',
        sa.Column('timezone', sa.String(50), nullable=False, server_default='UTC')
    )

    # Add email notification preference for schedule events
    op.add_column(
        'user_preferences',
        sa.Column('email_on_schedule_paused', sa.Boolean(), nullable=False, server_default='true')
    )
    op.add_column(
        'user_preferences',
        sa.Column('email_on_quota_insufficient', sa.Boolean(), nullable=False, server_default='true')
    )

    # ========== 5. Add rtf_schedule_value config ==========
    op.execute("""
        INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
        VALUES (
            'global',
            'rtf_schedule_value',
            '1.0',
            'float',
            'Real-time factor for episode generation timing. Pre-launch offset = target_duration * rtf_value. Default 1.0 means episodes start generating target_duration minutes before scheduled time.',
            true
        )
        ON CONFLICT (module, config_key) DO NOTHING
    """)


def downgrade() -> None:
    """Revert DD-F060 database changes."""

    # ========== 5. Remove rtf_schedule_value config ==========
    op.execute("""
        DELETE FROM podforger_config
        WHERE module = 'global' AND config_key = 'rtf_schedule_value'
    """)

    # ========== 4. Revert user_preferences changes ==========
    op.drop_column('user_preferences', 'email_on_quota_insufficient')
    op.drop_column('user_preferences', 'email_on_schedule_paused')
    op.drop_column('user_preferences', 'timezone')

    # ========== 3. Revert scheduled_tasks changes ==========
    op.drop_constraint('ck_scheduled_tasks_pause_reason', 'scheduled_tasks', type_='check')
    op.drop_column('scheduled_tasks', 'user_timezone')
    op.drop_column('scheduled_tasks', 'consecutive_failures')
    op.drop_column('scheduled_tasks', 'last_error_message')
    op.drop_column('scheduled_tasks', 'pause_reason')

    # ========== 2. Drop user_notifications table ==========
    op.drop_index('idx_user_notifications_created_date', table_name='user_notifications')
    op.drop_index('idx_user_notifications_unread', table_name='user_notifications')
    op.drop_index('idx_user_notifications_user_id', table_name='user_notifications')
    op.drop_table('user_notifications')

    # ========== 1. Drop schedule_run_history table ==========
    op.drop_index('idx_schedule_run_history_run_status', table_name='schedule_run_history')
    op.drop_index('idx_schedule_run_history_created_date', table_name='schedule_run_history')
    op.drop_index('idx_schedule_run_history_podcast_id', table_name='schedule_run_history')
    op.drop_index('idx_schedule_run_history_schedule_id', table_name='schedule_run_history')
    op.drop_table('schedule_run_history')
