# Design Document: F047-Part1 - Stripe Integration: Database Schema & Models

**Feature ID**: F047-Part1
**Feature Name**: Stripe Integration - Database Schema & Models
**Priority**: HIGH
**Effort Estimate**: Medium (2-3 days)
**Dependencies**: None (foundational)
**Phase**: 4 - Payments & Monetization
**Created**: 2025-11-09
**Status**: Ready for Implementation

---

## 1. Overview

### 1.1 Purpose

Establish the complete database foundation for Stripe payment integration including subscription management, payment methods, invoicing, usage tracking, and webhook event logging.

### 1.2 Problem Statement

**Current State**:
- PodForger has NO payment processing capability
- Users cannot subscribe to paid plans
- No usage tracking for quota enforcement
- No billing history or invoice management
- Revenue generation blocked

**Consequences**:
- Cannot monetize the platform
- Free tier only (unsustainable)
- No quota enforcement → resource abuse risk
- Cannot launch Phase 4 features

### 1.3 Goals

**Primary Goals**:
- Create complete database schema for Stripe integration
- Implement SQLAlchemy models with proper relationships
- Initialize Stripe SDK with secure configuration
- Seed 3 subscription tiers (Free, Pro, Business)
- Achieve 85%+ test coverage for all models

**Secondary Goals**:
- Support subscription lifecycle (create, upgrade, downgrade, cancel)
- Track payment methods with default selection
- Store invoice history for user access
- Log all Stripe webhook events for audit trail
- Enable usage-based billing foundation

### 1.4 Non-Goals

- **Business logic implementation** (Part 2 - Services)
- **API endpoint creation** (Part 3 - APIs)
- **Frontend UI** (Part 4 - Frontend)
- **Webhook handlers** (Part 3 - implemented in services)
- **Stripe Checkout integration** (Part 3-4)

### 1.5 Success Criteria

✅ 6 database tables created via Alembic migration
✅ 6 SQLAlchemy models implemented with relationships
✅ Stripe SDK initialized with API key management
✅ 3 subscription plans seeded (Free, Pro, Business)
✅ All models have proper constraints and indexes
✅ Foreign key relationships with CASCADE/SET NULL defined
✅ JSONB fields for flexible metadata storage
✅ 85%+ test coverage for models and configuration
✅ Migration is idempotent and reversible
✅ Documentation updated (db_datamodel.md)

---

## 2. Database Changes

### 2.1 New Tables

#### Table: `subscription_plans`

**Purpose**: Define available subscription tiers with Stripe price mappings.

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| plan_id | INTEGER (PK) | NO | auto | Primary key |
| stripe_price_id_monthly | VARCHAR(100) | YES | NULL | Stripe Price ID for monthly billing |
| stripe_price_id_annual | VARCHAR(100) | YES | NULL | Stripe Price ID for annual billing |
| name | VARCHAR(50) | NO | - | Plan name (Free, Pro, Business) |
| display_name | VARCHAR(100) | NO | - | User-facing plan name |
| description | TEXT | YES | NULL | Plan description |
| features | JSONB | NO | {} | Feature list (JSON array) |
| monthly_price_cents | INTEGER | NO | 0 | Monthly price in cents (USD) |
| annual_price_cents | INTEGER | NO | 0 | Annual price in cents (USD) |
| max_podcasts | INTEGER | YES | NULL | Max podcasts allowed (NULL = unlimited) |
| max_episodes_per_month | INTEGER | YES | NULL | Max episodes per month (NULL = unlimited) |
| max_minutes_per_month | INTEGER | YES | NULL | Max audio minutes per month (NULL = unlimited) |
| is_active | BOOLEAN | NO | true | Whether plan is available for signup |
| display_order | INTEGER | NO | 0 | Display order on pricing page |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- PRIMARY KEY: `pk_subscription_plans` on (plan_id)
- UNIQUE: `uq_subscription_plans_name` on (name)
- INDEX: `idx_subscription_plans_active_order` on (is_active, display_order)

**Constraints**:
- CHECK: `ck_subscription_plans_name` - name IN ('free', 'pro', 'business')
- CHECK: `ck_subscription_plans_prices` - monthly_price_cents >= 0 AND annual_price_cents >= 0

**Referenced By**:
- `subscriptions` (plan_id)

---

#### Table: `subscriptions`

