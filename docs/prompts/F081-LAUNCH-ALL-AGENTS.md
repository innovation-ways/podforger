# F081: Credit Consumption Priority - Agent Launch Document

**Feature**: F081 - Credit Consumption Priority System
**Type**: Critical Bug Fix
**Workflow**: B (Fast Track)

---

## Quick Reference

| Document | Path |
|----------|------|
| Design Document | `docs/design/DD-F081-Credit-Consumption-Priority.md` |
| Implementation Prompt | `docs/prompts/F081-backend-implementation-prompt.md` |
| Review Prompt | `docs/prompts/F081-review-prompt.md` |
| Agent Launch | `docs/prompts/F081-agent-launch.md` |

---

# PHASE 1: IMPLEMENTATION AGENT

Copy and paste the following prompt to launch the implementation agent:

---

## Implementation Prompt

You are implementing F081: Credit Consumption Priority System for PodForger. This is a critical bug fix.

### Problem Summary

The current credit consumption system has a critical bug: **a-la-carte purchased minutes are never consumed**. The `get_alacarte_balance()` function only sums purchases and never deducts consumption.

**Current Broken Behavior**:
- User has 240 monthly + 100 purchased a-la-carte
- User consumes 300 minutes
- A-la-carte shows 100 (should show 40)

**Required Behavior**:
1. Monthly credits consumed FIRST
2. A-la-carte consumed ONLY after monthly exhausted
3. A-la-carte follows FIFO (oldest purchases first)
4. Support split consumption (one episode using both sources)

### Required Reading

Before starting, read these documents thoroughly:

1. **Design Document**: `docs/design/DD-F081-Credit-Consumption-Priority.md`
2. **Implementation Details**: `docs/prompts/F081-backend-implementation-prompt.md`

### Implementation Tasks

Complete these tasks in order using TDD (Red-Green-Refactor):

#### Task 1: Database Migration
Create `backend/alembic/versions/2025_12_06_1000_f081_consumption_records.py`:
- Table: `consumption_records`
- Columns: consumption_record_id, usage_record_id, source_type, source_usage_record_id, minutes, created_at
- Constraints: source_type IN ('monthly', 'alacarte'), minutes > 0
- Foreign keys: usage_record_id → usage_records (CASCADE), source_usage_record_id → usage_records (SET NULL)
- Indexes: idx_consumption_records_usage, idx_consumption_records_source, idx_consumption_records_source_usage

#### Task 2: Create Model
Create `backend/app/models/consumption_record.py`:
- ConsumptionRecord class inheriting from Base
- All columns with proper types
- Relationships to UsageRecord
- CheckConstraints matching migration

#### Task 3: Update Existing Model
Modify `backend/app/models/billing.py`:
- Add `consumption_breakdown` relationship to UsageRecord class

#### Task 4: Update Exports
Modify `backend/app/models/__init__.py`:
- Export ConsumptionRecord

#### Task 5: Fix UsageService
Modify `backend/app/services/usage_service.py`:

5.1 Add new helper methods:
- `_get_billing_period(user_id)` → tuple[datetime, datetime]
- `_get_monthly_remaining(user_id)` → int
- `_get_available_purchases_fifo(user_id)` → list[UsageRecord]
- `_get_purchase_remaining(purchase_id)` → int
- `_consume_from_alacarte_fifo(user_id, usage_record_id, minutes_needed)` → list[ConsumptionRecord]

5.2 Replace `get_monthly_usage()`:
- Query consumption_records WHERE source_type='monthly' AND in_billing_period
- Handle legacy records (pre-F081 without consumption_records)

5.3 Replace `get_alacarte_balance()`:
- Sum purchases/grants (not expired)
- Subtract SUM(consumption_records WHERE source_type='alacarte')
- Return max(0, credits - consumed)

