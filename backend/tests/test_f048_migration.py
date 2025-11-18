"""
F048 Migration Validation Tests

Tests to validate the tier configurations database schema migration.
Run these tests after applying the migration to verify table structure,
constraints, indexes, and seed data are correctly created.

Usage:
    pytest backend/tests/test_f048_migration.py -v

Requirements:
    - Migration f048_tier_configurations must be applied (alembic upgrade head)
    - Database connection configured in .env
"""

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class TestF048TierConfigurationsTable:
    """Test tier_configurations table structure and seed data"""

    async def test_table_exists(self, db_session: AsyncSession):
        """Verify tier_configurations table was created"""
        result = await db_session.execute(
            text("""
                SELECT tablename FROM pg_tables
                WHERE schemaname = 'public' AND tablename = 'tier_configurations'
            """)
        )
        assert result.scalar() == 'tier_configurations'

    async def test_table_columns(self, db_session: AsyncSession):
        """Verify tier_configurations has all required columns"""
        result = await db_session.execute(
            text("""
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_name = 'tier_configurations'
                ORDER BY ordinal_position
            """)
        )
        columns = {row[0]: (row[1], row[2]) for row in result.fetchall()}

        # Verify key columns exist with correct types
        assert 'id' in columns
        assert 'tier_name' in columns
        assert columns['tier_name'][0] == 'character varying'
        assert columns['tier_name'][1] == 'NO'  # NOT NULL

        assert 'monthly_minutes_quota' in columns
        assert columns['monthly_minutes_quota'][0] == 'integer'
        assert columns['monthly_minutes_quota'][1] == 'NO'

        assert 'max_podcasts' in columns
        assert columns['max_podcasts'][0] == 'integer'
        assert columns['max_podcasts'][1] == 'YES'  # Nullable for unlimited

        assert 'can_publish_publicly' in columns
        assert columns['can_publish_publicly'][0] == 'boolean'

        assert 'has_analytics' in columns
        assert 'has_youtube_integration' in columns
        assert 'has_rss_feeds' in columns

    async def test_seed_data_count(self, db_session: AsyncSession):
        """Verify 3 tiers are seeded (free, pro, creator)"""
        result = await db_session.execute(
            text("SELECT COUNT(*) FROM tier_configurations")
        )
        count = result.scalar()
        assert count == 3

    async def test_free_tier_seed_data(self, db_session: AsyncSession):
        """Verify Free tier seed data is correct"""
        result = await db_session.execute(
            text("""
                SELECT
                    tier_name, display_name, monthly_minutes_quota, max_podcasts,
                    max_episode_duration_minutes, retention_days,
                    can_publish_publicly, has_analytics, has_youtube_integration, has_rss_feeds,
                    is_active, sort_order
                FROM tier_configurations
                WHERE tier_name = 'free'
            """)
        )
        row = result.fetchone()
        assert row is not None

        # Verify Free tier values
        assert row[0] == 'free'
        assert row[1] == 'Free Tier'
        assert row[2] == 30  # monthly_minutes_quota
        assert row[3] == 3   # max_podcasts
        assert row[4] == 15  # max_episode_duration_minutes
        assert row[5] == 60  # retention_days

        # Verify all feature gates are FALSE for Free tier
        assert row[6] is False  # can_publish_publicly
        assert row[7] is False  # has_analytics
        assert row[8] is False  # has_youtube_integration
        assert row[9] is False  # has_rss_feeds

        assert row[10] is True  # is_active
        assert row[11] == 1     # sort_order

    async def test_pro_tier_seed_data(self, db_session: AsyncSession):
        """Verify Pro tier seed data is correct"""
        result = await db_session.execute(
            text("""
                SELECT
                    tier_name, display_name, monthly_minutes_quota, max_podcasts,
                    max_episode_duration_minutes, retention_days,
                    can_publish_publicly, has_analytics, has_youtube_integration, has_rss_feeds,
                    is_active, sort_order
                FROM tier_configurations
                WHERE tier_name = 'pro'
            """)
        )
        row = result.fetchone()
        assert row is not None

        # Verify Pro tier values
        assert row[0] == 'pro'
        assert row[1] == 'Pro Tier'
        assert row[2] == 240  # monthly_minutes_quota
        assert row[3] is None  # max_podcasts (unlimited)
        assert row[4] == 60   # max_episode_duration_minutes
        assert row[5] == 365  # retention_days

        # Verify all feature gates are TRUE for Pro tier
        assert row[6] is True  # can_publish_publicly
        assert row[7] is True  # has_analytics
        assert row[8] is True  # has_youtube_integration
        assert row[9] is True  # has_rss_feeds

        assert row[10] is True  # is_active
        assert row[11] == 2     # sort_order

    async def test_creator_tier_seed_data(self, db_session: AsyncSession):
        """Verify Creator tier seed data (placeholder, inactive)"""
        result = await db_session.execute(
            text("""
                SELECT
                    tier_name, display_name, monthly_minutes_quota,
                    is_active, sort_order
                FROM tier_configurations
                WHERE tier_name = 'creator'
            """)
        )
        row = result.fetchone()
        assert row is not None

        # Verify Creator tier values
        assert row[0] == 'creator'
        assert row[1] == 'Creator Tier'
        assert row[2] == 1000  # monthly_minutes_quota (placeholder)
        assert row[3] is False  # is_active (coming soon)
        assert row[4] == 3      # sort_order

    async def test_tier_name_unique_constraint(self, db_session: AsyncSession):
        """Verify tier_name has unique constraint"""
        with pytest.raises(Exception):  # UniqueViolation
            await db_session.execute(
                text("""
                    INSERT INTO tier_configurations (
                        tier_name, display_name, monthly_minutes_quota,
                        max_episode_duration_minutes, retention_days
                    ) VALUES ('free', 'Duplicate Free', 30, 15, 60)
                """)
            )
            await db_session.commit()

    async def test_indexes_created(self, db_session: AsyncSession):
        """Verify indexes on tier_configurations"""
        result = await db_session.execute(
            text("""
                SELECT indexname FROM pg_indexes
                WHERE tablename = 'tier_configurations'
                ORDER BY indexname
            """)
        )
        indexes = [row[0] for row in result.fetchall()]

        # Check for required indexes
        # Note: The exact index name may vary (tier_configurations_tier_name_key or tier_configurations_tier_name_unique)
        tier_name_index_found = any(
            'tier_name' in idx for idx in indexes
        )
        assert tier_name_index_found, f"tier_name index not found. Available indexes: {indexes}"

        # Check for is_active index
        is_active_index_found = any(
            'is_active' in idx for idx in indexes
        )
        assert is_active_index_found, f"is_active index not found. Available indexes: {indexes}"

        # Check for sort_order index
        sort_order_index_found = any(
            'sort_order' in idx for idx in indexes
        )
        assert sort_order_index_found, f"sort_order index not found. Available indexes: {indexes}"


