# F081 Code Review Prompt

## Context

You are reviewing the implementation of F081: Credit Consumption Priority System. This feature fixes a critical bug where a-la-carte purchased minutes are never consumed.

**Design Document**: `docs/design/DD-F081-Credit-Consumption-Priority.md`

## Review Scope

### Files to Review

| File | Type | Priority |
|------|------|----------|
| `backend/alembic/versions/2025_12_06_*_f081_*.py` | Migration | HIGH |
| `backend/app/models/consumption_record.py` | Model | HIGH |
| `backend/app/models/billing.py` | Model (relationship) | MEDIUM |
| `backend/app/services/usage_service.py` | Service (main fix) | CRITICAL |
| `backend/tests/unit/models/test_consumption_record.py` | Tests | HIGH |
| `backend/tests/unit/services/test_usage_service_f081.py` | Tests | HIGH |
| `backend/tests/integration/services/test_usage_service_f081.py` | Tests | HIGH |
| `docs/db_datamodel.md` | Documentation | MEDIUM |

---

## Review Checklist

### 1. Database Migration

- [ ] **Migration file exists** with pattern `2025_12_06_*_f081_consumption_records.py`
- [ ] **down_revision** points to correct previous migration
- [ ] **Table schema correct**:
  - `consumption_record_id` INTEGER PRIMARY KEY
  - `usage_record_id` INTEGER NOT NULL FK
  - `source_type` VARCHAR(20) NOT NULL
  - `source_usage_record_id` INTEGER NULLABLE FK
  - `minutes` INTEGER NOT NULL
  - `created_at` TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
- [ ] **Constraints defined**:
  - CHECK: `source_type IN ('monthly', 'alacarte')`
  - CHECK: `minutes > 0`
- [ ] **Foreign keys correct**:
  - `usage_record_id` → `usage_records(usage_record_id)` ON DELETE CASCADE
  - `source_usage_record_id` → `usage_records(usage_record_id)` ON DELETE SET NULL
- [ ] **Indexes created**:
  - `idx_consumption_records_usage`
  - `idx_consumption_records_source`
  - `idx_consumption_records_source_usage`
- [ ] **Downgrade works**: Drops indexes and table in correct order
- [ ] **Migration runs without errors**: `alembic upgrade head`

### 2. ConsumptionRecord Model

- [ ] **File**: `backend/app/models/consumption_record.py` exists
- [ ] **Inherits from Base**
- [ ] **__tablename__** = "consumption_records"
- [ ] **All columns defined** with correct types
- [ ] **Relationships defined**:
  - `usage_record` relationship (FK to parent consumption)
  - `source_purchase` relationship (FK to purchase being consumed)
- [ ] **Constraints match migration** (CheckConstraints for source_type, minutes)
- [ ] **__repr__** method implemented for debugging
- [ ] **Docstring explains purpose** and usage

### 3. UsageRecord Model Update

- [ ] **File**: `backend/app/models/billing.py` modified
- [ ] **New relationship added**:
  ```python
  consumption_breakdown = relationship(
      "ConsumptionRecord",
      foreign_keys="ConsumptionRecord.usage_record_id",
      back_populates="usage_record",
      cascade="all, delete-orphan"
  )
  ```
- [ ] **Import added** if needed (relationship from sqlalchemy.orm)

### 4. Models __init__.py

- [ ] **ConsumptionRecord exported** in `backend/app/models/__init__.py`
- [ ] **Added to __all__** list

---

## 5. UsageService Changes (CRITICAL)

### 5.1 Imports

- [ ] `ConsumptionRecord` imported from models

### 5.2 Helper Methods (NEW)

- [ ] **`_get_billing_period(user_id)`** - Returns (start, end) tuple
- [ ] **`_get_monthly_remaining(user_id)`** - Returns remaining monthly minutes
- [ ] **`_get_available_purchases_fifo(user_id)`** - Returns purchases ordered oldest first
- [ ] **`_get_purchase_remaining(purchase_id)`** - Returns remaining balance for a purchase
- [ ] **`_consume_from_alacarte_fifo(user_id, usage_record_id, minutes_needed)`** - FIFO consumption

