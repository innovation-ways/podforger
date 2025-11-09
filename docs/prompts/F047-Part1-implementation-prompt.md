# Implementation Prompt: F047-Part1 - Stripe Integration Database & Models

**Task**: Implement complete database schema, SQLAlchemy models, Stripe SDK initialization, and subscription plan seeding for Stripe payment integration.

**Design Document**: `docs/design/F047-Part1-Database-Models.md`

**Complexity**: Medium (2-3 days)

---

## Your Role

You are an AI Developer Agent implementing F047-Part1 following **strict TDD (Test-Driven Development)** discipline.

**CRITICAL REQUIREMENTS**:
1. **TDD MANDATORY**: Write tests BEFORE implementation (RED-GREEN-REFACTOR)
2. **85%+ test coverage** required for all new code
3. **NO TODOs, NO placeholders, NO stub functions** - complete implementation only
4. **Follow PodForger coding standards** (see CLAUDE.md)
5. **Security-first**: No API keys in code, proper constraints, input validation

---

## Implementation Workflow

### Phase 1: Setup & Database Migration (TDD)

#### Step 1: Create Alembic Migration (RED)

**File**: `backend/alembic/versions/YYYY_MM_DD_HHMM_f047_part1_stripe_tables.py`

**Tasks**:
1. Create migration file with descriptive name
2. Implement `upgrade()` function:
   - Create all 6 tables in correct dependency order
   - Add all primary keys, foreign keys, unique constraints
   - Add all check constraints
   - Add all indexes (including partial indexes)
3. Implement `downgrade()` function:
   - Drop all 6 tables in reverse order
4. Test migration:
   ```bash
   alembic upgrade head  # Should succeed
   alembic downgrade -1  # Should succeed
   alembic upgrade head  # Should succeed again (idempotent)
   ```

**Table Creation Order** (respect dependencies):
1. `subscription_plans` (no dependencies)
2. `subscriptions` (depends on users, subscription_plans)
3. `payment_methods` (depends on users)
4. `invoices` (depends on subscriptions)
5. `usage_records` (depends on subscriptions, users)
6. `stripe_webhook_events` (no dependencies)

**Example Migration Structure**:
```python
def upgrade() -> None:
    # 1. subscription_plans
    op.create_table(
        'subscription_plans',
        sa.Column('plan_id', sa.Integer(), nullable=False),
        sa.Column('stripe_price_id_monthly', sa.String(100), nullable=True),
        # ... all columns ...
        sa.PrimaryKeyConstraint('plan_id', name='pk_subscription_plans'),
        sa.UniqueConstraint('name', name='uq_subscription_plans_name'),
        sa.CheckConstraint("name IN ('free', 'pro', 'business')", name='ck_subscription_plans_name'),
        # ... all constraints ...
    )
    op.create_index('idx_subscription_plans_active_order', 'subscription_plans', ['is_active', 'display_order'])

    # 2-6. Repeat for other tables...

def downgrade() -> None:
    op.drop_table('stripe_webhook_events')
    op.drop_table('usage_records')
    op.drop_table('invoices')
    op.drop_table('payment_methods')
    op.drop_table('subscriptions')
    op.drop_table('subscription_plans')
```

**GREEN**: Migration runs successfully both ways.

---

### Phase 2: SQLAlchemy Models (TDD)

#### Step 2: Write Model Tests First (RED)

**File**: `tests/unit/models/test_subscription_plan.py`

**Write 12 failing tests** (see Design Doc section 6.2):
```python
import pytest
from backend.app.models.subscription_plan import SubscriptionPlan

class TestSubscriptionPlan:
    def test_create_subscription_plan_with_all_fields(self, test_db):
        """Should create subscription plan with all fields."""
        plan = SubscriptionPlan(
            name="pro",
            display_name="Pro",
            description="For serious podcasters",
            features=["5 podcasts", "50 episodes"],
            monthly_price_cents=2900,
            annual_price_cents=29000,
            max_podcasts=5,
            max_episodes_per_month=50,
            is_active=True,
            display_order=2
        )
        test_db.add(plan)
        test_db.commit()

        assert plan.plan_id is not None
        assert plan.name == "pro"
        assert plan.monthly_price_cents == 2900

    def test_subscription_plan_is_free_property(self, test_db):
        """Should return True for free plan."""
        plan = SubscriptionPlan(name="free", display_name="Free")
        assert plan.is_free is True

        plan2 = SubscriptionPlan(name="pro", display_name="Pro")
        assert plan2.is_free is False

    def test_subscription_plan_price_usd_conversion(self, test_db):
        """Should convert cents to USD."""
        plan = SubscriptionPlan(
            name="pro",
            display_name="Pro",
            monthly_price_cents=2900,
            annual_price_cents=29000
        )
        assert plan.monthly_price_usd == 29.00
        assert plan.annual_price_usd == 290.00

    # ... 9 more tests (see Design Doc)
```