class TestF048PodcastsReadOnlyColumn:
    """Test podcasts.read_only column addition"""

    async def test_read_only_column_exists(self, db_session: AsyncSession):
        """Verify read_only column was added to podcasts table"""
        result = await db_session.execute(
            text("""
                SELECT column_name, data_type, column_default, is_nullable
                FROM information_schema.columns
                WHERE table_name = 'podcasts' AND column_name = 'read_only'
            """)
        )
        row = result.fetchone()
        assert row is not None
        assert row[0] == 'read_only'
        assert row[1] == 'boolean'
        assert 'false' in row[2].lower()  # Default FALSE
        assert row[3] == 'NO'  # NOT NULL

    async def test_read_only_default_value(self, db_session: AsyncSession):
        """Verify read_only defaults to FALSE for existing podcasts"""
        # This test checks if existing podcasts have read_only = FALSE
        result = await db_session.execute(
            text("""
                SELECT COUNT(*) FROM podcasts WHERE read_only = TRUE
            """)
        )
        count = result.scalar()
        # Should be 0 for fresh migration (all podcasts default to read_only = FALSE)
        assert count == 0

    async def test_read_only_index_exists(self, db_session: AsyncSession):
        """Verify index on podcasts.read_only column"""
        result = await db_session.execute(
            text("""
                SELECT indexname FROM pg_indexes
                WHERE tablename = 'podcasts'
                  AND indexdef LIKE '%read_only%'
            """)
        )
        indexes = [row[0] for row in result.fetchall()]
        assert len(indexes) > 0, "read_only index not found on podcasts table"


