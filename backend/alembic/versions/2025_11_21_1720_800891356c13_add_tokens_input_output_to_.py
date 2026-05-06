"""add_tokens_input_output_to_classifications

Revision ID: 800891356c13
Revises: f050_speaker_format
Create Date: 2025-11-21 17:20:58.295990

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '800891356c13'
down_revision = 'f050_speaker_format'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add tokens_input, tokens_output, and cost_eur columns to rss_article_classifications
    # These columns were added to the model but were missing from the database schema
    op.add_column('rss_article_classifications', sa.Column('tokens_input', sa.Integer(), nullable=True))
    op.add_column('rss_article_classifications', sa.Column('tokens_output', sa.Integer(), nullable=True))
    op.add_column('rss_article_classifications', sa.Column('cost_eur', sa.Float(), nullable=True))


def downgrade() -> None:
    # Remove tokens_input, tokens_output, and cost_eur columns
    op.drop_column('rss_article_classifications', 'cost_eur')
    op.drop_column('rss_article_classifications', 'tokens_output')
    op.drop_column('rss_article_classifications', 'tokens_input')
