# F047: Stripe Integration - Agent Prompts

**Feature**: F047 Stripe Integration
**Document Type**: Agent Execution Prompts
**Purpose**: Self-contained prompts for specialized agents
**Created**: 2025-11-18

---

## Overview

This document contains 3 focused prompts for implementing F047 (Stripe Integration):

1. **Database Agent Prompt** - Create 6 tables, migrations, relationships
2. **Backend Agent Prompt** - Implement API endpoints, Stripe webhooks, business logic
3. **Frontend Agent Prompt** - Build billing UI, Stripe Elements integration, user flows

**Execution Order**: Database → Backend → Frontend (strict sequential)

**Workflow**: Workflow A (Full Pipeline - 9 phases)

---

# Agent 1: Database Agent Prompt

## Task Summary

Implement F047 database schema: Create 6 new tables for Stripe integration with Alembic migration, seed data, and comprehensive testing.

## Required Reading

**Primary Document**: `docs/design/DD-F047-Database.md` (1,245 lines)
- Complete table specifications with all columns, constraints, indexes
- Alembic migration structure
- Sample queries for validation
- Rollback procedures

**Reference Documents**:
- `docs/db_datamodel.md` - Existing schema (UPDATE THIS after migration)
- `docs/AI_DEVELOPMENT_GUIDELINE.md` - TDD workflow, quality gates

## Objectives

1. Create Alembic migration with 6 tables:
   - `subscription_plans` (pricing configuration)
   - `subscriptions` (user subscription records)
   - `payment_methods` (payment method metadata)
   - `invoices` (invoice metadata)
   - `usage_records` (a la carte purchases and consumption)
   - `stripe_webhook_events` (webhook event log)

2. Add all CHECK constraints, foreign keys, indexes as specified
3. Seed `subscription_plans` with Free and Pro tiers
4. Test migration: upgrade, rollback, re-upgrade
5. Update `docs/db_datamodel.md` with 6 new tables (in SAME commit)
6. Update table count in header: 18 → 24

## Success Criteria

- [ ] Migration file created in `backend/alembic/versions/`
- [ ] `alembic upgrade head` succeeds without errors
- [ ] All 6 tables created with correct columns, types, constraints
- [ ] All indexes created (unique, standard, partial)
- [ ] Foreign keys enforce referential integrity
- [ ] Seed data inserted: Free tier (0, 10 min), Pro tier ($20, 60 min)
- [ ] `alembic downgrade -1` rolls back cleanly
- [ ] Sample queries from DD-F047-Database.md execute successfully
- [ ] `docs/db_datamodel.md` updated with 6 new table descriptions
- [ ] Table count in header updated: "PodForger Database Schema (24 Tables)"

## TDD Workflow

**Red-Green-Refactor** (for validation queries):
1. 🔴 RED: Write test queries that will fail if schema is wrong
2. 🟢 GREEN: Create migration, run upgrade, verify queries pass
3. 🔵 REFACTOR: Optimize indexes, constraints based on query performance

**Test Script** (`backend/tests/test_f047_migration.py`):
```python
import pytest
from sqlalchemy import text

async def test_subscription_plans_seeded(db_session):
    """Verify Free and Pro plans exist."""
    result = await db_session.execute(
        text("SELECT name, price_cents, monthly_minutes FROM subscription_plans ORDER BY name")
    )
    plans = result.fetchall()
    assert len(plans) == 2
    assert plans[0] == ('free', 0, 10)
    assert plans[1] == ('pro', 2000, 60)

async def test_foreign_keys_enforced(db_session):
    """Verify foreign keys prevent orphaned records."""
    with pytest.raises(Exception):  # ForeignKeyViolation
        await db_session.execute(
            text("INSERT INTO subscriptions (user_id, plan_id) VALUES (gen_random_uuid(), gen_random_uuid())")
        )

async def test_check_constraints(db_session):
    """Verify CHECK constraints work."""
    with pytest.raises(Exception):  # CheckViolation
        await db_session.execute(
            text("INSERT INTO subscription_plans (name, price_cents) VALUES ('test', -100)")
        )
```

## Implementation Steps

### Phase 1: Create Migration File (30 min)

```bash
# Create migration
cd backend
alembic revision -m "Add F047 Stripe integration tables"

# Edit generated file: backend/alembic/versions/YYYYMMDD_HHMM_add_stripe_integration_tables.py
```

Follow structure from DD-F047-Database.md Section "Alembic Migration"

### Phase 2: Define Tables (1 hour)

