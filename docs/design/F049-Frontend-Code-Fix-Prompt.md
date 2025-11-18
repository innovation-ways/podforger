# F049-Frontend-Code-Fix-Prompt

**Task**: Fix frontend issues for F049: Usage Tracking and Quota Enforcement
**Component**: Frontend (Next.js 16, React 19, Components)
**Agent Type**: Code Fix Agent
**Workflow**: Workflow A - Phase 4: Code Review Fixes

---

## Context

Address issues found during F049 frontend code review.

**Review Report**: Read `claudedocs/F049-Frontend-Code-Review-Report.md` for issues to fix

---

## Common Issues & Fixes

### Issue 1: QuotaExhaustedModal Not Blocking Episode Generation

**Problem**: Users can still generate episodes even when quota is exhausted

**Root Cause**: Missing pre-check in `EpisodeGenerateButton` or not handling 402 errors

**Fix**:
```tsx
// ❌ WRONG: No pre-check, always calls API
const handleGenerate = () => {
  generateMutation.mutate();
};

// ✅ CORRECT: Pre-check quota before API call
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

  // Proceed with generation
  setIsGenerating(true);
  generateMutation.mutate();
};

// Also handle 402 error as fallback
const generateMutation = useMutation({
  // ... existing config ...
  onError: (error: any) => {
    const status = error.response?.status;

    if (status === 402) {
      openQuotaExhaustedModal({ estimated_duration: estimatedDuration });
    } else if (status === 429) {
      toast({
        title: "Episode generation in progress",
        description: "Please wait for your current episode to complete.",
        variant: "destructive",
      });
    } else {
      toast({ title: "Generation failed", description: error.message, variant: "destructive" });
    }
    setIsGenerating(false);
  },
});
```

---

### Issue 2: QuotaWarningBanner Shows for All Users

**Problem**: Warning banner displays even when quota is fine (e.g., 50% used)

**Root Cause**: Missing or incorrect visibility condition

**Fix**:
```tsx
// ❌ WRONG: Shows for all users regardless of quota
export function QuotaWarningBanner() {
  const { quotaData } = useQuotaData();
  return (
    <Alert>
      {/* Always renders */}
    </Alert>
  );
}

// ✅ CORRECT: Only shows when percentage_used >= 80
export function QuotaWarningBanner() {
  const { quotaData } = useQuotaData();

  if (!quotaData) return null;

  const { percentage_used } = quotaData;

  // Only show if 80%+ used
  if (percentage_used < 80) return null;

  const isAlmostExhausted = percentage_used >= 95;

  return (
    <Alert variant={isAlmostExhausted ? "destructive" : "default"}>
      {/* Banner content */}
    </Alert>
  );
}
```

---

### Issue 3: PurchaseMinutesModal Not Integrating with Stripe

**Problem**: Clicking "Purchase" doesn't redirect to Stripe Checkout

**Root Cause**: Missing Stripe API integration or wrong API endpoint

**Fix**:
```tsx
// ❌ WRONG: No Stripe integration
const handlePurchase = () => {
  console.log("Purchase clicked");
  close();
};

// ✅ CORRECT: Create Stripe Checkout session and redirect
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
  onError: (error) => {
    toast({
      title: "Purchase failed",
      description: error.response?.data?.detail || "Please try again later.",
      variant: "destructive",
    });
  },
});

const handlePurchase = () => {
  createCheckoutMutation.mutate(selectedMinutes);
};
```

---

### Issue 4: QuotaDisplay Not Color-Coded

**Problem**: Quota display shows same color regardless of remaining minutes

**Root Cause**: Missing `getStatusColor()` function

**Fix**:
```tsx
// ❌ WRONG: No color coding
export function QuotaDisplay() {
  const { quotaData } = useQuotaData();
  return (
    <Button>
      <Timer className="h-4 w-4" />
      <span>{quotaData?.total_available} min</span>
    </Button>
  );
}

// ✅ CORRECT: Color-coded by quota status
export function QuotaDisplay() {
  const { quotaData } = useQuotaData();

  if (!quotaData) return null;

  const { total_available } = quotaData;

  const getStatusColor = () => {
    if (total_available === 0) return "text-destructive";
    if (total_available < 10) return "text-orange-500";
    return "text-muted-foreground";
  };

  return (
    <Button>
      <Timer className={`h-4 w-4 ${getStatusColor()}`} />
      <span className={`font-medium ${getStatusColor()}`}>
        {total_available} min
      </span>
    </Button>
  );
}
```

---

### Issue 5: Modal Not Accessible (Keyboard Navigation Broken)

**Problem**: Can't close modal with ESC key, focus not trapped

**Root Cause**: Using custom modal instead of shadcn Dialog component

**Fix**:
```tsx
// ❌ WRONG: Custom modal without accessibility
<div className="modal" onClick={close}>
  <div className="modal-content">
    {/* Content */}
  </div>
</div>

// ✅ CORRECT: Use shadcn Dialog component (built-in accessibility)
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

<Dialog open={isOpen} onOpenChange={close}>
  <DialogContent className="sm:max-w-md">
    <DialogHeader>
      <DialogTitle>No Minutes Remaining</DialogTitle>
      <DialogDescription>
        You don't have enough minutes to generate this episode.
      </DialogDescription>
    </DialogHeader>
    {/* Content */}
    <DialogFooter>
      <Button onClick={close}>Close</Button>
    </DialogFooter>
  </DialogContent>
</Dialog>
```

**Accessibility Features Provided by shadcn Dialog**:
- ✅ Focus trapping (Tab cycles within modal)
- ✅ ESC key closes modal
- ✅ ARIA attributes (`role="dialog"`, `aria-labelledby`, `aria-describedby`)
- ✅ Background click closes modal (optional)

