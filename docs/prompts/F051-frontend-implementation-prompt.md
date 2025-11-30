# Frontend Implementation Prompt: F051 - Dynamic Pricing System

**Feature ID**: F051
**Design Document**: `docs/design/DD-F051-Dynamic-Pricing.md`
**Target Agent**: Frontend Implementation Agent
**Created**: 2025-11-30
**Workflow**: Workflow A - Phase 3 (Implementation)
**Prerequisite**: Backend implementation complete (`GET /api/v1/pricing` endpoint working)

---

## AI Development Strategy Context

This implementation follows the **AI Development Strategy** specialized agent prompts:
- **Primary Agent**: `docs/prompts/agents/05_FRONTEND_IMPLEMENTATION_AGENT.md`
- **Contract-First**: TypeScript types from Design Document Section 3.4
- **TDD Mandatory**: Tests before implementation
- **Coverage Target**: 85%+ required

**Reference Documents**:
- Design Document: `docs/design/DD-F051-Dynamic-Pricing.md`
- TypeScript Types: Design Document Section 3.4
- Implementation Plan: `claudedocs/DYNAMIC_PRICING_IMPLEMENTATION_PLAN.md`
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`

---

## Mission

You are an **AI Frontend Implementation Agent** tasked with integrating the Dynamic Pricing API across all PodForger frontend components that display pricing information.

**Goal**: Replace all hardcoded pricing values with dynamic data from `GET /api/v1/pricing` API.

---

## Required Reading (Read These FIRST)

Before writing any code, read these documents completely:

1. **Design Document**: `docs/design/DD-F051-Dynamic-Pricing.md` (ALL sections)
2. **PodForger Guidelines**: `CLAUDE.md`
3. **Implementation Plan**: `claudedocs/DYNAMIC_PRICING_IMPLEMENTATION_PLAN.md`
4. **Existing Code Reference**:
   - `frontend/lib/hooks/useTierData.ts` - Existing tier hooks
   - `frontend/components/tier/*` - Tier-related components
   - `frontend/lib/api/client.ts` - API client

---

## Component Analysis: Current Hardcoded Values

### Critical Issues Found:

| File | Line(s) | Hardcoded Value | Correct Value |
|------|---------|-----------------|---------------|
| `components/landing/PricingSection.tsx` | 21-76 | `$19`, wrong features | `$10`, correct features from API |
| `components/pricing/PricingTable.tsx` | 90 | `$10` | Dynamic from API |
| `components/tier/UpgradeModal.tsx` | 102 | "240 minutes" | `tier.monthlyMinutesQuota` |
| `components/tier/UpgradeModal.tsx` | 110 | "60-minute" | `tier.maxEpisodeDurationMinutes` |
| `components/tier/UpgradeModal.tsx` | 122-123 | `$10/mo` | `formatPrice(tier.pricing.priceCents)` |
| `components/tier/UpgradeBanner.tsx` | 120 | "240 minutes/month" | Dynamic from Pro tier |

---

## Implementation Tasks

### Task 1: Create TypeScript Types

**File**: `frontend/src/types/api/pricing.generated.ts`

Copy types from Design Document Section 3.4:

```typescript
// frontend/src/types/api/pricing.generated.ts

/**
 * Subscription pricing information
 */
export interface PricingInfo {
  priceCents: number;
  currency: string;
  billingInterval: 'month' | 'year';
  stripePriceId: string | null;
}

/**
 * Tier feature flags
 */
export interface TierFeatures {
  canPublishPublicly: boolean;
  hasAnalytics: boolean;
  hasYoutubeIntegration: boolean;
  hasRssFeeds: boolean;
}

/**
 * Combined tier configuration with pricing
 */
export interface PricingTier {
  tierName: string;
  displayName: string;
  description: string | null;
  monthlyMinutesQuota: number;
  maxPodcasts: number | null;
  maxEpisodeDurationMinutes: number;
  retentionDays: number;
  features: TierFeatures;
  pricing: PricingInfo | null;
  isHighlighted: boolean;
  ctaText: string;
  sortOrder: number;
}

/**
 * API response for pricing endpoint
 */