**Order** (respect foreign key dependencies):
1. `subscription_plans` (no dependencies)
2. `subscriptions` (depends on users, subscription_plans)
3. `payment_methods` (depends on users)
4. `invoices` (depends on users, subscriptions)
5. `usage_records` (depends on users, invoices, episodes)
6. `stripe_webhook_events` (no dependencies, standalone audit log)

**Template for each table**:
```python
op.create_table(
    'table_name',
    sa.Column('primary_key', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
    # ... all columns from DD-F047-Database.md
    sa.CheckConstraint('constraint_expression', name='constraint_name'),
    # ... all CHECK constraints
)
op.create_index('index_name', 'table_name', ['column'])
# ... all indexes
```

### Phase 3: Seed Data (10 min)

```python
op.execute("""
    INSERT INTO subscription_plans (name, display_name, description, price_cents, monthly_minutes)
    VALUES
        ('free', 'Free Tier', 'Get started with 10 minutes per month', 0, 10),
        ('pro', 'Pro Tier', 'Power users with 60 minutes per month', 2000, 60);
""")
```

### Phase 4: Test Migration (20 min)

```bash
# Test upgrade
alembic upgrade head

# Verify tables exist
psql -U podforger -c "SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename LIKE '%subscription%' OR tablename LIKE '%invoice%' OR tablename LIKE '%payment%' OR tablename LIKE '%usage%' OR tablename LIKE '%webhook%' ORDER BY tablename;"

# Should show: invoices, payment_methods, stripe_webhook_events, subscription_plans, subscriptions, usage_records

# Test rollback
alembic downgrade -1

# Verify tables removed
psql -U podforger -c "SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename LIKE '%subscription%';"

# Should show: empty

# Re-upgrade for real
alembic upgrade head
```

### Phase 5: Run Sample Queries (15 min)

```bash
# Verify seed data
psql -U podforger -c "SELECT * FROM subscription_plans ORDER BY name;"

# Test foreign key query
psql -U podforger -c "SELECT s.subscription_id, s.tier, sp.display_name, sp.price_cents FROM subscriptions s JOIN subscription_plans sp ON s.plan_id = sp.plan_id LIMIT 1;"

# Test index exists
psql -U podforger -c "SELECT indexname FROM pg_indexes WHERE tablename = 'subscriptions';"

# Should show: idx_subscriptions_user, idx_subscriptions_stripe_customer, etc.
```

### Phase 6: Update Documentation (15 min)

**Update `docs/db_datamodel.md`**:
1. Change header: "PodForger Database Schema (18 Tables)" → "(24 Tables)"
2. Add section after existing tables:

```markdown
## F047: Stripe Integration Tables

### subscription_plans
Pricing configuration for Free and Pro tiers.

**Primary Key**: `plan_id` (UUID)

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| plan_id | UUID | PK | Unique plan identifier |
| name | VARCHAR(50) | NOT NULL, UNIQUE | 'free', 'pro' |
| display_name | VARCHAR(100) | NOT NULL | 'Free Tier', 'Pro Tier' |
| description | TEXT | | Plan description |
| price_cents | INTEGER | NOT NULL, >= 0 | Price in cents (2000 = $20.00) |
| currency | VARCHAR(3) | NOT NULL | ISO 4217 code ('USD') |
| billing_interval | VARCHAR(20) | NOT NULL | 'month', 'year' |
| monthly_minutes | INTEGER | NOT NULL, >= 0 | Minutes quota per month |
| stripe_price_id | VARCHAR(255) | | Stripe price ID |
| stripe_product_id | VARCHAR(255) | | Stripe product ID |
| is_active | BOOLEAN | NOT NULL | Soft delete flag |
| created_at | TIMESTAMPTZ | NOT NULL | Creation timestamp |
| updated_at | TIMESTAMPTZ | NOT NULL | Last update timestamp |

**Indexes**:
- `idx_subscription_plans_name` (name)
- `idx_subscription_plans_active` (is_active)

**Relationships**:
- Referenced by: `subscriptions.plan_id`

---

### subscriptions
User subscription records with anniversary billing.

[... similar format for other 5 tables ...]
```

3. Commit message:
```
Add F047 Stripe integration tables (6 new tables)

Database migration:
- Add subscription_plans (pricing configuration)
- Add subscriptions (user subscription records)
- Add payment_methods (payment method metadata)
- Add invoices (invoice metadata)
- Add usage_records (a la carte purchases)
- Add stripe_webhook_events (webhook audit log)

Seed data:
- Free tier: $0/month, 10 minutes
- Pro tier: $20/month, 60 minutes

Documentation:
- Update db_datamodel.md table count: 18 → 24
- Add F047 table specifications

Testing:
- Verified upgrade/rollback cycle
- Validated foreign keys and constraints
- Confirmed indexes created
```

## Error Handling

