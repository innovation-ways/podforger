# F048-Frontend-Implementation-Prompt

**Task**: Implement frontend UI for F048: Subscription Tier Implementation
**Component**: Frontend (Next.js 16, React 19, UI Components)
**Agent Type**: Implementation Agent
**Workflow**: Workflow A (Full Pipeline) - Phase 2: Implementation

---

## Context

You are implementing the frontend UI for F048: Subscription Tier Implementation. This includes pricing page, feature gates, upgrade prompts, downgrade dialogs, and tier badges.

**Design Documents**:
- Read `docs/design/DD-F048-Overview.md` for business requirements
- Read `docs/design/DD-F048-Frontend.md` for detailed frontend specifications
- Read `docs/design/DD-F048-Backend.md` for API contracts

**Prerequisites**:
- F048 Backend implementation complete (API endpoints available)
- F047 Stripe integration complete (billing flow exists)

---

## Your Task

Implement the frontend layer specified in DD-F048-Frontend.md using TDD (Test-Driven Development).

### TDD Workflow (RED-GREEN-REFACTOR)

#### 🔴 RED: Write Failing Tests First

1. **Component tests (Vitest)**:
   - `frontend/components/tier/__tests__/FeatureGate.test.tsx`
   - `frontend/components/tier/__tests__/LockedFeature.test.tsx`
   - `frontend/components/tier/__tests__/TierBadge.test.tsx`

2. **E2E tests (Playwright)**:
   - `frontend/tests/e2e/tier.spec.ts`
   - `frontend/tests/e2e/pricing.spec.ts`

#### 🟢 GREEN: Minimal Implementation

1. **Core Components**:
   - `frontend/components/tier/FeatureGate.tsx`
   - `frontend/components/tier/LockedFeature.tsx`
   - `frontend/components/tier/TierBadge.tsx`
   - `frontend/components/tier/UpgradeModal.tsx`
   - `frontend/components/tier/UpgradeBanner.tsx`
   - `frontend/components/tier/DowngradeDialog.tsx`

2. **Pages**:
   - `frontend/app/(marketing)/pricing/page.tsx`
   - `frontend/components/pricing/PricingTable.tsx`

3. **Hooks & State**:
   - `frontend/lib/hooks/useTierData.ts`
   - `frontend/lib/stores/upgradeModalStore.ts`

#### 🔵 REFACTOR: Optimize and Clean

1. **Performance optimization** (memoization, lazy loading)
2. **Accessibility audit** (WCAG 2.1 AA compliance)
3. **Responsive design** (mobile, tablet, desktop)
4. **Error handling** (loading states, fallbacks)

---

## Detailed Implementation Steps

### Step 1: Write Component Tests (RED)

**File**: `frontend/components/tier/__tests__/FeatureGate.test.tsx`

```tsx
import { render, screen } from "@testing-library/react";
import { FeatureGate } from "../FeatureGate";
import { useTierData } from "@/lib/hooks/useTierData";
import { vi } from "vitest";

vi.mock("@/lib/hooks/useTierData");

describe("FeatureGate", () => {
  it("renders children when user has feature access", () => {
    (useTierData as any).mockReturnValue({
      tierData: {
        features: {
          can_publish_publicly: true,
        },
      },
      isLoading: false,
    });

    render(
      <FeatureGate feature="can_publish_publicly">
        <div>Premium Content</div>
      </FeatureGate>
    );

    expect(screen.getByText("Premium Content")).toBeInTheDocument();
  });

  it("renders LockedFeature when user lacks access", () => {
    (useTierData as any).mockReturnValue({
      tierData: {
        features: {
          can_publish_publicly: false,
        },
      },
      isLoading: false,
    });

    render(
      <FeatureGate feature="can_publish_publicly">
        <div>Premium Content</div>
      </FeatureGate>
    );

    expect(screen.queryByText("Premium Content")).not.toBeInTheDocument();
    expect(screen.getByText("Public Publishing")).toBeInTheDocument();
    expect(screen.getByText("Upgrade to Pro to Unlock")).toBeInTheDocument();
  });

  it("renders fallback when provided", () => {
    (useTierData as any).mockReturnValue({
      tierData: {
        features: {
          can_publish_publicly: false,
        },
      },
      isLoading: false,
    });

    render(
      <FeatureGate
        feature="can_publish_publicly"
        fallback={<div>Custom Fallback</div>}
        showUpgrade={false}
      >
        <div>Premium Content</div>
      </FeatureGate>
    );

    expect(screen.getByText("Custom Fallback")).toBeInTheDocument();
  });

  it("shows loading state while fetching tier data", () => {
    (useTierData as any).mockReturnValue({
      tierData: undefined,
      isLoading: true,
    });

    render(
      <FeatureGate feature="can_publish_publicly">
        <div>Premium Content</div>
      </FeatureGate>
    );

    // Should show skeleton loader
    expect(screen.queryByText("Premium Content")).not.toBeInTheDocument();
  });
});
```

