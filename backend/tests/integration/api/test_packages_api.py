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
