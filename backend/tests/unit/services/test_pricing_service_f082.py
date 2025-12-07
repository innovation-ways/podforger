"""
Unit tests for pricing_service.py F082 additions - Annual Pricing.

Tests the plan grouping and annual pricing calculation functionality.

Target: 80%+ coverage
"""

from unittest.mock import MagicMock

import pytest

from app.services.pricing_service import PricingService


class TestPlanGrouping:
    """Tests for _group_plans_by_group_id method."""

    def test_groups_plans_by_group_id(self):
        """Test plans are grouped correctly by plan_group_id."""
        service = PricingService()

        # Create mock plans
        monthly_plan = MagicMock()
        monthly_plan.plan_group_id = 1
        monthly_plan.billing_interval = "month"
        monthly_plan.name = "pro_monthly"

        annual_plan = MagicMock()
        annual_plan.plan_group_id = 1
        annual_plan.billing_interval = "year"
        annual_plan.name = "pro_annual"

        free_plan = MagicMock()
        free_plan.plan_group_id = None
        free_plan.billing_interval = "month"
        free_plan.name = "free"

        plans = [monthly_plan, annual_plan, free_plan]

        result = service._group_plans_by_group_id(plans)

        assert 1 in result
        assert "month" in result[1]
        assert "year" in result[1]
        assert result[1]["month"] == monthly_plan
        assert result[1]["year"] == annual_plan
        # Free plan (None group_id) should not be in groups
        assert None not in result

    def test_handles_empty_plan_list(self):
        """Test handles empty plan list."""
        service = PricingService()

        result = service._group_plans_by_group_id([])

        assert result == {}

    def test_handles_plans_with_null_group_id(self):
        """Test plans with NULL plan_group_id are excluded."""
        service = PricingService()

        plan = MagicMock()
        plan.plan_group_id = None
        plan.billing_interval = "month"

        result = service._group_plans_by_group_id([plan])

        assert result == {}

    def test_multiple_plan_groups(self):
        """Test handles multiple different plan groups."""
        service = PricingService()

        # Group 1: Pro
        pro_monthly = MagicMock()
        pro_monthly.plan_group_id = 1
        pro_monthly.billing_interval = "month"

        pro_annual = MagicMock()
        pro_annual.plan_group_id = 1
        pro_annual.billing_interval = "year"

        # Group 2: Creator
        creator_monthly = MagicMock()
        creator_monthly.plan_group_id = 2
        creator_monthly.billing_interval = "month"

        plans = [pro_monthly, pro_annual, creator_monthly]

        result = service._group_plans_by_group_id(plans)

        assert len(result) == 2
        assert 1 in result
        assert 2 in result
        assert "year" not in result[2]  # Creator only has monthly


class TestAnnualSavingsCalculation:
    """Tests for _calculate_annual_savings method."""

    def test_calculates_17_percent_savings(self):
        """Test 17% savings calculation for $10/mo vs $100/yr."""
        service = PricingService()

        # $10/month = $120/year, $100/year = 17% savings
        monthly_price = 1000  # $10 in cents
        annual_price = 10000  # $100 in cents

        savings_percent, savings_cents = service._calculate_annual_savings(
            monthly_price, annual_price
        )

        assert savings_percent == 16  # (2000/12000)*100 = 16.67, int = 16
        assert savings_cents == 2000  # $120 - $100 = $20

    def test_calculates_exact_20_percent_savings(self):
        """Test exact 20% savings calculation."""
        service = PricingService()

        monthly_price = 1000  # $10 in cents
        annual_price = 9600  # $96 in cents (20% off $120)

        savings_percent, savings_cents = service._calculate_annual_savings(
            monthly_price, annual_price
        )

        assert savings_percent == 20
        assert savings_cents == 2400  # $120 - $96 = $24

    def test_zero_monthly_price_returns_zero_savings(self):
        """Test zero monthly price returns zero savings (avoid division by zero)."""
        service = PricingService()

        savings_percent, savings_cents = service._calculate_annual_savings(0, 0)

        assert savings_percent == 0
        assert savings_cents == 0

    def test_no_savings_when_same_price(self):
        """Test no savings when annual = monthly * 12."""
        service = PricingService()

        monthly_price = 1000
        annual_price = 12000  # No discount

        savings_percent, savings_cents = service._calculate_annual_savings(
            monthly_price, annual_price
        )

        assert savings_percent == 0
        assert savings_cents == 0


