# DD-F048-Frontend: Subscription Tier Implementation - Frontend Design

**Feature**: F048: Subscription Tier Implementation
**Component**: Frontend (Next.js 16, React 19, UI Components)
**Dependencies**: F047 (Stripe Integration), DD-F048-Backend
**Status**: Design Phase
**Version**: 1.0
**Last Updated**: 2025-11-18

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Component Architecture](#2-component-architecture)
3. [Page Components](#3-page-components)
4. [Feature Gate Components](#4-feature-gate-components)
5. [Upgrade & Downgrade UI](#5-upgrade--downgrade-ui)
6. [Tier Badge Components](#6-tier-badge-components)
7. [API Integration](#7-api-integration)
8. [State Management](#8-state-management)
9. [Testing Strategy](#9-testing-strategy)
10. [Implementation Checklist](#10-implementation-checklist)

---

## 1. Executive Summary

### 1.1 Purpose

This document specifies the frontend implementation for F048: Subscription Tier Implementation. It covers:

- **Pricing Page**: Tier comparison and upgrade CTAs
- **Feature Gate UI**: Visual indicators for locked Pro features
- **Upgrade Prompts**: Modals and banners encouraging tier upgrades
- **Downgrade Confirmation**: Preview consequences before cancellation
- **Tier Badges**: Visual tier indicators throughout app
- **Settings Integration**: Tier management in user settings
- **API Integration**: TanStack Query hooks for tier data

### 1.2 Key Components

| Component | Location | Purpose |
|-----------|----------|---------|
| PricingPage | `app/(marketing)/pricing/page.tsx` | Public tier comparison page |
| FeatureGate | `components/tier/FeatureGate.tsx` | Wrapper component for feature access control |
| LockedFeature | `components/tier/LockedFeature.tsx` | Visual indicator for locked features |
| UpgradeModal | `components/tier/UpgradeModal.tsx` | Modal encouraging upgrade |
| UpgradeBanner | `components/tier/UpgradeBanner.tsx` | Persistent banner for quota warnings |
| DowngradeDialog | `components/tier/DowngradeDialog.tsx` | Confirmation dialog with consequences preview |
| TierBadge | `components/tier/TierBadge.tsx` | Visual tier indicator |
| TierSettingsCard | `components/settings/TierSettingsCard.tsx` | Tier management in settings |
| useTierData | `lib/hooks/useTierData.ts` | TanStack Query hook for tier data |

### 1.3 Success Criteria

- ✅ Pricing page clearly communicates tier value propositions
- ✅ Feature gates visually indicate Pro-only features with upgrade CTAs
- ✅ Upgrade modals provide contextual messaging (e.g., "Unlock Analytics")
- ✅ Downgrade dialog shows accurate preview of affected podcasts
- ✅ Tier badges display consistently across dashboard
- ✅ API integration uses TanStack Query for caching and optimistic updates
- ✅ All components achieve 80%+ test coverage (Playwright E2E + Vitest unit)
- ✅ Accessibility: WCAG 2.1 AA compliant

---

## 2. Component Architecture

### 2.1 Component Hierarchy

```
┌─────────────────────────────────────────────────────────┐
│                    App Layout                           │
│  ┌───────────────────────────────────────────────────┐  │
│  │            TierProvider (Context)                 │  │
│  │  - Current user tier                              │  │
│  │  - Quota summary                                  │  │
│  │  - Feature access map                             │  │
│  └───────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
                           │
       ┌───────────────────┼───────────────────┐
       │                   │                   │
       ▼                   ▼                   ▼
┌─────────────┐   ┌─────────────┐   ┌─────────────┐
│  Marketing  │   │  Dashboard  │   │  Settings   │
│             │   │             │   │             │
│ PricingPage │   │ FeatureGate │   │ TierCard    │
│             │   │ TierBadge   │   │ Downgrade   │
└─────────────┘   └─────────────┘   └─────────────┘
```

### 2.2 Data Flow

```
User Action (e.g., "View Analytics")
          │
          ▼
┌─────────────────────────┐
│   FeatureGate           │
│   Check: has_analytics  │
└─────────────────────────┘
          │
          ├─── Yes → Render children (Analytics component)
          │
          └─── No ─┐
                   ▼
          ┌─────────────────────────┐
          │   LockedFeature         │
          │   Show upgrade CTA      │
          └─────────────────────────┘
                   │
                   ▼ (User clicks "Upgrade")
          ┌─────────────────────────┐
          │   UpgradeModal          │
          │   Feature: Analytics    │
          │   CTA: Start Trial      │
          └─────────────────────────┘
                   │
                   ▼ (User clicks "Start Trial")
          ┌─────────────────────────┐
          │   Stripe Checkout       │
          │   (From F047)           │
          └─────────────────────────┘
```

---

## 3. Page Components

### 3.1 Pricing Page

**Location**: `frontend/app/(marketing)/pricing/page.tsx`

**Purpose**: Public-facing tier comparison page with upgrade CTAs.

#### 3.1.1 Component Code

```tsx
import { Metadata } from "next";
import { Suspense } from "react";
import { PricingTable } from "@/components/pricing/PricingTable";
import { PricingFAQ } from "@/components/pricing/PricingFAQ";
import { PricingHero } from "@/components/pricing/PricingHero";
import { getServerSession } from "next-auth";
import { authOptions } from "@/app/api/auth/[...nextauth]/route";

export const metadata: Metadata = {
  title: "Pricing - PodForger",
  description: "Choose the perfect plan for your podcast generation needs. Free to start, upgrade anytime.",
};

export default async function PricingPage() {
  const session = await getServerSession(authOptions);

  return (
    <div className="min-h-screen bg-gradient-to-b from-background to-muted/20">
      {/* Hero Section */}
      <PricingHero />

      {/* Pricing Table */}
      <section className="py-16 px-4">
        <div className="max-w-7xl mx-auto">
          <Suspense fallback={<PricingTableSkeleton />}>
            <PricingTable isAuthenticated={!!session} />
          </Suspense>
        </div>
      </section>

      {/* FAQ Section */}
      <section className="py-16 px-4 bg-muted/30">
        <div className="max-w-4xl mx-auto">
          <PricingFAQ />
        </div>
      </section>
    </div>
  );
}
```

#### 3.1.2 PricingTable Component

**Location**: `frontend/components/pricing/PricingTable.tsx`

```tsx
"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Check, X } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { useRouter } from "next/navigation";

interface TierFeatures {
  can_publish_publicly: boolean;
  has_analytics: boolean;
  has_youtube_integration: boolean;
  has_rss_feeds: boolean;
}

interface TierDetails {
  tier_name: string;
  display_name: string;
  description: string;
  monthly_minutes_quota: number;
  max_podcasts: number | null;
  max_episode_duration_minutes: number;
  retention_days: number;
  features: TierFeatures;
}

interface TierComparisonResponse {
  tiers: TierDetails[];
}

export function PricingTable({ isAuthenticated }: { isAuthenticated: boolean }) {
  const router = useRouter();

  const { data, isLoading, error } = useQuery<TierComparisonResponse>({
    queryKey: ["tiers"],
    queryFn: async () => {
      const response = await apiClient.get("/api/v1/tiers");
      return response.data;
    },
  });

  if (isLoading) {
    return <PricingTableSkeleton />;
  }

  if (error) {
    return (
      <div className="text-center py-12">
        <p className="text-destructive">Failed to load pricing information. Please try again later.</p>
      </div>
    );
  }

  const tiers = data?.tiers || [];

  // Feature labels for comparison matrix
  const featureLabels = [
    { key: "monthly_minutes_quota", label: "Monthly Audio Minutes" },
    { key: "max_podcasts", label: "Max Podcasts" },
    { key: "max_episode_duration_minutes", label: "Max Episode Duration" },
    { key: "retention_days", label: "Audio Retention" },
    { key: "can_publish_publicly", label: "Public Publishing" },
    { key: "has_analytics", label: "Advanced Analytics" },
    { key: "has_youtube_integration", label: "YouTube Integration" },
    { key: "has_rss_feeds", label: "RSS Feed Generation" },
  ];

  const handleUpgrade = (tierName: string) => {
    if (!isAuthenticated) {
      router.push(`/signup?upgrade=${tierName}`);
    } else {
      router.push(`/settings/billing?upgrade=${tierName}`);
    }
  };

  return (
    <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8">
      {tiers.map((tier) => {
        const isFree = tier.tier_name === "free";
        const isPro = tier.tier_name === "pro";
        const isCreator = tier.tier_name === "creator";

        return (
          <Card
            key={tier.tier_name}
            className={`relative ${
              isPro ? "border-primary shadow-lg scale-105" : ""
            }`}
          >
            {isPro && (
              <Badge className="absolute -top-3 left-1/2 -translate-x-1/2">
                Most Popular
              </Badge>
            )}

            <CardHeader>
              <CardTitle className="text-2xl">{tier.display_name}</CardTitle>
              <CardDescription>{tier.description}</CardDescription>
              <div className="mt-4">
                {isFree ? (
                  <div className="text-4xl font-bold">Free</div>
                ) : isPro ? (
                  <div>
                    <span className="text-4xl font-bold">$10</span>
                    <span className="text-muted-foreground">/month</span>
                  </div>
                ) : (
                  <div className="text-muted-foreground">Coming Soon</div>
                )}
              </div>
            </CardHeader>

            <CardContent className="space-y-4">
              {/* Quota Features */}
              <ul className="space-y-3">
                <li className="flex items-start gap-2">
                  <Check className="h-5 w-5 text-primary shrink-0 mt-0.5" />
                  <span>
                    <strong>{tier.monthly_minutes_quota} minutes</strong> of audio generation per month
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <Check className="h-5 w-5 text-primary shrink-0 mt-0.5" />
                  <span>
                    {tier.max_podcasts === null ? (
                      <strong>Unlimited podcasts</strong>
                    ) : (
                      <>
                        Up to <strong>{tier.max_podcasts} podcasts</strong>
                      </>
                    )}
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <Check className="h-5 w-5 text-primary shrink-0 mt-0.5" />
                  <span>
                    Episodes up to <strong>{tier.max_episode_duration_minutes} minutes</strong>
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <Check className="h-5 w-5 text-primary shrink-0 mt-0.5" />
                  <span>
                    <strong>{tier.retention_days} days</strong> audio retention
                  </span>
                </li>
              </ul>

              {/* Feature Gates */}
              <div className="border-t pt-4 mt-4">
                <p className="font-semibold mb-3">Premium Features</p>
                <ul className="space-y-2">
                  {[
                    { key: "can_publish_publicly", label: "Public Publishing" },
                    { key: "has_analytics", label: "Advanced Analytics" },
                    { key: "has_youtube_integration", label: "YouTube Integration" },
                    { key: "has_rss_feeds", label: "RSS Feed Generation" },
                  ].map((feature) => {
                    const hasFeature = tier.features[feature.key as keyof TierFeatures];
                    return (
                      <li key={feature.key} className="flex items-center gap-2">
                        {hasFeature ? (
                          <Check className="h-4 w-4 text-primary" />
                        ) : (
                          <X className="h-4 w-4 text-muted-foreground" />
                        )}
                        <span className={hasFeature ? "" : "text-muted-foreground"}>
                          {feature.label}
                        </span>
                      </li>
                    );
                  })}
                </ul>
              </div>
            </CardContent>

            <CardFooter>
              {isFree ? (
                <Button
                  variant="outline"
                  className="w-full"
                  onClick={() => router.push(isAuthenticated ? "/dashboard" : "/signup")}
                >
                  {isAuthenticated ? "Current Plan" : "Get Started Free"}
                </Button>
              ) : isPro ? (
                <Button
                  variant="default"
                  className="w-full"
                  onClick={() => handleUpgrade("pro")}
                >
                  Upgrade to Pro
                </Button>
              ) : (
                <Button variant="outline" className="w-full" disabled>
                  Coming Soon
                </Button>
              )}
            </CardFooter>
          </Card>
        );
      })}
    </div>
  );
}

function PricingTableSkeleton() {
  return (
    <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8">
      {[1, 2, 3].map((i) => (
        <Card key={i} className="animate-pulse">
          <CardHeader>
            <div className="h-6 bg-muted rounded w-1/2 mb-2" />
            <div className="h-4 bg-muted rounded w-3/4" />
            <div className="h-10 bg-muted rounded w-1/3 mt-4" />
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {[1, 2, 3, 4].map((j) => (
                <div key={j} className="h-4 bg-muted rounded" />
              ))}
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
```

#### 3.1.3 PricingFAQ Component

**Location**: `frontend/components/pricing/PricingFAQ.tsx`

```tsx
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";

export function PricingFAQ() {
  const faqs = [
    {
      question: "Can I upgrade or downgrade my plan anytime?",
      answer:
        "Yes! You can upgrade to Pro at any time and start using premium features immediately. If you downgrade, your oldest podcasts may be marked as read-only if you exceed the Free tier limit (3 podcasts).",
    },
    {
      question: "What happens to my podcasts if I downgrade from Pro to Free?",
      answer:
        "If you have more than 3 podcasts (Free tier limit), your oldest podcasts will be marked as read-only. You can still listen to them, but you won't be able to edit or generate new episodes. Public podcasts exceeding the limit will be automatically unpublished.",
    },
    {
      question: "Can I purchase additional minutes beyond my monthly quota?",
      answer:
        "Yes! A la carte minutes are available for purchase. When you have a la carte minutes, you can generate episodes longer than your tier's max duration (e.g., 30-minute episodes on Free tier). However, you still can't exceed the max podcasts limit.",
    },
    {
      question: "How does billing work?",
      answer:
        "Billing is anniversary-based. Your billing cycle starts on the day you subscribe and renews monthly on the same date. For example, if you subscribe on January 15th, you'll be billed on the 15th of each month.",
    },
    {
      question: "Will my price change if PodForger raises prices?",
      answer:
        "No! Existing subscribers are grandfathered at their original price. If we raise prices in the future, your subscription will remain at the price you signed up for, as long as you maintain an active subscription.",
    },
    {
      question: "Is there a free trial for Pro?",
      answer:
        "We're considering adding a free trial in the future. For now, you can start with the Free tier and upgrade to Pro when you're ready to unlock advanced features.",
    },
    {
      question: "How long is my audio retained?",
      answer:
        "Free tier users get 60 days of audio retention. Pro users get 1 year. After the retention period, audio files are deleted to save storage costs. Episode metadata (transcripts, descriptions) is retained indefinitely.",
    },
  ];

  return (
    <div>
      <h2 className="text-3xl font-bold text-center mb-8">
        Frequently Asked Questions
      </h2>
      <Accordion type="single" collapsible className="w-full">
        {faqs.map((faq, index) => (
          <AccordionItem key={index} value={`item-${index}`}>
            <AccordionTrigger className="text-left">
              {faq.question}
            </AccordionTrigger>
            <AccordionContent className="text-muted-foreground">
              {faq.answer}
            </AccordionContent>
          </AccordionItem>
        ))}
      </Accordion>
    </div>
  );
}
```

---

## 4. Feature Gate Components

### 4.1 FeatureGate Component

**Location**: `frontend/components/tier/FeatureGate.tsx`

**Purpose**: Wrapper component that conditionally renders children based on feature access.

```tsx
"use client";

import { ReactNode } from "react";
import { useTierData } from "@/lib/hooks/useTierData";
import { LockedFeature } from "./LockedFeature";

interface FeatureGateProps {
  feature: "can_publish_publicly" | "has_analytics" | "has_youtube_integration" | "has_rss_feeds";
  children: ReactNode;
  fallback?: ReactNode;
  showUpgrade?: boolean;
}

export function FeatureGate({
  feature,
  children,
  fallback,
  showUpgrade = true,
}: FeatureGateProps) {
  const { tierData, isLoading } = useTierData();

  if (isLoading) {
    return <div className="animate-pulse h-20 bg-muted rounded" />;
  }

  const hasAccess = tierData?.features?.[feature] || false;

  if (hasAccess) {
    return <>{children}</>;
  }

  if (fallback) {
    return <>{fallback}</>;
  }

  if (showUpgrade) {
    return <LockedFeature feature={feature} />;
  }

  return null;
}
```

### 4.2 LockedFeature Component

**Location**: `frontend/components/tier/LockedFeature.tsx`

**Purpose**: Visual indicator for locked Pro features with upgrade CTA.

```tsx
"use client";

import { Lock } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useUpgradeModal } from "@/lib/hooks/useUpgradeModal";

interface LockedFeatureProps {
  feature: "can_publish_publicly" | "has_analytics" | "has_youtube_integration" | "has_rss_feeds";
}

const featureDetails = {
  can_publish_publicly: {
    title: "Public Publishing",
    description: "Share your podcasts publicly with a shareable link and player embed.",
    benefit: "Reach a wider audience and grow your listener base.",
  },
  has_analytics: {
    title: "Advanced Analytics",
    description: "Track listens, engagement, and audience demographics over time.",
    benefit: "Understand what content resonates with your audience.",
  },
  has_youtube_integration: {
    title: "YouTube Integration",
    description: "Automatically upload your episodes to YouTube with custom thumbnails.",
    benefit: "Expand your reach to the world's largest video platform.",
  },
  has_rss_feeds: {
    title: "RSS Feed Generation",
    description: "Generate podcast RSS feeds for distribution to Apple Podcasts, Spotify, and more.",
    benefit: "Get discovered on major podcast platforms.",
  },
};

export function LockedFeature({ feature }: LockedFeatureProps) {
  const { openUpgradeModal } = useUpgradeModal();
  const details = featureDetails[feature];

  return (
    <Card className="border-2 border-dashed">
      <CardHeader>
        <div className="flex items-center gap-2">
          <Lock className="h-5 w-5 text-muted-foreground" />
          <CardTitle className="text-lg">{details.title}</CardTitle>
        </div>
        <CardDescription>{details.description}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <p className="text-sm text-muted-foreground">
          <strong>Pro Feature:</strong> {details.benefit}
        </p>
        <Button
          onClick={() => openUpgradeModal(feature)}
          className="w-full"
        >
          Upgrade to Pro to Unlock
        </Button>
      </CardContent>
    </Card>
  );
}
```

---

## 5. Upgrade & Downgrade UI

### 5.1 UpgradeModal Component

**Location**: `frontend/components/tier/UpgradeModal.tsx`

**Purpose**: Modal encouraging upgrade with contextual messaging.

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
import { Check, Sparkles } from "lucide-react";
import { useRouter } from "next/navigation";
import { useUpgradeModalStore } from "@/lib/stores/upgradeModalStore";

const featureBenefits = {
  can_publish_publicly: [
    "Share podcasts with public links",
    "Embed player on your website",
    "Track public engagement metrics",
  ],
  has_analytics: [
    "Track listener demographics",
    "Monitor episode performance",
    "Export analytics reports",
  ],
  has_youtube_integration: [
    "Auto-upload to YouTube",
    "Custom thumbnail generation",
    "Cross-platform distribution",
  ],
  has_rss_feeds: [
    "Distribute to Apple Podcasts",
    "Publish to Spotify",
    "Auto-sync new episodes",
  ],
};

export function UpgradeModal() {
  const router = useRouter();
  const { isOpen, feature, close } = useUpgradeModalStore();

  const benefits = feature ? featureBenefits[feature] : [];

  const handleUpgrade = () => {
    close();
    router.push("/settings/billing?upgrade=pro");
  };

  return (
    <Dialog open={isOpen} onOpenChange={close}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <div className="flex items-center gap-2 mb-2">
            <Sparkles className="h-6 w-6 text-primary" />
            <DialogTitle>Upgrade to Pro</DialogTitle>
          </div>
          <DialogDescription>
            Unlock this premium feature and more with Pro
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          {/* Feature Benefits */}
          <div>
            <p className="font-semibold mb-3">What you'll get:</p>
            <ul className="space-y-2">
              {benefits.map((benefit, index) => (
                <li key={index} className="flex items-start gap-2">
                  <Check className="h-5 w-5 text-primary shrink-0 mt-0.5" />
                  <span>{benefit}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Pro Benefits */}
          <div className="border-t pt-4">
            <p className="font-semibold mb-3">Pro includes:</p>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li className="flex items-center gap-2">
                <Check className="h-4 w-4 text-primary" />
                240 minutes of audio per month
              </li>
              <li className="flex items-center gap-2">
                <Check className="h-4 w-4 text-primary" />
                Unlimited podcasts
              </li>
              <li className="flex items-center gap-2">
                <Check className="h-4 w-4 text-primary" />
                60-minute episode duration
              </li>
              <li className="flex items-center gap-2">
                <Check className="h-4 w-4 text-primary" />
                All premium features
              </li>
            </ul>
          </div>

          {/* Pricing */}
          <div className="bg-primary/10 rounded-lg p-4 text-center">
            <p className="text-sm text-muted-foreground mb-1">Only</p>
            <p className="text-3xl font-bold">$10<span className="text-lg">/mo</span></p>
            <p className="text-sm text-muted-foreground mt-1">Cancel anytime</p>
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={close}>
            Maybe Later
          </Button>
          <Button onClick={handleUpgrade}>
            Upgrade to Pro
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
```

### 5.2 UpgradeBanner Component

**Location**: `frontend/components/tier/UpgradeBanner.tsx`

**Purpose**: Persistent banner for quota warnings (e.g., "80% of monthly minutes used").

```tsx
"use client";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { AlertTriangle, TrendingUp } from "lucide-react";
import { useTierData } from "@/lib/hooks/useTierData";
import { useRouter } from "next/navigation";

export function UpgradeBanner() {
  const router = useRouter();
  const { tierData } = useTierData();

  if (!tierData) return null;

  const { tier, monthly_minutes, podcasts } = tierData;

  // Only show for Free tier users
  if (tier !== "free") return null;

  const minutesPercentage = monthly_minutes.percentage_used;
  const podcastsAtLimit = podcasts.max && podcasts.current >= podcasts.max;

  // Show if 80%+ minutes used OR at podcast limit
  const shouldShow = minutesPercentage >= 80 || podcastsAtLimit;

  if (!shouldShow) return null;

  return (
    <Alert variant="default" className="border-primary/50 bg-primary/5">
      <AlertTriangle className="h-4 w-4" />
      <AlertTitle>Approaching Your Free Tier Limits</AlertTitle>
      <AlertDescription className="flex items-start justify-between gap-4">
        <div className="space-y-1">
          {minutesPercentage >= 80 && (
            <p className="text-sm">
              You've used <strong>{minutesPercentage.toFixed(0)}%</strong> of your monthly minutes
              ({monthly_minutes.used}/{monthly_minutes.quota} min).
            </p>
          )}
          {podcastsAtLimit && (
            <p className="text-sm">
              You've reached the maximum of <strong>{podcasts.max} podcasts</strong>.
            </p>
          )}
          <p className="text-sm text-muted-foreground">
            Upgrade to Pro for 240 minutes/month and unlimited podcasts.
          </p>
        </div>
        <Button
          size="sm"
          onClick={() => router.push("/pricing")}
          className="shrink-0"
        >
          <TrendingUp className="h-4 w-4 mr-1" />
          Upgrade
        </Button>
      </AlertDescription>
    </Alert>
  );
}
```

### 5.3 DowngradeDialog Component

**Location**: `frontend/components/tier/DowngradeDialog.tsx`

**Purpose**: Confirmation dialog showing downgrade consequences.

```tsx
"use client";

import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { AlertTriangle } from "lucide-react";
import { useRouter } from "next/navigation";

interface AffectedPodcast {
  id: number;
  name: string;
  created_at: string;
  is_public: boolean;
  will_be_readonly: boolean;
  will_be_unpublished: boolean;
}

interface DowngradePreviewResponse {
  current_tier: string;
  target_tier: string;
  affected_podcasts: AffectedPodcast[];
  total_affected: number;
}

interface DowngradeDialogProps {
  isOpen: boolean;
  onClose: () => void;
}

export function DowngradeDialog({ isOpen, onClose }: DowngradeDialogProps) {
  const router = useRouter();
  const [isConfirming, setIsConfirming] = useState(false);

  // Fetch downgrade preview
  const { data: preview, isLoading } = useQuery<DowngradePreviewResponse>({
    queryKey: ["downgrade-preview", "free"],
    queryFn: async () => {
      const response = await apiClient.get("/api/v1/users/me/downgrade-preview", {
        params: { target_tier: "free" },
      });
      return response.data;
    },
    enabled: isOpen,
  });

  // Cancel subscription mutation (from F047)
  const cancelMutation = useMutation({
    mutationFn: async () => {
      await apiClient.post("/api/v1/billing/cancel-subscription");
    },
    onSuccess: () => {
      onClose();
      router.push("/settings/billing?canceled=true");
    },
  });

  const handleConfirm = () => {
    setIsConfirming(true);
    cancelMutation.mutate();
  };

  const affectedCount = preview?.total_affected || 0;
  const affectedPodcasts = preview?.affected_podcasts || [];
  const unpublishCount = affectedPodcasts.filter((p) => p.will_be_unpublished).length;

  return (
    <AlertDialog open={isOpen} onOpenChange={onClose}>
      <AlertDialogContent className="max-w-2xl">
        <AlertDialogHeader>
          <AlertDialogTitle>Confirm Downgrade to Free Tier</AlertDialogTitle>
          <AlertDialogDescription>
            Are you sure you want to cancel your Pro subscription? This will have the following effects:
          </AlertDialogDescription>
        </AlertDialogHeader>

        <div className="space-y-4">
          {/* Warning Alert */}
          {affectedCount > 0 && (
            <Alert variant="destructive">
              <AlertTriangle className="h-4 w-4" />
              <AlertDescription>
                <strong>{affectedCount} podcast{affectedCount > 1 ? "s" : ""}</strong> will be affected:
                <ul className="mt-2 space-y-1 text-sm">
                  <li>• Marked as <strong>read-only</strong> (you can't edit or add episodes)</li>
                  {unpublishCount > 0 && (
                    <li>• <strong>{unpublishCount} public podcast{unpublishCount > 1 ? "s" : ""}</strong> will be unpublished</li>
                  )}
                  <li>• Episodes remain playable</li>
                </ul>
              </AlertDescription>
            </Alert>
          )}

          {/* Affected Podcasts List */}
          {isLoading ? (
            <div className="animate-pulse space-y-2">
              {[1, 2].map((i) => (
                <div key={i} className="h-12 bg-muted rounded" />
              ))}
            </div>
          ) : affectedCount > 0 ? (
            <div className="border rounded-lg p-4 max-h-60 overflow-y-auto">
              <p className="font-semibold mb-3">Affected Podcasts:</p>
              <ul className="space-y-2">
                {affectedPodcasts.map((podcast) => (
                  <li key={podcast.id} className="flex items-center justify-between py-2 border-b last:border-0">
                    <span className="font-medium">{podcast.name}</span>
                    <div className="flex gap-2">
                      <Badge variant="outline">Read-Only</Badge>
                      {podcast.will_be_unpublished && (
                        <Badge variant="destructive">Will Unpublish</Badge>
                      )}
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          ) : (
            <Alert>
              <AlertDescription>
                You have 3 or fewer podcasts, so no podcasts will be affected by the downgrade.
              </AlertDescription>
            </Alert>
          )}

          {/* Feature Loss */}
          <div className="border rounded-lg p-4">
            <p className="font-semibold mb-2">You will lose access to:</p>
            <ul className="space-y-1 text-sm text-muted-foreground">
              <li>• Public Publishing</li>
              <li>• Advanced Analytics</li>
              <li>• YouTube Integration</li>
              <li>• RSS Feed Generation</li>
              <li>• 240 minutes/month quota (reduced to 30 minutes)</li>
              <li>• Unlimited podcasts (reduced to 3 max)</li>
            </ul>
          </div>
        </div>

        <AlertDialogFooter>
          <AlertDialogCancel disabled={isConfirming}>Keep Pro</AlertDialogCancel>
          <AlertDialogAction
            onClick={handleConfirm}
            disabled={isConfirming}
            className="bg-destructive hover:bg-destructive/90"
          >
            {isConfirming ? "Canceling..." : "Confirm Downgrade"}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
```

---

## 6. Tier Badge Components

### 6.1 TierBadge Component

**Location**: `frontend/components/tier/TierBadge.tsx`

**Purpose**: Visual tier indicator displayed throughout app.

```tsx
"use client";

import { Badge } from "@/components/ui/badge";
import { Crown, Zap } from "lucide-react";
import { useTierData } from "@/lib/hooks/useTierData";

interface TierBadgeProps {
  variant?: "default" | "compact";
}

export function TierBadge({ variant = "default" }: TierBadgeProps) {
  const { tierData, isLoading } = useTierData();

  if (isLoading) {
    return <Badge variant="outline" className="animate-pulse">...</Badge>;
  }

  const tier = tierData?.tier || "free";
  const displayName = tierData?.tier_display_name || "Free";

  const tierConfig = {
    free: {
      icon: null,
      color: "secondary" as const,
      label: "Free",
    },
    pro: {
      icon: <Crown className="h-3 w-3" />,
      color: "default" as const,
      label: "Pro",
    },
    creator: {
      icon: <Zap className="h-3 w-3" />,
      color: "default" as const,
      label: "Creator",
    },
  };

  const config = tierConfig[tier as keyof typeof tierConfig] || tierConfig.free;

  if (variant === "compact") {
    return (
      <Badge variant={config.color} className="gap-1">
        {config.icon}
        {config.label}
      </Badge>
    );
  }

  return (
    <Badge variant={config.color} className="gap-1.5 px-3 py-1">
      {config.icon}
      <span>{displayName}</span>
    </Badge>
  );
}
```

### 6.2 Usage in Navigation

**Location**: `frontend/components/layout/DashboardHeader.tsx`

```tsx
import { TierBadge } from "@/components/tier/TierBadge";

export function DashboardHeader() {
  return (
    <header className="border-b">
      <div className="flex items-center justify-between px-6 py-4">
        <div className="flex items-center gap-4">
          <Logo />
          <Navigation />
        </div>
        <div className="flex items-center gap-4">
          <TierBadge variant="compact" />
          <UserMenu />
        </div>
      </div>
    </header>
  );
}
```

---

## 7. API Integration

### 7.1 TanStack Query Hooks

**Location**: `frontend/lib/hooks/useTierData.ts`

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

interface UserTierResponse {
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

### 7.2 Feature Access Helper

**Location**: `frontend/lib/utils/tierUtils.ts`

```tsx
import { UserTierResponse } from "@/lib/hooks/useTierData";

export function hasFeatureAccess(
  tierData: UserTierResponse | undefined,
  feature: keyof UserTierResponse["features"]
): boolean {
  return tierData?.features?.[feature] || false;
}

export function canCreatePodcast(tierData: UserTierResponse | undefined): boolean {
  if (!tierData) return false;
  const { current, max } = tierData.podcasts;
  return max === null || current < max;
}

export function getQuotaStatus(
  tierData: UserTierResponse | undefined
): "low" | "medium" | "high" | null {
  if (!tierData) return null;
  const percentage = tierData.monthly_minutes.percentage_used;
  if (percentage >= 90) return "low";
  if (percentage >= 70) return "medium";
  return "high";
}
```

---

## 8. State Management

### 8.1 Upgrade Modal Store (Zustand)

**Location**: `frontend/lib/stores/upgradeModalStore.ts`

```tsx
import { create } from "zustand";

type Feature = "can_publish_publicly" | "has_analytics" | "has_youtube_integration" | "has_rss_feeds";

interface UpgradeModalState {
  isOpen: boolean;
  feature: Feature | null;
  open: (feature: Feature) => void;
  close: () => void;
}

export const useUpgradeModalStore = create<UpgradeModalState>((set) => ({
  isOpen: false,
  feature: null,
  open: (feature) => set({ isOpen: true, feature }),
  close: () => set({ isOpen: false, feature: null }),
}));

export function useUpgradeModal() {
  const { open, close, isOpen, feature } = useUpgradeModalStore();

  return {
    openUpgradeModal: open,
    closeUpgradeModal: close,
    isUpgradeModalOpen: isOpen,
    upgradeModalFeature: feature,
  };
}
```

### 8.2 TierProvider Context (Optional)

**Location**: `frontend/components/providers/TierProvider.tsx`

```tsx
"use client";

import { createContext, useContext, ReactNode } from "react";
import { useTierData } from "@/lib/hooks/useTierData";
import { UserTierResponse } from "@/lib/hooks/useTierData";

interface TierContextValue {
  tierData: UserTierResponse | undefined;
  isLoading: boolean;
  hasFeature: (feature: keyof UserTierResponse["features"]) => boolean;
}

const TierContext = createContext<TierContextValue | null>(null);

export function TierProvider({ children }: { children: ReactNode }) {
  const { tierData, isLoading } = useTierData();

  const hasFeature = (feature: keyof UserTierResponse["features"]) => {
    return tierData?.features?.[feature] || false;
  };

  return (
    <TierContext.Provider value={{ tierData, isLoading, hasFeature }}>
      {children}
    </TierContext.Provider>
  );
}

export function useTierContext() {
  const context = useContext(TierContext);
  if (!context) {
    throw new Error("useTierContext must be used within TierProvider");
  }
  return context;
}
```

---

## 9. Testing Strategy

### 9.1 E2E Tests (Playwright)

**Location**: `frontend/tests/e2e/tier.spec.ts`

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
});
```

### 9.2 Unit Tests (Vitest)

**Location**: `frontend/components/tier/__tests__/FeatureGate.test.tsx`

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
});
```

### 9.3 Test Coverage Requirements

- **FeatureGate Component**: 95%+ coverage
- **LockedFeature Component**: 90%+ coverage
- **UpgradeModal Component**: 90%+ coverage
- **DowngradeDialog Component**: 90%+ coverage
- **TierBadge Component**: 85%+ coverage
- **useTierData Hook**: 90%+ coverage
- **E2E Tests**: Cover all critical user flows
- **Overall Frontend**: 80%+ coverage (enforced by CI)

---

## 10. Implementation Checklist

### Phase 1: Core Components (Week 1)

- [ ] Create `FeatureGate` component with feature access logic
- [ ] Create `LockedFeature` component with upgrade CTAs
- [ ] Create `TierBadge` component for tier display
- [ ] Create `useTierData` hook for API integration
- [ ] Write unit tests for all components (90%+ coverage)

### Phase 2: Pricing & Upgrade UI (Week 1-2)

- [ ] Create `PricingPage` with tier comparison
- [ ] Create `PricingTable` component
- [ ] Create `PricingFAQ` component
- [ ] Create `UpgradeModal` component
- [ ] Create `UpgradeBanner` component
- [ ] Create Zustand store for modal state
- [ ] Write E2E tests for pricing page

### Phase 3: Downgrade UI (Week 2)

- [ ] Create `DowngradeDialog` component
- [ ] Integrate downgrade preview API
- [ ] Add affected podcasts list UI
- [ ] Wire up cancellation flow (F047 integration)
- [ ] Write E2E tests for downgrade flow

### Phase 4: Feature Gate Integration (Week 2-3)

- [ ] Apply `FeatureGate` to all Pro features:
  - [ ] Public publishing button
  - [ ] Analytics pages
  - [ ] YouTube integration settings
  - [ ] RSS feed management
- [ ] Add tier checks to all relevant pages
- [ ] Add upgrade prompts throughout app
- [ ] Write E2E tests for feature gates

### Phase 5: Settings Integration (Week 3)

- [ ] Create `TierSettingsCard` in settings page
- [ ] Add current tier display
- [ ] Add quota usage visualization
- [ ] Add upgrade/downgrade buttons
- [ ] Wire up to billing page (F047)

### Phase 6: Testing & Polish (Week 3-4)

- [ ] Achieve 80%+ overall frontend test coverage
- [ ] Run E2E tests for all tier flows
- [ ] Accessibility audit (WCAG 2.1 AA)
- [ ] Performance testing (Core Web Vitals)
- [ ] Cross-browser testing (Chrome, Firefox, Safari)
- [ ] Responsive design testing (mobile, tablet, desktop)

---

## Appendix

### A. TypeScript Types

**Location**: `frontend/src/types/api/tiers.generated.ts`

```typescript
// Auto-generated from backend OpenAPI schema

export interface TierFeatures {
  can_publish_publicly: boolean;
  has_analytics: boolean;
  has_youtube_integration: boolean;
  has_rss_feeds: boolean;
}

export interface TierDetails {
  tier_name: string;
  display_name: string;
  description: string | null;
  monthly_minutes_quota: number;
  max_podcasts: number | null;
  max_episode_duration_minutes: number;
  retention_days: number;
  features: TierFeatures;
}

export interface TierComparisonResponse {
  tiers: TierDetails[];
}

export interface PodcastQuota {
  current: number;
  max: number | null;
}

export interface MonthlyMinutesQuota {
  used: number;
  quota: number;
  remaining: number;
  percentage_used: number;
}

export interface BillingPeriod {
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

export interface AffectedPodcast {
  id: number;
  name: string;
  created_at: string;
  is_public: boolean;
  will_be_readonly: boolean;
  will_be_unpublished: boolean;
}

export interface DowngradePreviewResponse {
  current_tier: string;
  target_tier: string;
  affected_podcasts: AffectedPodcast[];
  total_affected: number;
}
```

### B. Accessibility Checklist

- [ ] All interactive elements keyboard-accessible
- [ ] Focus indicators visible on all interactive elements
- [ ] Color contrast ratios meet WCAG 2.1 AA (4.5:1 for text)
- [ ] Screen reader announcements for tier changes
- [ ] ARIA labels on all icon buttons
- [ ] Modal dialogs trap focus and restore on close
- [ ] Form validation errors announced to screen readers
- [ ] Semantic HTML elements used (button, nav, section, etc.)

---

**End of DD-F048-Frontend.md**

**Next Task**: Create 9 Agent Prompts
**Total Lines**: ~1,450
**Status**: Ready for Implementation Agent
