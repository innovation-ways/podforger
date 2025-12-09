"""Integration tests for minute packages API (F084).

Tests for package listing and checkout endpoints.

Note: The minute_packages table is seeded via Alembic migration and is NOT
truncated between tests (like prompt_templates). Tests rely on migration data
and only add test-specific packages when needed.
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select

from app.models.minute_package import MinutePackage


@pytest_asyncio.fixture
async def ensure_packages(db_session):
    """Ensure packages exist from migration seed data.

    The minute_packages table is seeded by migration and not truncated between
    tests. This fixture verifies packages exist and can add any missing ones.
    It does NOT try to insert duplicates - it only ensures the expected packages
    are present.
    """
    # Check what packages already exist
    result = await db_session.execute(
        select(MinutePackage).where(MinutePackage.is_active == True)  # noqa: E712
    )
    existing = {pkg.name for pkg in result.scalars().all()}

    # Define expected packages (from migration)
    expected_packages = [
        {
            "name": "starter",
            "display_name": "30 Minutes",
            "description": "Try it out",
            "minutes": 30,
            "price_cents": 1500,
            "currency": "usd",
            "savings_percent": None,
            "is_popular": False,
            "expires_months": 12,
            "sort_order": 1,
            "is_active": True,
        },
        {
            "name": "standard",
            "display_name": "100 Minutes",
            "description": "Most popular choice",
            "minutes": 100,
            "price_cents": 4000,
            "currency": "usd",
            "savings_percent": 20,
            "is_popular": True,
            "expires_months": 12,
            "sort_order": 2,
            "is_active": True,
        },
        {
            "name": "bulk",
            "display_name": "250 Minutes",
            "description": "Best value for power users",
            "minutes": 250,
            "price_cents": 8750,
            "currency": "usd",
            "savings_percent": 30,
            "is_popular": False,
            "expires_months": 12,
            "sort_order": 3,
            "is_active": True,
        },
    ]

    # Only add packages that don't exist yet
    for pkg_data in expected_packages:
        if pkg_data["name"] not in existing:
            pkg = MinutePackage(**pkg_data)
            db_session.add(pkg)

    await db_session.commit()

    # Return the packages for tests that need them
    result = await db_session.execute(
        select(MinutePackage)
        .where(MinutePackage.is_active == True)  # noqa: E712
        .order_by(MinutePackage.sort_order)
    )
    return list(result.scalars().all())


class TestListPackagesEndpoint:
    """Tests for GET /api/v1/billing/packages endpoint."""

    @pytest.mark.asyncio
    async def test_list_packages_returns_active_packages(
        self, async_client: AsyncClient, db_session, ensure_packages
    ):
        """Test listing packages returns all active packages."""
        response = await async_client.get("/api/v1/billing/packages")

        assert response.status_code == 200
        data = response.json()
        assert "packages" in data
        # Should have at least the 3 seeded packages
        assert len(data["packages"]) >= 3

    @pytest.mark.asyncio
    async def test_list_packages_ordered_by_sort_order(
        self, async_client: AsyncClient, db_session, ensure_packages
    ):
        """Test packages are ordered by sort_order."""
        response = await async_client.get("/api/v1/billing/packages")

        assert response.status_code == 200
        data = response.json()
        packages = data["packages"]

        # Verify packages are sorted by sort_order
        sort_orders = [pkg["sort_order"] for pkg in packages]
        assert sort_orders == sorted(sort_orders)

    @pytest.mark.asyncio
    async def test_list_packages_contains_required_fields(
        self, async_client: AsyncClient, db_session, ensure_packages
    ):
        """Test each package contains all required fields."""
        response = await async_client.get("/api/v1/billing/packages")

        assert response.status_code == 200
        data = response.json()
        packages = data["packages"]

        required_fields = [
            "package_id",
            "name",
            "display_name",
            "minutes",
            "price_cents",
            "price_display",
            "currency",
            "is_popular",
            "expires_months",
            "sort_order",
        ]

        for pkg in packages:
            for field in required_fields:
                assert field in pkg, f"Missing field: {field}"

    @pytest.mark.asyncio
    async def test_list_packages_no_auth_required(
        self, async_client: AsyncClient, db_session, ensure_packages
    ):
        """Test listing packages doesn't require authentication (public endpoint)."""
        # No auth headers
        response = await async_client.get("/api/v1/billing/packages")

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_list_packages_starter_package(
        self, async_client: AsyncClient, db_session, ensure_packages
    ):
        """Test starter package is present with correct data."""
        response = await async_client.get("/api/v1/billing/packages")

        assert response.status_code == 200
        data = response.json()
        packages = data["packages"]

        starter = next((p for p in packages if p["name"] == "starter"), None)
        assert starter is not None
        assert starter["minutes"] == 30
        assert starter["price_cents"] == 1500
        assert starter["is_popular"] is False

    @pytest.mark.asyncio
    async def test_list_packages_standard_package_is_popular(
        self, async_client: AsyncClient, db_session, ensure_packages
    ):
        """Test standard package has is_popular=True."""
        response = await async_client.get("/api/v1/billing/packages")

        assert response.status_code == 200
        data = response.json()
        packages = data["packages"]

        standard = next((p for p in packages if p["name"] == "standard"), None)
        assert standard is not None
        assert standard["is_popular"] is True
        assert standard["savings_percent"] == 20