export interface PricingResponse {
  tiers: PricingTier[];
  currentUserTier: string | null;
}
```

---

### Task 2: Create Price Formatting Utilities (TDD)

**File**: `frontend/lib/utils/pricing.ts`

**Test File**: `frontend/tests/unit/lib/utils/pricing.test.ts`

```typescript
// frontend/lib/utils/pricing.ts

/**
 * Format price from cents to display string
 * @param cents - Price in cents (e.g., 1000 for $10.00)
 * @param currency - Currency code (default: USD)
 * @returns Formatted price string (e.g., "$10", "Free")
 */
export function formatPrice(
  cents: number | undefined | null,
  currency: string = 'USD'
): string {
  if (cents === undefined || cents === null || cents === 0) {
    return 'Free';
  }

  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency,
    minimumFractionDigits: 0,
    maximumFractionDigits: cents % 100 === 0 ? 0 : 2,
  }).format(cents / 100);
}

/**
 * Format billing interval for display
 * @param interval - Billing interval ('month' or 'year')
 * @returns Formatted interval (e.g., "/mo", "/yr")
 */
export function formatBillingInterval(interval: string): string {
  const map: Record<string, string> = {
    month: '/mo',
    year: '/yr',
  };
  return map[interval] || `/${interval}`;
}

/**
 * Format minutes quota for display
 * @param minutes - Number of minutes
 * @returns Formatted string (e.g., "240 minutes")
 */
export function formatMinutes(minutes: number): string {
  return `${minutes} minutes`;
}

/**
 * Format podcast limit for display
 * @param max - Maximum podcasts (null = unlimited)
 * @returns Formatted string (e.g., "3 podcasts", "Unlimited podcasts")
 */
export function formatPodcastLimit(max: number | null): string {
  if (max === null) {
    return 'Unlimited podcasts';
  }
  return `${max} podcast${max === 1 ? '' : 's'}`;
}

/**
 * Format episode duration for display
 * @param minutes - Maximum episode duration in minutes
 * @returns Formatted string (e.g., "60-minute episodes")
 */
export function formatEpisodeDuration(minutes: number): string {
  return `${minutes}-minute episodes`;
}
```

**Required Tests**:
```typescript
// frontend/tests/unit/lib/utils/pricing.test.ts
import { describe, it, expect } from 'vitest';
import {
  formatPrice,
  formatBillingInterval,
  formatMinutes,
  formatPodcastLimit,
  formatEpisodeDuration,
} from '@/lib/utils/pricing';

describe('formatPrice', () => {
  it('formats cents to currency string', () => {
    expect(formatPrice(1000)).toBe('$10');
    expect(formatPrice(999)).toBe('$9.99');
    expect(formatPrice(800)).toBe('$8');
  });

  it('returns "Free" for zero', () => {
    expect(formatPrice(0)).toBe('Free');
  });

  it('returns "Free" for null', () => {
    expect(formatPrice(null)).toBe('Free');
  });

  it('returns "Free" for undefined', () => {
    expect(formatPrice(undefined)).toBe('Free');
  });

  it('supports different currencies', () => {
    expect(formatPrice(1000, 'EUR')).toContain('10');
  });
});

describe('formatBillingInterval', () => {
  it('formats month interval', () => {
    expect(formatBillingInterval('month')).toBe('/mo');
  });

  it('formats year interval', () => {
    expect(formatBillingInterval('year')).toBe('/yr');
  });

  it('handles unknown interval', () => {
    expect(formatBillingInterval('week')).toBe('/week');
  });
});

describe('formatMinutes', () => {
  it('formats minutes correctly', () => {
    expect(formatMinutes(30)).toBe('30 minutes');
    expect(formatMinutes(240)).toBe('240 minutes');
  });
});

describe('formatPodcastLimit', () => {
  it('formats limited podcasts', () => {
    expect(formatPodcastLimit(3)).toBe('3 podcasts');
    expect(formatPodcastLimit(1)).toBe('1 podcast');
  });

  it('formats unlimited podcasts', () => {
    expect(formatPodcastLimit(null)).toBe('Unlimited podcasts');
  });
});

