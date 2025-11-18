# F047: Stripe Integration - Backend Design

**Feature**: F047 Stripe Integration
**Document Type**: Backend API & Business Logic Specification
**Target Audience**: Backend Implementation Agent
**Status**: Design Phase
**Created**: 2025-11-18

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [API Endpoints](#api-endpoints)
4. [Stripe Webhook Handlers](#stripe-webhook-handlers)
5. [Business Logic](#business-logic)
6. [Service Layer](#service-layer)
7. [Error Handling](#error-handling)
8. [Security](#security)
9. [Testing](#testing)
10. [Environment Configuration](#environment-configuration)

---

## Overview

The backend implementation provides:
- **15+ REST API endpoints** for subscription management, billing, and invoices
- **8+ Stripe webhook handlers** for subscription lifecycle events
- **Stripe service layer** abstracting Stripe API calls
- **Business logic** for grandfathering, proration, refunds
- **Security** including webhook signature verification, PCI compliance
- **Testing** with 80%+ coverage (unit + integration tests)

### Technology Stack

- **Framework**: FastAPI 0.115+
- **Database**: PostgreSQL 15+ with async SQLAlchemy 2.0
- **Stripe SDK**: `stripe-python` (latest)
- **Testing**: pytest with pytest-asyncio
- **Type Checking**: mypy with strict mode
- **Linting**: ruff

---

## Architecture

### Service Layer Pattern

```
┌─────────────────────────────────────────────────────────────┐
│                    API Routes Layer                          │
│  /api/v1/billing/subscriptions/*                            │
│  /api/v1/billing/minutes/*                                  │
│  /api/v1/billing/invoices/*                                 │
│  /api/v1/webhooks/stripe                                    │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                    Service Layer                             │
│  ┌──────────────────────────────────────────────────┐       │
│  │ StripeService                                    │       │
│  │ - create_customer()                              │       │
│  │ - create_subscription()                          │       │
│  │ - cancel_subscription()                          │       │
│  │ - create_payment_intent()                        │       │
│  │ - verify_webhook_signature()                     │       │
│  └──────────────────────────────────────────────────┘       │
│                                                              │
│  ┌──────────────────────────────────────────────────┐       │
│  │ SubscriptionService                              │       │
│  │ - get_user_subscription()                        │       │
│  │ - upgrade_subscription()                         │       │
│  │ - downgrade_subscription()                       │       │
│  │ - calculate_proration()                          │       │
│  │ - apply_grandfathered_pricing()                  │       │
│  └──────────────────────────────────────────────────┘       │
│                                                              │
│  ┌──────────────────────────────────────────────────┐       │
│  │ BillingService                                   │       │
│  │ - purchase_minutes()                             │       │
│  │ - calculate_refund()                             │       │
│  │ - process_invoice()                              │       │
│  └──────────────────────────────────────────────────┘       │
│                                                              │
│  ┌──────────────────────────────────────────────────┐       │
│  │ WebhookService                                   │       │
│  │ - handle_subscription_created()                  │       │
│  │ - handle_payment_succeeded()                     │       │
│  │ - handle_payment_failed()                        │       │
│  │ - ensure_idempotency()                           │       │
│  └──────────────────────────────────────────────────┘       │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                  Database Layer (SQLAlchemy)                 │
│  Models: Subscription, SubscriptionPlan, Invoice, etc.      │
└─────────────────────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                  External Services                           │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐            │
│  │ Stripe API │  │ Email      │  │ Analytics  │            │
│  │            │  │ Service    │  │ (future)   │            │
│  └────────────┘  └────────────┘  └────────────┘            │
└─────────────────────────────────────────────────────────────┘
```

### File Structure

```
backend/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── billing.py          # Billing API endpoints
│   │       ├── webhooks.py         # Webhook handler endpoint
│   │       └── admin_billing.py    # Admin billing endpoints
│   ├── services/
│   │   ├── stripe_service.py       # Stripe API wrapper
│   │   ├── subscription_service.py # Subscription logic
│   │   ├── billing_service.py      # Billing/invoicing logic
│   │   └── webhook_service.py      # Webhook processing
│   ├── schemas/
│   │   ├── billing.py              # Pydantic schemas for API
│   │   └── webhooks.py             # Webhook payload schemas
│   ├── models/
│   │   ├── subscription.py         # SQLAlchemy models
│   │   ├── invoice.py
│   │   ├── payment_method.py
│   │   └── usage_record.py
│   └── core/
│       └── config.py               # Stripe API keys, webhook secret
└── tests/
    ├── unit/
    │   ├── services/
    │   │   ├── test_stripe_service.py
    │   │   ├── test_subscription_service.py
    │   │   └── test_webhook_service.py
    │   └── api/
    │       └── v1/
    │           └── test_billing.py
    └── integration/
        ├── test_subscription_flow.py
        └── test_webhook_handlers.py
```

---

## API Endpoints

### Endpoint Summary

| Endpoint | Method | Purpose | Auth Required |
|----------|--------|---------|---------------|
| `/api/v1/billing/plans` | GET | List available plans | No |
| `/api/v1/billing/subscriptions/current` | GET | Get user's subscription | Yes |
| `/api/v1/billing/subscriptions/create` | POST | Create Pro subscription | Yes |
| `/api/v1/billing/subscriptions/cancel` | POST | Cancel subscription | Yes |
| `/api/v1/billing/subscriptions/reactivate` | POST | Reactivate canceled sub | Yes |
| `/api/v1/billing/payment-methods` | GET | List payment methods | Yes |
| `/api/v1/billing/payment-methods` | POST | Add payment method | Yes |
| `/api/v1/billing/payment-methods/{pm_id}` | DELETE | Remove payment method | Yes |
| `/api/v1/billing/payment-methods/{pm_id}/default` | POST | Set default payment | Yes |
| `/api/v1/billing/minutes/purchase` | POST | Buy a la carte minutes | Yes |
| `/api/v1/billing/invoices` | GET | List user invoices | Yes |
| `/api/v1/billing/invoices/{invoice_id}` | GET | Get invoice details | Yes |
| `/api/v1/billing/portal-session` | POST | Create Stripe portal URL | Yes |
| `/api/v1/webhooks/stripe` | POST | Stripe webhook handler | No (signature verified) |
| `/api/v1/admin/billing/refund` | POST | Manual refund | Admin only |
| `/api/v1/admin/billing/adjust` | POST | Manual subscription adjust | Admin only |

---

### 1. GET /api/v1/billing/plans

**Purpose**: List all available subscription plans

**Authentication**: None (public endpoint)

**Request**: None

**Response**:
```json
{
  "plans": [
    {
      "plan_id": "uuid",
      "name": "free",
      "display_name": "Free Tier",
      "description": "Get started with 10 minutes per month",
      "price_cents": 0,
      "currency": "USD",
      "monthly_minutes": 10,
      "is_active": true
    },
    {
      "plan_id": "uuid",
      "name": "pro",
      "display_name": "Pro Tier",
      "description": "Power users with 60 minutes per month",
      "price_cents": 2000,
      "currency": "USD",
      "monthly_minutes": 60,
      "is_active": true
    }
  ]
}
```

**Implementation**:
```python
@router.get("/plans", response_model=SubscriptionPlanListResponse)
async def list_plans(
    db: AsyncSession = Depends(get_db)
) -> SubscriptionPlanListResponse:
    """List all active subscription plans."""
    stmt = select(SubscriptionPlan).where(SubscriptionPlan.is_active == True)
    result = await db.execute(stmt)
    plans = result.scalars().all()
    return SubscriptionPlanListResponse(plans=plans)
```

**Error Codes**:
- `500`: Database error

---

### 2. GET /api/v1/billing/subscriptions/current

**Purpose**: Get current user's subscription with plan details

**Authentication**: Required (JWT)

**Request**: None

**Response**:
```json
{
  "subscription_id": "uuid",
  "user_id": "uuid",
  "plan": {
    "plan_id": "uuid",
    "name": "pro",
    "display_name": "Pro Tier",
    "price_cents": 2000,
    "monthly_minutes": 60
  },
  "status": "active",
  "tier": "pro",
  "current_period_start": "2025-01-15T00:00:00Z",
  "current_period_end": "2025-02-15T00:00:00Z",
  "cancel_at_period_end": false,
  "effective_price_cents": 2000,
  "created_at": "2025-01-15T00:00:00Z"
}
```

**Implementation**:
```python
@router.get("/subscriptions/current", response_model=SubscriptionResponse)
async def get_current_subscription(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> SubscriptionResponse:
    """Get authenticated user's current subscription."""
    subscription = await subscription_service.get_user_subscription(
        db=db,
        user_id=current_user.user_id
    )
    if not subscription:
        raise HTTPException(status_code=404, detail="No active subscription found")
    return SubscriptionResponse.from_orm(subscription)
```

**Error Codes**:
- `401`: Unauthorized
- `404`: No subscription found

---

### 3. POST /api/v1/billing/subscriptions/create

**Purpose**: Create new Pro subscription with payment method

**Authentication**: Required (JWT)

**Request**:
```json
{
  "plan_id": "uuid",
  "payment_method_id": "pm_xxxxx"  // Stripe payment method ID
}
```

**Response**:
```json
{
  "subscription_id": "uuid",
  "status": "active",
  "tier": "pro",
  "current_period_start": "2025-01-18T00:00:00Z",
  "current_period_end": "2025-02-18T00:00:00Z",
  "stripe_subscription_id": "sub_xxxxx"
}
```

**Business Logic**:
1. Verify plan exists and is active
2. Check user doesn't already have Pro subscription
3. Create or retrieve Stripe customer
4. Attach payment method to customer
5. Create Stripe subscription with immediate payment
6. Create database subscription record
7. Wait for webhook confirmation (or poll Stripe for status)
8. Return subscription details

**Implementation**:
```python
@router.post("/subscriptions/create", response_model=SubscriptionCreateResponse)
async def create_subscription(
    request: SubscriptionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> SubscriptionCreateResponse:
    """Create new subscription for user."""

    # 1. Validate plan
    plan = await db.get(SubscriptionPlan, request.plan_id)
    if not plan or not plan.is_active:
        raise HTTPException(status_code=400, detail="Invalid or inactive plan")

    # 2. Check existing subscription
    existing = await subscription_service.get_user_subscription(db, current_user.user_id)
    if existing and existing.tier == 'pro':
        raise HTTPException(status_code=400, detail="User already has Pro subscription")

    # 3. Create/retrieve Stripe customer
    stripe_customer = await stripe_service.get_or_create_customer(
        user_id=current_user.user_id,
        email=current_user.email,
        name=f"{current_user.first_name} {current_user.last_name}"
    )

    # 4. Attach payment method
    await stripe_service.attach_payment_method(
        payment_method_id=request.payment_method_id,
        customer_id=stripe_customer.id
    )

    # 5. Create Stripe subscription
    stripe_subscription = await stripe_service.create_subscription(
        customer_id=stripe_customer.id,
        price_id=plan.stripe_price_id,
        payment_method_id=request.payment_method_id
    )

    # 6. Create database record
    subscription = await subscription_service.create_subscription(
        db=db,
        user_id=current_user.user_id,
        plan_id=plan.plan_id,
        stripe_subscription_id=stripe_subscription.id,
        stripe_customer_id=stripe_customer.id,
        status=stripe_subscription.status,
        current_period_start=datetime.fromtimestamp(stripe_subscription.current_period_start),
        current_period_end=datetime.fromtimestamp(stripe_subscription.current_period_end)
    )

    await db.commit()

    return SubscriptionCreateResponse.from_orm(subscription)
```

**Error Codes**:
- `400`: Invalid plan, already has Pro, invalid payment method
- `402`: Payment failed
- `500`: Stripe API error

---

### 4. POST /api/v1/billing/subscriptions/cancel

**Purpose**: Cancel subscription (downgrade to Free at period end)

**Authentication**: Required (JWT)

**Request**:
```json
{
  "reason": "too_expensive"  // Optional
}
```

**Response**:
```json
{
  "subscription_id": "uuid",
  "status": "active",
  "cancel_at_period_end": true,
  "canceled_at": "2025-01-18T12:30:00Z",
  "access_until": "2025-02-15T00:00:00Z"
}
```

**Business Logic**:
1. Verify user has active Pro subscription
2. Cancel Stripe subscription with `cancel_at_period_end=true`
3. Update database: `cancel_at_period_end=true`, `canceled_at=NOW()`
4. User retains Pro access until `current_period_end`
5. Webhook will handle downgrade on period end

**Implementation**:
```python
@router.post("/subscriptions/cancel", response_model=SubscriptionCancelResponse)
async def cancel_subscription(
    request: SubscriptionCancelRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> SubscriptionCancelResponse:
    """Cancel user's subscription (downgrade at period end)."""

    subscription = await subscription_service.get_user_subscription(db, current_user.user_id)
    if not subscription or subscription.tier != 'pro':
        raise HTTPException(status_code=400, detail="No active Pro subscription to cancel")

    # Cancel in Stripe
    await stripe_service.cancel_subscription(
        subscription_id=subscription.stripe_subscription_id,
        at_period_end=True
    )

    # Update database
    subscription.cancel_at_period_end = True
    subscription.canceled_at = datetime.utcnow()
    await db.commit()

    return SubscriptionCancelResponse(
        subscription_id=subscription.subscription_id,
        status=subscription.status,
        cancel_at_period_end=True,
        canceled_at=subscription.canceled_at,
        access_until=subscription.current_period_end
    )
```

**Error Codes**:
- `400`: No active Pro subscription
- `500`: Stripe API error

---

### 5. POST /api/v1/billing/minutes/purchase

**Purpose**: Purchase a la carte minutes

**Authentication**: Required (JWT)

**Request**:
```json
{
  "minutes": 60,
  "payment_method_id": "pm_xxxxx"
}
```

**Response**:
```json
{
  "usage_record_id": "uuid",
  "minutes": 60,
  "amount_cents": 3000,
  "expires_at": "2026-01-18T00:00:00Z",
  "invoice_id": "uuid",
  "stripe_invoice_id": "in_xxxxx"
}
```

**Business Logic**:
1. Validate minimum purchase (10 minutes)
2. Calculate price: `minutes * 50 cents`
3. Create Stripe invoice with line item
4. Charge payment method immediately
5. Create `usage_records` entry with `expires_at = NOW() + 12 months`
6. Create `invoices` entry with `invoice_type = 'a_la_carte'`

**Implementation**:
```python
@router.post("/minutes/purchase", response_model=MinutePurchaseResponse)
async def purchase_minutes(
    request: MinutePurchaseRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> MinutePurchaseResponse:
    """Purchase a la carte minutes."""

    # 1. Validate
    if request.minutes < 10:
        raise HTTPException(status_code=400, detail="Minimum purchase is 10 minutes")

    # 2. Calculate price
    amount_cents = request.minutes * 50  # $0.50 per minute

    # 3. Get Stripe customer
    subscription = await subscription_service.get_user_subscription(db, current_user.user_id)
    if not subscription:
        raise HTTPException(status_code=400, detail="No subscription found")

    # 4. Create and pay invoice
    stripe_invoice = await stripe_service.create_invoice_item_and_pay(
        customer_id=subscription.stripe_customer_id,
        description=f"{request.minutes} minutes",
        amount_cents=amount_cents,
        payment_method_id=request.payment_method_id
    )

    # 5. Create usage record
    expires_at = datetime.utcnow() + timedelta(days=365)  # 12 months
    usage_record = UsageRecord(
        user_id=current_user.user_id,
        record_type='purchase',
        minutes=request.minutes,
        expires_at=expires_at,
        description=f"Purchased {request.minutes} minutes"
    )
    db.add(usage_record)

    # 6. Create invoice record
    invoice = Invoice(
        user_id=current_user.user_id,
        stripe_invoice_id=stripe_invoice.id,
        invoice_type='a_la_carte',
        amount_total_cents=amount_cents,
        amount_subtotal_cents=amount_cents,
        status='paid',
        paid_at=datetime.utcnow()
    )
    db.add(invoice)

    await db.commit()

    return MinutePurchaseResponse(
        usage_record_id=usage_record.usage_record_id,
        minutes=request.minutes,
        amount_cents=amount_cents,
        expires_at=expires_at,
        invoice_id=invoice.invoice_id,
        stripe_invoice_id=stripe_invoice.id
    )
```

**Error Codes**:
- `400`: Invalid minutes amount, no subscription
- `402`: Payment failed
- `500`: Stripe API error

---

### 6. GET /api/v1/billing/invoices

**Purpose**: List user's invoices

**Authentication**: Required (JWT)

**Query Parameters**:
- `limit`: int (default 20, max 100)
- `offset`: int (default 0)
- `status`: str (optional filter: 'paid', 'open', 'void')

**Response**:
```json
{
  "invoices": [
    {
      "invoice_id": "uuid",
      "stripe_invoice_id": "in_xxxxx",
      "invoice_type": "subscription",
      "amount_total_cents": 2000,
      "currency": "USD",
      "status": "paid",
      "created_at": "2025-01-15T00:00:00Z",
      "paid_at": "2025-01-15T00:01:23Z",
      "period_start": "2025-01-15T00:00:00Z",
      "period_end": "2025-02-15T00:00:00Z"
    }
  ],
  "total": 12,
  "limit": 20,
  "offset": 0
}
```

**Implementation**:
```python
@router.get("/invoices", response_model=InvoiceListResponse)
async def list_invoices(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> InvoiceListResponse:
    """List user's invoices."""

    stmt = select(Invoice).where(Invoice.user_id == current_user.user_id)

    if status:
        stmt = stmt.where(Invoice.status == status)

    # Count total
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = await db.scalar(count_stmt)

    # Get paginated results
    stmt = stmt.order_by(Invoice.created_at.desc()).offset(offset).limit(limit)
    result = await db.execute(stmt)
    invoices = result.scalars().all()

    return InvoiceListResponse(
        invoices=[InvoiceResponse.from_orm(inv) for inv in invoices],
        total=total,
        limit=limit,
        offset=offset
    )
```

**Error Codes**:
- `401`: Unauthorized
- `500`: Database error

---

### 7. POST /api/v1/billing/portal-session

**Purpose**: Create Stripe Customer Portal session URL

**Authentication**: Required (JWT)

**Request**:
```json
{
  "return_url": "https://podforger.com/billing"
}
```

**Response**:
```json
{
  "url": "https://billing.stripe.com/session/xxxxx"
}
```

**Business Logic**:
- Create Stripe billing portal session
- User redirected to Stripe-hosted portal
- Can update payment method, view invoices, manage billing address

**Implementation**:
```python
@router.post("/portal-session", response_model=PortalSessionResponse)
async def create_portal_session(
    request: PortalSessionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> PortalSessionResponse:
    """Create Stripe Customer Portal session."""

    subscription = await subscription_service.get_user_subscription(db, current_user.user_id)
    if not subscription:
        raise HTTPException(status_code=400, detail="No subscription found")

    session = await stripe_service.create_portal_session(
        customer_id=subscription.stripe_customer_id,
        return_url=request.return_url
    )

    return PortalSessionResponse(url=session.url)
```

**Error Codes**:
- `400`: No subscription found
- `500`: Stripe API error

---

### 8. POST /api/v1/webhooks/stripe

**Purpose**: Handle Stripe webhook events

**Authentication**: None (signature verification)

**Request**:
- Headers: `Stripe-Signature`
- Body: Raw JSON payload from Stripe

**Response**:
```json
{
  "received": true
}
```

**Business Logic**:
1. Verify webhook signature (prevent spoofing)
2. Check idempotency (prevent duplicate processing)
3. Log event to `stripe_webhook_events` table
4. Route to specific handler based on event type
5. Update database state
6. Return 200 OK to Stripe

**Implementation**:
```python
@router.post("/stripe")
async def stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Handle Stripe webhook events."""

    payload = await request.body()
    sig_header = request.headers.get('Stripe-Signature')

    # 1. Verify signature
    try:
        event = stripe_service.verify_webhook_signature(
            payload=payload,
            signature=sig_header,
            secret=settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")

    # 2. Check idempotency
    existing = await db.execute(
        select(StripeWebhookEvent).where(
            StripeWebhookEvent.stripe_event_id == event.id
        )
    )
    if existing.scalar_one_or_none():
        return {"received": True}  # Already processed

    # 3. Log event
    webhook_event = StripeWebhookEvent(
        stripe_event_id=event.id,
        event_type=event.type,
        api_version=event.api_version,
        payload=event.to_dict()
    )
    db.add(webhook_event)
    await db.commit()

    # 4. Route to handler
    try:
        await webhook_service.handle_event(db=db, event=event)
        webhook_event.processed = True
        webhook_event.processed_at = datetime.utcnow()
    except Exception as e:
        webhook_event.processing_error = str(e)
        raise
    finally:
        await db.commit()

    return {"received": True}
```

**Error Codes**:
- `400`: Invalid payload or signature
- `500`: Processing error (Stripe will retry)

---

## Stripe Webhook Handlers

### Event Routing

```python
async def handle_event(db: AsyncSession, event: stripe.Event):
    """Route webhook event to specific handler."""

    handlers = {
        'customer.subscription.created': handle_subscription_created,
        'customer.subscription.updated': handle_subscription_updated,
        'customer.subscription.deleted': handle_subscription_deleted,
        'invoice.payment_succeeded': handle_payment_succeeded,
        'invoice.payment_failed': handle_payment_failed,
        'customer.subscription.trial_will_end': handle_trial_ending,
        'payment_method.attached': handle_payment_method_attached,
        'payment_method.detached': handle_payment_method_detached,
    }

    handler = handlers.get(event.type)
    if handler:
        await handler(db, event)
    else:
        logger.info(f"Unhandled event type: {event.type}")
```

---

### 1. customer.subscription.created

**Purpose**: New subscription created

**Handler Logic**:
```python
async def handle_subscription_created(db: AsyncSession, event: stripe.Event):
    """Handle new subscription creation."""

    stripe_subscription = event.data.object

    # Find or create subscription record
    stmt = select(Subscription).where(
        Subscription.stripe_subscription_id == stripe_subscription.id
    )
    result = await db.execute(stmt)
    subscription = result.scalar_one_or_none()

    if not subscription:
        # Created by webhook (unusual, but possible)
        # Find user by Stripe customer ID
        user = await find_user_by_stripe_customer(db, stripe_subscription.customer)
        if not user:
            logger.error(f"User not found for customer {stripe_subscription.customer}")
            return

        subscription = Subscription(
            user_id=user.user_id,
            stripe_subscription_id=stripe_subscription.id,
            stripe_customer_id=stripe_subscription.customer,
            status=stripe_subscription.status,
            current_period_start=datetime.fromtimestamp(stripe_subscription.current_period_start),
            current_period_end=datetime.fromtimestamp(stripe_subscription.current_period_end)
        )
        db.add(subscription)
    else:
        # Update existing record
        subscription.status = stripe_subscription.status
        subscription.current_period_start = datetime.fromtimestamp(stripe_subscription.current_period_start)
        subscription.current_period_end = datetime.fromtimestamp(stripe_subscription.current_period_end)

    await db.commit()
```

---

### 2. customer.subscription.updated

**Purpose**: Subscription changed (upgrade/downgrade, period renewal)

**Handler Logic**:
```python
async def handle_subscription_updated(db: AsyncSession, event: stripe.Event):
    """Handle subscription updates."""

    stripe_subscription = event.data.object

    stmt = select(Subscription).where(
        Subscription.stripe_subscription_id == stripe_subscription.id
    )
    result = await db.execute(stmt)
    subscription = result.scalar_one_or_none()

    if not subscription:
        logger.error(f"Subscription not found: {stripe_subscription.id}")
        return

    # Update status
    subscription.status = stripe_subscription.status
    subscription.current_period_start = datetime.fromtimestamp(stripe_subscription.current_period_start)
    subscription.current_period_end = datetime.fromtimestamp(stripe_subscription.current_period_end)
    subscription.cancel_at_period_end = stripe_subscription.cancel_at_period_end

    # Update tier if changed
    if stripe_subscription.status == 'active':
        # Determine tier from price ID
        price_id = stripe_subscription.items.data[0].price.id
        plan = await get_plan_by_stripe_price_id(db, price_id)
        if plan:
            subscription.tier = plan.name
            subscription.plan_id = plan.plan_id

    await db.commit()
```

---

### 3. customer.subscription.deleted

**Purpose**: Subscription canceled (downgrade to Free)

**Handler Logic**:
```python
async def handle_subscription_deleted(db: AsyncSession, event: stripe.Event):
    """Handle subscription cancellation (downgrade to Free)."""

    stripe_subscription = event.data.object

    stmt = select(Subscription).where(
        Subscription.stripe_subscription_id == stripe_subscription.id
    )
    result = await db.execute(stmt)
    subscription = result.scalar_one_or_none()

    if not subscription:
        logger.error(f"Subscription not found: {stripe_subscription.id}")
        return

    # Downgrade to Free
    free_plan = await get_plan_by_name(db, 'free')
    subscription.plan_id = free_plan.plan_id
    subscription.status = 'canceled'
    subscription.tier = 'free'
    subscription.canceled_at = datetime.utcnow()

    # Reset period for Free tier (monthly quota resets immediately)
    subscription.current_period_start = datetime.utcnow()
    subscription.current_period_end = datetime.utcnow() + timedelta(days=30)

    await db.commit()

    # Send email notification
    await send_downgrade_email(subscription.user_id)
```

---

### 4. invoice.payment_succeeded

**Purpose**: Payment successful, create invoice record

**Handler Logic**:
```python
async def handle_payment_succeeded(db: AsyncSession, event: stripe.Event):
    """Handle successful payment."""

    stripe_invoice = event.data.object

    # Check if invoice already exists
    existing = await db.execute(
        select(Invoice).where(Invoice.stripe_invoice_id == stripe_invoice.id)
    )
    if existing.scalar_one_or_none():
        return  # Already processed

    # Find subscription
    subscription = await find_subscription_by_stripe_id(db, stripe_invoice.subscription)
    if not subscription:
        logger.error(f"Subscription not found for invoice {stripe_invoice.id}")
        return

    # Create invoice record
    invoice = Invoice(
        user_id=subscription.user_id,
        subscription_id=subscription.subscription_id,
        stripe_invoice_id=stripe_invoice.id,
        invoice_type='subscription',
        amount_total_cents=stripe_invoice.amount_paid,
        amount_subtotal_cents=stripe_invoice.subtotal,
        amount_tax_cents=stripe_invoice.tax or 0,
        currency=stripe_invoice.currency.upper(),
        status='paid',
        period_start=datetime.fromtimestamp(stripe_invoice.period_start),
        period_end=datetime.fromtimestamp(stripe_invoice.period_end),
        paid_at=datetime.fromtimestamp(stripe_invoice.status_transitions.paid_at)
    )
    db.add(invoice)

    # Grant monthly quota if Pro subscription
    if subscription.tier == 'pro':
        plan = await db.get(SubscriptionPlan, subscription.plan_id)
        usage_record = UsageRecord(
            user_id=subscription.user_id,
            record_type='monthly_quota',
            minutes=plan.monthly_minutes,
            description=f"Pro tier monthly quota ({plan.monthly_minutes} minutes)"
        )
        db.add(usage_record)

    await db.commit()

    # Send payment confirmation email
    await send_payment_confirmation_email(subscription.user_id, invoice.invoice_id)
```

---

### 5. invoice.payment_failed

**Purpose**: Payment failed, start grace period

**Handler Logic**:
```python
async def handle_payment_failed(db: AsyncSession, event: stripe.Event):
    """Handle failed payment (start 3-day grace period)."""

    stripe_invoice = event.data.object

    subscription = await find_subscription_by_stripe_id(db, stripe_invoice.subscription)
    if not subscription:
        logger.error(f"Subscription not found for invoice {stripe_invoice.id}")
        return

    # Update subscription status to past_due
    subscription.status = 'past_due'
    await db.commit()

    # Send payment failed email (Stripe will auto-retry)
    await send_payment_failed_email(
        user_id=subscription.user_id,
        retry_date=datetime.utcnow() + timedelta(days=1),
        grace_period_end=datetime.utcnow() + timedelta(days=3)
    )
```

---

## Business Logic

### Grandfathered Pricing

**Scenario**: Price changes from $20 to $25, existing users keep $20

**Implementation**:
```python
async def apply_grandfathered_pricing(db: AsyncSession, subscription: Subscription) -> int:
    """Calculate effective price (locked or current)."""

    if subscription.locked_price_cents:
        # User has grandfathered price
        return subscription.locked_price_cents
    else:
        # Use current plan price
        plan = await db.get(SubscriptionPlan, subscription.plan_id)
        return plan.price_cents
```

**Workflow When Price Changes**:
1. Admin creates new `subscription_plans` row with updated price
2. New signups use new plan
3. Existing subscriptions keep old `plan_id` (references old plan row)
4. OR: Set `locked_price_cents` on existing subscriptions, update `plan_id` to new plan

---

### Proration Calculation

**Scenario**: User upgrades from Free to Pro mid-cycle

**Implementation**:
```python
async def calculate_proration(
    current_period_end: datetime,
    new_plan_price_cents: int
) -> int:
    """Calculate prorated amount for upgrade."""

    now = datetime.utcnow()
    total_seconds = (current_period_end - (current_period_end - timedelta(days=30))).total_seconds()
    remaining_seconds = (current_period_end - now).total_seconds()

    proration_factor = remaining_seconds / total_seconds
    prorated_amount = int(new_plan_price_cents * proration_factor)

    return prorated_amount
```

**Stripe Handles Automatically**:
- Stripe automatically calculates proration when subscription changes
- We just need to ensure correct `proration_behavior` in API call:
  ```python
  stripe.Subscription.modify(
      subscription_id,
      items=[{'price': new_price_id}],
      proration_behavior='always_invoice'  # Charge immediately
  )
  ```

---

### Refund Calculation (Minute-Based)

**Scenario**: User used 20/60 Pro minutes, requests refund

**Implementation**:
```python
async def calculate_refund_amount(
    db: AsyncSession,
    user_id: UUID,
    subscription: Subscription
) -> int:
    """Calculate refund based on unused minutes (not days)."""

    # 1. Get plan quota
    plan = await db.get(SubscriptionPlan, subscription.plan_id)
    total_minutes = plan.monthly_minutes

    # 2. Calculate minutes used this period
    stmt = select(func.sum(UsageRecord.minutes)).where(
        UsageRecord.user_id == user_id,
        UsageRecord.record_type == 'consumption',
        UsageRecord.created_at >= subscription.current_period_start,
        UsageRecord.created_at <= subscription.current_period_end
    )
    minutes_used = await db.scalar(stmt) or 0
    minutes_used = abs(minutes_used)  # Consumption is negative

    # 3. Calculate remaining minutes
    minutes_remaining = max(0, total_minutes - minutes_used)

    # 4. Calculate refund
    price_per_minute = plan.price_cents / total_minutes
    refund_amount = int(price_per_minute * minutes_remaining)

    return refund_amount
```

**Admin Endpoint**:
```python
@router.post("/admin/billing/refund")
async def process_refund(
    request: RefundRequest,
    current_admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Process manual refund based on unused minutes."""

    subscription = await subscription_service.get_user_subscription(db, request.user_id)
    refund_amount = await calculate_refund_amount(db, request.user_id, subscription)

    # Process refund in Stripe
    refund = await stripe_service.create_refund(
        charge_id=request.charge_id,
        amount_cents=refund_amount,
        reason='requested_by_customer'
    )

    return RefundResponse(
        refund_id=refund.id,
        amount_cents=refund_amount,
        status=refund.status
    )
```

---

## Service Layer

### StripeService

**Purpose**: Wrapper around Stripe SDK

**Methods**:
```python
class StripeService:
    def __init__(self, api_key: str):
        stripe.api_key = api_key

    async def get_or_create_customer(
        self,
        user_id: UUID,
        email: str,
        name: str
    ) -> stripe.Customer:
        """Get existing or create new Stripe customer."""

        # Check if customer exists in database
        stmt = select(Subscription).where(Subscription.user_id == user_id)
        result = await db.execute(stmt)
        subscription = result.scalar_one_or_none()

        if subscription and subscription.stripe_customer_id:
            return stripe.Customer.retrieve(subscription.stripe_customer_id)

        # Create new customer
        customer = stripe.Customer.create(
            email=email,
            name=name,
            metadata={'user_id': str(user_id)}
        )
        return customer

    async def create_subscription(
        self,
        customer_id: str,
        price_id: str,
        payment_method_id: str
    ) -> stripe.Subscription:
        """Create Stripe subscription."""

        return stripe.Subscription.create(
            customer=customer_id,
            items=[{'price': price_id}],
            default_payment_method=payment_method_id,
            expand=['latest_invoice.payment_intent']
        )

    async def cancel_subscription(
        self,
        subscription_id: str,
        at_period_end: bool = True
    ) -> stripe.Subscription:
        """Cancel Stripe subscription."""

        if at_period_end:
            return stripe.Subscription.modify(
                subscription_id,
                cancel_at_period_end=True
            )
        else:
            return stripe.Subscription.delete(subscription_id)

    def verify_webhook_signature(
        self,
        payload: bytes,
        signature: str,
        secret: str
    ) -> stripe.Event:
        """Verify webhook signature and construct event."""

        return stripe.Webhook.construct_event(
            payload, signature, secret
        )

    async def create_portal_session(
        self,
        customer_id: str,
        return_url: str
    ) -> stripe.billing_portal.Session:
        """Create Customer Portal session."""

        return stripe.billing_portal.Session.create(
            customer=customer_id,
            return_url=return_url
        )
```

---

## Error Handling

### Error Response Format

```json
{
  "detail": "Payment method declined",
  "error_code": "card_declined",
  "stripe_error": {
    "type": "card_error",
    "code": "card_declined",
    "decline_code": "generic_decline"
  }
}
```

### Error Categories

**1. Client Errors (4xx)**:
- `400`: Invalid request (bad plan ID, missing payment method)
- `401`: Unauthorized (missing or invalid JWT)
- `402`: Payment required (payment failed)
- `404`: Resource not found (subscription, invoice)
- `409`: Conflict (already has Pro subscription)

**2. Server Errors (5xx)**:
- `500`: Internal server error (database error, unexpected exception)
- `502`: Stripe API error (Stripe down, network issue)
- `503`: Service unavailable (maintenance mode)

### Retry Logic

**Webhook Processing**:
- Stripe automatically retries failed webhooks (3 days)
- Store `processing_error` in `stripe_webhook_events` table
- Manual retry endpoint for admin:
  ```python
  @router.post("/admin/webhooks/retry/{event_id}")
  async def retry_webhook(event_id: UUID):
      webhook_event = await db.get(StripeWebhookEvent, event_id)
      event = stripe.Event.construct_from(webhook_event.payload, stripe.api_key)
      await webhook_service.handle_event(db, event)
  ```

---

## Security

### 1. Webhook Signature Verification

**CRITICAL**: Always verify signatures to prevent spoofed webhooks

```python
try:
    event = stripe.Webhook.construct_event(
        payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
    )
except stripe.SignatureVerificationError:
    raise HTTPException(status_code=400, detail="Invalid signature")
```

### 2. PCI Compliance

**NEVER store**:
- Full credit card numbers
- CVV codes
- Raw card data

**OK to store** (Stripe provides):
- `card_brand` (Visa, MC)
- `card_last4` (4242)
- `card_exp_month` / `card_exp_year`

### 3. API Key Management

**Environment Variables**:
```bash
STRIPE_SECRET_KEY=sk_live_xxxxx  # Production
STRIPE_PUBLISHABLE_KEY=pk_live_xxxxx
STRIPE_WEBHOOK_SECRET=whsec_xxxxx

# Test mode (different keys)
STRIPE_SECRET_KEY=sk_test_xxxxx
STRIPE_PUBLISHABLE_KEY=pk_test_xxxxx
STRIPE_WEBHOOK_SECRET=whsec_test_xxxxx
```

**Never commit keys to git**

### 4. Idempotency

**Prevent duplicate processing**:
- Check `stripe_event_id` before processing webhook
- Use database unique constraint on `stripe_event_id`

---

## Testing

### Unit Tests (80% of tests)

**test_stripe_service.py**:
```python
@pytest.fixture
def mock_stripe_customer(mocker):
    return mocker.patch('stripe.Customer.create', return_value={
        'id': 'cus_test123',
        'email': 'test@example.com'
    })

async def test_create_subscription(mock_stripe_customer):
    service = StripeService(api_key='sk_test_xxx')
    customer = await service.get_or_create_customer(
        user_id=uuid4(),
        email='test@example.com',
        name='Test User'
    )
    assert customer['id'] == 'cus_test123'
```

### Integration Tests (15% of tests)

**test_subscription_flow.py**:
```python
async def test_subscription_creation_flow():
    """Test full subscription creation with Stripe test mode."""

    # Use real Stripe test API key
    stripe.api_key = 'sk_test_xxxxx'

    # Create test customer
    customer = stripe.Customer.create(email='test@example.com')

    # Create test payment method
    pm = stripe.PaymentMethod.create(
        type='card',
        card={'token': 'tok_visa'}  # Test card token
    )
    stripe.PaymentMethod.attach(pm.id, customer=customer.id)

    # Create subscription via API
    response = client.post('/api/v1/billing/subscriptions/create', json={
        'plan_id': str(pro_plan.plan_id),
        'payment_method_id': pm.id
    }, headers={'Authorization': f'Bearer {jwt_token}'})

    assert response.status_code == 200
    assert response.json()['tier'] == 'pro'
```

### Stripe CLI Testing (5%)

```bash
# Terminal 1: Forward webhooks to local backend
stripe listen --forward-to localhost:8000/api/v1/webhooks/stripe

# Terminal 2: Trigger test events
stripe trigger customer.subscription.created
stripe trigger invoice.payment_succeeded
stripe trigger invoice.payment_failed

# Verify in database
psql -c "SELECT * FROM stripe_webhook_events ORDER BY received_at DESC LIMIT 5;"
```

### Test Coverage Requirements

- **Overall**: 80%+ coverage
- **Services**: 90%+ coverage (critical business logic)
- **API endpoints**: 85%+ coverage
- **Webhook handlers**: 95%+ coverage (complex state management)

---

## Environment Configuration

### Required Environment Variables

```bash
# Stripe API Keys
STRIPE_SECRET_KEY=sk_live_xxxxx
STRIPE_PUBLISHABLE_KEY=pk_live_xxxxx
STRIPE_WEBHOOK_SECRET=whsec_xxxxx

# Stripe Price IDs (from Stripe dashboard)
STRIPE_PRO_PRICE_ID=price_xxxxx

# Feature Flags
STRIPE_INTEGRATION_ENABLED=true
```

### Stripe Dashboard Setup

**Before Production**:
1. Create Stripe account
2. Create products:
   - "PodForger Pro" (monthly subscription)
   - "A La Carte Minutes" (one-time payment)
3. Create prices:
   - Pro: $20/month recurring
   - Minutes: $0.50 each
4. Configure webhook endpoint:
   - URL: `https://api.podforger.com/api/v1/webhooks/stripe`
   - Events: Select all `customer.subscription.*` and `invoice.*` events
5. Copy webhook secret to `STRIPE_WEBHOOK_SECRET`

---

## Backend Agent Checklist

**Tasks for Backend Agent**:
- [ ] Implement StripeService with all Stripe SDK methods
- [ ] Implement SubscriptionService with business logic
- [ ] Implement BillingService for invoices and refunds
- [ ] Implement WebhookService with 8+ event handlers
- [ ] Create 15+ API endpoints in `api/v1/billing.py`
- [ ] Create webhook endpoint in `api/v1/webhooks.py`
- [ ] Implement grandfathered pricing logic
- [ ] Implement proration calculation
- [ ] Implement minute-based refund calculation
- [ ] Write unit tests (80%+ coverage target)
- [ ] Write integration tests with Stripe test mode
- [ ] Test webhook handlers with Stripe CLI
- [ ] Add error handling for all Stripe API calls
- [ ] Implement webhook signature verification
- [ ] Implement idempotency checks
- [ ] Document all endpoints with OpenAPI docstrings

---

**Document Version**: 1.0
**Last Updated**: 2025-11-18
**Target Agent**: Backend Implementation Agent
**Next Document**: DD-F047-Frontend.md (Frontend Agent will use this)