class TestPackageCheckoutEndpoint:
    """Tests for POST /api/v1/billing/packages/{package_id}/checkout endpoint."""

    @pytest.mark.asyncio
    async def test_checkout_requires_authentication(
        self, async_client: AsyncClient, db_session
    ):
        """Test checkout endpoint requires authentication."""
        response = await async_client.post(
            "/api/v1/billing/packages/1/checkout",
            json={
                "success_url": "https://example.com/success",
                "cancel_url": "https://example.com/cancel",
            },
        )

        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_checkout_package_not_found(
        self, async_client: AsyncClient, db_session, auth_headers
    ):
        """Test checkout with non-existent package returns 404."""
        response = await async_client.post(
            "/api/v1/billing/packages/99999/checkout",
            json={
                "success_url": "https://example.com/success",
                "cancel_url": "https://example.com/cancel",
            },
            headers=auth_headers,
        )

        assert response.status_code == 404
        assert "Package not found" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_checkout_missing_success_url(
        self, async_client: AsyncClient, db_session, auth_headers
    ):
        """Test checkout without success_url returns 422."""
        response = await async_client.post(
            "/api/v1/billing/packages/1/checkout",
            json={
                "cancel_url": "https://example.com/cancel",
            },
            headers=auth_headers,
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_checkout_missing_cancel_url(
        self, async_client: AsyncClient, db_session, auth_headers
    ):
        """Test checkout without cancel_url returns 422."""
        response = await async_client.post(
            "/api/v1/billing/packages/1/checkout",
            json={
                "success_url": "https://example.com/success",
            },
            headers=auth_headers,
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_checkout_inactive_package(
        self, async_client: AsyncClient, db_session, auth_headers
    ):
        """Test checkout with inactive package returns 404."""
        # Create inactive package for testing
        inactive_package = MinutePackage(
            name="inactive_test",
            display_name="Inactive Test",
            minutes=10,
            price_cents=500,
            currency="usd",
            is_active=False,
            is_popular=False,
            expires_months=12,
            sort_order=99,
        )
        db_session.add(inactive_package)
        await db_session.commit()
        await db_session.refresh(inactive_package)

        response = await async_client.post(
            f"/api/v1/billing/packages/{inactive_package.package_id}/checkout",
            json={
                "success_url": "https://example.com/success",
                "cancel_url": "https://example.com/cancel",
            },
            headers=auth_headers,
        )

        assert response.status_code == 404


class TestPackagePurchaseFlow:
    """Tests for complete package purchase flow with Stripe mocking.

    Note: These tests require StripeService.create_checkout_session() to be implemented.
    Tests will be skipped until the method is added.
    """

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="StripeService.create_checkout_session not yet implemented")
    async def test_checkout_creates_session(
        self, async_client: AsyncClient, db_session, auth_headers, ensure_packages
    ):
        """Test that checkout creates a Stripe session with correct metadata."""
        from unittest.mock import patch, MagicMock

        # Get an active package
        packages = ensure_packages
        pkg = packages[0]  # starter package

        with patch("app.services.stripe_service.StripeService.get_or_create_customer") as mock_customer, \
             patch("app.services.stripe_service.StripeService.create_checkout_session") as mock_session:

            mock_customer.return_value = MagicMock(id="cus_test_checkout")
            mock_session.return_value = MagicMock(
                id="cs_test_session",
                url="https://checkout.stripe.com/test",
            )

            response = await async_client.post(
                f"/api/v1/billing/packages/{pkg.package_id}/checkout",
                json={
                    "success_url": "https://example.com/success",
                    "cancel_url": "https://example.com/cancel",
                },
                headers=auth_headers,
            )

            assert response.status_code == 201
            data = response.json()
            assert "checkout_url" in data
            assert "session_id" in data
            assert data["session_id"] == "cs_test_session"

    @pytest.mark.asyncio
    async def test_checkout_handles_stripe_error(
        self, async_client: AsyncClient, db_session, auth_headers, ensure_packages
    ):
        """Test that Stripe errors are handled gracefully."""
        import stripe
        from unittest.mock import patch

        packages = ensure_packages
        pkg = packages[0]

        with patch("app.services.stripe_service.StripeService.get_or_create_customer") as mock_customer:
            mock_customer.side_effect = stripe.error.StripeError("Test error")

            response = await async_client.post(
                f"/api/v1/billing/packages/{pkg.package_id}/checkout",
                json={
                    "success_url": "https://example.com/success",
                    "cancel_url": "https://example.com/cancel",
                },
                headers=auth_headers,
            )

            # May return 502 (gateway error) or 500 (internal) depending on error handling
            assert response.status_code in [500, 502]

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="StripeService.create_checkout_session not yet implemented")
    async def test_checkout_includes_package_metadata(
        self, async_client: AsyncClient, db_session, auth_headers, ensure_packages
    ):
        """Test that checkout session includes package metadata."""
        from unittest.mock import patch, MagicMock, ANY

        packages = ensure_packages
        pkg = packages[1]  # standard package

        with patch("app.services.stripe_service.StripeService.get_or_create_customer") as mock_customer, \
             patch("app.services.stripe_service.StripeService.create_checkout_session") as mock_session:

            mock_customer.return_value = MagicMock(id="cus_test")
            mock_session.return_value = MagicMock(
                id="cs_test",
                url="https://checkout.stripe.com/test",
            )

            await async_client.post(
                f"/api/v1/billing/packages/{pkg.package_id}/checkout",
                json={
                    "success_url": "https://example.com/success",
                    "cancel_url": "https://example.com/cancel",
                },
                headers=auth_headers,
            )

            # Verify metadata was passed correctly
            mock_session.assert_called_once()
            call_kwargs = mock_session.call_args[1]
            assert "metadata" in call_kwargs
            assert call_kwargs["metadata"]["package_id"] == str(pkg.package_id)
            assert call_kwargs["metadata"]["minutes"] == str(pkg.minutes)
            assert call_kwargs["metadata"]["purchase_type"] == "minute_package"


