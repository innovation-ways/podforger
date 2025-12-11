# F089 Backend Implementation Prompt

**Feature ID**: F089 - Unified Pricing & Upgrade Flow
**Component**: Backend (Python/FastAPI)
**Design Document**: `docs/design/DD-F089-Unified-Upgrade-Flow.md`

---

## Instructions for AI Developer Agent

You are implementing the **backend** portion of F089 - Unified Pricing & Upgrade Flow. This feature consolidates all upgrade paths and implements Stripe Checkout for subscription purchases.

**CRITICAL**: Follow TDD (Test-Driven Development) strictly. Write tests FIRST, then implement.

---

## Prerequisites

Before starting, verify:
1. Read the design document: `docs/design/DD-F089-Unified-Upgrade-Flow.md`
2. Understand existing code:
   - `backend/app/api/v1/billing.py` - Existing billing endpoints
   - `backend/app/api/v1/pricing.py` - Existing pricing endpoints
   - `backend/app/services/subscription_service.py` - Subscription business logic
   - `backend/app/services/stripe_service.py` - Stripe API integration
   - `backend/app/schemas/billing.py` - Existing billing schemas
   - `backend/app/schemas/pricing.py` - Existing pricing schemas

---

## Implementation Tasks

### Task 1: Add New Schemas (TDD)

**File**: `backend/app/schemas/billing.py`

**Step 1 - RED**: Create test file `backend/tests/unit/schemas/test_billing_schema_f089.py`

```python
"""Unit tests for F089 billing schemas."""
import pytest
from pydantic import ValidationError
from app.schemas.billing import (
    SubscriptionCheckoutRequest,
    SubscriptionCheckoutResponse,
)


class TestSubscriptionCheckoutRequest:
    """Tests for SubscriptionCheckoutRequest schema (F089)."""

    def test_valid_request(self):
        """Test valid checkout request."""
        request = SubscriptionCheckoutRequest(
            plan_id=2,
            billing_interval="month",
            success_url="http://localhost:3000/success",
            cancel_url="http://localhost:3000/cancel"
        )
        assert request.plan_id == 2
        assert request.billing_interval == "month"

    def test_annual_billing_interval(self):
        """Test annual billing interval."""
        request = SubscriptionCheckoutRequest(
            plan_id=2,
            billing_interval="year",
            success_url="http://localhost:3000/success",
            cancel_url="http://localhost:3000/cancel"
        )
        assert request.billing_interval == "year"

    def test_invalid_billing_interval(self):
        """Test invalid billing interval rejected."""
        with pytest.raises(ValidationError):
            SubscriptionCheckoutRequest(
                plan_id=2,
                billing_interval="weekly",
                success_url="http://localhost:3000/success",
                cancel_url="http://localhost:3000/cancel"
            )

    def test_plan_id_must_be_positive(self):
        """Test plan_id must be positive."""
        with pytest.raises(ValidationError):
            SubscriptionCheckoutRequest(
                plan_id=0,
                billing_interval="month",
                success_url="http://localhost:3000/success",
                cancel_url="http://localhost:3000/cancel"
            )

    def test_urls_must_be_valid(self):
        """Test URLs must be valid format."""
        with pytest.raises(ValidationError):
            SubscriptionCheckoutRequest(
                plan_id=2,
                billing_interval="month",
                success_url="not-a-url",
                cancel_url="http://localhost:3000/cancel"
            )


class TestSubscriptionCheckoutResponse:
    """Tests for SubscriptionCheckoutResponse schema (F089)."""

    def test_valid_response(self):
        """Test valid checkout response."""
        response = SubscriptionCheckoutResponse(
            checkout_url="https://checkout.stripe.com/pay/cs_test_xxx",
            session_id="cs_test_xxx"
        )
        assert "stripe.com" in response.checkout_url
        assert response.session_id.startswith("cs_")
```

**Step 2 - GREEN**: Implement schemas in `backend/app/schemas/billing.py`

