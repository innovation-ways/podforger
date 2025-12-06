# F082 Code Review Prompt

## Context

You are reviewing the implementation of F082: Annual Subscriptions. This feature allows users to subscribe with annual billing at a 17% discount.

**Design Document**: `docs/design/DD-F082-Annual-Subscriptions.md`

## Review Scope

### Files to Review

| File | Type | Priority |
|------|------|----------|
| `backend/alembic/versions/2025_12_*_f082_*.py` | Migration | CRITICAL |
| `backend/app/models/billing.py` | Model Update | HIGH |
| `backend/app/tasks/subscription_tasks.py` | Scheduled Task | CRITICAL |
| `backend/app/schemas/pricing.py` | Schema | HIGH |
| `backend/app/services/pricing_service.py` | Service | HIGH |
| `backend/app/api/v1/subscriptions.py` | API Endpoint | HIGH |
| `database/seed/005_scheduled_tasks.sql` | Seed Data | MEDIUM |
| `docs/db_datamodel.md` | Documentation | MEDIUM |
| `frontend/components/pricing/BillingIntervalToggle.tsx` | Component | HIGH |
| `frontend/components/landing/PricingSection.tsx` | Component Update | HIGH |
| `frontend/src/types/api/pricing.generated.ts` | Types | MEDIUM |
| `frontend/lib/utils/pricing.ts` | Utility | MEDIUM |
| Unit test files | Tests | HIGH |
| Integration test files | Tests | HIGH |

---

## Review Checklist

### 1. Database Migration Verification (CRITICAL)

- [ ] **Migration file exists** with pattern `2025_12_*_f082_annual_subscriptions.py`
- [ ] **down_revision** points to correct previous migration
- [ ] **Column added correctly**:
  - `plan_group_id` INTEGER NULLABLE
- [ ] **Index created**:
  - `idx_subscription_plans_group` on (plan_group_id) WHERE plan_group_id IS NOT NULL
- [ ] **Data migration**:
  - Existing `pro` plan renamed to `pro_monthly` with `plan_group_id = 1`
  - New `pro_annual` plan inserted with:
    - `price_cents = 10000`
    - `billing_interval = 'year'`
    - `monthly_minutes = 240`
    - `plan_group_id = 1`
- [ ] **Downgrade works**: Reverts all changes correctly
- [ ] **Migration runs without errors**: `alembic upgrade head`
- [ ] **Rollback works**: `alembic downgrade -1`

### 2. Model Update Verification (HIGH)

- [ ] **File**: `backend/app/models/billing.py` updated
- [ ] **New column added to SubscriptionPlan**:
  ```python
  plan_group_id = Column(Integer, nullable=True, index=True)
  ```
- [ ] **Index in __table_args__** includes partial index
- [ ] **No breaking changes** to existing relationships

### 3. Scheduled Task Verification (CRITICAL)

- [ ] **File**: `backend/app/tasks/subscription_tasks.py` exists
- [ ] **Task registered** with `@register_task("grant_monthly_quota")`
- [ ] **Anniversary logic correct**:
  - Matches day of month from `current_period_start`
  - Handles month-end edge cases (30th, 31st)
- [ ] **Idempotency check** prevents duplicate grants
- [ ] **Only processes annual subscriptions** (`billing_interval == 'year'`)
- [ ] **Only processes active subscriptions** (`status == 'active'`)
- [ ] **Creates usage_record** with:
  - `record_type = 'monthly_quota'`
  - `minutes = plan.monthly_minutes` (240)
  - Descriptive description with month number
- [ ] **Proper logging** for debugging
- [ ] **Task imported** in `backend/app/tasks/__init__.py`

### 4. Seed Data Verification (MEDIUM)

- [ ] **File**: `database/seed/005_scheduled_tasks.sql` updated
- [ ] **New scheduled task**:
  - `task_type = 'grant_monthly_quota'`
  - `cron_expression = '10 0 * * *'` (00:10 UTC daily)
  - `is_active = true`
  - Descriptive description
- [ ] **Idempotent** (uses WHERE NOT EXISTS)

### 5. Pricing Schema Verification (HIGH)