### 5.3 get_monthly_usage() Fix

- [ ] **Queries consumption_records** for `source_type='monthly'`
- [ ] **Filters by billing period** (start <= created_at < end)
- [ ] **Handles legacy records** (pre-F081 consumption without consumption_records)
- [ ] **Returns integer** minutes used

### 5.4 get_alacarte_balance() Fix

- [ ] **Sums purchases and grants** (not expired)
- [ ] **Subtracts alacarte consumption** from consumption_records
- [ ] **Returns integer** net balance
- [ ] **Never returns negative** (uses max(0, ...))

### 5.5 track_consumption() Fix

- [ ] **Idempotency check first** - Returns existing if episode_id already tracked
- [ ] **Calculates allocation**:
  - `from_monthly = min(monthly_remaining, total)`
  - `from_alacarte = total - from_monthly`
- [ ] **Validates sufficient credits** - Raises ValueError if not enough
- [ ] **Creates parent UsageRecord** with `minutes=-total`
- [ ] **Uses db.flush()** to get usage_record_id before creating children
- [ ] **Creates ConsumptionRecord for monthly** if from_monthly > 0
- [ ] **Calls _consume_from_alacarte_fifo** if from_alacarte > 0
- [ ] **Commits transaction** after all records created
- [ ] **Returns the UsageRecord**

### 5.6 FIFO Logic Verification

- [ ] **Purchases ordered by created_at ASC** (oldest first)
- [ ] **Only non-expired purchases** included
- [ ] **Partial consumption supported** (if purchase has 50, user needs 30, only take 30)
- [ ] **Multiple purchases consumed** if needed (consumes until minutes_needed = 0)
- [ ] **Each ConsumptionRecord links to source purchase** via source_usage_record_id

---

## 6. Unit Tests

### 6.1 Model Tests

**File**: `backend/tests/unit/models/test_consumption_record.py`

- [ ] Test: `test_consumption_record_creation` - Valid record saves
- [ ] Test: `test_source_type_constraint` - Invalid source_type fails
- [ ] Test: `test_minutes_must_be_positive` - Zero/negative fails
- [ ] Test: `test_alacarte_has_source_usage_record_id` - FK set for alacarte
- [ ] Test: `test_monthly_has_null_source_usage_record_id` - NULL for monthly
- [ ] Test: `test_repr` - String representation works

### 6.2 Service Tests

**File**: `backend/tests/unit/services/test_usage_service_f081.py`

- [ ] Test: `test_track_consumption_monthly_only` - All from monthly when available
- [ ] Test: `test_track_consumption_alacarte_only` - All from alacarte when no monthly
- [ ] Test: `test_track_consumption_split` - Split between monthly and alacarte
- [ ] Test: `test_track_consumption_fifo` - FIFO order for multiple purchases
- [ ] Test: `test_get_alacarte_balance_with_consumption` - Correct balance after use
- [ ] Test: `test_get_alacarte_balance_no_consumption` - Full balance when unused
- [ ] Test: `test_get_monthly_usage_with_consumption_records` - Queries new table
- [ ] Test: `test_monthly_used_before_alacarte` - Priority order verified
- [ ] Test: `test_alacarte_used_after_monthly_exhausted` - Alacarte used when monthly = 0
- [ ] Test: `test_consumption_idempotency` - No double-charge for same episode
- [ ] Test: `test_insufficient_credits_error` - ValueError when not enough

---

## 7. Integration Tests

**File**: `backend/tests/integration/services/test_usage_service_f081.py`

