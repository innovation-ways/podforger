# F089 Frontend Implementation Prompt

**Feature ID**: F089 - Unified Pricing & Upgrade Flow
**Component**: Frontend (Next.js/React/TypeScript)
**Design Document**: `docs/design/DD-F089-Unified-Upgrade-Flow.md`

---

## Instructions for AI Developer Agent

You are implementing the **frontend** portion of F089 - Unified Pricing & Upgrade Flow. This feature creates a unified `/dashboard/upgrade` page and updates all upgrade CTAs.

**CRITICAL**: Follow TDD (Test-Driven Development). Write tests FIRST, then implement.

---

## Prerequisites

Before starting, verify:
1. Read the design document: `docs/design/DD-F089-Unified-Upgrade-Flow.md`
2. Backend endpoints are implemented (F089 backend must be complete)
3. Understand existing code:
   - `frontend/components/pricing/PricingTable.tsx` - Current pricing display
   - `frontend/components/pricing/BillingIntervalToggle.tsx` - Monthly/Annual toggle
   - `frontend/components/tier/UpgradeBanner.tsx` - Upgrade banner
   - `frontend/components/tier/UpgradeModal.tsx` - Feature-gated upgrade modal
   - `frontend/lib/hooks/usePricing.ts` - Pricing data hook
   - `frontend/app/(dashboard)/dashboard/settings/billing/page.tsx` - Billing page

---

## Implementation Tasks

### Task 1: Create API Client Functions

**File**: `frontend/lib/api/upgrade.ts` (NEW)

```typescript
/**
 * API client for upgrade-related endpoints (F089)
 */
import { apiClient } from './client';

export interface UpgradeOptionsResponse {
  current_tier: string;
  current_sort_order: number;
  eligible_plans: PricingTier[];
}

export interface CheckoutRequest {
  plan_id: number;
  billing_interval: 'month' | 'year';
  success_url: string;
  cancel_url: string;
}

export interface CheckoutResponse {
  checkout_url: string;
  session_id: string;
}

export const upgradeApi = {
  /**
   * Get plans available for upgrade based on current tier
   * F089: Filters by sort_order > current tier
   */
  getUpgradeOptions: async (): Promise<UpgradeOptionsResponse> => {
    const response = await apiClient.get('/pricing/upgrade-options');
    return response.data;
  },

  /**
   * Create Stripe Checkout session for subscription upgrade
   * F089: Returns Stripe Checkout URL for redirect
   */
  createCheckoutSession: async (request: CheckoutRequest): Promise<CheckoutResponse> => {
    const response = await apiClient.post('/billing/subscriptions/checkout', {
      plan_id: request.plan_id,
      billing_interval: request.billing_interval,
      success_url: request.success_url,
      cancel_url: request.cancel_url,
    });
    return response.data;
  },
};
```

---

### Task 2: Create React Query Hooks (TDD)

**File**: `frontend/lib/hooks/useUpgrade.ts` (NEW)

**Step 1 - RED**: Create test file `frontend/tests/unit/hooks/useUpgrade.test.ts`

