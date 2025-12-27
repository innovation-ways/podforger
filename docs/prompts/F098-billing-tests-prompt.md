# F098 Billing Tests Implementation Prompt

**Agent Type**: quality-engineer
**Priority**: CRITICAL
**Estimated Duration**: 4-6 hours
**Phase**: 1 of 4

---

## Context

You are implementing critical billing/payment tests for PodForger to enable production-ready payment processing. The current billing test suite has gaps that would cause production failures when handling refunds, disputes, and subscription cancellations.

**Reference Document**: `docs/design/DD-F098-Tests-Enhancement.md`

---

## Your Mission

Implement comprehensive tests for all billing/payment functionality that is currently untested or undertested. Focus on production-critical scenarios involving real money handling.

---

## Scope

### Files to Test (Source)

```
app/api/v1/billing.py
app/api/v1/webhooks.py
app/services/billing_service.py
app/services/stripe_service.py
app/services/subscription_service.py
app/services/webhook_service.py
app/tasks/subscription_tasks.py
```

### Existing Test Files (Reference)

```
tests/integration/api/test_billing_api.py
tests/integration/services/test_billing_service.py
tests/integration/services/test_stripe_service.py
tests/integration/services/test_webhook_service_integration.py
tests/unit/services/test_webhook_service.py
tests/unit/services/test_stripe_service.py
tests/unit/services/test_subscription_service.py
```

---

## Required Deliverables

### 1. Refund Webhook Tests

**Create**: `tests/integration/webhooks/test_refund_webhooks.py`

Test scenarios:
- [ ] `test_charge_refunded_full_refund_success` - Full refund updates user credits
- [ ] `test_charge_refunded_partial_refund_success` - Partial refund calculates correctly
- [ ] `test_charge_refunded_idempotency` - Same refund event processed only once
- [ ] `test_charge_refunded_unknown_charge_logged` - Unknown charge ID logged, not error
- [ ] `test_charge_refunded_zero_amount_handled` - Zero amount refund edge case
- [ ] `test_charge_refunded_currency_mismatch_handled` - Non-USD currency handling

### 2. Dispute Webhook Tests

**Create**: `tests/integration/webhooks/test_dispute_webhooks.py`

Test scenarios:
- [ ] `test_dispute_created_logged_and_alerted` - Dispute creates alert/log
- [ ] `test_dispute_created_subscription_flagged` - Subscription marked for review
- [ ] `test_dispute_closed_won_subscription_restored` - Won dispute clears flag
- [ ] `test_dispute_closed_lost_subscription_cancelled` - Lost dispute cancels sub
- [ ] `test_dispute_idempotency` - Same dispute event processed once

### 3. Cancel Subscription API Tests

**Enhance**: `tests/integration/api/test_billing_api.py` or create `tests/integration/api/test_billing_cancel.py`

Test scenarios:
- [ ] `test_cancel_subscription_success` - Active subscription cancelled
- [ ] `test_cancel_subscription_already_cancelled` - Returns appropriate error
- [ ] `test_cancel_subscription_not_found` - 404 for non-existent subscription
- [ ] `test_cancel_subscription_unauthorized` - Cannot cancel another user's sub
- [ ] `test_cancel_subscription_stripe_error_handled` - Stripe API failure handled
- [ ] `test_cancel_subscription_updates_database` - Local DB state updated

### 4. Amount Edge Cases

**Create**: `tests/integration/billing/test_amount_edge_cases.py`

Test scenarios:
- [ ] `test_amount_zero_invoice_handled` - Free trial invoices work
- [ ] `test_amount_negative_rejected` - Negative amounts rejected
- [ ] `test_amount_max_int_handled` - Very large amounts don't overflow
- [ ] `test_amount_decimal_precision` - Cents calculated correctly (no floating point errors)
- [ ] `test_amount_rounding_consistent` - Rounding follows Stripe conventions

### 5. Stripe Error Handling Tests

**Enhance**: `tests/unit/services/test_stripe_service.py`