describe('formatEpisodeDuration', () => {
  it('formats episode duration', () => {
    expect(formatEpisodeDuration(10)).toBe('10-minute episodes');
    expect(formatEpisodeDuration(60)).toBe('60-minute episodes');
  });
});
```

---

### Task 3: Create usePricing Hook (TDD)

**File**: `frontend/lib/hooks/usePricing.ts`

**Test File**: `frontend/tests/unit/hooks/usePricing.test.ts`

```typescript
// frontend/lib/hooks/usePricing.ts
'use client';

import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import type { PricingResponse, PricingTier } from '@/src/types/api/pricing.generated';

/**
 * Fetch pricing data from API
 */
async function fetchPricing(): Promise<PricingResponse> {
  const response = await apiClient('/pricing');
  return response as PricingResponse;
}

/**
 * Hook to fetch pricing data with caching
 * @returns Query result with pricing data
 */
export function usePricing() {
  return useQuery<PricingResponse>({
    queryKey: ['pricing'],
    queryFn: fetchPricing,
    staleTime: 1000 * 60 * 60, // 1 hour
    gcTime: 1000 * 60 * 60 * 2, // 2 hours (cache time)
  });
}

/**
 * Get a specific tier by name
 * @param tierName - Tier name to find
 * @returns Pricing tier or undefined
 */
export function useTier(tierName: string) {
  const { data, ...rest } = usePricing();
  const tier = data?.tiers.find((t) => t.tierName === tierName);
  return { tier, ...rest };
}

/**
 * Get the Pro tier specifically
 * @returns Pro tier data
 */
export function useProTier() {
  return useTier('pro');
}

/**
 * Get the Free tier specifically
 * @returns Free tier data
 */
export function useFreeTier() {
  return useTier('free');
}

/**
 * Get the next tier for upgrade (e.g., free -> pro)
 * @param currentTierName - Current tier name
 * @returns Next tier for upgrade
 */
export function useUpgradeTier(currentTierName: string) {
  const { data, ...rest } = usePricing();

  const currentTier = data?.tiers.find((t) => t.tierName === currentTierName);
  const nextTier = data?.tiers.find(
    (t) => t.sortOrder > (currentTier?.sortOrder ?? -1) && t.pricing !== null
  );

  return { tier: nextTier, ...rest };
}
```

**Required Tests**:
```typescript
// frontend/tests/unit/hooks/usePricing.test.ts
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { usePricing, useTier, useProTier, useUpgradeTier } from '@/lib/hooks/usePricing';

// Mock API client
vi.mock('@/lib/api/client', () => ({
  apiClient: vi.fn(),
}));

const mockPricingResponse = {
  tiers: [
    {
      tierName: 'free',
      displayName: 'Free Tier',
      monthlyMinutesQuota: 30,
      maxPodcasts: 3,
      pricing: { priceCents: 0, currency: 'USD', billingInterval: 'month' },
      sortOrder: 0,
    },
    {
      tierName: 'pro',
      displayName: 'Pro Tier',
      monthlyMinutesQuota: 240,
      maxPodcasts: null,
      pricing: { priceCents: 1000, currency: 'USD', billingInterval: 'month' },
      sortOrder: 1,
    },
  ],
  currentUserTier: 'free',
};

describe('usePricing', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    vi.resetAllMocks();
  });

  const wrapper = ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );

  it('fetches pricing data from API', async () => {
    const { apiClient } = await import('@/lib/api/client');
    (apiClient as any).mockResolvedValue(mockPricingResponse);

    const { result } = renderHook(() => usePricing(), { wrapper });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.tiers).toHaveLength(2);
  });

  it('returns loading state while fetching', () => {
    const { apiClient } = await import('@/lib/api/client');
    (apiClient as any).mockImplementation(() => new Promise(() => {}));

    const { result } = renderHook(() => usePricing(), { wrapper });
    expect(result.current.isLoading).toBe(true);
  });

  it('handles API errors gracefully', async () => {
    const { apiClient } = await import('@/lib/api/client');
    (apiClient as any).mockRejectedValue(new Error('API Error'));

    const { result } = renderHook(() => usePricing(), { wrapper });

    await waitFor(() => expect(result.current.isError).toBe(true));
  });
});

