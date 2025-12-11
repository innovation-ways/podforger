# Agent Launch Prompts: F089 - Unified Pricing & Upgrade Flow

**Feature ID**: F089
**Design Document**: `docs/design/DD-F089-Unified-Upgrade-Flow.md`
**Created**: 2025-12-11
**Workflow**: Workflow A - Full Pipeline (API changes, multi-component)

---

## Overview

This document contains the prompts to launch AI agents for implementing F089 - Unified Pricing & Upgrade Flow. This feature consolidates all upgrade paths into a single `/dashboard/upgrade` page and implements Stripe Checkout for subscription purchases.

**Agent Sequence:**
1. **Backend Developer Agent** - Implement backend API + tests
2. **Frontend Developer Agent** - Implement UI components + tests
3. **Code Reviewer Agent** - Review implementation against design
4. **Fixer Agent** - Fix any issues from code review (if needed)

---

## Pre-Flight Checklist

Before launching any agent:
- [ ] Design document approved: `docs/design/DD-F089-Unified-Upgrade-Flow.md`
- [ ] Git branch created: `git checkout -b feature/F089-unified-upgrade-flow`
- [ ] Development environment running: `docker compose up -d`
- [ ] Database seeded with annual plan: `psql -d podforger < database/seed/007_subscription_tiers.sql`

---

## Agent 1: Backend Developer Agent

### Pre-requisites

- [ ] Annual plan seeded in database (see seed file update below)
- [ ] Backend services running
- [ ] Database accessible

### Launch Prompt

```
You are an AI Backend Developer Agent implementing feature F089 - Unified Pricing & Upgrade Flow for PodForger.

## Your Task

Implement the backend API endpoints for the unified upgrade flow:
1. POST /api/v1/billing/subscriptions/checkout - Create Stripe Checkout session
2. GET /api/v1/pricing/upgrade-options - Get upgrade-eligible plans

## Required Reading (Read Completely Before Starting)

1. **Design Document**: docs/design/DD-F089-Unified-Upgrade-Flow.md
2. **Implementation Prompt**: docs/prompts/F089-backend-implementation-prompt.md
3. **CLAUDE.md**: PodForger coding guidelines
4. **docs/AI_DEVELOPMENT_GUIDELINE.md**: Quality standards and TDD requirements

## Key Requirements

1. **Workflow A - Full Pipeline**: New API endpoints require full validation
2. **TDD Mandatory**: Write tests FIRST (RED), then implementation (GREEN), then refactor
3. **Test Coverage**: Minimum 85% coverage on new code
4. **No Partial Implementations**: Complete the feature fully or document blockers

## Implementation Scope

### Files to Create:
- backend/app/schemas/billing_f089.py (or add to existing billing.py)
- backend/tests/unit/schemas/test_billing_schema_f089.py
- backend/tests/unit/api/test_billing_checkout_f089.py
- backend/tests/unit/api/test_pricing_upgrade_f089.py
- backend/tests/integration/api/test_upgrade_api_f089.py

### Files to Modify:
- backend/app/api/v1/billing.py (add checkout endpoint)
- backend/app/api/v1/pricing.py (add upgrade-options endpoint)
- backend/app/schemas/billing.py (add new schemas)
- backend/app/services/subscription_service.py (enhance if needed)

## API Contracts (Must Match Exactly)

### POST /api/v1/billing/subscriptions/checkout

Request:
```json
{
  "plan_id": 2,
  "billing_interval": "month",
  "success_url": "https://app.podforger.com/dashboard/settings/billing?success=true",
  "cancel_url": "https://app.podforger.com/dashboard/upgrade?cancelled=true"
}
```

Response:
```json
{
  "checkout_url": "https://checkout.stripe.com/pay/cs_xxx",
  "session_id": "cs_xxx"
}
```

### GET /api/v1/pricing/upgrade-options

Response:
```json
{
  "current_tier": "free",
  "current_sort_order": 1,
  "eligible_plans": [
    {
      "tier_name": "pro",
      "display_name": "Pro Tier",
      "sort_order": 2,
      "monthly_pricing": {
        "plan_id": 2,
        "price_cents": 1000,
        "billing_interval": "month"
      },
      "annual_pricing": {
        "plan_id": 3,
        "price_cents": 10000,
        "billing_interval": "year",
        "monthly_cost_cents": 833,
        "savings_percent": 17
      },
      "features": {
        "monthly_minutes_quota": 240,
        "max_podcasts": null,
        "max_episode_duration_minutes": 60,
        "retention_days": 365,
        "can_publish_publicly": true,
        "has_analytics": true
      }
    }
  ]
}
```

## Security Requirements

- Both endpoints require authentication (@require_user decorator)
- Validate plan_id against database
- Validate URLs (HttpUrl type in Pydantic)
- Return 409 if user already on requested tier
- No hardcoded Stripe keys (use settings)

## Deliverables

1. Working API endpoints with all tests passing
2. Test coverage report (≥85%)
3. Implementation report at: docs/reports/F089-backend-implementation-report.md

## Verification Commands

```bash
# Tests
pytest backend/tests/unit/schemas/test_billing_schema_f089.py -v
pytest backend/tests/unit/api/test_billing_checkout_f089.py -v
pytest backend/tests/unit/api/test_pricing_upgrade_f089.py -v
pytest backend/tests/integration/api/test_upgrade_api_f089.py -v