5.4 Replace `track_consumption()`:
- Check idempotency first
- Calculate: from_monthly = min(monthly_remaining, total), from_alacarte = remainder
- Validate sufficient credits (raise ValueError if not)
- Create parent UsageRecord with minutes=-total
- Use db.flush() to get usage_record_id
- Create ConsumptionRecord for monthly if from_monthly > 0
- Call _consume_from_alacarte_fifo if from_alacarte > 0
- Commit and return

#### Task 6: Unit Tests
Create `backend/tests/unit/models/test_consumption_record.py`:
- test_consumption_record_creation
- test_source_type_constraint
- test_minutes_must_be_positive
- test_alacarte_has_source_usage_record_id
- test_monthly_has_null_source_usage_record_id

Create `backend/tests/unit/services/test_usage_service_f081.py`:
- test_track_consumption_monthly_only
- test_track_consumption_alacarte_only
- test_track_consumption_split
- test_track_consumption_fifo
- test_get_alacarte_balance_with_consumption
- test_get_alacarte_balance_no_consumption
- test_monthly_used_before_alacarte
- test_alacarte_used_after_monthly_exhausted
- test_consumption_idempotency
- test_insufficient_credits_error

Target: >= 90% coverage

#### Task 7: Integration Tests
Create `backend/tests/integration/services/test_usage_service_f081.py`:
- test_full_consumption_flow_monthly_only
- test_full_consumption_flow_with_alacarte
- test_full_consumption_flow_split
- test_fifo_consumption_from_multiple_purchases

Target: >= 80% coverage

#### Task 8: Documentation
Update `docs/db_datamodel.md`:
- Add consumption_records table documentation
- Update table count (55 → 56)
- Update Payment & Subscription category count (7 → 8)

### Validation Commands

```bash
# Run migration
cd backend && alembic upgrade head

# Run F081 tests
pytest tests/ -v -k "f081"

# Check coverage
pytest tests/ --cov=app/services/usage_service --cov-report=term-missing

# Run all tests
pytest tests/ -v --tb=short
```

### Completion Checklist

- [ ] Migration creates table correctly
- [ ] ConsumptionRecord model works
- [ ] UsageRecord has consumption_breakdown relationship
- [ ] get_monthly_usage() queries consumption_records
- [ ] get_alacarte_balance() deducts consumption
- [ ] track_consumption() creates consumption_records
- [ ] FIFO works with multiple purchases
- [ ] Split consumption creates 2 records
- [ ] Unit tests pass (>= 90% coverage)
- [ ] Integration tests pass (>= 80% coverage)
- [ ] All existing tests still pass
- [ ] db_datamodel.md updated

---

# PHASE 2: CODE REVIEW AGENT

After implementation is complete, copy and paste the following prompt to launch the code review agent:

---

## Code Review Prompt

You are reviewing the implementation of F081: Credit Consumption Priority System. This is a critical billing bug fix.

### Reference Documents

1. **Design Document**: `docs/design/DD-F081-Credit-Consumption-Priority.md`
2. **Review Checklist**: `docs/prompts/F081-review-prompt.md`

### Files to Review

| File | Priority |
|------|----------|
| `backend/alembic/versions/2025_12_06_*_f081_*.py` | HIGH |
| `backend/app/models/consumption_record.py` | HIGH |
| `backend/app/models/billing.py` (relationship addition) | MEDIUM |
| `backend/app/services/usage_service.py` | CRITICAL |
| `backend/tests/unit/models/test_consumption_record.py` | HIGH |
| `backend/tests/unit/services/test_usage_service_f081.py` | HIGH |
| `backend/tests/integration/services/test_usage_service_f081.py` | HIGH |
| `docs/db_datamodel.md` | MEDIUM |

### Review Checklist

#### 1. Migration Review
- [ ] Table schema matches design (consumption_record_id, usage_record_id, source_type, source_usage_record_id, minutes, created_at)
- [ ] CHECK constraints: source_type IN ('monthly', 'alacarte'), minutes > 0
- [ ] Foreign keys with correct ON DELETE behavior (CASCADE, SET NULL)
- [ ] All 3 indexes created
- [ ] Downgrade removes indexes and table in correct order

