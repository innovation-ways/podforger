"""
Integration tests for MinutePackageService.

Tests credit package management, minute allocation, and balance tracking.

NOTE: These tests are SPECIFICATION tests defining desired behavior.
Many methods tested here are NOT YET IMPLEMENTED in MinutePackageService.
Tests are marked as skipped until implementation is complete.

Existing methods:
- list_active_packages (implemented)
- get_package_by_id (implemented)

Methods to implement:
- get_package_by_name
- purchase_package
- get_balance
- get_package_balance
- get_expiring_minutes
- expire_old_minutes
- consume_minutes
- calculate_savings
- validate_package_for_purchase
"""

import pytest
from datetime import datetime, timedelta, timezone
from sqlalchemy import select

from app.models.minute_package import MinutePackage
from app.models.billing import UsageRecord
from app.services.minute_package_service import MinutePackageService

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


@pytest.fixture
async def minute_packages(db_session):
    """Create minute packages for testing."""
    packages = []

    starter = MinutePackage(
        name="test_starter",
        display_name="Starter Pack",
        description="Try it out",
        minutes=30,
        price_cents=1500,
        currency="usd",
        savings_percent=None,
        is_popular=False,
        expires_months=12,
        is_active=True,
        sort_order=1,
    )
    packages.append(starter)

    standard = MinutePackage(
        name="test_standard",
        display_name="Standard Pack",
        description="Most popular",
        minutes=100,
        price_cents=4000,
        currency="usd",
        savings_percent=20,
        is_popular=True,
        expires_months=12,
        is_active=True,
        sort_order=2,
    )
    packages.append(standard)

    bulk = MinutePackage(
        name="test_bulk",
        display_name="Bulk Pack",
        description="Best value",
        minutes=250,
        price_cents=8750,
        currency="usd",
        savings_percent=30,
        is_popular=False,
        expires_months=12,
        is_active=True,
        sort_order=3,
    )
    packages.append(bulk)

    for pkg in packages:
        db_session.add(pkg)

    await db_session.commit()

    for pkg in packages:
        await db_session.refresh(pkg)

    return {
        "starter": packages[0],
        "standard": packages[1],
        "bulk": packages[2],
    }


class TestMinutePackageServiceListPackages:
    """Tests for listing available packages."""

    async def test_list_active_packages(self, db_session, minute_packages):
        """Test listing all active packages."""
        service = MinutePackageService()

        packages = await service.list_active_packages(db_session)

        # Should include our test packages
        pkg_names = [p.name for p in packages]
        assert "test_starter" in pkg_names
        assert "test_standard" in pkg_names
        assert "test_bulk" in pkg_names

    async def test_list_active_packages_ordered_by_sort_order(
        self, db_session, minute_packages
    ):
        """Test that packages are ordered by sort_order."""
        service = MinutePackageService()

        packages = await service.list_active_packages(db_session)

        # Filter to our test packages
        test_packages = [p for p in packages if p.name.startswith("test_")]

        sort_orders = [p.sort_order for p in test_packages]
        assert sort_orders == sorted(sort_orders)

    async def test_list_active_packages_excludes_inactive(
        self, db_session, minute_packages
    ):
        """Test that inactive packages are excluded."""
        # Create inactive package
        inactive = MinutePackage(
            name="test_inactive",
            display_name="Inactive Pack",
            minutes=50,
            price_cents=2000,
            is_active=False,
            is_popular=False,
            expires_months=12,
            sort_order=99,
        )
        db_session.add(inactive)
        await db_session.commit()

        service = MinutePackageService()
        packages = await service.list_active_packages(db_session)

        pkg_names = [p.name for p in packages]
        assert "test_inactive" not in pkg_names