```typescript
/**
 * Unit tests for useUpgrade hooks (F089)
 */
import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useUpgradeOptions, useSubscriptionCheckout } from '@/lib/hooks/useUpgrade';
import { upgradeApi } from '@/lib/api/upgrade';

jest.mock('@/lib/api/upgrade');

const mockUpgradeApi = upgradeApi as jest.Mocked<typeof upgradeApi>;

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
};

describe('useUpgradeOptions', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('fetches upgrade options successfully', async () => {
    const mockData = {
      current_tier: 'free',
      current_sort_order: 1,
      eligible_plans: [
        { tierName: 'pro', sortOrder: 2, pricing: { priceCents: 1000 } },
      ],
    };
    mockUpgradeApi.getUpgradeOptions.mockResolvedValue(mockData);

    const { result } = renderHook(() => useUpgradeOptions(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data).toEqual(mockData);
  });

  it('handles error state', async () => {
    mockUpgradeApi.getUpgradeOptions.mockRejectedValue(new Error('Network error'));

    const { result } = renderHook(() => useUpgradeOptions(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isError).toBe(true));
  });
});

describe('useSubscriptionCheckout', () => {
  it('calls API and redirects on success', async () => {
    const mockResponse = {
      checkout_url: 'https://checkout.stripe.com/pay/cs_test',
      session_id: 'cs_test_123',
    };
    mockUpgradeApi.createCheckoutSession.mockResolvedValue(mockResponse);

    // Mock window.location
    const originalLocation = window.location;
    delete (window as any).location;
    window.location = { href: '' } as Location;

    const { result } = renderHook(() => useSubscriptionCheckout(), {
      wrapper: createWrapper(),
    });

    result.current.mutate({
      planId: 2,
      billingInterval: 'month',
      successUrl: 'http://localhost/success',
      cancelUrl: 'http://localhost/cancel',
    });

    await waitFor(() => {
      expect(window.location.href).toBe(mockResponse.checkout_url);
    });

    window.location = originalLocation;
  });
});
```

**Step 2 - GREEN**: Implement hooks

```typescript
/**
 * React Query hooks for upgrade flow (F089)
 */
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { upgradeApi, UpgradeOptionsResponse, CheckoutRequest, CheckoutResponse } from '@/lib/api/upgrade';
import { toast } from 'sonner';

/**
 * Fetch upgrade-eligible plans based on current tier
 * F089: Returns only plans with higher sort_order
 */
export function useUpgradeOptions() {
  return useQuery<UpgradeOptionsResponse>({
    queryKey: ['pricing', 'upgrade-options'],
    queryFn: upgradeApi.getUpgradeOptions,
    staleTime: 1000 * 60 * 60, // 1 hour - upgrade options rarely change
  });
}

/**
 * Create Stripe Checkout session for subscription upgrade
 * F089: Redirects to Stripe Checkout on success
 */
export function useSubscriptionCheckout() {
  const queryClient = useQueryClient();

  return useMutation<CheckoutResponse, Error, Omit<CheckoutRequest, 'success_url' | 'cancel_url'> & { successUrl: string; cancelUrl: string }>({
    mutationFn: async (request) => {
      return upgradeApi.createCheckoutSession({
        plan_id: request.planId,
        billing_interval: request.billingInterval,
        success_url: request.successUrl,
        cancel_url: request.cancelUrl,
      });
    },
    onSuccess: (data) => {
      // Redirect to Stripe Checkout
      window.location.href = data.checkout_url;
    },
    onError: (error) => {
      toast.error('Failed to start checkout', {
        description: error.message || 'Please try again later',
      });
    },
  });
}
```

---

### Task 3: Create Upgrade Components (TDD)

#### 3.1 CurrentPlanBadge Component

**File**: `frontend/components/upgrade/CurrentPlanBadge.tsx` (NEW)

**Step 1 - RED**: Create test `frontend/tests/unit/components/upgrade/CurrentPlanBadge.test.tsx`

```typescript
import { render, screen } from '@testing-library/react';
import { CurrentPlanBadge } from '@/components/upgrade/CurrentPlanBadge';

describe('CurrentPlanBadge', () => {
  it('displays tier name and Current label', () => {
    render(
      <CurrentPlanBadge tierName="free" tierDisplayName="Free Tier" />
    );

    expect(screen.getByText('Free Tier')).toBeInTheDocument();
    expect(screen.getByText('Current Plan')).toBeInTheDocument();
  });

  it('applies custom className', () => {
    const { container } = render(
      <CurrentPlanBadge
        tierName="pro"
        tierDisplayName="Pro Tier"
        className="custom-class"
      />
    );

    expect(container.firstChild).toHaveClass('custom-class');
  });
});
```

**Step 2 - GREEN**: Implement component