- [ ] Test: `test_full_consumption_flow_monthly_only` - Real DB, monthly consumption
- [ ] Test: `test_full_consumption_flow_with_alacarte` - Real DB, alacarte preserved
- [ ] Test: `test_full_consumption_flow_split` - Real DB, split scenario
- [ ] Test: `test_fifo_consumption_from_multiple_purchases` - Real DB, FIFO verified
- [ ] Uses actual database session (not mocks)
- [ ] Creates real User, Subscription, UsageRecord fixtures
- [ ] Verifies data persisted correctly

---

## 8. Documentation

### docs/db_datamodel.md

- [ ] **Table count updated** (55 → 56)
- [ ] **Category updated** (Payment & Subscription: 7 → 8)
- [ ] **Full table documentation added** after usage_records section
- [ ] **All fields documented** with types and descriptions
- [ ] **Constraints documented**
- [ ] **Foreign keys documented**
- [ ] **Indexes documented**
- [ ] **Notes section** explains relationship to usage_records

---

## 9. Code Quality Checks

### Style & Conventions

- [ ] **Type hints** on all function signatures
- [ ] **Docstrings** on all public methods
- [ ] **No TODO comments** (create issues instead)
- [ ] **Follows existing patterns** in codebase
- [ ] **async/await used correctly** (no blocking calls)

### Security

- [ ] **No SQL injection** (uses SQLAlchemy parameterized queries)
- [ ] **User ID validation** (all queries filter by user_id)
- [ ] **No sensitive data logged**

### Performance

- [ ] **Indexes used** for common queries
- [ ] **Single commit** at end of transaction (not multiple)
- [ ] **flush() used** to get IDs before commit
- [ ] **Query efficiency** (no N+1 patterns)

---

## 10. Test Coverage

### Coverage Requirements

- [ ] **Unit test coverage >= 90%** on modified services
- [ ] **Integration test coverage >= 80%** on consumption flow
- [ ] **All edge cases covered**: split, FIFO, expiration, idempotency

### Verify Coverage

```bash
pytest backend/tests/ --cov=app/services/usage_service --cov-report=term-missing
```

---

## 11. Acceptance Criteria Verification

Run these manual verifications:

### Scenario 1: Monthly Only
- Pro user with 240 monthly, 0 alacarte
- Consume 60 minutes
- Expected: monthly_used = 60, alacarte = 0

### Scenario 2: Monthly First
- Pro user with 240 monthly, 100 alacarte
- Consume 60 minutes
- Expected: monthly_used = 60, alacarte = 100 (unchanged)

### Scenario 3: Split Consumption
- Pro user with 30 monthly remaining, 100 alacarte
- Consume 60 minutes
- Expected: monthly_used = 30, alacarte = 70 (100 - 30)
- Expected: 2 consumption_records (30 monthly, 30 alacarte)

### Scenario 4: FIFO
- Pro user with 0 monthly, Purchase A (50 min, old), Purchase B (100 min, new)
- Consume 80 minutes
- Expected: Purchase A fully consumed, Purchase B has 70 remaining
- Expected: 2 alacarte consumption_records (50 from A, 30 from B)

---

## 12. Review Decision

### APPROVE if:
- All checklist items pass
- Tests cover all scenarios
- No security issues
- Coverage meets requirements

### REQUEST CHANGES if:
- Missing tests for edge cases
- Incorrect FIFO implementation
- Balance calculation still wrong
- Migration issues
- Coverage below threshold

### Issues Found Template

```markdown
## Issues Found

### Critical
1. [Issue description] - File:Line

### Major
1. [Issue description] - File:Line

### Minor
1. [Issue description] - File:Line

### Suggestions
1. [Improvement suggestion]
```

---

## Quick Review Commands

```bash
# Run migration
cd backend && alembic upgrade head

# Check migration
alembic current
alembic history --verbose

# Run tests
pytest backend/tests/ -v -k "f081"

# Run all tests
pytest backend/tests/ -v --tb=short

# Coverage
pytest backend/tests/ --cov=app/services/usage_service --cov-report=term-missing

# Type check
mypy backend/app/services/usage_service.py

# Lint
ruff check backend/app/services/usage_service.py
```
