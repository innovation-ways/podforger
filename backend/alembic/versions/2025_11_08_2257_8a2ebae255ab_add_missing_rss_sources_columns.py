"""add_missing_rss_sources_columns

Revision ID: 8a2ebae255ab
Revises: b72d1944fce6
Create Date: 2025-11-08 22:57:00.314613

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '8a2ebae255ab'
down_revision = '0208a9ac0c9a'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add missing columns to rss_sources table
    op.add_column('rss_sources', sa.Column('description', sa.Text(), nullable=True))
    op.add_column('rss_sources', sa.Column('category', sa.String(length=100), nullable=True))
    op.add_column('rss_sources', sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')))


def downgrade() -> None:
    # Remove added columns
    op.drop_column('rss_sources', 'updated_at')
    op.drop_column('rss_sources', 'category')
    op.drop_column('rss_sources', 'description')
