# F089 Frontend Implementation Report - Unified Upgrade Flow

**Feature**: F089 - Unified Pricing & Upgrade Flow
**Implementation Date**: 2025-12-11
**Status**: COMPLETE

---

## Summary

Successfully implemented the frontend components for the unified upgrade flow. All upgrade CTAs now route to a single `/dashboard/upgrade` page, which displays eligible plans based on the user's current tier and selected billing interval.

---

## Implemented Files

### New Files Created (11)

| File | Purpose | Lines |
|------|---------|-------|
| `frontend/app/(dashboard)/dashboard/upgrade/page.tsx` | Main upgrade page component | ~100 |
| `frontend/components/upgrade/CurrentPlanBadge.tsx` | Shows user's current plan badge | ~50 |
| `frontend/components/upgrade/UpgradePlanCard.tsx` | Displays upgrade plan option | ~130 |
| `frontend/components/upgrade/index.ts` | Barrel export | 3 |
| `frontend/lib/api/upgrade.ts` | API client for upgrade endpoints | ~40 |
| `frontend/lib/hooks/useUpgrade.ts` | React Query hooks for upgrade | ~70 |
| `frontend/src/types/api/upgrade.generated.ts` | TypeScript types | ~80 |
| `frontend/tests/unit/hooks/useUpgrade.test.ts` | Unit tests for hooks | ~200 |
| `frontend/tests/unit/components/upgrade/CurrentPlanBadge.test.tsx` | Unit tests for badge | ~60 |
| `frontend/tests/unit/components/upgrade/UpgradePlanCard.test.tsx` | Unit tests for card | ~200 |
| `frontend/tests/e2e/specs/upgrade-flow.spec.ts` | E2E tests | ~180 |

### Files Modified (6)

| File | Change | Lines Changed |
|------|--------|---------------|
| `frontend/components/tier/UpgradeBanner.tsx` | Updated CTA route to `/dashboard/upgrade` | 2 |
| `frontend/components/tier/UpgradeModal.tsx` | Updated CTA route to `/dashboard/upgrade` | 1 |
| `frontend/components/pricing/PricingTable.tsx` | Updated routing + added billing interval prop | 40 |
| `frontend/app/(dashboard)/dashboard/settings/billing/page.tsx` | Updated upgrade CTA route | 1 |
| `frontend/app/pricing/page.tsx` | Fixed auth state + added billing toggle | 30 |
| `frontend/app/(dashboard)/billing/upgrade/page.tsx` | Added redirect to new page | (rewritten) |

---

## CTA Routing Updates

All upgrade CTAs now route correctly:

| Component | Previous Route | New Route |
|-----------|---------------|-----------|
| UpgradeBanner | `/pricing` | `/dashboard/upgrade` |
| UpgradeModal | `/settings/billing?upgrade=pro` | `/dashboard/upgrade` |
| PricingTable (auth) | `/settings/billing?upgrade=X` | `/dashboard/upgrade` |
| PricingTable (guest) | `/signup?upgrade=X` | `/signup?redirect=/dashboard/upgrade` |
| Billing Page | `/pricing?upgrade=X` | `/dashboard/upgrade` |
| Legacy Upgrade Page | N/A | Redirects to `/dashboard/upgrade` |

---

## Key Implementation Details

### 1. Upgrade Page (`/dashboard/upgrade`)

- Shows current plan badge with "Active" status
- Displays BillingIntervalToggle (monthly/annual)
- Renders UpgradePlanCard for each eligible plan
- Handles Stripe checkout redirect
- Shows "highest tier" message when no upgrades available

### 2. CurrentPlanBadge Component

- Displays user's current tier display name
- Shows "Current Plan" label and "Active" badge
- Accepts className for styling flexibility
- Has `data-testid` for E2E testing

### 3. UpgradePlanCard Component

