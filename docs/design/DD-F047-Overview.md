# F047: Stripe Integration - Design Overview

**Feature**: Full monetization system with Stripe payment processing
**Type**: Pre-Launch Mandatory
**Effort**: 4-5 days
**Workflow**: Workflow A (Full Pipeline - 9 phases)
**Status**: Design Phase
**Created**: 2025-11-18

---

## Executive Summary

F047 implements a complete monetization system for PodForger using Stripe as the payment processor. The system supports:

- **Monthly subscriptions** (Free and Pro tiers) with anniversary billing
- **A la carte minute purchases** with rollover and expiration
- **Grandfathered pricing** (users retain signup price even if prices change)
- **Custom refund logic** based on remaining minutes (not days)
- **Multi-currency support** with automatic tax calculation
- **Webhook-driven state management** for subscription lifecycle
- **Hybrid billing portal** (custom UI + Stripe Customer Portal)

### Key Business Rules

1. **Anniversary Billing**: Each user's billing cycle starts on their signup date (not calendar month)
2. **Grandfathering**: Price changes only affect new signups; existing users keep their original price
3. **Minute Consumption Order**: Monthly quota consumed first, then a la carte minutes
4. **A la Carte Rollover**: Unused a la carte minutes roll over, expire after 12 months
5. **Upgrade Proration**: Immediate access with prorated charge for remaining period
6. **Downgrade Grace**: No refunds, user remains on current tier until period ends
7. **Failed Payment**: 3-day grace period, then auto-downgrade to Free tier
8. **Refund Calculation**: Based on remaining unused minutes, not remaining days

---

## Business Requirements

### Pricing Structure

**Monthly Subscriptions**:
- **Free Tier**: $0/month, 10 minutes/month audio generation
- **Pro Tier**: $20/month, 60 minutes/month audio generation

**A La Carte Minutes**:
- **Price**: $0.50 per minute
- **Minimum Purchase**: 10 minutes ($5.00)
- **Rollover**: Unused minutes carry over to next month
- **Expiration**: 12 months from purchase date
- **Consumption Order**: Monthly quota first, then oldest a la carte minutes

**Pricing Configuration**:
- Stored in `subscription_plans` table
- Modifiable via admin interface
- Grandfathering enforced: existing users retain original price

### Subscription Management

**Upgrade Flow** (Free → Pro):
1. User clicks "Upgrade to Pro"
2. Payment method collection (Stripe Elements)
3. Subscription creation with proration
4. Immediate tier access (webhook confirms)
5. Email confirmation

**Downgrade Flow** (Pro → Free):
1. User clicks "Downgrade to Free"
2. Confirmation dialog: "Access until [end_date], no refund"
3. Subscription cancellation (cancel_at_period_end=true)
4. User retains Pro access until period ends
5. Auto-downgrade on period end (webhook triggers)

**Failed Payment Flow**:
1. Payment fails → `invoice.payment_failed` webhook
2. 3-day grace period starts (user retains access)
3. Stripe auto-retries payment (days 1, 2, 3)
4. If still failed after 3 days → `customer.subscription.deleted` webhook
5. Auto-downgrade to Free tier
6. Email notification

### A La Carte Purchases

**Purchase Flow**:
1. User clicks "Buy More Minutes"
2. Select quantity (10 min minimum)
3. Payment confirmation
4. Minutes added to `usage_records` table with `expires_at = now() + 12 months`
5. Email receipt

**Consumption Logic** (handled by F049, but schema designed in F047):
```python
# Consumption order:
1. Current period's monthly quota
2. A la carte minutes (oldest first, FIFO)
3. If all exhausted → block generation
```

**Expiration Handling**:
- Daily cron job checks `usage_records.expires_at`
- Expired minutes marked as `expired` (soft delete)
- Email notification 7 days before expiration

### Multi-Currency Support

**Strategy**: Stripe automatic currency conversion
- **Base Currency**: USD
- **Display Currency**: User's browser locale (Stripe handles conversion)
- **Tax Calculation**: Stripe Tax (automatic based on billing address)