**Purpose**: Track user subscriptions with Stripe sync.

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| subscription_id | INTEGER (PK) | NO | auto | Primary key |
| user_id | INTEGER (FK) | NO | - | Foreign key to users |
| plan_id | INTEGER (FK) | NO | - | Foreign key to subscription_plans |
| stripe_subscription_id | VARCHAR(100) | YES | NULL | Stripe Subscription ID (NULL for free plan) |
| stripe_customer_id | VARCHAR(100) | YES | NULL | Stripe Customer ID |
| status | VARCHAR(20) | NO | 'active' | Subscription status |
| billing_cycle | VARCHAR(20) | NO | 'monthly' | monthly or annual |
| current_period_start | TIMESTAMP WITH TIME ZONE | YES | NULL | Current billing period start |
| current_period_end | TIMESTAMP WITH TIME ZONE | YES | NULL | Current billing period end |
| cancel_at_period_end | BOOLEAN | NO | false | Whether subscription will cancel at period end |
| canceled_at | TIMESTAMP WITH TIME ZONE | YES | NULL | When subscription was canceled |
| trial_start | TIMESTAMP WITH TIME ZONE | YES | NULL | Trial period start |
| trial_end | TIMESTAMP WITH TIME ZONE | YES | NULL | Trial period end |
| metadata | JSONB | YES | {} | Additional metadata from Stripe |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- PRIMARY KEY: `pk_subscriptions` on (subscription_id)
- UNIQUE: `uq_subscriptions_stripe_subscription_id` on (stripe_subscription_id) WHERE stripe_subscription_id IS NOT NULL
- UNIQUE: `uq_subscriptions_user_active` on (user_id) WHERE status IN ('active', 'trialing')
- INDEX: `idx_subscriptions_user_id` on (user_id)
- INDEX: `idx_subscriptions_status` on (status)

**Constraints**:
- CHECK: `ck_subscriptions_status` - status IN ('active', 'trialing', 'past_due', 'canceled', 'unpaid', 'incomplete', 'incomplete_expired')
- CHECK: `ck_subscriptions_billing_cycle` - billing_cycle IN ('monthly', 'annual')

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE
- plan_id → subscription_plans(plan_id) ON DELETE RESTRICT

**Referenced By**:
- `invoices` (subscription_id)
- `usage_records` (subscription_id)

---

#### Table: `payment_methods`

**Purpose**: Store user payment methods (credit cards) with Stripe sync.

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| payment_method_id | INTEGER (PK) | NO | auto | Primary key |
| user_id | INTEGER (FK) | NO | - | Foreign key to users |
| stripe_payment_method_id | VARCHAR(100) | NO | - | Stripe PaymentMethod ID |
| type | VARCHAR(20) | NO | 'card' | Payment method type |
| card_brand | VARCHAR(20) | YES | NULL | Card brand (visa, mastercard, etc.) |
| card_last4 | VARCHAR(4) | YES | NULL | Last 4 digits of card number |
| card_exp_month | INTEGER | YES | NULL | Card expiration month (1-12) |
| card_exp_year | INTEGER | YES | NULL | Card expiration year (YYYY) |
| is_default | BOOLEAN | NO | false | Whether this is the default payment method |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- PRIMARY KEY: `pk_payment_methods` on (payment_method_id)
- UNIQUE: `uq_payment_methods_stripe_pm_id` on (stripe_payment_method_id)
- INDEX: `idx_payment_methods_user_id` on (user_id)
- PARTIAL UNIQUE: `uq_payment_methods_user_default` on (user_id) WHERE is_default = true

**Constraints**:
- CHECK: `ck_payment_methods_type` - type IN ('card', 'bank_account', 'other')
- CHECK: `ck_payment_methods_exp_month` - card_exp_month >= 1 AND card_exp_month <= 12
- CHECK: `ck_payment_methods_exp_year` - card_exp_year >= 2024 AND card_exp_year <= 2100

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE

---

#### Table: `invoices`

**Purpose**: Store invoice records synced from Stripe.

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| invoice_id | INTEGER (PK) | NO | auto | Primary key |
| subscription_id | INTEGER (FK) | NO | - | Foreign key to subscriptions |
| stripe_invoice_id | VARCHAR(100) | NO | - | Stripe Invoice ID |
| invoice_number | VARCHAR(50) | YES | NULL | Invoice number (e.g., INV-2024-001) |
| amount_due | INTEGER | NO | 0 | Amount due in cents |
| amount_paid | INTEGER | NO | 0 | Amount paid in cents |
| currency | VARCHAR(3) | NO | 'usd' | Currency code (ISO 4217) |
| status | VARCHAR(20) | NO | 'draft' | Invoice status |
| hosted_invoice_url | TEXT | YES | NULL | Stripe-hosted invoice URL |
| invoice_pdf | TEXT | YES | NULL | PDF download URL |
| period_start | TIMESTAMP WITH TIME ZONE | YES | NULL | Billing period start |
| period_end | TIMESTAMP WITH TIME ZONE | YES | NULL | Billing period end |
| paid_at | TIMESTAMP WITH TIME ZONE | YES | NULL | Payment timestamp |
| due_date | TIMESTAMP WITH TIME ZONE | YES | NULL | Invoice due date |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- PRIMARY KEY: `pk_invoices` on (invoice_id)
- UNIQUE: `uq_invoices_stripe_invoice_id` on (stripe_invoice_id)
- INDEX: `idx_invoices_subscription_id` on (subscription_id)
- INDEX: `idx_invoices_status` on (status)

**Constraints**:
- CHECK: `ck_invoices_status` - status IN ('draft', 'open', 'paid', 'void', 'uncollectible')
- CHECK: `ck_invoices_amounts` - amount_due >= 0 AND amount_paid >= 0 AND amount_paid <= amount_due

**Foreign Keys**:
- subscription_id → subscriptions(subscription_id) ON DELETE CASCADE

---

#### Table: `usage_records`