# Coverage
pytest --cov=backend/app/api/v1/billing \
       --cov=backend/app/api/v1/pricing \
       --cov=backend/app/schemas/billing \
       --cov-report=term-missing

# Linting & Type Checking
ruff check backend/app/api/v1/ backend/app/schemas/
mypy backend/app/api/v1/ backend/app/schemas/

# Security
bandit -r backend/app/api/v1/ backend/app/schemas/
```

Begin by reading the design document and implementation prompt completely, then start with the RED phase (write failing tests).
```

---

## Agent 2: Frontend Developer Agent

### Pre-requisites

- [ ] Backend API endpoints implemented and tested
- [ ] Backend implementation report exists
- [ ] Frontend development server running: `cd frontend && npm run dev`

### Launch Prompt

```
You are an AI Frontend Developer Agent implementing feature F089 - Unified Pricing & Upgrade Flow for PodForger.

## Your Task

Implement the frontend components for the unified upgrade flow:
1. New /dashboard/upgrade page
2. UpgradePlanCard and CurrentPlanBadge components
3. useUpgrade hook for API calls
4. Update all CTAs to route to /dashboard/upgrade
5. Fix auth state on /pricing page

## Required Reading (Read Completely Before Starting)

1. **Design Document**: docs/design/DD-F089-Unified-Upgrade-Flow.md
2. **Implementation Prompt**: docs/prompts/F089-frontend-implementation-prompt.md
3. **CLAUDE.md**: PodForger coding guidelines
4. **docs/AI_DEVELOPMENT_GUIDELINE.md**: Quality standards and TDD requirements

## Key Requirements

1. **TDD Mandatory**: Write tests FIRST (RED), then implementation (GREEN), then refactor
2. **Test Coverage**: Minimum 85% coverage on new components
3. **All CTAs Unified**: Every upgrade path goes to /dashboard/upgrade
4. **No Partial Implementations**: Complete the feature fully

## Implementation Scope

### Files to Create:
- frontend/app/(dashboard)/dashboard/upgrade/page.tsx
- frontend/components/upgrade/CurrentPlanBadge.tsx
- frontend/components/upgrade/UpgradePlanCard.tsx
- frontend/components/upgrade/index.ts
- frontend/lib/api/upgrade.ts
- frontend/lib/hooks/useUpgrade.ts
- frontend/src/types/api/upgrade.generated.ts
- frontend/tests/unit/components/upgrade/CurrentPlanBadge.test.tsx
- frontend/tests/unit/components/upgrade/UpgradePlanCard.test.tsx
- frontend/tests/unit/hooks/useUpgrade.test.ts
- frontend/tests/e2e/specs/upgrade-flow.spec.ts

### Files to Modify:
- frontend/components/tier/UpgradeBanner.tsx (update CTA route)
- frontend/components/tier/UpgradeModal.tsx (update CTA route)
- frontend/components/pricing/PricingTable.tsx (update CTA route + add interval prop)
- frontend/app/(dashboard)/dashboard/settings/billing/page.tsx (update CTA route)
- frontend/app/pricing/page.tsx (fix auth state + add billing toggle)
- frontend/app/(dashboard)/billing/upgrade/page.tsx (add redirect to new page)

## CTA Routing Updates (CRITICAL)

All upgrade CTAs must route to `/dashboard/upgrade`:

| Component | Current Route | New Route |
|-----------|---------------|-----------|
| UpgradeBanner | /pricing | /dashboard/upgrade |
| UpgradeModal | /settings/billing?upgrade=pro | /dashboard/upgrade |
| PricingTable (auth) | /settings/billing?upgrade=X | /dashboard/upgrade |
| PricingTable (guest) | /signup?plan=X | /signup?redirect=/dashboard/upgrade |
| Billing Page | /pricing?upgrade=X | /dashboard/upgrade |

## Key Technical Details

1. **BillingIntervalToggle**: Reuse existing component on upgrade page
2. **React Query**: Use TanStack Query with 1-hour stale time for upgrade-options
3. **Stripe Checkout**: Redirect via window.location.href on successful checkout creation
4. **Auth State Fix**: Use useSession() directly on /pricing page, not useAuth() hook

## Deliverables

1. Working upgrade page and components
2. All CTAs routing correctly
3. E2E tests passing
4. Implementation report at: docs/reports/F089-frontend-implementation-report.md

## Verification Commands

```bash
# Unit Tests
npm run test -- --testPathPattern="upgrade"

