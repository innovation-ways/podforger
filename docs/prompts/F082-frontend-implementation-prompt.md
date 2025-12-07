# F082 Frontend Implementation Prompt

## Context

You are implementing the frontend components for the Annual Subscriptions feature (F082) for PodForger. This adds a billing interval toggle and displays annual pricing with savings.

**Design Document**: `docs/design/DD-F082-Annual-Subscriptions.md`

Read this document COMPLETELY before starting.

## Feature Summary

**Goal**: Update frontend to:
1. Display monthly/annual toggle on pricing page
2. Show annual price with "Save 17%" badge
3. Display monthly equivalent ($8.33/mo) for annual plans
4. Handle plan switching in settings

---

## Implementation Tasks

### Task 1: Update TypeScript Types

**File**: `frontend/src/types/api/pricing.generated.ts`

Add new types:

```typescript
export interface AnnualPricingInfo {
  priceCents: number;
  currency: string;
  billingInterval: "year";
  stripePriceId: string | null;
  planGroupId: number;
  monthlyCostCents: number;
  savingsPercent: number;
  savingsCents: number;
}

// Update existing PricingInfo
export interface PricingInfo {
  priceCents: number;
  currency: string;
  billingInterval: "month" | "year";
  stripePriceId: string | null;
  planGroupId: number | null;  // NEW
}

// Update existing PricingTier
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
  annualPricing: AnnualPricingInfo | null;  // NEW
  isHighlighted: boolean;
  ctaText: string;
  sortOrder: number;
}
```

---

### Task 2: Create BillingIntervalToggle Component

**File**: `frontend/components/pricing/BillingIntervalToggle.tsx` (NEW)

```tsx
"use client";

import { useState } from "react";
import { Switch } from "@/components/ui/switch";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

interface BillingIntervalToggleProps {
  onIntervalChange: (interval: "month" | "year") => void;
  savingsPercent?: number;
  defaultInterval?: "month" | "year";
  className?: string;
}

export function BillingIntervalToggle({
  onIntervalChange,
  savingsPercent = 17,
  defaultInterval = "month",
  className,
}: BillingIntervalToggleProps) {
  const [isAnnual, setIsAnnual] = useState(defaultInterval === "year");

  const handleChange = (checked: boolean) => {
    setIsAnnual(checked);
    onIntervalChange(checked ? "year" : "month");
  };

  return (
    <div className={cn("flex items-center justify-center gap-4 py-6", className)}>
      <span
        className={cn(
          "text-sm font-medium transition-colors",
          !isAnnual ? "text-foreground" : "text-muted-foreground"
        )}
      >
        Monthly
      </span>

      <Switch
        checked={isAnnual}
        onCheckedChange={handleChange}
        aria-label="Toggle between monthly and annual billing"
      />

      <span
        className={cn(
          "text-sm font-medium transition-colors",
          isAnnual ? "text-foreground" : "text-muted-foreground"
        )}
      >
        Annual
      </span>

      {savingsPercent > 0 && (
        <Badge
          variant="secondary"
          className="bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-100"
        >
          Save {savingsPercent}%
        </Badge>
      )}
    </div>
  );
}
```

---

### Task 3: Create Component Index

**File**: `frontend/components/pricing/index.ts` (NEW)

```typescript
export { BillingIntervalToggle } from "./BillingIntervalToggle";
```

---

### Task 4: Update PricingSection Component

**File**: `frontend/components/landing/PricingSection.tsx`

Update to include billing toggle and annual pricing display:

```tsx
"use client";

import { useState } from "react";
import { BillingIntervalToggle } from "@/components/pricing";
import { usePricing } from "@/lib/hooks/usePricing";
import { formatCurrency } from "@/lib/utils/pricing";

export function PricingSection() {
  const [billingInterval, setBillingInterval] = useState<"month" | "year">("month");
  const { data: pricingData, isLoading } = usePricing();

  if (isLoading) {
    return <PricingSkeleton />;
  }

  // Find max savings percent for toggle badge
  const maxSavings = pricingData?.tiers.reduce((max, tier) => {
    return tier.annualPricing?.savingsPercent
      ? Math.max(max, tier.annualPricing.savingsPercent)
      : max;
  }, 0) ?? 0;

  return (
    <section className="py-24">
      <div className="container mx-auto px-4">
        <h2 className="text-3xl font-bold text-center mb-4">
          Simple, Transparent Pricing
        </h2>
        <p className="text-muted-foreground text-center mb-8">
          Choose the plan that works for you
        </p>

        {/* Billing Toggle */}
        <BillingIntervalToggle
          onIntervalChange={setBillingInterval}
          savingsPercent={maxSavings}
          defaultInterval="month"
        />

        {/* Pricing Cards */}
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8 max-w-5xl mx-auto">
          {pricingData?.tiers.map((tier) => (
            <PricingCard
              key={tier.tierName}
              tier={tier}
              billingInterval={billingInterval}
            />
          ))}
        </div>
      </div>
    </section>
  );
}

interface PricingCardProps {
  tier: PricingTier;
  billingInterval: "month" | "year";
}

function PricingCard({ tier, billingInterval }: PricingCardProps) {
  const isAnnual = billingInterval === "year";
  const hasAnnualPricing = tier.annualPricing !== null;

  // Determine which pricing to display
  const displayPrice = isAnnual && hasAnnualPricing
    ? {
        amount: tier.annualPricing!.monthlyCostCents / 100,
        label: "/mo",
        sublabel: "billed annually",
        total: tier.annualPricing!.priceCents / 100,
        savings: tier.annualPricing!.savingsCents / 100,
      }
    : {
        amount: (tier.pricing?.priceCents ?? 0) / 100,
        label: "/mo",
        sublabel: null,
        total: null,
        savings: null,
      };

  return (
    <div
      className={cn(
        "relative rounded-lg border p-6",
        tier.isHighlighted && "border-primary ring-2 ring-primary"
      )}
    >
      {/* Highlighted badge */}
      {tier.isHighlighted && (
        <div className="absolute -top-3 left-1/2 -translate-x-1/2">
          <Badge>Most Popular</Badge>
        </div>
      )}

      {/* Tier name and description */}
      <h3 className="text-xl font-semibold">{tier.displayName}</h3>
      <p className="text-muted-foreground mt-1 text-sm">{tier.description}</p>

      {/* Price display */}
      <div className="mt-6">
        <div className="flex items-baseline gap-1">
          <span className="text-4xl font-bold">
            ${displayPrice.amount.toFixed(displayPrice.amount % 1 === 0 ? 0 : 2)}
          </span>
          <span className="text-muted-foreground">{displayPrice.label}</span>
        </div>

        {/* Annual billing note */}
        {displayPrice.sublabel && (
          <p className="text-sm text-muted-foreground mt-1">
            {displayPrice.sublabel}
            {displayPrice.total && (
              <span className="ml-1">
                (${displayPrice.total}/year)
              </span>
            )}
          </p>
        )}

        {/* Savings badge */}
        {displayPrice.savings && displayPrice.savings > 0 && (
          <Badge variant="outline" className="mt-2 text-green-600 border-green-600">
            Save ${displayPrice.savings}/year
          </Badge>
        )}
      </div>

      {/* Features */}
      <ul className="mt-6 space-y-3">
        <li className="flex items-center gap-2">
          <CheckIcon className="h-4 w-4 text-green-500" />
          <span>{tier.monthlyMinutesQuota} minutes/month</span>
        </li>
        {tier.maxPodcasts ? (
          <li className="flex items-center gap-2">
            <CheckIcon className="h-4 w-4 text-green-500" />
            <span>{tier.maxPodcasts} podcasts</span>
          </li>
        ) : (
          <li className="flex items-center gap-2">
            <CheckIcon className="h-4 w-4 text-green-500" />
            <span>Unlimited podcasts</span>
          </li>
        )}
        {tier.features.canPublishPublicly && (
          <li className="flex items-center gap-2">
            <CheckIcon className="h-4 w-4 text-green-500" />
            <span>Public publishing</span>
          </li>
        )}
        {tier.features.hasAnalytics && (
          <li className="flex items-center gap-2">
            <CheckIcon className="h-4 w-4 text-green-500" />
            <span>Analytics</span>
          </li>
        )}
      </ul>

      {/* CTA Button */}
      <Button
        className="w-full mt-6"
        variant={tier.isHighlighted ? "default" : "outline"}
      >
        {tier.ctaText}
      </Button>
    </div>
  );
}
```

---

### Task 5: Update usePricing Hook

**File**: `frontend/lib/hooks/usePricing.ts`

Ensure hook handles new response format:

```typescript
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";
import type { PricingResponse } from "@/src/types/api/pricing.generated";

export function usePricing() {
  return useQuery<PricingResponse>({
    queryKey: ["pricing"],
    queryFn: async () => {
      const response = await apiClient.get("/api/v1/pricing");
      return response.data;
    },
    staleTime: 5 * 60 * 1000, // 5 minutes cache
  });
}
```

---

### Task 6: Add formatCurrency Utility

**File**: `frontend/lib/utils/pricing.ts`

Add or update utility functions:

```typescript
/**
 * Format cents to display currency.
 */
export function formatCurrency(
  cents: number,
  currency: string = "USD"
): string {
  const amount = cents / 100;
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
    minimumFractionDigits: amount % 1 === 0 ? 0 : 2,
  }).format(amount);
}

/**
 * Calculate monthly equivalent for annual price.
 */
export function calculateMonthlyEquivalent(annualCents: number): number {
  return Math.round(annualCents / 12);
}

/**
 * Calculate savings between monthly and annual.
 */
export function calculateSavings(
  monthlyPriceCents: number,
  annualPriceCents: number
): { percent: number; cents: number } {
  const yearlyIfMonthly = monthlyPriceCents * 12;
  const savingsCents = yearlyIfMonthly - annualPriceCents;
  const savingsPercent = Math.round((savingsCents / yearlyIfMonthly) * 100);
  return { percent: savingsPercent, cents: savingsCents };
}
```

---

### Task 7: Settings Page - Plan Switching

**File**: `frontend/app/(dashboard)/dashboard/settings/billing/page.tsx`

Add plan switching UI:

```tsx
"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { apiClient } from "@/lib/api/client";
import { useSubscription } from "@/lib/hooks/useSubscription";
import { formatCurrency } from "@/lib/utils/pricing";

export default function BillingSettingsPage() {
  const { data: subscription } = useSubscription();
  const queryClient = useQueryClient();
  const [isLoading, setIsLoading] = useState(false);

  const switchIntervalMutation = useMutation({
    mutationFn: async (targetInterval: "month" | "year") => {
      const response = await apiClient.post("/api/v1/subscriptions/switch-interval", {
        targetInterval,
      });
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["subscription"] });
    },
  });

  const isAnnual = subscription?.plan?.billingInterval === "year";
  const canSwitchToAnnual = !isAnnual && subscription?.plan?.planGroupId;
  const canSwitchToMonthly = isAnnual;

  const handleSwitch = async (targetInterval: "month" | "year") => {
    if (!confirm(`Switch to ${targetInterval}ly billing?`)) return;

    setIsLoading(true);
    try {
      await switchIntervalMutation.mutateAsync(targetInterval);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Billing Settings</h1>

      <Card>
        <CardHeader>
          <CardTitle>Current Plan</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">{subscription?.plan?.displayName}</p>
              <p className="text-sm text-muted-foreground">
                {formatCurrency(subscription?.plan?.priceCents ?? 0)}
                /{subscription?.plan?.billingInterval}
              </p>
            </div>
            <Badge variant={isAnnual ? "default" : "outline"}>
              {isAnnual ? "Annual" : "Monthly"}
            </Badge>
          </div>

          {/* Switch to Annual */}
          {canSwitchToAnnual && (
            <div className="border rounded-lg p-4 bg-muted/50">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-medium">Switch to Annual</p>
                  <p className="text-sm text-muted-foreground">
                    Save 17% with annual billing
                  </p>
                </div>
                <Button
                  onClick={() => handleSwitch("year")}
                  disabled={isLoading}
                >
                  {isLoading ? "Switching..." : "Switch to Annual"}
                </Button>
              </div>
            </div>
          )}

          {/* Switch to Monthly (scheduled) */}
          {canSwitchToMonthly && (
            <div className="border rounded-lg p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-medium">Switch to Monthly</p>
                  <p className="text-sm text-muted-foreground">
                    Change will take effect at period end
                  </p>
                </div>
                <Button
                  variant="outline"
                  onClick={() => handleSwitch("month")}
                  disabled={isLoading}
                >
                  {isLoading ? "Scheduling..." : "Schedule Switch"}
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
```

---

## Unit Tests

### Test File: `frontend/tests/unit/components/pricing/BillingIntervalToggle.test.tsx`