**Purpose**: Track usage for quota enforcement and metered billing.

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| usage_record_id | INTEGER (PK) | NO | auto | Primary key |
| subscription_id | INTEGER (FK) | NO | - | Foreign key to subscriptions |
| user_id | INTEGER (FK) | NO | - | Foreign key to users |
| resource_type | VARCHAR(50) | NO | - | Resource type (podcast, episode, minutes) |
| quantity | INTEGER | NO | 1 | Quantity used |
| timestamp | TIMESTAMP WITH TIME ZONE | NO | now() | When usage occurred |
| metadata | JSONB | YES | {} | Additional context (podcast_id, episode_id, etc.) |
| synced_to_stripe | BOOLEAN | NO | false | Whether usage was reported to Stripe |
| synced_at | TIMESTAMP WITH TIME ZONE | YES | NULL | When usage was synced to Stripe |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Creation timestamp |

**Indexes**:
- PRIMARY KEY: `pk_usage_records` on (usage_record_id)
- INDEX: `idx_usage_records_subscription_id` on (subscription_id)
- INDEX: `idx_usage_records_user_id` on (user_id)
- INDEX: `idx_usage_records_timestamp` on (timestamp)
- INDEX: `idx_usage_records_resource_type` on (resource_type)

**Constraints**:
- CHECK: `ck_usage_records_resource_type` - resource_type IN ('podcast_created', 'episode_generated', 'audio_minutes')
- CHECK: `ck_usage_records_quantity` - quantity > 0

**Foreign Keys**:
- subscription_id → subscriptions(subscription_id) ON DELETE CASCADE
- user_id → users(user_id) ON DELETE CASCADE

---

#### Table: `stripe_webhook_events`

**Purpose**: Log all Stripe webhook events for audit and debugging.

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| event_id | INTEGER (PK) | NO | auto | Primary key |
| stripe_event_id | VARCHAR(100) | NO | - | Stripe Event ID |
| event_type | VARCHAR(100) | NO | - | Event type (customer.subscription.created, etc.) |
| api_version | VARCHAR(20) | YES | NULL | Stripe API version |
| data | JSONB | NO | {} | Full event data payload |
| processed | BOOLEAN | NO | false | Whether event has been processed |
| processed_at | TIMESTAMP WITH TIME ZONE | YES | NULL | When event was processed |
| error_message | TEXT | YES | NULL | Error message if processing failed |
| retry_count | INTEGER | NO | 0 | Number of processing retry attempts |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Creation timestamp |

**Indexes**:
- PRIMARY KEY: `pk_stripe_webhook_events` on (event_id)
- UNIQUE: `uq_stripe_webhook_events_stripe_event_id` on (stripe_event_id)
- INDEX: `idx_stripe_webhook_events_type` on (event_type)
- INDEX: `idx_stripe_webhook_events_processed` on (processed)

**Constraints**:
- CHECK: `ck_stripe_webhook_events_retry_count` - retry_count >= 0 AND retry_count <= 5

---

### 2.2 Modified Tables

**No existing tables modified** in Part 1.

### 2.3 Seed Data

#### Subscription Plans Seed Data

**File**: `backend/app/seeds/subscription_plans_seed.py`

```python
SUBSCRIPTION_PLANS = [
    {
        "name": "free",
        "display_name": "Free",
        "description": "Perfect for trying out PodForger",
        "features": [
            "1 podcast",
            "5 episodes per month",
            "Up to 15 minutes per episode",
            "Standard voices",
            "Community support"
        ],
        "monthly_price_cents": 0,
        "annual_price_cents": 0,
        "max_podcasts": 1,
        "max_episodes_per_month": 5,
        "max_minutes_per_month": 75,  # 5 episodes × 15 min
        "is_active": True,
        "display_order": 1,
        "stripe_price_id_monthly": None,
        "stripe_price_id_annual": None
    },
    {
        "name": "pro",
        "display_name": "Pro",
        "description": "For serious podcasters",
        "features": [
            "5 podcasts",
            "50 episodes per month",
            "Up to 30 minutes per episode",
            "Premium voices",
            "Priority support",
            "Custom scheduling",
            "Analytics dashboard"
        ],
        "monthly_price_cents": 2900,  # $29/month
        "annual_price_cents": 29000,  # $290/year (17% discount)
        "max_podcasts": 5,
        "max_episodes_per_month": 50,
        "max_minutes_per_month": 1500,  # 50 episodes × 30 min
        "is_active": True,
        "display_order": 2,
        "stripe_price_id_monthly": "price_pro_monthly",  # Replace with real Stripe Price ID
        "stripe_price_id_annual": "price_pro_annual"    # Replace with real Stripe Price ID
    },
    {
        "name": "business",
        "display_name": "Business",
        "description": "For agencies and power users",
        "features": [
            "Unlimited podcasts",
            "Unlimited episodes",
            "Up to 60 minutes per episode",
            "All premium voices",
            "Priority support",
            "Custom scheduling",
            "Advanced analytics",
            "API access",
            "White-label option"
        ],
        "monthly_price_cents": 9900,   # $99/month
        "annual_price_cents": 99000,   # $990/year (17% discount)
        "max_podcasts": None,  # Unlimited
        "max_episodes_per_month": None,  # Unlimited
        "max_minutes_per_month": None,  # Unlimited (but 60 min per episode max)
        "is_active": True,
        "display_order": 3,
        "stripe_price_id_monthly": "price_business_monthly",  # Replace with real Stripe Price ID
        "stripe_price_id_annual": "price_business_annual"    # Replace with real Stripe Price ID
    }
]
```

