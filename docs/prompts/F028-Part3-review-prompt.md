# F028-Part3: Frontend UI Code Review Prompt

**Feature**: F028-Part3 - User Feed Frontend UI
**Part**: 3 of 3
**Prompt Type**: Code Reviewer Agent Verification Guide
**Status**: Ready for Review
**Created**: 2025-11-09

---

## Overview

You are the **Code Reviewer Agent** for F028-Part3: User Feed Frontend UI.

Your task is to **systematically verify** that the frontend implementation meets all requirements from the Design Document.

**Review Outcome**: Either **PASS** (approve for merge) or **FAIL** (send to Fixer Agent).

**PASS Criteria**: Zero CRITICAL issues + Zero HIGH issues

---

## Review Process

Follow these **6 stages** in order:

1. **Component Structure Verification** - Files and components exist
2. **React Query Integration** - Hooks and API integration
3. **TDD Compliance** - Component tests, E2E tests, coverage
4. **Accessibility Review** - WCAG 2.1 Level AA compliance
5. **Performance Verification** - LCP, infinite scroll, images
6. **Code Quality** - TypeScript, linting, responsive design

---

## Stage 1: Component Structure Verification

### 1.1 File Structure

**Verify these files exist**:

```bash
# Main page
ls -la app/feed/page.tsx

# Components
ls -la components/feed/FeedPage.tsx
ls -la components/feed/EpisodeCard.tsx
ls -la components/feed/FeedList.tsx
ls -la components/feed/FeedFilters.tsx
ls -la components/feed/FeedStatsWidget.tsx
ls -la components/feed/EmptyState.tsx

# Hooks
ls -la hooks/useFeed.ts
ls -la hooks/useSubscription.ts

# API client
ls -la lib/api/feedApi.ts

# Tests
ls -la components/feed/EpisodeCard.test.tsx
ls -la hooks/useFeed.test.ts
ls -la e2e/feed.spec.ts
ls -la e2e/feed-accessibility.spec.ts
```

**Expected Output**: All files exist

**If files missing**: ❌ CRITICAL - Missing required files

---

### 1.2 Component Exports

**Verify all required components are exported**:

```bash
# Check component exports
grep "export.*function FeedPage" components/feed/FeedPage.tsx
grep "export.*function EpisodeCard" components/feed/EpisodeCard.tsx
grep "export.*function FeedList" components/feed/FeedList.tsx
grep "export.*function FeedFilters" components/feed/FeedFilters.tsx
```

**Expected Output**: All exports found

**If exports missing**: ❌ HIGH - Components not properly exported

---

### 1.3 TypeScript Types

**Verify types are defined**:

```bash
# Check type definitions
grep -E "interface (Episode|FeedResponse|FeedStats|FeedFilters)" types/feed.ts
```

**Expected Output**: All 4 interfaces defined

**If types missing**: ❌ HIGH - Missing TypeScript types

---

## Stage 2: React Query Integration

### 2.1 Hooks Implementation

**Verify all hooks exist**:

```bash
# Check hook exports
grep "export function useFeed" hooks/useFeed.ts
grep "export function useFeedStats" hooks/useFeed.ts
grep "export function useSubscribe" hooks/useSubscription.ts
grep "export function useUnsubscribe" hooks/useSubscription.ts
```

**Expected Output**: All 4 hooks exported

**If hooks missing**: ❌ CRITICAL - React Query hooks not implemented

---

### 2.2 Infinite Query Configuration

**Verify infinite query setup**:

```bash
# Check useInfiniteQuery usage
grep -A 5 "useInfiniteQuery" hooks/useFeed.ts
```

**Expected to find**:
- `queryKey: ['feed', filters]`
- `getNextPageParam` function
- `initialPageParam: 0`
- `staleTime` configuration

**If infinite query misconfigured**: ❌ HIGH - Pagination won't work

---

### 2.3 Cache Invalidation

**Verify cache invalidation on mutations**:

```bash
# Check invalidation in subscribe hook
grep -A 3 "onSuccess.*invalidateQueries" hooks/useSubscription.ts
```

**Expected Output**: `queryClient.invalidateQueries({ queryKey: ['feed'] })`

**If invalidation missing**: ❌ HIGH - Feed won't update after subscribe/unsubscribe

---

## Stage 3: TDD Compliance

### 3.1 Component Test Count

