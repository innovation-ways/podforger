"""add_is_public_to_podcasts

Add missing is_public column and index to podcasts table.

Revision ID: c5715cd1a9e6
Revises: 247be5fee275
Create Date: 2025-11-09 16:57:37.120247

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c5715cd1a9e6'
down_revision = '247be5fee275'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add is_public column and index to podcasts table"""
    # Check if column exists
    from sqlalchemy import inspect
    bind = op.get_bind()
    inspector = inspect(bind)
    columns = {col['name'] for col in inspector.get_columns('podcasts')}
    indexes = {idx['name'] for idx in inspector.get_indexes('podcasts')}

    # Add is_public column if not exists
    if 'is_public' not in columns:
        op.add_column(
            'podcasts',
            sa.Column('is_public', sa.Boolean(), nullable=False, server_default='false')
        )

    # Add index if not exists
    if 'idx_podcasts_is_public' not in indexes:
        op.create_index(
            'idx_podcasts_is_public',
            'podcasts',
            ['is_public']
        )


def downgrade() -> None:
    """Remove is_public column and index from podcasts table"""
    op.drop_index('idx_podcasts_is_public', table_name='podcasts')
    op.drop_column('podcasts', 'is_public')