**Common Issues**:

1. **Foreign key violation**: Ensure `users` table exists before creating `subscriptions`
   ```sql
   SELECT tablename FROM pg_tables WHERE tablename = 'users';
   ```

2. **Duplicate key on seed data**: Check if plans already exist
   ```sql
   DELETE FROM subscription_plans WHERE name IN ('free', 'pro');
   ```

3. **Migration version conflict**: Reset Alembic if needed
   ```bash
   alembic downgrade base
   alembic upgrade head
   ```

## Quality Gates

- [ ] **Migration Quality**: All SQL is valid PostgreSQL 15+
- [ ] **Constraint Quality**: All CHECK constraints prevent invalid data
- [ ] **Index Quality**: Indexes support common query patterns
- [ ] **Documentation Quality**: `db_datamodel.md` updated with clear descriptions
- [ ] **Rollback Quality**: `alembic downgrade -1` works without errors

## Deliverables

1. Migration file: `backend/alembic/versions/YYYYMMDD_HHMM_add_stripe_integration_tables.py`
2. Updated documentation: `docs/db_datamodel.md`
3. Test script: `backend/tests/test_f047_migration.py`
4. Git commit with all 3 files (same commit for atomic change)

---

# Agent 2: Backend Agent Prompt

## Task Summary

Implement F047 backend: Create 15+ API endpoints for billing, 8+ Stripe webhook handlers, business logic services, and comprehensive testing.

## Required Reading

**Primary Document**: `docs/design/DD-F047-Backend.md` (2,141 lines)
- API endpoint specifications with full request/response schemas
- Stripe webhook handler implementations
- Business logic for grandfathering, proration, refunds
- Service layer architecture
- Security requirements, error handling

**Reference Documents**:
- `docs/design/DD-F047-Database.md` - Database schema for queries
- `docs/api-design.md` - API standards and conventions
- `docs/AI_DEVELOPMENT_GUIDELINE.md` - TDD workflow, quality gates

## Prerequisites

- **Stripe Account**: Not required for implementation (use test mode keys)
- **Database Migration**: F047 database migration must be applied first
- **Test Stripe Keys**: Use `sk_test_xxxxx` and `pk_test_xxxxx` from Stripe dashboard

## Objectives

1. Implement StripeService (wrapper around Stripe SDK)
2. Implement SubscriptionService (business logic)
3. Implement BillingService (invoices, refunds)
4. Implement WebhookService (event handling)
5. Create 15+ API endpoints in `api/v1/billing.py`
6. Create webhook endpoint in `api/v1/webhooks.py`
7. Write unit tests (80%+ coverage target)
8. Write integration tests with Stripe test mode
9. Test webhooks with Stripe CLI

## Success Criteria

- [ ] All API endpoints return correct status codes and responses
- [ ] Stripe subscription creation works with test cards
- [ ] A la carte minute purchase works
- [ ] Subscription cancellation sets `cancel_at_period_end=true`
- [ ] Webhook signature verification prevents spoofed events
- [ ] All 8 webhook events processed correctly
- [ ] Grandfathered pricing logic implemented
- [ ] Proration calculation accurate
- [ ] Minute-based refund calculation correct
- [ ] Test coverage: 80%+ overall, 90%+ for services
- [ ] OpenAPI docs generated at `/docs`
- [ ] All endpoints documented with docstrings

## TDD Workflow

**Red-Green-Refactor**:
1. 🔴 RED: Write failing test for endpoint/service method
2. 🟢 GREEN: Implement minimum code to pass test
3. 🔵 REFACTOR: Clean up, optimize, add error handling

**Test Pyramid**:
- **80% Unit Tests**: Mock Stripe API, test business logic
- **15% Integration Tests**: Real Stripe test API calls
- **5% Manual Tests**: Stripe CLI webhook testing

**Example Test** (`tests/unit/services/test_subscription_service.py`):
```python
@pytest.fixture
def mock_stripe_subscription(mocker):
    return mocker.patch('stripe.Subscription.create', return_value={
        'id': 'sub_test123',
        'status': 'active',
        'current_period_start': 1706140800,
        'current_period_end': 1708732800
    })

async def test_create_subscription(mock_stripe_subscription, db_session):
    """Test subscription creation with mocked Stripe."""
    service = SubscriptionService()
    subscription = await service.create_subscription(
        db=db_session,
        user_id=uuid4(),
        plan_id=uuid4(),
        payment_method_id='pm_test123'
    )

    assert subscription.tier == 'pro'
    assert subscription.status == 'active'
    mock_stripe_subscription.assert_called_once()
```

## Implementation Steps

### Phase 1: Service Layer (3 hours)

