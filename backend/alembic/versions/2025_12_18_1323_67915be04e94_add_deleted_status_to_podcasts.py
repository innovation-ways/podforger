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
    # Drop the existing check constraint
    op.drop_constraint('ck_podcasts_status', 'podcasts', type_='check')

    # Create new check constraint with 'deleted' added
    op.create_check_constraint(
        'ck_podcasts_status',
        'podcasts',
        "status IN ('active', 'archived', 'deleted')"
    )


def downgrade() -> None:
    # First update any 'deleted' podcasts to 'archived' before reverting constraint
    op.execute("UPDATE podcasts SET status = 'archived' WHERE status = 'deleted'")

    # Drop the new constraint
    op.drop_constraint('ck_podcasts_status', 'podcasts', type_='check')

    # Restore original constraint
    op.create_check_constraint(
        'ck_podcasts_status',
        'podcasts',
        "status IN ('active', 'archived')"
    )
