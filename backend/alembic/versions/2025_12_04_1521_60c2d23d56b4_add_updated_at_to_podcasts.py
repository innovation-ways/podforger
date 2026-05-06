"""add_updated_at_to_podcasts

Revision ID: 60c2d23d56b4
Revises: bbd45b4f7164
Create Date: 2025-12-04 15:21:37.787920

This migration adds an updated_at timestamp column to the podcasts table.
This timestamp is used for cache-busting cover image URLs.

When a podcast is updated (including cover image uploads), updated_at is set
to the current time. The API appends this timestamp to cover_image_url as a
query parameter (e.g., /api/v1/podcasts/10/cover?v=1733324400), forcing
browsers to fetch fresh images after updates.

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '60c2d23d56b4'
down_revision = 'bbd45b4f7164'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add updated_at column to podcasts table."""
    # Add updated_at column with default to now() for new records
    # and initialize existing records with their created_date
    op.add_column(
        'podcasts',
        sa.Column(
            'updated_at',
            sa.TIMESTAMP(timezone=True),
            nullable=True,
            server_default=sa.func.now()
        )
    )

    # Set existing records' updated_at to their created_date
    op.execute("UPDATE podcasts SET updated_at = created_date WHERE updated_at IS NULL")

    # Now make it non-nullable
    op.alter_column('podcasts', 'updated_at', nullable=False)


def downgrade() -> None:
    """Remove updated_at column from podcasts table."""
    op.drop_column('podcasts', 'updated_at')
