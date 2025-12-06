# F084 Frontend Implementation Prompt

## Context

You are implementing the frontend for **A La Carte Minute Packages** (F084) for PodForger. This feature adds a package selection UI to the billing page and integrates with Stripe Checkout.

**Design Document**: `docs/design/DD-F084-Minute-Packages.md`

**READ THE DESIGN DOCUMENT COMPLETELY BEFORE STARTING.**

---

## Summary of Changes

### NEW Components
1. **PackageCard**: Individual package display with buy button
2. **PackageSelector**: Grid of packages with checkout logic
3. **CreditsBalance**: Display current minute balance

### MODIFIED Components
1. **BillingPage**: Add package selection and "Manage Billing" button

### NEW API Client Methods
1. `getPackages()` - Fetch available packages
2. `createPackageCheckout()` - Create Stripe Checkout session

### NEW TypeScript Types
1. `MinutePackage`
2. `MinutePackageListResponse`
3. `PackageCheckoutRequest`
4. `PackageCheckoutResponse`

---

## Implementation Tasks (TDD Order)

### Task 1: Add TypeScript Types

**File**: `frontend/src/types/billing.ts` (add to existing)

```typescript
// ===================================================================
// Minute Package Types (F084)
// ===================================================================

export interface MinutePackage {
  package_id: number;
  name: string;
  display_name: string;
  description: string | null;
  minutes: number;
  price_cents: number;
  price_display: string;
  currency: string;
  savings_percent: number | null;
  is_popular: boolean;
  expires_months: number;
  sort_order: number;
}

export interface MinutePackageListResponse {
  packages: MinutePackage[];
}

export interface PackageCheckoutRequest {
  success_url: string;
  cancel_url: string;
}

export interface PackageCheckoutResponse {
  checkout_url: string;
  session_id: string;
}
```

---

### Task 2: Add API Client Methods

**File**: `frontend/lib/api/billing.ts` (add to billingApi object)

```typescript
// ===================================================================
// Minute Package API Methods (F084)
// ===================================================================

/**
 * Get all active minute packages
 * GET /billing/packages
 */
getPackages: async (): Promise<MinutePackageListResponse> => {
  return apiClient<MinutePackageListResponse>('/billing/packages', {
    method: 'GET',
  });
},

/**
 * Create checkout session for package purchase
 * POST /billing/packages/{package_id}/checkout
 */
createPackageCheckout: async (
  packageId: number,
  data: PackageCheckoutRequest
): Promise<PackageCheckoutResponse> => {
  return apiClient<PackageCheckoutResponse>(
    `/billing/packages/${packageId}/checkout`,
    {
      method: 'POST',
      body: JSON.stringify(data),
    }
  );
},
```

Add imports at top:
```typescript
import type {
  // ... existing imports ...
  MinutePackageListResponse,
  PackageCheckoutRequest,
  PackageCheckoutResponse,
} from '@/src/types/billing';
```

---

### Task 3: Create PackageCard Component (TDD)

**Test File**: `frontend/tests/unit/components/billing/PackageCard.test.tsx`