class TestGetAnnualPricing:
    """Tests for _get_annual_pricing method."""

    def test_returns_annual_pricing_info(self):
        """Test returns AnnualPricingInfo when annual variant exists."""
        service = PricingService()

        monthly_plan = MagicMock()
        monthly_plan.plan_group_id = 1
        monthly_plan.price_cents = 1000

        annual_plan = MagicMock()
        annual_plan.plan_group_id = 1
        annual_plan.price_cents = 10000
        annual_plan.currency = "USD"
        annual_plan.stripe_price_id = "price_annual_xxx"

        plan_groups = {1: {"month": monthly_plan, "year": annual_plan}}

        result = service._get_annual_pricing(monthly_plan, plan_groups)

        assert result is not None
        assert result.price_cents == 10000
        assert result.billing_interval == "year"
        assert result.plan_group_id == 1
        assert result.monthly_cost_cents == 833  # 10000 / 12
        assert result.savings_percent == 16
        assert result.savings_cents == 2000

    def test_returns_none_when_no_annual_variant(self):
        """Test returns None when no annual variant exists."""
        service = PricingService()

        monthly_plan = MagicMock()
        monthly_plan.plan_group_id = 1
        monthly_plan.price_cents = 1000

        plan_groups = {1: {"month": monthly_plan}}  # No "year" key

        result = service._get_annual_pricing(monthly_plan, plan_groups)

        assert result is None

    def test_returns_none_when_plan_group_is_none(self):
        """Test returns None when plan has no group_id."""
        service = PricingService()

        monthly_plan = MagicMock()
        monthly_plan.plan_group_id = None

        plan_groups = {}

        result = service._get_annual_pricing(monthly_plan, plan_groups)

        assert result is None

    def test_returns_none_when_group_not_in_lookup(self):
        """Test returns None when group_id not in lookup dict."""
        service = PricingService()

        monthly_plan = MagicMock()
        monthly_plan.plan_group_id = 99  # Not in lookup

        plan_groups = {1: {"month": MagicMock(), "year": MagicMock()}}

        result = service._get_annual_pricing(monthly_plan, plan_groups)

        assert result is None


class TestMonthlyCostCalculation:
    """Tests for monthly equivalent cost calculation."""

    def test_calculates_monthly_equivalent_even_division(self):
        """Test monthly equivalent for even division."""
        service = PricingService()

        monthly_plan = MagicMock()
        monthly_plan.plan_group_id = 1
        monthly_plan.price_cents = 1000

        annual_plan = MagicMock()
        annual_plan.plan_group_id = 1
        annual_plan.price_cents = 12000  # Divides evenly
        annual_plan.currency = "USD"
        annual_plan.stripe_price_id = None

        plan_groups = {1: {"month": monthly_plan, "year": annual_plan}}

        result = service._get_annual_pricing(monthly_plan, plan_groups)

        assert result.monthly_cost_cents == 1000  # 12000 / 12

    def test_calculates_monthly_equivalent_rounds_down(self):
        """Test monthly equivalent rounds down (integer division)."""
        service = PricingService()

        monthly_plan = MagicMock()
        monthly_plan.plan_group_id = 1
        monthly_plan.price_cents = 1000

        annual_plan = MagicMock()
        annual_plan.plan_group_id = 1
        annual_plan.price_cents = 10000  # 10000/12 = 833.33
        annual_plan.currency = "USD"
        annual_plan.stripe_price_id = None

        plan_groups = {1: {"month": monthly_plan, "year": annual_plan}}

        result = service._get_annual_pricing(monthly_plan, plan_groups)

        assert result.monthly_cost_cents == 833  # Rounded down


class TestFreeTierHandling:
    """Tests for free tier (no annual variant expected)."""

    def test_free_tier_has_no_annual_variant(self):
        """Test free tier correctly returns no annual pricing."""
        service = PricingService()

        free_plan = MagicMock()
        free_plan.plan_group_id = None
        free_plan.price_cents = 0

        plan_groups = {}  # No groups for free

        result = service._get_annual_pricing(free_plan, plan_groups)

        assert result is None
