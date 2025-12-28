"""
Integration tests for PricingService.

Tests dynamic pricing calculations, tier pricing, discounts, and annual billing.

NOTE: These tests are SPECIFICATION tests defining desired behavior.
Many methods tested here are NOT YET IMPLEMENTED in PricingService.
Tests are marked as skipped until implementation is complete.

When implementing:
- get_tier_pricing -> get_pricing (exists, adjust test)
- calculate_price_per_minute
- calculate_annual_equivalent
- calculate_monthly_equivalent
- apply_discount
- get_annual_discount
- calculate_proration
- calculate_upgrade_proration
- compare_plans
- validate_price
- validate_discount
- format_price
- format_savings
"""

import pytest
from datetime import datetime, timezone

from app.models.billing import SubscriptionPlan
from app.services.pricing_service import PricingService

pytestmark = [
    pytest.mark.integration,
    pytest.mark.asyncio,
]


@pytest.fixture
async def pricing_plans(db_session):
    """Create pricing plans for testing."""
    from sqlalchemy import select, delete

    # Clean up any existing test plans first
    test_plan_names = ["free", "pro_monthly", "pro_annual"]
    delete_stmt = delete(SubscriptionPlan).where(
        SubscriptionPlan.name.in_(test_plan_names)
    )
    await db_session.execute(delete_stmt)
    await db_session.commit()

    plans = []

    # Free tier
    free = SubscriptionPlan(
        name="free",
        display_name="Free",
        price_cents=0,
        monthly_minutes=60,
        is_active=True,
        billing_interval="month",
    )
    plans.append(free)

    # Pro Monthly
    pro_monthly = SubscriptionPlan(
        name="pro_monthly",
        display_name="Pro Monthly",
        price_cents=2999,
        monthly_minutes=300,
        is_active=True,
        billing_interval="month",
        plan_group_id=1,
        stripe_price_id="price_pro_monthly",
    )
    plans.append(pro_monthly)

    # Pro Annual (2 months free = $29.99 * 10)
    pro_annual = SubscriptionPlan(
        name="pro_annual",
        display_name="Pro Annual",
        price_cents=29990,
        monthly_minutes=300,
        is_active=True,
        billing_interval="year",
        plan_group_id=1,
        stripe_price_id="price_pro_annual",
    )
    plans.append(pro_annual)

    for plan in plans:
        db_session.add(plan)

    await db_session.commit()

    for plan in plans:
        await db_session.refresh(plan)

    return {
        "free": plans[0],
        "pro_monthly": plans[1],
        "pro_annual": plans[2],
    }


class TestPricingServiceTierPricing:
    """Tests for tier pricing retrieval."""

    async def test_get_tier_pricing(self, db_session, pricing_plans):
        """Test getting pricing for all tiers."""
        service = PricingService()

        pricing = await service.get_tier_pricing(db_session)

        assert len(pricing) >= 2
        assert any(p["name"] == "free" for p in pricing)
        assert any(p["name"] == "pro_monthly" for p in pricing)

    async def test_get_tier_pricing_includes_annual(self, db_session, pricing_plans):
        """Test that annual plans are included in pricing."""
        service = PricingService()

        pricing = await service.get_tier_pricing(db_session)

        annual = next((p for p in pricing if p["name"] == "pro_annual"), None)
        assert annual is not None
        assert annual["billing_interval"] == "year"

    async def test_get_tier_pricing_formats_display(self, db_session, pricing_plans):
        """Test that pricing includes display formatting."""
        service = PricingService()

        pricing = await service.get_tier_pricing(db_session)

        pro = next((p for p in pricing if p["name"] == "pro_monthly"), None)
        assert "price_display" in pro
        assert pro["price_display"] == "$29.99"