class TestMinutePackageServiceGetPackage:
    """Tests for retrieving individual packages."""

    async def test_get_package_by_id(self, db_session, minute_packages):
        """Test retrieving package by ID."""
        service = MinutePackageService()
        pkg = minute_packages["standard"]

        result = await service.get_package_by_id(db_session, pkg.package_id)

        assert result is not None
        assert result.name == "test_standard"
        assert result.minutes == 100
        assert result.price_cents == 4000

    async def test_get_package_by_id_not_found(self, db_session):
        """Test retrieving non-existent package returns None."""
        service = MinutePackageService()

        result = await service.get_package_by_id(db_session, 99999)

        assert result is None

    @pytest.mark.skip(reason="get_package_by_name not yet implemented - specification test")
    async def test_get_package_by_name(self, db_session, minute_packages):
        """Test retrieving package by name."""
        service = MinutePackageService()

        result = await service.get_package_by_name(db_session, "test_bulk")

        assert result is not None
        assert result.minutes == 250
        assert result.price_cents == 8750


@pytest.mark.skip(reason="purchase_package not yet implemented - specification tests")
class TestMinutePackageServicePurchase:
    """Tests for package purchase operations."""

    async def test_purchase_package(self, db_session, test_user, minute_packages):
        """Test purchasing a package creates usage record."""
        service = MinutePackageService()
        pkg = minute_packages["standard"]

        usage_record = await service.purchase_package(
            db=db_session,
            user_id=test_user.user_id,
            package=pkg,
            stripe_invoice_id="inv_test_purchase",
        )

        assert usage_record is not None
        assert usage_record.user_id == test_user.user_id
        assert usage_record.minutes == pkg.minutes
        assert usage_record.record_type == "purchase"

    async def test_purchase_package_sets_expiration(
        self, db_session, test_user, minute_packages
    ):
        """Test that purchased minutes have correct expiration."""
        service = MinutePackageService()
        pkg = minute_packages["starter"]

        usage_record = await service.purchase_package(
            db=db_session,
            user_id=test_user.user_id,
            package=pkg,
            stripe_invoice_id="inv_test_expire",
        )

        # Expiration should be ~12 months from now
        expected_expiry = datetime.utcnow() + timedelta(days=365)
        assert usage_record.expires_at is not None
        assert abs((usage_record.expires_at - expected_expiry).days) <= 1

    async def test_purchase_multiple_packages(
        self, db_session, test_user, minute_packages
    ):
        """Test purchasing multiple packages."""
        service = MinutePackageService()

        # Purchase two packages
        record1 = await service.purchase_package(
            db=db_session,
            user_id=test_user.user_id,
            package=minute_packages["starter"],
            stripe_invoice_id="inv_test_1",
        )

        record2 = await service.purchase_package(
            db=db_session,
            user_id=test_user.user_id,
            package=minute_packages["standard"],
            stripe_invoice_id="inv_test_2",
        )

        assert record1.usage_record_id != record2.usage_record_id
        assert record1.minutes == 30
        assert record2.minutes == 100