class TestF048MigrationRollback:
    """Test migration downgrade functionality"""

    @pytest.mark.skip(reason="Destructive test - only run manually")
    async def test_downgrade_removes_tier_configurations(self, db_session: AsyncSession):
        """Verify downgrade removes tier_configurations table"""
        # This test should only be run manually, not in CI
        # Run: alembic downgrade -1
        # Then verify table is gone
        pass

    @pytest.mark.skip(reason="Destructive test - only run manually")
    async def test_downgrade_removes_read_only_column(self, db_session: AsyncSession):
        """Verify downgrade removes podcasts.read_only column"""
        # This test should only be run manually, not in CI
        # Run: alembic downgrade -1
        # Then verify column is gone
        pass


class TestF048SampleQueries:
    """Test sample queries for tier determination and enforcement"""

    async def test_get_tier_configuration_by_name(self, db_session: AsyncSession):
        """Test query to fetch tier configuration by name"""
        result = await db_session.execute(
            text("""
                SELECT
                    tier_name, monthly_minutes_quota, max_podcasts,
                    max_episode_duration_minutes, can_publish_publicly
                FROM tier_configurations
                WHERE tier_name = 'pro' AND is_active = TRUE
            """)
        )
        row = result.fetchone()
        assert row is not None
        assert row[0] == 'pro'

    async def test_list_active_tiers_for_pricing_page(self, db_session: AsyncSession):
        """Test query to list active tiers for pricing page"""
        result = await db_session.execute(
            text("""
                SELECT tier_name, display_name, monthly_minutes_quota
                FROM tier_configurations
                WHERE is_active = TRUE
                ORDER BY sort_order ASC
            """)
        )
        rows = result.fetchall()
        assert len(rows) >= 2  # At least Free and Pro
        # Verify sorted by sort_order
        assert rows[0][0] == 'free'  # sort_order = 1
        assert rows[1][0] == 'pro'   # sort_order = 2

    async def test_count_user_podcasts_for_quota_check(self, db_session: AsyncSession):
        """Test query to count user's podcasts for max_podcasts check"""
        result = await db_session.execute(
            text("""
                SELECT COUNT(*) AS podcast_count
                FROM podcasts
                WHERE user_id = (SELECT user_id FROM users LIMIT 1)
                  AND read_only = FALSE
            """)
        )
        # Verify query executes without error
        row = result.fetchone()

    async def test_find_excess_podcasts_for_downgrade(self, db_session: AsyncSession):
        """Test query to find excess podcasts when user downgrades"""
        result = await db_session.execute(
            text("""
                WITH user_podcasts AS (
                    SELECT podcast_id, created_at,
                           ROW_NUMBER() OVER (ORDER BY created_at ASC) AS podcast_age_rank
                    FROM podcasts
                    WHERE user_id = (SELECT user_id FROM users LIMIT 1)
                ),
                excess_podcasts AS (
                    SELECT podcast_id
                    FROM user_podcasts
                    WHERE podcast_age_rank > 3  -- Free tier max_podcasts = 3
                )
                SELECT COUNT(*) FROM excess_podcasts
            """)
        )
        # Verify query executes without error
        row = result.fetchone()