#### 2. Model Review
- [ ] Inherits from Base
- [ ] __tablename__ = "consumption_records"
- [ ] All columns with correct types and constraints
- [ ] Two relationships defined (usage_record, source_purchase)
- [ ] CheckConstraints match migration
- [ ] __repr__ implemented

#### 3. UsageService Review (CRITICAL)

**get_monthly_usage()**:
- [ ] Queries consumption_records for source_type='monthly'
- [ ] Filters by billing period
- [ ] Handles legacy records (pre-F081)

**get_alacarte_balance()**:
- [ ] Sums purchases and grants (not expired)
- [ ] Subtracts alacarte consumption from consumption_records
- [ ] Returns max(0, ...) - never negative

**track_consumption()**:
- [ ] Idempotency check first (returns existing if episode_id exists)
- [ ] Calculates: from_monthly = min(monthly_remaining, total)
- [ ] Calculates: from_alacarte = total - from_monthly
- [ ] Validates sufficient credits (raises ValueError)
- [ ] Creates parent UsageRecord with minutes=-total
- [ ] Uses db.flush() before creating children
- [ ] Creates monthly ConsumptionRecord if from_monthly > 0
- [ ] Calls _consume_from_alacarte_fifo if from_alacarte > 0
- [ ] Single commit at end

**FIFO Logic**:
- [ ] Purchases ordered by created_at ASC
- [ ] Only non-expired purchases included
- [ ] Partial consumption supported
- [ ] Multiple purchases consumed if needed
- [ ] Each ConsumptionRecord links to source purchase

#### 4. Test Coverage
- [ ] Unit tests cover all edge cases
- [ ] Integration tests use real database
- [ ] >= 90% coverage on modified services
- [ ] >= 80% coverage on consumption flow

#### 5. Security & Performance
- [ ] No SQL injection (parameterized queries)
- [ ] User ID validation on all queries
- [ ] Indexes used for common queries
- [ ] Single commit (not multiple)
- [ ] No N+1 query patterns

### Scenarios to Verify

**Scenario 1**: Pro user, 240 monthly, 0 alacarte, consume 60
- Expected: monthly_used=60, alacarte=0, 1 consumption_record (monthly, 60)

**Scenario 2**: Pro user, 240 monthly, 100 alacarte, consume 60
- Expected: monthly_used=60, alacarte=100 (unchanged), 1 consumption_record (monthly, 60)

**Scenario 3**: Pro user, 30 monthly remaining, 100 alacarte, consume 60
- Expected: monthly_used=30, alacarte=70, 2 consumption_records (monthly=30, alacarte=30)

**Scenario 4**: User with 2 purchases (50 old, 100 new), 0 monthly, consume 80
- Expected: 2 alacarte consumption_records (50 from old, 30 from new)

### Review Commands

```bash
# Verify migration
alembic upgrade head
alembic current

# Run tests
pytest backend/tests/ -v -k "f081"

# Check coverage
pytest backend/tests/ --cov=app/services/usage_service --cov-report=term-missing

# Type check
mypy backend/app/services/usage_service.py

# Lint
ruff check backend/app/services/usage_service.py
```

### Report Format

Create a review report with:

```markdown
## F081 Code Review Report

### Summary
- **Status**: APPROVED / CHANGES REQUESTED
- **Files Reviewed**: X
- **Test Coverage**: X%

### Critical Issues
1. [Issue] - File:Line - [Description]

### Major Issues
1. [Issue] - File:Line - [Description]

### Minor Issues
1. [Issue] - File:Line - [Description]

### Suggestions
1. [Suggestion]

### Verified Scenarios
- [ ] Scenario 1: Monthly only
- [ ] Scenario 2: Monthly first, alacarte preserved
- [ ] Scenario 3: Split consumption
- [ ] Scenario 4: FIFO multiple purchases
```

---

# PHASE 3: CODE FIX AGENT

If the code review identifies issues, copy and paste the following prompt to launch the fix agent:

---

## Code Fix Prompt

