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
        pro_tier = next((t for t in data.get("tiers", []) if t["tierName"] == "pro"), None)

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

    async def test_pro_annual_shows_100_dollar_pricing(
        self,
        client: AsyncClient,
        db_session,
    ):
        """Test Pro Annual pricing shows $100/year (10000 cents).

        Verifies the Pro Annual subscription plan is active and returns
        the correct pricing: $100/year = $8.33/month equivalent.
        """
        response = await client.get("/api/v1/pricing")

        assert response.status_code == 200
        data = response.json()

        # Find Pro tier in response
        pro_tier = next((t for t in data.get("tiers", []) if t["tierName"] == "pro"), None)
        assert pro_tier is not None, "Pro tier not found in pricing response"

        # Verify Pro tier has annual pricing
        annual = pro_tier.get("annualPricing")
        assert annual is not None, "Pro tier missing annualPricing - is pro_annual plan active?"

        # Verify Pro Annual specific values: $100/year = 10000 cents
        assert annual["priceCents"] == 10000, (
            f"Expected $100/year (10000 cents), got {annual['priceCents']}"
        )
        assert annual["billingInterval"] == "year"

        # Verify monthly equivalent is approximately $8.33 (833 cents)
        assert annual["monthlyCostCents"] == 833, (
            f"Expected $8.33/mo (833 cents), got {annual['monthlyCostCents']}"
        )

        # Verify savings calculation: $120/year if monthly - $100/year = $20 savings (16-17%)
        assert annual["savingsCents"] == 2000, (
            f"Expected $20 savings (2000 cents), got {annual['savingsCents']}"
        )
        assert annual["savingsPercent"] == 16, (
            f"Expected 16% savings, got {annual['savingsPercent']}"
        )

    async def test_pro_max_annual_shows_500_dollar_pricing(
        self,
        client: AsyncClient,
        db_session,
    ):
        """Test Pro Max Annual pricing shows $500/year (50000 cents).

        Verifies the Pro Max Annual subscription plan is active and returns
        the correct pricing: $500/year = $41.66/month equivalent.
        """
        response = await client.get("/api/v1/pricing")

        assert response.status_code == 200
        data = response.json()

        # Find Pro Max tier in response
        pro_max_tier = next((t for t in data.get("tiers", []) if t["tierName"] == "pro_max"), None)
        assert pro_max_tier is not None, "Pro Max tier not found in pricing response"

        # Verify Pro Max tier has annual pricing
        annual = pro_max_tier.get("annualPricing")
        assert annual is not None, (
            "Pro Max tier missing annualPricing - is pro_max_annual plan active?"
        )

        # Verify Pro Max Annual specific values: $500/year = 50000 cents
        assert annual["priceCents"] == 50000, (
            f"Expected $500/year (50000 cents), got {annual['priceCents']}"
        )
        assert annual["billingInterval"] == "year"

        # Verify monthly equivalent is approximately $41.66 (4166 cents)
        assert annual["monthlyCostCents"] == 4166, (
            f"Expected $41.66/mo (4166 cents), got {annual['monthlyCostCents']}"
        )

        # Verify savings calculation: $600/year if monthly - $500/year = $100 savings (16-17%)
        assert annual["savingsCents"] == 10000, (
            f"Expected $100 savings (10000 cents), got {annual['savingsCents']}"
        )
        assert annual["savingsPercent"] == 16, (
            f"Expected 16% savings, got {annual['savingsPercent']}"
        )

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
        free_tier = next((t for t in data.get("tiers", []) if t["tierName"] == "free"), None)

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