### 2.4 Migration Required

**Yes** - Alembic migration required.

**Migration File**: `backend/alembic/versions/YYYY_MM_DD_HHMM_f047_part1_stripe_tables.py`

**Migration Tasks**:
1. Create all 6 tables with proper column types
2. Create all primary keys
3. Create all foreign keys with CASCADE/RESTRICT
4. Create all unique constraints
5. Create all check constraints
6. Create all indexes (including partial indexes)
7. Create downgrade() for rollback

**Idempotency**: Migration uses `IF NOT EXISTS` for table creation.

---

## 3. SQLAlchemy Models

### 3.1 Model: `SubscriptionPlan`

**File**: `backend/app/models/subscription_plan.py`

```python
from sqlalchemy import Column, Integer, String, Text, Boolean, TIMESTAMP, CheckConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from app.core.database import Base

class SubscriptionPlan(Base):
    __tablename__ = "subscription_plans"

    plan_id = Column(Integer, primary_key=True)
    stripe_price_id_monthly = Column(String(100), nullable=True)
    stripe_price_id_annual = Column(String(100), nullable=True)
    name = Column(String(50), nullable=False, unique=True)
    display_name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    features = Column(JSONB, nullable=False, default={})
    monthly_price_cents = Column(Integer, nullable=False, default=0)
    annual_price_cents = Column(Integer, nullable=False, default=0)
    max_podcasts = Column(Integer, nullable=True)
    max_episodes_per_month = Column(Integer, nullable=True)
    max_minutes_per_month = Column(Integer, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    display_order = Column(Integer, nullable=False, default=0)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default="now()")
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default="now()", onupdate="now()")

    # Relationships
    subscriptions = relationship("Subscription", back_populates="plan")

    # Constraints
    __table_args__ = (
        CheckConstraint("name IN ('free', 'pro', 'business')", name="ck_subscription_plans_name"),
        CheckConstraint("monthly_price_cents >= 0 AND annual_price_cents >= 0", name="ck_subscription_plans_prices"),
    )

    # Properties
    @property
    def is_free(self) -> bool:
        return self.name == "free"

    @property
    def monthly_price_usd(self) -> float:
        return self.monthly_price_cents / 100.0

    @property
    def annual_price_usd(self) -> float:
        return self.annual_price_cents / 100.0

    @property
    def annual_savings_usd(self) -> float:
        """Calculate annual savings vs monthly billing."""
        monthly_annual_cost = self.monthly_price_cents * 12
        return (monthly_annual_cost - self.annual_price_cents) / 100.0
```

### 3.2 Model: `Subscription`

**File**: `backend/app/models/subscription.py`

```python
from sqlalchemy import Column, Integer, String, Boolean, TIMESTAMP, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

class Subscription(Base):
    __tablename__ = "subscriptions"

    subscription_id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    plan_id = Column(Integer, ForeignKey("subscription_plans.plan_id", ondelete="RESTRICT"), nullable=False)
    stripe_subscription_id = Column(String(100), nullable=True, unique=True)
    stripe_customer_id = Column(String(100), nullable=True)
    status = Column(String(20), nullable=False, default="active")
    billing_cycle = Column(String(20), nullable=False, default="monthly")
    current_period_start = Column(TIMESTAMP(timezone=True), nullable=True)
    current_period_end = Column(TIMESTAMP(timezone=True), nullable=True)
    cancel_at_period_end = Column(Boolean, nullable=False, default=False)
    canceled_at = Column(TIMESTAMP(timezone=True), nullable=True)
    trial_start = Column(TIMESTAMP(timezone=True), nullable=True)
    trial_end = Column(TIMESTAMP(timezone=True), nullable=True)
    metadata = Column(JSONB, nullable=True, default={})
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default="now()")
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default="now()", onupdate="now()")

    # Relationships
    user = relationship("User", back_populates="subscriptions")
    plan = relationship("SubscriptionPlan", back_populates="subscriptions")
    invoices = relationship("Invoice", back_populates="subscription", cascade="all, delete-orphan")
    usage_records = relationship("UsageRecord", back_populates="subscription", cascade="all, delete-orphan")

    # Constraints
    __table_args__ = (
        CheckConstraint("status IN ('active', 'trialing', 'past_due', 'canceled', 'unpaid', 'incomplete', 'incomplete_expired')", name="ck_subscriptions_status"),
        CheckConstraint("billing_cycle IN ('monthly', 'annual')", name="ck_subscriptions_billing_cycle"),
    )

    # Properties
    @property
    def is_active(self) -> bool:
        return self.status in ("active", "trialing")

    @property
    def is_trialing(self) -> bool:
        if self.status != "trialing":
            return False
        if not self.trial_end:
            return False
        return datetime.now(timezone.utc) < self.trial_end

    @property
    def is_canceled(self) -> bool:
        return self.status == "canceled" or self.cancel_at_period_end

    @property
    def days_until_renewal(self) -> int:
        if not self.current_period_end:
            return 0
        delta = self.current_period_end - datetime.now(timezone.utc)
        return max(0, delta.days)
```

