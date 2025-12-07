"""Unit tests for MinutePackageService (F084).

Tests service methods for listing, retrieving, and processing package purchases.
"""
import pytest
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.minute_package_service import MinutePackageService
from app.models.minute_package import MinutePackage


class TestMinutePackageService:
    """Test MinutePackageService methods."""

    @pytest.fixture
    def service(self):
        """Create service instance."""
        return MinutePackageService()

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        return AsyncMock()

    @pytest.fixture
    def sample_packages(self):
        """Create sample packages for testing."""
        return [
            MinutePackage(
                package_id=1,
                name="starter",
                display_name="30 Minutes",
                description="Try it out",
                minutes=30,
                price_cents=1500,
                currency="usd",
                savings_percent=None,
                expires_months=12,
                is_active=True,
                is_popular=False,
                sort_order=1,
            ),
            MinutePackage(
                package_id=2,
                name="standard",
                display_name="100 Minutes",
                description="Most popular",
                minutes=100,
                price_cents=4000,
                currency="usd",
                savings_percent=20,
                expires_months=12,
                is_active=True,
                is_popular=True,
                sort_order=2,
            ),
            MinutePackage(
                package_id=3,
                name="bulk",
                display_name="250 Minutes",
                description="Best value",
                minutes=250,
                price_cents=8750,
                currency="usd",
                savings_percent=30,
                expires_months=12,
                is_active=True,
                is_popular=False,
                sort_order=3,
            ),
        ]