# E2E Tests
npx playwright test tests/e2e/specs/upgrade-flow.spec.ts

# Type Check
npm run type-check

# Lint
npm run lint

# Build
npm run build
```

Begin by reading the design document and implementation prompt completely, then start with the RED phase (write failing tests).
```

---

## Agent 3: Code Reviewer Agent

### Pre-requisites

- [ ] Backend implementation complete
- [ ] Frontend implementation complete
- [ ] Both implementation reports exist
- [ ] All tests passing

### Launch Prompt

```
You are an AI Code Reviewer Agent reviewing feature F089 - Unified Pricing & Upgrade Flow for PodForger.

## Your Task

Review the complete implementation of F089 against the design document and PodForger quality standards.

## Required Reading

1. **Design Document**: docs/design/DD-F089-Unified-Upgrade-Flow.md
2. **Review Prompt**: docs/prompts/F089-review-prompt.md
3. **Backend Report**: docs/reports/F089-backend-implementation-report.md
4. **Frontend Report**: docs/reports/F089-frontend-implementation-report.md
5. **CLAUDE.md**: PodForger coding guidelines

## Files to Review

### Backend:
- backend/app/api/v1/billing.py - New checkout endpoint
- backend/app/api/v1/pricing.py - New upgrade-options endpoint
- backend/app/schemas/billing.py - New schemas
- backend/app/services/subscription_service.py - Enhanced methods (if modified)
- All F089 test files

### Frontend:
- frontend/app/(dashboard)/dashboard/upgrade/page.tsx - New upgrade page
- frontend/components/upgrade/* - New components
- frontend/lib/api/upgrade.ts - API client
- frontend/lib/hooks/useUpgrade.ts - React Query hooks
- All CTA routing updates (6 files)
- All F089 test files

### Seed Data:
- database/seed/007_subscription_tiers.sql - Annual plan addition

## Critical Review Checklist

### API Alignment (CRITICAL)
- [ ] POST /api/v1/billing/subscriptions/checkout matches frontend call
- [ ] GET /api/v1/pricing/upgrade-options matches frontend types
- [ ] Request schemas match TypeScript interfaces
- [ ] Response schemas match TypeScript types

### Security (CRITICAL)
- [ ] Both endpoints require authentication
- [ ] plan_id validated against database
- [ ] URLs validated (HttpUrl type)
- [ ] No hardcoded Stripe keys
- [ ] 409 returned if already on tier

### CTA Routing (HIGH)
- [ ] UpgradeBanner routes to /dashboard/upgrade
- [ ] UpgradeModal routes to /dashboard/upgrade
- [ ] PricingTable (auth) routes to /dashboard/upgrade
- [ ] PricingTable (guest) routes to /signup?redirect=/dashboard/upgrade
- [ ] Billing page routes to /dashboard/upgrade
- [ ] No references to old routes remain

### Annual Billing (HIGH)
- [ ] BillingIntervalToggle on upgrade page
- [ ] BillingIntervalToggle on pricing page
- [ ] Toggle state propagates to plan cards
- [ ] Correct plan_id used based on interval

### TDD Compliance (CRITICAL)
- [ ] Tests exist for all new endpoints
- [ ] Tests exist for all new components
- [ ] Tests exist for React Query hooks
- [ ] E2E tests cover upgrade flow
- [ ] Test coverage >= 85%

## Severity Levels

- **CRITICAL**: Must fix before merge (security, API mismatch, broken flow)
- **HIGH**: Should fix before merge (missing CTAs, incorrect routing)
- **MEDIUM**: Can defer (style, minor refactoring)
- **LOW**: Nice to have (suggestions)

## Pass/Fail Criteria

**PASS**: Zero CRITICAL + Zero HIGH issues
**FAIL**: Any CRITICAL or unresolved HIGH issues

## Deliverable

Generate code review report at: docs/reports/F089-code-review-report.md

Include:
- Overall PASS/FAIL decision
- Test coverage for backend and frontend
- Issue counts by severity
- Detailed findings with file and line references
- Checklist results (API, Security, CTA, Annual, TDD)
- Required fixes (if FAIL)

## Verification Commands

```bash
# Backend
pytest backend/tests/ -v --tb=short
pytest --cov=backend/app/api/v1/billing --cov=backend/app/api/v1/pricing --cov-report=term-missing
ruff check backend/app/api/v1/ backend/app/schemas/
mypy backend/app/api/v1/ backend/app/schemas/
bandit -r backend/app/api/v1/