---

### Issue 6: Missing Tooltip on QuotaDisplay

**Problem**: Users don't see quota breakdown (monthly + a la carte)

**Root Cause**: Tooltip not implemented or not accessible

**Fix**:
```tsx
// ❌ WRONG: No tooltip
<Button onClick={() => router.push("/settings/usage")}>
  <Timer className="h-4 w-4" />
  <span>{total_available} min</span>
</Button>

// ✅ CORRECT: Add tooltip with breakdown
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";

<TooltipProvider>
  <Tooltip>
    <TooltipTrigger asChild>
      <Button onClick={() => router.push("/settings/usage")}>
        <Timer className="h-4 w-4" />
        <span>{total_available} min</span>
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
```

---

### Issue 7: Quota Not Refetching After Episode Generation

**Problem**: Quota balance doesn't update after episode completes

**Root Cause**: Missing `refetch()` call after episode completion

**Fix**:

**Option 1: Refetch on Episode Page** (Recommended)

Update episode page to refetch quota when episode completes:

```tsx
// frontend/app/(dashboard)/podcasts/[id]/episodes/[episode_id]/page.tsx

export default function EpisodePage({ params }: { params: { episode_id: string } }) {
  const { refetch: refetchQuota } = useQuotaData();

  // Poll episode status
  const { data: episode } = useQuery({
    queryKey: ["episode", params.episode_id],
    queryFn: async () => {
      const response = await apiClient.get(`/api/v1/episodes/${params.episode_id}`);
      return response.data;
    },
    refetchInterval: (data) => {
      if (data?.status === "completed" || data?.status === "failed") {
        return false; // Stop polling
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

**Option 2: Optimistic Update** (Advanced)

Update quota optimistically when episode generation starts:

```tsx
const generateMutation = useMutation({
  mutationFn: async () => { /* ... */ },
  onSuccess: (data) => {
    // Optimistic update
    queryClient.setQueryData(["quota-data"], (old: QuotaDataResponse) => ({
      ...old,
      monthly_quota_used: old.monthly_quota_used + estimatedDuration,
      monthly_quota_remaining: Math.max(0, old.monthly_quota_remaining - estimatedDuration),
      total_available: Math.max(0, old.total_available - estimatedDuration),
    }));

    router.push(`/podcasts/${podcastId}/episodes/${data.episode_id}`);
  },
});
```

---

### Issue 8: Responsive Design Broken on Mobile

**Problem**: Components don't render correctly on mobile (375px)

**Common Issues**:
1. Text too small on mobile
2. Buttons too close together (not enough touch target size)
3. Grid layout doesn't stack on mobile

**Fix**:

```tsx
// ❌ WRONG: Fixed grid layout (doesn't stack on mobile)
<div className="grid grid-cols-3 gap-4">
  <Card>Monthly Quota</Card>
  <Card>A La Carte</Card>
  <Card>Total</Card>
</div>

// ✅ CORRECT: Responsive grid (stacks on mobile)
<div className="grid grid-cols-1 md:grid-cols-3 gap-4">
  <Card>Monthly Quota</Card>
  <Card>A La Carte</Card>
  <Card>Total</Card>
</div>

// ❌ WRONG: Button text too long on mobile
<Button>Purchase Additional Minutes</Button>

// ✅ CORRECT: Shorter text on mobile
<Button className="w-full sm:w-auto">
  <ShoppingCart className="h-4 w-4 mr-1" />
  <span className="hidden sm:inline">Purchase Additional Minutes</span>
  <span className="sm:hidden">Purchase</span>
</Button>

// ❌ WRONG: Touch targets too small (<44px)
<Button size="sm">View</Button>

// ✅ CORRECT: Adequate touch targets (44x44px minimum)
<Button size="default" className="min-h-[44px]">View</Button>
```

---

## Testing Fixes

After applying fixes:

```bash
# Run component tests
npm run test

# Run E2E tests
npm run test:e2e

# Type check
npm run type-check

# Lint
npm run lint

# Test on different viewports
npm run dev
# Then open Chrome DevTools → Toggle Device Toolbar
# Test on: iPhone SE (375px), iPad (768px), Desktop (1024px+)
```

---

## Accessibility Testing

```bash
# Install axe DevTools extension (Chrome)
# Run automated accessibility scan on each page:
# 1. /dashboard (with QuotaWarningBanner)
# 2. /settings/usage (Usage Dashboard)
# 3. /podcasts/1 (with QuotaExhaustedModal)

# Manual keyboard testing:
# 1. Tab through all interactive elements
# 2. Verify focus indicators visible
# 3. ESC closes modals
# 4. Enter/Space activates buttons
```

---

## Expected Deliverables

1. **Fixed Components**: Updated files in `frontend/components/quota/`
2. **Fixed Episode Integration**: Updated `EpisodeGenerateButton.tsx`
3. **Fixed Pages**: Updated `app/(dashboard)/settings/usage/page.tsx`
4. **Verification Report**: `claudedocs/F049-Frontend-Fix-Verification-Report.md`

---

## Acceptance Criteria

- ✅ All issues from code review report resolved
- ✅ No console errors or warnings
- ✅ Quota enforcement works (pre-check + 402/429 handling)
- ✅ Accessibility: WCAG 2.1 AA compliance (axe scan passes)
- ✅ Responsive: Works on 375px, 768px, 1024px+ viewports
- ✅ Manual testing: All user flows work end-to-end
- ✅ No breaking changes to existing F047/F048 functionality