Write tests FIRST:
```tsx
import { render, screen, fireEvent } from '@testing-library/react';
import { PackageCard } from '@/components/billing/PackageCard';

describe('PackageCard', () => {
  const defaultProps = {
    packageId: 1,
    name: 'starter',
    displayName: '30 Minutes',
    description: 'Try it out',
    minutes: 30,
    priceCents: 1500,
    priceDisplay: '$15.00',
    savingsPercent: null,
    isPopular: false,
    expiresMonths: 12,
    onPurchase: jest.fn(),
    isLoading: false,
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders package name and price', () => {
    render(<PackageCard {...defaultProps} />);

    expect(screen.getByText('30 Minutes')).toBeInTheDocument();
    expect(screen.getByText('$15.00')).toBeInTheDocument();
  });

  it('renders description when provided', () => {
    render(<PackageCard {...defaultProps} />);

    expect(screen.getByText('Try it out')).toBeInTheDocument();
  });

  it('renders minutes and expiration info', () => {
    render(<PackageCard {...defaultProps} />);

    expect(screen.getByText('30 minutes of audio')).toBeInTheDocument();
    expect(screen.getByText('Valid for 12 months')).toBeInTheDocument();
  });

  it('shows "Most Popular" badge when isPopular is true', () => {
    render(<PackageCard {...defaultProps} isPopular={true} />);

    expect(screen.getByText('Most Popular')).toBeInTheDocument();
  });

  it('does not show popular badge when isPopular is false', () => {
    render(<PackageCard {...defaultProps} isPopular={false} />);

    expect(screen.queryByText('Most Popular')).not.toBeInTheDocument();
  });

  it('shows savings badge when savingsPercent is set', () => {
    render(<PackageCard {...defaultProps} savingsPercent={20} />);

    expect(screen.getByText('Save 20%')).toBeInTheDocument();
  });

  it('does not show savings badge when savingsPercent is null', () => {
    render(<PackageCard {...defaultProps} savingsPercent={null} />);

    expect(screen.queryByText(/Save/)).not.toBeInTheDocument();
  });

  it('calls onPurchase with packageId when buy button clicked', () => {
    const onPurchase = jest.fn();
    render(<PackageCard {...defaultProps} onPurchase={onPurchase} />);

    fireEvent.click(screen.getByRole('button', { name: /buy now/i }));

    expect(onPurchase).toHaveBeenCalledTimes(1);
    expect(onPurchase).toHaveBeenCalledWith(1);
  });

  it('shows loading state when isLoading is true', () => {
    render(<PackageCard {...defaultProps} isLoading={true} />);

    expect(screen.getByText('Processing...')).toBeInTheDocument();
    expect(screen.getByRole('button')).toBeDisabled();
  });

  it('calculates and displays price per minute', () => {
    render(<PackageCard {...defaultProps} />);

    // $15.00 / 30 min = 50 cents per minute
    expect(screen.getByText('50¢ per minute')).toBeInTheDocument();
  });

  it('applies highlight styling for popular package', () => {
    const { container } = render(<PackageCard {...defaultProps} isPopular={true} />);

    // Popular packages should have primary border color
    expect(container.firstChild).toHaveClass('border-primary');
  });
});
```

**Implementation File**: `frontend/components/billing/PackageCard.tsx`

```tsx
'use client';

import { Check, Sparkles } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';

interface PackageCardProps {
  packageId: number;
  name: string;
  displayName: string;
  description?: string | null;
  minutes: number;
  priceCents: number;
  priceDisplay: string;
  savingsPercent?: number | null;
  isPopular: boolean;
  expiresMonths: number;
  onPurchase: (packageId: number) => void;
  isLoading: boolean;
}

export function PackageCard({
  packageId,
  displayName,
  description,
  minutes,
  priceDisplay,
  savingsPercent,
  isPopular,
  expiresMonths,
  onPurchase,
  isLoading,
}: PackageCardProps) {
  // Calculate price per minute in cents
  const priceValue = parseFloat(priceDisplay.replace('$', ''));
  const pricePerMinuteCents = Math.round((priceValue / minutes) * 100);

  return (
    <div
      className={`relative bg-white dark:bg-gray-800 rounded-lg border-2 p-6 transition-all ${
        isPopular
          ? 'border-primary shadow-lg scale-105'
          : 'border-gray-200 dark:border-gray-700 hover:border-primary/50'
      }`}
    >
      {/* Popular badge */}
      {isPopular && (
        <div className="absolute -top-3 left-1/2 -translate-x-1/2">
          <Badge className="bg-primary text-primary-foreground flex items-center gap-1">
            <Sparkles className="w-3 h-3" />
            Most Popular
          </Badge>
        </div>
      )}

      {/* Savings badge */}
      {savingsPercent && (
        <div className="absolute -top-3 right-4">
          <Badge
            variant="secondary"
            className="bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300"
          >
            Save {savingsPercent}%
          </Badge>
        </div>
      )}

      <div className="text-center mb-4 pt-2">
        <h3 className="text-xl font-bold">{displayName}</h3>
        {description && (
          <p className="text-sm text-muted-foreground mt-1">{description}</p>
        )}
      </div>

      <div className="text-center mb-4">
        <span className="text-4xl font-bold">{priceDisplay}</span>
        <p className="text-sm text-muted-foreground mt-1">
          {pricePerMinuteCents}¢ per minute
        </p>
      </div>

      <ul className="space-y-2 mb-6">
        <li className="flex items-center gap-2 text-sm">
          <Check className="w-4 h-4 text-green-500 flex-shrink-0" />
          <span>{minutes} minutes of audio</span>
        </li>
        <li className="flex items-center gap-2 text-sm">
          <Check className="w-4 h-4 text-green-500 flex-shrink-0" />
          <span>Valid for {expiresMonths} months</span>
        </li>
        <li className="flex items-center gap-2 text-sm">
          <Check className="w-4 h-4 text-green-500 flex-shrink-0" />
          <span>Use anytime</span>
        </li>
      </ul>

      <Button
        className="w-full"
        variant={isPopular ? 'default' : 'outline'}
        onClick={() => onPurchase(packageId)}
        disabled={isLoading}
      >
        {isLoading ? 'Processing...' : 'Buy Now'}
      </Button>
    </div>
  );
}
```

