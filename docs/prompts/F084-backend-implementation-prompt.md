# F084 Backend Implementation Prompt

## Context

You are implementing the **A La Carte Minute Packages** feature (F084) for PodForger. This feature replaces hardcoded pricing with database-driven minute packages and integrates Stripe Checkout for purchases.

**Design Document**: `docs/design/DD-F084-Minute-Packages.md`

**READ THE DESIGN DOCUMENT COMPLETELY BEFORE STARTING.**

---

## Summary of Changes

### NEW Components
1. **Database Table**: `minute_packages` - Configurable minute bundles
2. **Model**: `backend/app/models/minute_package.py`
3. **Service**: `backend/app/services/minute_package_service.py`
4. **Schemas**: Add to `backend/app/schemas/billing.py`
5. **Endpoints**:
   - `GET /billing/packages` - List active packages
   - `POST /billing/packages/{id}/checkout` - Create Stripe Checkout session
6. **Webhook Handler**: Handle `checkout.session.completed` for minute packages

### REMOVE Components
1. **Endpoints** (use Stripe Portal instead):
   - `GET /billing/payment-methods`
   - `POST /billing/payment-methods`
   - `DELETE /billing/payment-methods/{id}`
   - `POST /billing/payment-methods/{id}/default`
   - `POST /billing/minutes/purchase` (replaced by checkout flow)

### DEPRECATE
1. **Table**: `payment_methods` - Mark as deprecated, stop using

---

## Implementation Tasks (TDD Order)

### Task 1: Create Alembic Migration

**FIRST**, find the latest migration revision:
```bash
ls -la backend/alembic/versions/ | tail -5
```

**File**: `backend/alembic/versions/2025_12_06_1400_f084_minute_packages.py`

Create migration that:
1. Creates `minute_packages` table with all columns and constraints
2. Creates partial index `idx_minute_packages_active`
3. Inserts 3 default packages (starter, standard, bulk)
4. Adds deprecation comment to `payment_methods` table

**Test migration**:
```bash
cd backend
alembic upgrade head  # Apply
alembic downgrade -1  # Rollback
alembic upgrade head  # Re-apply
```

---

### Task 2: Create MinutePackage Model (TDD)

**Test File**: `backend/tests/unit/models/test_minute_package.py`

Write tests FIRST:
```python
"""Unit tests for MinutePackage model."""
import pytest
from app.models.minute_package import MinutePackage


class TestMinutePackageModel:
    """Test MinutePackage model properties and methods."""

    def test_create_minute_package(self):
        """Test creating a MinutePackage instance."""
        package = MinutePackage(
            name="test",
            display_name="Test Package",
            minutes=100,
            price_cents=4000,
            currency="usd",
        )
        assert package.name == "test"
        assert package.minutes == 100
        assert package.price_cents == 4000

    def test_price_per_minute_calculation(self):
        """Test price_per_minute property."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=100,
            price_cents=4000,
        )
        assert package.price_per_minute == 0.40  # $0.40 per minute

    def test_price_display_formatting(self):
        """Test price_display property."""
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

    def test_default_values(self):
        """Test default values are applied."""
        package = MinutePackage(
            name="test",
            display_name="Test",
            minutes=50,
            price_cents=2500,
        )
        assert package.currency == "usd"
        assert package.is_active is True
        assert package.is_popular is False
        assert package.expires_months == 12
        assert package.sort_order == 0
```

**Implementation File**: `backend/app/models/minute_package.py`

Implement the model as specified in design document Section 4.1.

**Run tests**:
```bash
cd backend
pytest tests/unit/models/test_minute_package.py -v
```

---

### Task 3: Create MinutePackageService (TDD)

**Test File**: `backend/tests/unit/services/test_minute_package_service.py`