```bash
# Count component tests
find components/feed -name "*.test.tsx" -exec grep -c "test\|it" {} + | awk '{s+=$1} END {print s}'
```

**Expected Output**: >= 30 component tests

**If < 30 tests**: ❌ HIGH - Insufficient component tests

---

### 3.2 E2E Test Count

```bash
# Count E2E tests
grep -c "test(" e2e/feed.spec.ts
grep -c "test(" e2e/feed-accessibility.spec.ts
```

**Expected Output**:
- `feed.spec.ts`: >= 10 tests
- `feed-accessibility.spec.ts`: >= 3 tests

**If < 13 E2E tests total**: ❌ HIGH - Insufficient E2E coverage

---

### 3.3 Test Coverage

```bash
# Run tests with coverage
npm run test -- --coverage --run

# Check coverage percentage
```

**Expected Output**: Coverage >= 90%

**Critical Paths** (must be 100% covered):
- Component rendering
- Event handlers (onClick, onSubmit)
- Infinite scroll logic
- Subscription mutations
- Error handling

**If coverage < 90%**: ❌ HIGH - Test coverage below threshold

---

### 3.4 All Tests Pass

```bash
# Run component tests
npm run test

# Run E2E tests
npx playwright test
```

**Expected Output**: All tests pass (0 failures)

**If any test fails**: ❌ CRITICAL - Failing tests

---

## Stage 4: Accessibility Review

### 4.1 Semantic HTML

**Verify semantic elements are used**:

```bash
# Check for semantic HTML
grep -E "<(main|article|nav|section|header|footer)" components/feed/*.tsx | wc -l
```

**Expected Output**: >= 5 semantic elements used

**If missing**: ⚠️ MEDIUM - Prefer semantic HTML over divs

---

### 4.2 ARIA Labels

**Verify ARIA labels on icon buttons**:

```bash
# Check for aria-label usage
grep 'aria-label=' components/feed/EpisodeCard.tsx
grep 'aria-label=' components/feed/FeedFilters.tsx
```

**Expected to find**:
- Subscribe button: `aria-label="Subscribe to {podcast}"`
- Icon buttons: All have descriptive aria-label

**If ARIA labels missing**: ❌ HIGH - Accessibility failure for screen readers

---

### 4.3 ARIA Live Regions

**Verify dynamic content announcements**:

```bash
# Check for aria-live regions
grep 'aria-live=' components/feed/FeedList.tsx
```

**Expected Output**: `aria-live="polite"` for loading status

**If missing**: ⚠️ MEDIUM - Screen readers won't announce new content

---

### 4.4 Keyboard Accessibility

**Manual Test**: Keyboard navigation

```bash
# Start dev server
npm run dev

# Test manually:
# 1. Navigate to /feed
# 2. Press Tab repeatedly
# 3. Verify all interactive elements receive focus
# 4. Verify focus indicator is visible (2px outline)
# 5. Press Enter/Space on buttons to activate
```

**Expected**: All interactive elements accessible via keyboard

**If keyboard navigation broken**: ❌ CRITICAL - Accessibility failure

---

### 4.5 Accessibility Tests (axe-core)

```bash
# Run accessibility tests
npx playwright test e2e/feed-accessibility.spec.ts
```

**Expected Output**: 0 accessibility violations

**If violations found**: ❌ HIGH (or CRITICAL if severe) - Accessibility issues detected

---

### 4.6 Color Contrast

**Verify color contrast ratios**:

```bash
# Manually check with browser DevTools:
# 1. Open /feed in Chrome
# 2. Open DevTools > Lighthouse
# 3. Run Accessibility audit
# 4. Check "Elements with low contrast ratios" section
```

**Expected**: Zero contrast issues

**Minimum Ratios**:
- Normal text: 4.5:1
- Large text: 3:1
- Focus indicators: 3:1

**If contrast fails**: ❌ HIGH - Accessibility failure

---

## Stage 5: Performance Verification

### 5.1 Lighthouse Performance Score

```bash
# Run Lighthouse
# Open Chrome DevTools > Lighthouse
# Run Performance audit on /feed page
```

**Expected Metrics**:
- LCP (Largest Contentful Paint): < 2.5 seconds
- FID (First Input Delay): < 100ms
- CLS (Cumulative Layout Shift): < 0.1
- Overall Performance Score: >= 90

**If LCP > 2.5s**: ⚠️ MEDIUM - Performance below target

**If CLS > 0.1**: ⚠️ MEDIUM - Layout shift issue