**Implementation**:
- Stripe detects customer location
- Prices converted at checkout (Stripe's real-time FX rates)
- Invoices show local currency
- Database stores amounts in original currency + USD equivalent

---

## Architecture Overview

### Component Interaction

```
┌─────────────────────────────────────────────────────────────┐
│                         Frontend (Next.js)                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Billing Page │  │ Stripe       │  │ Usage        │      │
│  │              │  │ Elements     │  │ Dashboard    │      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘      │
│         │                  │                  │              │
└─────────┼──────────────────┼──────────────────┼──────────────┘
          │                  │                  │
          │ API Calls        │ Tokenized        │ GET /usage
          │                  │ Payment          │
          ▼                  ▼                  ▼
┌─────────────────────────────────────────────────────────────┐
│                      Backend (FastAPI)                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Billing API  │  │ Webhook      │  │ Usage API    │      │
│  │ Endpoints    │  │ Handler      │  │              │      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘      │
│         │                  │                  │              │
│         │                  │ Event Processing │              │
│         ▼                  ▼                  ▼              │
│  ┌────────────────────────────────────────────────────┐     │
│  │           Stripe Service Layer                     │     │
│  │  - Subscription Management                         │     │
│  │  - Payment Processing                              │     │
│  │  - Webhook Signature Verification                  │     │
│  │  - Proration Calculation                           │     │
│  └────────────────┬───────────────────────────────────┘     │
└───────────────────┼─────────────────────────────────────────┘
                    │
                    │ Database Operations
                    ▼
┌─────────────────────────────────────────────────────────────┐
│                   PostgreSQL Database                        │
│  ┌──────────────────┐  ┌──────────────────┐                │
│  │ subscription_plans│  │ subscriptions    │                │
│  │ payment_methods   │  │ invoices         │                │
│  │ usage_records     │  │ stripe_webhook_  │                │
│  │                   │  │ events           │                │
│  └──────────────────┘  └──────────────────┘                │
└─────────────────────────────────────────────────────────────┘
                    ▲
                    │ Webhook Events
                    │
┌───────────────────┴─────────────────────────────────────────┐
│                        Stripe API                            │
│  - Subscriptions                                             │
│  - Payment Intents                                           │
│  - Customer Portal                                           │
│  - Webhook Events                                            │
│  - Invoices                                                  │
└─────────────────────────────────────────────────────────────┘
```

### Data Flow: Subscription Creation

```
1. User clicks "Upgrade to Pro" in frontend
   ↓
2. POST /api/v1/billing/subscriptions/create
   - Body: { plan_id: "pro", payment_method_id: "pm_xxx" }
   ↓
3. Backend creates Stripe subscription
   - stripe.Subscription.create(customer=cus_xxx, items=[{price: price_xxx}])
   ↓
4. Stripe returns subscription object (status: "active" or "incomplete")
   ↓
5. Backend creates database record (subscriptions table)
   - subscription_id, user_id, stripe_subscription_id, status, tier
   ↓
6. Stripe sends webhook: customer.subscription.created
   ↓
7. Webhook handler updates subscription status
   ↓
8. Backend returns success → Frontend shows "Pro Activated!"
```

### Data Flow: Webhook Processing

```
1. Stripe sends POST to /api/v1/webhooks/stripe
   - Headers: Stripe-Signature
   - Body: { type: "invoice.payment_succeeded", data: {...} }
   ↓
2. Webhook handler verifies signature
   - stripe.Webhook.construct_event(payload, signature, webhook_secret)
   - If invalid → 400 Bad Request
   ↓
3. Log event to stripe_webhook_events table
   - event_id, event_type, payload, processed_at, status
   ↓
4. Route to specific handler based on event_type
   - invoice.payment_succeeded → handle_payment_succeeded()
   - customer.subscription.deleted → handle_subscription_deleted()
   ↓
5. Update database state
   - subscriptions.status = "active"
   - invoices.status = "paid"
   - user.tier = "pro"
   ↓
6. Send confirmation email (if applicable)
   ↓
7. Return 200 OK to Stripe
```

---

## Technical Decisions

### 1. Payment Methods
**Decision**: Start with cards only, add alternatives in Phase 2
- **Phase 1**: Credit/Debit cards (Visa, MC, Amex, Discover) + 3D Secure
- **Phase 2**: ACH, SEPA, Apple Pay, Google Pay (based on user demand)

### 2. Billing Portal
**Decision**: Hybrid approach (custom UI + Stripe Customer Portal)
- **Custom UI**: Plan selection, upgrade/downgrade, usage dashboard, a la carte purchases
- **Stripe Portal**: Update payment method, view invoices, manage billing address
- **Admin Panel**: Manual adjustments, refunds, grandfathered pricing overrides

### 3. Invoice Storage
**Decision**: Hybrid storage (database metadata + Stripe reference)
- **Database**: Invoice metadata (amount, status, dates) for fast queries
- **Stripe API**: PDF downloads, detailed line items (fetched on-demand)

### 4. Testing Strategy
**Decision**: Multi-layer approach
- **Layer 1**: Unit tests with mocks (80% of tests)
- **Layer 2**: Integration tests with Stripe test mode (15%)
- **Layer 3**: Stripe CLI for webhook testing (5%)
- **Layer 4**: Manual testing in Stripe dashboard (pre-UAT)

### 5. Feature Boundaries
**Decision**: Separate workflows for F047, F048, F049
- **F047**: Stripe integration, payment processing, subscription management
- **F048**: Tier enforcement, feature gates (2-3 days, separate workflow)
- **F049**: Usage tracking, quota enforcement (3-4 days, separate workflow)
- **Rationale**: Reduces risk, improves testability, enables rollback per feature

---

## Database Schema Summary

**6 New Tables**:
1. `subscription_plans` - Pricing configuration (Free, Pro tiers)
2. `subscriptions` - User subscription records
3. `payment_methods` - Stored payment methods
4. `invoices` - Invoice metadata
5. `usage_records` - A la carte minute purchases and consumption
6. `stripe_webhook_events` - Webhook event log

**Schema Details**: See `DD-F047-Database.md`

---

## API Endpoints Summary

**15+ Endpoints**:
- `POST /api/v1/billing/subscriptions/create` - Create subscription
- `POST /api/v1/billing/subscriptions/cancel` - Cancel subscription
- `POST /api/v1/billing/subscriptions/upgrade` - Upgrade tier
- `GET /api/v1/billing/subscriptions/current` - Get current subscription
- `POST /api/v1/billing/minutes/purchase` - Buy a la carte minutes
- `GET /api/v1/billing/invoices` - List invoices
- `POST /api/v1/billing/portal-session` - Create Stripe portal session
- `POST /api/v1/webhooks/stripe` - Stripe webhook handler
- `GET /api/v1/billing/plans` - List available plans
- Admin endpoints for refunds, adjustments, etc.

**API Details**: See `DD-F047-Backend.md`

---

## Frontend Components Summary

**Pages**:
- `/billing` - Billing overview and plan selection
- `/billing/upgrade` - Upgrade flow with payment method collection
- `/billing/invoices` - Invoice history
- `/billing/usage` - Usage dashboard (displays data, F049 calculates)

**Components**:
- `SubscriptionCard` - Current plan display
- `PlanSelector` - Tier comparison and selection
- `StripePaymentForm` - Payment method collection (Stripe Elements)
- `InvoiceList` - Invoice history table
- `UsageDashboard` - Minutes consumed/remaining (reads F049 data)

**Frontend Details**: See `DD-F047-Frontend.md`

---

## Stripe Webhook Events

**8 Critical Events**:
1. `customer.subscription.created` - New subscription
2. `customer.subscription.updated` - Subscription changes (upgrade/downgrade)
3. `customer.subscription.deleted` - Subscription canceled
4. `invoice.payment_succeeded` - Payment successful
5. `invoice.payment_failed` - Payment failed
6. `customer.subscription.trial_will_end` - Trial ending (future use)
7. `payment_method.attached` - Payment method added
8. `payment_method.detached` - Payment method removed

**Webhook Details**: See `DD-F047-Backend.md` (Webhook Handler Specifications)

---

## Success Criteria

### Functional Requirements
- ✅ Users can subscribe to Pro tier with credit card
- ✅ Users can purchase a la carte minutes
- ✅ Users can upgrade/downgrade tiers
- ✅ Users can update payment methods via Stripe Portal
- ✅ Failed payments trigger 3-day grace period and auto-downgrade
- ✅ Invoices are stored and retrievable
- ✅ Webhooks process all 8 critical events
- ✅ Grandfathered pricing enforced (existing users keep original price)
- ✅ Anniversary billing works (per-user billing cycle)

### Non-Functional Requirements
- ✅ **Test Coverage**: 80%+ for all billing code
- ✅ **Webhook Reliability**: Idempotent handlers, event deduplication
- ✅ **Security**: PCI compliance (no card data stored), webhook signature verification
- ✅ **Performance**: Billing page loads <2s, webhook processing <500ms
- ✅ **Audit Trail**: All subscription changes logged to `stripe_webhook_events`

### Admin Requirements
- ✅ Manual refund capability
- ✅ Subscription adjustment capability (extend period, add minutes)
- ✅ Revenue analytics dashboard
- ✅ Failed payment monitoring

---

## Risk Assessment

### High Risk
- **Webhook Processing Failures**: Stripe sends webhook → backend down → subscription state inconsistent
  - **Mitigation**: Idempotent handlers, manual retry tool, Stripe dashboard monitoring

- **Proration Calculation Errors**: Upgrade mid-cycle → incorrect charge → user dispute
  - **Mitigation**: Extensive unit tests, manual verification in Stripe test mode

- **Grandfathering Logic Bugs**: Price changes → existing users incorrectly charged new price
  - **Mitigation**: Test with multiple price change scenarios, admin override capability

### Medium Risk
- **Payment Method Expiration**: User's card expires → subscription fails → user loses access
  - **Mitigation**: Email warnings 30 days before expiration, Stripe automatic retry logic

- **Multi-Currency Edge Cases**: Currency conversion errors, tax calculation failures
  - **Mitigation**: Stripe Tax handles 99% of cases, manual review for anomalies

### Low Risk
- **Stripe API Downtime**: Rare (<99.99% uptime), temporary payment failures
  - **Mitigation**: Retry logic, graceful error messages, user can retry payment

---

## Implementation Phases

### Phase 1: Database Schema (1 day)
- Create 6 tables with Alembic migration
- Seed `subscription_plans` with Free and Pro tiers
- Update `users` table with `tier` field

### Phase 2: Backend Core (2 days)
- Stripe service layer (subscription CRUD, payment processing)
- Billing API endpoints (create/cancel/upgrade subscriptions)
- A la carte purchase endpoint
- Admin refund/adjustment endpoints

### Phase 3: Webhook Handlers (1 day)
- Webhook signature verification
- 8 event handlers
- Event logging to `stripe_webhook_events`
- Idempotency logic

### Phase 4: Frontend UI (1-2 days)
- Billing page with plan selection
- Stripe Elements payment form
- Invoice history page
- Usage dashboard (display only, F049 calculates)
- Stripe Customer Portal integration

### Phase 5: Testing & Validation (1 day)
- Unit tests (80%+ coverage)
- Integration tests with Stripe test mode
- Webhook testing with Stripe CLI
- Manual UAT with test cards

---

## Dependencies

### Blocks
- **F048 (Tier Implementation)**: Needs `subscriptions.tier` field to enforce feature gates
- **F049 (Usage Tracking)**: Needs `usage_records` table for minute consumption logic

### Blocked By
- None (F047 is foundational for monetization)

### External Dependencies
- **Stripe Account**: Required before UAT (not needed for implementation)
- **Stripe Webhook Endpoint**: Public URL for webhook delivery (use ngrok for local dev)

---

## Rollback Procedures

### If F047 Deployment Fails in Production

**Scenario 1: Database Migration Fails**
```bash
# Rollback migration
alembic downgrade -1

# Verify rollback
psql -c "SELECT * FROM alembic_version;"
```

**Scenario 2: Webhook Processing Broken**
- **Symptoms**: Subscriptions stuck in "incomplete" status
- **Action**: Disable webhook endpoint in Stripe dashboard
- **Recovery**: Fix code, redeploy, re-enable webhooks, manually replay missed events

**Scenario 3: Payment Processing Errors**
- **Symptoms**: Users can't subscribe, payment failures
- **Action**: Revert to previous deployment
- **Recovery**: Users retry subscription after fix

**Scenario 4: Data Corruption**
- **Symptoms**: Incorrect subscription states, duplicate invoices
- **Action**: Restore database backup, replay Stripe webhook events from Stripe dashboard

---

## Related Documents

- **DD-F047-Database.md** - Detailed schema, migrations, relationships
- **DD-F047-Backend.md** - API specs, webhook handlers, business logic
- **DD-F047-Frontend.md** - Components, pages, user flows
- **F047-Agent-Prompts.md** - AI agent prompts for implementation
- **docs/db_datamodel.md** - Update with 6 new tables (in same commit as migration)
- **docs/project_roadmap.md** - Update F047 status after design completion

---

## Open Questions

None - all design decisions finalized based on user requirements and technical recommendations.

---

**Document Version**: 1.0
**Last Updated**: 2025-11-18
**Review Status**: Pending User Approval
**Next Steps**: Create detailed design documents (Database, Backend, Frontend) and agent prompts