# Frontend
npm run test -- --testPathPattern="upgrade"
npx playwright test tests/e2e/specs/upgrade-flow.spec.ts
npm run type-check
npm run lint
npm run build
```

Begin by reading the design document and review prompt, then systematically review each file.
```

---

## Agent 4: Fixer Agent (If Code Review Fails)

### Pre-requisites

- [ ] Code review report exists with FAIL status
- [ ] Issues clearly documented with file paths and line numbers

### Launch Prompt

```
You are an AI Fixer Agent resolving code review issues for feature F089 - Unified Pricing & Upgrade Flow.

## Your Task

Fix all CRITICAL and HIGH issues identified in the code review report.

## Required Reading

1. **Design Document**: docs/design/DD-F089-Unified-Upgrade-Flow.md
2. **Code Review Report**: docs/reports/F089-code-review-report.md (FAILED)
3. **CLAUDE.md**: PodForger coding guidelines

## Issues to Fix

[The code review report contains specific issues with file paths and line numbers]

## Fix Process

For each CRITICAL and HIGH issue:

1. **Read** the issue description carefully
2. **Understand** why it's a problem (reference design doc)
3. **Fix** the issue while maintaining test coverage
4. **Verify** the fix doesn't break existing tests
5. **Document** what you changed

## Common F089 Issues and Fixes

### API Mismatch
- Ensure frontend types match backend schemas exactly
- Check camelCase (frontend) vs snake_case (backend) conversion

### CTA Routing
- Search for old routes: /pricing?upgrade=, /settings/billing?upgrade=
- Replace all with /dashboard/upgrade or /signup?redirect=/dashboard/upgrade

### Authentication
- Ensure @require_user or get_current_user dependency on endpoints
- Use useSession() not useAuth() for auth state checks

### Annual Billing
- Verify plan_group_id links monthly and annual variants
- Ensure correct plan_id passed based on billing_interval state

## Requirements

- All existing tests must pass after fixes
- Test coverage must remain ≥85%
- No new CRITICAL or HIGH issues introduced
- All fixes must align with design document

## Verification After Fixes

```bash
# Backend
pytest backend/tests/ -v
pytest --cov=backend/app/api/v1/billing --cov=backend/app/api/v1/pricing --cov-report=term-missing
ruff check backend/app/api/v1/
mypy backend/app/api/v1/

# Frontend
npm run test -- --testPathPattern="upgrade"
npx playwright test tests/e2e/specs/upgrade-flow.spec.ts
npm run type-check
npm run lint
npm run build
```

## Deliverable

After fixing all issues, request a NEW code review:
"Fixes complete. Please re-run Code Reviewer Agent."

Do NOT modify the code review report - a new review will generate an updated report.
```

---

## Workflow Summary

