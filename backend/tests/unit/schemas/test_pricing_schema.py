"""
Unit tests for pricing schemas (F051).

Tests Pydantic schema validation, serialization, and camelCase conversion.
"""

import pytest
from pydantic import ValidationError


class TestPricingInfo:
    """Tests for PricingInfo schema."""

    def test_pricing_info_schema_valid(self):
        """Test PricingInfo with valid data."""
        from app.schemas.pricing import PricingInfo

        pricing = PricingInfo(
            price_cents=1000,
            currency="USD",
            billing_interval="month",
            stripe_price_id="price_123abc"
        )

        assert pricing.price_cents == 1000
        assert pricing.currency == "USD"
        assert pricing.billing_interval == "month"
        assert pricing.stripe_price_id == "price_123abc"

    def test_pricing_info_defaults(self):
        """Test PricingInfo default values (USD, month)."""
        from app.schemas.pricing import PricingInfo

        pricing = PricingInfo(price_cents=500)

        assert pricing.price_cents == 500
        assert pricing.currency == "USD"
        assert pricing.billing_interval == "month"
        assert pricing.stripe_price_id is None

    def test_pricing_info_yearly_interval(self):
        """Test PricingInfo with yearly billing interval."""
        from app.schemas.pricing import PricingInfo

        pricing = PricingInfo(
            price_cents=9600,
            currency="USD",
            billing_interval="year"
        )

        assert pricing.billing_interval == "year"

    def test_pricing_info_camel_case_serialization(self):
        """Test PricingInfo serializes to camelCase."""
        from app.schemas.pricing import PricingInfo

        pricing = PricingInfo(
            price_cents=1000,
            currency="USD",
            billing_interval="month",
            stripe_price_id="price_123"
        )

        data = pricing.model_dump(by_alias=True)

        assert "priceCents" in data
        assert "billingInterval" in data
        assert "stripePriceId" in data
        assert data["priceCents"] == 1000


class TestTierFeatures:
    """Tests for TierFeatures schema."""

    def test_tier_features_schema(self):
        """Test TierFeatures boolean fields."""
        from app.schemas.pricing import TierFeatures

        features = TierFeatures(
            can_publish_publicly=True,
            has_analytics=True,
            has_youtube_integration=False,
            has_rss_feeds=False
        )

        assert features.can_publish_publicly is True
        assert features.has_analytics is True
        assert features.has_youtube_integration is False
        assert features.has_rss_feeds is False

    def test_tier_features_camel_case(self):
        """Test TierFeatures serializes to camelCase."""
        from app.schemas.pricing import TierFeatures

        features = TierFeatures(
            can_publish_publicly=True,
            has_analytics=False,
            has_youtube_integration=False,
            has_rss_feeds=True
        )

        data = features.model_dump(by_alias=True)

        assert "canPublishPublicly" in data
        assert "hasAnalytics" in data
        assert "hasYoutubeIntegration" in data
        assert "hasRssFeeds" in data


class TestPricingTier:
    """Tests for PricingTier schema."""

    def test_pricing_tier_schema_complete(self):
        """Test PricingTier with all fields."""
        from app.schemas.pricing import PricingTier, PricingInfo, TierFeatures

        tier = PricingTier(
            tier_name="pro",
            display_name="Pro Tier",
            description="For serious podcast creators",
            monthly_minutes_quota=240,
            max_podcasts=None,
            max_episode_duration_minutes=60,
            retention_days=90,
            features=TierFeatures(
                can_publish_publicly=True,
                has_analytics=True,
                has_youtube_integration=False,
                has_rss_feeds=False
            ),
            pricing=PricingInfo(
                price_cents=1000,
                currency="USD",
                billing_interval="month",
                stripe_price_id="price_pro_monthly"
            ),
            is_highlighted=True,
            cta_text="Upgrade to Pro",
            sort_order=1
        )

        assert tier.tier_name == "pro"
        assert tier.display_name == "Pro Tier"
        assert tier.monthly_minutes_quota == 240
        assert tier.max_podcasts is None
        assert tier.is_highlighted is True
        assert tier.pricing is not None
        assert tier.pricing.price_cents == 1000

    def test_pricing_tier_nullable_fields(self):
        """Test PricingTier with null maxPodcasts and pricing."""
        from app.schemas.pricing import PricingTier, TierFeatures

        tier = PricingTier(
            tier_name="free",
            display_name="Free Tier",
            description=None,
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
            pricing=None,
            is_highlighted=False,
            cta_text="Get Started Free",
            sort_order=0
        )

        assert tier.tier_name == "free"
        assert tier.description is None
        assert tier.max_podcasts == 3
        assert tier.pricing is None
        assert tier.is_highlighted is False

    def test_pricing_tier_camel_case(self):
        """Test PricingTier serializes to camelCase."""
        from app.schemas.pricing import PricingTier, TierFeatures

        tier = PricingTier(
            tier_name="free",
            display_name="Free Tier",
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
            cta_text="Get Started",
            sort_order=0
        )

        data = tier.model_dump(by_alias=True)

        assert "tierName" in data
        assert "displayName" in data
        assert "monthlyMinutesQuota" in data
        assert "maxPodcasts" in data
        assert "maxEpisodeDurationMinutes" in data
        assert "retentionDays" in data
        assert "isHighlighted" in data
        assert "ctaText" in data
        assert "sortOrder" in data


