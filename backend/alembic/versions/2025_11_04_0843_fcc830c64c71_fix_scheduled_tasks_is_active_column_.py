"""Fix scheduled_tasks is_active column type to boolean

Revision ID: fcc830c64c71
Revises: 21c7b347c0a3
Create Date: 2025-11-04 08:43:26.957942

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'fcc830c64c71'
down_revision = '21c7b347c0a3'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Convert is_active column from integer to boolean
    # Step 1: Drop the existing default
    op.alter_column(
        'scheduled_tasks',
        'is_active',
        server_default=None
    )

    # Step 2: Change column type with explicit casting
    op.execute('ALTER TABLE scheduled_tasks ALTER COLUMN is_active TYPE boolean USING is_active::boolean')

    # Step 3: Set the new default
    op.alter_column(
        'scheduled_tasks',
        'is_active',
        server_default='true'
    )


def downgrade() -> None:
    # Convert is_active column from boolean back to integer
    # Step 1: Drop the existing default
    op.alter_column(
        'scheduled_tasks',
        'is_active',
        server_default=None
    )

    # Step 2: Change column type with explicit casting
    op.execute('ALTER TABLE scheduled_tasks ALTER COLUMN is_active TYPE integer USING CASE WHEN is_active THEN 1 ELSE 0 END')

    # Step 3: Set the new default
    op.alter_column(
        'scheduled_tasks',
        'is_active',
        server_default='1'
    )