**1.1 StripeService** (`backend/app/services/stripe_service.py`):
```python
import stripe
from typing import Optional

class StripeService:
    def __init__(self, api_key: str):
        stripe.api_key = api_key

    async def get_or_create_customer(
        self, user_id: UUID, email: str, name: str
    ) -> stripe.Customer:
        """Get existing or create new Stripe customer."""
        # Implementation from DD-F047-Backend.md Section "StripeService"

    async def create_subscription(
        self, customer_id: str, price_id: str, payment_method_id: str
    ) -> stripe.Subscription:
        """Create Stripe subscription."""
        # Implementation...

    async def cancel_subscription(
        self, subscription_id: str, at_period_end: bool = True
    ) -> stripe.Subscription:
        """Cancel Stripe subscription."""
        # Implementation...

    def verify_webhook_signature(
        self, payload: bytes, signature: str, secret: str
    ) -> stripe.Event:
        """Verify webhook signature and construct event."""
        # Implementation...
```

**1.2 SubscriptionService** (`backend/app/services/subscription_service.py`):
```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

class SubscriptionService:
    async def get_user_subscription(
        self, db: AsyncSession, user_id: UUID
    ) -> Optional[Subscription]:
        """Get user's current subscription."""
        stmt = select(Subscription).where(Subscription.user_id == user_id)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    async def create_subscription(
        self, db: AsyncSession, user_id: UUID, plan_id: UUID,
        stripe_subscription_id: str, stripe_customer_id: str, ...
    ) -> Subscription:
        """Create subscription record in database."""
        # Implementation...

    async def calculate_proration(
        self, current_period_end: datetime, new_plan_price_cents: int
    ) -> int:
        """Calculate prorated amount for mid-cycle upgrade."""
        # Implementation from DD-F047-Backend.md Section "Proration Calculation"
```

**1.3 WebhookService** (`backend/app/services/webhook_service.py`):
```python
import stripe

class WebhookService:
    async def handle_event(self, db: AsyncSession, event: stripe.Event):
        """Route webhook event to specific handler."""
        handlers = {
            'customer.subscription.created': self.handle_subscription_created,
            'customer.subscription.updated': self.handle_subscription_updated,
            'customer.subscription.deleted': self.handle_subscription_deleted,
            'invoice.payment_succeeded': self.handle_payment_succeeded,
            'invoice.payment_failed': self.handle_payment_failed,
            # ... 8 total handlers
        }
        handler = handlers.get(event.type)
        if handler:
            await handler(db, event)

    async def handle_subscription_created(self, db: AsyncSession, event: stripe.Event):
        """Handle new subscription creation."""
        # Implementation from DD-F047-Backend.md Section "Stripe Webhook Handlers"
```

### Phase 2: API Endpoints (3 hours)

**2.1 Billing Routes** (`backend/app/api/v1/billing.py`):
```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/billing", tags=["billing"])

@router.get("/plans", response_model=SubscriptionPlanListResponse)
async def list_plans(db: AsyncSession = Depends(get_db)):
    """List all active subscription plans."""
    # Implementation from DD-F047-Backend.md Section "API Endpoints"

@router.get("/subscriptions/current", response_model=SubscriptionResponse)
async def get_current_subscription(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get authenticated user's current subscription."""
    # Implementation...

@router.post("/subscriptions/create", response_model=SubscriptionCreateResponse)
async def create_subscription(
    request: SubscriptionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create new subscription for user."""
    # Implementation from DD-F047-Backend.md

# ... 12 more endpoints
```

**2.2 Webhook Endpoint** (`backend/app/api/v1/webhooks.py`):
```python
from fastapi import APIRouter, Request, HTTPException
import stripe

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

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
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except stripe.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")

    # 2. Check idempotency
    existing = await check_event_processed(db, event.id)
    if existing:
        return {"received": True}

    # 3. Log event
    webhook_event = StripeWebhookEvent(...)
    db.add(webhook_event)
    await db.commit()

    # 4. Process event
    await webhook_service.handle_event(db, event)

    return {"received": True}
```

### Phase 3: Pydantic Schemas (1 hour)

**3.1 Request/Response Schemas** (`backend/app/schemas/billing.py`):
```python
from pydantic import BaseModel, validator
from uuid import UUID

class SubscriptionPlanResponse(BaseModel):
    plan_id: UUID
    name: str
    display_name: str
    description: Optional[str]
    price_cents: int
    currency: str
    monthly_minutes: int
    is_active: bool

    class Config:
        from_attributes = True

class SubscriptionCreateRequest(BaseModel):
    plan_id: UUID
    payment_method_id: str

    @validator('payment_method_id')
    def validate_stripe_pm(cls, v):
        if not v.startswith('pm_'):
            raise ValueError('Invalid Stripe payment method ID')
        return v

# ... 20+ more schemas
```

