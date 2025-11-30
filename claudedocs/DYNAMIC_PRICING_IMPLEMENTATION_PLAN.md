# Dynamic Pricing Implementation Plan

**Document ID**: F051-Dynamic-Pricing
**Created**: 2025-11-30
**Status**: Planning
**Priority**: High

## Executive Summary

This document outlines the implementation plan to make all pricing, tier limits, and upgrade messaging **dynamic** across the entire PodForger application. Currently, pricing values are hardcoded in multiple frontend components, leading to inconsistencies and manual maintenance overhead.

---

## 1. Current State Analysis

### 1.1 Hardcoded Values Found

| File | Line | Hardcoded Value | Issue |
|------|------|-----------------|-------|
| `components/landing/PricingSection.tsx` | 21-76 | `PRICING_TIERS` array with $0, $19, Custom | **CRITICAL**: Wrong prices ($19 vs $10), wrong features (1 podcast, 5 episodes vs 30 min, 3 podcasts) |
| `components/pricing/PricingTable.tsx` | 90 | `$10` | Hardcoded Pro price |
| `components/tier/UpgradeModal.tsx` | 102 | "240 minutes of audio per month" | Hardcoded quota |
| `components/tier/UpgradeModal.tsx` | 110 | "60-minute episode duration" | Hardcoded limit |
| `components/tier/UpgradeModal.tsx` | 122-123 | `$10/mo` | Hardcoded price |
| `components/tier/UpgradeBanner.tsx` | 120 | "240 minutes/month" | Hardcoded Pro quota |
| `app/(dashboard)/dashboard/settings/billing/page.tsx` | 46-71 | Entire "Free Plan" section | Hardcoded with wrong features |

### 1.2 Existing Dynamic Infrastructure

**What's Already Working:**
- `GET /api/v1/tiers` - Returns tier configurations (quotas, features) ✅
- `GET /api/v1/users/me/tier` - Returns user's current tier with usage ✅
- `GET /api/v1/billing/plans` - Returns subscription plans ✅
- `useTiers()` hook - Fetches tier comparison data ✅
- `useTierData()` hook - Fetches user's tier info ✅
- `PricingTable.tsx` - **Partially** uses dynamic data ✅

**What's Missing:**
- **Pricing data** not included in `/tiers` response
- No unified endpoint combining tier config + pricing
- Landing page `PricingSection.tsx` completely ignores API
- Upgrade prompts use hardcoded values instead of tier data
- Admin panel has no pricing management UI

---

## 2. Solution Architecture

### 2.1 New API Endpoint: `GET /api/v1/pricing`

Create a unified pricing endpoint that combines `subscription_plans` + `tier_configurations`.

**Request:**
```http
GET /api/v1/pricing
```

**Response Schema:**
```typescript
interface PricingTier {
  // From tier_configurations
  tierName: string;           // 'free', 'pro'
  displayName: string;        // 'Free Tier', 'Pro Tier'
  description: string | null;
  monthlyMinutesQuota: number;
  maxPodcasts: number | null; // null = unlimited
  maxEpisodeDurationMinutes: number;
  retentionDays: number;
  features: {
    canPublishPublicly: boolean;
    hasAnalytics: boolean;
    hasYoutubeIntegration: boolean;
    hasRssFeeds: boolean;
  };

  // From subscription_plans (NEW)
  pricing: {
    priceCents: number;       // 0, 1000
    currency: string;         // 'USD'
    billingInterval: string;  // 'month', 'year'
    stripePriceId: string | null;
  } | null;  // null for tiers without paid plans (e.g., Creator placeholder)

  // UI hints
  isHighlighted: boolean;     // true for Pro
  ctaText: string;            // 'Get Started Free', 'Upgrade to Pro'
  sortOrder: number;
}

interface PricingResponse {
  tiers: PricingTier[];
  currentUserTier: string | null;  // null if not authenticated
}
```

### 2.2 Caching Strategy

**Server-Side (Backend):**
```python
# Simple in-memory cache with TTL
from functools import lru_cache
from datetime import datetime, timedelta

_pricing_cache = None
_cache_expires = None

async def get_pricing_cached(db):
    global _pricing_cache, _cache_expires

    if _pricing_cache and _cache_expires and datetime.utcnow() < _cache_expires:
        return _pricing_cache

    # Fetch fresh data
    pricing = await fetch_pricing_from_db(db)
    _pricing_cache = pricing
    _cache_expires = datetime.utcnow() + timedelta(minutes=5)

    return pricing
```

**Client-Side (Frontend):**
```typescript
// usePricing hook with 1 hour stale time
const { data } = useQuery({
  queryKey: ['pricing'],
  queryFn: () => apiClient('/pricing'),
  staleTime: 1000 * 60 * 60, // 1 hour
});
```

