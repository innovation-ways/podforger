"""add_voice_file_to_casters

Adds voice_file column to casters table for DD-09 voice file upload support.
Changes voice_provider and voice_id from NOT NULL to nullable.

Revision ID: a1b5872a007d
Revises: 962d5e257b03
Create Date: 2025-10-26 11:34:24.715231

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a1b5872a007d'
down_revision = '962d5e257b03'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add voice_file column for voice sample uploads
    op.add_column('casters', sa.Column('voice_file', sa.String(255), nullable=True))

    # Make voice_provider and voice_id nullable (for DD-09 voice file upload workflow)
    op.alter_column('casters', 'voice_provider', nullable=True)
    op.alter_column('casters', 'voice_id', nullable=True)


def downgrade() -> None:
    # Remove voice_file column
    op.drop_column('casters', 'voice_file')

    # Restore voice_provider and voice_id to NOT NULL
    op.alter_column('casters', 'voice_provider', nullable=False)
    op.alter_column('casters', 'voice_id', nullable=False)