**Run tests**:
```bash
cd frontend
npm run test -- --testPathPattern="PackageCard"
```

---

### Task 4: Create PackageSelector Component (TDD)

**Test File**: `frontend/tests/unit/components/billing/PackageSelector.test.tsx`

Write tests FIRST:
```tsx
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { PackageSelector } from '@/components/billing/PackageSelector';
import { billingApi } from '@/lib/api/billing';

// Mock the API
jest.mock('@/lib/api/billing', () => ({
  billingApi: {
    getPackages: jest.fn(),
    createPackageCheckout: jest.fn(),
  },
}));

// Mock window.location
const mockLocation = { href: '' };
Object.defineProperty(window, 'location', {
  value: mockLocation,
  writable: true,
});

describe('PackageSelector', () => {
  let queryClient: QueryClient;

  const mockPackages = {
    packages: [
      {
        package_id: 1,
        name: 'starter',
        display_name: '30 Minutes',
        description: 'Try it out',
        minutes: 30,
        price_cents: 1500,
        price_display: '$15.00',
        currency: 'usd',
        savings_percent: null,
        is_popular: false,
        expires_months: 12,
        sort_order: 1,
      },
      {
        package_id: 2,
        name: 'standard',
        display_name: '100 Minutes',
        description: 'Most popular',
        minutes: 100,
        price_cents: 4000,
        price_display: '$40.00',
        currency: 'usd',
        savings_percent: 20,
        is_popular: true,
        expires_months: 12,
        sort_order: 2,
      },
    ],
  };

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    jest.clearAllMocks();
    mockLocation.href = '';
  });

  const renderWithProvider = (ui: React.ReactElement) => {
    return render(
      <QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>
    );
  };

  it('shows loading skeleton while fetching packages', () => {
    (billingApi.getPackages as jest.Mock).mockImplementation(
      () => new Promise(() => {}) // Never resolves
    );

    renderWithProvider(<PackageSelector />);

    expect(screen.getAllByTestId('skeleton')).toHaveLength(3);
  });

  it('renders all packages from API', async () => {
    (billingApi.getPackages as jest.Mock).mockResolvedValue(mockPackages);

    renderWithProvider(<PackageSelector />);

    await waitFor(() => {
      expect(screen.getByText('30 Minutes')).toBeInTheDocument();
      expect(screen.getByText('100 Minutes')).toBeInTheDocument();
    });
  });

  it('shows error message when API fails', async () => {
    (billingApi.getPackages as jest.Mock).mockRejectedValue(
      new Error('API Error')
    );

    renderWithProvider(<PackageSelector />);

    await waitFor(() => {
      expect(screen.getByText(/failed to load/i)).toBeInTheDocument();
    });
  });

  it('initiates checkout when buy button clicked', async () => {
    (billingApi.getPackages as jest.Mock).mockResolvedValue(mockPackages);
    (billingApi.createPackageCheckout as jest.Mock).mockResolvedValue({
      checkout_url: 'https://checkout.stripe.com/test',
      session_id: 'cs_test_123',
    });

    renderWithProvider(<PackageSelector />);

    await waitFor(() => {
      expect(screen.getByText('30 Minutes')).toBeInTheDocument();
    });

    // Click buy on first package
    const buyButtons = screen.getAllByRole('button', { name: /buy now/i });
    fireEvent.click(buyButtons[0]);

    await waitFor(() => {
      expect(billingApi.createPackageCheckout).toHaveBeenCalledWith(
        1,
        expect.objectContaining({
          success_url: expect.stringContaining('/billing'),
          cancel_url: expect.stringContaining('/billing'),
        })
      );
    });

    // Should redirect to Stripe
    expect(mockLocation.href).toBe('https://checkout.stripe.com/test');
  });

  it('shows loading state on clicked package during checkout', async () => {
    (billingApi.getPackages as jest.Mock).mockResolvedValue(mockPackages);
    (billingApi.createPackageCheckout as jest.Mock).mockImplementation(
      () => new Promise(() => {}) // Never resolves
    );

    renderWithProvider(<PackageSelector />);

    await waitFor(() => {
      expect(screen.getByText('30 Minutes')).toBeInTheDocument();
    });

    const buyButtons = screen.getAllByRole('button', { name: /buy now/i });
    fireEvent.click(buyButtons[0]);

    await waitFor(() => {
      expect(screen.getByText('Processing...')).toBeInTheDocument();
    });
  });
});
```

