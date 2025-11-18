# F049-Frontend-Code-Review-Prompt

**Task**: Review frontend implementation for F049: Usage Tracking and Quota Enforcement
**Component**: Frontend (Next.js 16, React 19, Components)
**Agent Type**: Code Review Agent
**Workflow**: Workflow A - Phase 4: Code Review

---

## Context

Review the frontend implementation for F049. Focus on component correctness, API integration, accessibility, and user experience.

**Design Documents**:
- Read `docs/design/DD-F049-Frontend.md` for implementation specifications
- Review implementation files in `frontend/components/quota/` and `frontend/app/(dashboard)/settings/usage/`

---

## Review Checklist

### 1. Hooks Review

**File**: `frontend/lib/hooks/useQuotaData.ts`

- [ ] **Query key**: Uses `["quota-data"]` for caching
- [ ] **API endpoint**: Calls `/api/v1/users/me/quota/balance`
- [ ] **Stale time**: Set to 2 minutes (`1000 * 60 * 2`)
- [ ] **Refetch on focus**: Enabled (`refetchOnWindowFocus: true`)
- [ ] **Return type**: Returns `quotaData`, `isLoading`, `error`, `refetch`
- [ ] **Type safety**: `QuotaDataResponse` interface matches backend schema
- [ ] **Error handling**: Handles API errors gracefully

**Critical Checks**:
```typescript
// ✅ CORRECT: Proper stale time and refetch settings
const query = useQuery<QuotaDataResponse>({
  queryKey: ["quota-data"],
  queryFn: async () => {
    const response = await apiClient.get("/api/v1/users/me/quota/balance");
    return response.data;
  },
  staleTime: 1000 * 60 * 2, // 2 minutes
  refetchOnWindowFocus: true,
});

// ❌ WRONG: No stale time (refetches too often)
// ❌ WRONG: Wrong API endpoint
```

---

### 2. State Management Review

**Files**:
- `frontend/lib/stores/quotaExhaustedStore.ts`
- `frontend/lib/stores/purchaseMinutesStore.ts`

- [ ] **Zustand store**: Properly created with `create<State>()`
- [ ] **State shape**: Includes `isOpen`, `context/suggestedMinutes`, `open()`, `close()`
- [ ] **Helper hook**: Exports convenience hook (`useQuotaExhaustedModal`)
- [ ] **Context handling**: `QuotaExhaustedModal` receives `estimated_duration` context
- [ ] **Suggested minutes**: `PurchaseMinutesModal` rounds to nearest option (10/20/30/60)

---

### 3. QuotaDisplay Component Review

**File**: `frontend/components/quota/QuotaDisplay.tsx`

- [ ] **Loading state**: Shows skeleton during loading
- [ ] **Null check**: Handles `!quotaData` gracefully
- [ ] **Color coding**: Red (0 min), Orange (<10 min), Gray (normal)
- [ ] **Tooltip**: Shows breakdown (Monthly, A la carte, Total)
- [ ] **Click action**: Navigates to `/settings/usage`
- [ ] **Accessibility**: Tooltip accessible via keyboard
- [ ] **Icon**: Uses `Timer` icon from lucide-react

**Critical UX Checks**:
```tsx
// ✅ CORRECT: Color-coded by quota status
const getStatusColor = () => {
  if (total_available === 0) return "text-destructive";
  if (total_available < 10) return "text-orange-500";
  return "text-muted-foreground";
};

// ❌ WRONG: No color coding (users can't see quota status at a glance)
// ❌ WRONG: Tooltip not keyboard accessible
```

---

### 4. QuotaWarningBanner Component Review

**File**: `frontend/components/quota/QuotaWarningBanner.tsx`

- [ ] **Visibility condition**: Only shows when `percentage_used >= 80`
- [ ] **Progress bar**: Displays percentage used visually
- [ ] **Alert variant**: Uses `destructive` at 95%+, `default` at 80-94%
- [ ] **CTA buttons**: "View Usage Details", "Purchase Minutes", "Upgrade to Pro" (Free users only)
- [ ] **Tier check**: Shows upgrade button only for Free tier users
- [ ] **Stats display**: Shows `X of Y minutes used` with percentage

