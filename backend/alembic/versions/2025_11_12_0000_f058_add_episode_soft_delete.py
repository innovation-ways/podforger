"""F058: Add soft delete support to episodes table

Adds is_active and archived_at fields to episodes table to enable
soft delete pattern consistent with podcasts table.

Revision ID: f058_episode_soft_delete
Revises: 5eaefa98aff4
Create Date: 2025-11-12 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'f058_episode_soft_delete'
down_revision = '5eaefa98aff4'  # Latest migration
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add is_active and archived_at columns to episodes table"""
    # Add is_active column (default true for existing episodes)
    op.add_column(
        'episodes',
        sa.Column(
            'is_active',
            sa.Boolean(),
            nullable=False,
            server_default='true'
        )
    )

    # Add archived_at column (null for active episodes)
    op.add_column(
        'episodes',
        sa.Column(
            'archived_at',
            sa.TIMESTAMP(timezone=True),
            nullable=True
        )
    )

    # Add index for filtering active episodes
    op.create_index(
        'idx_episodes_is_active',
        'episodes',
        ['is_active']
    )


def downgrade() -> None:
    """Remove is_active and archived_at columns from episodes table"""
    op.drop_index('idx_episodes_is_active', table_name='episodes')
    op.drop_column('episodes', 'archived_at')
    op.drop_column('episodes', 'is_active')
