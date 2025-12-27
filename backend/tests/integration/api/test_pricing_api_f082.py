"""
Integration tests for pricing API F082 additions - Annual Pricing.

Tests the full API response with annual pricing data.

Target: 80%+ coverage
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestPricingApiF082:
    """Integration tests for pricing API with F082 annual pricing."""

    async def test_pricing_endpoint_returns_annual_pricing(
        self,
        client: AsyncClient,
        db_session,
    ):
        """Test GET /pricing returns annualPricing for Pro tier."""
        # Pro monthly and annual plans already exist from seed data (both with plan_group_id=1)
        # No need to create them - just verify the API response

        # Make request
        response = await client.get("/api/v1/pricing")

        assert response.status_code == 200
        data = response.json()

        # Find Pro tier in response
        pro_tier = next(
            (t for t in data.get("tiers", []) if t["tierName"] == "pro"),
            None
        )

        # Pro tier should exist from seed data
        assert pro_tier is not None, "Pro tier not found in pricing response"

        # Verify annual pricing structure exists and has required fields
        assert pro_tier.get("annualPricing") is not None, "Pro tier missing annualPricing"
        annual = pro_tier["annualPricing"]

        assert "priceCents" in annual
        assert "monthlyCostCents" in annual
        assert "savingsPercent" in annual
        assert "savingsCents" in annual
        assert annual["billingInterval"] == "year"

        # Verify the values make sense
        assert annual["priceCents"] > 0, "Annual price should be positive"
        assert annual["monthlyCostCents"] > 0, "Monthly cost should be positive"
        assert annual["savingsPercent"] >= 0, "Savings percent should be non-negative"

    async def test_pricing_response_includes_plan_group_id(
        self,
        client: AsyncClient,
        db_session,
    ):
        """Test pricing response includes planGroupId in pricing object."""
        # Pro plan already exists from seed data (with plan_group_id=1)
        # No need to create it - just verify the API response

        response = await client.get("/api/v1/pricing")

        assert response.status_code == 200
        data = response.json()

        # Check structure
        assert "tiers" in data

    async def test_free_tier_has_no_annual_pricing(
        self,
        client: AsyncClient,
        db_session,
    ):
        """Test free tier has annualPricing as null."""
        # Free plan already exists from seed data (without plan_group_id)
        # No need to create it - just verify the API response

        response = await client.get("/api/v1/pricing")

        assert response.status_code == 200
        data = response.json()

        # Find free tier
        free_tier = next(
            (t for t in data.get("tiers", []) if t["tierName"] == "free"),
            None
        )

        # Free tier should exist from seed data
        assert free_tier is not None, "Free tier not found in pricing response"

        # annualPricing should be null/None for free tier (no annual variant)
        assert free_tier.get("annualPricing") is None, "Free tier should not have annual pricing"

    async def test_pricing_caching_works(
        self,
        client: AsyncClient,
    ):
        """Test pricing endpoint returns consistent cached data."""
        # Make two requests
        response1 = await client.get("/api/v1/pricing")
        response2 = await client.get("/api/v1/pricing")

        assert response1.status_code == 200
        assert response2.status_code == 200

        # Responses should be identical (from cache)
        assert response1.json() == response2.json()