**Implementation File**: `frontend/components/billing/PackageSelector.tsx`

```tsx
'use client';

import { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { PackageCard } from './PackageCard';
import { billingApi } from '@/lib/api/billing';
import { Skeleton } from '@/components/ui/skeleton';
import { toast } from 'sonner';

export function PackageSelector() {
  const [loadingPackageId, setLoadingPackageId] = useState<number | null>(null);

  const { data, isLoading, error } = useQuery({
    queryKey: ['packages'],
    queryFn: () => billingApi.getPackages(),
  });

  const checkoutMutation = useMutation({
    mutationFn: (packageId: number) =>
      billingApi.createPackageCheckout(packageId, {
        success_url: `${window.location.origin}/dashboard/settings/billing?success=true`,
        cancel_url: `${window.location.origin}/dashboard/settings/billing?cancelled=true`,
      }),
    onSuccess: (data) => {
      // Redirect to Stripe Checkout
      window.location.href = data.checkout_url;
    },
    onError: (error: Error) => {
      toast.error('Failed to start checkout', {
        description: error.message,
      });
      setLoadingPackageId(null);
    },
  });

  const handlePurchase = (packageId: number) => {
    setLoadingPackageId(packageId);
    checkoutMutation.mutate(packageId);
  };

  if (isLoading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {[1, 2, 3].map((i) => (
          <Skeleton key={i} className="h-80 rounded-lg" data-testid="skeleton" />
        ))}
      </div>
    );
  }

  if (error || !data?.packages) {
    return (
      <div className="text-center py-8 text-muted-foreground">
        Failed to load packages. Please try again.
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
      {data.packages.map((pkg) => (
        <PackageCard
          key={pkg.package_id}
          packageId={pkg.package_id}
          name={pkg.name}
          displayName={pkg.display_name}
          description={pkg.description}
          minutes={pkg.minutes}
          priceCents={pkg.price_cents}
          priceDisplay={pkg.price_display}
          savingsPercent={pkg.savings_percent}
          isPopular={pkg.is_popular}
          expiresMonths={pkg.expires_months}
          onPurchase={handlePurchase}
          isLoading={loadingPackageId === pkg.package_id}
        />
      ))}
    </div>
  );
}
```

**Run tests**:
```bash
cd frontend
npm run test -- --testPathPattern="PackageSelector"
```

---

### Task 5: Create Component Index

**File**: `frontend/components/billing/index.ts`

```typescript
export { PackageCard } from './PackageCard';
export { PackageSelector } from './PackageSelector';
```

---

### Task 6: Update Billing Page

**File**: `frontend/app/(dashboard)/dashboard/settings/billing/page.tsx`

Update the billing page to include:
1. PackageSelector for purchasing minutes
2. Current credit balance display
3. "Manage Billing" button for Stripe Portal
4. Handle success/cancelled query params from Stripe