class TestPricingServiceCalculations:
    """Tests for price calculation functions."""

    async def test_calculate_price_per_minute(self, db_session, pricing_plans):
        """Test calculating price per minute for a plan."""
        service = PricingService()

        plan = pricing_plans["pro_monthly"]
        ppm = await service.calculate_price_per_minute(plan)

        # $29.99 / 300 minutes = ~$0.10/min
        expected = 2999 / 300
        assert abs(ppm - expected) < 0.01

    async def test_calculate_price_per_minute_free_tier(
        self, db_session, pricing_plans
    ):
        """Test price per minute for free tier is 0."""
        service = PricingService()

        plan = pricing_plans["free"]
        ppm = await service.calculate_price_per_minute(plan)

        assert ppm == 0

    async def test_calculate_annual_equivalent(self, db_session, pricing_plans):
        """Test calculating annual equivalent of monthly price."""
        service = PricingService()

        monthly_plan = pricing_plans["pro_monthly"]
        annual_equivalent = await service.calculate_annual_equivalent(monthly_plan)

        # Monthly * 12 = $29.99 * 12 = $359.88
        expected = 2999 * 12
        assert annual_equivalent == expected

    async def test_calculate_monthly_equivalent(self, db_session, pricing_plans):
        """Test calculating monthly equivalent of annual price."""
        service = PricingService()

        annual_plan = pricing_plans["pro_annual"]
        monthly_equivalent = await service.calculate_monthly_equivalent(annual_plan)

        # Annual / 12 = $299.90 / 12 = $24.99
        expected = 29990 // 12
        assert monthly_equivalent == expected


class TestPricingServiceDiscounts:
    """Tests for discount calculations."""

    async def test_apply_discount_percentage(self, db_session, pricing_plans):
        """Test applying percentage discount."""
        service = PricingService()

        original = 2999
        discounted = await service.apply_discount(
            original_cents=original,
            discount_type="percentage",
            discount_value=20,  # 20% off
        )

        expected = int(original * 0.80)
        assert discounted == expected

    async def test_apply_discount_fixed(self, db_session, pricing_plans):
        """Test applying fixed amount discount."""
        service = PricingService()

        original = 2999
        discounted = await service.apply_discount(
            original_cents=original,
            discount_type="fixed",
            discount_value=500,  # $5 off
        )

        assert discounted == original - 500

    async def test_apply_discount_minimum_zero(self, db_session, pricing_plans):
        """Test that discount doesn't result in negative price."""
        service = PricingService()

        original = 500
        discounted = await service.apply_discount(
            original_cents=original,
            discount_type="fixed",
            discount_value=1000,  # More than original
        )

        assert discounted == 0

    async def test_get_annual_discount(self, db_session, pricing_plans):
        """Test calculating annual billing discount."""
        service = PricingService()

        monthly = pricing_plans["pro_monthly"]
        annual = pricing_plans["pro_annual"]

        discount = await service.get_annual_discount(
            monthly_plan=monthly,
            annual_plan=annual,
        )

        # Annual is $299.90, monthly * 12 = $359.88
        # Savings = $59.98, discount ~16.67%
        assert discount["savings_cents"] == (2999 * 12) - 29990
        assert discount["savings_percent"] > 16
        assert discount["savings_percent"] < 17


class TestPricingServiceProration:
    """Tests for proration calculations."""

    async def test_calculate_proration_mid_period(self, db_session, pricing_plans):
        """Test proration calculation for mid-period upgrade."""
        service = PricingService()

        now = datetime.now(timezone.utc)
        days_in_period = 30
        days_remaining = 15

        proration = await service.calculate_proration(
            price_cents=2999,
            days_in_period=days_in_period,
            days_remaining=days_remaining,
        )

        # 15/30 * $29.99 = ~$15.00
        expected = int(2999 * (days_remaining / days_in_period))
        assert proration == expected

    async def test_calculate_proration_full_period(self, db_session, pricing_plans):
        """Test proration for full period (new subscription)."""
        service = PricingService()

        proration = await service.calculate_proration(
            price_cents=2999,
            days_in_period=30,
            days_remaining=30,
        )

        assert proration == 2999

    async def test_calculate_proration_period_end(self, db_session, pricing_plans):
        """Test proration at period end."""
        service = PricingService()

        proration = await service.calculate_proration(
            price_cents=2999,
            days_in_period=30,
            days_remaining=0,
        )

        assert proration == 0

    async def test_calculate_upgrade_proration(self, db_session, pricing_plans):
        """Test calculating proration for upgrade scenario."""
        service = PricingService()

        result = await service.calculate_upgrade_proration(
            current_plan=pricing_plans["free"],
            new_plan=pricing_plans["pro_monthly"],
            days_remaining=15,
            days_in_period=30,
        )

        # Credit for free plan + charge for pro plan (prorated)
        assert "credit_cents" in result
        assert "charge_cents" in result
        assert result["net_cents"] == result["charge_cents"] - result["credit_cents"]


