"""f104_news_segment_refactor

Revision ID: 341c418c4fc0
Revises: security_traits_jsonb
Create Date: 2026-01-03 15:12:06.224093

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "341c418c4fc0"
down_revision = "security_traits_jsonb"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add presentation_order to episode_articles and news configuration."""

    # 1. Add presentation_order column to episode_articles
    op.add_column(
        "episode_articles",
        sa.Column("presentation_order", sa.Integer(), nullable=True, default=None),
    )

    # 2. Create partial index for efficient ordering queries
    op.execute("""
        CREATE INDEX idx_episode_articles_presentation_order
        ON episode_articles(episode_id, presentation_order)
        WHERE presentation_order IS NOT NULL
    """)


def downgrade() -> None:
    """Rollback presentation_order and news configuration."""

    # 1. Remove presentation_order column and index
    op.execute("DROP INDEX IF EXISTS idx_episode_articles_presentation_order")
    op.drop_column("episode_articles", "presentation_order")

    # 2. Remove news configuration values
    op.execute("""
        DELETE FROM podforger_config
        WHERE module = 'news'
        AND config_key IN ('news_article_duration', 'news_intro_duration', 'news_outro_duration',
                          'news_intro_preview_count', 'news_transition_styles')
    """)

    # 3. Remove new prompt templates
    op.execute("""
        DELETE FROM prompt_templates
        WHERE template_name IN ('script_news_intro', 'script_news_article', 'script_news_outro', 'script_news_headlines')
    """)

    # 4. Reactivate old script_news template
    op.execute("""
        UPDATE prompt_templates
        SET is_active = true,
            template_description = REPLACE(template_description, '[DEPRECATED F104] ', '')
        WHERE template_name = 'script_news'
    """)
