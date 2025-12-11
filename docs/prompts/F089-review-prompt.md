# F089 Code Review Prompt

**Feature ID**: F089 - Unified Pricing & Upgrade Flow
**Design Document**: `docs/design/DD-F089-Unified-Upgrade-Flow.md`
**Implementation Reports**:
- `docs/reports/F089-backend-implementation-report.md`
- `docs/reports/F089-frontend-implementation-report.md`

---

## Instructions for AI Code Reviewer Agent

You are reviewing the implementation of F089 - Unified Pricing & Upgrade Flow. This feature consolidates all upgrade paths into a single `/dashboard/upgrade` page and implements Stripe Checkout for subscription purchases.

---

## Review Scope

### Backend Files to Review:
- `backend/app/api/v1/billing.py` - New checkout endpoint
- `backend/app/api/v1/pricing.py` - New upgrade-options endpoint
- `backend/app/schemas/billing.py` - New schemas
- `backend/app/services/subscription_service.py` - Enhanced methods
- `backend/tests/unit/schemas/test_billing_schema_f089.py`
- `backend/tests/unit/api/test_billing_checkout_f089.py`
- `backend/tests/unit/api/test_pricing_upgrade_f089.py`
- `backend/tests/integration/api/test_upgrade_api_f089.py`

### Frontend Files to Review:
- `frontend/app/(dashboard)/dashboard/upgrade/page.tsx` - New upgrade page
- `frontend/components/upgrade/CurrentPlanBadge.tsx` - New component
- `frontend/components/upgrade/UpgradePlanCard.tsx` - New component
- `frontend/lib/api/upgrade.ts` - API client
- `frontend/lib/hooks/useUpgrade.ts` - React Query hooks
- `frontend/components/tier/UpgradeBanner.tsx` - CTA routing update
- `frontend/components/tier/UpgradeModal.tsx` - CTA routing update
- `frontend/components/pricing/PricingTable.tsx` - CTA routing update
- `frontend/app/(dashboard)/dashboard/settings/billing/page.tsx` - CTA routing update
- `frontend/app/pricing/page.tsx` - Auth state fix
- `frontend/app/(dashboard)/billing/upgrade/page.tsx` - Redirect
- `frontend/tests/unit/components/upgrade/*.test.tsx`
- `frontend/tests/unit/hooks/useUpgrade.test.ts`
- `frontend/tests/e2e/specs/upgrade-flow.spec.ts`

### Seed Data to Review:
- `database/seed/007_subscription_tiers.sql` - Annual plan addition

---

## Review Checklists

### 1. API Endpoint Alignment Verification ⚠️ CRITICAL

**Triggered**: New API endpoints added

| Backend URL | Frontend URL | Match? |
|-------------|--------------|--------|
| POST /api/v1/billing/subscriptions/checkout | /api/v1/billing/subscriptions/checkout | [ ] |
| GET /api/v1/pricing/upgrade-options | /api/v1/pricing/upgrade-options | [ ] |

**Verification Steps**:
- [ ] Backend routes match frontend API calls exactly
- [ ] Request schemas match TypeScript interfaces
- [ ] Response schemas match TypeScript types
- [ ] Error responses handled correctly in frontend

---

### 2. TDD Compliance Verification ⚠️ CRITICAL

**Verification Steps**:
- [ ] Tests exist for all new backend endpoints
- [ ] Tests exist for all new frontend components
- [ ] Tests exist for React Query hooks
- [ ] E2E tests cover the upgrade flow
- [ ] Test coverage >= 85%

**Test Files Required**:
- [ ] `test_billing_schema_f089.py` - Schema validation tests
- [ ] `test_billing_checkout_f089.py` - Checkout endpoint tests
- [ ] `test_pricing_upgrade_f089.py` - Upgrade options tests
- [ ] `test_upgrade_api_f089.py` - Integration tests
- [ ] `CurrentPlanBadge.test.tsx` - Component tests
- [ ] `UpgradePlanCard.test.tsx` - Component tests
- [ ] `useUpgrade.test.ts` - Hook tests
- [ ] `upgrade-flow.spec.ts` - E2E tests

---

### 3. Seed Data Verification ⚠️ HIGH

**Verification Steps**:
- [ ] Annual plan added with correct values:
  - name: `pro_annual`
  - price_cents: 10000 ($100/year)
  - billing_interval: `year`
  - plan_group_id: 1 (same as pro monthly)
- [ ] Pro monthly updated with plan_group_id: 1
- [ ] Seed SQL is idempotent (uses ON CONFLICT)
- [ ] Seed can be run multiple times without errors

---

### 4. Security Verification ⚠️ HIGH

**Verification Steps**:
- [ ] Checkout endpoint requires authentication
- [ ] Upgrade options endpoint requires authentication
- [ ] plan_id validated against database
- [ ] URLs validated (HttpUrl type)
- [ ] No hardcoded Stripe keys
- [ ] User cannot upgrade to same tier (409 check)

---

### 5. CTA Routing Verification ⚠️ HIGH

**All CTAs must route to `/dashboard/upgrade`**:

| Component | File | Expected Route |
|-----------|------|----------------|
| UpgradeBanner | `components/tier/UpgradeBanner.tsx` | `/dashboard/upgrade` |
| UpgradeModal | `components/tier/UpgradeModal.tsx` | `/dashboard/upgrade` |
| PricingTable (auth) | `components/pricing/PricingTable.tsx` | `/dashboard/upgrade` |
| PricingTable (guest) | `components/pricing/PricingTable.tsx` | `/signup?redirect=/dashboard/upgrade` |
| Billing Page | `settings/billing/page.tsx` | `/dashboard/upgrade` |

**Verification Steps**:
- [ ] No references to old routes (`/pricing?upgrade=`, `/settings/billing?upgrade=`)
- [ ] No circular redirects remain
- [ ] Guest users redirected to signup with redirect param
- [ ] Legacy `/billing/upgrade` redirects to new page

---

### 6. Annual Billing Toggle Verification ⚠️ HIGH

**Verification Steps**:
- [ ] BillingIntervalToggle component used on `/dashboard/upgrade`
- [ ] BillingIntervalToggle component used on `/pricing`
- [ ] Toggle state properly propagated to plan cards
- [ ] Annual pricing shows effective monthly cost
- [ ] Savings percentage displayed correctly (17%)
- [ ] Correct plan_id used based on interval (monthly vs annual)

---

### 7. Stripe Checkout Flow Verification ⚠️ HIGH

**Verification Steps**:
- [ ] Checkout session created with correct mode: `subscription`
- [ ] success_url and cancel_url properly configured
- [ ] User metadata included in session
- [ ] Redirect to Stripe Checkout works
- [ ] Success/cancel URL params handled on return

---

### 8. UI/UX Verification 📊 MEDIUM

**Verification Steps**:
- [ ] Current plan badge shows "Current Plan" and "Active"
- [ ] Upgrade cards display all required info (price, features)
- [ ] Loading states shown during API calls
- [ ] Error states handled gracefully
- [ ] No console errors or warnings
- [ ] Responsive design (mobile/desktop)

---

### 9. Performance Verification 📊 MEDIUM

**Verification Steps**:
- [ ] upgrade-options endpoint returns < 200ms
- [ ] React Query caching configured (1 hour stale time)
- [ ] No unnecessary re-renders
- [ ] No duplicate API calls

---

## Code Review Severity Levels

### CRITICAL 🔴 (Must Fix Before Merge)
- API endpoint URL mismatches
- Missing authentication on protected endpoints
- Security vulnerabilities (SQL injection, XSS)
- Test coverage < 85%
- Broken Stripe integration

### HIGH 🟠 (Should Fix Before Merge)
- CTA routing not updated
- Annual toggle not working
- Seed data incorrect
- Missing error handling
- Incorrect pricing display

### MEDIUM 🟡 (Should Fix, Can Defer)
- Suboptimal React patterns
- Missing loading states
- UI polish issues
- Performance optimizations

### LOW ⚪ (Nice to Have)
- Code style suggestions
- Documentation improvements
- Variable naming

---

## Review PASS/FAIL Decision

**PASS**: Zero CRITICAL + Zero HIGH issues
**FAIL**: Any CRITICAL or unresolved HIGH issues

---

## Output

Generate code review report at: `docs/reports/F089-code-review-report.md`

Include:
1. Files reviewed
2. Issues found (categorized by severity)
3. Test coverage report
4. PASS/FAIL decision
5. Required fixes (if FAIL)

---

## Code Review Report Template

```markdown
# F089 Code Review Report

**Feature**: F089 - Unified Pricing & Upgrade Flow
**Review Date**: YYYY-MM-DD
**Reviewer**: AI Code Reviewer Agent
**Decision**: PASS / FAIL

## Summary

[Brief summary of review findings]

## Files Reviewed

### Backend
- [ ] billing.py - [PASS/FAIL] - [Notes]
- [ ] pricing.py - [PASS/FAIL] - [Notes]
- [ ] schemas/billing.py - [PASS/FAIL] - [Notes]

### Frontend
- [ ] dashboard/upgrade/page.tsx - [PASS/FAIL] - [Notes]
- [ ] components/upgrade/* - [PASS/FAIL] - [Notes]
- [ ] CTA routing updates - [PASS/FAIL] - [Notes]

### Tests
- [ ] Backend unit tests - [PASS/FAIL] - [Coverage: X%]
- [ ] Frontend unit tests - [PASS/FAIL] - [Coverage: X%]
- [ ] E2E tests - [PASS/FAIL] - [X/Y passing]

## Issues Found

### CRITICAL 🔴
[List any critical issues]

### HIGH 🟠
[List any high severity issues]

### MEDIUM 🟡
[List any medium severity issues]

### LOW ⚪
[List any low severity issues]

## Checklist Results

| Checklist | Result |
|-----------|--------|
| API Endpoint Alignment | ✅/❌ |
| TDD Compliance | ✅/❌ |
| Seed Data | ✅/❌ |
| Security | ✅/❌ |
| CTA Routing | ✅/❌ |
| Annual Billing Toggle | ✅/❌ |
| Stripe Checkout | ✅/❌ |

## Test Coverage

- Backend: X% (target: 85%)
- Frontend: X% (target: 85%)

## Required Fixes

[If FAIL, list required fixes before merge]

## Recommendations

[Optional suggestions for improvements]
```
