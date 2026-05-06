"""F111: TTS Parallelization - Add episode_sub_segments table

Revision ID: f111_tts_parallelization
Revises: f110_openai_compatible_provider
Create Date: 2026-01-20

Creates the episode_sub_segments table for parallel TTS processing of news segments.
News segments can be split into sub-segments (intro, article, transition, outro)
that are processed in parallel, then concatenated.

Also adds sub_segment_id column to tts_jobs table for sub-segment TTS job tracking.
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision = "f111_tts_parallelization"
down_revision = "f110_openai_compatible_provider"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create episode_sub_segments table and add sub_segment_id to tts_jobs."""

    # Create episode_sub_segments table
    op.create_table(
        "episode_sub_segments",
        sa.Column("sub_segment_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("segment_id", sa.Integer(), nullable=False),
        sa.Column("sub_segment_order", sa.Integer(), nullable=False),
        sa.Column("sub_segment_type", sa.String(50), nullable=False),
        sa.Column("script_text", sa.Text(), nullable=False),
        sa.Column("article_id", sa.Integer(), nullable=True),
        sa.Column("audio_file_path", sa.String(500), nullable=True),
        sa.Column("audio_duration_seconds", sa.Float(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.PrimaryKeyConstraint("sub_segment_id"),
        sa.ForeignKeyConstraint(
            ["segment_id"],
            ["episode_segments.segment_id"],
            name="fk_sub_segments_segment_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["article_id"],
            ["rss_articles.article_id"],
            name="fk_sub_segments_article_id",
            ondelete="SET NULL",
        ),
        sa.UniqueConstraint(
            "segment_id", "sub_segment_order", name="uq_sub_segment_order"
        ),
        sa.CheckConstraint(
            "sub_segment_type IN ('news_intro', 'article', 'article_transition', 'news_outro')",
            name="ck_sub_segment_type",
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'audio_generating', 'audio_generated', 'failed')",
            name="ck_sub_segment_status",
        ),
    )

    # Create indexes for episode_sub_segments
    op.create_index(
        "idx_sub_segments_segment_id",
        "episode_sub_segments",
        ["segment_id"],
    )
    op.create_index(
        "idx_sub_segments_status",
        "episode_sub_segments",
        ["status"],
    )
    op.create_index(
        "idx_sub_segments_article_id",
        "episode_sub_segments",
        ["article_id"],
    )

    # Add sub_segment_id column to tts_jobs table
    op.add_column(
        "tts_jobs",
        sa.Column(
            "sub_segment_id",
            sa.Integer(),
            nullable=True,
            comment="F111: Optional reference to sub-segment for news article TTS jobs",
        ),
    )

    # Add foreign key constraint for sub_segment_id
    op.create_foreign_key(
        "fk_tts_jobs_sub_segment_id",
        "tts_jobs",
        "episode_sub_segments",
        ["sub_segment_id"],
        ["sub_segment_id"],
        ondelete="CASCADE",
    )

    # Create partial index for sub_segment_id lookups
    op.create_index(
        "idx_tts_jobs_sub_segment_id",
        "tts_jobs",
        ["sub_segment_id"],
        postgresql_where=sa.text("sub_segment_id IS NOT NULL"),
    )

    # Create trigger function for updated_at on episode_sub_segments
    op.execute("""
        CREATE OR REPLACE FUNCTION update_sub_segments_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = NOW();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)

    # Create trigger for updated_at
    op.execute("""
        CREATE TRIGGER trg_update_sub_segments_updated_at
            BEFORE UPDATE ON episode_sub_segments
            FOR EACH ROW
            EXECUTE FUNCTION update_sub_segments_updated_at();
    """)


def downgrade() -> None:
    """Remove episode_sub_segments table and sub_segment_id from tts_jobs."""

    # Remove trigger
    op.execute(
        "DROP TRIGGER IF EXISTS trg_update_sub_segments_updated_at ON episode_sub_segments"
    )

    # Remove trigger function
    op.execute("DROP FUNCTION IF EXISTS update_sub_segments_updated_at()")

    # Remove partial index on tts_jobs
    op.drop_index("idx_tts_jobs_sub_segment_id", table_name="tts_jobs")

    # Remove foreign key constraint
    op.drop_constraint("fk_tts_jobs_sub_segment_id", "tts_jobs", type_="foreignkey")

    # Remove sub_segment_id column from tts_jobs
    op.drop_column("tts_jobs", "sub_segment_id")

    # Drop indexes on episode_sub_segments
    op.drop_index("idx_sub_segments_article_id", table_name="episode_sub_segments")
    op.drop_index("idx_sub_segments_status", table_name="episode_sub_segments")
    op.drop_index("idx_sub_segments_segment_id", table_name="episode_sub_segments")

    # Drop episode_sub_segments table
    op.drop_table("episode_sub_segments")