**Critical UX Checks**:
```tsx
// ✅ CORRECT: Shows upgrade only for Free users
{isFreeUser && (
  <Button onClick={() => router.push("/pricing")}>
    <TrendingUp className="h-4 w-4 mr-1" />
    Upgrade to Pro
  </Button>
)}

// ❌ WRONG: Shows upgrade for all users (confusing for Pro users)
// ❌ WRONG: Banner shows even when quota is fine (<80%)
```

---

### 5. QuotaExhaustedModal Component Review

**File**: `frontend/components/quota/QuotaExhaustedModal.tsx`

- [ ] **Modal state**: Controlled by `useQuotaExhaustedStore`
- [ ] **Blocking modal**: Cannot be dismissed without action (should have close button)
- [ ] **Estimated duration**: Shows from context when available
- [ ] **Current balance**: Displays 0 minutes clearly
- [ ] **Options**: Shows Upgrade (Free) and Purchase Minutes (all users)
- [ ] **Upgrade action**: Redirects to `/pricing`
- [ ] **Purchase action**: Opens `PurchaseMinutesModal` with suggested minutes
- [ ] **Accessibility**: Modal traps focus, ESC key closes

**Critical UX Checks**:
```tsx
// ✅ CORRECT: Opens purchase modal with suggested duration
const handlePurchase = () => {
  close();
  openPurchaseModal(estimatedDuration);
};

// ❌ WRONG: Opens purchase modal without suggested minutes
// ❌ WRONG: Modal can't be closed (no close button or ESC handler)
```

---

### 6. Episode Generation Integration Review

**File**: `frontend/components/episodes/EpisodeGenerateButton.tsx`

- [ ] **Pre-check quota**: Checks `quotaData.total_available >= estimatedDuration` before API call
- [ ] **402 error handling**: Opens `QuotaExhaustedModal` on insufficient quota
- [ ] **429 error handling**: Shows toast for single episode limit
- [ ] **Success handling**: Navigates to episode page
- [ ] **Loading state**: Disables button and shows spinner
- [ ] **Optimistic UI**: Updates state immediately (if implemented)
- [ ] **Quota refetch**: Triggers refetch after episode completes (on episode page)

**Critical Logic Checks**:
```tsx
// ✅ CORRECT: Pre-check quota before API call
const handleGenerate = () => {
  if (quotaData.total_available < estimatedDuration) {
    openQuotaExhaustedModal({ estimated_duration: estimatedDuration });
    return;
  }
  generateMutation.mutate();
};

// ❌ WRONG: No pre-check (always calls API, wastes request)
// ❌ WRONG: Doesn't handle 402 error (user sees generic error)

// ✅ CORRECT: Handle 402 and 429 errors
onError: (error: any) => {
  const status = error.response?.status;
  if (status === 402) {
    openQuotaExhaustedModal({ estimated_duration: estimatedDuration });
  } else if (status === 429) {
    toast({ title: "Episode already processing", variant: "destructive" });
  }
}

// ❌ WRONG: Generic error handling for all status codes
```

---

### 7. Usage Dashboard Review

**File**: `frontend/app/(dashboard)/settings/usage/page.tsx`

- [ ] **Page metadata**: Title and description set
- [ ] **Suspense boundaries**: Components wrapped in Suspense for streaming
- [ ] **Loading states**: Skeleton components for all async components
- [ ] **Component order**: QuotaBalance → ExpirationWarnings → ConsumptionHistory
- [ ] **Layout**: Proper spacing (`space-y-6`)

---

### 8. A La Carte Purchase Flow Review

**File**: `frontend/components/quota/PurchaseMinutesModal.tsx`

- [ ] **Purchase options**: 10, 20, 30, 60 minutes
- [ ] **Price calculation**: $0.50/min ($5, $10, $15, $30)
- [ ] **Radio group**: Only one option selectable
- [ ] **Suggested minutes**: Pre-selects option based on `suggestedMinutes` from store
- [ ] **Stripe integration**: Creates checkout session via `/api/v1/billing/purchase-minutes`
- [ ] **Redirect**: Redirects to Stripe Checkout on success
- [ ] **Loading state**: Disables buttons during checkout creation
- [ ] **Error handling**: Shows error toast if checkout creation fails