```typescript
import { render, screen, fireEvent } from "@testing-library/react";
import { BillingIntervalToggle } from "@/components/pricing/BillingIntervalToggle";

describe("BillingIntervalToggle", () => {
  it("renders monthly and annual labels", () => {
    render(<BillingIntervalToggle onIntervalChange={() => {}} />);
    expect(screen.getByText("Monthly")).toBeInTheDocument();
    expect(screen.getByText("Annual")).toBeInTheDocument();
  });

  it("shows savings badge when savingsPercent provided", () => {
    render(<BillingIntervalToggle onIntervalChange={() => {}} savingsPercent={17} />);
    expect(screen.getByText("Save 17%")).toBeInTheDocument();
  });

  it("calls onIntervalChange when toggled", () => {
    const onIntervalChange = jest.fn();
    render(<BillingIntervalToggle onIntervalChange={onIntervalChange} />);

    const toggle = screen.getByRole("switch");
    fireEvent.click(toggle);

    expect(onIntervalChange).toHaveBeenCalledWith("year");
  });

  it("starts with monthly when defaultInterval is month", () => {
    render(<BillingIntervalToggle onIntervalChange={() => {}} defaultInterval="month" />);
    const toggle = screen.getByRole("switch");
    expect(toggle).not.toBeChecked();
  });

  it("starts with annual when defaultInterval is year", () => {
    render(<BillingIntervalToggle onIntervalChange={() => {}} defaultInterval="year" />);
    const toggle = screen.getByRole("switch");
    expect(toggle).toBeChecked();
  });
});
```

### Test File: `frontend/tests/unit/lib/utils/pricing.test.ts`

```typescript
import {
  formatCurrency,
  calculateMonthlyEquivalent,
  calculateSavings,
} from "@/lib/utils/pricing";

describe("formatCurrency", () => {
  it("formats cents to dollars", () => {
    expect(formatCurrency(1000)).toBe("$10");
    expect(formatCurrency(1099)).toBe("$10.99");
  });

  it("handles zero", () => {
    expect(formatCurrency(0)).toBe("$0");
  });
});

describe("calculateMonthlyEquivalent", () => {
  it("divides annual by 12", () => {
    expect(calculateMonthlyEquivalent(12000)).toBe(1000);
    expect(calculateMonthlyEquivalent(10000)).toBe(833);
  });
});

describe("calculateSavings", () => {
  it("calculates percent and cents saved", () => {
    const result = calculateSavings(1000, 10000);
    expect(result.percent).toBe(17);
    expect(result.cents).toBe(2000);
  });
});
```

---

## E2E Tests

### Test File: `frontend/tests/e2e/specs/annual-subscription.spec.ts`

```typescript
import { test, expect } from "@playwright/test";

test.describe("Annual Subscription", () => {
  test("pricing page shows billing toggle", async ({ page }) => {
    await page.goto("/pricing");

    await expect(page.getByText("Monthly")).toBeVisible();
    await expect(page.getByText("Annual")).toBeVisible();
    await expect(page.getByText(/Save \d+%/)).toBeVisible();
  });

  test("toggle switches to annual pricing", async ({ page }) => {
    await page.goto("/pricing");

    // Initially shows monthly
    await expect(page.getByText("$10")).toBeVisible();

    // Click toggle
    await page.getByRole("switch").click();

    // Shows annual pricing (monthly equivalent)
    await expect(page.getByText("$8")).toBeVisible();
    await expect(page.getByText(/billed annually/)).toBeVisible();
  });

  test("annual card shows savings", async ({ page }) => {
    await page.goto("/pricing");
    await page.getByRole("switch").click();

    await expect(page.getByText(/Save \$20\/year/)).toBeVisible();
  });
});
```

---

## Validation Checklist

Before marking complete:

- [ ] TypeScript types updated with annual pricing
- [ ] BillingIntervalToggle component created
- [ ] PricingSection updated with toggle
- [ ] Price display shows monthly equivalent for annual
- [ ] Savings badge displays correctly
- [ ] usePricing hook handles new response
- [ ] Billing settings page has switch UI
- [ ] All unit tests pass
- [ ] E2E tests pass
- [ ] No TypeScript errors (`npm run type-check`)
- [ ] No lint errors (`npm run lint`)

---

## Quick Commands

```bash
# Run frontend dev server
cd frontend && npm run dev

# Run unit tests
npm run test

# Run specific test file
npm run test -- BillingIntervalToggle

# Run E2E tests
npm run test:e2e

# Type check
npm run type-check

# Lint
npm run lint
```
