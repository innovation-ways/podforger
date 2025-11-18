# F048-Frontend-Code-Fix-Prompt

**Task**: Fix issues identified in F048 frontend code review
**Component**: Frontend (Next.js 16, React 19, UI Components)
**Agent Type**: Code Fix Agent
**Workflow**: Workflow A (Full Pipeline) - Phase 4: Code Review & Fix

---

## Context

You are fixing issues identified by the Code Review Agent for F048 frontend implementation. You have received a code review report listing critical, important, and recommended issues.

**Input**: Code Review Report from F048-Frontend-Code-Review-Prompt
**Goal**: Fix all critical and accessibility issues, then re-run tests

---

## Your Task

Fix all issues systematically, prioritizing accessibility and correctness.

### Fix Process

1. Read review report and understand all issues
2. Fix accessibility issues first (WCAG 2.1 AA compliance)
3. Fix critical functionality issues
4. Fix important issues (testing, performance)
5. Fix recommended issues (code style)
6. Test after each fix

---

## Fix Examples

### Critical: FeatureGate Doesn't Check Access

**Issue**: FeatureGate renders children without checking feature access

**Fix**:
```tsx
// frontend/components/tier/FeatureGate.tsx

export function FeatureGate({ feature, children, ... }: FeatureGateProps) {
  const { tierData, isLoading } = useTierData();

  if (isLoading) {
    return <div className="animate-pulse h-20 bg-muted rounded" />;
  }

  // ADD THIS CHECK
  const hasAccess = tierData?.features?.[feature] || false;

  if (hasAccess) {
    return <>{children}</>;
  }

  return <LockedFeature feature={feature} />;
}
```

### Critical: Upgrade Modal Not Opening

**Issue**: LockedFeature button doesn't open modal

**Fix**:
```tsx
// frontend/components/tier/LockedFeature.tsx

import { useUpgradeModal } from "@/lib/hooks/useUpgradeModal";  // ADD IMPORT

export function LockedFeature({ feature }: LockedFeatureProps) {
  const { openUpgradeModal } = useUpgradeModal();  // ADD THIS HOOK

  return (
    <Card>
      {/* ... */}
      <Button
        onClick={() => openUpgradeModal(feature)}  // FIX: Add onClick
      >
        Upgrade to Pro to Unlock
      </Button>
    </Card>
  );
}
```

### Accessibility: Missing ARIA Labels

**Issue**: Icon buttons missing accessible labels

**Fix**:
```tsx
// frontend/components/tier/UpgradeModal.tsx

<Button
  variant="ghost"
  size="icon"
  onClick={close}
  aria-label="Close upgrade modal"  // ADD THIS
>
  <X className="h-4 w-4" />
</Button>
```

### Accessibility: Color Contrast Too Low

**Issue**: Muted text contrast 3.2:1 (needs 4.5:1)

**Fix**:
```tsx
// frontend/components/pricing/PricingTable.tsx

// CHANGE FROM:
<p className="text-muted-foreground">  // Too light

// CHANGE TO:
<p className="text-foreground/70">  // Darker, meets 4.5:1
```

### Accessibility: Modal Doesn't Trap Focus

**Issue**: User can tab outside modal dialog

**Fix**:
```tsx
// frontend/components/tier/UpgradeModal.tsx

// Dialog component from shadcn/ui already traps focus
// Verify Dialog is imported correctly:

import {
  Dialog,
  DialogContent,  // This handles focus trap
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

// Ensure DialogContent wraps all modal content
<Dialog open={isOpen} onOpenChange={close}>
  <DialogContent>  {/* This traps focus */}
    {/* All modal content here */}
  </DialogContent>
</Dialog>
```

### Critical: Pricing Page Requires Authentication

**Issue**: Unauthenticated users get 401 on /pricing

**Fix**:
```tsx
// frontend/app/(marketing)/pricing/page.tsx

// Ensure page is in (marketing) route group, not (dashboard)
// Verify layout doesn't require auth:

// frontend/app/(marketing)/layout.tsx
export default function MarketingLayout({ children }: { children: React.ReactNode }) {
  // NO getServerSession here - public layout
  return <>{children}</>;
}
```

### Important: API Data Not Cached

**Issue**: useTierData doesn't use TanStack Query caching

**Fix**:
```tsx
// frontend/lib/hooks/useTierData.ts

export function useTierData() {
  const query = useQuery<UserTierResponse>({
    queryKey: ["user-tier"],
    queryFn: async () => {
      const response = await apiClient.get("/api/v1/users/me/tier");
      return response.data;
    },
    staleTime: 1000 * 60 * 5,  // ADD: Cache for 5 minutes
    refetchOnWindowFocus: true,  // ADD: Refetch on tab focus
  });

  return {
    tierData: query.data,
    isLoading: query.isLoading,
    error: query.error,
    refetch: query.refetch,
  };
}
```

### Important: Missing Test Coverage

**Issue**: No test for FeatureGate with fallback prop

