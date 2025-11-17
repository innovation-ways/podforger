"""DD-F007 Phase 1: Voice Database Storage

Revision ID: ddf007_phase1_voice_storage
Revises: ddf007_phase1_job_types
Create Date: 2025-11-08 11:00:00.000000

Changes:
- Add voice_sample column to casters (BYTEA for audio data)
- Add voice_sample_content_type column
- Add has_voice_sample generated column
- Make voice_filename nullable (will be populated from DB)

This enables database-backed voice storage, eliminating filesystem dependencies
and allowing hot-reload of voices without worker restarts.
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'ddf007_phase1_voice_storage'
down_revision = 'ddf007_phase1_job_types'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add voice storage columns to casters table"""

    # Add voice storage columns
    op.add_column(
        'casters',
        sa.Column('voice_sample', sa.LargeBinary(), nullable=True)
    )

    op.add_column(
        'casters',
        sa.Column('voice_sample_content_type', sa.String(50), nullable=True)
    )

    # Add generated column for has_voice_sample
    op.execute("""
        ALTER TABLE casters
        ADD COLUMN has_voice_sample BOOLEAN
        GENERATED ALWAYS AS (voice_sample IS NOT NULL) STORED
    """)

    # Make voice_filename nullable (will be populated from DB)
    op.alter_column(
        'casters',
        'voice_filename',
        existing_type=sa.String(200),
        nullable=True
    )


def downgrade() -> None:
    """Remove voice storage columns from casters table"""

    # Remove generated column
    op.drop_column('casters', 'has_voice_sample')

    # Remove voice storage columns
    op.drop_column('casters', 'voice_sample_content_type')
    op.drop_column('casters', 'voice_sample')

    # Make voice_filename NOT NULL again
    op.alter_column(
        'casters',
        'voice_filename',
        existing_type=sa.String(200),
        nullable=False
    )
