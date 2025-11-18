"""F048: Add tier_configurations table and podcasts.read_only

Revision ID: f048_tier_config
Revises: f047_stripe
Create Date: 2025-11-18 22:00:00

Add tier-based feature access control and quota enforcement:
- Create tier_configurations table with quota limits and feature gates
- Add read_only column to podcasts table for downgrade handling
- Seed 3 tiers: free, pro, creator (creator is inactive placeholder)
"""
from alembic import op
import sqlalchemy as sa
from datetime import datetime


# revision identifiers, used by Alembic.
revision = 'f048_tier_config'
down_revision = 'f047_stripe'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create tier_configurations table
    op.create_table(
        'tier_configurations',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('tier_name', sa.String(length=50), nullable=False),
        sa.Column('display_name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),

        # Quota Limits
        sa.Column('monthly_minutes_quota', sa.Integer(), nullable=False),
        sa.Column('max_podcasts', sa.Integer(), nullable=True),  # NULL = unlimited
        sa.Column('max_episode_duration_minutes', sa.Integer(), nullable=False),
        sa.Column('retention_days', sa.Integer(), nullable=False),

        # Feature Gates (Pro-only features)
        sa.Column('can_publish_publicly', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('has_analytics', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('has_youtube_integration', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('has_rss_feeds', sa.Boolean(), server_default='false', nullable=False),

        # Metadata
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('sort_order', sa.Integer(), server_default='0', nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),

        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tier_name', name='tier_configurations_tier_name_unique')
    )

    # Create indexes
    op.create_index(
        'idx_tier_configurations_tier_name',
        'tier_configurations',
        ['tier_name'],
        unique=False
    )
    op.create_index(
        'idx_tier_configurations_is_active',
        'tier_configurations',
        ['is_active'],
        unique=False,
        postgresql_where=sa.text('is_active = true')
    )
    op.create_index(
        'idx_tier_configurations_sort_order',
        'tier_configurations',
        ['sort_order'],
        unique=False
    )

    # Add read_only column to podcasts table
    op.add_column(
        'podcasts',
        sa.Column('read_only', sa.Boolean(), server_default='false', nullable=False)
    )
    op.create_index(
        'idx_podcasts_read_only',
        'podcasts',
        ['read_only'],
        unique=False,
        postgresql_where=sa.text('read_only = true')
    )

    # Seed tier configurations
    op.execute("""
        INSERT INTO tier_configurations (
            tier_name, display_name, description,
            monthly_minutes_quota, max_podcasts, max_episode_duration_minutes, retention_days,
            can_publish_publicly, has_analytics, has_youtube_integration, has_rss_feeds,
            is_active, sort_order
        ) VALUES
        (
            'free',
            'Free Tier',
            'Perfect for trying out PodForger with limited monthly minutes',
            30, 3, 15, 60,
            false, false, false, false,
            true, 1
        ),
        (
            'pro',
            'Pro Tier',
            'Full access with generous monthly minutes and all premium features',
            240, NULL, 60, 365,
            true, true, true, true,
            true, 2
        ),
        (
            'creator',
            'Creator Tier',
            'Enterprise-grade features for professional podcast creators (Coming Soon)',
            1000, NULL, 120, 730,
            true, true, true, true,
            false, 3
        )
    """)


def downgrade() -> None:
    # Remove read_only column from podcasts
    op.drop_index('idx_podcasts_read_only', table_name='podcasts')
    op.drop_column('podcasts', 'read_only')

    # Drop indexes on tier_configurations
    op.drop_index('idx_tier_configurations_sort_order', table_name='tier_configurations')
    op.drop_index('idx_tier_configurations_is_active', table_name='tier_configurations')
    op.drop_index('idx_tier_configurations_tier_name', table_name='tier_configurations')

    # Drop tier_configurations table
    op.drop_table('tier_configurations')