```typescript
/**
 * CurrentPlanBadge - Shows user's current subscription tier (F089)
 */
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';

interface CurrentPlanBadgeProps {
  tierName: string;
  tierDisplayName: string;
  className?: string;
}

export function CurrentPlanBadge({
  tierName,
  tierDisplayName,
  className,
}: CurrentPlanBadgeProps) {
  return (
    <div
      className={cn(
        'bg-muted/50 rounded-lg p-4 flex items-center justify-between',
        className
      )}
      data-testid="current-plan-badge"
    >
      <div>
        <p className="text-sm text-muted-foreground">Current Plan</p>
        <p className="font-semibold">{tierDisplayName}</p>
      </div>
      <Badge variant="outline">Active</Badge>
    </div>
  );
}
```

#### 3.2 UpgradePlanCard Component

**File**: `frontend/components/upgrade/UpgradePlanCard.tsx` (NEW)

**Step 1 - RED**: Create test `frontend/tests/unit/components/upgrade/UpgradePlanCard.test.tsx`

```typescript
import { render, screen, fireEvent } from '@testing-library/react';
import { UpgradePlanCard } from '@/components/upgrade/UpgradePlanCard';

const mockProTier = {
  tierName: 'pro',
  displayName: 'Pro Tier',
  description: 'For power users',
  monthlyMinutesQuota: 240,
  maxPodcasts: null,
  maxEpisodeDurationMinutes: 60,
  retentionDays: 365,
  features: {
    canPublishPublicly: true,
    hasAnalytics: true,
    hasYoutubeIntegration: false,
    hasRssFeeds: true,
  },
  pricing: {
    priceCents: 1000,
    currency: 'USD',
    billingInterval: 'month',
    planId: 2,
  },
  annualPricing: {
    priceCents: 10000,
    currency: 'USD',
    billingInterval: 'year',
    monthlyCostCents: 833,
    savingsPercent: 17,
    planId: 3,
  },
  isHighlighted: true,
  sortOrder: 2,
};

describe('UpgradePlanCard', () => {
  it('displays monthly price when monthly billing selected', () => {
    render(
      <UpgradePlanCard
        tier={mockProTier}
        billingInterval="month"
        onSelect={jest.fn()}
      />
    );

    expect(screen.getByText('$10')).toBeInTheDocument();
    expect(screen.getByText('/mo')).toBeInTheDocument();
  });

  it('displays effective monthly price when annual billing selected', () => {
    render(
      <UpgradePlanCard
        tier={mockProTier}
        billingInterval="year"
        onSelect={jest.fn()}
      />
    );

    expect(screen.getByText('$8.33')).toBeInTheDocument();
  });

  it('shows savings badge for annual billing', () => {
    render(
      <UpgradePlanCard
        tier={mockProTier}
        billingInterval="year"
        onSelect={jest.fn()}
      />
    );

    expect(screen.getByText(/save 17%/i)).toBeInTheDocument();
  });

  it('calls onSelect with correct plan ID when clicked', () => {
    const onSelect = jest.fn();
    render(
      <UpgradePlanCard
        tier={mockProTier}
        billingInterval="month"
        onSelect={onSelect}
      />
    );

    fireEvent.click(screen.getByRole('button', { name: /upgrade/i }));
    expect(onSelect).toHaveBeenCalledWith(2); // monthly plan_id
  });

  it('calls onSelect with annual plan ID when annual selected', () => {
    const onSelect = jest.fn();
    render(
      <UpgradePlanCard
        tier={mockProTier}
        billingInterval="year"
        onSelect={onSelect}
      />
    );

    fireEvent.click(screen.getByRole('button', { name: /upgrade/i }));
    expect(onSelect).toHaveBeenCalledWith(3); // annual plan_id
  });

  it('shows loading state when isLoading is true', () => {
    render(
      <UpgradePlanCard
        tier={mockProTier}
        billingInterval="month"
        onSelect={jest.fn()}
        isLoading={true}
      />
    );

    expect(screen.getByRole('button')).toBeDisabled();
  });

  it('displays tier features', () => {
    render(
      <UpgradePlanCard
        tier={mockProTier}
        billingInterval="month"
        onSelect={jest.fn()}
      />
    );

    expect(screen.getByText('240 minutes')).toBeInTheDocument();
    expect(screen.getByText(/unlimited podcasts/i)).toBeInTheDocument();
  });
});
```