### Phase 4: Testing (4 hours)

**4.1 Unit Tests** (`backend/tests/unit/services/test_stripe_service.py`):
```python
import pytest
from unittest.mock import AsyncMock

@pytest.fixture
def mock_stripe_customer(mocker):
    return mocker.patch('stripe.Customer.create', return_value={
        'id': 'cus_test123',
        'email': 'test@example.com'
    })

async def test_create_customer(mock_stripe_customer):
    service = StripeService(api_key='sk_test_xxx')
    customer = await service.get_or_create_customer(
        user_id=uuid4(), email='test@example.com', name='Test User'
    )
    assert customer['id'] == 'cus_test123'
    mock_stripe_customer.assert_called_once()
```

**4.2 Integration Tests** (`backend/tests/integration/test_subscription_flow.py`):
```python
async def test_subscription_creation_e2e(client, db_session, test_user):
    """Test full subscription flow with Stripe test API."""
    stripe.api_key = 'sk_test_xxxxx'  # Real test key

    # Get Pro plan
    response = client.get('/api/v1/billing/plans')
    pro_plan = next(p for p in response.json()['plans'] if p['name'] == 'pro')

    # Create subscription
    response = client.post('/api/v1/billing/subscriptions/create', json={
        'plan_id': pro_plan['plan_id'],
        'payment_method_id': 'pm_card_visa'  # Stripe test card
    }, headers={'Authorization': f'Bearer {test_user.jwt_token}'})

    assert response.status_code == 200
    assert response.json()['tier'] == 'pro'
```

**4.3 Webhook Tests** (manual with Stripe CLI):
```bash
# Terminal 1: Forward webhooks
stripe listen --forward-to localhost:8000/api/v1/webhooks/stripe

# Terminal 2: Trigger events
stripe trigger customer.subscription.created
stripe trigger invoice.payment_succeeded

# Verify in database
psql -c "SELECT event_type, processed FROM stripe_webhook_events ORDER BY received_at DESC LIMIT 5;"
```

### Phase 5: Error Handling (1 hour)

**5.1 Custom Exceptions** (`backend/app/core/exceptions.py`):
```python
class StripePaymentError(HTTPException):
    def __init__(self, stripe_error: stripe.error.CardError):
        super().__init__(
            status_code=402,
            detail={
                "message": stripe_error.user_message,
                "error_code": stripe_error.code,
                "decline_code": stripe_error.decline_code
            }
        )
```

**5.2 Error Handling in Endpoints**:
```python
try:
    stripe_subscription = await stripe_service.create_subscription(...)
except stripe.error.CardError as e:
    raise StripePaymentError(e)
except stripe.error.StripeError as e:
    raise HTTPException(status_code=502, detail="Stripe API error")
```

### Phase 6: Environment Configuration (30 min)

**6.1 Settings** (`backend/app/core/config.py`):
```python
class Settings(BaseSettings):
    # Existing settings...

    # Stripe Configuration
    STRIPE_SECRET_KEY: str = Field(..., env='STRIPE_SECRET_KEY')
    STRIPE_PUBLISHABLE_KEY: str = Field(..., env='STRIPE_PUBLISHABLE_KEY')
    STRIPE_WEBHOOK_SECRET: str = Field(..., env='STRIPE_WEBHOOK_SECRET')
    STRIPE_PRO_PRICE_ID: str = Field(..., env='STRIPE_PRO_PRICE_ID')

    class Config:
        env_file = '.env'
```

**6.2 Environment File** (`.env.example`):
```bash
# Stripe Test Keys
STRIPE_SECRET_KEY=sk_test_xxxxx
STRIPE_PUBLISHABLE_KEY=pk_test_xxxxx
STRIPE_WEBHOOK_SECRET=whsec_test_xxxxx
STRIPE_PRO_PRICE_ID=price_xxxxx
```

## Error Handling

**Common Issues**:

1. **Stripe API Error**: Wrap all Stripe calls in try/except
   ```python
   try:
       subscription = stripe.Subscription.create(...)
   except stripe.error.StripeError as e:
       logger.error(f"Stripe error: {e}")
       raise HTTPException(status_code=502)
   ```

2. **Webhook Signature Verification Failure**: Ensure webhook secret is correct
   ```bash
   stripe listen --print-secret
   # Copy whsec_xxxxx to .env
   ```

3. **Idempotency Violation**: Check `stripe_event_id` before processing
   ```python
   existing = await db.scalar(select(StripeWebhookEvent).where(...))
   if existing:
       return {"received": True}
   ```

