"""Add index on podcasts.user_id for query optimization

Revision ID: add_idx_user_id
Revises: ddf004_wizard_tables
Create Date: 2025-11-07

Changes:
- Add index idx_podcasts_user_id on podcasts(user_id) for query performance
"""
from alembic import op

# revision identifiers, used by Alembic.
revision = 'add_idx_user_id'
down_revision = 'ddf004_wizard_tables'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add index on podcasts.user_id"""
    op.create_index('idx_podcasts_user_id', 'podcasts', ['user_id'])


def downgrade() -> None:
    """Remove index on podcasts.user_id"""
    op.drop_index('idx_podcasts_user_id', table_name='podcasts')