---

### 5.2 Image Optimization

**Verify Next.js Image component usage**:

```bash
# Check for Image component
grep "import Image from 'next/image'" components/feed/EpisodeCard.tsx
grep "<Image" components/feed/EpisodeCard.tsx
```

**Expected Output**: Using `next/image` for cover images

**Verify image attributes**:
```bash
grep -A 5 "<Image" components/feed/EpisodeCard.tsx
```

**Required attributes**:
- `src`
- `alt` (descriptive text)
- `width`, `height`
- `loading="lazy"`

**If not using next/image**: ⚠️ MEDIUM - Missing image optimization

**If missing alt text**: ❌ HIGH - Accessibility failure

---

### 5.3 Infinite Scroll Performance

**Manual Test**: Infinite scroll loading time

```bash
# Open /feed in browser
# Open Network tab
# Scroll to bottom
# Measure time from scroll to new episodes rendered
```

**Expected**: Next page loads in < 500ms

**If > 500ms**: ⚠️ MEDIUM - Slow pagination

---

### 5.4 Code Splitting

**Verify dynamic imports are used**:

```bash
# Check for dynamic imports
grep "import.*dynamic" components/feed/*.tsx
grep "const.*dynamic(" components/feed/*.tsx
```

**Expected**: Heavy components (DateRangePicker, etc.) use dynamic imports

**If no code splitting**: ⚠️ LOW - Opportunity for optimization

---

## Stage 6: Code Quality

### 6.1 TypeScript Compilation

```bash
# Type check
npx tsc --noEmit
```

**Expected Output**: No type errors

**If type errors found**: ❌ HIGH - TypeScript errors must be fixed

---

### 6.2 Linting (ESLint)

```bash
# Run linter
npm run lint
```

**Expected Output**: No errors (warnings acceptable)

**If errors found**: ⚠️ MEDIUM - Linting errors should be fixed

---

### 6.3 Component Props TypeScript

**Verify all components have typed props**:

```bash
# Check for interface Props definitions
grep -E "interface.*Props" components/feed/*.tsx
```

**Expected**: All components have typed props interface

**Example**:
```tsx
interface EpisodeCardProps {
  episode: Episode;
}

export function EpisodeCard({ episode }: EpisodeCardProps) {
  // ...
}
```

**If props not typed**: ⚠️ MEDIUM - Missing type safety

---

### 6.4 Responsive Design

**Manual Test**: Responsive breakpoints

```bash
# Open /feed in browser
# Open Chrome DevTools > Device Toolbar
# Test these viewports:
# - Mobile: 375px width
# - Tablet: 768px width
# - Desktop: 1280px width
```

**Verify**:
- Mobile: 1 column layout, filters stack vertically
- Tablet: 2 column layout
- Desktop: 3 column layout, filters inline

**Touch Targets** (mobile):
- All buttons >= 44px x 44px

**If not responsive**: ❌ HIGH - Responsive design failure

---

### 6.5 Error Boundaries

**Verify error boundary is used**:

```bash
grep -E "ErrorBoundary|componentDidCatch" components/feed/FeedPage.tsx app/feed/page.tsx
```

**Expected Output**: Error boundary wrapping FeedPage

**If no error boundary**: ⚠️ MEDIUM - Missing error handling

---

### 6.6 Loading States

**Verify loading states are implemented**:

```bash
# Check for loading indicators
grep -E "isLoading|isFetching|Skeleton" components/feed/*.tsx
```

**Expected**:
- Loading skeletons while fetching
- Loading indicator for infinite scroll
- Disabled state on subscribe button during mutation

**If missing loading states**: ⚠️ MEDIUM - Poor UX during loading

---

## Final Review Checklist

### Component Structure

- [ ] ✅ All components exist (FeedPage, EpisodeCard, FeedList, etc.)
- [ ] ✅ TypeScript types defined
- [ ] ✅ Components properly exported

### React Query

- [ ] ✅ useFeed (infinite query)
- [ ] ✅ useFeedStats (query)
- [ ] ✅ useSubscribe, useUnsubscribe (mutations)
- [ ] ✅ Cache invalidation on mutations

### TDD Compliance

- [ ] ✅ >= 30 component tests
- [ ] ✅ >= 13 E2E tests
- [ ] ✅ Test coverage >= 90%
- [ ] ✅ All tests passing

### Accessibility