@pytest.mark.skip(reason="balance methods not yet implemented - specification tests")
class TestMinutePackageServiceBalance:
    """Tests for balance tracking operations."""

    async def test_get_balance(self, db_session, test_user, minute_packages):
        """Test getting user's minute balance."""
        service = MinutePackageService()

        # Purchase some minutes
        await service.purchase_package(
            db=db_session,
            user_id=test_user.user_id,
            package=minute_packages["standard"],
            stripe_invoice_id="inv_balance_test",
        )

        balance = await service.get_balance(db_session, test_user.user_id)

        assert balance >= 100  # At least the purchased minutes

    async def test_get_balance_empty(self, db_session, test_user):
        """Test getting balance with no purchases."""
        service = MinutePackageService()

        balance = await service.get_balance(db_session, test_user.user_id)

        assert balance == 0

    async def test_get_balance_after_consumption(
        self, db_session, test_user, minute_packages
    ):
        """Test balance after consuming minutes."""
        service = MinutePackageService()

        # Purchase minutes
        await service.purchase_package(
            db=db_session,
            user_id=test_user.user_id,
            package=minute_packages["standard"],
            stripe_invoice_id="inv_consume_test",
        )

        # Simulate consumption
        consumption = UsageRecord(
            user_id=test_user.user_id,
            record_type="consumption",
            minutes=-30,  # Negative for consumption
            description="Episode generation",
        )
        db_session.add(consumption)
        await db_session.commit()

        balance = await service.get_balance(db_session, test_user.user_id)

        assert balance == 70  # 100 - 30

    async def test_get_package_balance_only(
        self, db_session, test_user, minute_packages
    ):
        """Test getting only package balance (excluding subscription quota)."""
        service = MinutePackageService()

        # Purchase a package
        await service.purchase_package(
            db=db_session,
            user_id=test_user.user_id,
            package=minute_packages["starter"],
            stripe_invoice_id="inv_pkg_only",
        )

        # Add subscription quota (should not count)
        quota = UsageRecord(
            user_id=test_user.user_id,
            record_type="monthly_quota",
            minutes=300,
            description="Monthly quota grant",
        )
        db_session.add(quota)
        await db_session.commit()

        package_balance = await service.get_package_balance(
            db_session, test_user.user_id
        )

        # Should only include purchased minutes, not quota
        assert package_balance == 30


@pytest.mark.skip(reason="expiration methods not yet implemented - specification tests")
class TestMinutePackageServiceExpiration:
    """Tests for minute expiration handling."""

    async def test_get_expiring_minutes(self, db_session, test_user, minute_packages):
        """Test getting minutes expiring soon."""
        service = MinutePackageService()

        # Create purchase with expiration in 15 days
        expiring_soon = UsageRecord(
            user_id=test_user.user_id,
            record_type="purchase",
            minutes=50,
            description="Expiring soon",
            expires_at=datetime.utcnow() + timedelta(days=15),
        )
        db_session.add(expiring_soon)

        # Create purchase with expiration in 60 days
        not_expiring = UsageRecord(
            user_id=test_user.user_id,
            record_type="purchase",
            minutes=100,
            description="Not expiring",
            expires_at=datetime.utcnow() + timedelta(days=60),
        )
        db_session.add(not_expiring)
        await db_session.commit()

        expiring = await service.get_expiring_minutes(
            db=db_session,
            user_id=test_user.user_id,
            days=30,
        )

        assert expiring == 50  # Only the one expiring in 15 days

    async def test_expire_old_minutes(self, db_session, test_user):
        """Test expiring old purchased minutes."""
        service = MinutePackageService()

        # Create expired purchase
        expired = UsageRecord(
            user_id=test_user.user_id,
            record_type="purchase",
            minutes=75,
            description="Expired minutes",
            expires_at=datetime.utcnow() - timedelta(days=1),
        )
        db_session.add(expired)
        await db_session.commit()
        expired_id = expired.usage_record_id

        count = await service.expire_old_minutes(db_session)

        # Should create expiration record
        result = await db_session.execute(
            select(UsageRecord).where(
                UsageRecord.user_id == test_user.user_id,
                UsageRecord.record_type == "expired",
            )
        )
        expiration_records = result.scalars().all()

        assert count >= 1
        assert any(r.minutes == -75 for r in expiration_records)


