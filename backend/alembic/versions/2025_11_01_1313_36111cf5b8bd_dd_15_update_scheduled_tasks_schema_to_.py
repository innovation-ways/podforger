"""DD-15: Update scheduled_tasks schema to match model

This migration updates the scheduled_tasks table to match the ScheduledTask model:
- Renames scheduled_task_id -> schedule_id
- Drops task_name column (redundant)
- Renames schedule_expression -> cron_expression
- Renames task_config -> payload_template (with JSONB type)
- Renames last_run_date -> last_run
- Renames next_run_date -> next_run
- Adds description column
- Adds last_task_id column
- Adds updated_date column

Revision ID: 36111cf5b8bd
Revises: 2e242756ba3a
Create Date: 2025-11-01 13:13:08.732453

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '36111cf5b8bd'
down_revision = '2e242756ba3a'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Drop the unique constraint on task_name before we drop the column
    op.drop_constraint('uq_scheduled_tasks_task_name', 'scheduled_tasks', type_='unique')

    # Rename primary key column
    op.alter_column('scheduled_tasks', 'scheduled_task_id', new_column_name='schedule_id')

    # Drop task_name column (redundant with task_type)
    op.drop_column('scheduled_tasks', 'task_name')

    # Rename schedule_expression to cron_expression
    op.alter_column('scheduled_tasks', 'schedule_expression', new_column_name='cron_expression')

    # Rename and update task_config to payload_template (JSON -> JSONB)
    op.alter_column('scheduled_tasks', 'task_config',
                    new_column_name='payload_template',
                    type_=postgresql.JSONB(astext_type=sa.Text()),
                    server_default='{}',
                    nullable=False)

    # Rename date columns
    op.alter_column('scheduled_tasks', 'last_run_date', new_column_name='last_run')
    op.alter_column('scheduled_tasks', 'next_run_date', new_column_name='next_run')

    # Add new columns
    op.add_column('scheduled_tasks', sa.Column('description', sa.Text(), nullable=True,
                                                comment='Human-readable description of this scheduled task'))
    op.add_column('scheduled_tasks', sa.Column('last_task_id', sa.Integer(), nullable=True,
                                                comment='Task ID of last enqueued task'))
    op.add_column('scheduled_tasks', sa.Column('updated_date', sa.TIMESTAMP(timezone=True),
                                                nullable=False, server_default=sa.text('now()'),
                                                comment='When this schedule was last updated'))

    # Add indexes
    op.create_index(op.f('ix_scheduled_tasks_is_active'), 'scheduled_tasks', ['is_active'], unique=False)
    op.create_index(op.f('ix_scheduled_tasks_next_run'), 'scheduled_tasks', ['next_run'], unique=False)
    op.create_index(op.f('ix_scheduled_tasks_task_type'), 'scheduled_tasks', ['task_type'], unique=False)


def downgrade() -> None:
    # Drop indexes
    op.drop_index(op.f('ix_scheduled_tasks_task_type'), table_name='scheduled_tasks')
    op.drop_index(op.f('ix_scheduled_tasks_next_run'), table_name='scheduled_tasks')
    op.drop_index(op.f('ix_scheduled_tasks_is_active'), table_name='scheduled_tasks')

    # Drop new columns
    op.drop_column('scheduled_tasks', 'updated_date')
    op.drop_column('scheduled_tasks', 'last_task_id')
    op.drop_column('scheduled_tasks', 'description')

    # Rename date columns back
    op.alter_column('scheduled_tasks', 'next_run', new_column_name='next_run_date')
    op.alter_column('scheduled_tasks', 'last_run', new_column_name='last_run_date')

    # Rename and revert payload_template to task_config (JSONB -> JSON)
    op.alter_column('scheduled_tasks', 'payload_template',
                    new_column_name='task_config',
                    type_=sa.JSON(),
                    nullable=True,
                    server_default=None)

    # Rename cron_expression back to schedule_expression
    op.alter_column('scheduled_tasks', 'cron_expression', new_column_name='schedule_expression')

    # Add back task_name column (will be empty for existing records)
    op.add_column('scheduled_tasks', sa.Column('task_name', sa.String(length=200), nullable=False, server_default=''))

    # Rename primary key column back
    op.alter_column('scheduled_tasks', 'schedule_id', new_column_name='scheduled_task_id')

    # Recreate unique constraint
    op.create_unique_constraint('uq_scheduled_tasks_task_name', 'scheduled_tasks', ['task_name'])
