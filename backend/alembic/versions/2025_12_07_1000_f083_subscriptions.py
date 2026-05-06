"""F083: Add public library subscription tables and podcast/episode stats columns

Revision ID: f083_subscriptions
Revises: f081_consumption_records
Create Date: 2025-12-07

This migration adds support for F083: Public Library Subscriptions feature.

Tables Created:
- user_podcast_subscriptions: Track user subscriptions to public podcasts
- user_episode_views: Track episode views and play history

Columns Added:
- podcasts.subscriber_count: Denormalized count of subscribers
- podcasts.total_play_count: Denormalized total play count across all episodes
- episodes.play_count: Denormalized play count for individual episodes

All count fields use atomic increment/decrement operations for consistency.

See: docs/design/DD-F083-Public-Library-Subscriptions.md
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import TIMESTAMP


# revision identifiers, used by Alembic.
revision = "f083_subscriptions"
down_revision = "f081_consumption_records"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add subscription tables and stats columns."""

    # 1. Add columns to podcasts table
    op.add_column(
        "podcasts",
        sa.Column(
            "subscriber_count",
            sa.Integer(),
            nullable=False,
            server_default="0",
            comment="Number of users subscribed to this podcast"
        )
    )
    op.add_column(
        "podcasts",
        sa.Column(
            "total_play_count",
            sa.Integer(),
            nullable=False,
            server_default="0",
            comment="Total plays across all episodes"
        )
    )

    # 2. Add play_count to episodes table
    op.add_column(
        "episodes",
        sa.Column(
            "play_count",
            sa.Integer(),
            nullable=False,
            server_default="0",
            comment="Number of times this episode has been played"
        )
    )

    # 3. Create user_podcast_subscriptions table
    op.create_table(
        "user_podcast_subscriptions",
        sa.Column("subscription_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.user_id", ondelete="CASCADE"),
            nullable=False
        ),
        sa.Column(
            "podcast_id",
            sa.Integer(),
            sa.ForeignKey("podcasts.podcast_id", ondelete="CASCADE"),
            nullable=False
        ),
        sa.Column(
            "subscribed_at",
            TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()")
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column(
            "last_viewed_at",
            TIMESTAMP(timezone=True),
            nullable=True,
            comment="When user last viewed this subscription in their feed"
        ),
        sa.Column(
            "notification_enabled",
            sa.Boolean(),
            nullable=False,
            server_default="true",
            comment="Whether user receives notifications for new episodes"
        ),
        sa.UniqueConstraint("user_id", "podcast_id", name="uq_user_podcast_subscription"),
        comment="User subscriptions to public podcasts"
    )

    # Create indexes for user_podcast_subscriptions
    op.create_index(
        "ix_user_podcast_subscriptions_user_id",
        "user_podcast_subscriptions",
        ["user_id"]
    )
    op.create_index(
        "ix_user_podcast_subscriptions_podcast_id",
        "user_podcast_subscriptions",
        ["podcast_id"]
    )
    op.create_index(
        "ix_user_podcast_subscriptions_user_active",
        "user_podcast_subscriptions",
        ["user_id", "is_active"],
        postgresql_where=sa.text("is_active = true")
    )

    # 4. Create user_episode_views table
    op.create_table(
        "user_episode_views",
        sa.Column("view_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.user_id", ondelete="CASCADE"),
            nullable=False
        ),
        sa.Column(
            "episode_id",
            sa.Integer(),
            sa.ForeignKey("episodes.episode_id", ondelete="CASCADE"),
            nullable=False
        ),
        sa.Column(
            "podcast_id",
            sa.Integer(),
            sa.ForeignKey("podcasts.podcast_id", ondelete="CASCADE"),
            nullable=False,
            comment="Denormalized for efficient queries"
        ),
        sa.Column(
            "first_viewed_at",
            TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="When user first viewed/played this episode"
        ),
        sa.Column(
            "last_viewed_at",
            TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="When user last viewed/played this episode"
        ),
        sa.Column(
            "view_count",
            sa.Integer(),
            nullable=False,
            server_default="1",
            comment="Number of times user has viewed/played this episode"
        ),
        sa.Column(
            "playback_position_seconds",
            sa.Integer(),
            nullable=True,
            comment="Last playback position for resume functionality"
        ),
        sa.Column(
            "completed",
            sa.Boolean(),
            nullable=False,
            server_default="false",
            comment="Whether user has completed listening to the episode"
        ),
        sa.UniqueConstraint("user_id", "episode_id", name="uq_user_episode_view"),
        comment="User episode view and play tracking"
    )

    # Create indexes for user_episode_views
    op.create_index(
        "ix_user_episode_views_user_id",
        "user_episode_views",
        ["user_id"]
    )
    op.create_index(
        "ix_user_episode_views_episode_id",
        "user_episode_views",
        ["episode_id"]
    )
    op.create_index(
        "ix_user_episode_views_podcast_id",
        "user_episode_views",
        ["podcast_id"]
    )
    op.create_index(
        "ix_user_episode_views_user_podcast",
        "user_episode_views",
        ["user_id", "podcast_id"]
    )
    op.create_index(
        "ix_user_episode_views_last_viewed",
        "user_episode_views",
        ["user_id", "last_viewed_at"],
        postgresql_ops={"last_viewed_at": "DESC"}
    )


def downgrade() -> None:
    """Remove subscription tables and stats columns."""

    # Drop indexes for user_episode_views
    op.drop_index("ix_user_episode_views_last_viewed", table_name="user_episode_views")
    op.drop_index("ix_user_episode_views_user_podcast", table_name="user_episode_views")
    op.drop_index("ix_user_episode_views_podcast_id", table_name="user_episode_views")
    op.drop_index("ix_user_episode_views_episode_id", table_name="user_episode_views")
    op.drop_index("ix_user_episode_views_user_id", table_name="user_episode_views")

    # Drop user_episode_views table
    op.drop_table("user_episode_views")

    # Drop indexes for user_podcast_subscriptions
    op.drop_index("ix_user_podcast_subscriptions_user_active", table_name="user_podcast_subscriptions")
    op.drop_index("ix_user_podcast_subscriptions_podcast_id", table_name="user_podcast_subscriptions")
    op.drop_index("ix_user_podcast_subscriptions_user_id", table_name="user_podcast_subscriptions")

    # Drop user_podcast_subscriptions table
    op.drop_table("user_podcast_subscriptions")

    # Remove columns from episodes
    op.drop_column("episodes", "play_count")

    # Remove columns from podcasts
    op.drop_column("podcasts", "total_play_count")
    op.drop_column("podcasts", "subscriber_count")