**Critical Integration Checks**:
```tsx
// ✅ CORRECT: Creates Stripe Checkout session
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

// ❌ WRONG: Doesn't integrate with Stripe (modal just closes)
// ❌ WRONG: Uses wrong API endpoint
```

---

### 9. Accessibility Review

- [ ] **Keyboard navigation**: All interactive elements accessible via Tab
- [ ] **Focus indicators**: Visible focus states on buttons, links, modals
- [ ] **ARIA labels**: All icon buttons have `aria-label`
- [ ] **Screen reader**: Modal announcements (`role="dialog"`, `aria-labelledby`)
- [ ] **Color contrast**: Text meets WCAG 2.1 AA (4.5:1 ratio)
- [ ] **Focus trapping**: Modals trap focus within modal
- [ ] **ESC key**: Modals close on ESC key press

---

### 10. Responsive Design Review

- [ ] **Mobile (375px)**: All components render correctly
- [ ] **Tablet (768px)**: Grid layouts adjust appropriately
- [ ] **Desktop (1024px+)**: Full layout with optimal spacing
- [ ] **Touch targets**: Buttons ≥44x44px on mobile
- [ ] **Text readability**: Font sizes appropriate for each breakpoint

---

## Review Report Template

**File**: `claudedocs/F049-Frontend-Code-Review-Report.md`

```markdown
# F049 Frontend Code Review Report

**Date**: [Date]
**Reviewer**: [Agent]
**Status**: ✅ APPROVED | ⚠️ NEEDS CHANGES | ❌ REJECTED

## Summary
[Brief summary]

## Hooks Review
- [ ] ✅ useQuotaData implemented correctly
- Issues: [List or "None"]

## Components Review
- [ ] ✅ QuotaDisplay: Color coding, tooltip, navigation
- [ ] ✅ QuotaWarningBanner: Shows at 80%, CTAs correct
- [ ] ✅ QuotaExhaustedModal: Blocking, options correct
- [ ] ✅ EpisodeGenerateButton: Pre-check, error handling
- [ ] ✅ PurchaseMinutesModal: Stripe integration works
- Issues: [List or "None"]

## Accessibility Review
- [ ] ✅ Keyboard navigation works
- [ ] ✅ ARIA labels present
- [ ] ✅ Focus trapping in modals
- [ ] ✅ Color contrast meets WCAG 2.1 AA
- Issues: [List or "None"]

## Responsive Design Review
- [ ] ✅ Mobile (375px): Works
- [ ] ✅ Tablet (768px): Works
- [ ] ✅ Desktop (1024px+): Works
- Issues: [List or "None"]

## Issues Found
[List all issues with severity]

1. **[SEVERITY]** Issue description
   - File: [file path]
   - Line: [line number]
   - Fix required: [description]

## UX/Design Issues
[List or "None"]

## Performance Issues
[List or "None"]

## Recommendations
[List or "None"]

## Approval Decision
- [ ] ✅ APPROVED - Ready for E2E testing
- [ ] ⚠️ NEEDS CHANGES - Fixes required
- [ ] ❌ REJECTED - Major issues

## Next Steps
[What needs to happen next]
```

---

## Approval Criteria

**APPROVED** if:
- ✅ All components implemented correctly
- ✅ Quota enforcement works (pre-check, 402/429 handling)
- ✅ Accessibility standards met (WCAG 2.1 AA)
- ✅ Responsive design works (375px - 1024px+)
- ✅ No console errors or warnings

**NEEDS CHANGES** if:
- ⚠️ Minor UX issues (missing tooltips, unclear labels)
- ⚠️ Accessibility improvements needed (missing ARIA labels)
- ⚠️ Responsive design issues on specific breakpoints

**REJECTED** if:
- ❌ Quota enforcement broken (doesn't block generation)
- ❌ Major accessibility violations (keyboard navigation broken)
- ❌ Stripe integration not working
- ❌ API integration errors (wrong endpoints, missing params)