**File**: `frontend/components/tier/__tests__/TierBadge.test.tsx`

```tsx
import { render, screen } from "@testing-library/react";
import { TierBadge } from "../TierBadge";
import { useTierData } from "@/lib/hooks/useTierData";
import { vi } from "vitest";

vi.mock("@/lib/hooks/useTierData");

describe("TierBadge", () => {
  it("displays Free tier badge", () => {
    (useTierData as any).mockReturnValue({
      tierData: {
        tier: "free",
        tier_display_name: "Free Tier",
      },
      isLoading: false,
    });

    render(<TierBadge />);

    expect(screen.getByText("Free")).toBeInTheDocument();
  });

  it("displays Pro tier badge with crown icon", () => {
    (useTierData as any).mockReturnValue({
      tierData: {
        tier: "pro",
        tier_display_name: "Pro Tier",
      },
      isLoading: false,
    });

    render(<TierBadge />);

    expect(screen.getByText("Pro")).toBeInTheDocument();
    // Crown icon should be present
  });

  it("displays compact variant", () => {
    (useTierData as any).mockReturnValue({
      tierData: {
        tier: "pro",
        tier_display_name: "Pro Tier",
      },
      isLoading: false,
    });

    const { container } = render(<TierBadge variant="compact" />);

    expect(screen.getByText("Pro")).toBeInTheDocument();
    // Should have compact styling
  });
});
```