```python
# Add to backend/app/schemas/billing.py

from typing import Literal
from pydantic import BaseModel, Field, HttpUrl, ConfigDict


class SubscriptionCheckoutRequest(BaseModel):
    """Request for subscription checkout session (F089)."""
    plan_id: int = Field(..., gt=0, description="Plan ID to subscribe to")
    billing_interval: Literal["month", "year"] = Field(
        default="month",
        description="Billing interval: 'month' or 'year'"
    )
    success_url: HttpUrl = Field(..., description="URL after successful payment")
    cancel_url: HttpUrl = Field(..., description="URL if checkout cancelled")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "plan_id": 2,
                "billing_interval": "month",
                "success_url": "https://app.podforger.com/dashboard/settings/billing?success=true",
                "cancel_url": "https://app.podforger.com/dashboard/upgrade?cancelled=true"
            }
        }
    )


class SubscriptionCheckoutResponse(BaseModel):
    """Response with Stripe Checkout URL (F089)."""
    checkout_url: str = Field(..., description="Stripe Checkout URL to redirect to")
    session_id: str = Field(..., description="Stripe Checkout Session ID")
```

---

### Task 2: Add Upgrade Options Schema

**File**: `backend/app/schemas/pricing.py`

Add `UpgradeEligiblePlansResponse` schema:

```python
# Add to backend/app/schemas/pricing.py

class UpgradeEligiblePlansResponse(BaseModel):
    """Response with plans user can upgrade to (F089)."""
    current_tier: str = Field(..., description="User's current tier name")
    current_sort_order: int = Field(..., description="Current tier's sort order")
    eligible_plans: list[PricingTier] = Field(
        default_factory=list,
        description="Plans available for upgrade (sorted by sort_order)"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "current_tier": "free",
                "current_sort_order": 1,
                "eligible_plans": []
            }
        }
    )
```

---

### Task 3: Implement Subscription Checkout Endpoint (TDD)

**File**: `backend/app/api/v1/billing.py`

**Step 1 - RED**: Create tests `backend/tests/unit/api/test_billing_checkout_f089.py`

```python
"""Unit tests for subscription checkout endpoint (F089)."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException


class TestCreateSubscriptionCheckout:
    """Tests for POST /billing/subscriptions/checkout endpoint (F089)."""

    @pytest.fixture
    def mock_subscription_service(self):
        service = AsyncMock()
        service.get_plan_by_id = AsyncMock()
        service.get_user_tier = AsyncMock()
        return service

    @pytest.fixture
    def mock_stripe_service(self):
        service = AsyncMock()
        service.get_or_create_customer = AsyncMock(return_value="cus_test123")
        service.create_checkout_session = AsyncMock()
        return service

    async def test_creates_checkout_session_success(
        self, mock_subscription_service, mock_stripe_service
    ):
        """Test successful checkout session creation."""
        # Arrange
        mock_plan = MagicMock()
        mock_plan.plan_id = 2
        mock_plan.name = "pro"
        mock_plan.stripe_price_id = "price_test123"
        mock_subscription_service.get_plan_by_id.return_value = mock_plan
        mock_subscription_service.get_user_tier.return_value = "free"

        mock_session = MagicMock()
        mock_session.url = "https://checkout.stripe.com/pay/cs_test"
        mock_session.id = "cs_test_session123"
        mock_stripe_service.create_checkout_session.return_value = mock_session

        # Act & Assert - implement the endpoint and verify it works

    async def test_rejects_already_subscribed(self, mock_subscription_service):
        """Test error when user already on target tier."""
        mock_plan = MagicMock()
        mock_plan.name = "pro"
        mock_subscription_service.get_plan_by_id.return_value = mock_plan
        mock_subscription_service.get_user_tier.return_value = "pro"

        # Should raise 409 Conflict

    async def test_rejects_invalid_plan_id(self, mock_subscription_service):
        """Test error for non-existent plan."""
        mock_subscription_service.get_plan_by_id.return_value = None

        # Should raise 400 Bad Request
```

**Step 2 - GREEN**: Implement endpoint in `backend/app/api/v1/billing.py`

