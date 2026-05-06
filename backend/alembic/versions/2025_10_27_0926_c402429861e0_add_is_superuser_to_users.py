"""add_is_superuser_to_users

Revision ID: c402429861e0
Revises: ce6334d458ab
Create Date: 2025-10-27 09:26:12.572093

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c402429861e0'
down_revision = 'ce6334d458ab'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add is_superuser column to users table."""
    op.add_column(
        'users',
        sa.Column('is_superuser', sa.Boolean(), nullable=False, server_default='false')
    )


def downgrade() -> None:
    """Remove is_superuser column from users table."""
    op.drop_column('users', 'is_superuser')