---

## 3. Implementation Tasks

### Phase 1: Backend API (Priority: Critical)

#### Task 1.1: Create Pricing Schema
**File:** `backend/app/schemas/pricing.py` (NEW)

```python
from pydantic import BaseModel
from typing import Optional, List

class PricingInfo(BaseModel):
    price_cents: int
    currency: str = "USD"
    billing_interval: str = "month"
    stripe_price_id: Optional[str] = None

    class Config:
        from_attributes = True
        populate_by_name = True
        alias_generator = to_camel

class PricingTier(BaseModel):
    tier_name: str
    display_name: str
    description: Optional[str]
    monthly_minutes_quota: int
    max_podcasts: Optional[int]
    max_episode_duration_minutes: int
    retention_days: int
    features: TierFeatures
    pricing: Optional[PricingInfo]
    is_highlighted: bool = False
    cta_text: str
    sort_order: int

    class Config:
        from_attributes = True
        populate_by_name = True
        alias_generator = to_camel

class PricingResponse(BaseModel):
    tiers: List[PricingTier]
    current_user_tier: Optional[str] = None

    class Config:
        from_attributes = True
        populate_by_name = True
        alias_generator = to_camel
```

**Tests Required:**
- `tests/unit/schemas/test_pricing_schema.py`
- Schema validation tests
- Serialization/deserialization tests

#### Task 1.2: Create Pricing Service
**File:** `backend/app/services/pricing_service.py` (NEW)

```python
class PricingService:
    async def get_all_pricing(self, db, current_user_id=None) -> PricingResponse:
        """Fetch combined tier + pricing data with caching"""

    async def invalidate_cache(self):
        """Called when admin updates pricing"""
```

**Tests Required:**
- `tests/unit/services/test_pricing_service.py`
- Cache behavior tests
- Data combination tests

#### Task 1.3: Create Pricing API Endpoint
**File:** `backend/app/api/v1/pricing.py` (NEW)

```python
@router.get("/pricing", response_model=PricingResponse)
async def get_pricing(
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
):
    """Public pricing endpoint with optional user context"""
```

**Tests Required:**
- `tests/integration/api/test_pricing_api.py`
- Public access test
- Authenticated access test
- Response structure test

#### Task 1.4: Update OpenAPI Types
**File:** `frontend/lib/types/api/pricing.generated.ts` (NEW)

After backend implementation, regenerate types or manually create matching TypeScript interfaces.

---

### Phase 2: Frontend Integration (Priority: High)

#### Task 2.1: Create usePricing Hook
**File:** `frontend/hooks/usePricing.ts` (NEW)

```typescript
export function usePricing() {
  return useQuery<PricingResponse>({
    queryKey: ['pricing'],
    queryFn: () => apiClient('/pricing'),
    staleTime: 1000 * 60 * 60, // 1 hour
  });
}

// Helper to get next tier for upgrade prompts
export function useUpgradeTier(currentTier: string) {
  const { data } = usePricing();
  // Return next tier above current (free -> pro)
}
```

**Tests Required:**
- `tests/unit/hooks/usePricing.test.ts`

#### Task 2.2: Fix Landing Page PricingSection
**File:** `frontend/components/landing/PricingSection.tsx`

**Changes Required:**
1. Replace hardcoded `PRICING_TIERS` array with `usePricing()` hook
2. Use dynamic pricing values from API
3. Format prices using `Intl.NumberFormat`
4. Keep marketing copy as hardcoded template strings with dynamic values

**Before:**
```tsx
const PRICING_TIERS: PricingTier[] = [
  { id: "free", name: "Starter", price: "$0", features: [...] }
  // HARDCODED
];
```

**After:**
```tsx
const { data: pricing, isLoading } = usePricing();

// Use data.tiers from API
{pricing?.tiers.map(tier => (
  <PricingCard
    key={tier.tierName}
    price={formatPrice(tier.pricing?.priceCents)}
    minutes={tier.monthlyMinutesQuota}
    // ...
  />
))}
```

**Tests Required:**
- `tests/unit/components/landing/PricingSection.test.tsx`
- E2E: `tests/e2e/specs/landing-pricing.spec.ts`

#### Task 2.3: Fix PricingTable (Pricing Page)
**File:** `frontend/components/pricing/PricingTable.tsx`

**Changes Required:**
1. Replace hardcoded `$10` (line 90) with dynamic `tier.pricing?.priceCents`
2. Add price formatting utility

**Tests Required:**
- Update `tests/unit/components/pricing/PricingTable.test.tsx`
- E2E: `tests/e2e/specs/pricing-page.spec.ts`