## Quality Gates

- [ ] **Code Quality**: Passes `ruff check backend/` and `mypy backend/`
- [ ] **Test Coverage**: 80%+ overall, 90%+ for services
- [ ] **API Documentation**: All endpoints have OpenAPI docstrings
- [ ] **Error Handling**: All Stripe API calls wrapped in try/except
- [ ] **Security**: Webhook signature verification enforced
- [ ] **Idempotency**: Duplicate webhook events handled

## Deliverables

1. Service layer: 4 services (Stripe, Subscription, Billing, Webhook)
2. API routes: 15+ endpoints in `api/v1/billing.py`, 1 webhook endpoint
3. Pydantic schemas: 20+ request/response schemas
4. Unit tests: 80%+ coverage
5. Integration tests: Stripe test mode flows
6. Documentation: OpenAPI docs at `/docs`

---

# Agent 3: Frontend Agent Prompt

## Task Summary

Implement F047 frontend: Create 4 billing pages, 10+ components, Stripe Elements integration, responsive design, and E2E tests.

## Required Reading

**Primary Document**: `docs/design/DD-F047-Frontend.md` (1,443 lines)
- Page layouts and wireframes
- Component specifications with props
- Stripe Elements integration
- User flows and interactions
- Accessibility requirements

**Reference Documents**:
- `docs/design/DD-F047-Backend.md` - API endpoints for integration
- `docs/frontend-architecture.md` - Next.js structure, conventions
- `docs/AI_DEVELOPMENT_GUIDELINE.md` - TDD workflow, quality gates

## Prerequisites

- **Backend APIs**: F047 backend must be deployed and accessible
- **Stripe Publishable Key**: Use `pk_test_xxxxx` from Stripe dashboard
- **Backend Running**: `docker compose up backend` on localhost:8000

## Objectives

1. Create 4 pages: `/billing`, `/billing/upgrade`, `/billing/invoices`, `/billing/usage`
2. Implement 10+ components (SubscriptionCard, PlanSelector, StripePaymentForm, etc.)
3. Integrate Stripe Elements for PCI-compliant payment collection
4. Implement TanStack Query hooks for API state management
5. Create responsive layouts (mobile-first)
6. Ensure WCAG 2.1 AA accessibility
7. Write E2E tests with Playwright
8. Test with Stripe test mode cards

## Success Criteria

- [ ] All 4 pages render without errors
- [ ] Upgrade flow completes successfully with test card
- [ ] Subscription cancellation shows confirmation dialog
- [ ] A la carte purchase modal works
- [ ] Invoice list displays with pagination
- [ ] Usage dashboard shows progress bar
- [ ] Stripe Customer Portal redirect works
- [ ] All components responsive on mobile/tablet/desktop
- [ ] Keyboard navigation works for all interactive elements
- [ ] Screen reader announces status changes
- [ ] E2E tests pass for upgrade and cancel flows

## TDD Workflow

**Red-Green-Refactor** (E2E tests):
1. 🔴 RED: Write Playwright test that fails (feature not implemented)
2. 🟢 GREEN: Implement component/page to pass test
3. 🔵 REFACTOR: Improve UX, accessibility, responsiveness

**Test-First Example**:
```typescript
// tests/e2e/billing/upgrade-flow.spec.ts
test('user can upgrade from Free to Pro', async ({ page }) => {
  // 1. Login
  await page.goto('/login')
  await page.fill('[name="email"]', 'test@example.com')
  await page.click('button[type="submit"]')

  // 2. Navigate to upgrade
  await page.goto('/billing/upgrade')
  await expect(page.locator('text=Pro Tier')).toBeVisible()

  // 3. Click upgrade
  await page.click('text=Upgrade Now')

  // 4. Fill payment form
  const stripeFrame = page.frameLocator('iframe[name^="__privateStripeFrame"]')
  await stripeFrame.locator('[placeholder="Card number"]').fill('4242424242424242')

  // 5. Submit
  await page.click('text=Confirm & Subscribe')

  // 6. Verify success
  await expect(page.locator('text=Subscription Activated')).toBeVisible({ timeout: 10000 })
})
```

## Implementation Steps

### Phase 1: API Client (1 hour)

