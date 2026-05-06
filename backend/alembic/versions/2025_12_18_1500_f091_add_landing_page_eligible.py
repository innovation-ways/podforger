"""F091: Add landing_page_eligible to podcasts table

Revision ID: f091a1b2c3d4
Revises: 67915be04e94
Create Date: 2025-12-18 15:00:00.000000

Adds a boolean column to control which podcasts appear on the public landing page.
Includes partial index for efficient queries.
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f091a1b2c3d4'
down_revision = '67915be04e94'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add landing_page_eligible column with default FALSE
    op.add_column(
        'podcasts',
        sa.Column(
            'landing_page_eligible',
            sa.Boolean(),
            nullable=False,
            server_default='false',
            comment='F091: Whether podcast appears on public landing page'
        )
    )

    # Create partial index for efficient queries (only index TRUE values)
    op.create_index(
        'idx_podcasts_landing_eligible',
        'podcasts',
        ['landing_page_eligible'],
        postgresql_where=sa.text("landing_page_eligible = true")
    )


def downgrade() -> None:
    # Remove index first
    op.drop_index('idx_podcasts_landing_eligible', table_name='podcasts')

    # Remove column
    op.drop_column('podcasts', 'landing_page_eligible')