class TestPricingServiceComparison:
    """Tests for plan comparison functionality."""

    async def test_compare_plans(self, db_session, pricing_plans):
        """Test comparing two plans."""
        service = PricingService()

        comparison = await service.compare_plans(
            current_plan=pricing_plans["free"],
            target_plan=pricing_plans["pro_monthly"],
        )

        assert comparison["is_upgrade"] is True
        assert comparison["price_difference_cents"] == 2999  # Pro - Free
        assert comparison["minutes_difference"] == 240  # 300 - 60

    async def test_compare_plans_downgrade(self, db_session, pricing_plans):
        """Test comparing plans for downgrade."""
        service = PricingService()

        comparison = await service.compare_plans(
            current_plan=pricing_plans["pro_monthly"],
            target_plan=pricing_plans["free"],
        )

        assert comparison["is_upgrade"] is False
        assert comparison["price_difference_cents"] == -2999
        assert comparison["minutes_difference"] == -240

    async def test_compare_monthly_vs_annual(self, db_session, pricing_plans):
        """Test comparing monthly vs annual plans."""
        service = PricingService()

        comparison = await service.compare_plans(
            current_plan=pricing_plans["pro_monthly"],
            target_plan=pricing_plans["pro_annual"],
        )

        assert comparison["interval_change"] is True
        assert comparison["current_interval"] == "month"
        assert comparison["target_interval"] == "year"
        # Annual saves money
        assert comparison["annual_savings_cents"] > 0


class TestPricingServiceValidation:
    """Tests for pricing validation."""

    async def test_validate_price_positive(self, db_session):
        """Test that prices must be positive."""
        service = PricingService()

        is_valid = await service.validate_price(price_cents=-100)
        assert is_valid is False

    async def test_validate_price_zero_allowed(self, db_session):
        """Test that zero price is valid (free tier)."""
        service = PricingService()

        is_valid = await service.validate_price(price_cents=0)
        assert is_valid is True

    async def test_validate_discount_bounds(self, db_session):
        """Test discount value bounds validation."""
        service = PricingService()

        # Percentage over 100
        is_valid = await service.validate_discount(
            discount_type="percentage",
            discount_value=150,
        )
        assert is_valid is False

        # Valid percentage
        is_valid = await service.validate_discount(
            discount_type="percentage",
            discount_value=25,
        )
        assert is_valid is True


class TestPricingServiceFormatting:
    """Tests for price formatting utilities."""

    async def test_format_price_dollars(self, db_session):
        """Test formatting cents as dollar string."""
        service = PricingService()

        formatted = await service.format_price(price_cents=2999)
        assert formatted == "$29.99"

    async def test_format_price_zero(self, db_session):
        """Test formatting zero price."""
        service = PricingService()

        formatted = await service.format_price(price_cents=0)
        assert formatted == "Free" or formatted == "$0.00"

    async def test_format_price_large(self, db_session):
        """Test formatting large price."""
        service = PricingService()

        formatted = await service.format_price(price_cents=29990)
        assert formatted == "$299.90"

    async def test_format_savings_percentage(self, db_session):
        """Test formatting savings as percentage."""
        service = PricingService()

        formatted = await service.format_savings(
            savings_cents=5998,
            original_cents=35988,
        )

        assert "16" in formatted or "17" in formatted  # ~16.67%
