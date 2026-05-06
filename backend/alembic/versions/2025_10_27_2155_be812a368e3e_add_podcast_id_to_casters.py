"""add_podcast_id_to_casters

Revision ID: be812a368e3e
Revises: c402429861e0
Create Date: 2025-10-27 21:55:47.228438

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'be812a368e3e'
down_revision = 'c402429861e0'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add podcast_id column to casters table
    op.add_column('casters', sa.Column('podcast_id', sa.Integer(), nullable=True))

    # Add foreign key constraint
    op.create_foreign_key(
        'fk_casters_podcast_id',
        'casters',
        'podcasts',
        ['podcast_id'],
        ['podcast_id'],
        ondelete='CASCADE'
    )

    # Note: Existing casters without podcast_id will have NULL values
    # In production, you would need to populate this field for existing casters
    # before making it NOT NULL


def downgrade() -> None:
    # Drop foreign key constraint
    op.drop_constraint('fk_casters_podcast_id', 'casters', type_='foreignkey')

    # Drop podcast_id column
    op.drop_column('casters', 'podcast_id')