- [ ] **File**: `backend/app/schemas/pricing.py` updated
- [ ] **AnnualPricingInfo schema** added with:
  - `price_cents: int`
  - `currency: str`
  - `billing_interval: str = "year"`
  - `stripe_price_id: str | None`
  - `plan_group_id: int`
  - `monthly_cost_cents: int`
  - `savings_percent: int`
  - `savings_cents: int`
- [ ] **PricingInfo updated** with `plan_group_id: int | None`
- [ ] **PricingTier updated** with `annual_pricing: AnnualPricingInfo | None`
- [ ] **camelCase aliases** configured for all new fields

### 6. Pricing Service Verification (HIGH)

- [ ] **File**: `backend/app/services/pricing_service.py` updated
- [ ] **Plan grouping logic**:
  - Groups plans by `plan_group_id`
  - Links monthly and annual variants
- [ ] **Savings calculation correct**:
  - `savings_cents = (monthly * 12) - annual`
  - `savings_percent = round((savings_cents / (monthly * 12)) * 100)`
- [ ] **Monthly cost calculation**: `annual_price_cents / 12` rounded
- [ ] **Free tier** has no annual variant (handled correctly)

### 7. API Endpoint Verification (HIGH)

- [ ] **File**: `backend/app/api/v1/subscriptions.py` exists/updated
- [ ] **POST /subscriptions/switch-interval** endpoint:
  - Validates `target_interval` in ('month', 'year')
  - Returns 400 for invalid interval
  - Returns 401 without authentication
  - Returns 404 if no subscription
- [ ] **Request schema** includes `target_interval`
- [ ] **Response schema** includes:
  - `success: bool`
  - `message: str`
  - `effective_date: str`
  - `prorated_amount_cents: int | None`
  - `new_price_cents: int`
  - `new_interval: str`

### 8. Frontend Type Verification (MEDIUM)

- [ ] **File**: `frontend/src/types/api/pricing.generated.ts` updated
- [ ] **AnnualPricingInfo interface** added
- [ ] **PricingInfo interface** has `planGroupId`
- [ ] **PricingTier interface** has `annualPricing`
- [ ] **Types match backend schemas** (camelCase)

### 9. Frontend Component Verification (HIGH)

#### BillingIntervalToggle
- [ ] **File**: `frontend/components/pricing/BillingIntervalToggle.tsx` exists
- [ ] **Props correct**: `onIntervalChange`, `savingsPercent`, `defaultInterval`
- [ ] **Accessibility**: Has `aria-label` on switch
- [ ] **Savings badge** displays when `savingsPercent > 0`
- [ ] **State management** correct (controlled vs uncontrolled)

#### PricingSection
- [ ] **File**: `frontend/components/landing/PricingSection.tsx` updated
- [ ] **Toggle integrated** at top of pricing section
- [ ] **Price display logic**:
  - Monthly: Shows `pricing.priceCents / 100`
  - Annual: Shows `annualPricing.monthlyCostCents / 100` with "billed annually"
- [ ] **Savings display**: Shows "Save $X/year" badge for annual
- [ ] **Max savings** calculated for toggle badge

### 10. Frontend Utility Verification (MEDIUM)

- [ ] **File**: `frontend/lib/utils/pricing.ts` exists/updated
- [ ] **formatCurrency** handles cents correctly
- [ ] **calculateMonthlyEquivalent** divides by 12
- [ ] **calculateSavings** returns percent and cents

---

## Unit Test Verification (HIGH)

### Backend Tests

#### `test_subscription_tasks.py`
- [ ] Test: `test_grant_monthly_quota_to_annual_subscriber`
- [ ] Test: `test_skip_non_anniversary_day`
- [ ] Test: `test_skip_monthly_subscribers`
- [ ] Test: `test_idempotency_same_day`
- [ ] Test: `test_calculate_months_elapsed`
- [ ] Test: `test_month_end_edge_cases`

#### `test_pricing_service_f082.py`
- [ ] Test: `test_get_pricing_tiers_includes_annual`
- [ ] Test: `test_plan_group_linking`
- [ ] Test: `test_savings_calculation`
- [ ] Test: `test_monthly_cost_calculation`
- [ ] Test: `test_free_tier_no_annual`