**Step 2 - GREEN**: Implement component

```typescript
/**
 * UpgradePlanCard - Displays upgrade plan option with pricing (F089)
 */
'use client';

import { Check, Loader2 } from 'lucide-react';
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { formatPrice } from '@/lib/utils/pricing';
import type { PricingTier } from '@/src/types/api/pricing.generated';

interface UpgradePlanCardProps {
  tier: PricingTier;
  billingInterval: 'month' | 'year';
  onSelect: (planId: number) => void;
  isLoading?: boolean;
}

export function UpgradePlanCard({
  tier,
  billingInterval,
  onSelect,
  isLoading = false,
}: UpgradePlanCardProps) {
  const isAnnual = billingInterval === 'year';

  // Get the correct pricing based on billing interval
  const displayPrice = isAnnual && tier.annualPricing
    ? tier.annualPricing.monthlyCostCents
    : tier.pricing?.priceCents ?? 0;

  const planId = isAnnual && tier.annualPricing
    ? tier.annualPricing.planId
    : tier.pricing?.planId;

  const savingsPercent = isAnnual && tier.annualPricing
    ? tier.annualPricing.savingsPercent
    : null;

  const handleUpgrade = () => {
    if (planId) {
      onSelect(planId);
    }
  };

  return (
    <Card
      className={tier.isHighlighted ? 'border-primary shadow-lg' : ''}
      data-testid={`upgrade-plan-card-${tier.tierName}`}
    >
      {tier.isHighlighted && (
        <Badge className="absolute -top-3 left-1/2 -translate-x-1/2">
          Most Popular
        </Badge>
      )}

      <CardHeader>
        <CardTitle className="text-xl">{tier.displayName}</CardTitle>
        <CardDescription>{tier.description}</CardDescription>

        <div className="mt-4">
          <div className="flex items-baseline gap-1">
            <span className="text-3xl font-bold">
              {formatPrice(displayPrice)}
            </span>
            <span className="text-muted-foreground">/mo</span>
          </div>

          {isAnnual && tier.annualPricing && (
            <div className="mt-1 flex items-center gap-2">
              <span className="text-sm text-muted-foreground">
                billed annually ({formatPrice(tier.annualPricing.priceCents)}/year)
              </span>
              {savingsPercent && (
                <Badge variant="secondary" className="text-xs">
                  Save {savingsPercent}%
                </Badge>
              )}
            </div>
          )}
        </div>
      </CardHeader>

      <CardContent>
        <ul className="space-y-2">
          <li className="flex items-center gap-2">
            <Check className="h-4 w-4 text-primary" />
            <span><strong>{tier.monthlyMinutesQuota} minutes</strong> per month</span>
          </li>
          <li className="flex items-center gap-2">
            <Check className="h-4 w-4 text-primary" />
            <span>
              {tier.maxPodcasts === null
                ? <strong>Unlimited podcasts</strong>
                : <><strong>{tier.maxPodcasts}</strong> podcasts</>
              }
            </span>
          </li>
          <li className="flex items-center gap-2">
            <Check className="h-4 w-4 text-primary" />
            <span>Episodes up to <strong>{tier.maxEpisodeDurationMinutes} min</strong></span>
          </li>
          <li className="flex items-center gap-2">
            <Check className="h-4 w-4 text-primary" />
            <span><strong>{tier.retentionDays} days</strong> retention</span>
          </li>
          {tier.features.canPublishPublicly && (
            <li className="flex items-center gap-2">
              <Check className="h-4 w-4 text-primary" />
              <span>Public publishing</span>
            </li>
          )}
          {tier.features.hasAnalytics && (
            <li className="flex items-center gap-2">
              <Check className="h-4 w-4 text-primary" />
              <span>Advanced analytics</span>
            </li>
          )}
          {tier.features.hasRssFeeds && (
            <li className="flex items-center gap-2">
              <Check className="h-4 w-4 text-primary" />
              <span>RSS feed generation</span>
            </li>
          )}
        </ul>
      </CardContent>

      <CardFooter>
        <Button
          className="w-full"
          onClick={handleUpgrade}
          disabled={isLoading || !planId}
        >
          {isLoading ? (
            <>
              <Loader2 className="h-4 w-4 mr-2 animate-spin" />
              Processing...
            </>
          ) : (
            `Upgrade to ${tier.displayName}`
          )}
        </Button>
      </CardFooter>
    </Card>
  );
}
```

