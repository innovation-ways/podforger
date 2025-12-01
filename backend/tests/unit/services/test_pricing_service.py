"""
Unit tests for PricingService (F051).

Tests caching, database queries, and tier/pricing combination.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import UTC, datetime, timedelta


class TestPricingService:
    """Tests for PricingService."""

    @pytest.fixture
    def service(self):
        """Fresh service instance for each test."""
        from app.services.pricing_service import PricingService
        svc = PricingService()
        # Ensure fresh cache for each test
        svc._cache = None
        svc._cache_expires = None
        return svc

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock()

    @pytest.fixture
    def mock_tier_config(self):
        """Create mock tier configuration."""
        tier = MagicMock()
        tier.tier_name = "pro"
        tier.display_name = "Pro Tier"
        tier.description = "For serious creators"
        tier.monthly_minutes_quota = 240
        tier.max_podcasts = None
        tier.max_episode_duration_minutes = 60
        tier.retention_days = 90
        tier.can_publish_publicly = True
        tier.has_analytics = True
        tier.has_youtube_integration = False
        tier.has_rss_feeds = False
        tier.is_active = True
        tier.sort_order = 1
        return tier

    @pytest.fixture
    def mock_subscription_plan(self):
        """Create mock subscription plan."""
        plan = MagicMock()
        plan.name = "pro_monthly"
        plan.tier_name = "pro"
        plan.price_cents = 1000
        plan.currency = "USD"
        plan.billing_interval = "month"
        plan.stripe_price_id = "price_pro_monthly"
        plan.is_active = True
        return plan

    @pytest.mark.asyncio
    async def test_get_pricing_returns_response(self, service, mock_db):
        """Verify get_pricing returns a PricingResponse."""
        from app.schemas.pricing import PricingResponse

        # Mock the database query results
        with patch.object(
            service, '_fetch_pricing_from_db', return_value=[]
        ) as mock_fetch:
            result = await service.get_pricing(mock_db)

            assert isinstance(result, PricingResponse)
            assert result.tiers == []
            mock_fetch.assert_called_once_with(mock_db)

    @pytest.mark.asyncio
    async def test_get_pricing_with_user_tier(self, service, mock_db):
        """Verify currentUserTier populated when provided."""
        with patch.object(service, '_fetch_pricing_from_db', return_value=[]):
            result = await service.get_pricing(mock_db, current_user_tier="pro")

            assert result.current_user_tier == "pro"

    @pytest.mark.asyncio
    async def test_get_pricing_without_user_tier(self, service, mock_db):
        """Verify currentUserTier is None when not provided."""
        with patch.object(service, '_fetch_pricing_from_db', return_value=[]):
            result = await service.get_pricing(mock_db)

            assert result.current_user_tier is None

    @pytest.mark.asyncio
    async def test_cache_hit_skips_db_query(self, service, mock_db):
        """Verify cache hit returns cached data without DB query."""
        from app.schemas.pricing import PricingResponse, PricingTier, TierFeatures

        # Pre-populate cache
        cached_tier = PricingTier(
            tier_name="cached",
            display_name="Cached Tier",
            monthly_minutes_quota=100,
            max_podcasts=5,
            max_episode_duration_minutes=30,
            retention_days=60,
            features=TierFeatures(
                can_publish_publicly=True,
                has_analytics=True,
                has_youtube_integration=False,
                has_rss_feeds=False
            ),
            is_highlighted=False,
            cta_text="Cached",
            sort_order=0
        )
        service._cache = PricingResponse(tiers=[cached_tier], current_user_tier=None)
        service._cache_expires = datetime.now(UTC) + timedelta(minutes=5)

        with patch.object(service, '_fetch_pricing_from_db') as mock_fetch:
            result = await service.get_pricing(mock_db)

            # Should NOT call database
            mock_fetch.assert_not_called()
            assert len(result.tiers) == 1
            assert result.tiers[0].tier_name == "cached"

    @pytest.mark.asyncio
    async def test_cache_miss_queries_database(self, service, mock_db):
        """Verify cache miss triggers DB query."""
        # No cache set (default fixture state)
        assert service._cache is None

        with patch.object(
            service, '_fetch_pricing_from_db', return_value=[]
        ) as mock_fetch:
            await service.get_pricing(mock_db)

            mock_fetch.assert_called_once_with(mock_db)

    @pytest.mark.asyncio
    async def test_cache_expired_queries_database(self, service, mock_db):
        """Verify expired cache triggers fresh DB query."""
        from app.schemas.pricing import PricingResponse

        # Set expired cache
        service._cache = PricingResponse(tiers=[], current_user_tier=None)
        service._cache_expires = datetime.now(UTC) - timedelta(minutes=1)

        with patch.object(
            service, '_fetch_pricing_from_db', return_value=[]
        ) as mock_fetch:
            await service.get_pricing(mock_db)

            mock_fetch.assert_called_once()

    def test_cache_invalidation(self, service):
        """Verify manual cache invalidation works."""
        from app.schemas.pricing import PricingResponse

        # Set cache
        service._cache = PricingResponse(tiers=[], current_user_tier=None)
        service._cache_expires = datetime.now(UTC) + timedelta(minutes=5)

        # Invalidate
        service.invalidate_cache()

        assert service._cache is None
        assert service._cache_expires is None

    def test_is_cache_valid_when_fresh(self, service):
        """Verify cache is valid when not expired."""
        from app.schemas.pricing import PricingResponse

        service._cache = PricingResponse(tiers=[], current_user_tier=None)
        service._cache_expires = datetime.now(UTC) + timedelta(minutes=3)

        assert service._is_cache_valid() is True

    def test_is_cache_valid_when_expired(self, service):
        """Verify cache is invalid when expired."""
        from app.schemas.pricing import PricingResponse

        service._cache = PricingResponse(tiers=[], current_user_tier=None)
        service._cache_expires = datetime.now(UTC) - timedelta(seconds=1)

        assert service._is_cache_valid() is False

    def test_is_cache_valid_when_empty(self, service):
        """Verify cache is invalid when not set."""
        assert service._is_cache_valid() is False

    def test_get_cta_text_free(self, service):
        """Verify CTA text for free tier."""
        assert service._get_cta_text("free") == "Get Started Free"

    def test_get_cta_text_pro(self, service):
        """Verify CTA text for pro tier."""
        assert service._get_cta_text("pro") == "Upgrade to Pro"

    def test_get_cta_text_creator(self, service):
        """Verify CTA text for creator tier."""
        assert service._get_cta_text("creator") == "Contact Sales"

    def test_get_cta_text_unknown(self, service):
        """Verify CTA text for unknown tier falls back to default."""
        assert service._get_cta_text("unknown") == "Get Started"

    @pytest.mark.asyncio
    async def test_cache_updates_after_fetch(self, service, mock_db):
        """Verify cache is updated after fetching from database."""
        from app.schemas.pricing import PricingTier, TierFeatures

        mock_tier = PricingTier(
            tier_name="fetched",
            display_name="Fetched Tier",
            monthly_minutes_quota=50,
            max_podcasts=2,
            max_episode_duration_minutes=15,
            retention_days=30,
            features=TierFeatures(
                can_publish_publicly=False,
                has_analytics=False,
                has_youtube_integration=False,
                has_rss_feeds=False
            ),
            is_highlighted=False,
            cta_text="Get Started",
            sort_order=0
        )

        with patch.object(
            service, '_fetch_pricing_from_db', return_value=[mock_tier]
        ):
            await service.get_pricing(mock_db)

            # Cache should now be populated
            assert service._cache is not None
            assert service._cache_expires is not None
            assert len(service._cache.tiers) == 1

    @pytest.mark.asyncio
    async def test_cache_preserves_user_tier_separately(self, service, mock_db):
        """Verify cached tiers work with different user tiers."""
        from app.schemas.pricing import PricingTier, TierFeatures

        mock_tier = PricingTier(
            tier_name="test",
            display_name="Test",
            monthly_minutes_quota=30,
            max_podcasts=3,
            max_episode_duration_minutes=10,
            retention_days=30,
            features=TierFeatures(
                can_publish_publicly=False,
                has_analytics=False,
                has_youtube_integration=False,
                has_rss_feeds=False
            ),
            is_highlighted=False,
            cta_text="Test",
            sort_order=0
        )

        with patch.object(
            service, '_fetch_pricing_from_db', return_value=[mock_tier]
        ):
            # First call - free user
            result1 = await service.get_pricing(mock_db, current_user_tier="free")
            assert result1.current_user_tier == "free"

            # Second call - pro user (should use cache but different user tier)
            result2 = await service.get_pricing(mock_db, current_user_tier="pro")
            assert result2.current_user_tier == "pro"

            # Same tiers in both responses
            assert result1.tiers[0].tier_name == result2.tiers[0].tier_name


class TestPricingServiceSingleton:
    """Tests for pricing_service singleton."""

    def test_singleton_instance_exists(self):
        """Verify singleton instance is created."""
        from app.services.pricing_service import pricing_service

        assert pricing_service is not None

    def test_singleton_is_pricing_service(self):
        """Verify singleton is a PricingService instance."""
        from app.services.pricing_service import pricing_service, PricingService

        assert isinstance(pricing_service, PricingService)