Write tests FIRST:
```python
"""Unit tests for MinutePackageService."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta

from app.services.minute_package_service import MinutePackageService
from app.models.minute_package import MinutePackage


class TestMinutePackageService:
    """Test MinutePackageService methods."""

    @pytest.fixture
    def service(self):
        return MinutePackageService()

    @pytest.fixture
    def mock_db(self):
        return AsyncMock()

    @pytest.fixture
    def sample_packages(self):
        return [
            MinutePackage(
                package_id=1,
                name="starter",
                display_name="30 Minutes",
                minutes=30,
                price_cents=1500,
                currency="usd",
                expires_months=12,
                is_active=True,
                is_popular=False,
                sort_order=1,
            ),
            MinutePackage(
                package_id=2,
                name="standard",
                display_name="100 Minutes",
                minutes=100,
                price_cents=4000,
                currency="usd",
                savings_percent=20,
                expires_months=12,
                is_active=True,
                is_popular=True,
                sort_order=2,
            ),
        ]

    async def test_list_active_packages_returns_ordered_list(
        self, service, mock_db, sample_packages
    ):
        """Test list_active_packages returns packages ordered by sort_order."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = sample_packages
        mock_db.execute.return_value = mock_result

        packages = await service.list_active_packages(mock_db)

        assert len(packages) == 2
        assert packages[0].sort_order < packages[1].sort_order

    async def test_list_active_packages_empty_database(self, service, mock_db):
        """Test list_active_packages with no packages."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db.execute.return_value = mock_result

        packages = await service.list_active_packages(mock_db)

        assert packages == []

    async def test_get_package_by_id_found(self, service, mock_db, sample_packages):
        """Test get_package_by_id when package exists."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_packages[0]
        mock_db.execute.return_value = mock_result

        package = await service.get_package_by_id(mock_db, 1)

        assert package is not None
        assert package.package_id == 1
        assert package.name == "starter"

    async def test_get_package_by_id_not_found(self, service, mock_db):
        """Test get_package_by_id when package doesn't exist."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        package = await service.get_package_by_id(mock_db, 999)

        assert package is None

    async def test_process_purchase_creates_records(
        self, service, mock_db, sample_packages
    ):
        """Test process_purchase creates usage_record and invoice."""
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

        # Verify records created
        assert usage_record.user_id == 1
        assert usage_record.record_type == "purchase"
        assert usage_record.minutes == 30
        assert invoice.invoice_type == "a_la_carte"
        assert invoice.amount_total_cents == 1500

        # Verify db.add called twice
        assert mock_db.add.call_count == 2

    async def test_process_purchase_sets_expiration(
        self, service, mock_db, sample_packages
    ):
        """Test process_purchase sets correct expiration date."""
        package = sample_packages[0]  # 12 months expiry
        mock_db.add = MagicMock()
        mock_db.flush = AsyncMock()

        usage_record, _ = await service.process_purchase(
            db=mock_db,
            user_id=1,
            package=package,
            stripe_session_id="cs_test_123",
        )

        # Should expire ~12 months from now
        expected_expiry = datetime.utcnow() + timedelta(days=360)
        assert usage_record.expires_at is not None
        assert usage_record.expires_at > expected_expiry - timedelta(days=5)
        assert usage_record.expires_at < expected_expiry + timedelta(days=5)
```

**Implementation File**: `backend/app/services/minute_package_service.py`

Implement as specified in design document Section 4.3.

**Run tests**:
```bash
cd backend
pytest tests/unit/services/test_minute_package_service.py -v
```

---

### Task 4: Add Pydantic Schemas

**File**: `backend/app/schemas/billing.py`

Add the following schemas (from design document Section 4.2):
- `MinutePackageResponse`
- `MinutePackageListResponse`
- `PackageCheckoutRequest`
- `PackageCheckoutResponse`

**Test File**: `backend/tests/unit/schemas/test_billing_schema.py` (add to existing)