@pytest.mark.skip(reason="consume_minutes not yet implemented - specification tests")
class TestMinutePackageServiceConsumption:
    """Tests for minute consumption operations."""

    async def test_consume_minutes(self, db_session, test_user, minute_packages):
        """Test consuming minutes from purchased package."""
        service = MinutePackageService()

        # Purchase minutes
        await service.purchase_package(
            db=db_session,
            user_id=test_user.user_id,
            package=minute_packages["standard"],
            stripe_invoice_id="inv_consume",
        )

        # Consume minutes
        consumed = await service.consume_minutes(
            db=db_session,
            user_id=test_user.user_id,
            minutes=25,
            description="Test episode",
            episode_id=1,
        )

        assert consumed is True

        # Verify balance reduced
        balance = await service.get_balance(db_session, test_user.user_id)
        assert balance == 75  # 100 - 25

    async def test_consume_minutes_insufficient_balance(
        self, db_session, test_user, minute_packages
    ):
        """Test consuming more minutes than available."""
        service = MinutePackageService()

        # Purchase small package
        await service.purchase_package(
            db=db_session,
            user_id=test_user.user_id,
            package=minute_packages["starter"],
            stripe_invoice_id="inv_insufficient",
        )

        # Try to consume more than available
        consumed = await service.consume_minutes(
            db=db_session,
            user_id=test_user.user_id,
            minutes=50,  # More than 30 available
            description="Too many minutes",
            episode_id=1,
        )

        assert consumed is False

    async def test_consume_minutes_creates_usage_record(
        self, db_session, test_user, minute_packages
    ):
        """Test that consumption creates proper usage record."""
        service = MinutePackageService()

        # Purchase minutes
        await service.purchase_package(
            db=db_session,
            user_id=test_user.user_id,
            package=minute_packages["standard"],
            stripe_invoice_id="inv_record",
        )

        await service.consume_minutes(
            db=db_session,
            user_id=test_user.user_id,
            minutes=15,
            description="Test consumption",
            episode_id=42,
        )

        # Find consumption record
        result = await db_session.execute(
            select(UsageRecord).where(
                UsageRecord.user_id == test_user.user_id,
                UsageRecord.record_type == "consumption",
                UsageRecord.episode_id == 42,
            )
        )
        record = result.scalar_one_or_none()

        assert record is not None
        assert record.minutes == -15  # Negative for consumption
        assert "Test consumption" in record.description


@pytest.mark.skip(reason="price_per_minute and calculate_savings not yet implemented - specification tests")
class TestMinutePackageServicePricing:
    """Tests for package pricing calculations."""

    async def test_price_per_minute(self, db_session, minute_packages):
        """Test calculating price per minute for each package."""
        service = MinutePackageService()

        starter = minute_packages["starter"]
        standard = minute_packages["standard"]
        bulk = minute_packages["bulk"]

        # Starter: $15/30 min = $0.50/min
        assert starter.price_per_minute == 0.50

        # Standard: $40/100 min = $0.40/min
        assert standard.price_per_minute == 0.40

        # Bulk: $87.50/250 min = $0.35/min
        assert bulk.price_per_minute == 0.35

    async def test_calculate_savings(self, db_session, minute_packages):
        """Test calculating savings percentage."""
        service = MinutePackageService()

        starter = minute_packages["starter"]
        bulk = minute_packages["bulk"]

        savings = await service.calculate_savings(
            reference_package=starter,
            discount_package=bulk,
        )

        # Bulk is 30% cheaper per minute than starter
        # Starter: $0.50/min, Bulk: $0.35/min
        # Savings: (0.50 - 0.35) / 0.50 = 30%
        assert savings == 30


@pytest.mark.skip(reason="validate_package_for_purchase not yet implemented - specification tests")
class TestMinutePackageServiceValidation:
    """Tests for package validation."""

    async def test_validate_package_active(self, db_session, minute_packages):
        """Test validating active package."""
        service = MinutePackageService()

        pkg = minute_packages["standard"]
        is_valid = await service.validate_package_for_purchase(db_session, pkg)

        assert is_valid is True

    async def test_validate_package_inactive(self, db_session):
        """Test validating inactive package."""
        inactive = MinutePackage(
            name="test_validate_inactive",
            display_name="Inactive",
            minutes=50,
            price_cents=2000,
            is_active=False,
            is_popular=False,
            expires_months=12,
            sort_order=99,
        )
        db_session.add(inactive)
        await db_session.commit()
        await db_session.refresh(inactive)

        service = MinutePackageService()
        is_valid = await service.validate_package_for_purchase(db_session, inactive)

        assert is_valid is False