```
+-----------------------------------------------------------------------+
|                      F089 AGENT WORKFLOW                               |
+-----------------------------------------------------------------------+
|                                                                        |
|  0. Pre-Flight                                                         |
|     +-- Seed database with annual plan                                 |
|     +-- Create feature branch                                          |
|     +-- Review design document                                         |
|                                                                        |
|  1. Backend Developer Agent                                            |
|     +-- Read design + implementation prompt                            |
|     +-- Write tests (RED)                                              |
|     +-- Implement endpoints (GREEN)                                    |
|     +-- Refactor                                                       |
|     +-- Generate backend report                                        |
|                                                                        |
|  2. Frontend Developer Agent                                           |
|     +-- Read design + implementation prompt                            |
|     +-- Write tests (RED)                                              |
|     +-- Implement components (GREEN)                                   |
|     +-- Update all CTAs                                                |
|     +-- Generate frontend report                                       |
|                                                                        |
|  3. Code Reviewer Agent                                                |
|     +-- Read design + implementation reports                           |
|     +-- Review backend files                                           |
|     +-- Review frontend files                                          |
|     +-- Check all CTAs updated                                         |
|     +-- Generate review report (PASS/FAIL)                             |
|                                                                        |
|  4. Fixer Agent (if FAIL)                                              |
|     +-- Read review report                                             |
|     +-- Fix CRITICAL and HIGH issues                                   |
|     +-- Verify tests pass                                              |
|     +-- Request new review                                             |
|                                                                        |
|  Loop until: Code Review PASSES                                        |
|                                                                        |
|  5. Human Approval                                                     |
|     +-- Final review                                                   |
|     +-- Create PR                                                      |
|     +-- Merge to main                                                  |
|                                                                        |
+-----------------------------------------------------------------------+
```

---

## Git Commands

### Start Feature
```bash
git checkout main
git pull origin main
git checkout -b feature/F089-unified-upgrade-flow
```

### Seed Annual Plan
```bash
# Apply updated seed file
psql -d podforger < database/seed/007_subscription_tiers.sql
```

### After Backend Implementation
```bash
git add backend/ database/
git commit -m "F089: Add backend API for unified upgrade flow

- Add POST /billing/subscriptions/checkout endpoint
- Add GET /pricing/upgrade-options endpoint
- Add SubscriptionCheckoutRequest/Response schemas
- Add UpgradeEligiblePlansResponse schema
- Add unit and integration tests
- Update seed with pro_annual plan (plan_group_id=1)

Test coverage: XX%"
```

### After Frontend Implementation
```bash
git add frontend/
git commit -m "F089: Add frontend for unified upgrade flow

- Add /dashboard/upgrade page with plan cards
- Add CurrentPlanBadge and UpgradePlanCard components
- Add useUpgrade hook with React Query
- Update all CTAs to route to /dashboard/upgrade:
  - UpgradeBanner
  - UpgradeModal
  - PricingTable
  - Billing page
- Fix auth state on /pricing page
- Add redirect from /billing/upgrade to /dashboard/upgrade
- Add unit tests and E2E tests

Test coverage: XX%"
```

### After Code Review Pass
```bash
git push -u origin feature/F089-unified-upgrade-flow
gh pr create --title "F089: Unified Pricing & Upgrade Flow" --body "## Summary

Consolidates all upgrade paths into a single /dashboard/upgrade page and implements Stripe Checkout for subscription purchases.

### Changes

**Backend:**
- POST /api/v1/billing/subscriptions/checkout - Create Stripe Checkout session
- GET /api/v1/pricing/upgrade-options - Get upgrade-eligible plans
- Annual plan variant (pro_annual) with plan_group_id linking

**Frontend:**
- New /dashboard/upgrade page
- CurrentPlanBadge and UpgradePlanCard components
- useUpgrade hook with React Query
- All CTAs unified to single route
- Fixed auth state on /pricing page

### Testing
- Backend unit tests: XX% coverage
- Frontend unit tests: XX% coverage
- E2E tests: upgrade-flow.spec.ts passing

### Related
- Design Doc: docs/design/DD-F089-Unified-Upgrade-Flow.md
- Completes F082 annual billing toggle
- Fixes circular redirect bugs

## Test Plan
- [ ] Verify /dashboard/upgrade shows current plan
- [ ] Verify billing toggle switches between monthly/annual
- [ ] Verify Stripe Checkout redirect works
- [ ] Verify all CTAs route correctly
- [ ] Verify /pricing shows correct auth state"
```

---

## Troubleshooting

### Common Issues

**Stripe Test Mode**
- Ensure STRIPE_SECRET_KEY is set to test key (sk_test_...)
- Use test card: 4242 4242 4242 4242

**Database Not Updated**
- Run: `psql -d podforger < database/seed/007_subscription_tiers.sql`
- Verify: `SELECT * FROM subscription_plans WHERE name = 'pro_annual';`

**Frontend Build Fails**
- Check TypeScript types match backend response
- Run: `npm run type-check` for specific errors

**Tests Fail**
- Ensure backend is running for integration tests
- Check test database is seeded correctly

---

**Document End**
