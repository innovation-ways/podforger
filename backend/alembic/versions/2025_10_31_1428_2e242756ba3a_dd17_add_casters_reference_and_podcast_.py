"""dd17_add_casters_reference_and_podcast_is_public

Revision ID: 2e242756ba3a
Revises: f619c6a5664e
Create Date: 2025-10-31 14:28:54.997268

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '2e242756ba3a'
down_revision = 'f619c6a5664e'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create casters_reference table for global caster templates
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

    # Create indexes for casters_reference
    op.create_index('idx_casters_reference_name', 'casters_reference', ['caster_name'])
    op.create_index('idx_casters_reference_active', 'casters_reference', ['is_active'])
    op.create_index('idx_casters_reference_language', 'casters_reference', ['language'])

    # Add is_public column to podcasts table
    op.add_column('podcasts', sa.Column('is_public', sa.Boolean(), nullable=False, server_default=sa.text('false')))

    # Create index for is_public column for efficient filtering
    op.create_index('idx_podcasts_is_public', 'podcasts', ['is_public'])


def downgrade() -> None:
    # Remove index for is_public column
    op.drop_index('idx_podcasts_is_public', table_name='podcasts')

    # Remove is_public column from podcasts table
    op.drop_column('podcasts', 'is_public')

    # Drop indexes for casters_reference
    op.drop_index('idx_casters_reference_language', table_name='casters_reference')
    op.drop_index('idx_casters_reference_active', table_name='casters_reference')
    op.drop_index('idx_casters_reference_name', table_name='casters_reference')

    # Drop casters_reference table
    op.drop_table('casters_reference')
