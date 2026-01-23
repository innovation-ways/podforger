"""F113: Add default cover filename to content areas

Revision ID: f113_default_covers
Revises: f111_tts_parallelization
Create Date: 2026-01-23

Adds the default_cover_filename column to the content_areas table.
This column stores the filename of the default cover image for each
content area, enabling content-area-specific default podcast covers.
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = "f113_default_covers"
down_revision = "f111_tts_parallelization"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add default_cover_filename column to content_areas table."""
    op.add_column(
        "content_areas",
        sa.Column("default_cover_filename", sa.String(100), nullable=True)
    )


def downgrade() -> None:
    """Remove default_cover_filename column from content_areas table."""
    op.drop_column("content_areas", "default_cover_filename")