#### Task 2.4: Fix UpgradeModal
**File:** `frontend/components/tier/UpgradeModal.tsx`

**Changes Required:**
1. Fetch Pro tier data using `usePricing()` or `useUpgradeTier('free')`
2. Replace hardcoded values:
   - Line 102: "240 minutes" → `proTier.monthlyMinutesQuota`
   - Line 110: "60-minute" → `proTier.maxEpisodeDurationMinutes`
   - Line 122-123: "$10/mo" → `formatPrice(proTier.pricing?.priceCents)`

**Tests Required:**
- Update `tests/unit/components/tier/UpgradeModal.test.tsx`

#### Task 2.5: Fix UpgradeBanner
**File:** `frontend/components/tier/UpgradeBanner.tsx`

**Changes Required:**
1. Get next tier data using pricing API
2. Replace line 120: "240 minutes/month" → dynamic from next tier

**Tests Required:**
- Update `tests/unit/components/tier/UpgradeBanner.test.tsx`

#### Task 2.6: Fix Settings Billing Page
**File:** `frontend/app/(dashboard)/dashboard/settings/billing/page.tsx`

**Changes Required:**
1. Fetch user's tier data using `useTierData()`
2. Fetch all pricing for upgrade options
3. Replace hardcoded "Free Plan" section with dynamic data

**Tests Required:**
- `tests/unit/pages/settings-billing.test.tsx`
- E2E: `tests/e2e/specs/settings-billing.spec.ts`

---

### Phase 3: Admin Panel (Priority: Medium)

#### Task 3.1: Add Subscription Plans Resource
**File:** `frontend/src/admin/resources/subscriptionPlans/SubscriptionPlanList.tsx` (NEW)

Create React Admin resource for managing `subscription_plans`:
- List view with price, currency, stripe_price_id
- Edit form for updating prices
- No create/delete (plans managed via migrations)

#### Task 3.2: Add Tier Configurations Resource
**File:** `frontend/src/admin/resources/tierConfigs/TierConfigList.tsx` (NEW)

Create React Admin resource for managing `tier_configurations`:
- List view with quotas and feature flags
- Edit form for updating limits
- No create/delete (tiers managed via migrations)

#### Task 3.3: Add User Tier Display
**File:** `frontend/src/admin/resources/users/UserList.tsx`

**Changes Required:**
- Add tier column to user list
- Show tier badge in user show/edit

#### Task 3.4: Backend Admin Endpoints
**File:** `backend/app/api/admin.py`

Add endpoints for admin management:
```python
@router.get("/admin/subscription-plans")
@router.put("/admin/subscription-plans/{plan_id}")
@router.get("/admin/tier-configurations")
@router.put("/admin/tier-configurations/{tier_name}")
```

**Tests Required:**
- `tests/integration/api/test_admin_pricing_api.py`

---

## 4. Price Formatting Utility

**File:** `frontend/lib/utils/pricing.ts` (NEW)

```typescript
/**
 * Format price from cents to display string
 * @param cents - Price in cents (e.g., 1000 for $10)
 * @param currency - Currency code (default: USD)
 * @returns Formatted price string (e.g., "$10", "€8.50")
 */
export function formatPrice(
  cents: number | undefined | null,
  currency: string = 'USD'
): string {
  if (cents === undefined || cents === null) return 'Free';
  if (cents === 0) return 'Free';

  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency,
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  }).format(cents / 100);
}

/**
 * Format billing interval for display
 */
export function formatBillingInterval(interval: string): string {
  const map: Record<string, string> = {
    'month': '/mo',
    'year': '/yr',
  };
  return map[interval] || `/${interval}`;
}
```

---

## 5. E2E Test Specifications

### 5.1 Landing Page Pricing (Playwright)

**File:** `frontend/tests/e2e/specs/landing-pricing.spec.ts`

```typescript
test.describe('Landing Page Pricing', () => {
  test('displays pricing tiers from API', async ({ page }) => {
    await page.goto('/');

    // Wait for pricing section to load
    await expect(page.getByTestId('pricing-section')).toBeVisible();

    // Verify Free tier
    const freeTier = page.getByTestId('pricing-card-free');
    await expect(freeTier).toContainText('Free');
    await expect(freeTier).toContainText('30 minutes'); // From API
    await expect(freeTier).toContainText('3 podcasts');  // From API

    // Verify Pro tier with dynamic price
    const proTier = page.getByTestId('pricing-card-pro');
    await expect(proTier).toContainText('$10');  // Dynamic from API
    await expect(proTier).toContainText('240 minutes');
    await expect(proTier).toContainText('Unlimited podcasts');
  });

  test('pricing updates when API returns different values', async ({ page }) => {
    // Mock API to return $8 price
    await page.route('**/api/v1/pricing', (route) => {
      route.fulfill({
        json: {
          tiers: [{
            tierName: 'pro',
            displayName: 'Pro Tier',
            pricing: { priceCents: 800 },
            // ...
          }]
        }
      });
    });

    await page.goto('/');
    await expect(page.getByTestId('pricing-card-pro')).toContainText('$8');
  });
});
```