```tsx
'use client';

import { useEffect } from 'react';
import { useSearchParams } from 'next/navigation';
import { useAuth } from '@/lib/hooks/useAuth';
import { useTierData } from '@/hooks/useTierData';
import { usePricing, useUpgradeTier } from '@/lib/hooks/usePricing';
import { useQuery, useMutation } from '@tanstack/react-query';
import { billingApi } from '@/lib/api/billing';
import { formatPrice, formatMinutes, formatPodcastLimit } from '@/lib/utils/pricing';
import {
  Loader2,
  CreditCard,
  Coins,
  ExternalLink,
  Check,
  Sparkles,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { PackageSelector } from '@/components/billing/PackageSelector';
import { toast } from 'sonner';

export default function BillingPage() {
  const searchParams = useSearchParams();
  const { user, isLoading: authLoading } = useAuth();
  const { tierData, isLoading: tierLoading } = useTierData();
  const { data: pricing, isLoading: pricingLoading } = usePricing();

  // Check for Stripe redirect params
  useEffect(() => {
    if (searchParams.get('success') === 'true') {
      toast.success('Purchase successful!', {
        description: 'Your minutes have been added to your account.',
      });
    }
    if (searchParams.get('cancelled') === 'true') {
      toast.info('Purchase cancelled', {
        description: 'No charges were made.',
      });
    }
  }, [searchParams]);

  // Portal session mutation
  const portalMutation = useMutation({
    mutationFn: () =>
      billingApi.createPortalSession({
        return_url: window.location.href,
      }),
    onSuccess: (data) => {
      window.location.href = data.url;
    },
    onError: () => {
      toast.error('Failed to open billing portal');
    },
  });

  const isLoading = authLoading || tierLoading || pricingLoading;

  const currentTierName = tierData?.tier ?? 'free';
  const currentTier = pricing?.tiers.find((t) => t.tierName === currentTierName);
  const { tier: upgradeTier } = useUpgradeTier(currentTierName);

  if (isLoading) {
    return <BillingPageSkeleton />;
  }

  return (
    <div className="px-6 py-8 space-y-8" data-testid="billing-page">
      {/* Current Plan Section */}
      <section className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6">
        <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
          <CreditCard className="w-5 h-5" />
          Current Plan
        </h2>

        <div className="bg-gradient-to-r from-purple-50 to-blue-50 dark:from-purple-900/20 dark:to-blue-900/20 rounded-lg p-6 mb-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-2xl font-bold text-purple-600 dark:text-purple-400">
                {currentTier?.displayName ?? 'Free Plan'}
              </h3>
              <p className="text-gray-600 dark:text-gray-400 mt-1">
                Currently active
              </p>
            </div>
            <div className="text-right">
              <p className="text-3xl font-bold">
                {formatPrice(currentTier?.pricing?.priceCents ?? 0)}
              </p>
              {currentTier?.pricing?.priceCents ? (
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  per {currentTier.pricing.billingInterval}
                </p>
              ) : null}
            </div>
          </div>

          {currentTier && (
            <div className="border-t border-gray-200 dark:border-gray-700 pt-4 mt-4">
              <h4 className="font-semibold mb-2">Plan includes:</h4>
              <ul className="space-y-2 text-sm text-gray-600 dark:text-gray-400">
                <li className="flex items-start gap-2">
                  <Check className="w-4 h-4 text-green-600 dark:text-green-400 mt-0.5 shrink-0" />
                  <span>
                    {formatMinutes(currentTier.monthlyMinutesQuota)} of audio per
                    month
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <Check className="w-4 h-4 text-green-600 dark:text-green-400 mt-0.5 shrink-0" />
                  <span>{formatPodcastLimit(currentTier.maxPodcasts)}</span>
                </li>
                <li className="flex items-start gap-2">
                  <Check className="w-4 h-4 text-green-600 dark:text-green-400 mt-0.5 shrink-0" />
                  <span>
                    {currentTier.maxEpisodeDurationMinutes}-minute max episode
                    duration
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <Check className="w-4 h-4 text-green-600 dark:text-green-400 mt-0.5 shrink-0" />
                  <span>{currentTier.retentionDays} days audio retention</span>
                </li>
              </ul>
            </div>
          )}
        </div>

        {/* Upgrade Section */}
        {upgradeTier && (
          <div className="bg-primary/5 rounded-lg p-4 border border-primary/20">
            <div className="flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <Sparkles className="w-5 h-5 text-primary" />
                  <h4 className="font-semibold">
                    Upgrade to {upgradeTier.displayName}
                  </h4>
                </div>
                <p className="text-sm text-muted-foreground">
                  Get {formatMinutes(upgradeTier.monthlyMinutesQuota)}/month,{' '}
                  {formatPodcastLimit(upgradeTier.maxPodcasts)}, and more
                </p>
              </div>
              <div className="text-right">
                <p className="text-2xl font-bold">
                  {formatPrice(upgradeTier.pricing?.priceCents)}
                  <span className="text-sm font-normal text-muted-foreground">
                    /mo
                  </span>
                </p>
                <Button
                  className="mt-2"
                  onClick={() =>
                    (window.location.href = `/pricing?upgrade=${upgradeTier.tierName}`)
                  }
                >
                  Upgrade Now
                </Button>
              </div>
            </div>
          </div>
        )}
      </section>

      {/* Buy Minutes Section (F084) */}
      <section className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6">
        <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
          <Coins className="w-5 h-5" />
          Buy Additional Minutes
        </h2>
        <p className="text-muted-foreground mb-6">
          Need more audio minutes? Purchase a package below. Minutes are valid
          for 12 months.
        </p>

        <PackageSelector />
      </section>

      {/* Manage Billing Section */}
      <section className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6">
        <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
          <CreditCard className="w-5 h-5" />
          Billing Management
        </h2>
        <p className="text-muted-foreground mb-4">
          Manage your payment methods, view invoices, and update billing
          information through our secure billing portal.
        </p>

        <Button
          variant="outline"
          onClick={() => portalMutation.mutate()}
          disabled={portalMutation.isPending}
          className="flex items-center gap-2"
        >
          {portalMutation.isPending ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <ExternalLink className="w-4 h-4" />
          )}
          Manage Billing
        </Button>
      </section>
    </div>
  );
}

function BillingPageSkeleton() {
  return (
    <div className="px-6 py-8 space-y-8">
      <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6">
        <Skeleton className="h-6 w-32 mb-4" />
        <Skeleton className="h-40 w-full rounded-lg" />
      </div>
      <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6">
        <Skeleton className="h-6 w-48 mb-6" />
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-80 rounded-lg" />
          ))}
        </div>
      </div>
    </div>
  );
}
```

