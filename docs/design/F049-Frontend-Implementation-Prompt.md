# F049-Frontend-Implementation-Prompt

**Task**: Implement frontend components and pages for F049: Usage Tracking and Quota Enforcement
**Component**: Frontend (Next.js 16, React 19, TanStack Query)
**Agent Type**: Implementation Agent
**Workflow**: Workflow A - Phase 2: Implementation

---

## Context

Implement frontend for F049 including quota warnings, exhaustion modals, usage dashboard, and episode generation integration.

**Design Documents**:
- Read `docs/design/DD-F049-Frontend.md` for complete frontend specifications (1,700 lines)
- Read `docs/design/DD-F049-Backend.md` for API endpoint specifications

**Prerequisites**:
- Backend API endpoints deployed and working (`/api/v1/users/me/quota/*`)
- F047 Stripe integration complete (Stripe Checkout flow exists)
- F048 Tier implementation complete (`useTierData` hook exists)

---

## Implementation Order

### Phase 1: Hooks & State Management (Day 1)

#### File 1: `frontend/lib/hooks/useQuotaData.ts`

```typescript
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

#### File 2: `frontend/lib/stores/quotaExhaustedStore.ts`

```typescript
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

#### File 3: `frontend/lib/stores/purchaseMinutesStore.ts`

```typescript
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
    const rounded = suggestedMinutes
      ? suggestedMinutes <= 10 ? 10
      : suggestedMinutes <= 20 ? 20
      : suggestedMinutes <= 30 ? 30
      : 60
      : 10;
    set({ isOpen: true, suggestedMinutes: rounded });
  },
  close: () => set({ isOpen: false, suggestedMinutes: null }),
}));
```

---

### Phase 2: Quota Warning Components (Days 1-2)

#### File 4: `frontend/components/quota/QuotaDisplay.tsx`

```tsx
"use client";

import { Button } from "@/components/ui/button";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import { Timer } from "lucide-react";
import { useQuotaData } from "@/lib/hooks/useQuotaData";
import { useRouter } from "next/navigation";

export function QuotaDisplay() {
  const router = useRouter();
  const { quotaData, isLoading } = useQuotaData();

  if (isLoading) {
    return <div className="animate-pulse h-8 w-20 bg-muted rounded" />;
  }

  if (!quotaData) return null;

  const { total_available } = quotaData;

  const getStatusColor = () => {
    if (total_available === 0) return "text-destructive";
    if (total_available < 10) return "text-orange-500";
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
        <TooltipContent>
          <div className="space-y-2 text-sm">
            <div className="flex justify-between gap-4">
              <span className="text-muted-foreground">Monthly:</span>
              <span className="font-medium">{quotaData.monthly_quota_remaining} min</span>
            </div>
            {quotaData.alacarte_balance > 0 && (
              <div className="flex justify-between gap-4">
                <span className="text-muted-foreground">A la carte:</span>
                <span className="font-medium">{quotaData.alacarte_balance} min</span>
              </div>
            )}
            <div className="border-t pt-2 flex justify-between gap-4">
              <span className="font-semibold">Total Available:</span>
              <span className="font-semibold">{total_available} min</span>
            </div>
          </div>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}
```

#### File 5: `frontend/components/quota/QuotaWarningBanner.tsx`

See DD-F049-Frontend.md Section 3.1 for complete implementation (~100 lines)

---

### Phase 3: Quota Exhaustion Modal (Day 2)

#### File 6: `frontend/components/quota/QuotaExhaustedModal.tsx`

See DD-F049-Frontend.md Section 4.1 for complete implementation (~120 lines)

---

### Phase 4: Usage Dashboard (Days 3-4)

#### File 7: `frontend/app/(dashboard)/settings/usage/page.tsx`

```tsx
import { Metadata } from "next";
import { Suspense } from "react";
import { QuotaBalance } from "@/components/quota/QuotaBalance";
import { ConsumptionHistory } from "@/components/quota/ConsumptionHistory";
import { ExpirationWarnings } from "@/components/quota/ExpirationWarnings";

export const metadata: Metadata = {
  title: "Usage & Quota - PodForger",
  description: "View your audio generation quota and consumption history.",
};

export default async function UsagePage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Usage & Quota</h1>
        <p className="text-muted-foreground mt-1">
          Track your audio generation usage and manage your quota.
        </p>
      </div>

      <Suspense fallback={<div>Loading...</div>}>
        <QuotaBalance />
      </Suspense>

      <Suspense fallback={null}>
        <ExpirationWarnings />
      </Suspense>

      <Suspense fallback={<div>Loading...</div>}>
        <ConsumptionHistory />
      </Suspense>
    </div>
  );
}
```

#### File 8: `frontend/components/quota/QuotaBalance.tsx`

See DD-F049-Frontend.md Section 5.2 for complete implementation (~150 lines)

#### File 9: `frontend/components/quota/ConsumptionHistory.tsx`

See DD-F049-Frontend.md Section 5.3 for complete implementation (~100 lines)

---

### Phase 5: A La Carte Purchase (Day 4)

#### File 10: `frontend/components/quota/PurchaseMinutesModal.tsx`

