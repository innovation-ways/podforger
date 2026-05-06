"""rename_voice_id_to_voice_filename

Revision ID: f619c6a5664e
Revises: f0feed83e9f2
Create Date: 2025-10-29 15:11:50.180388

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f619c6a5664e'
down_revision = 'f0feed83e9f2'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Rename voice_id column to voice_filename for clarity
    op.alter_column(
        'casters',
        'voice_id',
        new_column_name='voice_filename',
        existing_type=sa.String(200),
        existing_nullable=False
    )


def downgrade() -> None:
    # Rename voice_filename back to voice_id
    op.alter_column(
        'casters',
        'voice_filename',
        new_column_name='voice_id',
        existing_type=sa.String(200),
        existing_nullable=False
    )