class TestListActivePackages(TestMinutePackageService):
    """Test list_active_packages method."""

    async def test_list_active_packages_returns_ordered_list(
        self, service, mock_db, sample_packages
    ):
        """Test list_active_packages returns packages ordered by sort_order."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = sample_packages
        mock_db.execute.return_value = mock_result

        packages = await service.list_active_packages(mock_db)

        assert len(packages) == 3
        assert packages[0].name == "starter"
        assert packages[1].name == "standard"
        assert packages[2].name == "bulk"
        # Verify ordering
        assert packages[0].sort_order < packages[1].sort_order < packages[2].sort_order

    async def test_list_active_packages_empty_database(self, service, mock_db):
        """Test list_active_packages with no packages."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db.execute.return_value = mock_result

        packages = await service.list_active_packages(mock_db)

        assert packages == []

    async def test_list_active_packages_single_package(self, service, mock_db, sample_packages):
        """Test list_active_packages with single package."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_packages[0]]
        mock_db.execute.return_value = mock_result

        packages = await service.list_active_packages(mock_db)

        assert len(packages) == 1
        assert packages[0].name == "starter"


class TestGetPackageById(TestMinutePackageService):
    """Test get_package_by_id method."""

    async def test_get_package_by_id_found(self, service, mock_db, sample_packages):
        """Test get_package_by_id when package exists."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_packages[0]
        mock_db.execute.return_value = mock_result

        package = await service.get_package_by_id(mock_db, 1)

        assert package is not None
        assert package.package_id == 1
        assert package.name == "starter"
        assert package.minutes == 30

    async def test_get_package_by_id_not_found(self, service, mock_db):
        """Test get_package_by_id when package doesn't exist."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        package = await service.get_package_by_id(mock_db, 999)

        assert package is None

    async def test_get_package_by_id_different_packages(
        self, service, mock_db, sample_packages
    ):
        """Test get_package_by_id returns correct package."""
        for expected_pkg in sample_packages:
            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = expected_pkg
            mock_db.execute.return_value = mock_result

            package = await service.get_package_by_id(mock_db, expected_pkg.package_id)

            assert package is not None
            assert package.name == expected_pkg.name


class TestProcessPurchase(TestMinutePackageService):
    """Test process_purchase method."""

    async def test_process_purchase_creates_usage_record(
        self, service, mock_db, sample_packages
    ):
        """Test process_purchase creates usage_record with correct data."""
        package = sample_packages[0]  # starter: 30 min, $15
        mock_db.add = MagicMock()
        mock_db.flush = AsyncMock()

        usage_record, invoice = await service.process_purchase(
            db=mock_db,
            user_id=1,
            package=package,
            stripe_session_id="cs_test_123",
            stripe_invoice_id="in_test_456",
        )

        # Verify usage record
        assert usage_record.user_id == 1
        assert usage_record.record_type == "purchase"
        assert usage_record.minutes == 30
        assert "30 Minutes" in usage_record.description

    async def test_process_purchase_creates_invoice(
        self, service, mock_db, sample_packages
    ):
        """Test process_purchase creates invoice with correct data."""
        package = sample_packages[0]
        mock_db.add = MagicMock()
        mock_db.flush = AsyncMock()

        usage_record, invoice = await service.process_purchase(
            db=mock_db,
            user_id=1,
            package=package,
            stripe_session_id="cs_test_123",
            stripe_invoice_id="in_test_456",
        )

        # Verify invoice
        assert invoice.user_id == 1
        assert invoice.invoice_type == "a_la_carte"
        assert invoice.amount_total_cents == 1500
        assert invoice.status == "paid"
        assert invoice.currency == "usd"

    async def test_process_purchase_sets_expiration(
        self, service, mock_db, sample_packages
    ):
        """Test process_purchase sets correct expiration date."""
        package = sample_packages[0]  # expires_months=12
        mock_db.add = MagicMock()
        mock_db.flush = AsyncMock()

        usage_record, _ = await service.process_purchase(
            db=mock_db,
            user_id=1,
            package=package,
            stripe_session_id="cs_test_123",
        )

        # Should expire ~12 months from now (360 days)
        expected_expiry = datetime.now(UTC) + timedelta(days=360)
        assert usage_record.expires_at is not None
        # Allow 5 day tolerance for test timing
        assert usage_record.expires_at > expected_expiry - timedelta(days=5)
        assert usage_record.expires_at < expected_expiry + timedelta(days=5)

    async def test_process_purchase_custom_expiration(
        self, service, mock_db, sample_packages
    ):
        """Test process_purchase with custom expiration period."""
        # Create package with 6 month expiry
        package = MinutePackage(
            package_id=4,
            name="short_term",
            display_name="Short Term",
            minutes=50,
            price_cents=2500,
            currency="usd",
            expires_months=6,
            is_active=True,
            is_popular=False,
            sort_order=4,
        )
        mock_db.add = MagicMock()
        mock_db.flush = AsyncMock()

        usage_record, _ = await service.process_purchase(
            db=mock_db,
            user_id=1,
            package=package,
            stripe_session_id="cs_test_123",
        )

        # Should expire ~6 months from now (180 days)
        expected_expiry = datetime.now(UTC) + timedelta(days=180)
        assert usage_record.expires_at > expected_expiry - timedelta(days=5)
        assert usage_record.expires_at < expected_expiry + timedelta(days=5)

    async def test_process_purchase_adds_to_session(
        self, service, mock_db, sample_packages
    ):
        """Test process_purchase adds records to database session."""
        package = sample_packages[0]
        mock_db.add = MagicMock()
        mock_db.flush = AsyncMock()

        await service.process_purchase(
            db=mock_db,
            user_id=1,
            package=package,
            stripe_session_id="cs_test_123",
        )

        # Verify db.add was called twice (usage_record + invoice)
        assert mock_db.add.call_count == 2
        # Verify flush was called
        assert mock_db.flush.called

    async def test_process_purchase_uses_session_id_as_invoice_fallback(
        self, service, mock_db, sample_packages
    ):
        """Test process_purchase uses session_id when no invoice_id provided."""
        package = sample_packages[0]
        mock_db.add = MagicMock()
        mock_db.flush = AsyncMock()

        _, invoice = await service.process_purchase(
            db=mock_db,
            user_id=1,
            package=package,
            stripe_session_id="cs_test_session_123",
            stripe_invoice_id=None,  # No invoice ID
        )

        # Should use session ID as fallback
        assert invoice.stripe_invoice_id == "cs_test_session_123"

    async def test_process_purchase_bulk_package(self, service, mock_db, sample_packages):
        """Test process_purchase with bulk package."""
        package = sample_packages[2]  # bulk: 250 min, $87.50
        mock_db.add = MagicMock()
        mock_db.flush = AsyncMock()

        usage_record, invoice = await service.process_purchase(
            db=mock_db,
            user_id=1,
            package=package,
            stripe_session_id="cs_test_123",
        )

        assert usage_record.minutes == 250
        assert invoice.amount_total_cents == 8750

    async def test_process_purchase_different_users(
        self, service, mock_db, sample_packages
    ):
        """Test process_purchase for different users."""
        package = sample_packages[0]
        mock_db.add = MagicMock()
        mock_db.flush = AsyncMock()

        for user_id in [1, 2, 3]:
            usage_record, invoice = await service.process_purchase(
                db=mock_db,
                user_id=user_id,
                package=package,
                stripe_session_id=f"cs_test_{user_id}",
            )

            assert usage_record.user_id == user_id
            assert invoice.user_id == user_id
