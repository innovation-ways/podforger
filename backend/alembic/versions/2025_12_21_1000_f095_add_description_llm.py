"""F095: Add description_llm column to podcasts table.

Revision ID: f095_description_llm
Revises: f092a1b2c3d4
Create Date: 2025-12-21 10:00:00.000000

Adds description_llm column for private AI generation instructions:
- TEXT type (nullable)
- Max 5000 characters (validated at schema level)
- Not visible to public endpoints
- Used in all LLM prompts for classification, topic generation, and script writing
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f095_description_llm'
down_revision = 'f092a1b2c3d4'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add description_llm column to podcasts table."""
    op.add_column(
        'podcasts',
        sa.Column(
            'description_llm',
            sa.Text(),
            nullable=True,
            comment='F095: Private AI generation instructions for the podcast. Used in all LLM prompts for article classification, topic generation, and script writing. Not visible to public.'
        )
    )


def downgrade() -> None:
    """Remove description_llm column from podcasts table."""
    op.drop_column('podcasts', 'description_llm')