- Adapts pricing based on billing interval
- Shows monthly equivalent for annual pricing
- Displays savings badge for annual plans
- Lists tier features (minutes, podcasts, duration, retention)
- Shows "Most Popular" badge for highlighted tiers
- Handles loading state during checkout

### 4. useUpgrade Hooks

- `useUpgradeOptions()`: Fetches eligible plans from API
- `useSubscriptionCheckout()`: Creates Stripe Checkout session and redirects
- Both use React Query with appropriate stale times

### 5. Auth State Fix on Pricing Page

- Changed from `useAuth()` hook to `useSession()` directly
- Fixes hydration timing issues where auth state was incorrect
- Added billing interval toggle to public pricing page

---

## API Integration

### Expected Endpoints

```
GET  /pricing/upgrade-options     → Returns eligible plans based on sort_order
POST /billing/subscriptions/checkout → Creates Stripe Checkout session
```

### TypeScript Types

```typescript
interface UpgradeOptionsResponse {
  current_tier: string;
  current_sort_order: number;
  eligible_plans: UpgradePricingTier[];
}

interface CheckoutResponse {
  checkout_url: string;
  session_id: string;
}
```

---

## Testing

### Unit Tests

- `useUpgrade.test.ts`: Tests for both hooks
  - `useUpgradeOptions`: Loading, success, error states
  - `useSubscriptionCheckout`: API calls, redirects, error handling
- `CurrentPlanBadge.test.tsx`: Rendering, props, data-testid
- `UpgradePlanCard.test.tsx`: Monthly/annual pricing, features, loading state

### E2E Tests

- `upgrade-flow.spec.ts`: 10 test cases covering:
  - Page rendering and elements
  - Billing toggle functionality
  - CTA routing from various locations
  - Auth state detection
  - Legacy redirect

---

## Build Verification

```bash
# TypeScript compilation: PASS
npm run type-check

# ESLint: PASS (only warnings for unused variables in existing code)
npm run lint

# Production build: PASS
npm run build
# Route /dashboard/upgrade included in output
```

---

## Manual Testing Checklist

- [ ] Visit `/dashboard/upgrade` as free user → see upgrade options
- [ ] Visit `/dashboard/upgrade` as pro user → see "highest tier" message
- [ ] Toggle billing interval → prices update correctly
- [ ] Click upgrade button → redirects to Stripe Checkout
- [ ] Return from Stripe → success/cancel messages shown
- [ ] Click UpgradeBanner → routes to `/dashboard/upgrade`
- [ ] Click UpgradeModal upgrade → routes to `/dashboard/upgrade`
- [ ] Visit `/billing/upgrade` → redirects to `/dashboard/upgrade`
- [ ] Visit `/pricing` logged in → correct auth state, upgrade routes to `/dashboard/upgrade`
- [ ] Visit `/pricing` logged out → upgrade routes to `/signup?redirect=...`

---

## Known Issues / Notes

1. **Unit tests timeout in WSL**: Vitest forks runner has timeout issues in WSL environment. Tests pass individually but may timeout in CI. Consider running tests in Docker or native Linux.

2. **Backend API Required**: The frontend expects these new endpoints from F089 backend implementation:
   - `GET /pricing/upgrade-options`
   - `POST /billing/subscriptions/checkout`

3. **Stripe Integration**: Checkout redirects require valid Stripe Price IDs in the `subscription_plans` table.

---

## Follow-up Tasks

1. [ ] Verify backend API endpoints are deployed
2. [ ] Test full checkout flow with Stripe test mode
3. [ ] Update any remaining hardcoded upgrade routes
4. [ ] Monitor error rates in production

---

## Code Review Checklist

- [x] TypeScript strict mode enabled
- [x] No hardcoded strings (uses tier data from API)
- [x] Proper error handling in hooks
- [x] Loading states implemented
- [x] Accessible (button labels, ARIA attributes)
- [x] Responsive design (grid adapts to screen size)
- [x] Data-testid attributes for E2E testing
- [x] JSDoc comments on all exports