You are fixing issues identified in the F081 code review. Read the review report and address all issues.

### Reference Documents

1. **Design Document**: `docs/design/DD-F081-Credit-Consumption-Priority.md`
2. **Implementation Guide**: `docs/prompts/F081-backend-implementation-prompt.md`
3. **Review Report**: [Paste review report or reference location]

### Fix Process

For each issue identified in the review:

1. **Read the issue** - Understand what's wrong
2. **Locate the code** - Find the exact file and line
3. **Write a test** (if missing) - TDD approach
4. **Fix the issue** - Minimal change to address the problem
5. **Run tests** - Verify the fix works
6. **Mark resolved** - Update the review checklist

### Common Fix Patterns

**Missing Test Coverage**:
```python
# Add test for the missing scenario
async def test_[scenario_name](self, ...):
    # Arrange
    # Act
    # Assert
```

**Incorrect Query Logic**:
```python
# Before: Only sums purchases
stmt = select(func.sum(UsageRecord.minutes)).where(
    UsageRecord.record_type.in_(["purchase"])
)

# After: Deducts consumption
total_credits = await self._get_total_purchases(user_id)
total_consumed = await self._get_alacarte_consumption(user_id)
return max(0, total_credits - total_consumed)
```

**Missing Validation**:
```python
# Add validation before operation
if from_alacarte > alacarte_balance:
    raise ValueError(f"Insufficient credits...")
```

**Missing Index**:
```python
# In migration
op.create_index('idx_name', 'table', ['column'])
```

### Validation After Fixes

```bash
# Run all F081 tests
pytest backend/tests/ -v -k "f081"

# Run full test suite
pytest backend/tests/ -v --tb=short

# Check coverage meets requirements
pytest backend/tests/ --cov=app/services/usage_service --cov-report=term-missing
# Target: >= 90%

# Type check
mypy backend/app/services/usage_service.py

# Lint
ruff check backend/app/services/usage_service.py
```

### Fix Completion Checklist

- [ ] All critical issues resolved
- [ ] All major issues resolved
- [ ] Minor issues resolved or documented as tech debt
- [ ] All tests pass
- [ ] Coverage >= 90% (unit) / >= 80% (integration)
- [ ] No new linting errors
- [ ] No new type errors

### Post-Fix Report

After fixing all issues, create a summary:

```markdown
## F081 Fix Report

### Issues Fixed
1. [Issue] - [How it was fixed]
2. [Issue] - [How it was fixed]

### Tests Added
1. [Test name] - [What it covers]

### Remaining Items (if any)
1. [Item] - [Reason deferred]

### Final Validation
- All tests pass: YES/NO
- Coverage: X%
- Ready for merge: YES/NO
```

---

# QUICK COMMANDS REFERENCE

```bash
# Navigate to backend
cd backend

# Run migration
alembic upgrade head

# Run F081 tests only
pytest tests/ -v -k "f081"

# Run all tests
pytest tests/ -v --tb=short

# Check coverage
pytest tests/ --cov=app/services/usage_service --cov-report=term-missing

# Type check
mypy app/services/usage_service.py

# Lint
ruff check app/services/usage_service.py

# Full validation
alembic upgrade head && pytest tests/ -v --tb=short && mypy app/ && ruff check app/
```

---

# ACCEPTANCE CRITERIA

F081 is complete when:

- [ ] `consumption_records` table exists with correct schema
- [ ] Consumption correctly allocates monthly first, then alacarte
- [ ] A-la-carte balance decreases when consumed
- [ ] FIFO order respected for multiple purchases
- [ ] Split consumption creates 2 records
- [ ] Idempotency maintained (one consumption per episode)
- [ ] `get_alacarte_balance()` returns correct value
- [ ] `get_monthly_usage()` uses consumption_records
- [ ] Unit test coverage >= 90%
- [ ] Integration test coverage >= 80%
- [ ] All existing tests pass
- [ ] `docs/db_datamodel.md` updated with new table
- [ ] Code review approved
- [ ] All review issues fixed