### 3.3 Model: `PaymentMethod`

**File**: `backend/app/models/payment_method.py`

```python
from sqlalchemy import Column, Integer, String, Boolean, TIMESTAMP, ForeignKey, CheckConstraint
from sqlalchemy.orm import relationship
from app.core.database import Base

class PaymentMethod(Base):
    __tablename__ = "payment_methods"

    payment_method_id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    stripe_payment_method_id = Column(String(100), nullable=False, unique=True)
    type = Column(String(20), nullable=False, default="card")
    card_brand = Column(String(20), nullable=True)
    card_last4 = Column(String(4), nullable=True)
    card_exp_month = Column(Integer, nullable=True)
    card_exp_year = Column(Integer, nullable=True)
    is_default = Column(Boolean, nullable=False, default=False)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default="now()")
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default="now()", onupdate="now()")

    # Relationships
    user = relationship("User", back_populates="payment_methods")

    # Constraints
    __table_args__ = (
        CheckConstraint("type IN ('card', 'bank_account', 'other')", name="ck_payment_methods_type"),
        CheckConstraint("card_exp_month >= 1 AND card_exp_month <= 12", name="ck_payment_methods_exp_month"),
        CheckConstraint("card_exp_year >= 2024 AND card_exp_year <= 2100", name="ck_payment_methods_exp_year"),
    )

    # Properties
    @property
    def is_expired(self) -> bool:
        if not self.card_exp_month or not self.card_exp_year:
            return False
        from datetime import datetime
        now = datetime.now()
        if self.card_exp_year < now.year:
            return True
        if self.card_exp_year == now.year and self.card_exp_month < now.month:
            return True
        return False

    @property
    def display_name(self) -> str:
        if self.type == "card":
            return f"{self.card_brand or 'Card'} ****{self.card_last4}"
        return f"{self.type}"
```

### 3.4 Model: `Invoice`

**File**: `backend/app/models/invoice.py`

```python
from sqlalchemy import Column, Integer, String, Text, TIMESTAMP, ForeignKey, CheckConstraint
from sqlalchemy.orm import relationship
from app.core.database import Base

class Invoice(Base):
    __tablename__ = "invoices"

    invoice_id = Column(Integer, primary_key=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.subscription_id", ondelete="CASCADE"), nullable=False)
    stripe_invoice_id = Column(String(100), nullable=False, unique=True)
    invoice_number = Column(String(50), nullable=True)
    amount_due = Column(Integer, nullable=False, default=0)
    amount_paid = Column(Integer, nullable=False, default=0)
    currency = Column(String(3), nullable=False, default="usd")
    status = Column(String(20), nullable=False, default="draft")
    hosted_invoice_url = Column(Text, nullable=True)
    invoice_pdf = Column(Text, nullable=True)
    period_start = Column(TIMESTAMP(timezone=True), nullable=True)
    period_end = Column(TIMESTAMP(timezone=True), nullable=True)
    paid_at = Column(TIMESTAMP(timezone=True), nullable=True)
    due_date = Column(TIMESTAMP(timezone=True), nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default="now()")
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default="now()", onupdate="now()")

    # Relationships
    subscription = relationship("Subscription", back_populates="invoices")

    # Constraints
    __table_args__ = (
        CheckConstraint("status IN ('draft', 'open', 'paid', 'void', 'uncollectible')", name="ck_invoices_status"),
        CheckConstraint("amount_due >= 0 AND amount_paid >= 0 AND amount_paid <= amount_due", name="ck_invoices_amounts"),
    )

    # Properties
    @property
    def is_paid(self) -> bool:
        return self.status == "paid"

    @property
    def amount_due_usd(self) -> float:
        return self.amount_due / 100.0

    @property
    def amount_paid_usd(self) -> float:
        return self.amount_paid / 100.0
```

### 3.5 Model: `UsageRecord`

**File**: `backend/app/models/usage_record.py`

```python
from sqlalchemy import Column, Integer, String, Boolean, TIMESTAMP, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from app.core.database import Base

class UsageRecord(Base):
    __tablename__ = "usage_records"

    usage_record_id = Column(Integer, primary_key=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.subscription_id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    resource_type = Column(String(50), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    timestamp = Column(TIMESTAMP(timezone=True), nullable=False, server_default="now()")
    metadata = Column(JSONB, nullable=True, default={})
    synced_to_stripe = Column(Boolean, nullable=False, default=False)
    synced_at = Column(TIMESTAMP(timezone=True), nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default="now()")

    # Relationships
    subscription = relationship("Subscription", back_populates="usage_records")
    user = relationship("User", back_populates="usage_records")

    # Constraints
    __table_args__ = (
        CheckConstraint("resource_type IN ('podcast_created', 'episode_generated', 'audio_minutes')", name="ck_usage_records_resource_type"),
        CheckConstraint("quantity > 0", name="ck_usage_records_quantity"),
    )
```

### 3.6 Model: `StripeWebhookEvent`

**File**: `backend/app/models/stripe_webhook_event.py`

