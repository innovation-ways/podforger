"""
Unit tests for Tier-related schemas.

Tests validation, serialization, and camelCase conversion for tier schemas.
"""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app.schemas.tier import (
    TierFeatures,
    TierDetails,
    TierComparisonResponse,
    PodcastQuota,
    MonthlyMinutesQuota,
    BillingPeriod,
    UserTierResponse,
    AffectedPodcast,
    DowngradePreviewResponse,
    AlacarteBreakdown,
)


class TestTierFeatures:
    """Tests for TierFeatures schema."""

    def test_valid_creation(self):
        """Test creating valid tier features."""
        features = TierFeatures(
            can_publish_publicly=True,
            has_analytics=True,
            has_youtube_integration=True,
            has_rss_feeds=True,
        )
        assert features.can_publish_publicly is True
        assert features.has_analytics is True
        assert features.has_youtube_integration is True
        assert features.has_rss_feeds is True

    def test_free_tier_features(self):
        """Test typical free tier features."""
        features = TierFeatures(
            can_publish_publicly=False,
            has_analytics=False,
            has_youtube_integration=False,
            has_rss_feeds=False,
        )
        assert features.can_publish_publicly is False
        assert features.has_analytics is False

    def test_serialization_to_camelcase(self):
        """Test serialization produces camelCase keys."""
        features = TierFeatures(
            can_publish_publicly=True,
            has_analytics=True,
            has_youtube_integration=False,
            has_rss_feeds=True,
        )
        data = features.model_dump(by_alias=True)

        assert "canPublishPublicly" in data
        assert "hasAnalytics" in data
        assert "hasYoutubeIntegration" in data
        assert "hasRssFeeds" in data

        # Verify snake_case not present
        assert "can_publish_publicly" not in data
        assert "has_analytics" not in data

    def test_camelcase_input_acceptance(self):
        """Test that camelCase field names are accepted."""
        data = {
            "canPublishPublicly": True,
            "hasAnalytics": True,
            "hasYoutubeIntegration": False,
            "hasRssFeeds": True,
        }
        features = TierFeatures(**data)
        assert features.can_publish_publicly is True
        assert features.has_youtube_integration is False


class TestTierDetails:
    """Tests for TierDetails schema."""

    def test_valid_creation(self):
        """Test creating valid tier details."""
        features = TierFeatures(
            can_publish_publicly=True,
            has_analytics=True,
            has_youtube_integration=True,
            has_rss_feeds=True,
        )
        tier = TierDetails(
            tier_name="pro",
            display_name="Pro",
            description="Professional tier with all features",
            monthly_minutes_quota=240,
            max_podcasts=10,
            max_episode_duration_minutes=60,
            retention_days=365,
            features=features,
        )
        assert tier.tier_name == "pro"
        assert tier.display_name == "Pro"
        assert tier.monthly_minutes_quota == 240

    def test_optional_description(self):
        """Test optional description field."""
        features = TierFeatures(
            can_publish_publicly=False,
            has_analytics=False,
            has_youtube_integration=False,
            has_rss_feeds=False,
        )
        tier = TierDetails(
            tier_name="free",
            display_name="Free",
            monthly_minutes_quota=60,
            max_episode_duration_minutes=15,
            retention_days=30,
            features=features,
        )
        assert tier.description is None

    def test_optional_max_podcasts(self):
        """Test optional max_podcasts (None means unlimited)."""
        features = TierFeatures(
            can_publish_publicly=True,
            has_analytics=True,
            has_youtube_integration=True,
            has_rss_feeds=True,
        )
        tier = TierDetails(
            tier_name="enterprise",
            display_name="Enterprise",
            monthly_minutes_quota=1000,
            max_podcasts=None,  # Unlimited
            max_episode_duration_minutes=120,
            retention_days=365,
            features=features,
        )
        assert tier.max_podcasts is None

    def test_serialization_to_camelcase(self):
        """Test serialization produces camelCase keys."""
        features = TierFeatures(
            can_publish_publicly=True,
            has_analytics=True,
            has_youtube_integration=True,
            has_rss_feeds=True,
        )
        tier = TierDetails(
            tier_name="pro",
            display_name="Pro",
            monthly_minutes_quota=240,
            max_episode_duration_minutes=60,
            retention_days=365,
            features=features,
        )
        data = tier.model_dump(by_alias=True)

        assert "tierName" in data
        assert "displayName" in data
        assert "monthlyMinutesQuota" in data
        assert "maxPodcasts" in data
        assert "maxEpisodeDurationMinutes" in data
        assert "retentionDays" in data


