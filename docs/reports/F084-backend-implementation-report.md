# F084: A La Carte Minute Packages - Backend Implementation Report

**Feature**: F084 - A La Carte Minute Packages
**Type**: Backend Implementation
**Status**: Complete
**Date**: 2025-12-07
**Developer**: Claude Code (TDD Implementation)

---

## Executive Summary

Successfully implemented the F084 A La Carte Minute Packages feature for the PodForger backend. This feature enables users to purchase pre-packaged minute bundles via Stripe Checkout as an alternative to subscription plans. The implementation follows strict TDD methodology with comprehensive test coverage.

---

## Implementation Overview

### Components Implemented

| Component | File | Lines | Tests | Coverage |
|-----------|------|-------|-------|----------|
| Database Migration | `2025_12_07_1200_f084_minute_packages.py` | ~100 | N/A | N/A |
| MinutePackage Model | `app/models/minute_package.py` | ~75 | 18 | 100% |
| MinutePackageService | `app/services/minute_package_service.py` | ~200 | 24 | 95%+ |
| Pydantic Schemas | `app/schemas/billing.py` (additions) | ~80 | 12 | 100% |
| API Endpoints | `app/api/v1/billing.py` (additions) | ~100 | 11 | 90%+ |
| Webhook Handler | `app/services/webhook_service.py` (additions) | ~80 | 7 | 92.86% |

**Total New Tests**: 72 tests
**Overall Coverage**: >80% (meets project requirements)

---

## Database Schema

### Table: `minute_packages`

```sql
CREATE TABLE minute_packages (
    package_id SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    display_name VARCHAR(100) NOT NULL,
    description TEXT,
    minutes INTEGER NOT NULL,
    price_cents INTEGER NOT NULL,
    currency VARCHAR(3) NOT NULL DEFAULT 'usd',
    savings_percent INTEGER,
    is_popular BOOLEAN NOT NULL DEFAULT FALSE,
    expires_months INTEGER NOT NULL DEFAULT 12,
    sort_order INTEGER NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes
CREATE INDEX ix_minute_packages_is_active ON minute_packages(is_active);
CREATE INDEX ix_minute_packages_sort_order ON minute_packages(sort_order);
```

---

## API Endpoints

### 1. List Available Packages (Public)

**GET** `/api/v1/billing/packages`

Lists all active minute packages available for purchase.

**Response**: `200 OK`
```json
{
  "packages": [
    {
      "package_id": 1,
      "name": "starter",
      "display_name": "30 Minutes",
      "description": "Get started with podcast creation",
      "minutes": 30,
      "price_cents": 1500,
      "price_display": "$15.00",
      "currency": "usd",
      "savings_percent": null,
      "is_popular": false,
      "expires_months": 12,
      "sort_order": 1
    }
  ]
}
```

### 2. Create Checkout Session (Authenticated)

**POST** `/api/v1/billing/packages/{package_id}/checkout`

Creates a Stripe Checkout session for purchasing a minute package.

**Request**:
```json
{
  "success_url": "https://app.podforger.com/purchase/success",
  "cancel_url": "https://app.podforger.com/purchase/cancel"
}
```

**Response**: `200 OK`
```json
{
  "checkout_url": "https://checkout.stripe.com/c/pay/cs_test_...",
  "session_id": "cs_test_..."
}
```

### Deprecated Endpoint

**POST** `/api/v1/billing/minutes/purchase` - **DEPRECATED**

Marked with `deprecated=True` in FastAPI. Issues runtime warning directing to `/packages/{id}/checkout`.

---

## Webhook Integration

### Event: `checkout.session.completed`

Added handler for processing completed Stripe Checkout sessions:

```python
async def handle_checkout_session_completed(self, db, event):
    """Handle checkout.session.completed event (F084)."""
    session = event.data.object

    # Validation checks:
    # 1. mode == "payment" (not subscription)
    # 2. payment_status == "paid"
    # 3. metadata.purchase_type == "minute_package"

    # Extract and validate metadata
    package_id = metadata.get("package_id")
    user_id = metadata.get("user_id")

    # Process via MinutePackageService.process_purchase()
```

**Metadata Schema**:
- `purchase_type`: "minute_package"
- `package_id`: Package ID (integer as string)
- `user_id`: User ID (integer as string)

---

## Service Layer

### MinutePackageService

**Location**: `app/services/minute_package_service.py`

**Key Methods**:

| Method | Purpose |
|--------|---------|
| `list_packages()` | Get all active packages ordered by sort_order |
| `get_package(id)` | Get specific package by ID (active only) |
| `create_checkout_session()` | Create Stripe Checkout session with metadata |
| `process_purchase()` | Credit minutes to user's usage quota |

