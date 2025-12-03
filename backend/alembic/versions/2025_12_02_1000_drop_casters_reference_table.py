"""Drop redundant casters_reference table

Revision ID: drop_casters_reference
Revises: fix_run_status_constraint
Create Date: 2025-12-02

The casters_reference table (DD-17) is redundant with casters_ref (DD-F004).
Only casters_ref is actively used by the application:
- casters.caster_ref_id FK points to casters_ref
- Podcast wizard API uses casters_ref
- Frontend uses casters_ref

The casters_reference table has no FK relationships and is not used.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'drop_casters_reference'
down_revision: Union[str, None] = 'fix_run_status_constraint'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Drop indexes first (if they exist)
    op.execute('DROP INDEX IF EXISTS idx_casters_reference_language')
    op.execute('DROP INDEX IF EXISTS idx_casters_reference_active')
    op.execute('DROP INDEX IF EXISTS idx_casters_reference_name')

    # Drop the redundant table
    op.drop_table('casters_reference')


def downgrade() -> None:
    # Recreate casters_reference table (DD-17 original schema)
    op.create_table(
        'casters_reference',
        sa.Column('caster_ref_id', sa.Integer(), nullable=False),
        sa.Column('caster_name', sa.String(length=100), nullable=False),
        sa.Column('voice_provider', sa.String(length=50), nullable=False),
        sa.Column('voice_model', sa.String(length=100), nullable=True),
        sa.Column('voice_filename', sa.String(length=255), nullable=True),
        sa.Column('personality_traits', sa.Text(), nullable=True),
        sa.Column('speaking_style', sa.Text(), nullable=True),
        sa.Column('bio', sa.Text(), nullable=True),
        sa.Column('gender', sa.String(length=20), nullable=True),
        sa.Column('age_range', sa.String(length=20), nullable=True),
        sa.Column('accent', sa.String(length=50), nullable=True),
        sa.Column('language', sa.String(length=10), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('caster_ref_id')
    )

    # Recreate indexes
    op.create_index('idx_casters_reference_name', 'casters_reference', ['caster_name'])
    op.create_index('idx_casters_reference_active', 'casters_reference', ['is_active'])
    op.create_index('idx_casters_reference_language', 'casters_reference', ['language'])