```python
class TestMinutePackageSchemas:
    """Test F084 minute package schemas."""

    def test_minute_package_response_from_model(self):
        """Test MinutePackageResponse validation from model attributes."""
        data = {
            "package_id": 1,
            "name": "starter",
            "display_name": "30 Minutes",
            "description": "Try it out",
            "minutes": 30,
            "price_cents": 1500,
            "price_display": "$15.00",
            "currency": "usd",
            "savings_percent": None,
            "is_popular": False,
            "expires_months": 12,
            "sort_order": 1,
        }
        response = MinutePackageResponse(**data)
        assert response.package_id == 1
        assert response.price_display == "$15.00"

    def test_package_checkout_request_validation(self):
        """Test PackageCheckoutRequest validation."""
        data = {
            "success_url": "https://example.com/success",
            "cancel_url": "https://example.com/cancel",
        }
        request = PackageCheckoutRequest(**data)
        assert request.success_url == "https://example.com/success"

    def test_package_checkout_request_requires_urls(self):
        """Test PackageCheckoutRequest requires both URLs."""
        with pytest.raises(ValidationError):
            PackageCheckoutRequest(success_url="https://example.com/success")
```

---

### Task 5: Implement API Endpoints (TDD)

**Test File**: `backend/tests/integration/api/test_billing_packages_api.py`

Write integration tests FIRST:
```python
"""Integration tests for F084 billing packages API."""
import pytest
from httpx import AsyncClient
from unittest.mock import patch, MagicMock

from app.models.minute_package import MinutePackage


class TestListPackagesEndpoint:
    """Test GET /api/v1/billing/packages endpoint."""

    @pytest.fixture(autouse=True)
    async def setup_packages(self, db_session):
        """Create test packages."""
        packages = [
            MinutePackage(
                name="starter",
                display_name="30 Minutes",
                description="Try it out",
                minutes=30,
                price_cents=1500,
                currency="usd",
                is_popular=False,
                expires_months=12,
                is_active=True,
                sort_order=1,
            ),
            MinutePackage(
                name="standard",
                display_name="100 Minutes",
                description="Most popular",
                minutes=100,
                price_cents=4000,
                currency="usd",
                savings_percent=20,
                is_popular=True,
                expires_months=12,
                is_active=True,
                sort_order=2,
            ),
            MinutePackage(
                name="inactive",
                display_name="Inactive Package",
                minutes=50,
                price_cents=2500,
                is_active=False,
                sort_order=99,
            ),
        ]
        for pkg in packages:
            db_session.add(pkg)
        await db_session.commit()

    async def test_list_packages_success(self, client: AsyncClient):
        """Test successful package listing."""
        response = await client.get("/api/v1/billing/packages")

        assert response.status_code == 200
        data = response.json()
        assert "packages" in data
        assert len(data["packages"]) == 2  # Excludes inactive

    async def test_list_packages_ordered_by_sort_order(self, client: AsyncClient):
        """Test packages are ordered by sort_order."""
        response = await client.get("/api/v1/billing/packages")

        data = response.json()
        assert data["packages"][0]["name"] == "starter"
        assert data["packages"][1]["name"] == "standard"

    async def test_list_packages_includes_all_fields(self, client: AsyncClient):
        """Test response includes all required fields."""
        response = await client.get("/api/v1/billing/packages")

        data = response.json()
        package = data["packages"][0]

        required_fields = [
            "package_id", "name", "display_name", "minutes",
            "price_cents", "price_display", "currency",
            "is_popular", "expires_months", "sort_order"
        ]
        for field in required_fields:
            assert field in package

    async def test_list_packages_excludes_inactive(self, client: AsyncClient):
        """Test inactive packages are not returned."""
        response = await client.get("/api/v1/billing/packages")

        data = response.json()
        names = [pkg["name"] for pkg in data["packages"]]
        assert "inactive" not in names


class TestPackageCheckoutEndpoint:
    """Test POST /api/v1/billing/packages/{id}/checkout endpoint."""

    @pytest.fixture(autouse=True)
    async def setup_package(self, db_session):
        """Create test package."""
        package = MinutePackage(
            package_id=1,
            name="starter",
            display_name="30 Minutes",
            minutes=30,
            price_cents=1500,
            currency="usd",
            is_active=True,
            sort_order=1,
        )
        db_session.add(package)
        await db_session.commit()

    async def test_checkout_requires_authentication(self, client: AsyncClient):
        """Test checkout endpoint requires authentication."""
        response = await client.post(
            "/api/v1/billing/packages/1/checkout",
            json={
                "success_url": "http://test.com/success",
                "cancel_url": "http://test.com/cancel",
            }
        )

        assert response.status_code == 401

    async def test_checkout_package_not_found(
        self, authenticated_client: AsyncClient
    ):
        """Test checkout with invalid package ID."""
        response = await authenticated_client.post(
            "/api/v1/billing/packages/999/checkout",
            json={
                "success_url": "http://test.com/success",
                "cancel_url": "http://test.com/cancel",
            }
        )

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @patch("stripe.checkout.Session.create")
    async def test_checkout_success(
        self, mock_stripe, authenticated_client: AsyncClient
    ):
        """Test successful checkout session creation."""
        mock_stripe.return_value = MagicMock(
            url="https://checkout.stripe.com/test",
            id="cs_test_123",
        )

        response = await authenticated_client.post(
            "/api/v1/billing/packages/1/checkout",
            json={
                "success_url": "http://test.com/success",
                "cancel_url": "http://test.com/cancel",
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert "checkout_url" in data
        assert "session_id" in data
        assert data["session_id"] == "cs_test_123"

    @patch("stripe.checkout.Session.create")
    async def test_checkout_includes_metadata(
        self, mock_stripe, authenticated_client: AsyncClient, test_user
    ):
        """Test checkout session includes correct metadata."""
        mock_stripe.return_value = MagicMock(
            url="https://checkout.stripe.com/test",
            id="cs_test_123",
        )

        await authenticated_client.post(
            "/api/v1/billing/packages/1/checkout",
            json={
                "success_url": "http://test.com/success",
                "cancel_url": "http://test.com/cancel",
            }
        )

        # Verify metadata was passed to Stripe
        call_kwargs = mock_stripe.call_args[1]
        metadata = call_kwargs["metadata"]
        assert metadata["type"] == "minute_package"
        assert metadata["package_id"] == "1"
        assert metadata["minutes"] == "30"
```

