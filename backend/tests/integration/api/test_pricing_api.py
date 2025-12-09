"""
Integration tests for Pricing API (F051).

Tests complete HTTP workflows for pricing endpoint.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


class TestPricingAPI:
    """Integration tests for GET /api/v1/pricing endpoint."""

    @pytest.mark.asyncio
    async def test_get_pricing_public_access(self, client: AsyncClient):
        """Verify public access without authentication."""
        response = await client.get("/api/v1/pricing")

        assert response.status_code == 200
        data = response.json()
        assert "tiers" in data
        assert "currentUserTier" in data
        # Unauthenticated user should have null currentUserTier
        assert data["currentUserTier"] is None

    @pytest.mark.asyncio
    async def test_get_pricing_authenticated(
        self,
        client: AsyncClient,
        auth_headers: dict
    ):
        """Verify authenticated user gets their tier info."""
        response = await client.get(
            "/api/v1/pricing",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert "currentUserTier" in data
        # Authenticated user should have a tier (free or pro)
        assert data["currentUserTier"] in ["free", "pro", "creator", None]

    @pytest.mark.asyncio
    async def test_get_pricing_response_structure(self, client: AsyncClient):
        """Verify response matches OpenAPI schema."""
        response = await client.get("/api/v1/pricing")

        assert response.status_code == 200
        data = response.json()

        # Verify top-level structure
        assert isinstance(data["tiers"], list)

        # If tiers exist, verify tier structure
        if data["tiers"]:
            tier = data["tiers"][0]

            # Required fields per OpenAPI schema
            assert "tierName" in tier
            assert "displayName" in tier
            assert "monthlyMinutesQuota" in tier
            assert "maxEpisodeDurationMinutes" in tier
            assert "retentionDays" in tier
            assert "features" in tier
            assert "isHighlighted" in tier
            assert "ctaText" in tier
            assert "sortOrder" in tier

            # Verify features structure
            features = tier["features"]
            assert "canPublishPublicly" in features
            assert "hasAnalytics" in features
            assert "hasYoutubeIntegration" in features
            assert "hasRssFeeds" in features

    @pytest.mark.asyncio
    async def test_get_pricing_includes_free_tier(self, client: AsyncClient):
        """Verify free tier is included when tier seed data exists."""
        response = await client.get("/api/v1/pricing")

        assert response.status_code == 200
        data = response.json()

        # Skip if no tiers configured (seed data not present)
        if not data["tiers"]:
            pytest.skip("No tier configuration seed data available")

        tier_names = [t["tierName"] for t in data["tiers"]]
        assert "free" in tier_names

    @pytest.mark.asyncio
    async def test_get_pricing_includes_pro_tier(self, client: AsyncClient):
        """Verify pro tier is included with pricing when tier seed data exists."""
        response = await client.get("/api/v1/pricing")

        assert response.status_code == 200
        data = response.json()

        # Skip if no tiers configured (seed data not present)
        if not data["tiers"]:
            pytest.skip("No tier configuration seed data available")

        pro_tier = next(
            (t for t in data["tiers"] if t["tierName"] == "pro"),
            None
        )

        # Skip if pro tier not present (might only have free tier configured)
        if pro_tier is None:
            pytest.skip("Pro tier not configured in seed data")

        assert pro_tier["pricing"] is not None
        assert pro_tier["pricing"]["priceCents"] > 0

    @pytest.mark.asyncio
    async def test_get_pricing_camel_case_response(self, client: AsyncClient):
        """Verify response uses camelCase keys."""
        response = await client.get("/api/v1/pricing")

        assert response.status_code == 200
        data = response.json()

        # Verify camelCase at top level
        assert "currentUserTier" in data
        assert "current_user_tier" not in data

        # Verify camelCase in tier objects
        if data["tiers"]:
            tier = data["tiers"][0]
            assert "tierName" in tier
            assert "tier_name" not in tier
            assert "monthlyMinutesQuota" in tier
            assert "monthly_minutes_quota" not in tier
            assert "maxEpisodeDurationMinutes" in tier
            assert "max_episode_duration_minutes" not in tier

    @pytest.mark.asyncio
    async def test_get_pricing_tiers_sorted(self, client: AsyncClient):
        """Verify tiers are sorted by sortOrder."""
        response = await client.get("/api/v1/pricing")

        assert response.status_code == 200
        data = response.json()

        if len(data["tiers"]) >= 2:
            sort_orders = [t["sortOrder"] for t in data["tiers"]]
            assert sort_orders == sorted(sort_orders)

    @pytest.mark.asyncio
    async def test_get_pricing_free_tier_no_pricing(self, client: AsyncClient):
        """Verify free tier has null pricing."""
        response = await client.get("/api/v1/pricing")

        assert response.status_code == 200
        data = response.json()

        free_tier = next(
            (t for t in data["tiers"] if t["tierName"] == "free"),
            None
        )

        if free_tier:
            # Free tier should either have null pricing or price_cents = 0
            if free_tier.get("pricing"):
                assert free_tier["pricing"]["priceCents"] == 0
            else:
                assert free_tier["pricing"] is None

    @pytest.mark.asyncio
    async def test_get_pricing_pro_tier_highlighted(self, client: AsyncClient):
        """Verify pro tier is highlighted."""
        response = await client.get("/api/v1/pricing")

        assert response.status_code == 200
        data = response.json()

        pro_tier = next(
            (t for t in data["tiers"] if t["tierName"] == "pro"),
            None
        )

        if pro_tier:
            assert pro_tier["isHighlighted"] is True

    @pytest.mark.asyncio
    async def test_get_pricing_features_are_booleans(self, client: AsyncClient):
        """Verify all feature flags are booleans."""
        response = await client.get("/api/v1/pricing")

        assert response.status_code == 200
        data = response.json()

        for tier in data["tiers"]:
            features = tier["features"]
            assert isinstance(features["canPublishPublicly"], bool)
            assert isinstance(features["hasAnalytics"], bool)
            assert isinstance(features["hasYoutubeIntegration"], bool)
            assert isinstance(features["hasRssFeeds"], bool)

    @pytest.mark.asyncio
    async def test_get_pricing_quotas_are_integers(self, client: AsyncClient):
        """Verify quota fields are integers."""
        response = await client.get("/api/v1/pricing")

        assert response.status_code == 200
        data = response.json()

        for tier in data["tiers"]:
            assert isinstance(tier["monthlyMinutesQuota"], int)
            assert isinstance(tier["maxEpisodeDurationMinutes"], int)
            assert isinstance(tier["retentionDays"], int)
            assert isinstance(tier["sortOrder"], int)
            # maxPodcasts can be int or null
            assert tier["maxPodcasts"] is None or isinstance(
                tier["maxPodcasts"], int
            )


class TestPricingAPICaching:
    """Test caching behavior of the pricing endpoint."""

    @pytest.mark.asyncio
    async def test_pricing_response_time_acceptable(self, client: AsyncClient):
        """Verify response time is within acceptable range."""
        import time

        # Warm up (first request may be slower due to cache miss)
        await client.get("/api/v1/pricing")

        # Measure cached response
        start = time.time()
        response = await client.get("/api/v1/pricing")
        elapsed_ms = (time.time() - start) * 1000

        assert response.status_code == 200
        # Cached response should be fast (< 200ms)
        assert elapsed_ms < 200, f"Response took {elapsed_ms:.0f}ms, expected < 200ms"

    @pytest.mark.asyncio
    async def test_pricing_multiple_requests_consistent(self, client: AsyncClient):
        """Verify multiple requests return consistent data."""
        response1 = await client.get("/api/v1/pricing")
        response2 = await client.get("/api/v1/pricing")

        assert response1.status_code == 200
        assert response2.status_code == 200

        data1 = response1.json()
        data2 = response2.json()

        # Same tiers should be returned
        assert len(data1["tiers"]) == len(data2["tiers"])

        tier_names1 = {t["tierName"] for t in data1["tiers"]}
        tier_names2 = {t["tierName"] for t in data2["tiers"]}
        assert tier_names1 == tier_names2