**Fix**:
```tsx
// frontend/components/tier/__tests__/FeatureGate.test.tsx

it("renders custom fallback when provided", () => {
  (useTierData as any).mockReturnValue({
    tierData: {
      features: { can_publish_publicly: false },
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
  expect(screen.queryByText("Premium Content")).not.toBeInTheDocument();
});
```

### Important: Modal Not Lazy-Loaded

**Issue**: UpgradeModal bundled in main chunk (increases initial load)

**Fix**:
```tsx
// frontend/app/(dashboard)/layout.tsx

import { lazy, Suspense } from "react";

// Lazy load modal
const UpgradeModal = lazy(() =>
  import("@/components/tier/UpgradeModal").then((mod) => ({ default: mod.UpgradeModal }))
);

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  return (
    <div>
      {/* ... */}

      {/* Lazy load with suspense */}
      <Suspense fallback={null}>
        <UpgradeModal />
      </Suspense>
    </div>
  );
}
```

---

## Validation After Fixes

### 1. Run Component Tests

```bash
cd frontend
npm run test
```

**Verify**:
- All tests pass ✅
- Coverage ≥ 80%

### 2. Run E2E Tests

```bash
npm run test:e2e
```

**Verify**:
- Free user sees locked features ✅
- Pro user accesses all features ✅
- Pricing page displays correctly ✅
- Upgrade modal works ✅

### 3. Accessibility Testing

**Automated**:
```bash
npm run test:a11y
```

**Manual**:
- [ ] Navigate pricing page with keyboard only (Tab, Enter, Esc)
- [ ] Open upgrade modal with keyboard
- [ ] Close modal with Esc key
- [ ] Read page with VoiceOver (Mac) or NVDA (Windows)

**Verify**:
- Color contrast ≥ 4.5:1 ✅
- All interactive elements keyboard-accessible ✅
- Focus visible on all elements ✅
- Screen reader announces all content ✅

### 4. Responsive Testing

**Test breakpoints**:
```
iPhone SE (375px): npm run dev, open localhost:3000/pricing on mobile
iPad (768px): Test tablet layout
Desktop (1280px): Test full layout
```

**Verify**:
- Pricing table stacks on mobile ✅
- Modal fits all screen sizes ✅
- Buttons are at least 44x44px ✅

### 5. Performance Testing

**Run Lighthouse**:
```bash
npm run build
npm start
# Open localhost:3000/pricing in Chrome
# Open DevTools > Lighthouse > Run audit
```

**Verify Core Web Vitals**:
- LCP < 2.5s ✅
- FID < 100ms ✅
- CLS < 0.1 ✅
- Performance score > 90

### 6. Run Linters

```bash
npm run lint
npm run type-check
```

**Verify**: No errors

---

## Completion Checklist

- [ ] All critical issues fixed
- [ ] All accessibility issues fixed (WCAG 2.1 AA)
- [ ] All tests pass
- [ ] Test coverage ≥ 80%
- [ ] Keyboard navigation works
- [ ] Screen reader compatible
- [ ] Color contrast ≥ 4.5:1
- [ ] Modal traps focus
- [ ] Responsive on all breakpoints
- [ ] Core Web Vitals pass
- [ ] Linters pass

---

## Fix Report Template

```markdown
# F048 Frontend Code Fix Report

**Fixed By**: [Agent Name]
**Fix Date**: 2025-11-18

## Issues Fixed

### Critical Issues
- [x] FeatureGate access check
  - **Fix**: Added feature access check from tierData
  - **Test**: Component test passes

- [x] Upgrade modal not opening
  - **Fix**: Added openUpgradeModal onClick handler
  - **Test**: E2E test passes

### Accessibility Issues
- [x] Icon button ARIA labels
  - **Fix**: Added aria-label to all icon buttons
  - **Test**: Screen reader announces buttons

- [x] Color contrast
  - **Fix**: Changed text-muted-foreground to text-foreground/70
  - **Test**: Contrast ratio 4.6:1 (passes)

[... more issues ...]

## Test Results

- Component tests: X/Y passing (XX% coverage)
- E2E tests: X/Y passing
- Accessibility: PASS (WCAG 2.1 AA)
- Core Web Vitals: LCP 2.1s, FID 45ms, CLS 0.05

## Accessibility Audit

- Color contrast: ✅ All text meets 4.5:1
- Keyboard navigation: ✅ All interactive elements accessible
- Screen reader: ✅ All content announced
- Focus indicators: ✅ Visible on all elements
- Modal focus trap: ✅ Focus contained in dialog

## Ready for Next Phase

All critical and accessibility issues resolved. Ready for integration testing.
```

---

## Output Instructions

1. Read review report carefully
2. Fix accessibility issues first (non-negotiable)
3. Fix critical functionality issues
4. Test manually with keyboard and screen reader
5. Run automated tests
6. Generate fix report
7. Confirm ready for next phase

---

**Agent**: Accessibility is mandatory - all WCAG 2.1 AA violations must be fixed
**Priority**: Accessibility > Critical bugs > Performance > Style
**Goal**: Ensure frontend is accessible, functional, and provides excellent UX for all users