describe('useTier', () => {
  // Similar test setup...
  it('returns specific tier by name', async () => {
    // Test implementation
  });
});

describe('useProTier', () => {
  it('returns Pro tier data', async () => {
    // Test implementation
  });
});

describe('useUpgradeTier', () => {
  it('returns next tier for upgrade', async () => {
    // Test implementation
  });
});
```

---

### Task 4: Update Landing Page PricingSection

**File**: `frontend/components/landing/PricingSection.tsx`

**Current Issue**: Completely hardcoded with WRONG values ($19 instead of $10)

**Changes Required**:

```typescript
// BEFORE (hardcoded - WRONG)
const PRICING_TIERS: PricingTier[] = [
  { id: "free", name: "Starter", price: "$0", ... },
  { id: "pro", name: "Pro", price: "$19", ... },  // WRONG!
];

// AFTER (dynamic from API)
'use client';

import { usePricing } from '@/lib/hooks/usePricing';
import { formatPrice, formatMinutes, formatPodcastLimit } from '@/lib/utils/pricing';

export function PricingSection() {
  const { data: pricing, isLoading, error } = usePricing();

  if (isLoading) {
    return <PricingSkeleton />;
  }

  if (error || !pricing) {
    return <PricingError />;
  }

  return (
    <section id="pricing" className="...">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
        {pricing.tiers.map((tier) => (
          <PricingCard
            key={tier.tierName}
            tier={tier}
            isHighlighted={tier.isHighlighted}
          />
        ))}
      </div>
    </section>
  );
}

function PricingCard({ tier, isHighlighted }: { tier: PricingTier; isHighlighted: boolean }) {
  return (
    <div className={cn("...", isHighlighted && "ring-2 ring-primary")}>
      <h3>{tier.displayName}</h3>
      <div className="text-4xl font-bold">
        {formatPrice(tier.pricing?.priceCents)}
        {tier.pricing?.priceCents > 0 && (
          <span className="text-lg">/mo</span>
        )}
      </div>

      <ul className="space-y-2">
        <li>{formatMinutes(tier.monthlyMinutesQuota)}</li>
        <li>{formatPodcastLimit(tier.maxPodcasts)}</li>
        {/* Map features dynamically */}
      </ul>

      <Button>{tier.ctaText}</Button>
    </div>
  );
}
```

**Test File**: `frontend/tests/unit/components/landing/PricingSection.test.tsx`

---

### Task 5: Update PricingTable Component

**File**: `frontend/components/pricing/PricingTable.tsx`

**Current Issue**: Line 90 hardcodes `$10`

**Changes Required**:
- Replace hardcoded `$10` with `formatPrice(tier.pricing?.priceCents)`
- Use `usePricing()` hook if not already using dynamic data

---

### Task 6: Update UpgradeModal

**File**: `frontend/components/tier/UpgradeModal.tsx`

**Current Issues**:
- Line 102: "240 minutes of audio per month"
- Line 110: "60-minute episode duration"
- Line 122-123: `$10/mo`

**Changes Required**:

```typescript
// BEFORE (hardcoded)
<li>240 minutes of audio per month</li>
<li>60-minute episode duration</li>
<p className="text-3xl font-bold">$10<span>/mo</span></p>

// AFTER (dynamic)
import { useProTier } from '@/lib/hooks/usePricing';
import { formatPrice, formatMinutes, formatEpisodeDuration } from '@/lib/utils/pricing';

export function UpgradeModal() {
  const { tier: proTier, isLoading } = useProTier();

  if (isLoading || !proTier) {
    return <UpgradeModalSkeleton />;
  }

  return (
    <Dialog>
      {/* ... */}
      <ul>
        <li>{formatMinutes(proTier.monthlyMinutesQuota)} of audio per month</li>
        <li>{formatEpisodeDuration(proTier.maxEpisodeDurationMinutes)}</li>
        {/* ... */}
      </ul>

      <div className="bg-primary/10 rounded-lg p-4 text-center">
        <p className="text-3xl font-bold">
          {formatPrice(proTier.pricing?.priceCents)}
          <span className="text-lg">/mo</span>
        </p>
      </div>
    </Dialog>
  );
}
```

**Test File**: `frontend/tests/unit/components/tier/UpgradeModal.test.tsx`

---

### Task 7: Update UpgradeBanner

**File**: `frontend/components/tier/UpgradeBanner.tsx`

**Current Issue**: Line 120 hardcodes "240 minutes/month"

**Changes Required**:

```typescript
// BEFORE (hardcoded)
<p className="text-sm text-muted-foreground">
  Upgrade to Pro for 240 minutes/month and unlimited podcasts.