```python
# Add to backend/app/api/v1/billing.py

from app.schemas.billing import (
    SubscriptionCheckoutRequest,
    SubscriptionCheckoutResponse,
)


@router.post(
    "/subscriptions/checkout",
    response_model=SubscriptionCheckoutResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create subscription checkout session",
    description="Creates a Stripe Checkout session for subscription upgrade (F089)",
)
async def create_subscription_checkout(
    request: SubscriptionCheckoutRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionCheckoutResponse:
    """
    Create Stripe Checkout session for subscription upgrade.

    F089: Uses Stripe Checkout (not Elements) for subscription purchases.
    Consistent with minute package checkout flow (F084).

    Args:
        request: Checkout request with plan_id, billing_interval, URLs

    Returns:
        SubscriptionCheckoutResponse with checkout_url and session_id

    Raises:
        HTTPException 400: Invalid plan_id
        HTTPException 409: Already subscribed to this tier
    """
    subscription_service = SubscriptionService(db)
    stripe_service = StripeService()

    # Get the plan
    plan = await subscription_service.get_plan_by_id(request.plan_id)
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid plan ID"
        )

    # Verify plan has Stripe price ID
    if not plan.stripe_price_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Plan not configured for checkout"
        )

    # Get user's current tier
    user_tier = await subscription_service.get_user_tier(current_user.user_id)

    # Check if already on this tier (normalize names)
    tier_name = plan.name.replace("_monthly", "").replace("_annual", "")
    if user_tier and user_tier.lower() == tier_name.lower():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Already subscribed to {tier_name} tier"
        )

    # Get or create Stripe customer
    customer_id = await stripe_service.get_or_create_customer(
        user_id=current_user.user_id,
        email=current_user.email,
        name=f"{current_user.first_name} {current_user.last_name}".strip()
    )

    # Create checkout session
    checkout_session = await stripe_service.create_checkout_session(
        customer_id=customer_id,
        line_items=[{
            "price": plan.stripe_price_id,
            "quantity": 1
        }],
        mode="subscription",
        success_url=str(request.success_url),
        cancel_url=str(request.cancel_url),
        metadata={
            "user_id": str(current_user.user_id),
            "plan_id": str(plan.plan_id),
            "feature": "F089"
        }
    )

    return SubscriptionCheckoutResponse(
        checkout_url=checkout_session.url,
        session_id=checkout_session.id
    )
```

---

### Task 4: Implement Upgrade Options Endpoint (TDD)

**File**: `backend/app/api/v1/pricing.py`

**Step 1 - RED**: Create tests `backend/tests/unit/api/test_pricing_upgrade_f089.py`

```python
"""Unit tests for upgrade options endpoint (F089)."""
import pytest
from unittest.mock import AsyncMock, MagicMock


class TestGetUpgradeOptions:
    """Tests for GET /pricing/upgrade-options endpoint (F089)."""

    async def test_free_user_sees_pro_tier(self):
        """Free user should see Pro as upgrade option."""
        # Current tier: free (sort_order=1)
        # Available: pro (sort_order=2)
        # Expected: pro in eligible_plans

    async def test_pro_user_sees_no_upgrades(self):
        """Pro user should see empty eligible_plans."""
        # Current tier: pro (sort_order=2)
        # No tiers with sort_order > 2
        # Expected: empty list

    async def test_filters_by_sort_order(self):
        """Only tiers with higher sort_order are included."""
        # Arrange: Multiple tiers with various sort_orders
        # Assert: Only higher sort_order tiers returned

    async def test_includes_annual_pricing(self):
        """Annual pricing info should be included for tiers with annual variants."""
        # Assert: annual_pricing field populated when available
```

**Step 2 - GREEN**: Implement endpoint in `backend/app/api/v1/pricing.py`