**Repeat for other models**:
- `tests/unit/models/test_subscription.py` (18 tests)
- `tests/unit/models/test_payment_method.py` (10 tests)
- `tests/unit/models/test_invoice.py` (10 tests)
- `tests/unit/models/test_usage_record.py` (8 tests)
- `tests/unit/models/test_stripe_webhook_event.py` (7 tests)

**RED**: All tests fail (models don't exist yet).

#### Step 3: Implement Models (GREEN)

**Create model files**:
1. `backend/app/models/subscription_plan.py`
2. `backend/app/models/subscription.py`
3. `backend/app/models/payment_method.py`
4. `backend/app/models/invoice.py`
5. `backend/app/models/usage_record.py`
6. `backend/app/models/stripe_webhook_event.py`

**Implementation requirements**:
- Use exact column types from migration
- Add all relationships with proper `back_populates`
- Implement all properties (is_free, monthly_price_usd, etc.)
- Add all check constraints via `__table_args__`
- Use `server_default` for timestamps

**Example Model** (see Design Doc section 3.1 for complete code):
```python
from sqlalchemy import Column, Integer, String, Boolean, TIMESTAMP, CheckConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from app.core.database import Base

class SubscriptionPlan(Base):
    __tablename__ = "subscription_plans"

    plan_id = Column(Integer, primary_key=True)
    # ... all columns ...

    subscriptions = relationship("Subscription", back_populates="plan")

    __table_args__ = (
        CheckConstraint("name IN ('free', 'pro', 'business')"),
        CheckConstraint("monthly_price_cents >= 0 AND annual_price_cents >= 0"),
    )

    @property
    def is_free(self) -> bool:
        return self.name == "free"

    # ... more properties
```

**Update model imports**:

**File**: `backend/app/models/__init__.py`

```python
from .subscription_plan import SubscriptionPlan
from .subscription import Subscription
from .payment_method import PaymentMethod
from .invoice import Invoice
from .usage_record import UsageRecord
from .stripe_webhook_event import StripeWebhookEvent

__all__ = [
    "SubscriptionPlan",
    "Subscription",
    "PaymentMethod",
    "Invoice",
    "UsageRecord",
    "StripeWebhookEvent",
]
```

**Update User model relationships**:

**File**: `backend/app/models/user.py`

```python
# Add these relationships
subscriptions = relationship("Subscription", back_populates="user")
payment_methods = relationship("PaymentMethod", back_populates="user")
usage_records = relationship("UsageRecord", back_populates="user")
```

**GREEN**: All model tests pass.

---

### Phase 3: Stripe SDK Configuration (TDD)

#### Step 4: Write Configuration Tests (RED)

**File**: `tests/unit/core/test_stripe_client.py`

```python
import pytest
from unittest.mock import patch
from backend.app.core.stripe_client import initialize_stripe, get_stripe_client

class TestStripeClient:
    @patch('stripe.api_key', None)
    def test_initialize_stripe_sets_api_key(self):
        """Should set Stripe API key from settings."""
        with patch('app.core.config.settings.STRIPE_SECRET_KEY', 'sk_test_123'):
            initialize_stripe()
            import stripe
            assert stripe.api_key == 'sk_test_123'

    def test_initialize_stripe_sets_api_version(self):
        """Should set Stripe API version."""
        initialize_stripe()
        import stripe
        assert stripe.api_version == "2024-11-20.acacia"

    # ... 3 more tests
```

**RED**: Tests fail (stripe_client.py doesn't exist).

#### Step 5: Implement Stripe Client (GREEN)

**File**: `backend/app/core/stripe_client.py`

```python
import stripe
from app.core.config import settings

def initialize_stripe():
    """Initialize Stripe SDK with API key from environment."""
    stripe.api_key = settings.STRIPE_SECRET_KEY
    stripe.api_version = "2024-11-20.acacia"

def get_stripe_client():
    """Get initialized Stripe client."""
    if not stripe.api_key:
        initialize_stripe()
    return stripe
```

**File**: `backend/app/core/config.py` (add Stripe settings)

```python
class Settings(BaseSettings):
    # ... existing settings ...

    # Stripe Configuration
    STRIPE_SECRET_KEY: str = Field(..., env="STRIPE_SECRET_KEY")
    STRIPE_PUBLISHABLE_KEY: str = Field(..., env="STRIPE_PUBLISHABLE_KEY")
    STRIPE_WEBHOOK_SECRET: str = Field(..., env="STRIPE_WEBHOOK_SECRET")

    STRIPE_PRICE_PRO_MONTHLY: str = Field("price_pro_monthly", env="STRIPE_PRICE_PRO_MONTHLY")
    STRIPE_PRICE_PRO_ANNUAL: str = Field("price_pro_annual", env="STRIPE_PRICE_PRO_ANNUAL")
    STRIPE_PRICE_BUSINESS_MONTHLY: str = Field("price_business_monthly", env="STRIPE_PRICE_BUSINESS_MONTHLY")
    STRIPE_PRICE_BUSINESS_ANNUAL: str = Field("price_business_annual", env="STRIPE_PRICE_BUSINESS_ANNUAL")
```

**File**: `.env.example` (add Stripe variables)

```bash
# Stripe Configuration
STRIPE_SECRET_KEY=sk_test_51234567890abcdef
STRIPE_PUBLISHABLE_KEY=pk_test_51234567890abcdef
STRIPE_WEBHOOK_SECRET=whsec_1234567890abcdef

# Stripe Price IDs (get from Stripe Dashboard)
STRIPE_PRICE_PRO_MONTHLY=price_1234567890abcdef
STRIPE_PRICE_PRO_ANNUAL=price_abcdef1234567890
STRIPE_PRICE_BUSINESS_MONTHLY=price_fedcba0987654321
STRIPE_PRICE_BUSINESS_ANNUAL=price_1357924680fedcba
```

**GREEN**: All configuration tests pass.

---

### Phase 4: Subscription Plan Seeding (TDD)

#### Step 6: Write Seed Tests (RED)

**File**: `tests/integration/test_subscription_plan_seed.py`

```python
import pytest
from sqlalchemy import select
from backend.app.models.subscription_plan import SubscriptionPlan
from backend.app.seeds.subscription_plans_seed import seed_subscription_plans

class TestSubscriptionPlanSeed:
    @pytest.mark.asyncio
    async def test_seed_creates_all_three_plans(self, test_db):
        """Should create free, pro, and business plans."""
        await seed_subscription_plans(test_db)

        result = await test_db.execute(select(SubscriptionPlan))
        plans = result.scalars().all()

        assert len(plans) == 3
        plan_names = [p.name for p in plans]
        assert "free" in plan_names
        assert "pro" in plan_names
        assert "business" in plan_names

    @pytest.mark.asyncio
    async def test_seed_free_plan_data(self, test_db):
        """Should create free plan with correct data."""
        await seed_subscription_plans(test_db)

        result = await test_db.execute(
            select(SubscriptionPlan).where(SubscriptionPlan.name == "free")
        )
        plan = result.scalar_one()

        assert plan.display_name == "Free"
        assert plan.monthly_price_cents == 0
        assert plan.annual_price_cents == 0
        assert plan.max_podcasts == 1
        assert plan.max_episodes_per_month == 5
        assert plan.stripe_price_id_monthly is None

    # ... 4 more tests
```

**RED**: Tests fail (seed function doesn't exist).

#### Step 7: Implement Seed Function (GREEN)

**File**: `backend/app/seeds/subscription_plans_seed.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from backend.app.models.subscription_plan import SubscriptionPlan
from backend.app.core.config import settings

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
        "max_minutes_per_month": 75,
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
        "monthly_price_cents": 2900,
        "annual_price_cents": 29000,
        "max_podcasts": 5,
        "max_episodes_per_month": 50,
        "max_minutes_per_month": 1500,
        "is_active": True,
        "display_order": 2,
        "stripe_price_id_monthly": settings.STRIPE_PRICE_PRO_MONTHLY,
        "stripe_price_id_annual": settings.STRIPE_PRICE_PRO_ANNUAL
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
        "monthly_price_cents": 9900,
        "annual_price_cents": 99000,
        "max_podcasts": None,
        "max_episodes_per_month": None,
        "max_minutes_per_month": None,
        "is_active": True,
        "display_order": 3,
        "stripe_price_id_monthly": settings.STRIPE_PRICE_BUSINESS_MONTHLY,
        "stripe_price_id_annual": settings.STRIPE_PRICE_BUSINESS_ANNUAL
    }
]

async def seed_subscription_plans(db: AsyncSession) -> None:
    """Seed subscription plans (idempotent)."""
    for plan_data in SUBSCRIPTION_PLANS:
        # Check if plan exists
        result = await db.execute(
            select(SubscriptionPlan).where(SubscriptionPlan.name == plan_data["name"])
        )
        existing = result.scalar_one_or_none()

        if not existing:
            plan = SubscriptionPlan(**plan_data)
            db.add(plan)

    await db.commit()
```

**GREEN**: All seed tests pass.

---

### Phase 5: Pydantic Schemas (TDD)

#### Step 8: Write Schema Tests (RED)

**File**: `tests/unit/schemas/test_subscription_plan_schema.py`

```python
import pytest
from backend.app.schemas.subscription_plan import SubscriptionPlanResponse
from backend.app.models.subscription_plan import SubscriptionPlan

class TestSubscriptionPlanSchema:
    def test_subscription_plan_response_from_model(self, test_db):
        """Should serialize model to response with camelCase."""
        plan = SubscriptionPlan(
            plan_id=1,
            name="pro",
            display_name="Pro",
            monthly_price_cents=2900,
            annual_price_cents=29000,
            is_active=True,
            display_order=2
        )

        response = SubscriptionPlanResponse.model_validate(plan)

        # Check camelCase aliases
        data = response.model_dump(by_alias=True)
        assert data["planId"] == 1
        assert data["monthlyPriceCents"] == 2900
        assert data["annualPriceCents"] == 29000
        assert data["isActive"] is True
        assert data["displayOrder"] == 2

    # ... more tests
```

**RED**: Tests fail (schemas don't exist).

#### Step 9: Implement Schemas (GREEN)

**File**: `backend/app/schemas/subscription_plan.py`

(See Design Doc section 5.1 for complete code)

**File**: `backend/app/schemas/subscription.py`

(See Design Doc section 5.2 for complete code)

**GREEN**: All schema tests pass.

---

### Phase 6: Documentation Updates

#### Step 10: Update db_datamodel.md

**File**: `docs/db_datamodel.md`

**Tasks**:
1. Update table count in header: `42 tables` → `48 tables`
2. Add new section after "LLM & Classification Tables":
   ```markdown
   ### Payment & Billing Tables (6 tables)

   #### Table: `subscription_plans`
   - **Type**: Table
   - **Description**: Available subscription tiers with Stripe price mappings

   **Fields**:
   | Field | Type | Nullable | Default | Description |
   |-------|------|----------|---------|-------------|
   ... (copy from Design Doc)
   ```
3. Repeat for all 6 tables
4. Update `users` table "Referenced By" section:
   ```markdown
   **Referenced By**:
   - `subscriptions` (user_id)
   - `payment_methods` (user_id)
   - `usage_records` (user_id)
   ```

---

### Phase 7: Testing & Quality Assurance

#### Step 11: Run Full Test Suite

```bash
# Run all tests
cd backend
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app.models --cov=app.core --cov=app.seeds --cov-report=term-missing

# Expected results:
# - 70+ tests pass
# - Coverage >= 85%
# - No failures
```

#### Step 12: Run Linting & Type Checking

```bash
# Linting
ruff check backend/app/models/ backend/app/core/ backend/app/seeds/

# Type checking
mypy backend/app/models/ backend/app/core/ backend/app/seeds/

# Expected: No errors
```

#### Step 13: Manual Migration Testing

```bash
# Test migration upgrade
alembic upgrade head

# Verify tables created
psql -U podforger -d podforger -c "\dt subscription*"
psql -U podforger -d podforger -c "\dt payment_methods"
psql -U podforger -d podforger -c "\dt invoices"
psql -U podforger -d podforger -c "\dt usage_records"
psql -U podforger -d podforger -c "\dt stripe_webhook_events"

# Test migration downgrade
alembic downgrade -1

# Verify tables dropped
psql -U podforger -d podforger -c "\dt subscription*"

# Test migration re-upgrade (idempotency)
alembic upgrade head
```

#### Step 14: Seed Data Testing

```bash
# Create seed script runner
python -c "
import asyncio
from backend.app.core.database import get_async_session
from backend.app.seeds.subscription_plans_seed import seed_subscription_plans

async def run_seed():
    async for session in get_async_session():
        await seed_subscription_plans(session)
        print('Seed complete')

asyncio.run(run_seed())
"

# Verify seed data
psql -U podforger -d podforger -c "SELECT name, display_name, monthly_price_cents FROM subscription_plans ORDER BY display_order;"

# Expected output:
#  name     | display_name | monthly_price_cents
# ----------+--------------+---------------------
#  free     | Free         |                   0
#  pro      | Pro          |                2900
#  business | Business     |                9900
```

---

## Implementation Report

After completing all phases, create an implementation report documenting:

**File**: `docs/reports/F047-Part1-implementation-report.md`

**Template**:
```markdown
# Implementation Report: F047-Part1 - Stripe Integration Database & Models

**Implemented By**: AI Developer Agent
**Date**: YYYY-MM-DD
**Status**: COMPLETE / BLOCKED / PARTIAL

## Summary

[Brief summary of what was implemented]

## Deliverables Completed

- [ ] Alembic migration created and tested
- [ ] 6 SQLAlchemy models implemented
- [ ] Stripe SDK configuration complete
- [ ] Subscription plan seeding functional
- [ ] 70+ unit tests passing
- [ ] Test coverage >= 85%
- [ ] Documentation updated
- [ ] All linting/type checking passed

## Test Results

```
Total Tests: XX
Passed: XX
Failed: 0
Coverage: XX%
```

## Migration Results

```
alembic upgrade head: SUCCESS
alembic downgrade -1: SUCCESS
Seed data: 3 plans created
```

## Deviations from Design

[List any deviations and rationale]

## Blockers Encountered

[List any blockers and how resolved]

## Next Steps

Part 2: Backend Services & Business Logic implementation
```

---

## Critical Reminders

**BEFORE STARTING**:
1. Read Design Doc completely
2. Set up test environment
3. Ensure database connection works
4. Install Stripe SDK: `pip install stripe==8.0.0`

**DURING IMPLEMENTATION**:
1. Always write tests FIRST (RED)
2. Then implement to make tests pass (GREEN)
3. Then refactor if needed (REFACTOR)
4. Commit frequently with clear messages
5. Run tests after each change

**BEFORE COMPLETION**:
1. All tests must pass (100% pass rate)
2. Coverage must be >= 85%
3. No linting errors
4. No type errors
5. Migration tested both ways
6. Documentation updated
7. Implementation report created

---

## PodForger Coding Standards (CRITICAL)

From `CLAUDE.md`:
- ✅ Use snake_case for Python (variables, functions, files)
- ✅ Use type hints for all function signatures
- ✅ Use async/await for database operations
- ✅ Use descriptive variable names
- ✅ Add docstrings for all public functions (Google style)
- ✅ No TODO comments in production code
- ✅ No commented-out code
- ✅ No placeholder functions
- ✅ Handle all error cases
- ✅ Use proper foreign key cascades
- ✅ Use check constraints for validation
- ✅ Use JSONB for flexible metadata
- ✅ Use server_default for timestamps

---

## Success Criteria Checklist

Before marking as complete, verify ALL of these:

✅ Alembic migration created: `backend/alembic/versions/*_f047_part1_stripe_tables.py`
✅ Migration upgrade tested successfully
✅ Migration downgrade tested successfully
✅ 6 model files created in `backend/app/models/`
✅ Stripe client created: `backend/app/core/stripe_client.py`
✅ Configuration updated: `backend/app/core/config.py`
✅ Seed file created: `backend/app/seeds/subscription_plans_seed.py`
✅ 2 schema files created in `backend/app/schemas/`
✅ 70+ tests created and passing
✅ Test coverage >= 85%
✅ No linting errors (`ruff check`)
✅ No type errors (`mypy`)
✅ `docs/db_datamodel.md` updated with 6 tables
✅ Implementation report created
✅ All files committed to git

---

## Questions or Issues?

If you encounter any blockers or ambiguities:
1. Document them in the implementation report
2. Propose a solution with rationale
3. Continue with other tasks if possible
4. Do NOT leave incomplete code

---

**Good luck! Remember: Tests first, then implementation. No shortcuts.**