class TestTierComparisonResponse:
    """Tests for TierComparisonResponse schema."""

    def test_valid_response(self):
        """Test creating valid comparison response."""
        free_features = TierFeatures(
            can_publish_publicly=False,
            has_analytics=False,
            has_youtube_integration=False,
            has_rss_feeds=False,
        )
        pro_features = TierFeatures(
            can_publish_publicly=True,
            has_analytics=True,
            has_youtube_integration=True,
            has_rss_feeds=True,
        )
        free_tier = TierDetails(
            tier_name="free",
            display_name="Free",
            monthly_minutes_quota=60,
            max_podcasts=1,
            max_episode_duration_minutes=15,
            retention_days=30,
            features=free_features,
        )
        pro_tier = TierDetails(
            tier_name="pro",
            display_name="Pro",
            monthly_minutes_quota=240,
            max_podcasts=10,
            max_episode_duration_minutes=60,
            retention_days=365,
            features=pro_features,
        )
        response = TierComparisonResponse(tiers=[free_tier, pro_tier])
        assert len(response.tiers) == 2
        assert response.tiers[0].tier_name == "free"
        assert response.tiers[1].tier_name == "pro"

    def test_empty_tiers_list(self):
        """Test with empty tiers list."""
        response = TierComparisonResponse(tiers=[])
        assert len(response.tiers) == 0


class TestPodcastQuota:
    """Tests for PodcastQuota schema."""

    def test_valid_quota(self):
        """Test creating valid podcast quota."""
        quota = PodcastQuota(current=5, max=10)
        assert quota.current == 5
        assert quota.max == 10

    def test_unlimited_podcasts(self):
        """Test quota with unlimited podcasts."""
        quota = PodcastQuota(current=50, max=None)
        assert quota.max is None

    def test_serialization_to_camelcase(self):
        """Test serialization produces camelCase keys."""
        quota = PodcastQuota(current=3, max=5)
        data = quota.model_dump(by_alias=True)
        assert "current" in data
        assert "max" in data


class TestMonthlyMinutesQuota:
    """Tests for MonthlyMinutesQuota schema."""

    def test_valid_quota(self):
        """Test creating valid monthly minutes quota."""
        quota = MonthlyMinutesQuota(
            used=120,
            quota=240,
            remaining=120,
            percentage_used=50.0,
        )
        assert quota.used == 120
        assert quota.quota == 240
        assert quota.remaining == 120
        assert quota.percentage_used == 50.0

    def test_fully_used_quota(self):
        """Test quota that's fully used."""
        quota = MonthlyMinutesQuota(
            used=240,
            quota=240,
            remaining=0,
            percentage_used=100.0,
        )
        assert quota.remaining == 0
        assert quota.percentage_used == 100.0

    def test_serialization_to_camelcase(self):
        """Test serialization produces camelCase keys."""
        quota = MonthlyMinutesQuota(
            used=60,
            quota=120,
            remaining=60,
            percentage_used=50.0,
        )
        data = quota.model_dump(by_alias=True)
        assert "percentageUsed" in data
        assert "percentage_used" not in data


class TestBillingPeriod:
    """Tests for BillingPeriod schema."""

    def test_valid_period(self):
        """Test creating valid billing period."""
        period = BillingPeriod(
            start=datetime(2025, 11, 1, 0, 0, 0),
            end=datetime(2025, 12, 1, 0, 0, 0),
        )
        assert period.start.month == 11
        assert period.end.month == 12


