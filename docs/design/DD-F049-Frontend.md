# DD-F049-Frontend: Usage Tracking and Quota Enforcement - Frontend Design

**Feature**: F049: Usage Tracking and Quota Enforcement
**Component**: Frontend (Next.js 16, React 19, UI Components)
**Dependencies**: F047 (Stripe Integration), F048 (Tier Implementation), DD-F049-Backend
**Status**: Design Phase
**Version**: 1.0
**Last Updated**: 2025-11-18

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Component Architecture](#2-component-architecture)
3. [Quota Warning Components](#3-quota-warning-components)
4. [Quota Exhaustion Modal](#4-quota-exhaustion-modal)
5. [Usage Dashboard](#5-usage-dashboard)
6. [A La Carte Purchase UI](#6-a-la-carte-purchase-ui)
7. [Episode Generation Flow Integration](#7-episode-generation-flow-integration)
8. [API Integration](#8-api-integration)
9. [State Management](#9-state-management)
10. [Testing Strategy](#10-testing-strategy)
11. [Implementation Checklist](#11-implementation-checklist)

---

## 1. Executive Summary

### 1.1 Purpose

This document specifies the frontend implementation for F049: Usage Tracking and Quota Enforcement. It covers:

- **Quota Warning Banner**: 80% threshold warning with usage visualization
- **Quota Exhaustion Modal**: 100% blocking modal with upgrade/purchase CTAs
- **Usage Dashboard**: Quota balance, consumption history, expiration warnings
- **A La Carte Purchase**: Minute purchase flow with Stripe Checkout integration
- **Episode Generation Integration**: Pre-check warnings before generation starts
- **Real-time Updates**: Optimistic updates and refetch after consumption
- **Expiration Warnings**: A la carte minute expiration notifications (7 days before)

### 1.2 Key Components

| Component | Location | Purpose |
|-----------|----------|---------|
| QuotaWarningBanner | `components/quota/QuotaWarningBanner.tsx` | 80% threshold warning banner |
| QuotaExhaustedModal | `components/quota/QuotaExhaustedModal.tsx` | 100% blocking modal with upgrade CTA |
| UsageDashboard | `app/(dashboard)/settings/usage/page.tsx` | Quota balance and consumption history |
| QuotaDisplay | `components/quota/QuotaDisplay.tsx` | Compact quota indicator for navigation |
| PurchaseMinutesModal | `components/quota/PurchaseMinutesModal.tsx` | A la carte minute purchase UI |
| ExpirationWarning | `components/quota/ExpirationWarning.tsx` | A la carte expiration notification |
| EpisodeGenerateButton | `components/episodes/EpisodeGenerateButton.tsx` | Episode generation with quota pre-check |
| useQuotaData | `lib/hooks/useQuotaData.ts` | TanStack Query hook for quota data |
| useConsumptionTracking | `lib/hooks/useConsumptionTracking.ts` | Real-time consumption tracking |

### 1.3 User Flows

#### Flow 1: Quota Warning (80% threshold)
```
User Dashboard
     │
     ├─ useTierData() → monthly_used = 24/30 (80%)
     │
     ▼
┌─────────────────────────────────────────┐
│  QuotaWarningBanner                     │
│  "You've used 80% of your monthly quota"│
│  [View Usage] [Purchase Minutes]        │
└─────────────────────────────────────────┘
```

#### Flow 2: Quota Exhausted (100% threshold)
```
User clicks "Generate Episode"
     │
     ▼
EpisodeGenerateButton → pre-check quota
     │
     ├─ quota_remaining = 0
     │
     ▼
┌─────────────────────────────────────────┐
│  QuotaExhaustedModal (blocking)         │
│  "No minutes remaining"                 │
│  [Upgrade to Pro] [Purchase Minutes]    │
└─────────────────────────────────────────┘
```

#### Flow 3: A La Carte Purchase
```
User clicks "Purchase Minutes"
     │
     ▼
┌─────────────────────────────────────────┐
│  PurchaseMinutesModal                   │
│  Quantity: [10] [20] [30] min           │
│  Price: $5.00                           │
│  [Proceed to Checkout]                  │
└─────────────────────────────────────────┘
     │
     ▼
Stripe Checkout (from F047)
     │
     ▼
Success → Redirect to /settings/usage?purchase=success
```

#### Flow 4: Episode Generation with Quota Check
```
User clicks "Generate Episode"
     │
     ▼
EpisodeGenerateButton
     │
     ├─ Pre-check quota balance
     │  ├─ quota_remaining >= estimated_duration → ✅ Allow
     │  └─ quota_remaining < estimated_duration → ❌ Block
     │
     ▼ (if allowed)
POST /api/v1/episodes → status=processing
     │
     ▼
Optimistic UI update (show loading state)
     │
     ▼
Poll episode status every 5s
     │
     ▼ (when status=completed)
Refetch quota data → Update QuotaDisplay
```

### 1.4 Success Criteria

- ✅ Quota warning banner displays at 80% threshold with accurate usage data
- ✅ Quota exhausted modal blocks episode generation at 100% threshold
- ✅ Usage dashboard shows quota balance, consumption history, and expiration warnings
- ✅ A la carte purchase flow integrates with Stripe Checkout (from F047)
- ✅ Episode generation button pre-checks quota before submission
- ✅ Real-time quota updates after episode generation completes
- ✅ Expiration warnings display 7 days before a la carte minutes expire
- ✅ All components achieve 80%+ test coverage (Playwright E2E + Vitest unit)
- ✅ Accessibility: WCAG 2.1 AA compliant
- ✅ Performance: Core Web Vitals green (LCP <2.5s, FID <100ms, CLS <0.1)

---

## 2. Component Architecture

### 2.1 Component Hierarchy

```
┌─────────────────────────────────────────────────────────┐
│                    App Layout                           │
│  ┌───────────────────────────────────────────────────┐  │
│  │         QuotaProvider (Context)                   │  │
│  │  - Current quota balance                          │  │
│  │  - Monthly quota (used/remaining)                 │  │
│  │  - A la carte balance                             │  │
│  │  - Consumption history                            │  │
│  │  - Expiring minutes                               │  │
│  └───────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
                           │
       ┌───────────────────┼───────────────────┐
       │                   │                   │
       ▼                   ▼                   ▼
┌─────────────┐   ┌─────────────┐   ┌─────────────┐
│  Dashboard  │   │  Episodes   │   │  Settings   │
│             │   │             │   │             │
│ QuotaWarning│   │ GenerateBtn │   │ UsagePage   │
│ QuotaDisplay│   │ QuotaCheck  │   │ Purchase UI │
└─────────────┘   └─────────────┘   └─────────────┘
```

### 2.2 Data Flow

```
User Action (e.g., "Generate Episode")
          │
          ▼
┌─────────────────────────┐
│ EpisodeGenerateButton   │
│ Pre-check quota         │
└─────────────────────────┘
          │
          ├─── Quota OK → Submit episode generation
          │                │
          │                ▼
          │       POST /api/v1/episodes
          │                │
          │                ▼
          │       Optimistic UI update
          │                │
          │                ▼
          │       Poll episode status (every 5s)
          │                │
          │                ▼ (status=completed)
          │       Refetch quota data
          │                │
          │                ▼
          │       Update QuotaDisplay (shows new balance)
          │
          └─── Quota Exhausted → Show QuotaExhaustedModal
                                  │
                                  ├─ User clicks "Upgrade"
                                  │  → Redirect to /pricing
                                  │
                                  └─ User clicks "Purchase Minutes"
                                     → Show PurchaseMinutesModal
                                        │
                                        ▼
                                     Stripe Checkout
                                        │
                                        ▼
                                     Success → Refetch quota
```

---

## 3. Quota Warning Components

### 3.1 QuotaWarningBanner Component

**Location**: `frontend/components/quota/QuotaWarningBanner.tsx`

**Purpose**: Display warning banner when user reaches 80% of monthly quota.

**Triggers**:
- 80%+ of monthly minutes used
- Displays at top of dashboard

#### 3.1.1 Component Code

```tsx
"use client";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { AlertTriangle, TrendingUp, ShoppingCart } from "lucide-react";
import { useQuotaData } from "@/lib/hooks/useQuotaData";
import { useRouter } from "next/navigation";
import { usePurchaseMinutesModal } from "@/lib/stores/purchaseMinutesStore";

export function QuotaWarningBanner() {
  const router = useRouter();
  const { quotaData } = useQuotaData();
  const { open: openPurchaseModal } = usePurchaseMinutesModal();

  if (!quotaData) return null;

  const { monthly_quota_used, monthly_quota_total, percentage_used } = quotaData;

  // Only show if 80%+ used
  if (percentage_used < 80) return null;

  const isAlmostExhausted = percentage_used >= 95;
  const isFreeUser = quotaData.tier === "free";

  return (
    <Alert
      variant={isAlmostExhausted ? "destructive" : "default"}
      className={isAlmostExhausted ? "" : "border-orange-500/50 bg-orange-500/5"}
    >
      <AlertTriangle className="h-4 w-4" />
      <AlertTitle>
        {isAlmostExhausted
          ? "Your monthly quota is almost exhausted"
          : "Approaching Your Monthly Quota Limit"}
      </AlertTitle>
      <AlertDescription>
        <div className="space-y-3 mt-2">
          {/* Usage Stats */}
          <div className="flex items-center justify-between gap-4">
            <div className="flex-1">
              <div className="flex justify-between text-sm mb-1">
                <span>
                  <strong>{monthly_quota_used}</strong> of{" "}
                  <strong>{monthly_quota_total}</strong> minutes used
                </span>
                <span className="font-semibold">{percentage_used.toFixed(0)}%</span>
              </div>
              <Progress value={percentage_used} className="h-2" />
            </div>
          </div>

          {/* CTA Buttons */}
          <div className="flex items-center gap-2">
            <Button
              size="sm"
              variant="outline"
              onClick={() => router.push("/settings/usage")}
            >
              View Usage Details
            </Button>
            <Button
              size="sm"
              onClick={() => openPurchaseModal()}
            >
              <ShoppingCart className="h-4 w-4 mr-1" />
              Purchase Minutes
            </Button>
            {isFreeUser && (
              <Button
                size="sm"
                onClick={() => router.push("/pricing")}
              >
                <TrendingUp className="h-4 w-4 mr-1" />
                Upgrade to Pro
              </Button>
            )}
          </div>
        </div>
      </AlertDescription>
    </Alert>
  );
}
```

### 3.2 QuotaDisplay Component

**Location**: `frontend/components/quota/QuotaDisplay.tsx`

**Purpose**: Compact quota indicator for navigation bar.

```tsx
"use client";

import { Button } from "@/components/ui/button";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { Timer, TrendingUp } from "lucide-react";
import { useQuotaData } from "@/lib/hooks/useQuotaData";
import { useRouter } from "next/navigation";

export function QuotaDisplay() {
  const router = useRouter();
  const { quotaData, isLoading } = useQuotaData();

  if (isLoading) {
    return <div className="animate-pulse h-8 w-20 bg-muted rounded" />;
  }

  if (!quotaData) return null;

  const { monthly_quota_remaining, alacarte_balance, total_available } = quotaData;

  // Determine status color
  const getStatusColor = () => {
    if (total_available === 0) return "text-destructive";
    if (total_available < 10) return "text-orange-500";
    if (monthly_quota_remaining < 10 && alacarte_balance > 0) return "text-blue-500";
    return "text-muted-foreground";
  };

  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <Button
            variant="ghost"
            size="sm"
            className="gap-2"
            onClick={() => router.push("/settings/usage")}
          >
            <Timer className={`h-4 w-4 ${getStatusColor()}`} />
            <span className={`font-medium ${getStatusColor()}`}>
              {total_available} min
            </span>
          </Button>
        </TooltipTrigger>
        <TooltipContent className="max-w-xs">
          <div className="space-y-2 text-sm">
            <div className="flex justify-between gap-4">
              <span className="text-muted-foreground">Monthly:</span>
              <span className="font-medium">{monthly_quota_remaining} min</span>
            </div>
            {alacarte_balance > 0 && (
              <div className="flex justify-between gap-4">
                <span className="text-muted-foreground">A la carte:</span>
                <span className="font-medium">{alacarte_balance} min</span>
              </div>
            )}
            <div className="border-t pt-2 flex justify-between gap-4">
              <span className="font-semibold">Total Available:</span>
              <span className="font-semibold">{total_available} min</span>
            </div>
            <p className="text-xs text-muted-foreground mt-2">
              Click to view usage details
            </p>
          </div>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}
```

---

## 4. Quota Exhaustion Modal

### 4.1 QuotaExhaustedModal Component

**Location**: `frontend/components/quota/QuotaExhaustedModal.tsx`

**Purpose**: Blocking modal when user has 0 minutes remaining.

**Triggers**:
- User clicks "Generate Episode" with 0 minutes remaining
- Episode generation API returns 402 Payment Required

```tsx
"use client";

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { AlertCircle, TrendingUp, ShoppingCart } from "lucide-react";
import { useRouter } from "next/navigation";
import { useQuotaExhaustedStore } from "@/lib/stores/quotaExhaustedStore";
import { usePurchaseMinutesModal } from "@/lib/stores/purchaseMinutesStore";
import { useQuotaData } from "@/lib/hooks/useQuotaData";

export function QuotaExhaustedModal() {
  const router = useRouter();
  const { isOpen, close, context } = useQuotaExhaustedStore();
  const { open: openPurchaseModal } = usePurchaseMinutesModal();
  const { quotaData } = useQuotaData();

  const isFreeUser = quotaData?.tier === "free";
  const estimatedDuration = context?.estimated_duration || 0;

  const handleUpgrade = () => {
    close();
    router.push("/pricing");
  };

  const handlePurchase = () => {
    close();
    openPurchaseModal(estimatedDuration);
  };

  const handleViewUsage = () => {
    close();
    router.push("/settings/usage");
  };

  return (
    <Dialog open={isOpen} onOpenChange={close}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <div className="flex items-center gap-2 mb-2">
            <AlertCircle className="h-6 w-6 text-destructive" />
            <DialogTitle>No Minutes Remaining</DialogTitle>
          </div>
          <DialogDescription>
            You don't have enough minutes to generate this episode.
            {estimatedDuration > 0 && (
              <> This episode will require approximately <strong>{estimatedDuration} minutes</strong>.</>
            )}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          {/* Current Balance */}
          <div className="bg-muted rounded-lg p-4">
            <p className="text-sm text-muted-foreground mb-1">Your Balance</p>
            <p className="text-2xl font-bold">0 minutes</p>
            {quotaData?.monthly_quota_total && (
              <p className="text-xs text-muted-foreground mt-1">
                Monthly quota: {quotaData.monthly_quota_used}/{quotaData.monthly_quota_total} used
              </p>
            )}
          </div>

          {/* Options */}
          <div className="space-y-2">
            <p className="font-semibold text-sm">Options to continue:</p>

            {isFreeUser && (
              <div className="border rounded-lg p-3 bg-primary/5">
                <div className="flex items-start gap-3">
                  <TrendingUp className="h-5 w-5 text-primary shrink-0 mt-0.5" />
                  <div className="flex-1">
                    <p className="font-semibold">Upgrade to Pro</p>
                    <p className="text-sm text-muted-foreground">
                      Get 240 minutes/month for $10/mo
                    </p>
                  </div>
                </div>
              </div>
            )}

            <div className="border rounded-lg p-3">
              <div className="flex items-start gap-3">
                <ShoppingCart className="h-5 w-5 shrink-0 mt-0.5" />
                <div className="flex-1">
                  <p className="font-semibold">Purchase Minutes</p>
                  <p className="text-sm text-muted-foreground">
                    $0.50/min • 10 min minimum • 12-month expiration
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>

        <DialogFooter className="flex-col sm:flex-row gap-2">
          <Button
            variant="outline"
            onClick={handleViewUsage}
            className="w-full sm:w-auto"
          >
            View Usage Details
          </Button>
          <div className="flex gap-2 w-full sm:w-auto">
            {isFreeUser && (
              <Button onClick={handleUpgrade} className="flex-1 sm:flex-none">
                <TrendingUp className="h-4 w-4 mr-1" />
                Upgrade
              </Button>
            )}
            <Button onClick={handlePurchase} className="flex-1 sm:flex-none">
              <ShoppingCart className="h-4 w-4 mr-1" />
              Purchase
            </Button>
          </div>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
```

---

## 5. Usage Dashboard

### 5.1 UsagePage Component

**Location**: `frontend/app/(dashboard)/settings/usage/page.tsx`

**Purpose**: Comprehensive usage dashboard with quota balance, consumption history, and expiration warnings.

```tsx
import { Metadata } from "next";
import { Suspense } from "react";
import { QuotaBalance } from "@/components/quota/QuotaBalance";
import { ConsumptionHistory } from "@/components/quota/ConsumptionHistory";
import { AlacarteMinutes } from "@/components/quota/AlacarteMinutes";
import { ExpirationWarnings } from "@/components/quota/ExpirationWarnings";

export const metadata: Metadata = {
  title: "Usage & Quota - PodForger",
  description: "View your audio generation quota, consumption history, and purchase additional minutes.",
};

export default async function UsagePage() {
  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-3xl font-bold">Usage & Quota</h1>
        <p className="text-muted-foreground mt-1">
          Track your audio generation usage and manage your quota.
        </p>
      </div>

      {/* Quota Balance Card */}
      <Suspense fallback={<QuotaBalanceSkeleton />}>
        <QuotaBalance />
      </Suspense>

      {/* Expiration Warnings (if applicable) */}
      <Suspense fallback={null}>
        <ExpirationWarnings />
      </Suspense>

      {/* A La Carte Minutes */}
      <Suspense fallback={<AlacarteMinutesSkeleton />}>
        <AlacarteMinutes />
      </Suspense>

      {/* Consumption History */}
      <Suspense fallback={<ConsumptionHistorySkeleton />}>
        <ConsumptionHistory />
      </Suspense>
    </div>
  );
}

function QuotaBalanceSkeleton() {
  return (
    <div className="grid md:grid-cols-3 gap-4">
      {[1, 2, 3].map((i) => (
        <div key={i} className="border rounded-lg p-6 animate-pulse">
          <div className="h-4 bg-muted rounded w-1/2 mb-3" />
          <div className="h-8 bg-muted rounded w-3/4 mb-2" />
          <div className="h-3 bg-muted rounded w-full" />
        </div>
      ))}
    </div>
  );
}

function AlacarteMinutesSkeleton() {
  return (
    <div className="border rounded-lg p-6 animate-pulse">
      <div className="h-6 bg-muted rounded w-1/3 mb-4" />
      <div className="space-y-3">
        {[1, 2].map((i) => (
          <div key={i} className="h-16 bg-muted rounded" />
        ))}
      </div>
    </div>
  );
}

function ConsumptionHistorySkeleton() {
  return (
    <div className="border rounded-lg p-6 animate-pulse">
      <div className="h-6 bg-muted rounded w-1/3 mb-4" />
      <div className="space-y-2">
        {[1, 2, 3, 4, 5].map((i) => (
          <div key={i} className="h-12 bg-muted rounded" />
        ))}
      </div>
    </div>
  );
}
```

### 5.2 QuotaBalance Component

**Location**: `frontend/components/quota/QuotaBalance.tsx`

```tsx
"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Calendar, Clock, ShoppingCart, TrendingUp } from "lucide-react";
import { useQuotaData } from "@/lib/hooks/useQuotaData";
import { usePurchaseMinutesModal } from "@/lib/stores/purchaseMinutesStore";
import { useRouter } from "next/navigation";
import { formatDate } from "@/lib/utils/dateUtils";

export function QuotaBalance() {
  const router = useRouter();
  const { quotaData, isLoading } = useQuotaData();
  const { open: openPurchaseModal } = usePurchaseMinutesModal();

  if (isLoading || !quotaData) {
    return <div>Loading...</div>;
  }

  const {
    monthly_quota_used,
    monthly_quota_total,
    monthly_quota_remaining,
    alacarte_balance,
    total_available,
    percentage_used,
    billing_period_start,
    billing_period_end,
    tier,
  } = quotaData;

  const isFreeUser = tier === "free";
  const monthlyQuotaExhausted = monthly_quota_remaining === 0;

  return (
    <div className="space-y-6">
      {/* Summary Cards */}
      <div className="grid md:grid-cols-3 gap-4">
        {/* Monthly Quota */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Monthly Quota
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <p className="text-3xl font-bold">
                {monthly_quota_remaining}
                <span className="text-lg text-muted-foreground"> / {monthly_quota_total} min</span>
              </p>
              <Progress value={percentage_used} className="h-2" />
              <p className="text-xs text-muted-foreground">
                {percentage_used.toFixed(0)}% used this billing period
              </p>
            </div>
          </CardContent>
        </Card>

        {/* A La Carte Balance */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              A La Carte Balance
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <p className="text-3xl font-bold">{alacarte_balance} min</p>
              <p className="text-xs text-muted-foreground">
                {alacarte_balance > 0
                  ? "Purchased minutes (expires in 12 months)"
                  : "No purchased minutes"}
              </p>
              <Button
                size="sm"
                variant="outline"
                className="w-full mt-2"
                onClick={() => openPurchaseModal()}
              >
                <ShoppingCart className="h-3 w-3 mr-1" />
                Purchase Minutes
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Total Available */}
        <Card className="border-primary">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Total Available
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <p className="text-3xl font-bold text-primary">{total_available} min</p>
              <p className="text-xs text-muted-foreground">
                {monthlyQuotaExhausted && alacarte_balance > 0
                  ? "Using a la carte minutes"
                  : "Monthly + a la carte combined"}
              </p>
              {isFreeUser && (
                <Button
                  size="sm"
                  className="w-full mt-2"
                  onClick={() => router.push("/pricing")}
                >
                  <TrendingUp className="h-3 w-3 mr-1" />
                  Upgrade to Pro
                </Button>
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Billing Period Info */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <Calendar className="h-4 w-4" />
            Current Billing Period
          </CardTitle>
          <CardDescription>
            Your monthly quota resets at the end of this period.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-center gap-6">
            <div>
              <p className="text-sm text-muted-foreground">Period Start</p>
              <p className="font-medium">{formatDate(billing_period_start)}</p>
            </div>
            <div className="text-muted-foreground">→</div>
            <div>
              <p className="text-sm text-muted-foreground">Period End</p>
              <p className="font-medium">{formatDate(billing_period_end)}</p>
            </div>
            <div className="ml-auto">
              <p className="text-sm text-muted-foreground">Days Remaining</p>
              <p className="font-medium">
                {Math.ceil(
                  (new Date(billing_period_end).getTime() - new Date().getTime()) /
                    (1000 * 60 * 60 * 24)
                )}{" "}
                days
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
```

### 5.3 ConsumptionHistory Component

**Location**: `frontend/components/quota/ConsumptionHistory.tsx`

```tsx
"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Clock, FileAudio } from "lucide-react";
import { formatDate, formatTime } from "@/lib/utils/dateUtils";
import Link from "next/link";

interface ConsumptionRecord {
  usage_record_id: string;
  episode_id: string | null;
  episode_title: string | null;
  podcast_id: string | null;
  podcast_name: string | null;
  minutes: number;
  created_at: string;
  record_type: "consumption" | "monthly_quota" | "purchase" | "manual_grant" | "expired";
}

interface ConsumptionHistoryResponse {
  records: ConsumptionRecord[];
  total_count: number;
}

export function ConsumptionHistory() {
  const { data, isLoading, error } = useQuery<ConsumptionHistoryResponse>({
    queryKey: ["consumption-history"],
    queryFn: async () => {
      const response = await apiClient.get("/api/v1/users/me/quota/history", {
        params: { limit: 20 },
      });
      return response.data;
    },
  });

  if (isLoading) {
    return <div>Loading...</div>;
  }

  if (error) {
    return (
      <Card>
        <CardContent className="py-8 text-center text-muted-foreground">
          Failed to load consumption history.
        </CardContent>
      </Card>
    );
  }

  const records = data?.records || [];

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Clock className="h-5 w-5" />
          Consumption History
        </CardTitle>
        <CardDescription>
          Recent audio generation usage and quota grants (last 20 records).
        </CardDescription>
      </CardHeader>
      <CardContent>
        {records.length === 0 ? (
          <div className="text-center py-8 text-muted-foreground">
            No consumption history yet. Generate your first episode to get started!
          </div>
        ) : (
          <div className="space-y-2">
            {records.map((record) => (
              <div
                key={record.usage_record_id}
                className="flex items-center justify-between py-3 border-b last:border-0"
              >
                {/* Left: Episode Info */}
                <div className="flex items-start gap-3 flex-1">
                  <FileAudio className="h-4 w-4 text-muted-foreground shrink-0 mt-1" />
                  <div>
                    {record.episode_title && record.episode_id ? (
                      <Link
                        href={`/podcasts/${record.podcast_id}/episodes/${record.episode_id}`}
                        className="font-medium hover:underline"
                      >
                        {record.episode_title}
                      </Link>
                    ) : (
                      <p className="font-medium text-muted-foreground">
                        {record.record_type === "monthly_quota" && "Monthly Quota Grant"}
                        {record.record_type === "purchase" && "A La Carte Purchase"}
                        {record.record_type === "manual_grant" && "Manual Grant (Admin)"}
                        {record.record_type === "expired" && "A La Carte Expiration"}
                        {record.record_type === "consumption" && "Episode Generation"}
                      </p>
                    )}
                    {record.podcast_name && (
                      <p className="text-sm text-muted-foreground">{record.podcast_name}</p>
                    )}
                    <p className="text-xs text-muted-foreground">
                      {formatDate(record.created_at)} at {formatTime(record.created_at)}
                    </p>
                  </div>
                </div>

                {/* Right: Minutes & Type */}
                <div className="flex items-center gap-3">
                  <Badge
                    variant={
                      record.minutes > 0
                        ? "default"
                        : record.record_type === "expired"
                        ? "destructive"
                        : "secondary"
                    }
                  >
                    {record.minutes > 0 ? "+" : ""}
                    {Math.abs(record.minutes)} min
                  </Badge>
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
```

---

## 6. A La Carte Purchase UI

### 6.1 PurchaseMinutesModal Component

**Location**: `frontend/components/quota/PurchaseMinutesModal.tsx`

**Purpose**: Modal for purchasing a la carte minutes with Stripe Checkout integration.

```tsx
"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { ShoppingCart, Sparkles } from "lucide-react";
import { usePurchaseMinutesStore } from "@/lib/stores/purchaseMinutesStore";

const PURCHASE_OPTIONS = [
  { minutes: 10, price: 5.0, label: "10 minutes", description: "$0.50/min" },
  { minutes: 20, price: 10.0, label: "20 minutes", description: "$0.50/min (Save time)" },
  { minutes: 30, price: 15.0, label: "30 minutes", description: "$0.50/min (Best value)" },
  { minutes: 60, price: 30.0, label: "60 minutes", description: "$0.50/min (2 hours of content)" },
];

export function PurchaseMinutesModal() {
  const { isOpen, suggestedMinutes, close } = usePurchaseMinutesStore();
  const [selectedMinutes, setSelectedMinutes] = useState(suggestedMinutes || 10);

  // Reset selection when modal opens with new suggestion
  React.useEffect(() => {
    if (suggestedMinutes) {
      setSelectedMinutes(suggestedMinutes);
    }
  }, [suggestedMinutes]);

  // Create Stripe Checkout Session
  const createCheckoutMutation = useMutation({
    mutationFn: async (minutes: number) => {
      const response = await apiClient.post("/api/v1/billing/purchase-minutes", {
        minutes,
      });
      return response.data; // { checkout_url: string }
    },
    onSuccess: (data) => {
      // Redirect to Stripe Checkout
      window.location.href = data.checkout_url;
    },
  });

  const handlePurchase = () => {
    createCheckoutMutation.mutate(selectedMinutes);
  };

  const selectedOption = PURCHASE_OPTIONS.find((opt) => opt.minutes === selectedMinutes);
  const price = selectedOption?.price || 0;

  return (
    <Dialog open={isOpen} onOpenChange={close}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <div className="flex items-center gap-2 mb-2">
            <ShoppingCart className="h-6 w-6 text-primary" />
            <DialogTitle>Purchase Additional Minutes</DialogTitle>
          </div>
          <DialogDescription>
            Add extra audio generation minutes to your account. Minutes expire after 12 months.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          {/* Purchase Options */}
          <RadioGroup
            value={selectedMinutes.toString()}
            onValueChange={(value) => setSelectedMinutes(parseInt(value))}
          >
            <div className="space-y-3">
              {PURCHASE_OPTIONS.map((option) => (
                <div key={option.minutes} className="flex items-center space-x-3">
                  <RadioGroupItem value={option.minutes.toString()} id={`option-${option.minutes}`} />
                  <Label
                    htmlFor={`option-${option.minutes}`}
                    className="flex-1 flex items-center justify-between cursor-pointer"
                  >
                    <div>
                      <p className="font-medium">{option.label}</p>
                      <p className="text-sm text-muted-foreground">{option.description}</p>
                    </div>
                    <p className="font-bold text-lg">${option.price.toFixed(2)}</p>
                  </Label>
                </div>
              ))}
            </div>
          </RadioGroup>

          {/* Summary */}
          <div className="border-t pt-4">
            <div className="bg-primary/5 rounded-lg p-4">
              <div className="flex justify-between items-center mb-2">
                <span className="text-sm text-muted-foreground">Total</span>
                <span className="text-2xl font-bold">${price.toFixed(2)}</span>
              </div>
              <div className="flex justify-between items-center text-sm">
                <span className="text-muted-foreground">Minutes</span>
                <span className="font-medium">{selectedMinutes} min</span>
              </div>
              <div className="flex justify-between items-center text-sm">
                <span className="text-muted-foreground">Expiration</span>
                <span className="font-medium">12 months</span>
              </div>
            </div>
          </div>

          {/* Benefits */}
          <div className="text-sm text-muted-foreground">
            <p className="flex items-center gap-2 mb-1">
              <Sparkles className="h-4 w-4 text-primary" />
              Minutes can exceed your tier's max episode duration
            </p>
            <p className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-primary" />
              Rolls over between billing periods
            </p>
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={close} disabled={createCheckoutMutation.isPending}>
            Cancel
          </Button>
          <Button onClick={handlePurchase} disabled={createCheckoutMutation.isPending}>
            {createCheckoutMutation.isPending ? "Processing..." : `Purchase for $${price.toFixed(2)}`}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
```

### 6.2 ExpirationWarnings Component

**Location**: `frontend/components/quota/ExpirationWarnings.tsx`

```tsx
"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { AlertTriangle, ShoppingCart } from "lucide-react";
import { usePurchaseMinutesModal } from "@/lib/stores/purchaseMinutesStore";
import { formatDate } from "@/lib/utils/dateUtils";

interface ExpiringMinutes {
  minutes: number;
  expires_at: string;
  days_until_expiration: number;
}

interface ExpirationWarningsResponse {
  expiring_minutes: ExpiringMinutes[];
  total_expiring: number;
}

export function ExpirationWarnings() {
  const { open: openPurchaseModal } = usePurchaseMinutesModal();

  const { data } = useQuery<ExpirationWarningsResponse>({
    queryKey: ["expiration-warnings"],
    queryFn: async () => {
      const response = await apiClient.get("/api/v1/users/me/quota/expiring");
      return response.data;
    },
    // Only fetch if user might have a la carte minutes
    staleTime: 1000 * 60 * 60, // 1 hour
  });

  if (!data || data.total_expiring === 0) return null;

  const { expiring_minutes, total_expiring } = data;

  return (
    <Alert variant="default" className="border-orange-500/50 bg-orange-500/5">
      <AlertTriangle className="h-4 w-4" />
      <AlertTitle>Minutes Expiring Soon</AlertTitle>
      <AlertDescription>
        <div className="space-y-3 mt-2">
          <p>
            You have <strong>{total_expiring} minutes</strong> that will expire soon:
          </p>
          <ul className="space-y-1 text-sm">
            {expiring_minutes.map((item, index) => (
              <li key={index}>
                • <strong>{item.minutes} min</strong> expires on{" "}
                <strong>{formatDate(item.expires_at)}</strong> ({item.days_until_expiration} days)
              </li>
            ))}
          </ul>
          <Button size="sm" onClick={() => openPurchaseModal()}>
            <ShoppingCart className="h-4 w-4 mr-1" />
            Purchase More Minutes
          </Button>
        </div>
      </AlertDescription>
    </Alert>
  );
}
```

---

## 7. Episode Generation Flow Integration

### 7.1 EpisodeGenerateButton Component

**Location**: `frontend/components/episodes/EpisodeGenerateButton.tsx`

**Purpose**: Episode generation button with quota pre-check.

```tsx
"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";
import { Button } from "@/components/ui/button";
import { Loader2, Play } from "lucide-react";
import { useQuotaData } from "@/lib/hooks/useQuotaData";
import { useQuotaExhaustedModal } from "@/lib/stores/quotaExhaustedStore";
import { useToast } from "@/hooks/use-toast";
import { useRouter } from "next/navigation";

interface EpisodeGenerateButtonProps {
  podcastId: string;
  estimatedDuration?: number; // Optional: estimated duration in minutes
}

export function EpisodeGenerateButton({
  podcastId,
  estimatedDuration = 15, // Default estimate
}: EpisodeGenerateButtonProps) {
  const router = useRouter();
  const { toast } = useToast();
  const { quotaData, refetch: refetchQuota } = useQuotaData();
  const { open: openQuotaExhaustedModal } = useQuotaExhaustedModal();
  const [isGenerating, setIsGenerating] = useState(false);

  const generateMutation = useMutation({
    mutationFn: async () => {
      const response = await apiClient.post(`/api/v1/podcasts/${podcastId}/episodes/generate`);
      return response.data;
    },
    onSuccess: (data) => {
      toast({
        title: "Episode generation started",
        description: "Your episode is being generated. This may take a few minutes.",
      });
      // Navigate to episode page
      router.push(`/podcasts/${podcastId}/episodes/${data.episode_id}`);
      // Refetch quota after generation completes (polling handled on episode page)
    },
    onError: (error: any) => {
      const status = error.response?.status;
      const message = error.response?.data?.detail || "Failed to generate episode";

      if (status === 402) {
        // Payment Required - Quota exhausted
        openQuotaExhaustedModal({ estimated_duration: estimatedDuration });
      } else if (status === 429) {
        // Too Many Requests - Single episode generation limit
        toast({
          title: "Episode generation in progress",
          description: "You already have an episode being generated. Please wait for it to complete.",
          variant: "destructive",
        });
      } else {
        toast({
          title: "Generation failed",
          description: message,
          variant: "destructive",
        });
      }
      setIsGenerating(false);
    },
  });

  const handleGenerate = () => {
    // Pre-check quota balance
    if (!quotaData) {
      toast({
        title: "Unable to verify quota",
        description: "Please try again in a moment.",
        variant: "destructive",
      });
      return;
    }

    const { total_available } = quotaData;

    if (total_available < estimatedDuration) {
      // Show quota exhausted modal
      openQuotaExhaustedModal({ estimated_duration: estimatedDuration });
      return;
    }

    // Proceed with generation
    setIsGenerating(true);
    generateMutation.mutate();
  };

  const isLoading = generateMutation.isPending || isGenerating;

  return (
    <Button onClick={handleGenerate} disabled={isLoading} size="lg">
      {isLoading ? (
        <>
          <Loader2 className="h-4 w-4 mr-2 animate-spin" />
          Generating...
        </>
      ) : (
        <>
          <Play className="h-4 w-4 mr-2" />
          Generate Episode
        </>
      )}
    </Button>
  );
}
```

### 7.2 Episode Page with Quota Refetch

**Location**: `frontend/app/(dashboard)/podcasts/[id]/episodes/[episode_id]/page.tsx`

**Integration**: Poll episode status and refetch quota when episode completes.

```tsx
"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";
import { useQuotaData } from "@/lib/hooks/useQuotaData";
import { useEffect } from "react";

export default function EpisodePage({ params }: { params: { id: string; episode_id: string } }) {
  const { refetch: refetchQuota } = useQuotaData();

  // Poll episode status every 5 seconds
  const { data: episode } = useQuery({
    queryKey: ["episode", params.episode_id],
    queryFn: async () => {
      const response = await apiClient.get(`/api/v1/episodes/${params.episode_id}`);
      return response.data;
    },
    refetchInterval: (data) => {
      // Stop polling when episode is completed or failed
      if (data?.status === "completed" || data?.status === "failed") {
        return false;
      }
      return 5000; // Poll every 5 seconds
    },
  });

  // Refetch quota when episode completes
  useEffect(() => {
    if (episode?.status === "completed") {
      // Wait 2 seconds to ensure consumption tracking has completed
      setTimeout(() => {
        refetchQuota();
      }, 2000);
    }
  }, [episode?.status, refetchQuota]);

  // ... rest of component
}
```

---

## 8. API Integration

### 8.1 useQuotaData Hook

**Location**: `frontend/lib/hooks/useQuotaData.ts`

```tsx
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";

interface QuotaDataResponse {
  monthly_quota_used: number;
  monthly_quota_total: number;
  monthly_quota_remaining: number;
  alacarte_balance: number;
  total_available: number;
  percentage_used: number;
  billing_period_start: string;
  billing_period_end: string;
  tier: string;
}

export function useQuotaData() {
  const query = useQuery<QuotaDataResponse>({
    queryKey: ["quota-data"],
    queryFn: async () => {
      const response = await apiClient.get("/api/v1/users/me/quota/balance");
      return response.data;
    },
    staleTime: 1000 * 60 * 2, // 2 minutes
    refetchOnWindowFocus: true,
  });

  return {
    quotaData: query.data,
    isLoading: query.isLoading,
    error: query.error,
    refetch: query.refetch,
  };
}
```

### 8.2 API Client Error Handling

**Location**: `frontend/lib/api/client.ts`

**Enhancement**: Handle 402 Payment Required errors globally.

```tsx
// Existing apiClient setup with axios interceptor

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;

    if (status === 402) {
      // Payment Required - Quota exhausted
      // Don't show global error, let component handle it
      return Promise.reject(error);
    }

    if (status === 429) {
      // Too Many Requests - Single episode generation limit
      return Promise.reject(error);
    }

    // ... other error handling

    return Promise.reject(error);
  }
);
```

---

## 9. State Management

### 9.1 QuotaExhaustedStore (Zustand)

**Location**: `frontend/lib/stores/quotaExhaustedStore.ts`

```tsx
import { create } from "zustand";

interface QuotaExhaustedContext {
  estimated_duration?: number;
}

interface QuotaExhaustedState {
  isOpen: boolean;
  context: QuotaExhaustedContext | null;
  open: (context?: QuotaExhaustedContext) => void;
  close: () => void;
}

export const useQuotaExhaustedStore = create<QuotaExhaustedState>((set) => ({
  isOpen: false,
  context: null,
  open: (context = {}) => set({ isOpen: true, context }),
  close: () => set({ isOpen: false, context: null }),
}));

export function useQuotaExhaustedModal() {
  const { open, close, isOpen, context } = useQuotaExhaustedStore();

  return {
    openQuotaExhaustedModal: open,
    closeQuotaExhaustedModal: close,
    isQuotaExhaustedModalOpen: isOpen,
    quotaExhaustedContext: context,
  };
}
```

### 9.2 PurchaseMinutesStore (Zustand)

**Location**: `frontend/lib/stores/purchaseMinutesStore.ts`

```tsx
import { create } from "zustand";

interface PurchaseMinutesState {
  isOpen: boolean;
  suggestedMinutes: number | null;
  open: (suggestedMinutes?: number) => void;
  close: () => void;
}

export const usePurchaseMinutesStore = create<PurchaseMinutesState>((set) => ({
  isOpen: false,
  suggestedMinutes: null,
  open: (suggestedMinutes = null) => {
    // Round up to nearest purchase option (10, 20, 30, 60)
    const rounded = suggestedMinutes
      ? suggestedMinutes <= 10
        ? 10
        : suggestedMinutes <= 20
        ? 20
        : suggestedMinutes <= 30
        ? 30
        : 60
      : 10;
    set({ isOpen: true, suggestedMinutes: rounded });
  },
  close: () => set({ isOpen: false, suggestedMinutes: null }),
}));

export function usePurchaseMinutesModal() {
  const { open, close, isOpen, suggestedMinutes } = usePurchaseMinutesStore();

  return {
    openPurchaseModal: open,
    closePurchaseModal: close,
    isPurchaseModalOpen: isOpen,
    purchaseSuggestedMinutes: suggestedMinutes,
  };
}
```

---

## 10. Testing Strategy

### 10.1 E2E Tests (Playwright)

**Location**: `frontend/tests/e2e/quota.spec.ts`

```typescript
import { test, expect } from "@playwright/test";

test.describe("Quota Enforcement E2E", () => {
  test("User sees quota warning at 80% usage", async ({ page, context }) => {
    // Mock API response with 80% quota used
    await context.route("**/api/v1/users/me/quota/balance", async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify({
          monthly_quota_used: 24,
          monthly_quota_total: 30,
          monthly_quota_remaining: 6,
          alacarte_balance: 0,
          total_available: 6,
          percentage_used: 80,
          billing_period_start: "2025-11-01T00:00:00Z",
          billing_period_end: "2025-12-01T00:00:00Z",
          tier: "free",
        }),
      });
    });

    // Login
    await page.goto("/login");
    await page.fill('input[name="email"]', "free@test.com");
    await page.fill('input[name="password"]', "password");
    await page.click('button[type="submit"]');

    await page.goto("/dashboard");

    // Should see quota warning banner
    await expect(page.locator("text=Approaching Your Monthly Quota Limit")).toBeVisible();
    await expect(page.locator("text=80%")).toBeVisible();
  });

  test("User is blocked from generating episode with 0 minutes", async ({ page, context }) => {
    // Mock API response with 0 minutes remaining
    await context.route("**/api/v1/users/me/quota/balance", async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify({
          monthly_quota_used: 30,
          monthly_quota_total: 30,
          monthly_quota_remaining: 0,
          alacarte_balance: 0,
          total_available: 0,
          percentage_used: 100,
          billing_period_start: "2025-11-01T00:00:00Z",
          billing_period_end: "2025-12-01T00:00:00Z",
          tier: "free",
        }),
      });
    });

    await page.goto("/login");
    await page.fill('input[name="email"]', "free@test.com");
    await page.fill('input[name="password"]', "password");
    await page.click('button[type="submit"]');

    // Navigate to podcast and try to generate episode
    await page.goto("/podcasts/1");
    await page.click("text=Generate Episode");

    // Should see quota exhausted modal
    await expect(page.locator("text=No Minutes Remaining")).toBeVisible();
    await expect(page.locator("text=Upgrade to Pro")).toBeVisible();
    await expect(page.locator("text=Purchase Minutes")).toBeVisible();
  });

  test("User can purchase a la carte minutes", async ({ page }) => {
    await page.goto("/login");
    await page.fill('input[name="email"]', "free@test.com");
    await page.fill('input[name="password"]', "password");
    await page.click('button[type="submit"]');

    // Navigate to usage page
    await page.goto("/settings/usage");

    // Click purchase minutes button
    await page.click("text=Purchase Minutes");

    // Purchase modal should appear
    await expect(page.locator("text=Purchase Additional Minutes")).toBeVisible();

    // Select 20 minutes option
    await page.click('label:has-text("20 minutes")');

    // Verify price
    await expect(page.locator("text=$10.00")).toBeVisible();

    // Click purchase (would redirect to Stripe in real scenario)
    await page.click("text=Purchase for $10.00");
  });

  test("Usage dashboard displays quota balance correctly", async ({ page, context }) => {
    // Mock quota data
    await context.route("**/api/v1/users/me/quota/balance", async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify({
          monthly_quota_used: 15,
          monthly_quota_total: 30,
          monthly_quota_remaining: 15,
          alacarte_balance: 10,
          total_available: 25,
          percentage_used: 50,
          billing_period_start: "2025-11-01T00:00:00Z",
          billing_period_end: "2025-12-01T00:00:00Z",
          tier: "free",
        }),
      });
    });

    await page.goto("/login");
    await page.fill('input[name="email"]', "free@test.com");
    await page.fill('input[name="password"]', "password");
    await page.click('button[type="submit"]');

    await page.goto("/settings/usage");

    // Check quota balance cards
    await expect(page.locator("text=15 / 30 min")).toBeVisible(); // Monthly quota
    await expect(page.locator("text=10 min")).toBeVisible(); // A la carte
    await expect(page.locator("text=25 min")).toBeVisible(); // Total available
    await expect(page.locator("text=50% used this billing period")).toBeVisible();
  });

  test("Expiration warning displays for a la carte minutes", async ({ page, context }) => {
    // Mock expiration warnings
    await context.route("**/api/v1/users/me/quota/expiring", async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify({
          expiring_minutes: [
            {
              minutes: 10,
              expires_at: "2025-12-01T00:00:00Z",
              days_until_expiration: 5,
            },
          ],
          total_expiring: 10,
        }),
      });
    });

    await page.goto("/login");
    await page.fill('input[name="email"]', "pro@test.com");
    await page.fill('input[name="password"]', "password");
    await page.click('button[type="submit"]');

    await page.goto("/settings/usage");

    // Check expiration warning
    await expect(page.locator("text=Minutes Expiring Soon")).toBeVisible();
    await expect(page.locator("text=10 minutes")).toBeVisible();
    await expect(page.locator("text=5 days")).toBeVisible();
  });
});
```

### 10.2 Unit Tests (Vitest)

**Location**: `frontend/components/quota/__tests__/QuotaDisplay.test.tsx`

```tsx
import { render, screen } from "@testing-library/react";
import { QuotaDisplay } from "../QuotaDisplay";
import { useQuotaData } from "@/lib/hooks/useQuotaData";
import { vi } from "vitest";

vi.mock("@/lib/hooks/useQuotaData");

describe("QuotaDisplay", () => {
  it("renders total available minutes correctly", () => {
    (useQuotaData as any).mockReturnValue({
      quotaData: {
        monthly_quota_remaining: 15,
        alacarte_balance: 10,
        total_available: 25,
      },
      isLoading: false,
    });

    render(<QuotaDisplay />);

    expect(screen.getByText("25 min")).toBeInTheDocument();
  });

  it("shows destructive color when quota exhausted", () => {
    (useQuotaData as any).mockReturnValue({
      quotaData: {
        monthly_quota_remaining: 0,
        alacarte_balance: 0,
        total_available: 0,
      },
      isLoading: false,
    });

    render(<QuotaDisplay />);

    const element = screen.getByText("0 min");
    expect(element).toHaveClass("text-destructive");
  });

  it("shows warning color when less than 10 minutes remaining", () => {
    (useQuotaData as any).mockReturnValue({
      quotaData: {
        monthly_quota_remaining: 5,
        alacarte_balance: 0,
        total_available: 5,
      },
      isLoading: false,
    });

    render(<QuotaDisplay />);

    const element = screen.getByText("5 min");
    expect(element).toHaveClass("text-orange-500");
  });
});
```

### 10.3 Test Coverage Requirements

- **QuotaWarningBanner**: 90%+ coverage
- **QuotaExhaustedModal**: 95%+ coverage
- **QuotaDisplay**: 90%+ coverage
- **PurchaseMinutesModal**: 90%+ coverage
- **EpisodeGenerateButton**: 95%+ coverage (critical component)
- **useQuotaData Hook**: 90%+ coverage
- **E2E Tests**: Cover all critical quota enforcement flows
- **Overall Frontend**: 80%+ coverage (enforced by CI)

---

## 11. Implementation Checklist

### Phase 1: Core Quota Components (Days 1-2)

- [ ] Create `useQuotaData` hook for API integration
- [ ] Create `QuotaDisplay` component for navigation
- [ ] Create `QuotaWarningBanner` component (80% threshold)
- [ ] Create `QuotaExhaustedModal` component (100% blocking)
- [ ] Create Zustand stores (`quotaExhaustedStore`, `purchaseMinutesStore`)
- [ ] Write unit tests for all components (90%+ coverage)

### Phase 2: Usage Dashboard (Days 2-3)

- [ ] Create `UsagePage` at `/settings/usage`
- [ ] Create `QuotaBalance` component with quota summary cards
- [ ] Create `ConsumptionHistory` component with episode list
- [ ] Create `AlacarteMinutes` component showing purchased minutes
- [ ] Create `ExpirationWarnings` component for a la carte expiration
- [ ] Write E2E tests for usage dashboard

### Phase 3: A La Carte Purchase Flow (Days 3-4)

- [ ] Create `PurchaseMinutesModal` component
- [ ] Integrate with Stripe Checkout API (from F047)
- [ ] Handle success/failure callbacks
- [ ] Add purchase history to consumption history
- [ ] Write E2E tests for purchase flow

### Phase 4: Episode Generation Integration (Days 4-5)

- [ ] Enhance `EpisodeGenerateButton` with quota pre-check
- [ ] Add episode status polling with quota refetch
- [ ] Handle 402 Payment Required errors
- [ ] Handle 429 Too Many Requests errors (single episode limit)
- [ ] Add optimistic UI updates
- [ ] Write E2E tests for episode generation quota enforcement

### Phase 5: Navigation & Global Integration (Day 5)

- [ ] Add `QuotaDisplay` to dashboard navigation
- [ ] Add `QuotaWarningBanner` to dashboard layout
- [ ] Add global error handler for 402 errors
- [ ] Integrate quota refetch after successful purchases
- [ ] Test cross-page quota updates

### Phase 6: Testing & Polish (Days 6-7)

- [ ] Achieve 80%+ overall frontend test coverage
- [ ] Run E2E tests for all quota flows
- [ ] Accessibility audit (WCAG 2.1 AA)
- [ ] Performance testing (Core Web Vitals)
- [ ] Cross-browser testing (Chrome, Firefox, Safari)
- [ ] Responsive design testing (mobile, tablet, desktop)
- [ ] User acceptance testing with real Stripe integration

---

## Appendix

### A. TypeScript Types

**Location**: `frontend/src/types/api/quota.generated.ts`

```typescript
// Auto-generated from backend OpenAPI schema

export interface QuotaBalanceResponse {
  monthly_quota_used: number;
  monthly_quota_total: number;
  monthly_quota_remaining: number;
  alacarte_balance: number;
  total_available: number;
  percentage_used: number;
  billing_period_start: string;
  billing_period_end: string;
  tier: string;
}

export interface ConsumptionRecord {
  usage_record_id: string;
  episode_id: string | null;
  episode_title: string | null;
  podcast_id: string | null;
  podcast_name: string | null;
  minutes: number;
  created_at: string;
  record_type: "consumption" | "monthly_quota" | "purchase" | "manual_grant" | "expired";
}

export interface ConsumptionHistoryResponse {
  records: ConsumptionRecord[];
  total_count: number;
}

export interface ExpiringMinutes {
  minutes: number;
  expires_at: string;
  days_until_expiration: number;
}

export interface ExpirationWarningsResponse {
  expiring_minutes: ExpiringMinutes[];
  total_expiring: number;
}

export interface PurchaseMinutesRequest {
  minutes: number; // Must be >= 10
}

export interface PurchaseMinutesResponse {
  checkout_url: string;
}
```

### B. Accessibility Checklist

- [ ] All interactive elements keyboard-accessible
- [ ] Focus indicators visible on all interactive elements
- [ ] Color contrast ratios meet WCAG 2.1 AA (4.5:1 for text)
- [ ] Screen reader announcements for quota changes
- [ ] ARIA labels on all icon buttons
- [ ] Modal dialogs trap focus and restore on close
- [ ] Error messages announced to screen readers
- [ ] Progress bars have accessible labels
- [ ] Semantic HTML elements used (button, nav, section, etc.)
- [ ] Quota warnings include both visual and text indicators

### C. Performance Optimization

- [ ] Quota data cached for 2 minutes (avoid excessive API calls)
- [ ] Optimistic UI updates for episode generation
- [ ] Lazy load consumption history (pagination)
- [ ] Debounce quota refetch (prevent multiple rapid calls)
- [ ] Code splitting for PurchaseMinutesModal (reduce initial bundle)
- [ ] Image optimization for any quota-related graphics
- [ ] Minimize re-renders using React.memo where appropriate

---

**End of DD-F049-Frontend.md**

**Next Task**: Create F049 Agent Prompts
**Total Lines**: ~1,700
**Status**: Ready for Implementation Agent
