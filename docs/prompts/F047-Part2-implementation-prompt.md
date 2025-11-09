# Implementation Prompt: F047-Part2 - Stripe Integration Services & Business Logic

**Task**: Implement 6 core service classes with complete Stripe integration business logic.

**Design Document**: `docs/design/F047-Part2-Services-Business-Logic.md` (1567 lines - READ COMPLETELY)

**Dependency**: F047-Part1 MUST be complete (database models, Stripe SDK config)

**Complexity**: Large (4-5 days)

---

## TDD Workflow (MANDATORY)

**CRITICAL**: Follow RED-GREEN-REFACTOR for ALL 6 services.

### Implementation Order (Sequential Dependencies)

```
1. CustomerService (no dependencies)
   ↓
2. PaymentMethodService (depends on CustomerService)
   ↓
3. SubscriptionService (depends on CustomerService, PaymentMethodService)
   ↓
4. InvoiceService (independent, can run parallel with UsageTrackingService)
5. UsageTrackingService (depends on SubscriptionService)
   ↓
6. WebhookHandlerService (depends on ALL above)
```

---

## Phase 1: CustomerService (RED-GREEN-REFACTOR)

### Step 1: Write Tests (RED)

**File**: `tests/unit/services/test_customer_service.py`

**17 tests required** (see Design Doc section 3.1):
```python
import pytest
from unittest.mock import Mock, patch
from backend.app.services.customer_service import CustomerService
from backend.app.services.exceptions import CustomerCreationError

class TestCustomerService:
    @pytest.fixture
    def customer_service(self, test_db):
        return CustomerService(test_db)

    @patch('stripe.Customer.create')
    def test_create_stripe_customer_new_user(self, mock_create, customer_service, test_db):
        """Should create Stripe customer for new user."""
        # Arrange
        user = create_test_user(test_db, email="test@example.com")
        mock_create.return_value = Mock(id="cus_123")

        # Act
        customer_id = customer_service.create_stripe_customer(user.user_id)

        # Assert
        assert customer_id == "cus_123"
        mock_create.assert_called_once()
        assert user.stripe_customer_id == "cus_123"

    # ... 16 more tests (see Design Doc)
```