#### `test_switch_interval.py`
- [ ] Test: `test_switch_monthly_to_annual`
- [ ] Test: `test_switch_annual_to_monthly_scheduled`
- [ ] Test: `test_invalid_interval_rejected`
- [ ] Test: `test_unauthenticated_rejected`
- [ ] Test: `test_no_subscription_error`

### Frontend Tests

#### `BillingIntervalToggle.test.tsx`
- [ ] Test: Renders monthly and annual labels
- [ ] Test: Shows savings badge
- [ ] Test: Calls onIntervalChange on toggle
- [ ] Test: Respects defaultInterval

#### `pricing.test.ts`
- [ ] Test: formatCurrency formats cents correctly
- [ ] Test: calculateMonthlyEquivalent divides by 12
- [ ] Test: calculateSavings returns correct values

---

## Integration Test Verification (HIGH)

### Backend Integration Tests

- [ ] Test: `test_full_annual_subscription_flow`
- [ ] Test: `test_grant_creates_usage_record`
- [ ] Test: `test_pricing_endpoint_returns_annual`
- [ ] Test: `test_plan_group_id_in_response`

### E2E Tests

- [ ] Test: Pricing page shows billing toggle
- [ ] Test: Toggle switches to annual pricing
- [ ] Test: Annual card shows savings

---

## Security Verification (HIGH)

- [ ] **Authentication required** for switch-interval endpoint
- [ ] **Authorization**: Only subscription owner can switch
- [ ] **Input validation**: target_interval validated
- [ ] **No SQL injection** in migration data operations
- [ ] **No hardcoded secrets**

---

## Documentation Verification (MEDIUM)

### `docs/db_datamodel.md`

- [ ] **subscription_plans table** updated:
  - `plan_group_id` column documented
  - New index documented
- [ ] **Table count** updated if applicable

### Other Documentation

- [ ] **Seed data** documented in file header
- [ ] **API endpoint** documented (or update `docs/api-design.md`)

---

## Performance Verification (MEDIUM)

### Scheduled Task Performance

- [ ] **Efficient query**: Uses proper indexes
- [ ] **Handles large volumes**: Processes subscriptions in batches if needed
- [ ] **No N+1 queries**: Single query to fetch subscriptions with plans

### API Performance

- [ ] **Pricing endpoint**: Cached appropriately (5 min)
- [ ] **Plan grouping**: Efficient in-memory operation

---

## Test Coverage Requirements

- [ ] **Unit test coverage**: >= 85% on new code
- [ ] **Integration test coverage**: >= 80% on new API endpoints
- [ ] **All tests pass**: `pytest` returns 0 failures
- [ ] **No skipped tests** without justification

---

## Code Quality Checks

- [ ] **Python linting**: `ruff check backend/` passes
- [ ] **Python types**: `mypy backend/` passes
- [ ] **Frontend linting**: `npm run lint` passes
- [ ] **Frontend types**: `npm run type-check` passes

---

## Severity Levels

### CRITICAL (Must Fix Before Merge)
- Migration errors or data loss potential
- Security vulnerabilities
- Scheduled task doesn't run or grants incorrect amounts
- API endpoint mismatch (frontend calls wrong URL)

### HIGH (Should Fix Before Merge)
- Missing or failing tests
- Documentation not updated
- Business logic errors (wrong savings calculation)
- Component accessibility issues

### MEDIUM (Can Defer)
- Code style issues
- Minor documentation improvements
- Edge case handling

### LOW (Nice to Have)
- Variable naming suggestions
- Refactoring opportunities

---

## Review Decision

**PASS**: Zero CRITICAL + Zero HIGH issues
**FAIL**: Any CRITICAL or unresolved HIGH issues

---

## Quick Verification Commands

```bash
# Run migration
cd backend && alembic upgrade head

# Verify migration
cd backend && alembic downgrade -1 && alembic upgrade head

# Run backend tests
pytest backend/tests/ -v -k "f082" --tb=short

# Run backend coverage
pytest backend/tests/ --cov=app --cov-report=term-missing -k "f082"

# Python linting
ruff check backend/
mypy backend/app/

# Frontend tests
cd frontend && npm run test

# Frontend linting
cd frontend && npm run lint && npm run type-check

# E2E tests
cd frontend && npm run test:e2e
```