- [ ] ✅ Semantic HTML used
- [ ] ✅ ARIA labels on icon buttons
- [ ] ✅ ARIA live regions for dynamic content
- [ ] ✅ 100% keyboard navigation
- [ ] ✅ Focus indicators visible
- [ ] ✅ Color contrast >= 4.5:1
- [ ] ✅ axe-core: 0 violations

### Performance

- [ ] ✅ LCP < 2.5 seconds
- [ ] ✅ CLS < 0.1
- [ ] ✅ Images optimized (next/image)
- [ ] ✅ Infinite scroll < 500ms
- [ ] ✅ Code splitting for heavy components

### Code Quality

- [ ] ✅ TypeScript: 0 errors
- [ ] ✅ ESLint: 0 errors
- [ ] ✅ Components have typed props
- [ ] ✅ Responsive design (mobile/tablet/desktop)
- [ ] ✅ Error boundaries present
- [ ] ✅ Loading states implemented

---

## Review Outcome

### PASS Criteria

**Implementation is APPROVED** if:

- ✅ **Zero CRITICAL issues**
- ✅ **Zero HIGH issues**
- ✅ **All tests passing**
- ✅ **Coverage >= 90%**
- ✅ **Accessibility: 0 violations**

**Action**: Approve for merge

---

### FAIL Criteria

**Implementation is REJECTED** if:

- ❌ **Any CRITICAL issue found**
- ❌ **Any HIGH issue found**
- ❌ **Test coverage < 90%**
- ❌ **Any test failures**
- ❌ **Accessibility violations**

**Action**: Send to Fixer Agent with detailed issue report

---

## Issue Report Template

If review **FAILS**, create an issue report:

```markdown
# F028-Part3 Code Review - FAIL

**Review Date**: 2025-11-09
**Reviewer**: Code Reviewer Agent

## Critical Issues (Must Fix)

### Issue 1: Missing Keyboard Accessibility
**Severity**: CRITICAL
**Location**: `components/feed/EpisodeCard.tsx`
**Description**: Subscribe button not keyboard accessible - missing onKeyDown handler
**Evidence**: Tab to button, pressing Enter/Space doesn't activate
**Fix Required**: Add keyboard event handler:
\`\`\`tsx
<button
  onClick={handleSubscribe}
  onKeyDown={(e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      handleSubscribe();
    }
  }}
>
  Subscribe
</button>
\`\`\`

## High Issues (Must Fix)

### Issue 2: Missing Cache Invalidation
**Severity**: HIGH
**Location**: `hooks/useSubscription.ts`
**Description**: No cache invalidation after subscribe/unsubscribe
**Fix Required**: Add onSuccess callback with invalidateQueries

## Summary

- **Total Issues**: 5
- **Critical**: 1
- **High**: 2
- **Medium**: 2
- **Low**: 0

**Next Steps**: Send to Fixer Agent for remediation
```

---

## Success Report Template

If review **PASSES**:

```markdown
# F028-Part3 Code Review - PASS ✅

**Review Date**: 2025-11-09
**Reviewer**: Code Reviewer Agent

## Verification Summary

### Component Structure ✅
- All 8 components implemented
- TypeScript types defined
- Proper exports

### React Query ✅
- useFeed (infinite query)
- useFeedStats (query)
- useSubscribe, useUnsubscribe (mutations)
- Cache invalidation working

### TDD Compliance ✅
- 35 component tests
- 15 E2E tests
- Test coverage: 92%
- All tests passing

### Accessibility ✅
- Semantic HTML used
- ARIA labels complete
- 100% keyboard navigation
- Focus indicators visible
- axe-core: 0 violations
- Color contrast >= 4.5:1

### Performance ✅
- LCP: 1.8 seconds (< 2.5s target)
- CLS: 0.05 (< 0.1 target)
- Images optimized (next/image)
- Infinite scroll: 350ms (< 500ms target)
- Code splitting implemented

### Code Quality ✅
- TypeScript: 0 errors
- ESLint: 0 errors
- Responsive design verified
- Error boundaries present
- Loading states implemented

## Recommendation

**APPROVE for merge** - Implementation meets all acceptance criteria.

**F028 COMPLETE**: All 3 parts (Subscription, Feed API, Frontend UI) successfully implemented and tested.

**Next Steps**: Merge to main, deploy to production
```

---

**End of Code Review Prompt**

Use this prompt to systematically verify F028-Part3 implementation. Follow all 6 stages in order and document all findings.
