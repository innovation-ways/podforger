"""add_episode_publishing_fields_for_f025

Revision ID: dbe71a0925fb
Revises: f049_usage_fix
Create Date: 2025-11-20 10:01:55.271122

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'dbe71a0925fb'
down_revision: Union[str, None] = 'f049_usage_fix'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add is_public and published_at columns to episodes table."""

    # Add is_public column (NOT NULL with default false)
    op.add_column(
        'episodes',
        sa.Column(
            'is_public',
            sa.Boolean(),
            nullable=False,
            server_default=sa.text('false')
        )
    )

    # Add published_at column (nullable, default NULL)
    op.add_column(
        'episodes',
        sa.Column(
            'published_at',
            sa.TIMESTAMP(timezone=True),
            nullable=True,
            server_default=None
        )
    )

    # Add check constraint for published_at logic
    op.create_check_constraint(
        'check_published_at_requires_public',
        'episodes',
        sa.text(
            "(is_public = false AND published_at IS NULL) OR "
            "(is_public = true)"
        )
    )

    # Add partial index for public episodes (most common query)
    op.create_index(
        'idx_episodes_is_public_published_at',
        'episodes',
        ['is_public', sa.text('published_at DESC')],
        unique=False,
        postgresql_where=sa.text('is_public = true')
    )

    # Add partial index for podcast's public episodes
    op.create_index(
        'idx_episodes_podcast_public',
        'episodes',
        ['podcast_id', 'is_public', sa.text('published_at DESC')],
        unique=False,
        postgresql_where=sa.text('is_public = true')
    )


def downgrade() -> None:
    """Remove is_public and published_at columns from episodes table."""

    # Drop indexes first
    op.drop_index(
        'idx_episodes_podcast_public',
        table_name='episodes',
        postgresql_where=sa.text('is_public = true')
    )
    op.drop_index(
        'idx_episodes_is_public_published_at',
        table_name='episodes',
        postgresql_where=sa.text('is_public = true')
    )

    # Drop check constraint
    op.drop_constraint(
        'check_published_at_requires_public',
        'episodes',
        type_='check'
    )

    # Drop columns
    op.drop_column('episodes', 'published_at')
    op.drop_column('episodes', 'is_public')
