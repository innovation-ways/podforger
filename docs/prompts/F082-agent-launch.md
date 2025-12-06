# F082 Agent Launch: Annual Subscriptions

## Overview

**Feature**: F082 - Annual Subscriptions
**Type**: New Feature
**Workflow**: A (Full Pipeline)
**Estimated Time**: 5-7 days

## Feature Summary

Annual subscriptions allow users to pay upfront for a year of service at a 17% discount ($100/year vs $120/year). Monthly quota (240 minutes) is granted on each subscription anniversary via a daily scheduled task.

**Key Components**:
1. Database: `plan_group_id` column to link monthly/annual variants
2. Scheduled Task: Daily job to grant monthly quota to annual subscribers
3. API: Updated pricing endpoint + new switch-interval endpoint
4. Frontend: Billing toggle + savings display

## Design Document

**Primary Reference**: `docs/design/DD-F082-Annual-Subscriptions.md`

Read this document thoroughly before starting implementation.

---

## Implementation Order

### Phase 1: Database Layer (Day 1)
1. Create Alembic migration for `plan_group_id` column
2. Update `SubscriptionPlan` model
3. Add `pro_annual` plan via migration
4. Run and verify migration
5. Update `docs/db_datamodel.md`

### Phase 2: Scheduled Task (Day 2)
1. Create `backend/app/tasks/subscription_tasks.py`
2. Implement `grant_monthly_quota_task`
3. Register task in `__init__.py`
4. Add seed data for scheduled task
5. Write unit tests for task

### Phase 3: Backend API (Day 3)
1. Update `backend/app/schemas/pricing.py` with new schemas
2. Update `backend/app/services/pricing_service.py` with grouping
3. Create/update `backend/app/api/v1/subscriptions.py` endpoint
4. Write unit and integration tests

### Phase 4: Frontend (Day 4-5)
1. Update TypeScript types
2. Create `BillingIntervalToggle` component
3. Update `PricingSection` component
4. Add pricing utility functions
5. Update billing settings page
6. Write unit and E2E tests

### Phase 5: Integration & Testing (Day 6)
1. Run full test suite
2. Manual testing of all flows
3. Verify scheduled task execution
4. Performance verification

### Phase 6: Code Review & Fixes (Day 7)
1. Run code review prompt
2. Fix any identified issues
3. Final verification
4. Documentation updates

---

## Key Files

### Create New

| File | Description |
|------|-------------|
| `backend/alembic/versions/2025_12_XX_f082_annual_subscriptions.py` | Migration |
| `backend/app/tasks/subscription_tasks.py` | Scheduled task |
| `frontend/components/pricing/BillingIntervalToggle.tsx` | Toggle component |
| `frontend/components/pricing/index.ts` | Component exports |
| `backend/tests/unit/tasks/test_subscription_tasks.py` | Task tests |
| `backend/tests/unit/services/test_pricing_service_f082.py` | Service tests |
| `frontend/tests/unit/components/pricing/BillingIntervalToggle.test.tsx` | Component tests |
| `frontend/tests/e2e/specs/annual-subscription.spec.ts` | E2E tests |

### Modify Existing

| File | Changes |
|------|---------|
| `backend/app/models/billing.py` | Add `plan_group_id` column |
| `backend/app/tasks/__init__.py` | Import subscription_tasks |
| `backend/app/schemas/pricing.py` | Add annual schemas |
| `backend/app/services/pricing_service.py` | Add grouping logic |
| `backend/app/api/v1/subscriptions.py` | Add switch endpoint |
| `database/seed/005_scheduled_tasks.sql` | Add quota grant task |
| `frontend/src/types/api/pricing.generated.ts` | Add annual types |
| `frontend/components/landing/PricingSection.tsx` | Add toggle |
| `frontend/lib/utils/pricing.ts` | Add utility functions |
| `docs/db_datamodel.md` | Document new column |

---

## TDD Workflow

**MANDATORY**: Follow Red-Green-Refactor for ALL code changes.

```
1. RED: Write failing test first
2. GREEN: Write minimal code to pass
3. REFACTOR: Clean up while tests pass
```

---

## Validation Checklist

Before marking complete:

### Database
- [ ] Migration creates `plan_group_id` column
- [ ] Migration adds `pro_annual` plan
- [ ] Migration rollback works
- [ ] `docs/db_datamodel.md` updated

### Scheduled Task
- [ ] Task registered as `grant_monthly_quota`
- [ ] Task runs at 00:10 UTC daily
- [ ] Anniversary matching works correctly
- [ ] Idempotency prevents duplicates
- [ ] Only annual subscriptions processed
- [ ] Usage record created with correct data

### Backend API
- [ ] Pricing endpoint returns `annualPricing`
- [ ] `planGroupId` present in response
- [ ] Savings calculated correctly (17%)
- [ ] Switch interval endpoint works
- [ ] All unit tests pass (>= 85% coverage)
- [ ] All integration tests pass

### Frontend
- [ ] Toggle component renders correctly
- [ ] Toggle fires `onIntervalChange`
- [ ] Annual price shows monthly equivalent
- [ ] Savings badge displays
- [ ] All unit tests pass
- [ ] E2E tests pass
- [ ] No TypeScript errors
- [ ] No lint errors