**Run tests**: `pytest tests/unit/services/test_customer_service.py -v`
**Expected**: All 17 tests FAIL (service doesn't exist yet) 🔴

### Step 2: Implement Service (GREEN)

**File**: `backend/app/services/customer_service.py`

```python
import stripe
import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.user import User
from app.services.exceptions import CustomerCreationError
from app.core.config import settings

logger = structlog.get_logger(__name__)

class CustomerService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_stripe_customer(self, user_id: int) -> str:
        """Create Stripe customer for PodForger user.

        Args:
            user_id: PodForger user ID

        Returns:
            Stripe customer ID

        Raises:
            CustomerCreationError: If Stripe API call fails
        """
        # Fetch user
        result = await self.db.execute(select(User).where(User.user_id == user_id))
        user = result.scalar_one()

        # Check if already has customer ID
        if user.stripe_customer_id:
            return user.stripe_customer_id

        # Create Stripe customer
        try:
            customer = stripe.Customer.create(
                email=user.email,
                name=f"{user.first_name} {user.last_name}",
                metadata={"podforger_user_id": str(user_id)}
            )
        except stripe.error.StripeError as e:
            logger.error("stripe_customer_creation_failed", user_id=user_id, error=str(e))
            raise CustomerCreationError(f"Failed to create Stripe customer: {e.user_message}")

        # Update user record
        user.stripe_customer_id = customer.id
        await self.db.commit()

        logger.info("stripe_customer_created", user_id=user_id, customer_id=customer.id)
        return customer.id

    async def get_or_create_customer(self, user_id: int) -> str:
        """Idempotent customer retrieval/creation."""
        # Implementation per Design Doc section 3.1
        ...

    async def update_stripe_customer(self, user_id: int, email: str = None, name: str = None) -> None:
        """Sync user profile changes to Stripe."""
        # Implementation per Design Doc section 3.1
        ...
```

**Run tests**: `pytest tests/unit/services/test_customer_service.py -v`
**Expected**: All 17 tests PASS ✅

### Step 3: Refactor (if needed)

- Extract retry logic to decorator
- Improve error messages
- Add more logging
- **Re-run tests** after each refactor (must stay green)

---

## Phase 2-5: Repeat for Other Services

**Same pattern for each service**:
1. Write tests first (RED) 🔴
2. Implement service (GREEN) ✅
3. Refactor (keep tests green)

**Service order**:
- Phase 2: PaymentMethodService (29 tests) → `test_payment_method_service.py` + `payment_method_service.py`
- Phase 3: SubscriptionService (58 tests) → `test_subscription_service.py` + `subscription_service.py`
- Phase 4: InvoiceService (17 tests) → `test_invoice_service.py` + `invoice_service.py`
- Phase 5: UsageTrackingService (40 tests) → `test_usage_tracking_service.py` + `usage_tracking_service.py`

**For each service**: Follow Design Doc section 3.X for complete method specifications.

---

## Phase 6: WebhookHandlerService (COMPLEX)

### Step 1: Write Tests (RED)

**File**: `tests/unit/services/test_webhook_handler_service.py`

**44 tests required** (see Design Doc section 3.6):
- Signature verification (4 tests)
- Event logging and routing (10 tests)
- Individual event handlers (30 tests - 2 per handler × 15 handlers)

**Example test**:
```python
@patch('stripe.Webhook.construct_event')
def test_verify_webhook_signature_valid(self, mock_construct):
    """Should return True for valid signature."""
    mock_construct.return_value = {"id": "evt_123"}
    payload = b'{"type": "customer.subscription.created"}'
    signature = "valid_sig"

    result = verify_webhook_signature(payload, signature)

    assert result is True
    mock_construct.assert_called_once_with(
        payload, signature, settings.STRIPE_WEBHOOK_SECRET
    )
```

### Step 2: Implement Service (GREEN)

**File**: `backend/app/services/webhook_handler_service.py`

```python
import stripe
import structlog
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.stripe_webhook_event import StripeWebhookEvent
from app.services.exceptions import WebhookSignatureError
from app.services.subscription_service import SubscriptionService
from app.services.invoice_service import InvoiceService
# ... other imports

logger = structlog.get_logger(__name__)

def verify_webhook_signature(payload: bytes, signature: str) -> bool:
    """Verify Stripe webhook signature."""
    try:
        stripe.Webhook.construct_event(
            payload, signature, settings.STRIPE_WEBHOOK_SECRET
        )
        return True
    except stripe.error.SignatureVerificationError as e:
        logger.error("webhook_signature_verification_failed", error=str(e))
        raise WebhookSignatureError("Invalid webhook signature")

async def handle_webhook_event(db: AsyncSession, event: dict) -> None:
    """Route webhook event to appropriate handler."""
    # 1. Log to database
    webhook_event = StripeWebhookEvent(
        stripe_event_id=event["id"],
        event_type=event["type"],
        api_version=event.get("api_version"),
        data=event["data"],
        processed=False
    )
    db.add(webhook_event)
    await db.commit()

    # 2. Route to handler
    try:
        handlers = {
            "customer.subscription.created": handle_customer_subscription_created,
            "customer.subscription.updated": handle_customer_subscription_updated,
            # ... all 16 handlers
        }

        handler = handlers.get(event["type"])
        if handler:
            await handler(db, event)
        else:
            logger.warning("no_handler_for_event_type", event_type=event["type"])

        # Mark processed
        webhook_event.processed = True
        webhook_event.processed_at = datetime.now()
        await db.commit()

    except Exception as e:
        logger.error("webhook_handler_error", event_type=event["type"], error=str(e))
        webhook_event.error_message = str(e)
        webhook_event.retry_count += 1
        await db.commit()
        raise

# Individual handlers
async def handle_customer_subscription_created(db: AsyncSession, event: dict):
    """Handle subscription.created event."""
    subscription_service = SubscriptionService(db)
    await subscription_service.sync_subscription_from_stripe(
        event["data"]["object"]["id"]
    )

# ... 15 more handlers (see Design Doc section 3.6)
```

---

## Phase 7: Error Handling & Utilities

### Exceptions

**File**: `backend/app/services/exceptions.py`

```python
class StripeServiceError(Exception):
    """Base exception for Stripe service errors."""
    pass

class CustomerCreationError(StripeServiceError):
    pass

class PaymentMethodError(StripeServiceError):
    pass

class SubscriptionError(StripeServiceError):
    pass

class QuotaExceededError(StripeServiceError):
    def __init__(self, resource_type: str, limit: int):
        self.resource_type = resource_type
        self.limit = limit
        super().__init__(f"Quota exceeded for {resource_type}. Limit: {limit}")

class WebhookSignatureError(StripeServiceError):
    pass

class InvoiceNotFoundError(StripeServiceError):
    pass
```

### Stripe Error Translation

**File**: `backend/app/services/stripe_utils.py`

```python
import stripe

def translate_stripe_error(error: stripe.error.StripeError) -> str:
    """Translate Stripe API error to user-friendly message."""
    # Implementation per Design Doc section 4.2
    ...
```

**Tests**: `tests/unit/services/test_exceptions.py` (8 tests)

---

## Phase 8: Integration Tests

**File**: `tests/integration/test_stripe_services_integration.py`

**15 integration tests** using real Stripe Test Mode API:

```python
import pytest
import stripe
from backend.app.services.customer_service import CustomerService
from backend.app.services.subscription_service import SubscriptionService

@pytest.mark.integration
class TestStripeIntegration:
    @pytest.fixture(autouse=True)
    def setup_stripe_test_mode(self):
        """Ensure using Stripe test mode."""
        assert stripe.api_key.startswith("sk_test_"), "Must use Stripe test mode"

    async def test_end_to_end_subscription_lifecycle(self, test_db):
        """Test complete subscription flow with real Stripe API."""
        # Create user
        user = create_test_user(test_db)

        # Create customer
        customer_service = CustomerService(test_db)
        customer_id = await customer_service.create_stripe_customer(user.user_id)
        assert customer_id.startswith("cus_")

        # Add payment method (use test card)
        payment_method_service = PaymentMethodService(test_db)
        pm = await payment_method_service.add_payment_method(
            user.user_id,
            "pm_card_visa"  # Stripe test payment method
        )
        assert pm.card_brand == "visa"

        # Create subscription
        subscription_service = SubscriptionService(test_db)
        plan = await get_pro_plan(test_db)
        subscription = await subscription_service.create_subscription(
            user.user_id, plan.plan_id, pm.payment_method_id
        )
        assert subscription.status == "active"
        assert subscription.stripe_subscription_id.startswith("sub_")

        # Upgrade subscription
        business_plan = await get_business_plan(test_db)
        upgraded = await subscription_service.upgrade_subscription(
            subscription.subscription_id, business_plan.plan_id
        )
        assert upgraded.plan_id == business_plan.plan_id

        # Cancel subscription
        canceled = await subscription_service.cancel_subscription(
            subscription.subscription_id, cancel_immediately=True
        )
        assert canceled.status == "canceled"

        # Cleanup: Delete customer in Stripe
        stripe.Customer.delete(customer_id)

    # ... 14 more integration tests
```

**Run**: `pytest tests/integration/ -v -m integration`

---

## Phase 9: Service Registration

**File**: `backend/app/services/__init__.py`

```python
from .customer_service import CustomerService
from .payment_method_service import PaymentMethodService
from .subscription_service import SubscriptionService
from .invoice_service import InvoiceService
from .usage_tracking_service import UsageTrackingService
from .webhook_handler_service import (
    verify_webhook_signature,
    handle_webhook_event
)
from .exceptions import (
    StripeServiceError,
    CustomerCreationError,
    PaymentMethodError,
    SubscriptionError,
    QuotaExceededError,
    WebhookSignatureError,
    InvoiceNotFoundError
)

__all__ = [
    "CustomerService",
    "PaymentMethodService",
    "SubscriptionService",
    "InvoiceService",
    "UsageTrackingService",
    "verify_webhook_signature",
    "handle_webhook_event",
    "StripeServiceError",
    "CustomerCreationError",
    "PaymentMethodError",
    "SubscriptionError",
    "QuotaExceededError",
    "WebhookSignatureError",
    "InvoiceNotFoundError",
]
```

---

## Quality Assurance Checklist

### Testing

```bash
# Unit tests
pytest tests/unit/services/ -v
# Expected: 213+ tests, 100% pass rate

# Integration tests (requires Stripe test API key)
export STRIPE_SECRET_KEY=sk_test_YOUR_KEY
pytest tests/integration/test_stripe_services_integration.py -v -m integration
# Expected: 15+ tests, 100% pass rate

# Coverage
pytest tests/unit/services/ --cov=app.services --cov-report=term-missing --cov-report=html
# Expected: >= 85% coverage
```

### Linting & Type Checking

```bash
# Linting
ruff check backend/app/services/
# Expected: 0 errors

# Type checking
mypy backend/app/services/
# Expected: 0 errors
```

### Manual Verification (using Stripe Dashboard)

1. Create test customer → Verify in Stripe Dashboard
2. Add payment method → Verify attached in Stripe
3. Create subscription → Verify subscription in Stripe
4. Upgrade subscription → Verify new price in Stripe
5. Trigger webhook manually → Verify processed in database

---

## Implementation Report

**File**: `docs/reports/F047-Part2-implementation-report.md`

```markdown
# Implementation Report: F047-Part2 - Stripe Integration Services & Business Logic

**Date**: YYYY-MM-DD
**Status**: COMPLETE

## Deliverables

- [x] CustomerService (3 methods, 17 tests)
- [x] PaymentMethodService (4 methods, 29 tests)
- [x] SubscriptionService (7 methods, 58 tests)
- [x] InvoiceService (3 methods, 17 tests)
- [x] UsageTrackingService (5 methods, 40 tests)
- [x] WebhookHandlerService (18 methods, 44 tests)
- [x] Custom exceptions (7 classes, 8 tests)
- [x] Integration tests (15 tests with Stripe Test Mode)

## Test Results

```
Unit Tests: 213 passed
Integration Tests: 15 passed
Coverage: XX%
```

## Integration Verification

- ✅ Created customer in Stripe: cus_XXXXXX
- ✅ Created subscription in Stripe: sub_XXXXXX
- ✅ Webhook events processed correctly
- ✅ All Stripe API calls successful

## Next Steps

Proceed to Part 3: API Endpoints & Webhooks
```

---

## Critical Reminders

**BEFORE CODING**:
1. Read entire Design Doc (1567 lines)
2. Verify Part 1 is complete (run migration, check models)
3. Set Stripe test API keys in `.env`
4. Install dependencies: `pip install structlog prometheus-client`

**DURING CODING**:
1. ALWAYS tests first (RED)
2. Minimal implementation (GREEN)
3. Refactor if needed (stay GREEN)
4. Commit after each service

**BEFORE MARKING COMPLETE**:
- 213+ unit tests passing
- 15+ integration tests passing
- Coverage >= 85%
- Zero linting/type errors
- Implementation report created

---

## Success Criteria

✅ All 6 services implemented completely
✅ All 213+ unit tests passing
✅ All 15+ integration tests passing (Stripe Test Mode)
✅ Test coverage >= 85%
✅ Error handling comprehensive
✅ Structured logging throughout
✅ Google-style docstrings for all methods
✅ Zero linting errors
✅ Zero type errors
✅ Implementation report complete

---

**Remember**: This is the business logic foundation. Part 3 (APIs) will be thin wrappers calling these services. Make them robust!
