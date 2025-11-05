"""Rename voice_id to voice_filename in casters table

Revision ID: 015
Revises: 014
Create Date: 2025-10-29
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic
revision = '015'
down_revision = '014'
branch_labels = None
depends_on = None


def upgrade():
    """Rename voice_id column to voice_filename for clarity."""

    # Rename the column
    op.alter_column(
        'casters',
        'voice_id',
        new_column_name='voice_filename',
        existing_type=sa.String(200),
        existing_nullable=False
    )


def downgrade():
    """Revert voice_filename back to voice_id."""

    # Rename the column back
    op.alter_column(
        'casters',
        'voice_filename',
        new_column_name='voice_id',
        existing_type=sa.String(200),
        existing_nullable=False
    )