```python
from sqlalchemy import Column, Integer, String, Text, Boolean, TIMESTAMP, CheckConstraint
from sqlalchemy.dialects.postgresql import JSONB
from app.core.database import Base

class StripeWebhookEvent(Base):
    __tablename__ = "stripe_webhook_events"

    event_id = Column(Integer, primary_key=True)
    stripe_event_id = Column(String(100), nullable=False, unique=True)
    event_type = Column(String(100), nullable=False)
    api_version = Column(String(20), nullable=True)
    data = Column(JSONB, nullable=False, default={})
    processed = Column(Boolean, nullable=False, default=False)
    processed_at = Column(TIMESTAMP(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, nullable=False, default=0)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default="now()")

    # Constraints
    __table_args__ = (
        CheckConstraint("retry_count >= 0 AND retry_count <= 5", name="ck_stripe_webhook_events_retry_count"),
    )
```

---

## 4. Stripe SDK Configuration

### 4.1 Stripe Client Initialization

**File**: `backend/app/core/stripe_client.py`

```python
import stripe
from app.core.config import settings

def initialize_stripe():
    """Initialize Stripe SDK with API key from environment."""
    stripe.api_key = settings.STRIPE_SECRET_KEY
    stripe.api_version = "2024-11-20.acacia"  # Latest API version

def get_stripe_client():
    """Get initialized Stripe client (for dependency injection)."""
    if not stripe.api_key:
        initialize_stripe()
    return stripe
```

### 4.2 Configuration Updates

**File**: `backend/app/core/config.py`

**Add Stripe settings**:

```python
class Settings(BaseSettings):
    # ... existing settings ...

    # Stripe Configuration
    STRIPE_SECRET_KEY: str = Field(..., env="STRIPE_SECRET_KEY")
    STRIPE_PUBLISHABLE_KEY: str = Field(..., env="STRIPE_PUBLISHABLE_KEY")
    STRIPE_WEBHOOK_SECRET: str = Field(..., env="STRIPE_WEBHOOK_SECRET")

    # Stripe Price IDs (from Stripe Dashboard)
    STRIPE_PRICE_PRO_MONTHLY: str = Field("price_pro_monthly", env="STRIPE_PRICE_PRO_MONTHLY")
    STRIPE_PRICE_PRO_ANNUAL: str = Field("price_pro_annual", env="STRIPE_PRICE_PRO_ANNUAL")
    STRIPE_PRICE_BUSINESS_MONTHLY: str = Field("price_business_monthly", env="STRIPE_PRICE_BUSINESS_MONTHLY")
    STRIPE_PRICE_BUSINESS_ANNUAL: str = Field("price_business_annual", env="STRIPE_PRICE_BUSINESS_ANNUAL")

    class Config:
        env_file = ".env"
```

**Environment Variables** (`.env.example`):

```bash
# Stripe Configuration
STRIPE_SECRET_KEY=sk_test_...
STRIPE_PUBLISHABLE_KEY=pk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...

# Stripe Price IDs (replace with real IDs from Stripe Dashboard)
STRIPE_PRICE_PRO_MONTHLY=price_1234567890abcdef
STRIPE_PRICE_PRO_ANNUAL=price_abcdef1234567890
STRIPE_PRICE_BUSINESS_MONTHLY=price_fedcba0987654321
STRIPE_PRICE_BUSINESS_ANNUAL=price_1357924680fedcba
```

---

## 5. Pydantic Schemas

### 5.1 Subscription Plan Schemas

**File**: `backend/app/schemas/subscription_plan.py`

```python
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional

class SubscriptionPlanBase(BaseModel):
    name: str
    display_name: str
    description: Optional[str] = None
    features: List[str] = []
    monthly_price_cents: int = 0
    annual_price_cents: int = 0
    max_podcasts: Optional[int] = None
    max_episodes_per_month: Optional[int] = None
    max_minutes_per_month: Optional[int] = None

class SubscriptionPlanResponse(SubscriptionPlanBase):
    """Subscription plan response with camelCase aliases for frontend."""
    plan_id: int = Field(..., alias="planId")
    monthly_price_cents: int = Field(..., alias="monthlyPriceCents")
    annual_price_cents: int = Field(..., alias="annualPriceCents")
    max_podcasts: Optional[int] = Field(None, alias="maxPodcasts")
    max_episodes_per_month: Optional[int] = Field(None, alias="maxEpisodesPerMonth")
    max_minutes_per_month: Optional[int] = Field(None, alias="maxMinutesPerMonth")
    is_active: bool = Field(..., alias="isActive")
    display_order: int = Field(..., alias="displayOrder")

    # Computed fields
    monthly_price_usd: float = Field(..., alias="monthlyPriceUsd")
    annual_price_usd: float = Field(..., alias="annualPriceUsd")
    annual_savings_usd: float = Field(..., alias="annualSavingsUsd")
    is_free: bool = Field(..., alias="isFree")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

### 5.2 Subscription Schemas

**File**: `backend/app/schemas/subscription.py`

```python
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime

