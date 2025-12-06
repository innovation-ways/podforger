# F081 Agent Launch: Credit Consumption Priority System

## Overview

**Feature**: F081 - Credit Consumption Priority System
**Type**: Bug Fix + Enhancement
**Workflow**: B (Fast Track)
**Estimated Time**: 12 hours

## Problem Summary

The current credit consumption system has a critical bug where **a-la-carte purchased minutes are never consumed**. All consumption is counted against monthly quota, and a-la-carte balance never decreases.

**Required Behavior**:
1. Monthly credits consumed FIRST
2. A-la-carte credits consumed ONLY after monthly exhausted
3. A-la-carte follows FIFO (oldest purchases used first)
4. Split consumption supported (one episode using both sources)

## Design Document

**Primary Reference**: `docs/design/DD-F081-Credit-Consumption-Priority.md`

Read this document thoroughly before starting implementation.

## Implementation Order

### Step 1: Database Layer
1. Create Alembic migration for `consumption_records` table
2. Create `ConsumptionRecord` model in `backend/app/models/consumption_record.py`
3. Update `UsageRecord` model to add relationship
4. Update `models/__init__.py` to export new model
5. Run migration: `alembic upgrade head`

### Step 2: Service Layer
1. Modify `backend/app/services/usage_service.py`:
   - Add `_consume_from_alacarte_fifo()` method
   - Add `_get_purchase_remaining()` helper
   - Modify `track_consumption()` to create consumption_records
   - Fix `get_alacarte_balance()` to deduct consumption
   - Fix `get_monthly_usage()` to query consumption_records

### Step 3: Unit Tests
1. Create `backend/tests/unit/models/test_consumption_record.py`
2. Create `backend/tests/unit/services/test_usage_service_f081.py`
3. Target: >= 90% coverage on modified code

### Step 4: Integration Tests
1. Create `backend/tests/integration/services/test_usage_service_f081.py`
2. Update `backend/tests/integration/api/test_quota_api.py` if needed
3. Target: >= 80% coverage on consumption flow

### Step 5: Documentation
1. Update `docs/db_datamodel.md` with `consumption_records` table
2. Verify all tests pass: `pytest backend/tests/ -v`

## Key Files to Modify

| File | Action |
|------|--------|
| `backend/alembic/versions/2025_12_06_1000_f081_consumption_records.py` | CREATE |
| `backend/app/models/consumption_record.py` | CREATE |
| `backend/app/models/billing.py` | MODIFY (add relationship) |
| `backend/app/models/__init__.py` | MODIFY (add export) |
| `backend/app/services/usage_service.py` | MODIFY (main fix) |
| `backend/tests/unit/models/test_consumption_record.py` | CREATE |
| `backend/tests/unit/services/test_usage_service_f081.py` | CREATE |
| `backend/tests/integration/services/test_usage_service_f081.py` | CREATE |
| `docs/db_datamodel.md` | MODIFY (add table docs) |

## TDD Workflow

**MANDATORY**: Follow Red-Green-Refactor for all code changes.

```
1. RED: Write failing test first
2. GREEN: Write minimal code to pass
3. REFACTOR: Clean up while tests pass
```

## Validation Checklist

Before marking complete:

- [ ] Migration creates table correctly
- [ ] Model has all fields and constraints
- [ ] `track_consumption()` creates consumption_records
- [ ] `get_alacarte_balance()` returns correct value after consumption
- [ ] `get_monthly_usage()` uses consumption_records
- [ ] FIFO works with multiple purchases
- [ ] Split consumption creates 2 records
- [ ] All unit tests pass (>= 90% coverage)
- [ ] All integration tests pass (>= 80% coverage)
- [ ] Existing tests still pass
- [ ] `db_datamodel.md` updated

## Agent Prompts

1. **Backend Implementation**: `docs/prompts/F081-backend-implementation-prompt.md`
2. **Code Review**: `docs/prompts/F081-review-prompt.md`

## Quick Commands

```bash
# Run migration
cd backend && alembic upgrade head

# Run all tests
pytest backend/tests/ -v --tb=short

# Run F081 tests only
pytest backend/tests/ -v -k "f081"

# Check coverage
pytest backend/tests/ --cov=app/services/usage_service --cov-report=term-missing
```