See DD-F049-Frontend.md Section 6.1 for complete implementation (~150 lines)

**Key Integration**: Stripe Checkout from F047

```typescript
// Create Stripe Checkout Session
const createCheckoutMutation = useMutation({
  mutationFn: async (minutes: number) => {
    const response = await apiClient.post("/api/v1/billing/purchase-minutes", {
      minutes,
    });
    return response.data; // { checkout_url: string }
  },
  onSuccess: (data) => {
    window.location.href = data.checkout_url; // Redirect to Stripe
  },
});
```

---

### Phase 6: Episode Generation Integration (Day 5)

#### File 11: `frontend/components/episodes/EpisodeGenerateButton.tsx`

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
  estimatedDuration?: number;
}

export function EpisodeGenerateButton({
  podcastId,
  estimatedDuration = 15,
}: EpisodeGenerateButtonProps) {
  const router = useRouter();
  const { toast } = useToast();
  const { quotaData, refetch: refetchQuota } = useQuotaData();
  const { open: openQuotaExhaustedModal } = useQuotaExhaustedModal();
  const [isGenerating, setIsGenerating] = useState(false);

  const generateMutation = useMutation({
    mutationFn: async () => {
      const response = await apiClient.post(
        `/api/v1/podcasts/${podcastId}/episodes/generate`,
        null,
        { params: { estimated_duration_minutes: estimatedDuration } }
      );
      return response.data;
    },
    onSuccess: (data) => {
      toast({
        title: "Episode generation started",
        description: "Your episode is being generated.",
      });
      router.push(`/podcasts/${podcastId}/episodes/${data.episode_id}`);
    },
    onError: (error: any) => {
      const status = error.response?.status;
      const message = error.response?.data?.detail || "Failed to generate episode";

      if (status === 402) {
        // Quota exhausted
        openQuotaExhaustedModal({ estimated_duration: estimatedDuration });
      } else if (status === 429) {
        // Single episode limit
        toast({
          title: "Episode generation in progress",
          description: "Please wait for your current episode to complete.",
          variant: "destructive",
        });
      } else {
        toast({ title: "Generation failed", description: message, variant: "destructive" });
      }
      setIsGenerating(false);
    },
  });

  const handleGenerate = () => {
    // Pre-check quota
    if (!quotaData) {
      toast({ title: "Unable to verify quota", variant: "destructive" });
      return;
    }

    if (quotaData.total_available < estimatedDuration) {
      openQuotaExhaustedModal({ estimated_duration: estimatedDuration });
      return;
    }

    setIsGenerating(true);
    generateMutation.mutate();
  };

  return (
    <Button onClick={handleGenerate} disabled={isGenerating || generateMutation.isPending}>
      {isGenerating || generateMutation.isPending ? (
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

---

## Expected Deliverables

**Hooks** (2 files):
- `lib/hooks/useQuotaData.ts` (~50 lines)
- `lib/hooks/useConsumptionTracking.ts` (~30 lines) - optional

**Stores** (2 files):
- `lib/stores/quotaExhaustedStore.ts` (~30 lines)
- `lib/stores/purchaseMinutesStore.ts` (~30 lines)

**Components** (8 files):
- `components/quota/QuotaDisplay.tsx` (~80 lines)
- `components/quota/QuotaWarningBanner.tsx` (~100 lines)
- `components/quota/QuotaExhaustedModal.tsx` (~120 lines)
- `components/quota/QuotaBalance.tsx` (~150 lines)
- `components/quota/ConsumptionHistory.tsx` (~100 lines)
- `components/quota/ExpirationWarnings.tsx` (~80 lines)
- `components/quota/PurchaseMinutesModal.tsx` (~150 lines)
- `components/episodes/EpisodeGenerateButton.tsx` (~100 lines)

**Pages** (1 file):
- `app/(dashboard)/settings/usage/page.tsx` (~50 lines)

**Total**: ~1,100 lines of production code

---

## Acceptance Criteria

- ✅ Quota warning banner displays at 80% threshold
- ✅ Quota exhausted modal blocks episode generation at 100%
- ✅ Usage dashboard shows accurate quota balance
- ✅ A la carte purchase flow redirects to Stripe Checkout
- ✅ Episode generation button pre-checks quota before submission
- ✅ Real-time quota updates after episode completes
- ✅ All components are accessible (keyboard navigation, ARIA labels)
- ✅ Mobile responsive (test on 375px, 768px, 1024px viewports)
- ✅ No console errors or warnings
- ✅ Unit tests for all components (80%+ coverage)

---

## Testing Components

```bash
# Run component tests
npm run test

# Run E2E tests
npm run test:e2e

# Type check
npm run type-check

# Lint
npm run lint
```

---

## Common Issues & Solutions

**Issue**: `useQuotaData` returns undefined
**Solution**: Wrap app in TanStack Query provider (should already exist from F047/F048)

**Issue**: Quota doesn't update after episode generation
**Solution**: Call `refetchQuota()` after episode status becomes "completed"

**Issue**: Modal not opening
**Solution**: Ensure modal is rendered in root layout: `<QuotaExhaustedModal />`, `<PurchaseMinutesModal />`