**Implementation File**: `backend/app/api/v1/billing.py`

Add endpoints as specified in design document Section 4.4.

**Run tests**:
```bash
cd backend
pytest tests/integration/api/test_billing_packages_api.py -v
```

---

### Task 6: Update Webhook Handler

**File**: `backend/app/api/v1/webhooks.py` (or wherever Stripe webhooks are handled)

Add handler for `checkout.session.completed` event with `type=minute_package` metadata.

**Test File**: `backend/tests/integration/api/test_webhook_f084.py`

```python
"""Integration tests for F084 webhook handling."""
import pytest
from httpx import AsyncClient
from unittest.mock import patch, MagicMock
import json


class TestPackagePurchaseWebhook:
    """Test checkout.session.completed webhook for minute packages."""

    @pytest.fixture
    def mock_webhook_event(self):
        """Create mock Stripe webhook event."""
        return {
            "id": "evt_test_123",
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "id": "cs_test_session",
                    "amount_total": 1500,
                    "metadata": {
                        "type": "minute_package",
                        "user_id": "1",
                        "package_id": "1",
                        "minutes": "30",
                    },
                }
            }
        }

    @patch("app.services.stripe_service.StripeService.verify_webhook_signature")
    async def test_webhook_processes_package_purchase(
        self, mock_verify, client: AsyncClient, mock_webhook_event, db_session
    ):
        """Test webhook creates usage_record for package purchase."""
        mock_verify.return_value = mock_webhook_event

        response = await client.post(
            "/api/v1/webhooks/stripe",
            content=json.dumps(mock_webhook_event),
            headers={"stripe-signature": "test_sig"},
        )

        assert response.status_code == 200

        # Verify usage record created
        from app.models.usage_record import UsageRecord
        from sqlalchemy import select

        stmt = select(UsageRecord).where(
            UsageRecord.user_id == 1,
            UsageRecord.record_type == "purchase",
        )
        result = await db_session.execute(stmt)
        record = result.scalar_one_or_none()

        assert record is not None
        assert record.minutes == 30

    @patch("app.services.stripe_service.StripeService.verify_webhook_signature")
    async def test_webhook_idempotent(
        self, mock_verify, client: AsyncClient, mock_webhook_event
    ):
        """Test webhook handles duplicate events."""
        mock_verify.return_value = mock_webhook_event

        # Send same event twice
        response1 = await client.post(
            "/api/v1/webhooks/stripe",
            content=json.dumps(mock_webhook_event),
            headers={"stripe-signature": "test_sig"},
        )
        response2 = await client.post(
            "/api/v1/webhooks/stripe",
            content=json.dumps(mock_webhook_event),
            headers={"stripe-signature": "test_sig"},
        )

        # Both should succeed (idempotent)
        assert response1.status_code == 200
        assert response2.status_code == 200
```