</p>

// AFTER (dynamic)
import { useProTier } from '@/lib/hooks/usePricing';

export function UpgradeBanner() {
  const { tier: proTier } = useProTier();
  const { tierData } = useTierData();

  // ... existing code ...

  return (
    <Alert>
      {/* ... */}
      <p className="text-sm text-muted-foreground">
        Upgrade to Pro for {proTier?.monthlyMinutesQuota ?? 240} minutes/month
        and unlimited podcasts.
      </p>
    </Alert>
  );
}
```

**Test File**: Update `frontend/tests/unit/components/tier/UpgradeBanner.test.tsx`

---

### Task 8: Update Settings Billing Page

**File**: `frontend/app/(dashboard)/dashboard/settings/billing/page.tsx`

**Changes Required**:
- Use `useTierData()` for current user's tier
- Use `usePricing()` for all tier comparison
- Replace hardcoded "Free Plan" section with dynamic data

---

### Task 9: Admin Panel - Add Tier Column

**File**: `frontend/src/admin/resources/users/UserList.tsx`

**Changes Required**:
- Add `tier` column to user list
- Display tier badge

---

### Task 10: Create E2E Tests

**File**: `frontend/tests/e2e/specs/dynamic-pricing.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('Dynamic Pricing', () => {
  test('landing page displays pricing from API', async ({ page }) => {
    await page.goto('/');

    // Wait for pricing section to load
    const pricingSection = page.locator('[data-testid="pricing-section"]');
    await expect(pricingSection).toBeVisible();

    // Verify Free tier
    const freeTier = page.locator('[data-testid="pricing-card-free"]');
    await expect(freeTier).toContainText('Free');
    await expect(freeTier).toContainText('30 minutes');
    await expect(freeTier).toContainText('3 podcasts');

    // Verify Pro tier with correct price
    const proTier = page.locator('[data-testid="pricing-card-pro"]');
    await expect(proTier).toContainText('$10');
    await expect(proTier).toContainText('240 minutes');
    await expect(proTier).toContainText('Unlimited podcasts');
  });

  test('pricing page shows dynamic values', async ({ page }) => {
    await page.goto('/pricing');

    await expect(page.getByText('$10')).toBeVisible();
    await expect(page.getByText('240 minutes')).toBeVisible();
  });

  test('upgrade modal shows dynamic Pro tier info', async ({ page }) => {
    // Login as free tier user
    await page.goto('/login');
    // ... login steps ...

    // Trigger upgrade modal
    await page.getByRole('button', { name: /upgrade/i }).click();

    const modal = page.getByRole('dialog');
    await expect(modal).toContainText('$10');
    await expect(modal).toContainText('240 minutes');
    await expect(modal).toContainText('60-minute');
  });

  test('pricing updates when API returns different values', async ({ page }) => {
    // Mock API with Black Friday price
    await page.route('**/api/v1/pricing', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          tiers: [
            {
              tierName: 'free',
              displayName: 'Free Tier',
              monthlyMinutesQuota: 30,
              maxPodcasts: 3,
              pricing: { priceCents: 0 },
              isHighlighted: false,
              ctaText: 'Get Started Free',
              sortOrder: 0,
              features: {},
            },
            {
              tierName: 'pro',
              displayName: 'Pro Tier',
              monthlyMinutesQuota: 240,
              maxPodcasts: null,
              pricing: { priceCents: 800, currency: 'USD', billingInterval: 'month' },
              isHighlighted: true,
              ctaText: 'Upgrade to Pro',
              sortOrder: 1,
              features: {},
            },
          ],
          currentUserTier: null,
        }),
      });
    });

    await page.goto('/');

    // Verify Black Friday price displayed
    await expect(page.locator('[data-testid="pricing-card-pro"]')).toContainText('$8');
  });
});
```

---

## Implementation Workflow

### Step 1: Create Feature Branch
```bash
git checkout -b feature/F051-dynamic-pricing-frontend
```

### Step 2: RED Phase - Write Failing Tests
```bash
# Run tests to see them fail
npm run test -- --run frontend/tests/unit/lib/utils/pricing.test.ts
npm run test -- --run frontend/tests/unit/hooks/usePricing.test.ts
```

### Step 3: GREEN Phase - Implement to Pass Tests
```bash
# Implement utilities and hooks
# Run tests again
npm run test
```

### Step 4: Update Components
Update each component one by one:
1. PricingSection.tsx
2. PricingTable.tsx
3. UpgradeModal.tsx
4. UpgradeBanner.tsx
5. Settings billing page

### Step 5: Run E2E Tests
```bash
# Ensure backend is running
npm run test:e2e -- --grep "Dynamic Pricing"
```

### Step 6: Verify Coverage
```bash
npm run test:coverage
# Must be >= 85%
```

### Step 7: Run Linting & Type Checking
```bash
npm run lint
npm run type-check
```

---

## Critical Requirements Checklist

### Must Complete (AUTO-FAIL if missing):
- [ ] Tests written BEFORE implementation (TDD)
- [ ] Test coverage >= 85% for new code
- [ ] All tests passing
- [ ] No TypeScript errors
- [ ] No ESLint errors
- [ ] No hardcoded pricing values in any component
- [ ] All components use `usePricing()` hook
- [ ] E2E tests verify dynamic pricing display

### Components Updated:
- [ ] `components/landing/PricingSection.tsx` - Replace hardcoded $19
- [ ] `components/pricing/PricingTable.tsx` - Replace hardcoded $10
- [ ] `components/tier/UpgradeModal.tsx` - Replace hardcoded values
- [ ] `components/tier/UpgradeBanner.tsx` - Replace hardcoded 240 minutes
- [ ] `app/(dashboard)/dashboard/settings/billing/page.tsx` - Dynamic tier data

---

## Forbidden Practices (DO NOT DO)

- Leave any hardcoded pricing values
- Skip writing tests
- Write implementation before tests
- Leave TODO comments
- Create components without loading states
- Ignore TypeScript errors
- Skip E2E tests

---

## Output Deliverables

When implementation is complete, deliver:

1. **New Files Created**:
   - `frontend/src/types/api/pricing.generated.ts`
   - `frontend/lib/utils/pricing.ts`
   - `frontend/lib/hooks/usePricing.ts`
   - `frontend/tests/unit/lib/utils/pricing.test.ts`
   - `frontend/tests/unit/hooks/usePricing.test.ts`
   - `frontend/tests/e2e/specs/dynamic-pricing.spec.ts`

2. **Files Modified**:
   - `frontend/components/landing/PricingSection.tsx`
   - `frontend/components/pricing/PricingTable.tsx`
   - `frontend/components/tier/UpgradeModal.tsx`
   - `frontend/components/tier/UpgradeBanner.tsx`
   - `frontend/app/(dashboard)/dashboard/settings/billing/page.tsx`
   - `frontend/src/admin/resources/users/UserList.tsx`

3. **Verification Results**:
   - Unit test output showing all tests pass
   - E2E test output showing all tests pass
   - Coverage report showing >= 85%
   - TypeScript check output (no errors)
   - ESLint output (no errors)

4. **Implementation Report**:
   - Generate report at: `docs/reports/F051-frontend-implementation-report.md`

---

## Success Criteria

Your implementation is successful if:

- All unit tests pass
- All E2E tests pass
- Test coverage >= 85%
- No TypeScript errors
- No ESLint errors
- NO hardcoded pricing values remain
- Landing page shows correct $10 price (not $19)
- Upgrade modal shows dynamic Pro tier values
- Upgrade banner shows dynamic Pro quota
- Price changes via API are reflected immediately

---

**Prompt End**