#### 3.3 Barrel Export

**File**: `frontend/components/upgrade/index.ts` (NEW)

```typescript
export { CurrentPlanBadge } from './CurrentPlanBadge';
export { UpgradePlanCard } from './UpgradePlanCard';
```

---

### Task 4: Create Upgrade Page

**File**: `frontend/app/(dashboard)/dashboard/upgrade/page.tsx` (NEW)

```typescript
/**
 * Unified Upgrade Page (F089)
 *
 * Single destination for all upgrade flows.
 * Shows current plan and available upgrades filtered by sort_order.
 */
'use client';

import { useState, useEffect } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { ArrowLeft, Loader2 } from 'lucide-react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/button';
import { BillingIntervalToggle } from '@/components/pricing/BillingIntervalToggle';
import { CurrentPlanBadge, UpgradePlanCard } from '@/components/upgrade';
import { useUpgradeOptions, useSubscriptionCheckout } from '@/lib/hooks/useUpgrade';
import { useTierData } from '@/hooks/useTierData';

export default function UpgradePage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [billingInterval, setBillingInterval] = useState<'month' | 'year'>('month');

  const { data: upgradeOptions, isLoading, error } = useUpgradeOptions();
  const { data: tierData } = useTierData();
  const checkoutMutation = useSubscriptionCheckout();

  // Handle success/cancel from Stripe return
  useEffect(() => {
    const success = searchParams.get('success');
    const cancelled = searchParams.get('cancelled');

    if (success === 'true') {
      toast.success('Subscription updated successfully!');
      router.replace('/dashboard/upgrade'); // Clean URL
    } else if (cancelled === 'true') {
      toast.info('Checkout cancelled');
      router.replace('/dashboard/upgrade'); // Clean URL
    }
  }, [searchParams, router]);

  const handleSelectPlan = (planId: number) => {
    checkoutMutation.mutate({
      planId,
      billingInterval,
      successUrl: `${window.location.origin}/dashboard/settings/billing?success=true`,
      cancelUrl: `${window.location.origin}/dashboard/upgrade?cancelled=true`,
    });
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="container mx-auto py-8 max-w-4xl text-center">
        <p className="text-destructive">Failed to load upgrade options. Please try again.</p>
        <Button variant="outline" onClick={() => router.back()} className="mt-4">
          Go Back
        </Button>
      </div>
    );
  }

  const eligiblePlans = upgradeOptions?.eligible_plans ?? [];
  const currentTier = upgradeOptions?.current_tier ?? 'free';
  const currentTierDisplayName = tierData?.tierDisplayName ?? 'Free Tier';

  return (
    <div className="container mx-auto py-8 max-w-4xl">
      {/* Header */}
      <div className="mb-8">
        <Button
          variant="ghost"
          onClick={() => router.back()}
          className="mb-4"
        >
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back
        </Button>
        <h1 className="text-3xl font-bold">Upgrade Your Plan</h1>
        <p className="text-muted-foreground mt-2">
          Choose the plan that fits your podcasting needs
        </p>
      </div>

      {/* Current Plan */}
      <CurrentPlanBadge
        tierName={currentTier}
        tierDisplayName={currentTierDisplayName}
        className="mb-6"
      />

      {/* Billing Toggle */}
      {eligiblePlans.length > 0 && (
        <div className="flex justify-center mb-8">
          <BillingIntervalToggle
            value={billingInterval}
            onIntervalChange={setBillingInterval}
            savingsPercent={17}
          />
        </div>
      )}

      {/* Plan Cards */}
      {eligiblePlans.length > 0 ? (
        <div className="grid md:grid-cols-2 gap-6">
          {eligiblePlans.map((plan) => (
            <UpgradePlanCard
              key={plan.tierName}
              tier={plan}
              billingInterval={billingInterval}
              onSelect={handleSelectPlan}
              isLoading={checkoutMutation.isPending}
            />
          ))}
        </div>
      ) : (
        <div className="text-center py-12 bg-muted/30 rounded-lg">
          <p className="text-lg font-medium">You're on our highest tier!</p>
          <p className="text-muted-foreground mt-2">
            No upgrades available. Manage your subscription in billing settings.
          </p>
          <Button
            variant="outline"
            onClick={() => router.push('/dashboard/settings/billing')}
            className="mt-4"
          >
            Manage Subscription
          </Button>
        </div>
      )}
    </div>
  );
}
```

