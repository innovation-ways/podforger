"""Unit tests for MinutePackage model (F084).

Tests model creation, property calculations, and default values.
"""

import pytest

from app.models.minute_package import MinutePackage


class TestMinutePackageModel:
    """Test MinutePackage model properties and methods."""

    def test_create_minute_package(self):
        """Test creating a MinutePackage instance with required fields."""
        package = MinutePackage(
            name="test",
            display_name="Test Package",
            minutes=100,
            price_cents=4000,
            currency="usd",
        )
        assert package.name == "test"
        assert package.display_name == "Test Package"
        assert package.minutes == 100
        assert package.price_cents == 4000
        assert package.currency == "usd"

    def test_price_per_minute_calculation(self):
        """Test price_per_minute property calculates correctly."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=100,
            price_cents=4000,
        )
        # $40.00 / 100 minutes = $0.40 per minute
        assert package.price_per_minute == 0.40

    def test_price_per_minute_starter_package(self):
        """Test price_per_minute for starter package."""
        package = MinutePackage(
            name="starter",
            display_name="Starter",
            minutes=30,
            price_cents=1500,
        )
        # $15.00 / 30 minutes = $0.50 per minute
        assert package.price_per_minute == 0.50

    def test_price_per_minute_bulk_package(self):
        """Test price_per_minute for bulk package."""
        package = MinutePackage(
            name="bulk",
            display_name="Bulk",
            minutes=250,
            price_cents=8750,
        )
        # $87.50 / 250 minutes = $0.35 per minute
        assert package.price_per_minute == 0.35

    def test_price_display_formatting(self):
        """Test price_display property formats correctly."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=30,
            price_cents=1500,
        )
        assert package.price_display == "$15.00"

    def test_price_display_with_cents(self):
        """Test price_display with non-round dollar amount."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=250,
            price_cents=8750,
        )
        assert package.price_display == "$87.50"

    def test_price_display_single_digit_cents(self):
        """Test price_display with single digit cents."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=10,
            price_cents=505,
        )
        assert package.price_display == "$5.05"

    def test_repr(self):
        """Test string representation."""
        package = MinutePackage(
            name="starter",
            display_name="Starter Pack",
            minutes=30,
            price_cents=1500,
        )
        repr_str = repr(package)
        assert "starter" in repr_str
        assert "30 min" in repr_str
        assert "$15.00" in repr_str

    def test_currency_explicit_value(self):
        """Test currency can be explicitly set."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=50,
            price_cents=2500,
            currency="usd",
        )
        assert package.currency == "usd"

    def test_currency_custom_value(self):
        """Test currency can be set to another value."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=50,
            price_cents=2500,
            currency="eur",
        )
        assert package.currency == "eur"

    def test_is_active_true(self):
        """Test is_active can be set to True."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=50,
            price_cents=2500,
            is_active=True,
        )
        assert package.is_active is True

    def test_is_active_false(self):
        """Test is_active can be set to False."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=50,
            price_cents=2500,
            is_active=False,
        )
        assert package.is_active is False

    def test_is_popular_false(self):
        """Test is_popular can be set to False."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=50,
            price_cents=2500,
            is_popular=False,
        )
        assert package.is_popular is False

    def test_expires_months_explicit(self):
        """Test expires_months can be explicitly set."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=50,
            price_cents=2500,
            expires_months=12,
        )
        assert package.expires_months == 12

    def test_sort_order_explicit(self):
        """Test sort_order can be explicitly set."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=50,
            price_cents=2500,
            sort_order=0,
        )
        assert package.sort_order == 0

    def test_savings_percent_optional(self):
        """Test savings_percent can be None."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=50,
            price_cents=2500,
            savings_percent=None,
        )
        assert package.savings_percent is None

    def test_savings_percent_set(self):
        """Test savings_percent can be set."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=100,
            price_cents=4000,
            savings_percent=20,
        )
        assert package.savings_percent == 20

    def test_description_optional(self):
        """Test description can be None."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=50,
            price_cents=2500,
            description=None,
        )
        assert package.description is None

    def test_description_set(self):
        """Test description can be set."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=50,
            price_cents=2500,
            description="A test description",
        )
        assert package.description == "A test description"

    def test_stripe_price_id_optional(self):
        """Test stripe_price_id can be None."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=50,
            price_cents=2500,
            stripe_price_id=None,
        )
        assert package.stripe_price_id is None

    def test_stripe_price_id_set(self):
        """Test stripe_price_id can be set."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=50,
            price_cents=2500,
            stripe_price_id="price_123abc",
        )
        assert package.stripe_price_id == "price_123abc"

    def test_is_popular_flag(self):
        """Test is_popular can be set to True."""
        package = MinutePackage(
            name="standard",
            display_name="Standard",
            minutes=100,
            price_cents=4000,
            is_popular=True,
        )
        assert package.is_popular is True

    def test_custom_expires_months(self):
        """Test custom expires_months."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=50,
            price_cents=2500,
            expires_months=6,
        )
        assert package.expires_months == 6

    def test_custom_sort_order(self):
        """Test custom sort_order."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=50,
            price_cents=2500,
            sort_order=5,
        )
        assert package.sort_order == 5