class SubscriptionResponse(BaseModel):
    """Subscription response with camelCase aliases."""
    subscription_id: int = Field(..., alias="subscriptionId")
    user_id: int = Field(..., alias="userId")
    plan_id: int = Field(..., alias="planId")
    status: str
    billing_cycle: str = Field(..., alias="billingCycle")
    current_period_start: Optional[datetime] = Field(None, alias="currentPeriodStart")
    current_period_end: Optional[datetime] = Field(None, alias="currentPeriodEnd")
    cancel_at_period_end: bool = Field(..., alias="cancelAtPeriodEnd")
    trial_end: Optional[datetime] = Field(None, alias="trialEnd")

    # Computed fields
    is_active: bool = Field(..., alias="isActive")
    is_trialing: bool = Field(..., alias="isTrialing")
    is_canceled: bool = Field(..., alias="isCanceled")
    days_until_renewal: int = Field(..., alias="daysUntilRenewal")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

---

## 6. Test Requirements

### 6.1 Test Coverage Target

**Target**: 85%+ test coverage for all models, configurations, and seed data.

### 6.2 Unit Tests

#### Test File: `tests/unit/models/test_subscription_plan.py`

**Test Cases** (12 tests):
1. `test_create_subscription_plan_with_all_fields`
2. `test_subscription_plan_free_tier_defaults`
3. `test_subscription_plan_is_free_property`
4. `test_subscription_plan_price_usd_conversion`
5. `test_subscription_plan_annual_savings_calculation`
6. `test_subscription_plan_unique_name_constraint`
7. `test_subscription_plan_invalid_name_check_constraint`
8. `test_subscription_plan_negative_price_check_constraint`
9. `test_subscription_plan_relationships`
10. `test_subscription_plan_features_jsonb_storage`
11. `test_subscription_plan_display_order`
12. `test_subscription_plan_timestamps`

#### Test File: `tests/unit/models/test_subscription.py`

**Test Cases** (18 tests):
1. `test_create_subscription_with_stripe_id`
2. `test_create_subscription_free_plan_no_stripe_id`
3. `test_subscription_status_values`
4. `test_subscription_is_active_property_active_status`
5. `test_subscription_is_active_property_trialing_status`
6. `test_subscription_is_active_property_canceled_status`
7. `test_subscription_is_trialing_property_during_trial`
8. `test_subscription_is_trialing_property_trial_expired`
9. `test_subscription_is_canceled_property`
10. `test_subscription_days_until_renewal_calculation`
11. `test_subscription_foreign_key_cascade_on_user_delete`
12. `test_subscription_foreign_key_restrict_on_plan_delete`
13. `test_subscription_unique_stripe_subscription_id`
14. `test_subscription_unique_active_subscription_per_user`
15. `test_subscription_metadata_jsonb_storage`
16. `test_subscription_billing_cycle_values`
17. `test_subscription_relationships`
18. `test_subscription_timestamps`

#### Test File: `tests/unit/models/test_payment_method.py`

**Test Cases** (10 tests):
1. `test_create_payment_method_card`
2. `test_payment_method_is_expired_property_expired_year`
3. `test_payment_method_is_expired_property_expired_month`
4. `test_payment_method_is_expired_property_not_expired`
5. `test_payment_method_display_name_card`
6. `test_payment_method_unique_stripe_payment_method_id`
7. `test_payment_method_unique_default_per_user`
8. `test_payment_method_exp_month_check_constraint`
9. `test_payment_method_exp_year_check_constraint`
10. `test_payment_method_foreign_key_cascade_on_user_delete`

#### Test File: `tests/unit/models/test_invoice.py`

**Test Cases** (10 tests):
1. `test_create_invoice`
2. `test_invoice_is_paid_property`
3. `test_invoice_amount_usd_conversion`
4. `test_invoice_status_check_constraint`
5. `test_invoice_amounts_check_constraint`
6. `test_invoice_unique_stripe_invoice_id`
7. `test_invoice_foreign_key_cascade_on_subscription_delete`
8. `test_invoice_relationships`
9. `test_invoice_timestamps`
10. `test_invoice_currency_default`

#### Test File: `tests/unit/models/test_usage_record.py`

**Test Cases** (8 tests):
1. `test_create_usage_record_podcast`
2. `test_create_usage_record_episode`
3. `test_create_usage_record_minutes`
4. `test_usage_record_resource_type_check_constraint`
5. `test_usage_record_quantity_check_constraint`
6. `test_usage_record_synced_to_stripe`
7. `test_usage_record_metadata_jsonb_storage`
8. `test_usage_record_relationships`

#### Test File: `tests/unit/models/test_stripe_webhook_event.py`

**Test Cases** (7 tests):
1. `test_create_webhook_event`
2. `test_webhook_event_unique_stripe_event_id`
3. `test_webhook_event_processed_flag`
4. `test_webhook_event_retry_count_check_constraint`
5. `test_webhook_event_data_jsonb_storage`
6. `test_webhook_event_error_message`
7. `test_webhook_event_timestamps`

#### Test File: `tests/unit/core/test_stripe_client.py`

**Test Cases** (5 tests):
1. `test_initialize_stripe_sets_api_key`
2. `test_initialize_stripe_sets_api_version`
3. `test_get_stripe_client_returns_stripe_module`
4. `test_get_stripe_client_initializes_if_not_set`
5. `test_stripe_configuration_from_env`