Test scenarios:
- [ ] `test_stripe_timeout_handled` - Network timeout returns appropriate error
- [ ] `test_stripe_rate_limited_429` - Rate limit (429) handled gracefully
- [ ] `test_stripe_auth_failure_401` - Invalid API key handled
- [ ] `test_stripe_server_error_500` - Stripe outage handled
- [ ] `test_stripe_invalid_request_400` - Bad request logged with details

### 6. Concurrent Operations Tests

**Create**: `tests/integration/billing/test_concurrent_operations.py`

Test scenarios:
- [ ] `test_concurrent_webhook_processing` - Same webhook can be processed simultaneously without corruption
- [ ] `test_concurrent_checkout_sessions` - Multiple checkouts for same user handled
- [ ] `test_idempotency_key_collision` - Duplicate idempotency keys handled

---

## Implementation Guidelines

### 1. Test Structure

```python
"""
Tests for refund webhook handling.

These tests verify that Stripe refund events are processed correctly,
including full refunds, partial refunds, and edge cases.
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock
from app.services.webhook_service import WebhookService


class TestRefundWebhooks:
    """Test suite for charge.refunded webhook events."""

    @pytest.fixture
    def webhook_service(self, db_session):
        """Create webhook service instance with test database."""
        return WebhookService(db_session)

    @pytest.fixture
    def refund_event_payload(self):
        """Sample Stripe refund event payload."""
        return {
            "id": "evt_test_123",
            "type": "charge.refunded",
            "data": {
                "object": {
                    "id": "ch_test_456",
                    "amount_refunded": 1000,  # $10.00 in cents
                    "currency": "usd",
                    # ... more fields
                }
            }
        }

    async def test_charge_refunded_full_refund_success(
        self, webhook_service, refund_event_payload, db_session
    ):
        """Full refund should update user credits and log transaction."""
        # Arrange
        # ... setup user with subscription

        # Act
        result = await webhook_service.handle_webhook(refund_event_payload)

        # Assert
        assert result.success is True
        assert user.credits_refunded == 1000
        # Verify database state
```

### 2. Mocking Stripe

```python
@pytest.fixture
def mock_stripe():
    """Mock Stripe API calls."""
    with patch("app.services.stripe_service.stripe") as mock:
        mock.Subscription.retrieve = AsyncMock(return_value={...})
        mock.Refund.create = AsyncMock(return_value={...})
        yield mock
```

### 3. Database Fixtures

Use existing fixtures from `tests/integration/conftest.py`:
- `db_session` - Async database session
- `test_user` - User with subscription
- `test_subscription` - Active subscription

### 4. Assertions

Every test MUST have meaningful assertions:
```python
# GOOD - Verifies behavior
assert user.subscription_status == "cancelled"
assert webhook_log.processed_at is not None
assert refund_record.amount == expected_amount

# BAD - Only checks no exception
result = await service.process()  # No assertion!
```

---

## Quality Checklist

Before marking complete, verify:

- [ ] All test scenarios from deliverables implemented
- [ ] Each test has at least 2 assertions
- [ ] All tests pass independently (no order dependency)
- [ ] Mocks properly isolate external services
- [ ] Edge cases include boundary values
- [ ] Error scenarios verify error handling, not just "doesn't crash"
- [ ] Tests follow existing project conventions
- [ ] No hardcoded test data that could become stale

---

## Success Criteria

1. All webhook events have handlers and tests
2. `cancel_subscription` API has 100% test coverage
3. Amount calculations tested for precision
4. Stripe error scenarios all handled
5. Full test suite passes: `pytest tests/integration/webhooks tests/integration/billing -v`
6. Coverage for billing modules ≥ 85%

---

## Notes

- Do NOT modify production code unless implementing missing handlers
- If a handler is missing, implement it following existing patterns in `webhook_service.py`
- Use Stripe test mode event structures from Stripe documentation
- All money amounts are in cents (integer), not dollars (float)