**Run tests** - they should FAIL ❌ (components don't exist yet)

---

### Step 2: Implement Core Components (GREEN)

Implement components exactly as specified in DD-F048-Frontend.md.

**File**: `frontend/lib/hooks/useTierData.ts`

```tsx
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";

interface TierFeatures {
  can_publish_publicly: boolean;
  has_analytics: boolean;
  has_youtube_integration: boolean;
  has_rss_feeds: boolean;
}

interface PodcastQuota {
  current: number;
  max: number | null;
}

interface MonthlyMinutesQuota {
  used: number;
  quota: number;
  remaining: number;
  percentage_used: number;
}

interface BillingPeriod {
  start: string;
  end: string;
}

export interface UserTierResponse {
  tier: string;
  tier_display_name: string;
  podcasts: PodcastQuota;
  monthly_minutes: MonthlyMinutesQuota;
  alacarte_minutes: number;
  billing_period: BillingPeriod;
  features: TierFeatures;
}

export function useTierData() {
  const query = useQuery<UserTierResponse>({
    queryKey: ["user-tier"],
    queryFn: async () => {
      const response = await apiClient.get("/api/v1/users/me/tier");
      return response.data;
    },
    staleTime: 1000 * 60 * 5, // 5 minutes
    refetchOnWindowFocus: true,
  });

  return {
    tierData: query.data,
    isLoading: query.isLoading,
    error: query.error,
    refetch: query.refetch,
  };
}
```

**File**: `frontend/components/tier/FeatureGate.tsx`

Copy implementation from DD-F048-Frontend.md section 4.1.

**File**: `frontend/components/tier/LockedFeature.tsx`

Copy implementation from DD-F048-Frontend.md section 4.2.

**File**: `frontend/components/tier/TierBadge.tsx`

Copy implementation from DD-F048-Frontend.md section 6.1.

**Run tests** - they should PASS ✅

---

### Step 3: Implement Pricing Page (GREEN)

**File**: `frontend/app/(marketing)/pricing/page.tsx`

Copy implementation from DD-F048-Frontend.md section 3.1.1.

**File**: `frontend/components/pricing/PricingTable.tsx`

Copy implementation from DD-F048-Frontend.md section 3.1.2.

**File**: `frontend/components/pricing/PricingFAQ.tsx`

Copy implementation from DD-F048-Frontend.md section 3.1.3.

**File**: `frontend/components/pricing/PricingHero.tsx`

```tsx
export function PricingHero() {
  return (
    <div className="text-center py-16 px-4">
      <h1 className="text-4xl md:text-5xl font-bold mb-4">
        Choose Your Perfect Plan
      </h1>
      <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
        Start for free, upgrade anytime. All plans include AI-powered podcast generation with multiple voices.
      </p>
    </div>
  );
}
```

---

### Step 4: Implement Upgrade & Downgrade UI (GREEN)

**File**: `frontend/lib/stores/upgradeModalStore.ts`

Copy implementation from DD-F048-Frontend.md section 8.1.

**File**: `frontend/components/tier/UpgradeModal.tsx`

Copy implementation from DD-F048-Frontend.md section 5.1.

**File**: `frontend/components/tier/UpgradeBanner.tsx`

Copy implementation from DD-F048-Frontend.md section 5.2.

**File**: `frontend/components/tier/DowngradeDialog.tsx`

Copy implementation from DD-F048-Frontend.md section 5.3.

---

### Step 5: Write E2E Tests (RED)

**File**: `frontend/tests/e2e/tier.spec.ts`

```typescript
import { test, expect } from "@playwright/test";

test.describe("Tier System E2E", () => {
  test("Free user sees locked features", async ({ page }) => {
    // Login as Free user
    await page.goto("/login");
    await page.fill('input[name="email"]', "free@test.com");
    await page.fill('input[name="password"]', "password");
    await page.click('button[type="submit"]');

    // Navigate to podcast analytics
    await page.goto("/podcasts/1/analytics");

    // Should see LockedFeature component
    await expect(page.locator("text=Advanced Analytics")).toBeVisible();
    await expect(page.locator("text=Upgrade to Pro to Unlock")).toBeVisible();
  });

  test("Pro user can access all features", async ({ page }) => {
    // Login as Pro user
    await page.goto("/login");
    await page.fill('input[name="email"]', "pro@test.com");
    await page.fill('input[name="password"]', "password");
    await page.click('button[type="submit"]');

    // Navigate to podcast analytics
    await page.goto("/podcasts/1/analytics");

    // Should see analytics component (not locked)
    await expect(page.locator("text=Listens Over Time")).toBeVisible();
  });

  test("Pricing page displays all tiers", async ({ page }) => {
    await page.goto("/pricing");

    // Check tier cards
    await expect(page.locator("text=Free Tier")).toBeVisible();
    await expect(page.locator("text=Pro Tier")).toBeVisible();
    await expect(page.locator("text=30 minutes")).toBeVisible(); // Free quota
    await expect(page.locator("text=240 minutes")).toBeVisible(); // Pro quota
  });

  test("Upgrade modal shows feature benefits", async ({ page }) => {
    // Login as Free user
    await page.goto("/login");
    await page.fill('input[name="email"]', "free@test.com");
    await page.fill('input[name="password"]', "password");
    await page.click('button[type="submit"]');

    // Try to access locked feature
    await page.goto("/podcasts/1/analytics");
    await page.click("text=Upgrade to Pro to Unlock");

    // Upgrade modal should appear
    await expect(page.locator("text=Upgrade to Pro")).toBeVisible();
    await expect(page.locator("text=Track listener demographics")).toBeVisible();
  });

  test("Downgrade dialog shows consequences", async ({ page }) => {
    // Login as Pro user with 5 podcasts
    await page.goto("/login");
    await page.fill('input[name="email"]', "pro-with-many-podcasts@test.com");
    await page.fill('input[name="password"]', "password");
    await page.click('button[type="submit"]');

    // Go to billing settings
    await page.goto("/settings/billing");
    await page.click("text=Cancel Subscription");

    // Downgrade dialog should show affected podcasts
    await expect(page.locator("text=Confirm Downgrade to Free Tier")).toBeVisible();
    await expect(page.locator("text=2 podcasts will be affected")).toBeVisible();
    await expect(page.locator("text=Marked as read-only")).toBeVisible();
  });

  test("Upgrade banner appears at 80% quota", async ({ page, context }) => {
    // Mock API response with 80% quota used
    await context.route("**/api/v1/users/me/tier", async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify({
          tier: "free",
          tier_display_name: "Free Tier",
          monthly_minutes: {
            used: 24,
            quota: 30,
            remaining: 6,
            percentage_used: 80,
          },
          podcasts: { current: 2, max: 3 },
          features: {
            can_publish_publicly: false,
            has_analytics: false,
            has_youtube_integration: false,
            has_rss_feeds: false,
          },
        }),
      });
    });

    await page.goto("/login");
    await page.fill('input[name="email"]', "free@test.com");
    await page.fill('input[name="password"]', "password");
    await page.click('button[type="submit"]');

    await page.goto("/dashboard");

    // Should see upgrade banner
    await expect(page.locator("text=Approaching Your Free Tier Limits")).toBeVisible();
    await expect(page.locator("text=80%")).toBeVisible();
  });

  test("Tier badge displays correctly in navigation", async ({ page }) => {
    // Login as Pro user
    await page.goto("/login");
    await page.fill('input[name="email"]', "pro@test.com");
    await page.fill('input[name="password"]', "password");
    await page.click('button[type="submit"]');

    await page.goto("/dashboard");

    // Should see Pro badge in navigation
    await expect(page.locator("text=Pro")).toBeVisible();
  });
});

test.describe("Pricing Page E2E", () => {
  test("displays tier comparison correctly", async ({ page }) => {
    await page.goto("/pricing");

    // Free tier
    await expect(page.locator("text=Free Tier")).toBeVisible();
    await expect(page.locator("text=30 minutes")).toBeVisible();
    await expect(page.locator("text=Up to 3 podcasts")).toBeVisible();

    // Pro tier
    await expect(page.locator("text=Pro Tier")).toBeVisible();
    await expect(page.locator("text=240 minutes")).toBeVisible();
    await expect(page.locator("text=Unlimited podcasts")).toBeVisible();
    await expect(page.locator("text=$10")).toBeVisible();
  });

  test("unauthenticated user can view pricing", async ({ page }) => {
    await page.goto("/pricing");

    // Should see all tiers
    await expect(page.locator("text=Free Tier")).toBeVisible();
    await expect(page.locator("text=Pro Tier")).toBeVisible();

    // Get Started Free button should link to signup
    await page.click("text=Get Started Free");
    await expect(page).toHaveURL(/.*signup/);
  });

  test("authenticated free user can upgrade", async ({ page }) => {
    // Login as Free user
    await page.goto("/login");
    await page.fill('input[name="email"]', "free@test.com");
    await page.fill('input[name="password"]', "password");
    await page.click('button[type="submit"]');

    await page.goto("/pricing");

    // Click Upgrade to Pro
    await page.click("text=Upgrade to Pro");

    // Should redirect to billing page with upgrade parameter
    await expect(page).toHaveURL(/.*settings\/billing.*upgrade=pro/);
  });

  test("FAQ section is visible and interactive", async ({ page }) => {
    await page.goto("/pricing");

    // Should see FAQ section
    await expect(page.locator("text=Frequently Asked Questions")).toBeVisible();

    // Click first FAQ item
    await page.click("text=Can I upgrade or downgrade my plan anytime?");

    // Answer should be visible
    await expect(page.locator("text=You can upgrade to Pro at any time")).toBeVisible();
  });
});
```

**Run E2E tests** - they should FAIL ❌ initially, then PASS ✅ after implementation

---

### Step 6: Apply Feature Gates Throughout App (REFACTOR)

**File**: `frontend/app/(dashboard)/podcasts/[id]/analytics/page.tsx`

```tsx
import { FeatureGate } from "@/components/tier/FeatureGate";
import { AnalyticsDashboard } from "@/components/analytics/AnalyticsDashboard";

export default function PodcastAnalyticsPage({ params }: { params: { id: string } }) {
  return (
    <FeatureGate feature="has_analytics">
      <AnalyticsDashboard podcastId={params.id} />
    </FeatureGate>
  );
}
```

**File**: `frontend/app/(dashboard)/podcasts/[id]/publish/page.tsx`

```tsx
import { FeatureGate } from "@/components/tier/FeatureGate";
import { PublishForm } from "@/components/podcasts/PublishForm";

export default function PublishPodcastPage({ params }: { params: { id: string } }) {
  return (
    <FeatureGate feature="can_publish_publicly">
      <PublishForm podcastId={params.id} />
    </FeatureGate>
  );
}
```

**Add to Dashboard Layout**: `frontend/app/(dashboard)/layout.tsx`

```tsx
import { UpgradeBanner } from "@/components/tier/UpgradeBanner";
import { UpgradeModal } from "@/components/tier/UpgradeModal";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen">
      {/* Existing header */}

      {/* Upgrade banner */}
      <UpgradeBanner />

      <main>{children}</main>

      {/* Upgrade modal */}
      <UpgradeModal />
    </div>
  );
}
```

---

### Step 7: Add TypeScript Types (REFACTOR)

**File**: `frontend/src/types/api/tiers.generated.ts`

Copy types from DD-F048-Frontend.md Appendix A.

---

### Step 8: Accessibility Audit (REFACTOR)

Run automated accessibility checks:

```bash
npm run test:a11y
```

Ensure:
- [ ] All buttons have accessible labels
- [ ] Color contrast meets WCAG 2.1 AA (4.5:1)
- [ ] Keyboard navigation works for all interactive elements
- [ ] Screen reader announcements for tier changes
- [ ] ARIA labels on icon buttons
- [ ] Modal dialogs trap focus

---

## Validation Checklist

Before marking this task complete, verify:

### Core Components
- [ ] `FeatureGate` component implemented
- [ ] `LockedFeature` component implemented
- [ ] `TierBadge` component implemented
- [ ] `UpgradeModal` component implemented
- [ ] `UpgradeBanner` component implemented
- [ ] `DowngradeDialog` component implemented

### Pages
- [ ] Pricing page displays all tiers
- [ ] Pricing table shows quota comparison
- [ ] FAQ section is interactive
- [ ] Unauthenticated users can view pricing

### Hooks & State
- [ ] `useTierData` hook implemented with TanStack Query
- [ ] Upgrade modal store (Zustand) implemented
- [ ] API integration works with backend

### Feature Gates
- [ ] Feature gates applied to analytics pages
- [ ] Feature gates applied to publish functionality
- [ ] Feature gates applied to YouTube integration
- [ ] Feature gates applied to RSS feeds

### UI/UX
- [ ] Upgrade banner shows at 80% quota
- [ ] Downgrade dialog shows affected podcasts preview
- [ ] Tier badge displays in navigation
- [ ] Loading states implemented
- [ ] Error states handled gracefully

### Tests
- [ ] All component tests pass (90%+ coverage)
- [ ] All E2E tests pass
- [ ] Test coverage ≥ 80% for frontend

### Accessibility
- [ ] WCAG 2.1 AA compliance
- [ ] Keyboard navigation works
- [ ] Screen reader compatible
- [ ] Focus indicators visible

### Performance
- [ ] API data cached with TanStack Query
- [ ] Components memoized where appropriate
- [ ] Lazy loading for modals

### Responsive Design
- [ ] Mobile (320px - 768px)
- [ ] Tablet (768px - 1024px)
- [ ] Desktop (1024px+)

---

## Completion Criteria

This task is complete when:

1. ✅ All component tests pass
2. ✅ All E2E tests pass
3. ✅ Test coverage ≥ 80% for frontend
4. ✅ Pricing page displays correctly
5. ✅ Feature gates block unauthorized access
6. ✅ Upgrade/downgrade flows work end-to-end
7. ✅ Accessibility audit passes (WCAG 2.1 AA)
8. ✅ Responsive design verified on all devices
9. ✅ Code review passes (next phase)

---

## Next Steps

After implementation:
1. Run frontend code review agent (F048-Frontend-Code-Review-Prompt.md)
2. If issues found, run code fix agent (F048-Frontend-Code-Fix-Prompt.md)
3. Proceed to integration testing (Phase 6)

---

**Agent**: Follow TDD strictly - RED → GREEN → REFACTOR
**Quality**: 80%+ test coverage required
**Accessibility**: WCAG 2.1 AA compliance mandatory
**Performance**: Core Web Vitals optimization