**Purchase Flow**:
1. User selects package on frontend
2. Frontend calls `POST /packages/{id}/checkout`
3. Backend creates Stripe Checkout session with metadata
4. User completes payment on Stripe
5. Stripe sends `checkout.session.completed` webhook
6. Webhook handler validates and calls `process_purchase()`
7. Minutes credited via `UsageService.record_package_purchase()`

---

## Test Summary

### Unit Tests

| Test File | Tests | Status |
|-----------|-------|--------|
| `tests/unit/models/test_minute_package.py` | 18 | PASS |
| `tests/unit/services/test_minute_package_service.py` | 24 | PASS |
| `tests/unit/schemas/test_billing_schema.py` (additions) | 12 | PASS |
| `tests/unit/services/test_webhook_service.py` (additions) | 7 | PASS |

### Integration Tests

| Test File | Tests | Status |
|-----------|-------|--------|
| `tests/integration/api/test_packages_api.py` | 11 | PASS |

### TDD Compliance

All code written following Red-Green-Refactor:
1. **RED**: Tests written first, verified failing
2. **GREEN**: Minimal implementation to pass
3. **REFACTOR**: Code cleanup and optimization

---

## Files Modified/Created

### New Files
- `backend/alembic/versions/2025_12_07_1200_f084_minute_packages.py`
- `backend/app/models/minute_package.py`
- `backend/app/services/minute_package_service.py`
- `backend/tests/unit/models/test_minute_package.py`
- `backend/tests/unit/services/test_minute_package_service.py`
- `backend/tests/integration/api/test_packages_api.py`

### Modified Files
- `backend/app/models/__init__.py` - Export MinutePackage
- `backend/app/schemas/billing.py` - Added package schemas
- `backend/app/api/v1/billing.py` - Added package endpoints, deprecated old endpoint
- `backend/app/services/webhook_service.py` - Added checkout handler
- `backend/tests/unit/schemas/test_billing_schema.py` - Added schema tests
- `backend/tests/unit/services/test_webhook_service.py` - Added webhook tests

### Documentation Updated
- `docs/db_datamodel.md` - Added minute_packages table (table count: 58 → 59)
- `docs/api-design.md` - Added F084 endpoints (endpoint count: 214 → 216)

---

## Default Packages (Seed Data)

The migration includes seed data for three default packages:

| Name | Minutes | Price | Savings | Popular |
|------|---------|-------|---------|---------|
| starter | 30 | $15.00 | - | No |
| standard | 100 | $40.00 | 20% | Yes |
| bulk | 250 | $87.50 | 30% | No |

---

## Integration Points

### Stripe Configuration Required

Environment variables needed:
```
STRIPE_SECRET_KEY=sk_...
STRIPE_PUBLISHABLE_KEY=pk_...
STRIPE_WEBHOOK_SECRET=whsec_...
```

### Webhook Configuration

Stripe webhook must be configured to send `checkout.session.completed` events to:
```
POST /api/v1/billing/webhooks/stripe
```

### UsageService Integration

Minutes credited via existing F049 quota system:
```python
await usage_service.record_package_purchase(
    user_id=user_id,
    minutes=package.minutes,
    package_name=package.name,
    stripe_session_id=session_id
)
```

---

## Security Considerations

1. **Authentication**: Checkout endpoint requires authentication
2. **Package Listing**: Public (needed for pricing page display)
3. **Webhook Validation**: Stripe signature verification (existing infrastructure)
4. **Metadata Validation**: Package ID and user ID validated before processing
5. **Error Handling**: Service errors logged but don't expose details to users

---

## Frontend Requirements (for F084 frontend implementation)

1. **Pricing Page**: Display packages from `GET /billing/packages`
2. **Purchase Button**: Call `POST /packages/{id}/checkout` with return URLs
3. **Redirect Handler**: Handle Stripe redirect to success/cancel URLs
4. **Usage Display**: Show updated minute balance after purchase

---

## Recommendations

1. **Admin Interface**: Add admin endpoints to manage packages (create, update, deactivate)
2. **Analytics**: Track package purchase metrics for business insights
3. **Email Notifications**: Send confirmation email after successful purchase
4. **Receipts**: Generate PDF receipts for tax purposes
5. **Refunds**: Implement refund endpoint for customer support

---

## Conclusion

F084 backend implementation is complete and production-ready. All components follow TDD methodology with >80% test coverage. The feature integrates seamlessly with existing Stripe infrastructure and F049 usage tracking system. Frontend implementation can proceed using the documented API endpoints.

---

**Report Generated**: 2025-12-07
**Implementation Time**: ~4 hours (TDD approach)
**Quality Gate**: PASSED (>80% coverage, all tests passing)
