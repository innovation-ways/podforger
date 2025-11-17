"""Fix RSS sources admin fields

Add missing fields for admin CRUD: description, category, updated_at

Revision ID: fix_rss_sources_admin
Revises: ddf004_wizard_tables
Create Date: 2025-11-07 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fix_rss_sources_admin'
down_revision: Union[str, None] = 'ddf004_wizard_tables'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add missing fields to rss_sources table."""
    # Helper function to check if column exists
    from sqlalchemy import inspect
    bind = op.get_bind()
    inspector = inspect(bind)
    columns = {col['name'] for col in inspector.get_columns('rss_sources')}
    indexes = {idx['name'] for idx in inspector.get_indexes('rss_sources')}

    # Add description field (if not exists)
    if 'description' not in columns:
        op.add_column(
            'rss_sources',
            sa.Column('description', sa.Text(), nullable=True)
        )

    # Add category field (if not exists)
    if 'category' not in columns:
        op.add_column(
            'rss_sources',
            sa.Column('category', sa.String(length=100), nullable=True)
        )

    # Add updated_at timestamp field (if not exists)
    if 'updated_at' not in columns:
        op.add_column(
            'rss_sources',
            sa.Column(
                'updated_at',
                sa.TIMESTAMP(timezone=True),
                nullable=False,
                server_default=sa.text('now()')
            )
        )

    # Create index on category for filtering (if not exists)
    if 'ix_rss_sources_category' not in indexes:
        op.create_index(
            op.f('ix_rss_sources_category'),
            'rss_sources',
            ['category']
        )


def downgrade() -> None:
    """Remove added fields from rss_sources table."""
    op.drop_index(op.f('ix_rss_sources_category'), table_name='rss_sources')
    op.drop_column('rss_sources', 'updated_at')
    op.drop_column('rss_sources', 'category')
    op.drop_column('rss_sources', 'description')