---

### Task 5: Update CTA Routing

Update all upgrade CTAs to route to `/dashboard/upgrade`:

#### 5.1 UpgradeBanner

**File**: `frontend/components/tier/UpgradeBanner.tsx`

Find and replace the router.push call:

```typescript
// Change from:
onClick={() => router.push("/pricing")}

// To:
onClick={() => router.push("/dashboard/upgrade")}
```

#### 5.2 UpgradeModal

**File**: `frontend/components/tier/UpgradeModal.tsx`

Find and replace:

```typescript
// Change from:
router.push("/settings/billing?upgrade=pro");

// To:
router.push("/dashboard/upgrade");
```

#### 5.3 PricingTable

**File**: `frontend/components/pricing/PricingTable.tsx`

Update the handleUpgrade function:

```typescript
// Change from:
const handleUpgrade = (tierName: string) => {
  if (!isAuthenticated) {
    router.push(`/signup?upgrade=${tierName}`);
  } else {
    router.push(`/settings/billing?upgrade=${tierName}`);
  }
};

// To:
const handleUpgrade = (tierName: string) => {
  if (!isAuthenticated) {
    router.push('/signup?redirect=/dashboard/upgrade');
  } else {
    router.push('/dashboard/upgrade');
  }
};
```

#### 5.4 Billing Page

**File**: `frontend/app/(dashboard)/dashboard/settings/billing/page.tsx`

Find and replace:

```typescript
// Change from:
onClick={() => router.push(`/pricing?upgrade=${upgradeTier.tierName}`)}

// To:
onClick={() => router.push('/dashboard/upgrade')}
```

#### 5.5 Legacy Upgrade Page Redirect

**File**: `frontend/app/(dashboard)/billing/upgrade/page.tsx`

Replace content with redirect:

```typescript
/**
 * Legacy upgrade page - redirects to new unified upgrade page (F089)
 * @deprecated Use /dashboard/upgrade instead
 */
'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { Loader2 } from 'lucide-react';

export default function LegacyUpgradePage() {
  const router = useRouter();

  useEffect(() => {
    router.replace('/dashboard/upgrade');
  }, [router]);

  return (
    <div className="flex items-center justify-center min-h-[400px]">
      <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      <span className="ml-2">Redirecting...</span>
    </div>
  );
}
```

---

### Task 6: Fix /pricing Auth State

**File**: `frontend/app/pricing/page.tsx`

Update to use `useSession` directly and add billing toggle:

```typescript
'use client';

import { useState } from 'react';
import { useSession } from 'next-auth/react';
import { PricingTable } from '@/components/pricing/PricingTable';
import { PricingFAQ } from '@/components/pricing/PricingFAQ';
import { PricingHero } from '@/components/pricing/PricingHero';
import { BillingIntervalToggle } from '@/components/pricing/BillingIntervalToggle';

export default function PricingPage() {
  const { data: session, status } = useSession();
  const [billingInterval, setBillingInterval] = useState<'month' | 'year'>('month');

  // Use session status directly to determine auth state
  const isAuthenticated = status === 'authenticated' && !!session?.user;

  return (
    <div className="min-h-screen bg-gradient-to-b from-background to-muted/20">
      <PricingHero />

      <section className="py-16 px-4">
        <div className="max-w-7xl mx-auto">
          {/* Billing interval toggle (F089) */}
          <div className="flex justify-center mb-8">
            <BillingIntervalToggle
              value={billingInterval}
              onIntervalChange={setBillingInterval}
              savingsPercent={17}
            />
          </div>

          <PricingTable
            isAuthenticated={isAuthenticated}
            billingInterval={billingInterval}
          />
        </div>
      </section>

      <section className="py-16 px-4 bg-muted/30">
        <div className="max-w-4xl mx-auto">
          <PricingFAQ />
        </div>
      </section>
    </div>
  );
}
```