class TestPricingResponse:
    """Tests for PricingResponse schema."""

    def test_pricing_response_camel_case(self):
        """Test response uses camelCase aliases."""
        from app.schemas.pricing import (
            PricingResponse,
            PricingTier,
            TierFeatures
        )

        response = PricingResponse(
            tiers=[
                PricingTier(
                    tier_name="free",
                    display_name="Free Tier",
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
                    cta_text="Get Started",
                    sort_order=0
                )
            ],
            current_user_tier="free"
        )

        data = response.model_dump(by_alias=True)

        assert "tiers" in data
        assert "currentUserTier" in data
        assert data["currentUserTier"] == "free"
        assert len(data["tiers"]) == 1
        assert data["tiers"][0]["tierName"] == "free"

    def test_pricing_response_empty_tiers(self):
        """Test response with empty tiers array."""
        from app.schemas.pricing import PricingResponse

        response = PricingResponse(
            tiers=[],
            current_user_tier=None
        )

        assert response.tiers == []
        assert response.current_user_tier is None

    def test_pricing_response_unauthenticated(self):
        """Test response for unauthenticated user."""
        from app.schemas.pricing import PricingResponse, PricingTier, TierFeatures

        response = PricingResponse(
            tiers=[
                PricingTier(
                    tier_name="pro",
                    display_name="Pro",
                    monthly_minutes_quota=240,
                    max_podcasts=None,
                    max_episode_duration_minutes=60,
                    retention_days=90,
                    features=TierFeatures(
                        can_publish_publicly=True,
                        has_analytics=True,
                        has_youtube_integration=False,
                        has_rss_feeds=False
                    ),
                    is_highlighted=True,
                    cta_text="Upgrade",
                    sort_order=1
                )
            ],
            current_user_tier=None
        )

        data = response.model_dump(by_alias=True)
        assert data["currentUserTier"] is None

    def test_pricing_response_multiple_tiers(self):
        """Test response with multiple tiers."""
        from app.schemas.pricing import (
            PricingResponse,
            PricingTier,
            PricingInfo,
            TierFeatures
        )

        free_tier = PricingTier(
            tier_name="free",
            display_name="Free",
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
            pricing=None,
            is_highlighted=False,
            cta_text="Get Started Free",
            sort_order=0
        )

        pro_tier = PricingTier(
            tier_name="pro",
            display_name="Pro",
            monthly_minutes_quota=240,
            max_podcasts=None,
            max_episode_duration_minutes=60,
            retention_days=90,
            features=TierFeatures(
                can_publish_publicly=True,
                has_analytics=True,
                has_youtube_integration=False,
                has_rss_feeds=False
            ),
            pricing=PricingInfo(
                price_cents=1000,
                currency="USD",
                billing_interval="month",
                stripe_price_id="price_pro"
            ),
            is_highlighted=True,
            cta_text="Upgrade to Pro",
            sort_order=1
        )

        response = PricingResponse(
            tiers=[free_tier, pro_tier],
            current_user_tier="free"
        )

        assert len(response.tiers) == 2
        assert response.tiers[0].tier_name == "free"
        assert response.tiers[1].tier_name == "pro"
        assert response.current_user_tier == "free"