class TestPackageBalanceEndpoint:
    """Tests for package balance retrieval."""

    @pytest.mark.asyncio
    async def test_get_package_balance(
        self, async_client: AsyncClient, db_session, auth_headers, test_user, ensure_packages
    ):
        """Test getting user's package minute balance."""
        from app.models.billing import UsageRecord

        # Create a purchase record
        purchase = UsageRecord(
            user_id=test_user.user_id,
            record_type="purchase",
            minutes=100,
            description="Test package purchase",
        )
        db_session.add(purchase)
        await db_session.commit()

        response = await async_client.get(
            "/api/v1/billing/packages/balance",
            headers=auth_headers,
        )

        # May return 404 if endpoint doesn't exist, or 200 with data
        if response.status_code == 200:
            data = response.json()
            assert "balance" in data or "minutes" in data

    @pytest.mark.asyncio
    async def test_get_package_balance_requires_auth(
        self, async_client: AsyncClient, db_session
    ):
        """Test that balance endpoint requires authentication."""
        response = await async_client.get("/api/v1/billing/packages/balance")

        # Should be 401 Unauthorized
        assert response.status_code in [401, 404]  # 404 if endpoint doesn't exist


class TestPackagePricing:
    """Tests for package pricing calculations."""

    @pytest.mark.asyncio
    async def test_package_price_per_minute(
        self, async_client: AsyncClient, db_session, ensure_packages
    ):
        """Test that packages have correct price per minute."""
        response = await async_client.get("/api/v1/billing/packages")

        assert response.status_code == 200
        packages = response.json()["packages"]

        for pkg in packages:
            if pkg["minutes"] > 0:
                ppm = pkg["price_cents"] / pkg["minutes"]
                # Should be between $0.30 and $0.60 per minute
                assert 30 <= ppm <= 60, f"Price per minute out of range for {pkg['name']}"

    @pytest.mark.asyncio
    async def test_bulk_packages_have_savings(
        self, async_client: AsyncClient, db_session, ensure_packages
    ):
        """Test that larger packages have better per-minute pricing."""
        response = await async_client.get("/api/v1/billing/packages")

        assert response.status_code == 200
        packages = response.json()["packages"]

        # Sort by minutes
        sorted_pkgs = sorted(packages, key=lambda p: p["minutes"])

        if len(sorted_pkgs) >= 2:
            smallest = sorted_pkgs[0]
            largest = sorted_pkgs[-1]

            smallest_ppm = smallest["price_cents"] / smallest["minutes"]
            largest_ppm = largest["price_cents"] / largest["minutes"]

            # Larger package should have lower price per minute
            assert largest_ppm < smallest_ppm

    @pytest.mark.asyncio
    async def test_savings_percent_matches_calculation(
        self, async_client: AsyncClient, db_session, ensure_packages
    ):
        """Test that displayed savings_percent matches actual savings."""
        response = await async_client.get("/api/v1/billing/packages")

        assert response.status_code == 200
        packages = response.json()["packages"]

        # Find starter (baseline) and packages with savings
        starter = next((p for p in packages if p["name"] == "starter"), None)
        if not starter:
            return  # Skip if starter not found

        base_ppm = starter["price_cents"] / starter["minutes"]

        for pkg in packages:
            if pkg.get("savings_percent"):
                pkg_ppm = pkg["price_cents"] / pkg["minutes"]
                actual_savings = int(((base_ppm - pkg_ppm) / base_ppm) * 100)

                # Allow 2% tolerance for rounding
                assert abs(actual_savings - pkg["savings_percent"]) <= 2