```python
# Add to backend/app/api/v1/pricing.py

from app.schemas.pricing import UpgradeEligiblePlansResponse


@router.get(
    "/upgrade-options",
    response_model=UpgradeEligiblePlansResponse,
    summary="Get upgrade-eligible plans",
    description="Returns plans user can upgrade to based on tier sort_order (F089)",
)
async def get_upgrade_options(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UpgradeEligiblePlansResponse:
    """
    Get plans user can upgrade to based on sort_order.

    F089: Returns only plans with higher sort_order than current tier.
    Filters out downgrades and current plan.

    Returns:
        UpgradeEligiblePlansResponse with current_tier and eligible_plans
    """
    pricing_service = PricingService(db)
    tier_service = TierService(db)

    # Get user's current tier
    current_tier_name = await tier_service.get_user_tier_name(current_user.user_id)
    current_tier_config = await tier_service.get_tier_config_by_name(current_tier_name)
    current_sort_order = current_tier_config.sort_order if current_tier_config else 0

    # Get all pricing tiers
    all_tiers = await pricing_service.get_all_pricing_tiers()

    # Filter to upgrades only (higher sort_order, has pricing)
    eligible_plans = [
        tier for tier in all_tiers
        if tier.sort_order > current_sort_order and tier.pricing is not None
    ]

    # Sort by sort_order
    eligible_plans.sort(key=lambda t: t.sort_order)

    return UpgradeEligiblePlansResponse(
        current_tier=current_tier_name,
        current_sort_order=current_sort_order,
        eligible_plans=eligible_plans
    )
```

---

### Task 5: Integration Tests

**File**: `backend/tests/integration/api/test_upgrade_api_f089.py`

```python
"""Integration tests for F089 upgrade API endpoints."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestSubscriptionCheckoutAPI:
    """Integration tests for subscription checkout endpoint (F089)."""

    async def test_checkout_requires_auth(self, client: AsyncClient):
        """Endpoint requires authentication."""
        response = await client.post(
            "/api/v1/billing/subscriptions/checkout",
            json={
                "plan_id": 2,
                "billing_interval": "month",
                "success_url": "http://localhost:3000/success",
                "cancel_url": "http://localhost:3000/cancel"
            }
        )
        assert response.status_code == 401

    async def test_checkout_creates_session(
        self, client: AsyncClient, auth_headers: dict, mock_stripe
    ):
        """POST /billing/subscriptions/checkout creates Stripe session."""
        mock_stripe.checkout.Session.create.return_value = {
            "url": "https://checkout.stripe.com/pay/cs_test",
            "id": "cs_test_session"
        }

        response = await client.post(
            "/api/v1/billing/subscriptions/checkout",
            json={
                "plan_id": 2,
                "billing_interval": "month",
                "success_url": "http://localhost:3000/success",
                "cancel_url": "http://localhost:3000/cancel"
            },
            headers=auth_headers
        )

        assert response.status_code == 201
        data = response.json()
        assert "checkout_url" in data
        assert "session_id" in data


@pytest.mark.asyncio
class TestUpgradeOptionsAPI:
    """Integration tests for upgrade options endpoint (F089)."""

    async def test_upgrade_options_requires_auth(self, client: AsyncClient):
        """Endpoint requires authentication."""
        response = await client.get("/api/v1/pricing/upgrade-options")
        assert response.status_code == 401

    async def test_free_user_gets_upgrade_options(
        self, client: AsyncClient, free_user_headers: dict
    ):
        """Free user sees Pro tier as upgrade option."""
        response = await client.get(
            "/api/v1/pricing/upgrade-options",
            headers=free_user_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert data["current_tier"] == "free"
        assert data["current_sort_order"] == 1
        assert len(data["eligible_plans"]) > 0

        # Verify only higher sort_order plans
        for plan in data["eligible_plans"]:
            assert plan["sort_order"] > data["current_sort_order"]
```

---

## Verification Checklist

Before completing, verify:

- [ ] All tests pass: `pytest backend/tests/unit/schemas/test_billing_schema_f089.py -v`
- [ ] All tests pass: `pytest backend/tests/unit/api/test_billing_checkout_f089.py -v`
- [ ] All tests pass: `pytest backend/tests/unit/api/test_pricing_upgrade_f089.py -v`
- [ ] All tests pass: `pytest backend/tests/integration/api/test_upgrade_api_f089.py -v`
- [ ] No linting errors: `ruff check backend/`
- [ ] No type errors: `mypy backend/`
- [ ] Test coverage >= 85%

---

## Output

Generate implementation report at: `docs/reports/F089-backend-implementation-report.md`

Include:
- Files created/modified
- Tests written and results
- Any deviations from design
- Blockers encountered
