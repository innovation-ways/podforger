# F047: Stripe Integration - Database Design

**Feature**: F047 Stripe Integration
**Document Type**: Database Schema Specification
**Target Audience**: Database Migration Agent
**Status**: Design Phase
**Created**: 2025-11-18

---

## Table of Contents

1. [Overview](#overview)
2. [Schema Summary](#schema-summary)
3. [Table Specifications](#table-specifications)
4. [Relationships](#relationships)
5. [Indexes](#indexes)
6. [Alembic Migration](#alembic-migration)
7. [Data Validation](#data-validation)
8. [Sample Queries](#sample-queries)
9. [Migration Rollback](#migration-rollback)

---

## Overview

F047 introduces **6 new tables** to support Stripe payment processing, subscription management, and a la carte minute purchases.

### Design Principles

1. **Stripe Reference Pattern**: Store Stripe IDs (e.g., `stripe_customer_id`, `stripe_subscription_id`) for API lookups
2. **Local Caching**: Store critical metadata locally for fast queries (don't rely on Stripe API for every query)
3. **Audit Trail**: Log all webhook events to `stripe_webhook_events` for debugging
4. **Idempotency**: Use `stripe_event_id` to prevent duplicate processing
5. **Soft Deletes**: Never hard delete financial records (use `status` or `deleted_at`)

### Table Count Update

After this migration:
- **Total Tables**: 18 + 6 = **24 tables**
- **Update Required**: `docs/db_datamodel.md` header (in same commit as migration)

---

## Schema Summary

| Table Name | Purpose | Row Estimate | Key Relationships |
|------------|---------|--------------|-------------------|
| `subscription_plans` | Pricing configuration (Free, Pro tiers) | 2-10 rows | Referenced by `subscriptions` |
| `subscriptions` | User subscription records | ~10K rows (1 per user) | `users`, `subscription_plans` |
| `payment_methods` | Stored payment methods | ~10K rows (1 per user) | `users` |
| `invoices` | Invoice metadata | ~100K rows (12/year per paid user) | `users`, `subscriptions` |
| `usage_records` | A la carte purchases and consumption | ~50K rows (purchases + consumption entries) | `users` |
| `stripe_webhook_events` | Webhook event log | ~500K rows (8+ events per subscription) | None (audit log) |

---

## Table Specifications

### 1. subscription_plans

**Purpose**: Define available subscription tiers with pricing configuration

**Schema**:
```sql
CREATE TABLE subscription_plans (
    -- Primary Key
    plan_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Plan Details
    name VARCHAR(50) NOT NULL UNIQUE,  -- 'free', 'pro'
    display_name VARCHAR(100) NOT NULL, -- 'Free Tier', 'Pro Tier'
    description TEXT,

    -- Pricing
    price_cents INTEGER NOT NULL DEFAULT 0,  -- $20.00 = 2000 cents
    currency VARCHAR(3) NOT NULL DEFAULT 'USD',  -- ISO 4217
    billing_interval VARCHAR(20) NOT NULL DEFAULT 'month',  -- 'month', 'year'

    -- Quota
    monthly_minutes INTEGER NOT NULL DEFAULT 0,  -- 10 (free), 60 (pro)

    -- Stripe Reference
    stripe_price_id VARCHAR(255),  -- 'price_xxxxx' from Stripe
    stripe_product_id VARCHAR(255),  -- 'prod_xxxxx' from Stripe

    -- Metadata
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Constraints
    CONSTRAINT price_non_negative CHECK (price_cents >= 0),
    CONSTRAINT minutes_non_negative CHECK (monthly_minutes >= 0),
    CONSTRAINT valid_currency CHECK (currency ~ '^[A-Z]{3}$'),
    CONSTRAINT valid_interval CHECK (billing_interval IN ('month', 'year'))
);

-- Indexes
CREATE INDEX idx_subscription_plans_name ON subscription_plans(name);
CREATE INDEX idx_subscription_plans_active ON subscription_plans(is_active);

-- Seed Data (inserted in migration)
INSERT INTO subscription_plans (name, display_name, description, price_cents, monthly_minutes)
VALUES
    ('free', 'Free Tier', 'Get started with 10 minutes per month', 0, 10),
    ('pro', 'Pro Tier', 'Power users with 60 minutes per month', 2000, 60);
```

**Notes**:
- `price_cents`: Stored in cents to avoid floating point errors ($20.00 = 2000)
- `stripe_price_id`: Created in Stripe dashboard, stored here for API calls
- `is_active`: Soft delete for plans (allows historical data to reference inactive plans)
- **Grandfathering**: When price changes, create NEW plan row with updated price, keep old plan for existing users

---

### 2. subscriptions

**Purpose**: Track user subscription state and Stripe references

**Schema**:
```sql
CREATE TABLE subscriptions (
    -- Primary Key
    subscription_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Foreign Keys
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    plan_id UUID NOT NULL REFERENCES subscription_plans(plan_id) ON DELETE RESTRICT,

    -- Stripe References
    stripe_subscription_id VARCHAR(255) UNIQUE,  -- 'sub_xxxxx'
    stripe_customer_id VARCHAR(255) NOT NULL,     -- 'cus_xxxxx'

    -- Subscription State
    status VARCHAR(50) NOT NULL DEFAULT 'active',  -- 'active', 'past_due', 'canceled', 'incomplete'
    tier VARCHAR(20) NOT NULL DEFAULT 'free',       -- 'free', 'pro' (denormalized for fast access)

    -- Billing Dates (Anniversary Billing)
    current_period_start TIMESTAMP WITH TIME ZONE NOT NULL,
    current_period_end TIMESTAMP WITH TIME ZONE NOT NULL,
    cancel_at_period_end BOOLEAN NOT NULL DEFAULT false,
    canceled_at TIMESTAMP WITH TIME ZONE,

    -- Grandfathered Pricing
    locked_price_cents INTEGER,  -- If set, user pays this price (not plan.price_cents)

    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Constraints
    CONSTRAINT valid_status CHECK (status IN ('active', 'past_due', 'canceled', 'incomplete', 'trialing', 'unpaid')),
    CONSTRAINT valid_tier CHECK (tier IN ('free', 'pro')),
    CONSTRAINT period_dates_valid CHECK (current_period_end > current_period_start)
);

-- Indexes
CREATE UNIQUE INDEX idx_subscriptions_user ON subscriptions(user_id);  -- One subscription per user
CREATE INDEX idx_subscriptions_stripe_customer ON subscriptions(stripe_customer_id);
CREATE INDEX idx_subscriptions_status ON subscriptions(status);
CREATE INDEX idx_subscriptions_period_end ON subscriptions(current_period_end);  -- For renewal queries
```

**Notes**:
- **One subscription per user**: Enforced by unique index on `user_id`
- `tier`: Denormalized from `plan_id` for fast access (updated by webhook)
- `current_period_start/end`: Anniversary billing (each user has unique cycle)
- `cancel_at_period_end`: True when user downgrades (retains access until period ends)
- `locked_price_cents`: For grandfathering (if null, use `subscription_plans.price_cents`)

**Status Values**:
- `active`: Subscription active, payment succeeded
- `past_due`: Payment failed, in grace period
- `canceled`: Subscription ended
- `incomplete`: Subscription created but first payment pending
- `trialing`: Free trial (future use)
- `unpaid`: Payment failed after grace period

---

### 3. payment_methods

**Purpose**: Store payment method metadata (NOT card details - Stripe handles that)

**Schema**:
```sql
CREATE TABLE payment_methods (
    -- Primary Key
    payment_method_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Foreign Key
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,

    -- Stripe Reference
    stripe_payment_method_id VARCHAR(255) NOT NULL UNIQUE,  -- 'pm_xxxxx'

    -- Card Metadata (for display, NOT full card details)
    card_brand VARCHAR(20),          -- 'visa', 'mastercard', 'amex'
    card_last4 VARCHAR(4),            -- '4242'
    card_exp_month INTEGER,           -- 12
    card_exp_year INTEGER,            -- 2025

    -- State
    is_default BOOLEAN NOT NULL DEFAULT false,
    is_active BOOLEAN NOT NULL DEFAULT true,

    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Constraints
    CONSTRAINT card_last4_format CHECK (card_last4 ~ '^\d{4}$'),
    CONSTRAINT exp_month_valid CHECK (card_exp_month BETWEEN 1 AND 12),
    CONSTRAINT exp_year_valid CHECK (card_exp_year >= 2025)
);

-- Indexes
CREATE INDEX idx_payment_methods_user ON payment_methods(user_id);
CREATE INDEX idx_payment_methods_default ON payment_methods(user_id, is_default) WHERE is_default = true;
CREATE INDEX idx_payment_methods_expiring ON payment_methods(card_exp_year, card_exp_month) WHERE is_active = true;  -- For expiration warnings
```

**Notes**:
- **PCI Compliance**: NEVER store full card numbers, CVV, or raw card data
- `card_*` fields: Metadata only (Stripe returns these for display purposes)
- `is_default`: One default payment method per user (enforced in application logic)
- `is_active`: Soft delete when payment method removed

---

### 4. invoices

**Purpose**: Store invoice metadata (Stripe reference for full details)

**Schema**:
```sql
CREATE TABLE invoices (
    -- Primary Key
    invoice_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Foreign Keys
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    subscription_id UUID REFERENCES subscriptions(subscription_id) ON DELETE SET NULL,  -- Null for a la carte purchases

    -- Stripe Reference
    stripe_invoice_id VARCHAR(255) NOT NULL UNIQUE,  -- 'in_xxxxx'

    -- Invoice Details
    invoice_type VARCHAR(20) NOT NULL DEFAULT 'subscription',  -- 'subscription', 'a_la_carte'
    amount_total_cents INTEGER NOT NULL,  -- Total after tax
    amount_subtotal_cents INTEGER NOT NULL,  -- Subtotal before tax
    amount_tax_cents INTEGER NOT NULL DEFAULT 0,
    currency VARCHAR(3) NOT NULL DEFAULT 'USD',

    -- Status
    status VARCHAR(50) NOT NULL DEFAULT 'draft',  -- 'draft', 'open', 'paid', 'void', 'uncollectible'

    -- Dates
    period_start TIMESTAMP WITH TIME ZONE,
    period_end TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    paid_at TIMESTAMP WITH TIME ZONE,

    -- Constraints
    CONSTRAINT valid_invoice_type CHECK (invoice_type IN ('subscription', 'a_la_carte')),
    CONSTRAINT valid_status CHECK (status IN ('draft', 'open', 'paid', 'void', 'uncollectible')),
    CONSTRAINT amount_non_negative CHECK (amount_total_cents >= 0)
);

-- Indexes
CREATE INDEX idx_invoices_user ON invoices(user_id);
CREATE INDEX idx_invoices_subscription ON invoices(subscription_id);
CREATE INDEX idx_invoices_status ON invoices(status);
CREATE INDEX idx_invoices_created ON invoices(created_at DESC);  -- For "recent invoices" queries
CREATE INDEX idx_invoices_paid ON invoices(paid_at DESC) WHERE paid_at IS NOT NULL;
```

**Notes**:
- `subscription_id`: Null for a la carte invoices
- `amount_*_cents`: Stored in cents to avoid floating point errors
- **PDF URLs**: NOT stored (expire after 30 days) - fetch on-demand from Stripe API
- **Line Items**: NOT stored (fetch from Stripe API when needed)

---

### 5. usage_records

**Purpose**: Track a la carte minute purchases and consumption (F049 will handle consumption logic)

**Schema**:
```sql
CREATE TABLE usage_records (
    -- Primary Key
    usage_record_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Foreign Keys
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    invoice_id UUID REFERENCES invoices(invoice_id) ON DELETE SET NULL,  -- Null if not purchased (e.g., monthly quota)

    -- Record Type
    record_type VARCHAR(20) NOT NULL,  -- 'purchase', 'consumption', 'monthly_quota'

    -- Minutes
    minutes INTEGER NOT NULL,  -- Positive for purchases/quota, negative for consumption

    -- Expiration (for a la carte purchases)
    expires_at TIMESTAMP WITH TIME ZONE,  -- NULL for monthly quota, NOW() + 12 months for purchases

    -- Consumption Tracking (for consumption records)
    episode_id UUID REFERENCES episodes(episode_id) ON DELETE SET NULL,  -- Which episode consumed these minutes

    -- Metadata
    description TEXT,  -- e.g., "Purchased 60 minutes", "Consumed by Episode #123"
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Constraints
    CONSTRAINT valid_record_type CHECK (record_type IN ('purchase', 'consumption', 'monthly_quota', 'expired')),
    CONSTRAINT consumption_negative CHECK (
        (record_type = 'consumption' AND minutes < 0) OR
        (record_type != 'consumption' AND minutes > 0)
    )
);

-- Indexes
CREATE INDEX idx_usage_records_user ON usage_records(user_id);
CREATE INDEX idx_usage_records_type ON usage_records(record_type);
CREATE INDEX idx_usage_records_expires ON usage_records(expires_at) WHERE expires_at IS NOT NULL;  -- For expiration cron
CREATE INDEX idx_usage_records_created ON usage_records(created_at DESC);
```

**Notes**:
- **Consumption Order (F049 logic)**: Monthly quota first, then oldest a la carte minutes (FIFO)
- `minutes`:
  - Positive for purchases and quota grants
  - Negative for consumption (e.g., `-15` minutes consumed)
- `expires_at`:
  - NULL for monthly quota (doesn't expire)
  - NOW() + 12 months for a la carte purchases
- `record_type = 'expired'`: Marked by daily cron job (soft delete)

**Usage Calculation (F049)**:
```sql
-- Total available minutes
SELECT SUM(minutes)
FROM usage_records
WHERE user_id = $1
  AND record_type IN ('purchase', 'monthly_quota', 'consumption')
  AND (expires_at IS NULL OR expires_at > NOW());
```

---

### 6. stripe_webhook_events

**Purpose**: Audit log for all Stripe webhook events (idempotency + debugging)

**Schema**:
```sql
CREATE TABLE stripe_webhook_events (
    -- Primary Key
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Stripe Event ID (for idempotency)
    stripe_event_id VARCHAR(255) NOT NULL UNIQUE,  -- 'evt_xxxxx'

    -- Event Details
    event_type VARCHAR(100) NOT NULL,  -- 'invoice.payment_succeeded', etc.
    api_version VARCHAR(20),           -- '2023-10-16'

    -- Payload
    payload JSONB NOT NULL,  -- Full event JSON from Stripe

    -- Processing State
    processed BOOLEAN NOT NULL DEFAULT false,
    processed_at TIMESTAMP WITH TIME ZONE,
    processing_error TEXT,  -- Error message if processing failed

    -- Metadata
    received_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Constraints
    CONSTRAINT processing_logic CHECK (
        (processed = true AND processed_at IS NOT NULL) OR
        (processed = false AND processed_at IS NULL)
    )
);

-- Indexes
CREATE UNIQUE INDEX idx_webhook_events_stripe_id ON stripe_webhook_events(stripe_event_id);  -- Idempotency
CREATE INDEX idx_webhook_events_type ON stripe_webhook_events(event_type);
CREATE INDEX idx_webhook_events_processed ON stripe_webhook_events(processed, received_at);
CREATE INDEX idx_webhook_events_received ON stripe_webhook_events(received_at DESC);  -- For recent events query
CREATE INDEX idx_webhook_events_error ON stripe_webhook_events(processing_error) WHERE processing_error IS NOT NULL;  -- Failed events
```

**Notes**:
- **Idempotency**: `stripe_event_id` unique constraint prevents duplicate processing
- `payload`: Full JSON for debugging (Stripe event structure)
- `processed`: False if processing failed (allows retry)
- **Retention**: Consider archiving events older than 90 days (cron job)

---

## Relationships

### Entity Relationship Diagram

```
users (existing)
  │
  ├──< subscriptions (1:1)
  │     │
  │     └──> subscription_plans (N:1)
  │
  ├──< payment_methods (1:N)
  │
  ├──< invoices (1:N)
  │     │
  │     └──> subscriptions (N:1, optional)
  │
  └──< usage_records (1:N)
        │
        └──> invoices (N:1, optional)
        └──> episodes (N:1, optional)

stripe_webhook_events (no foreign keys, audit log only)
```

### Relationship Details

1. **users ↔ subscriptions** (1:1)
   - Each user has exactly one subscription (enforced by unique index)
   - Subscription references user via `user_id`

2. **subscriptions → subscription_plans** (N:1)
   - Many subscriptions reference one plan
   - Plan cannot be deleted if subscriptions exist (`ON DELETE RESTRICT`)

3. **users ↔ payment_methods** (1:N)
   - User can have multiple payment methods (primary + backups)
   - Payment methods deleted when user deleted (`ON DELETE CASCADE`)

4. **users ↔ invoices** (1:N)
   - User has many invoices over time
   - Invoices deleted when user deleted (`ON DELETE CASCADE`)

5. **invoices → subscriptions** (N:1, optional)
   - Subscription invoices reference subscription
   - A la carte invoices have `subscription_id = NULL`

6. **users ↔ usage_records** (1:N)
   - User has many usage records (purchases + consumption)
   - Usage records deleted when user deleted (`ON DELETE CASCADE`)

7. **usage_records → invoices** (N:1, optional)
   - Purchase records reference invoice
   - Consumption records have `invoice_id = NULL`

8. **usage_records → episodes** (N:1, optional)
   - Consumption records reference episode
   - Purchase/quota records have `episode_id = NULL`

---

## Indexes

### Performance Optimization

**Query Pattern: "Get current user subscription"**
```sql
SELECT s.*, sp.*
FROM subscriptions s
JOIN subscription_plans sp ON s.plan_id = sp.plan_id
WHERE s.user_id = $1;
```
**Index**: `idx_subscriptions_user` (unique) - O(1) lookup

**Query Pattern: "List user invoices ordered by date"**
```sql
SELECT * FROM invoices WHERE user_id = $1 ORDER BY created_at DESC LIMIT 20;
```
**Index**: `idx_invoices_created` (DESC) - supports ORDER BY

**Query Pattern: "Find subscriptions expiring soon"**
```sql
SELECT * FROM subscriptions WHERE current_period_end < NOW() + INTERVAL '7 days';
```
**Index**: `idx_subscriptions_period_end` - range scan

**Query Pattern: "Check if webhook event already processed"**
```sql
SELECT processed FROM stripe_webhook_events WHERE stripe_event_id = $1;
```
**Index**: `idx_webhook_events_stripe_id` (unique) - O(1) idempotency check

**Query Pattern: "Find payment methods expiring soon"**
```sql
SELECT * FROM payment_methods
WHERE is_active = true
  AND card_exp_year = 2025
  AND card_exp_month < 3;
```
**Index**: `idx_payment_methods_expiring` (partial) - for email warnings

---

## Alembic Migration

### Migration File Structure

**Filename**: `backend/alembic/versions/YYYYMMDD_HHMM_add_stripe_integration_tables.py`

**Upgrade Function**:
```python
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

def upgrade() -> None:
    # 1. Create subscription_plans table
    op.create_table(
        'subscription_plans',
        sa.Column('plan_id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(50), nullable=False, unique=True),
        sa.Column('display_name', sa.String(100), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('price_cents', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('currency', sa.String(3), nullable=False, server_default=sa.text("'USD'")),
        sa.Column('billing_interval', sa.String(20), nullable=False, server_default=sa.text("'month'")),
        sa.Column('monthly_minutes', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('stripe_price_id', sa.String(255)),
        sa.Column('stripe_product_id', sa.String(255)),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.CheckConstraint('price_cents >= 0', name='price_non_negative'),
        sa.CheckConstraint('monthly_minutes >= 0', name='minutes_non_negative'),
        sa.CheckConstraint("currency ~ '^[A-Z]{3}$'", name='valid_currency'),
        sa.CheckConstraint("billing_interval IN ('month', 'year')", name='valid_interval')
    )
    op.create_index('idx_subscription_plans_name', 'subscription_plans', ['name'])
    op.create_index('idx_subscription_plans_active', 'subscription_plans', ['is_active'])

    # Seed data
    op.execute("""
        INSERT INTO subscription_plans (name, display_name, description, price_cents, monthly_minutes)
        VALUES
            ('free', 'Free Tier', 'Get started with 10 minutes per month', 0, 10),
            ('pro', 'Pro Tier', 'Power users with 60 minutes per month', 2000, 60);
    """)

    # 2. Create subscriptions table
    op.create_table(
        'subscriptions',
        sa.Column('subscription_id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False),
        sa.Column('plan_id', UUID(as_uuid=True), sa.ForeignKey('subscription_plans.plan_id', ondelete='RESTRICT'), nullable=False),
        sa.Column('stripe_subscription_id', sa.String(255), unique=True),
        sa.Column('stripe_customer_id', sa.String(255), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, server_default=sa.text("'active'")),
        sa.Column('tier', sa.String(20), nullable=False, server_default=sa.text("'free'")),
        sa.Column('current_period_start', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('current_period_end', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('cancel_at_period_end', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('canceled_at', sa.TIMESTAMP(timezone=True)),
        sa.Column('locked_price_cents', sa.Integer()),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.CheckConstraint("status IN ('active', 'past_due', 'canceled', 'incomplete', 'trialing', 'unpaid')", name='valid_status'),
        sa.CheckConstraint("tier IN ('free', 'pro')", name='valid_tier'),
        sa.CheckConstraint('current_period_end > current_period_start', name='period_dates_valid')
    )
    op.create_unique_index('idx_subscriptions_user', 'subscriptions', ['user_id'])
    op.create_index('idx_subscriptions_stripe_customer', 'subscriptions', ['stripe_customer_id'])
    op.create_index('idx_subscriptions_status', 'subscriptions', ['status'])
    op.create_index('idx_subscriptions_period_end', 'subscriptions', ['current_period_end'])

    # 3. Create payment_methods table
    op.create_table(
        'payment_methods',
        sa.Column('payment_method_id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False),
        sa.Column('stripe_payment_method_id', sa.String(255), nullable=False, unique=True),
        sa.Column('card_brand', sa.String(20)),
        sa.Column('card_last4', sa.String(4)),
        sa.Column('card_exp_month', sa.Integer()),
        sa.Column('card_exp_year', sa.Integer()),
        sa.Column('is_default', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.CheckConstraint("card_last4 ~ '^\\d{4}$'", name='card_last4_format'),
        sa.CheckConstraint('card_exp_month BETWEEN 1 AND 12', name='exp_month_valid'),
        sa.CheckConstraint('card_exp_year >= 2025', name='exp_year_valid')
    )
    op.create_index('idx_payment_methods_user', 'payment_methods', ['user_id'])
    op.create_index('idx_payment_methods_default', 'payment_methods', ['user_id', 'is_default'],
                    postgresql_where=sa.text('is_default = true'))
    op.create_index('idx_payment_methods_expiring', 'payment_methods', ['card_exp_year', 'card_exp_month'],
                    postgresql_where=sa.text('is_active = true'))

    # 4. Create invoices table
    op.create_table(
        'invoices',
        sa.Column('invoice_id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False),
        sa.Column('subscription_id', UUID(as_uuid=True), sa.ForeignKey('subscriptions.subscription_id', ondelete='SET NULL')),
        sa.Column('stripe_invoice_id', sa.String(255), nullable=False, unique=True),
        sa.Column('invoice_type', sa.String(20), nullable=False, server_default=sa.text("'subscription'")),
        sa.Column('amount_total_cents', sa.Integer(), nullable=False),
        sa.Column('amount_subtotal_cents', sa.Integer(), nullable=False),
        sa.Column('amount_tax_cents', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('currency', sa.String(3), nullable=False, server_default=sa.text("'USD'")),
        sa.Column('status', sa.String(50), nullable=False, server_default=sa.text("'draft'")),
        sa.Column('period_start', sa.TIMESTAMP(timezone=True)),
        sa.Column('period_end', sa.TIMESTAMP(timezone=True)),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('paid_at', sa.TIMESTAMP(timezone=True)),
        sa.CheckConstraint("invoice_type IN ('subscription', 'a_la_carte')", name='valid_invoice_type'),
        sa.CheckConstraint("status IN ('draft', 'open', 'paid', 'void', 'uncollectible')", name='valid_status'),
        sa.CheckConstraint('amount_total_cents >= 0', name='amount_non_negative')
    )
    op.create_index('idx_invoices_user', 'invoices', ['user_id'])
    op.create_index('idx_invoices_subscription', 'invoices', ['subscription_id'])
    op.create_index('idx_invoices_status', 'invoices', ['status'])
    op.create_index('idx_invoices_created', 'invoices', [sa.text('created_at DESC')])
    op.create_index('idx_invoices_paid', 'invoices', [sa.text('paid_at DESC')],
                    postgresql_where=sa.text('paid_at IS NOT NULL'))

    # 5. Create usage_records table
    op.create_table(
        'usage_records',
        sa.Column('usage_record_id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False),
        sa.Column('invoice_id', UUID(as_uuid=True), sa.ForeignKey('invoices.invoice_id', ondelete='SET NULL')),
        sa.Column('record_type', sa.String(20), nullable=False),
        sa.Column('minutes', sa.Integer(), nullable=False),
        sa.Column('expires_at', sa.TIMESTAMP(timezone=True)),
        sa.Column('episode_id', UUID(as_uuid=True), sa.ForeignKey('episodes.episode_id', ondelete='SET NULL')),
        sa.Column('description', sa.Text()),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.CheckConstraint("record_type IN ('purchase', 'consumption', 'monthly_quota', 'expired')", name='valid_record_type'),
        sa.CheckConstraint(
            "(record_type = 'consumption' AND minutes < 0) OR (record_type != 'consumption' AND minutes > 0)",
            name='consumption_negative'
        )
    )
    op.create_index('idx_usage_records_user', 'usage_records', ['user_id'])
    op.create_index('idx_usage_records_type', 'usage_records', ['record_type'])
    op.create_index('idx_usage_records_expires', 'usage_records', ['expires_at'],
                    postgresql_where=sa.text('expires_at IS NOT NULL'))
    op.create_index('idx_usage_records_created', 'usage_records', [sa.text('created_at DESC')])

    # 6. Create stripe_webhook_events table
    op.create_table(
        'stripe_webhook_events',
        sa.Column('event_id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('stripe_event_id', sa.String(255), nullable=False, unique=True),
        sa.Column('event_type', sa.String(100), nullable=False),
        sa.Column('api_version', sa.String(20)),
        sa.Column('payload', JSONB, nullable=False),
        sa.Column('processed', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('processed_at', sa.TIMESTAMP(timezone=True)),
        sa.Column('processing_error', sa.Text()),
        sa.Column('received_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.CheckConstraint(
            "(processed = true AND processed_at IS NOT NULL) OR (processed = false AND processed_at IS NULL)",
            name='processing_logic'
        )
    )
    op.create_unique_index('idx_webhook_events_stripe_id', 'stripe_webhook_events', ['stripe_event_id'])
    op.create_index('idx_webhook_events_type', 'stripe_webhook_events', ['event_type'])
    op.create_index('idx_webhook_events_processed', 'stripe_webhook_events', ['processed', 'received_at'])
    op.create_index('idx_webhook_events_received', 'stripe_webhook_events', [sa.text('received_at DESC')])
    op.create_index('idx_webhook_events_error', 'stripe_webhook_events', ['processing_error'],
                    postgresql_where=sa.text('processing_error IS NOT NULL'))

def downgrade() -> None:
    # Drop tables in reverse order (handle foreign key constraints)
    op.drop_table('stripe_webhook_events')
    op.drop_table('usage_records')
    op.drop_table('invoices')
    op.drop_table('payment_methods')
    op.drop_table('subscriptions')
    op.drop_table('subscription_plans')
```

**Migration Command**:
```bash
# Generate migration
alembic revision -m "Add Stripe integration tables"

# Apply migration
alembic upgrade head

# Verify
psql -c "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename;"
```

---

## Data Validation

### Application-Level Validation (Pydantic Schemas)

**Subscription Creation**:
```python
class SubscriptionCreate(BaseModel):
    plan_id: UUID
    payment_method_id: str  # Stripe payment method ID

    @validator('payment_method_id')
    def validate_stripe_pm(cls, v):
        if not v.startswith('pm_'):
            raise ValueError('Invalid Stripe payment method ID')
        return v
```

**A La Carte Purchase**:
```python
class MinutePurchase(BaseModel):
    minutes: int
    payment_method_id: str

    @validator('minutes')
    def validate_minimum(cls, v):
        if v < 10:
            raise ValueError('Minimum purchase is 10 minutes')
        return v
```

### Database-Level Validation (CHECK Constraints)

Already defined in schema above:
- `price_cents >= 0`
- `monthly_minutes >= 0`
- `currency ~ '^[A-Z]{3}$'`
- `current_period_end > current_period_start`
- `consumption_negative` (consumption records must have negative minutes)

---

## Sample Queries

### 1. Get User's Current Subscription with Plan Details

```sql
SELECT
    s.subscription_id,
    s.status,
    s.tier,
    s.current_period_start,
    s.current_period_end,
    s.cancel_at_period_end,
    sp.display_name,
    sp.price_cents,
    sp.monthly_minutes,
    COALESCE(s.locked_price_cents, sp.price_cents) AS effective_price_cents
FROM subscriptions s
JOIN subscription_plans sp ON s.plan_id = sp.plan_id
WHERE s.user_id = $1;
```

### 2. Get User's Available Minutes (F049 will use this)

```sql
SELECT
    SUM(minutes) AS total_minutes
FROM usage_records
WHERE user_id = $1
  AND record_type IN ('purchase', 'monthly_quota', 'consumption')
  AND (expires_at IS NULL OR expires_at > NOW());
```

### 3. List User's Recent Invoices

```sql
SELECT
    i.invoice_id,
    i.stripe_invoice_id,
    i.invoice_type,
    i.amount_total_cents,
    i.currency,
    i.status,
    i.created_at,
    i.paid_at,
    s.tier
FROM invoices i
LEFT JOIN subscriptions s ON i.subscription_id = s.subscription_id
WHERE i.user_id = $1
ORDER BY i.created_at DESC
LIMIT 20;
```

### 4. Find Subscriptions Expiring in Next 7 Days

```sql
SELECT
    s.subscription_id,
    s.user_id,
    u.email,
    s.current_period_end,
    s.tier
FROM subscriptions s
JOIN users u ON s.user_id = u.user_id
WHERE s.current_period_end BETWEEN NOW() AND NOW() + INTERVAL '7 days'
  AND s.status = 'active'
  AND s.cancel_at_period_end = false;
```

### 5. Find Payment Methods Expiring Soon

```sql
SELECT
    pm.payment_method_id,
    pm.user_id,
    u.email,
    pm.card_brand,
    pm.card_last4,
    pm.card_exp_month,
    pm.card_exp_year
FROM payment_methods pm
JOIN users u ON pm.user_id = u.user_id
WHERE pm.is_active = true
  AND pm.card_exp_year = EXTRACT(YEAR FROM NOW())
  AND pm.card_exp_month <= EXTRACT(MONTH FROM NOW()) + 1;
```

### 6. Get Unprocessed Webhook Events (for retry)

```sql
SELECT
    event_id,
    stripe_event_id,
    event_type,
    payload,
    received_at,
    processing_error
FROM stripe_webhook_events
WHERE processed = false
ORDER BY received_at ASC
LIMIT 100;
```

### 7. Calculate Monthly Recurring Revenue (MRR)

```sql
SELECT
    COUNT(*) AS active_subscriptions,
    SUM(COALESCE(s.locked_price_cents, sp.price_cents)) / 100.0 AS mrr_usd
FROM subscriptions s
JOIN subscription_plans sp ON s.plan_id = sp.plan_id
WHERE s.status = 'active'
  AND s.tier = 'pro';
```

### 8. Find A La Carte Minutes Expiring in 7 Days

```sql
SELECT
    ur.usage_record_id,
    ur.user_id,
    u.email,
    ur.minutes,
    ur.expires_at
FROM usage_records ur
JOIN users u ON ur.user_id = u.user_id
WHERE ur.record_type = 'purchase'
  AND ur.expires_at BETWEEN NOW() AND NOW() + INTERVAL '7 days';
```

---

## Migration Rollback

### Rollback Procedure

**Step 1: Verify Current Migration**
```bash
alembic current
```

**Step 2: Rollback Migration**
```bash
alembic downgrade -1
```

**Step 3: Verify Rollback**
```bash
psql -c "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename;"
# Should NOT show: subscription_plans, subscriptions, payment_methods, invoices, usage_records, stripe_webhook_events
```

**Step 4: Update `db_datamodel.md`**
- Revert table count to 18
- Remove F047 table descriptions

### Rollback Risks

1. **Data Loss**: If rollback happens after users have subscribed, subscription data is permanently lost
2. **Stripe Orphans**: Stripe may have subscription records with no corresponding database records
3. **Invoice References**: Invoices in Stripe dashboard won't match database

**Mitigation**:
- NEVER rollback in production after users have subscribed
- If absolutely necessary, export data first:
  ```bash
  pg_dump -t subscriptions -t invoices -t usage_records > f047_backup.sql
  ```

---

## Maintenance Queries

### Daily Cron Jobs

**1. Mark Expired A La Carte Minutes**
```sql
UPDATE usage_records
SET record_type = 'expired'
WHERE record_type = 'purchase'
  AND expires_at < NOW()
  AND expires_at IS NOT NULL;
```

**2. Send Expiration Warnings (7 days before)**
```sql
SELECT u.email, ur.minutes, ur.expires_at
FROM usage_records ur
JOIN users u ON ur.user_id = u.user_id
WHERE ur.record_type = 'purchase'
  AND ur.expires_at BETWEEN NOW() + INTERVAL '6 days' AND NOW() + INTERVAL '7 days';
```

**3. Archive Old Webhook Events (>90 days)**
```sql
-- Move to archive table (create separately)
INSERT INTO stripe_webhook_events_archive
SELECT * FROM stripe_webhook_events
WHERE received_at < NOW() - INTERVAL '90 days';

-- Delete from main table
DELETE FROM stripe_webhook_events
WHERE received_at < NOW() - INTERVAL '90 days';
```

---

## Testing Data

### Test Seed Data (for development)

```sql
-- Test user
INSERT INTO users (user_id, email, first_name, last_name)
VALUES ('550e8400-e29b-41d4-a716-446655440000', 'test@example.com', 'Test', 'User');

-- Test subscription (Free tier)
INSERT INTO subscriptions (
    subscription_id, user_id, plan_id, stripe_customer_id, status, tier,
    current_period_start, current_period_end
)
VALUES (
    '660e8400-e29b-41d4-a716-446655440000',
    '550e8400-e29b-41d4-a716-446655440000',
    (SELECT plan_id FROM subscription_plans WHERE name = 'free'),
    'cus_test123',
    'active',
    'free',
    NOW(),
    NOW() + INTERVAL '30 days'
);

-- Test usage record (monthly quota)
INSERT INTO usage_records (user_id, record_type, minutes, description)
VALUES (
    '550e8400-e29b-41d4-a716-446655440000',
    'monthly_quota',
    10,
    'Free tier monthly quota'
);

-- Test a la carte purchase
INSERT INTO usage_records (user_id, record_type, minutes, expires_at, description)
VALUES (
    '550e8400-e29b-41d4-a716-446655440000',
    'purchase',
    60,
    NOW() + INTERVAL '12 months',
    'Purchased 60 minutes'
);
```

---

## Database Agent Checklist

**Tasks for Database Agent**:
- [ ] Create Alembic migration file with all 6 tables
- [ ] Add all CHECK constraints as specified
- [ ] Add all indexes (unique, standard, partial)
- [ ] Seed `subscription_plans` with Free and Pro tiers
- [ ] Test migration: `alembic upgrade head`
- [ ] Test rollback: `alembic downgrade -1` then `alembic upgrade head`
- [ ] Verify all foreign keys created correctly
- [ ] Run sample queries to verify schema
- [ ] Update `docs/db_datamodel.md` with 6 new tables (in SAME commit)
- [ ] Update table count in `db_datamodel.md` header: 18 → 24

---

**Document Version**: 1.0
**Last Updated**: 2025-11-18
**Target Agent**: Database Migration Agent
**Next Document**: DD-F047-Backend.md (Backend Agent will use this)
