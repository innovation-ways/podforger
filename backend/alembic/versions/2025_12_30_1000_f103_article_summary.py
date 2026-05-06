"""F103: Add article_summary column to rss_article_classifications.

Stores LLM-generated summaries tailored to podcast context for use in
script generation instead of truncated raw article content.

Revision ID: f103_article_summary
Revises: 0db8adf37f10
Create Date: 2025-12-30
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "f103_article_summary"
down_revision = "0db8adf37f10"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add article_summary column to rss_article_classifications
    op.add_column(
        "rss_article_classifications",
        sa.Column(
            "article_summary",
            sa.Text(),
            nullable=True,
            comment="F103: LLM-generated summary tailored to podcast context. Max ~1000 words configurable.",
        ),
    )

    # Add partial index for efficient lookup of articles with summaries
    op.create_index(
        "idx_rss_article_classifications_has_summary",
        "rss_article_classifications",
        ["podcast_id", "article_id"],
        postgresql_where=sa.text("article_summary IS NOT NULL"),
    )


def downgrade() -> None:
    # Remove index first
    op.drop_index(
        "idx_rss_article_classifications_has_summary",
        table_name="rss_article_classifications",
    )

    # Remove column
    op.drop_column("rss_article_classifications", "article_summary")
