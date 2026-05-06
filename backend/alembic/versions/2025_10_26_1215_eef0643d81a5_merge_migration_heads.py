"""merge_migration_heads

Revision ID: eef0643d81a5
Revises: a1b2c3d4e5f6, a1b5872a007d
Create Date: 2025-10-26 12:15:50.305113

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'eef0643d81a5'
down_revision = ('a1b2c3d4e5f6', 'a1b5872a007d')
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
