"""add_deleted_status_to_podcasts

Revision ID: 67915be04e94
Revises: f394c5ed62e2
Create Date: 2025-12-18 13:23:06.725617

Adds 'deleted' as a valid status value for soft-deleting podcasts.
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '67915be04e94'
down_revision = 'f394c5ed62e2'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Drop existing check constraints using raw SQL with IF EXISTS
    # This avoids transaction abort when constraints don't exist
    #
    # Note: The naming convention in database.py is:
    # "ck": "ck_%(table_name)s_%(constraint_name)s"
    # So 'ck_podcasts_status' becomes 'ck_podcasts_ck_podcasts_status'
    # And 'status' becomes 'ck_podcasts_status'
    conn = op.get_bind()

    # Known possible constraint names from different migrations
    constraint_names = [
        'ck_podcasts_status',  # If created with name='status'
        'ck_podcasts_ck_podcasts_status',  # If created with name='ck_podcasts_status'
        'podcasts_status_check',  # Alternative naming
        'ck_podcasts_podcasts_status_check',  # Other possible naming
    ]

    for name in constraint_names:
        conn.execute(sa.text(f'ALTER TABLE podcasts DROP CONSTRAINT IF EXISTS "{name}"'))

    # Create new check constraint with 'deleted' added
    # Using 'status' as the name, which will become 'ck_podcasts_status' per naming convention
    op.create_check_constraint(
        'status',
        'podcasts',
        "status IN ('active', 'archived', 'deleted')"
    )


def downgrade() -> None:
    # First update any 'deleted' podcasts to 'archived' before reverting constraint
    op.execute("UPDATE podcasts SET status = 'archived' WHERE status = 'deleted'")

    # Drop the constraint (named 'ck_podcasts_status' per naming convention)
    conn = op.get_bind()
    conn.execute(sa.text('ALTER TABLE podcasts DROP CONSTRAINT IF EXISTS "ck_podcasts_status"'))

    # Restore original constraint
    op.create_check_constraint(
        'status',
        'podcasts',
        "status IN ('active', 'archived')"
    )