---

## Agent Prompts

1. **Backend Implementation**: `docs/prompts/F082-backend-implementation-prompt.md`
2. **Frontend Implementation**: `docs/prompts/F082-frontend-implementation-prompt.md`
3. **Code Review**: `docs/prompts/F082-review-prompt.md`

---

## Launch Sequence

### Step 1: Launch Backend Developer Agent

```
You are an AI Developer Agent implementing the backend for F082: Annual Subscriptions.

**Design Document**: docs/design/DD-F082-Annual-Subscriptions.md
**Implementation Prompt**: docs/prompts/F082-backend-implementation-prompt.md

Please read BOTH documents completely, then implement the feature following TDD (RED-GREEN-REFACTOR).

Focus on:
1. Alembic migration with plan_group_id
2. Subscription tasks for monthly quota grants
3. Pricing service updates for plan grouping
4. Switch interval API endpoint

When complete, generate an implementation report in:
docs/reports/F082-backend-implementation-report.md
```

### Step 2: Launch Frontend Developer Agent

```
You are an AI Developer Agent implementing the frontend for F082: Annual Subscriptions.

**Design Document**: docs/design/DD-F082-Annual-Subscriptions.md
**Implementation Prompt**: docs/prompts/F082-frontend-implementation-prompt.md

Please read BOTH documents completely, then implement the feature following TDD.

Focus on:
1. TypeScript type updates
2. BillingIntervalToggle component
3. PricingSection updates
4. Billing settings page
5. E2E tests

When complete, generate an implementation report in:
docs/reports/F082-frontend-implementation-report.md
```

### Step 3: Launch Code Reviewer Agent

```
You are an AI Code Reviewer Agent reviewing the implementation of F082: Annual Subscriptions.

**Design Document**: docs/design/DD-F082-Annual-Subscriptions.md
**Review Prompt**: docs/prompts/F082-review-prompt.md

Please review all implemented code against the design document, checking:
- Database migration correctness
- Scheduled task logic
- API endpoint alignment
- Frontend component quality
- Test coverage (>= 85%)
- Documentation updates
- Security considerations

Generate a code review report with PASS/FAIL decision in:
docs/reports/F082-code-review-report.md
```

### Step 4: Launch Fixer Agent (If Review FAILS)

```
You are an AI Fixer Agent resolving code review issues for F082: Annual Subscriptions.

**Design Document**: docs/design/DD-F082-Annual-Subscriptions.md
**Failed Code Review Report**: docs/reports/F082-code-review-report.md

The code review FAILED. Please:
1. Read the review report and identify all CRITICAL and HIGH issues
2. Fix each issue while maintaining test coverage
3. Re-run tests to ensure all pass
4. Document fixes made

After fixing, request a NEW code review (return to Step 3).
```

---

## Quick Commands

```bash
# Run migration
cd backend && alembic upgrade head

# Run all F082 tests
pytest backend/tests/ -v -k "f082"

# Run with coverage
pytest backend/tests/ --cov=app --cov-report=term-missing -k "f082"

# Python type check
mypy backend/app/

# Python lint
ruff check backend/

# Frontend tests
cd frontend && npm run test

# Frontend lint
cd frontend && npm run lint && npm run type-check

# E2E tests
cd frontend && npm run test:e2e -- annual-subscription
```

---

## Success Criteria

### Functional Requirements
- [x] Users can toggle between monthly and annual pricing
- [x] Annual pricing shows 17% savings badge
- [x] Annual subscribers receive 240 min monthly on anniversary
- [x] Monthly subscribers can upgrade to annual with proration
- [x] Annual subscribers can schedule downgrade to monthly

### Technical Requirements
- [x] Database migration with rollback support
- [x] Scheduled task runs reliably at 00:10 UTC
- [x] API responds correctly with grouped pricing
- [x] Frontend toggle works with proper state
- [x] Test coverage >= 85%
- [x] All documentation updated

---

## Risk Mitigation

| Risk | Mitigation |
|------|------------|
| Migration failure | Test rollback in dev before prod |
| Task doesn't run | Verify cron schedule, add alerting |
| Duplicate grants | Idempotency check in task |
| Proration calculation wrong | Mock Stripe for testing, verify manually |
| Frontend type mismatch | Regenerate types from backend OpenAPI |

---

## Estimated Timeline

| Phase | Days | Description |
|-------|------|-------------|
| Phase 1 | 1 | Database migration |
| Phase 2 | 1 | Scheduled task |
| Phase 3 | 1 | Backend API |
| Phase 4 | 2 | Frontend |
| Phase 5 | 1 | Integration testing |
| Phase 6 | 1 | Review & fixes |
| **Total** | **7** | **Full implementation** |

---

## Dependencies

- F051 (Dynamic Pricing) - Must be complete
- F047 (Stripe Integration) - subscription_plans table exists
- Stripe account configured with annual price IDs

---

## Post-Implementation

After merge:
1. Run migration in staging: `alembic upgrade head`
2. Verify scheduled task runs: Check logs at 00:10 UTC
3. Create Stripe annual price in dashboard
4. Update seed data with real Stripe price IDs
5. Deploy to production
6. Monitor first annual subscription and quota grant