**1.1 API Functions** (`frontend/lib/api/billing.ts`):
```typescript
import { apiClient } from './client'

export const billingApi = {
  getPlans: () => apiClient.get<{ plans: SubscriptionPlan[] }>('/billing/plans'),

  getCurrentSubscription: () =>
    apiClient.get<Subscription>('/billing/subscriptions/current'),

  createSubscription: (data: { plan_id: string; payment_method_id: string }) =>
    apiClient.post<Subscription>('/billing/subscriptions/create', data),

  cancelSubscription: (data: { reason?: string }) =>
    apiClient.post<{ access_until: string }>('/billing/subscriptions/cancel', data),

  purchaseMinutes: (data: { minutes: number; payment_method_id: string }) =>
    apiClient.post<{ usage_record_id: string }>('/billing/minutes/purchase', data),

  getInvoices: (params: { limit?: number; offset?: number; status?: string }) =>
    apiClient.get<{ invoices: Invoice[]; total: number }>('/billing/invoices', { params }),

  createPortalSession: (data: { return_url: string }) =>
    apiClient.post<{ url: string }>('/billing/portal-session', data)
}
```

**1.2 Custom Hooks** (`frontend/hooks/useBilling.ts`):
```typescript
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'

export function useSubscription() {
  return useQuery({
    queryKey: ['subscription'],
    queryFn: billingApi.getCurrentSubscription
  })
}

export function useCreateSubscription() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: billingApi.createSubscription,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['subscription'] })
    }
  })
}
```

### Phase 2: Components (4 hours)

**2.1 SubscriptionCard** (`frontend/components/billing/SubscriptionCard.tsx`):
```typescript
'use client'

import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Clock, Calendar } from 'lucide-react'
import { format } from 'date-fns'

interface SubscriptionCardProps {
  subscription: Subscription
  onManageBilling: () => void
  onCancelSubscription: () => void
}

export function SubscriptionCard({
  subscription,
  onManageBilling,
  onCancelSubscription
}: SubscriptionCardProps) {
  // Implementation from DD-F047-Frontend.md
  return (
    <Card>
      {/* Layout from design document */}
    </Card>
  )
}
```

**2.2 StripePaymentForm** (`frontend/components/billing/StripePaymentForm.tsx`):
```typescript
'use client'

import { useState } from 'react'
import { PaymentElement, useStripe, useElements } from '@stripe/react-stripe-js'
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Alert, AlertTitle, AlertDescription } from '@/components/ui/alert'

interface StripePaymentFormProps {
  plan: SubscriptionPlan
  onSuccess: () => void
  onBack: () => void
}

export function StripePaymentForm({ plan, onSuccess, onBack }: StripePaymentFormProps) {
  const stripe = useStripe()
  const elements = useElements()
  const [isProcessing, setIsProcessing] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  // Implementation from DD-F047-Frontend.md Section "StripePaymentForm"
}
```

**2.3 Other Components**: Implement all 10+ components from design document

### Phase 3: Pages (3 hours)

**3.1 Main Billing Page** (`frontend/app/(dashboard)/billing/page.tsx`):
```typescript
'use client'

import { useSubscription } from '@/hooks/useBilling'
import { SubscriptionCard } from '@/components/billing/SubscriptionCard'
import { UsageDashboard } from '@/components/billing/UsageDashboard'
import { InvoiceList } from '@/components/billing/InvoiceList'

export default function BillingPage() {
  const { data: subscription, isLoading } = useSubscription()

  if (isLoading) return <LoadingSpinner />

  return (
    <div className="container mx-auto py-8 space-y-6">
      <h1 className="text-3xl font-bold">Billing</h1>

      <SubscriptionCard
        subscription={subscription}
        onManageBilling={handleManageBilling}
        onCancelSubscription={handleCancelSubscription}
      />

      <UsageDashboard userId={subscription.user_id} />

      <InvoiceList limit={3} />
    </div>
  )
}
```

**3.2 Upgrade Page** (`frontend/app/(dashboard)/billing/upgrade/page.tsx`):
```typescript
'use client'

import { useState } from 'react'
import { Elements } from '@stripe/react-stripe-js'
import { loadStripe } from '@stripe/stripe-js'
import { PlanSelector } from '@/components/billing/PlanSelector'
import { StripePaymentForm } from '@/components/billing/StripePaymentForm'

const stripePromise = loadStripe(process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY!)

export default function UpgradePage() {
  const [step, setStep] = useState<'plan' | 'payment' | 'confirmation'>('plan')
  const [selectedPlan, setSelectedPlan] = useState<Plan | null>(null)

  return (
    <div className="container mx-auto py-8">
      {step === 'plan' && <PlanSelector onSelectPlan={...} />}

      {step === 'payment' && (
        <Elements stripe={stripePromise}>
          <StripePaymentForm plan={selectedPlan!} onSuccess={...} />
        </Elements>
      )}

      {step === 'confirmation' && <ConfirmationMessage />}
    </div>
  )
}
```

**3.3 Invoices Page**: Implement from DD-F047-Frontend.md Section "Pages"
**3.4 Usage Page**: Implement from design document

