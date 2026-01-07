"""F106: Scheduled Episode Visibility

Revision ID: f106_scheduled_visibility
Revises: (will be filled by alembic)
Create Date: 2026-01-06 10:00:00.000000

Changes:
1. Rename column: published_at → public_published_date
2. Rename constraint: check_published_at_requires_public → check_public_published_date_requires_public
3. Drop old indexes using published_at
4. Create new indexes using public_published_date
5. Add index on published_date for visibility filtering
6. Add composite index (podcast_id, published_date) for user queries
"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "f106_scheduled_visibility"
down_revision = "f105_profile_pic"  # Will be filled by alembic when generated
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    Rename published_at to public_published_date and add visibility indexes.
    """
    # 1. Rename published_at column to public_published_date
    op.execute("ALTER TABLE episodes RENAME COLUMN published_at TO public_published_date")

    # 2. Rename constraint (actual name has ck_episodes_ prefix)
    op.execute(
        """
        ALTER TABLE episodes RENAME CONSTRAINT ck_episodes_check_published_at_requires_public
        TO ck_episodes_check_public_published_date_requires_public
        """
    )

    # 3. Drop old indexes
    op.drop_index("idx_episodes_is_public_published_at", table_name="episodes", if_exists=True)
    op.drop_index("idx_episodes_podcast_public", table_name="episodes", if_exists=True)

    # 4. Create new indexes with updated column name
    op.execute(
        """
        CREATE INDEX idx_episodes_is_public_public_published_date
        ON episodes(is_public, public_published_date DESC)
        WHERE is_public = true
        """
    )

    op.execute(
        """
        CREATE INDEX idx_episodes_podcast_public
        ON episodes(podcast_id, is_public, public_published_date DESC)
        WHERE is_public = true
        """
    )

    # 5. Add index for published_date visibility filtering (F106)
    op.execute(
        """
        CREATE INDEX idx_episodes_published_date
        ON episodes(published_date)
        WHERE published_date IS NOT NULL
        """
    )

    # 6. Add composite index for user visibility queries (F106)
    op.execute(
        """
        CREATE INDEX idx_episodes_podcast_published_date
        ON episodes(podcast_id, published_date DESC NULLS FIRST)
        WHERE is_active = true
        """
    )


def downgrade() -> None:
    """
    Rollback: Rename public_published_date back to published_at and remove F106 indexes.
    """
    # 1. Drop F106 indexes
    op.drop_index("idx_episodes_podcast_published_date", table_name="episodes", if_exists=True)
    op.drop_index("idx_episodes_published_date", table_name="episodes", if_exists=True)

    # 2. Drop new indexes
    op.drop_index(
        "idx_episodes_is_public_public_published_date", table_name="episodes", if_exists=True
    )
    op.drop_index("idx_episodes_podcast_public", table_name="episodes", if_exists=True)

    # 3. Create original indexes
    op.execute(
        """
        CREATE INDEX idx_episodes_is_public_published_at
        ON episodes(is_public, published_at DESC)
        WHERE is_public = true
        """
    )

    op.execute(
        """
        CREATE INDEX idx_episodes_podcast_public
        ON episodes(podcast_id, is_public, published_at DESC)
        WHERE is_public = true
        """
    )

    # 4. Rename constraint back (actual name has ck_episodes_ prefix)
    op.execute(
        """
        ALTER TABLE episodes RENAME CONSTRAINT ck_episodes_check_public_published_date_requires_public
        TO ck_episodes_check_published_at_requires_public
        """
    )

    # 5. Rename column back
    op.execute("ALTER TABLE episodes RENAME COLUMN public_published_date TO published_at")