---

### Task 7: E2E Test

**File**: `frontend/tests/e2e/specs/billing-packages.spec.ts`

```typescript
import { test, expect } from '@playwright/test';
import { authenticatedTest } from '../fixtures';

authenticatedTest.describe('Billing Packages (F084)', () => {
  authenticatedTest.beforeEach(async ({ page }) => {
    await page.goto('/dashboard/settings/billing');
  });

  authenticatedTest('displays package cards', async ({ page }) => {
    // Wait for packages to load
    await expect(page.getByText('Buy Additional Minutes')).toBeVisible();

    // Should show at least one package
    await expect(page.getByText(/Minutes/)).toBeVisible();
  });

  authenticatedTest('shows package details', async ({ page }) => {
    // Wait for packages
    await expect(page.getByText('Buy Additional Minutes')).toBeVisible();

    // Check for package info
    await expect(page.getByText(/minutes of audio/)).toBeVisible();
    await expect(page.getByText(/Valid for/)).toBeVisible();
  });

  authenticatedTest('shows popular badge on popular package', async ({ page }) => {
    await expect(page.getByText('Most Popular')).toBeVisible();
  });

  authenticatedTest('manage billing button opens portal', async ({ page }) => {
    const portalButton = page.getByRole('button', { name: /manage billing/i });
    await expect(portalButton).toBeVisible();

    // Click should trigger redirect (we just verify button exists)
    await expect(portalButton).toBeEnabled();
  });

  authenticatedTest('handles success redirect param', async ({ page }) => {
    await page.goto('/dashboard/settings/billing?success=true');

    // Should show success toast
    await expect(page.getByText('Purchase successful')).toBeVisible();
  });

  authenticatedTest('handles cancelled redirect param', async ({ page }) => {
    await page.goto('/dashboard/settings/billing?cancelled=true');

    // Should show info toast
    await expect(page.getByText('Purchase cancelled')).toBeVisible();
  });
});
```

---

## Verification Checklist

Before marking implementation complete:

- [ ] TypeScript types added to `src/types/billing.ts`
- [ ] API client methods added to `lib/api/billing.ts`
- [ ] PackageCard component created and tested
- [ ] PackageSelector component created and tested
- [ ] Billing page updated with all sections
- [ ] Success/cancelled params handled
- [ ] Stripe Portal button working
- [ ] All unit tests pass
- [ ] E2E tests pass
- [ ] No TypeScript errors (`npm run type-check`)
- [ ] No lint errors (`npm run lint`)
- [ ] Page loads without errors at `/dashboard/settings/billing`

---

## Run All Tests

```bash
cd frontend

# Unit tests
npm run test -- --testPathPattern="billing"

# E2E tests
npm run test:e2e -- billing-packages.spec.ts

# Type check
npm run type-check

# Lint
npm run lint
```

---

## Report

When complete, generate implementation report at:
`docs/reports/F084-frontend-implementation-report.md`

Include:
1. Components created/modified
2. Test coverage summary
3. Any deviations from design
4. Known issues or limitations
5. Screenshots of key UI states