### Phase 4: Styling & Responsiveness (2 hours)

**4.1 Responsive Layout**:
```typescript
// Mobile-first approach
<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
  {/* Cards */}
</div>

// Responsive text
<h1 className="text-2xl md:text-3xl lg:text-4xl font-bold">Billing</h1>
```

**4.2 Tailwind Utilities**:
```typescript
// Use shadcn/ui components for consistency
import { Button, Card, Badge, Alert } from '@/components/ui'

// Apply responsive classes
<Button className="w-full md:w-auto">Upgrade Now</Button>
```

### Phase 5: Accessibility (2 hours)

**5.1 Keyboard Navigation**:
```typescript
// Ensure all interactive elements are focusable
<Button onKeyDown={(e) => e.key === 'Enter' && handleClick()}>
  Upgrade
</Button>

// Modal focus trap
import { Dialog } from '@/components/ui/dialog'
<Dialog open={open} onOpenChange={setOpen}>
  {/* Auto-traps focus */}
</Dialog>
```

**5.2 ARIA Labels**:
```typescript
<Button aria-label="Download invoice as PDF">
  <FileText className="h-4 w-4" />
</Button>

<div role="alert" aria-live="polite">
  {errorMessage}
</div>
```

**5.3 Form Labels**:
```typescript
<Label htmlFor="minutes">Number of Minutes</Label>
<Input id="minutes" type="number" {...register('minutes')} />
```

### Phase 6: Testing (3 hours)

**6.1 E2E Tests** (`frontend/tests/e2e/billing/upgrade-flow.spec.ts`):
```typescript
import { test, expect } from '@playwright/test'

test('user can upgrade from Free to Pro', async ({ page }) => {
  // Implementation from DD-F047-Frontend.md Section "Testing"
})

test('user can cancel subscription', async ({ page }) => {
  // ...
})

test('user can purchase a la carte minutes', async ({ page }) => {
  // ...
})
```

**6.2 Run Tests**:
```bash
cd frontend
npm run test:e2e
```

## Error Handling

**Common Issues**:

1. **Stripe Elements not loading**: Check publishable key
   ```typescript
   const stripePromise = loadStripe(process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY!)
   if (!process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY) {
     console.error('Missing NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY')
   }
   ```

2. **CORS errors**: Ensure backend allows frontend origin
   ```python
   # backend/app/main.py
   app.add_middleware(
       CORSMiddleware,
       allow_origins=["http://localhost:3000"],
       allow_credentials=True
   )
   ```

3. **Payment fails in test**: Use Stripe test cards
   ```
   Success: 4242 4242 4242 4242
   Declined: 4000 0000 0000 9995
   3D Secure: 4000 0025 0000 3155
   ```

## Quality Gates

- [ ] **Code Quality**: Passes `npm run lint` and `npm run type-check`
- [ ] **Accessibility**: WCAG 2.1 AA compliant (keyboard nav, ARIA labels)
- [ ] **Responsiveness**: Works on mobile (375px), tablet (768px), desktop (1920px)
- [ ] **E2E Tests**: All critical flows pass
- [ ] **Browser Support**: Chrome, Firefox, Safari, Edge
- [ ] **Performance**: Pages load <2s, no layout shifts

## Deliverables

1. Pages: 4 pages (`/billing`, `/billing/upgrade`, `/billing/invoices`, `/billing/usage`)
2. Components: 10+ reusable components
3. API Integration: TanStack Query hooks for all endpoints
4. Stripe Integration: Payment form with Elements
5. Tests: E2E tests for upgrade, cancel, purchase flows
6. Documentation: Component usage examples in Storybook (optional)

---

## Execution Summary

**Sequential Execution**:
1. **Database Agent** → Run first (creates schema)
2. **Backend Agent** → Run second (depends on database)
3. **Frontend Agent** → Run third (depends on backend APIs)

**Total Estimated Time**: 4-5 days (1.5 days DB + 2 days Backend + 1.5 days Frontend)

**Quality Gates**:
- Database: Migration tested, documentation updated
- Backend: 80%+ test coverage, OpenAPI docs generated
- Frontend: WCAG 2.1 AA, E2E tests pass, responsive design

**Final Verification**:
```bash
# 1. Database
psql -c "SELECT tablename FROM pg_tables WHERE tablename LIKE '%subscription%';"

# 2. Backend
curl http://localhost:8000/api/v1/billing/plans

# 3. Frontend
open http://localhost:3000/billing
```

**Success**: User can upgrade from Free to Pro using test card `4242 4242 4242 4242`

---

**Document Version**: 1.0
**Last Updated**: 2025-11-18
**Usage**: Copy individual agent prompts when invoking specialized agents