---

### Task 7: Remove Deprecated Endpoints

**File**: `backend/app/api/v1/billing.py`

Remove or comment out the following endpoints:
- `list_payment_methods`
- `add_payment_method`
- `remove_payment_method`
- `set_default_payment_method`
- `purchase_minutes` (old endpoint)

**Update**: Remove payment method related imports and service initialization.

---

### Task 8: Update Model Exports

**File**: `backend/app/models/__init__.py`

Add import for new model:
```python
from app.models.minute_package import MinutePackage
```

---

### Task 9: Update Documentation

1. **`docs/db_datamodel.md`**:
   - Add `minute_packages` table documentation
   - Update table count (Payment & Subscription: 8 → 9 tables)
   - Add deprecation note to `payment_methods` entry

2. **`docs/api-design.md`**:
   - Add `GET /billing/packages`
   - Add `POST /billing/packages/{id}/checkout`
   - Mark removed endpoints as DEPRECATED

---

## Verification Checklist

Before marking implementation complete:

- [ ] Alembic migration runs successfully (up and down)
- [ ] All unit tests pass with 85%+ coverage
- [ ] All integration tests pass
- [ ] `GET /billing/packages` returns active packages
- [ ] `POST /billing/packages/{id}/checkout` creates Stripe session
- [ ] Webhook processes `checkout.session.completed` correctly
- [ ] Deprecated endpoints removed/commented
- [ ] `docs/db_datamodel.md` updated
- [ ] `docs/api-design.md` updated
- [ ] No linting errors (`ruff check backend/`)
- [ ] No type errors (`mypy backend/`)

---

## Run All Tests

```bash
cd backend

# Unit tests
pytest tests/unit/models/test_minute_package.py -v
pytest tests/unit/services/test_minute_package_service.py -v
pytest tests/unit/schemas/test_billing_schema.py -v -k "MinutePackage"

# Integration tests
pytest tests/integration/api/test_billing_packages_api.py -v

# Full test suite with coverage
pytest tests/ --cov=app --cov-report=term-missing -k "f084 or minute_package or billing"
```

---

## Expected Output

After successful implementation:

```
tests/unit/models/test_minute_package.py ............ PASSED
tests/unit/services/test_minute_package_service.py ......... PASSED
tests/unit/schemas/test_billing_schema.py::TestMinutePackageSchemas .... PASSED
tests/integration/api/test_billing_packages_api.py ........... PASSED

---------- coverage: 87% ----------
```

---

## Report

When complete, generate implementation report at:
`docs/reports/F084-backend-implementation-report.md`

Include:
1. Files created/modified
2. Test coverage summary
3. Any deviations from design
4. Known issues or limitations
5. Documentation updates made