### 5.2 Upgrade Modal (Playwright)

**File:** `frontend/tests/e2e/specs/upgrade-modal.spec.ts`

```typescript
test.describe('Upgrade Modal', () => {
  test('displays dynamic pricing in upgrade modal', async ({ page }) => {
    // Login as free tier user
    await loginAsFreeUser(page);

    // Trigger upgrade modal
    await page.getByRole('button', { name: /upgrade/i }).click();

    // Verify modal shows dynamic values
    const modal = page.getByRole('dialog');
    await expect(modal).toContainText('$10');  // Dynamic price
    await expect(modal).toContainText('240 minutes'); // Dynamic quota
    await expect(modal).toContainText('60-minute'); // Dynamic limit
  });
});
```

---

## 6. Migration Checklist

### Before Deployment
- [ ] Backend `GET /pricing` endpoint implemented
- [ ] All frontend components updated
- [ ] Unit tests passing (80%+ coverage)
- [ ] E2E tests passing
- [ ] Admin panel resources added

### Deployment Steps
1. Deploy backend with new `/pricing` endpoint
2. Verify endpoint returns correct data from database
3. Deploy frontend with dynamic pricing components
4. Verify pricing displays correctly on:
   - Landing page (`/`)
   - Pricing page (`/pricing`)
   - Upgrade modals
   - Settings billing page
5. Test Black Friday scenario (change price, verify update)

### Rollback Plan
- Frontend can fall back to hardcoded values if API fails
- Add error boundary with static pricing fallback

---

## 7. Files Summary

### New Files to Create
| File | Type | Description |
|------|------|-------------|
| `backend/app/schemas/pricing.py` | Schema | Pydantic models for pricing API |
| `backend/app/services/pricing_service.py` | Service | Pricing business logic with caching |
| `backend/app/api/v1/pricing.py` | API | New pricing endpoint |
| `frontend/lib/types/api/pricing.generated.ts` | Types | TypeScript interfaces |
| `frontend/hooks/usePricing.ts` | Hook | React Query hook for pricing |
| `frontend/lib/utils/pricing.ts` | Utility | Price formatting functions |
| `frontend/src/admin/resources/subscriptionPlans/*` | Admin | Plan management UI |
| `frontend/src/admin/resources/tierConfigs/*` | Admin | Tier config management UI |
| `tests/unit/services/test_pricing_service.py` | Test | Service unit tests |
| `tests/integration/api/test_pricing_api.py` | Test | API integration tests |
| `tests/e2e/specs/landing-pricing.spec.ts` | Test | E2E pricing tests |

### Files to Modify
| File | Changes |
|------|---------|
| `frontend/components/landing/PricingSection.tsx` | Replace hardcoded array with API data |
| `frontend/components/pricing/PricingTable.tsx` | Replace hardcoded $10 |
| `frontend/components/tier/UpgradeModal.tsx` | Replace hardcoded values |
| `frontend/components/tier/UpgradeBanner.tsx` | Replace hardcoded Pro quota |
| `frontend/app/(dashboard)/dashboard/settings/billing/page.tsx` | Dynamic tier display |
| `frontend/src/admin/resources/users/UserList.tsx` | Add tier column |
| `backend/app/api/v1/__init__.py` | Register pricing router |
| `frontend/src/admin/App.tsx` | Register new admin resources |

---

## 8. Acceptance Criteria

1. **No hardcoded pricing values** in any frontend component
2. **Single source of truth**: All pricing comes from database via API
3. **Consistent display**: Same values shown across all pages
4. **Price changes take effect immediately** without code deployment
5. **Admin can view/edit** pricing via admin panel
6. **Tests verify** dynamic behavior with mocked API responses
7. **E2E tests confirm** pricing displays correctly in browser

---

## 9. Estimated Effort

| Phase | Effort | Priority |
|-------|--------|----------|
| Phase 1: Backend API | 4-6 hours | Critical |
| Phase 2: Frontend Integration | 6-8 hours | High |
| Phase 3: Admin Panel | 4-6 hours | Medium |
| Testing & Verification | 4-6 hours | High |
| **Total** | **18-26 hours** | - |

---

**Document Status**: Ready for Implementation
**Next Steps**: Begin with Phase 1 (Backend API)