#### Test File: `tests/integration/test_subscription_plan_seed.py`

**Test Cases** (6 tests):
1. `test_seed_creates_all_three_plans`
2. `test_seed_free_plan_data`
3. `test_seed_pro_plan_data`
4. `test_seed_business_plan_data`
5. `test_seed_idempotency_no_duplicates`
6. `test_seed_plan_display_order`

### 6.3 Integration Tests

**Not required for Part 1** - Database and models are tested via unit tests.

### 6.4 E2E Tests

**Not applicable for Part 1** - No user-facing features.

---

## 7. Security Considerations

### 7.1 API Key Management

✅ **Stripe API keys stored in environment variables only**
- Never committed to git
- Never logged in plaintext
- Separate test/production keys

✅ **Webhook signature verification** (implemented in Part 3)

### 7.2 Data Protection

✅ **PCI Compliance**: PodForger does NOT store card numbers, CVVs, or full card data
- Only store last4, brand, expiration (safe tokenized data from Stripe)
- Full card data handled by Stripe.js (frontend) → Stripe servers directly

✅ **Subscription data integrity**:
- Foreign key constraints prevent orphaned records
- Check constraints enforce valid states
- Unique constraints prevent duplicate Stripe IDs

### 7.3 Input Validation

✅ **Database-level validation**:
- Check constraints on status, resource_type, etc.
- Positive amount constraints
- Valid date ranges

---

## 8. Performance Considerations

### 8.1 Database Indexes

✅ **Query optimization**:
- Index on `subscriptions.user_id` for fast user lookup
- Index on `subscriptions.status` for filtering active subscriptions
- Index on `usage_records.timestamp` for date range queries
- Partial unique index on `subscriptions.user_id WHERE status IN ('active', 'trialing')` for one active subscription per user

### 8.2 JSONB Performance

✅ **JSONB columns for flexible data**:
- `features` in subscription_plans (rarely queried, perfect for JSONB)
- `metadata` in subscriptions, usage_records (audit data)
- `data` in stripe_webhook_events (full webhook payload storage)

No GIN indexes needed initially (query patterns don't require JSONB searches).

---

## 9. Documentation Updates

### 9.1 Database Model Documentation

**File**: `docs/db_datamodel.md`

**Updates Required**:
1. Update table count in header (42 → 48 tables)
2. Add new section: "Payment & Billing Tables (6 tables)"
3. Document all 6 new tables with full field descriptions
4. Document foreign key relationships
5. Document Referenced By sections for users table

### 9.2 Architecture Documentation

**File**: `docs/architecture.md`

**Updates Required** (minimal for Part 1):
- Add note: "Stripe integration database layer complete (F047-Part1)"

---

## 10. Rollback Plan

### 10.1 Migration Rollback

```bash
# Rollback migration
alembic downgrade -1

# Verify rollback
psql -U podforger -d podforger -c "\dt subscription*"
```

### 10.2 Data Loss Impact

⚠️ **WARNING**: Downgrading will DELETE all data in the 6 Stripe tables:
- All subscription records
- All payment method records
- All invoice records
- All usage records
- All webhook event logs

**Mitigation**: Export data before rollback if needed:
```bash
pg_dump -U podforger -d podforger -t subscription_plans -t subscriptions -t payment_methods -t invoices -t usage_records -t stripe_webhook_events > stripe_backup.sql
```

---

## 11. Acceptance Criteria

**Definition of Done for Part 1**:

✅ All 6 database tables created via Alembic migration
✅ Migration tested: `alembic upgrade head` succeeds
✅ Migration rollback tested: `alembic downgrade -1` succeeds
✅ All 6 SQLAlchemy models implemented with properties
✅ Stripe SDK initialized in `stripe_client.py`
✅ Configuration updated with Stripe settings
✅ 3 subscription plans seeded successfully
✅ All unit tests pass (70+ tests)
✅ Test coverage ≥ 85% for models and config
✅ `docs/db_datamodel.md` updated with 6 new tables
✅ No linting errors (`ruff check` passes)
✅ No type errors (`mypy` passes)
✅ Code review PASSED (zero CRITICAL/HIGH issues)

---

## 12. Dependencies

### 12.1 Python Packages

**Add to `backend/requirements.txt`**:
```
stripe==8.0.0  # Stripe Python SDK
```

### 12.2 Existing Dependencies (no changes)

- `sqlalchemy[asyncio]>=2.0`
- `alembic>=1.13`
- `pydantic>=2.9`
- `asyncpg>=0.29`

---

## 13. Open Questions

**None** - Part 1 scope is clear and self-contained.

---

## 14. Future Enhancements (Out of Scope for Part 1)

- **Subscription management services** → Part 2
- **Billing API endpoints** → Part 3
- **Webhook event handlers** → Part 3
- **Frontend payment UI** → Part 4
- **Metered billing** → Future (if usage-based pricing needed)
- **Multi-currency support** → Future (start with USD only)
- **Dunning management** → Future (handle failed payments)

---

**Document Version**: 1.0
**Last Updated**: 2025-11-09
**Next Review**: After Part 1 implementation complete
**Owner**: Development Team
**Status**: Ready for Implementation
