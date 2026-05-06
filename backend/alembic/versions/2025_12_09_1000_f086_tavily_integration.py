"""F086: Add Tavily integration columns to topic_search_results

Adds columns for Tavily web search integration:
- result_summary: LLM-generated summary for script generation
- search_provider: Search provider identifier (default: 'tavily')
- position: Result position/rank in search results

Revision ID: f086_tavily
Revises: f085_multi_tts
Create Date: 2025-12-09

"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'f086_tavily'
down_revision = 'f085_multi_tts'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add Tavily integration columns to topic_search_results."""
    # Add result_summary column for LLM-generated summaries
    op.add_column(
        'topic_search_results',
        sa.Column('result_summary', sa.Text(), nullable=True)
    )

    # Add search_provider column to track which search engine was used
    op.add_column(
        'topic_search_results',
        sa.Column(
            'search_provider',
            sa.String(50),
            nullable=False,
            server_default='tavily'
        )
    )

    # Add position column to track result ranking
    op.add_column(
        'topic_search_results',
        sa.Column('position', sa.Integer(), nullable=True)
    )

    # Add index on topic_id for efficient lookups
    op.create_index(
        'idx_topic_search_results_topic_id',
        'topic_search_results',
        ['topic_id'],
        if_not_exists=True
    )


def downgrade() -> None:
    """Remove Tavily integration columns from topic_search_results."""
    # Drop index first
    op.drop_index(
        'idx_topic_search_results_topic_id',
        table_name='topic_search_results',
        if_exists=True
    )

    # Drop columns in reverse order
    op.drop_column('topic_search_results', 'position')
    op.drop_column('topic_search_results', 'search_provider')
    op.drop_column('topic_search_results', 'result_summary')