class TestUserTierResponse:
    """Tests for UserTierResponse schema."""

    def test_valid_response(self):
        """Test creating valid user tier response."""
        features = TierFeatures(
            can_publish_publicly=True,
            has_analytics=True,
            has_youtube_integration=True,
            has_rss_feeds=True,
        )
        podcasts = PodcastQuota(current=5, max=10)
        monthly_minutes = MonthlyMinutesQuota(
            used=120,
            quota=240,
            remaining=120,
            percentage_used=50.0,
        )
        billing_period = BillingPeriod(
            start=datetime(2025, 11, 1),
            end=datetime(2025, 12, 1),
        )

        response = UserTierResponse(
            tier="pro",
            tier_display_name="Pro",
            podcasts=podcasts,
            monthly_minutes=monthly_minutes,
            alacarte_minutes=60,
            alacarte_breakdown=AlacarteBreakdown(
                total_purchased=60,
                total_remaining=60,
                packages=[]
            ),
            billing_period=billing_period,
            billing_interval="month",
            features=features,
        )

        assert response.tier == "pro"
        assert response.tier_display_name == "Pro"
        assert response.alacarte_minutes == 60
        assert response.alacarte_breakdown.total_remaining == 60
        assert response.podcasts.current == 5

    def test_serialization_to_camelcase(self):
        """Test serialization produces camelCase keys."""
        features = TierFeatures(
            can_publish_publicly=False,
            has_analytics=False,
            has_youtube_integration=False,
            has_rss_feeds=False,
        )
        response = UserTierResponse(
            tier="free",
            tier_display_name="Free",
            podcasts=PodcastQuota(current=1, max=1),
            monthly_minutes=MonthlyMinutesQuota(
                used=0, quota=60, remaining=60, percentage_used=0.0
            ),
            alacarte_minutes=0,
            alacarte_breakdown=None,
            billing_period=BillingPeriod(
                start=datetime(2025, 11, 1),
                end=datetime(2025, 12, 1),
            ),
            billing_interval="month",
            features=features,
        )
        data = response.model_dump(by_alias=True)

        assert "tierDisplayName" in data
        assert "monthlyMinutes" in data
        assert "alacarteMinutes" in data
        assert "alacarteBreakdown" in data
        assert "billingPeriod" in data
        assert "tier_display_name" not in data


class TestAffectedPodcast:
    """Tests for AffectedPodcast schema."""

    def test_valid_affected_podcast(self):
        """Test creating valid affected podcast."""
        podcast = AffectedPodcast(
            id=1,
            name="Tech News Daily",
            created_at=datetime(2025, 6, 1, 10, 0, 0),
            is_public=True,
            will_be_readonly=False,
            will_be_unpublished=True,
        )
        assert podcast.id == 1
        assert podcast.name == "Tech News Daily"
        assert podcast.is_public is True
        assert podcast.will_be_unpublished is True

    def test_serialization_to_camelcase(self):
        """Test serialization produces camelCase keys."""
        podcast = AffectedPodcast(
            id=1,
            name="Test",
            created_at=datetime.now(),
            is_public=False,
            will_be_readonly=True,
            will_be_unpublished=False,
        )
        data = podcast.model_dump(by_alias=True)

        assert "createdAt" in data
        assert "isPublic" in data
        assert "willBeReadonly" in data
        assert "willBeUnpublished" in data
        assert "is_public" not in data


class TestDowngradePreviewResponse:
    """Tests for DowngradePreviewResponse schema."""

    def test_valid_response(self):
        """Test creating valid downgrade preview response."""
        affected = AffectedPodcast(
            id=1,
            name="Podcast 1",
            created_at=datetime.now(),
            is_public=True,
            will_be_readonly=False,
            will_be_unpublished=True,
        )
        response = DowngradePreviewResponse(
            current_tier="pro",
            target_tier="free",
            affected_podcasts=[affected],
            total_affected=1,
        )
        assert response.current_tier == "pro"
        assert response.target_tier == "free"
        assert len(response.affected_podcasts) == 1
        assert response.total_affected == 1

    def test_no_affected_podcasts(self):
        """Test downgrade with no affected podcasts."""
        response = DowngradePreviewResponse(
            current_tier="pro",
            target_tier="basic",
            affected_podcasts=[],
            total_affected=0,
        )
        assert len(response.affected_podcasts) == 0
        assert response.total_affected == 0

    def test_multiple_affected_podcasts(self):
        """Test with multiple affected podcasts."""
        podcasts = [
            AffectedPodcast(
                id=i,
                name=f"Podcast {i}",
                created_at=datetime.now(),
                is_public=i % 2 == 0,
                will_be_readonly=True,
                will_be_unpublished=i % 2 == 0,
            )
            for i in range(1, 6)
        ]
        response = DowngradePreviewResponse(
            current_tier="enterprise",
            target_tier="free",
            affected_podcasts=podcasts,
            total_affected=5,
        )
        assert len(response.affected_podcasts) == 5
        assert response.total_affected == 5

    def test_serialization_to_camelcase(self):
        """Test serialization produces camelCase keys."""
        response = DowngradePreviewResponse(
            current_tier="pro",
            target_tier="free",
            affected_podcasts=[],
            total_affected=0,
        )
        data = response.model_dump(by_alias=True)

        assert "currentTier" in data
        assert "targetTier" in data
        assert "affectedPodcasts" in data
        assert "totalAffected" in data
        assert "current_tier" not in data
