"""drop_unused_cover_image_url_column

Revision ID: bbd45b4f7164
Revises: f070_nextauth_migration
Create Date: 2025-12-04 14:55:36.158221

This migration removes the unused cover_image_url column from the podcasts table.

Background:
- The cover_image_url column was originally designed to store filesystem paths
- Cover images are now stored directly in the database using:
  - cover_image (BYTEA) - binary image data
  - cover_image_content_type (VARCHAR) - MIME type
- The cover_image_url column has been empty/unused since the switch to BYTEA storage
- API responses generate cover_image_url dynamically as: /api/v1/podcasts/{id}/cover
- Removing this column eliminates confusion between the unused DB column and
  the dynamically generated API response field

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'bbd45b4f7164'
down_revision = 'f070_nextauth_migration'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Drop the unused cover_image_url column from podcasts table."""
    op.drop_column('podcasts', 'cover_image_url')


def downgrade() -> None:
    """Re-add the cover_image_url column (empty, as it was never used)."""
    op.add_column(
        'podcasts',
        sa.Column('cover_image_url', sa.String(500), nullable=True)
    )
