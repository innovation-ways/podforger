"""merge_migration_heads_nov9

Revision ID: 247be5fee275
Revises: 8a2ebae255ab, b72d1944fce6
Create Date: 2025-11-09 16:14:48.441721

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '247be5fee275'
down_revision = ('8a2ebae255ab', 'b72d1944fce6')
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