Also update `PricingTable` props interface to accept `billingInterval`:

```typescript
// In PricingTable.tsx, update interface:
interface PricingTableProps {
  isAuthenticated: boolean;
  billingInterval?: 'month' | 'year';
}
```

---

### Task 7: E2E Tests

**File**: `frontend/tests/e2e/specs/upgrade-flow.spec.ts` (NEW)

```typescript
import { test, expect } from '@playwright/test';

test.describe('Upgrade Flow (F089)', () => {
  test.beforeEach(async ({ page }) => {
    // Login as test user (free tier)
    await page.goto('/auth/signin');
    await page.fill('[name="email"]', 'sergio.gaspar@innovation-ways.com');
    await page.fill('[name="password"]', 'Jobe.4ever.123');
    await page.click('button[type="submit"]');
    await page.waitForURL(/dashboard/);
  });

  test('upgrade page shows current plan and upgrade options', async ({ page }) => {
    await page.goto('/dashboard/upgrade');

    // Current plan badge
    await expect(page.getByTestId('current-plan-badge')).toBeVisible();

    // Billing toggle
    await expect(page.getByText(/monthly/i)).toBeVisible();
    await expect(page.getByText(/annual/i)).toBeVisible();

    // Pro tier card
    await expect(page.getByText('Pro Tier')).toBeVisible();
    await expect(page.getByText('240 minutes')).toBeVisible();
  });

  test('billing toggle updates prices', async ({ page }) => {
    await page.goto('/dashboard/upgrade');

    // Default is monthly ($10)
    await expect(page.getByText('$10')).toBeVisible();

    // Switch to annual
    await page.click('[data-testid="billing-toggle-annual"]');

    // Should show effective monthly price (~$8.33)
    await expect(page.getByText('$8.33')).toBeVisible();
    await expect(page.getByText(/save 17%/i)).toBeVisible();
  });

  test('upgrade banner routes to /dashboard/upgrade', async ({ page }) => {
    await page.goto('/dashboard');

    const banner = page.getByTestId('upgrade-banner');
    if (await banner.isVisible()) {
      await banner.getByRole('button').click();
      await expect(page).toHaveURL('/dashboard/upgrade');
    }
  });

  test('pricing page shows correct auth state when logged in', async ({ page }) => {
    await page.goto('/pricing');

    // Should NOT show "Log in" when authenticated
    await expect(page.getByText('Log in')).not.toBeVisible();
  });

  test('legacy upgrade page redirects to new page', async ({ page }) => {
    await page.goto('/billing/upgrade');
    await expect(page).toHaveURL('/dashboard/upgrade');
  });
});
```

---

## Verification Checklist

Before completing, verify:

- [ ] All unit tests pass: `npm run test -- --testPathPattern=upgrade`
- [ ] All E2E tests pass: `npx playwright test upgrade-flow`
- [ ] No TypeScript errors: `npm run type-check`
- [ ] No linting errors: `npm run lint`
- [ ] Upgrade page accessible at `/dashboard/upgrade`
- [ ] All CTAs route to `/dashboard/upgrade`
- [ ] Billing toggle works on both pages
- [ ] Stripe Checkout redirect works

---

## Output

Generate implementation report at: `docs/reports/F089-frontend-implementation-report.md`

Include:
- Files created/modified
- Tests written and results
- Any deviations from design
- Screenshots of new UI (if possible)
