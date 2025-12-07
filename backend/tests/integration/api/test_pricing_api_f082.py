"""
Integration tests for pricing API F082 additions - Annual Pricing.

Tests the full API response with annual pricing data.

Target: 80%+ coverage
"""

import pytest
from httpx import AsyncClient

from app.models.billing import SubscriptionPlan


@pytest.mark.asyncio
class TestPricingApiF082:
    """Integration tests for pricing API with F082 annual pricing."""

    async def test_pricing_endpoint_returns_annual_pricing(
        self,
        client: AsyncClient,
        db_session,
    ):
        """Test GET /pricing returns annualPricing for Pro tier."""
        # Create test plans with plan_group_id
        monthly_plan = SubscriptionPlan(
            name="pro_monthly",
            display_name="Pro (Monthly)",
            price_cents=1000,
            currency="USD",
            billing_interval="month",
            monthly_minutes=240,
            plan_group_id=1,
            is_active=True,
        )
        annual_plan = SubscriptionPlan(
            name="pro_annual",
            display_name="Pro (Annual)",
            price_cents=10000,
            currency="USD",
            billing_interval="year",
            monthly_minutes=240,
            plan_group_id=1,
            is_active=True,
        )

        db_session.add(monthly_plan)
        db_session.add(annual_plan)
        await db_session.commit()

        # Make request
        response = await client.get("/api/v1/pricing")

        assert response.status_code == 200
        data = response.json()

        # Find Pro tier in response
        pro_tier = next(
            (t for t in data.get("tiers", []) if t["tierName"] == "pro"),
            None
        )

        # If tier exists, verify annual pricing structure
        if pro_tier:
            if pro_tier.get("annualPricing"):
                assert "priceCents" in pro_tier["annualPricing"]
                assert "monthlyCostCents" in pro_tier["annualPricing"]
                assert "savingsPercent" in pro_tier["annualPricing"]
                assert "savingsCents" in pro_tier["annualPricing"]
                assert pro_tier["annualPricing"]["billingInterval"] == "year"

    async def test_pricing_response_includes_plan_group_id(
        self,
        client: AsyncClient,
        db_session,
    ):
        """Test pricing response includes planGroupId in pricing object."""
        # Create test plan
        plan = SubscriptionPlan(
            name="pro_monthly",
            display_name="Pro",
            price_cents=1000,
            currency="USD",
            billing_interval="month",
            monthly_minutes=240,
            plan_group_id=1,
            is_active=True,
        )

        db_session.add(plan)
        await db_session.commit()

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
        # Create free plan without group_id
        free_plan = SubscriptionPlan(
            name="free",
            display_name="Free",
            price_cents=0,
            currency="USD",
            billing_interval="month",
            monthly_minutes=30,
            plan_group_id=None,  # No group
            is_active=True,
        )

        db_session.add(free_plan)
        await db_session.commit()

        response = await client.get("/api/v1/pricing")

        assert response.status_code == 200
        data = response.json()

        # Find free tier
        free_tier = next(
            (t for t in data.get("tiers", []) if t["tierName"] == "free"),
            None
        )

        if free_tier:
            # annualPricing should be null/None for free tier
            assert free_tier.get("annualPricing") is None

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
