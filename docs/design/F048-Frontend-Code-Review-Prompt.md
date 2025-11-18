# F048-Frontend-Code-Review-Prompt

**Task**: Code review for F048 frontend implementation
**Component**: Frontend (Next.js 16, React 19, UI Components)
**Agent Type**: Code Review Agent
**Workflow**: Workflow A (Full Pipeline) - Phase 4: Code Review

---

## Context

You are reviewing the frontend implementation for F048: Subscription Tier Implementation. The implementation agent has completed UI components, pages, and API integration. Your job is to validate quality, accessibility, and adherence to specifications.

**Design Documents**:
- Read `docs/design/DD-F048-Frontend.md` for specifications
- Read `docs/design/DD-F048-Overview.md` for business rules

**Implementation Files to Review**:
- Components: `frontend/components/tier/*`, `frontend/components/pricing/*`
- Pages: `frontend/app/(marketing)/pricing/page.tsx`
- Hooks: `frontend/lib/hooks/useTierData.ts`
- Stores: `frontend/lib/stores/upgradeModalStore.ts`
- Tests: `frontend/components/tier/__tests__/*`, `frontend/tests/e2e/tier.spec.ts`

---

## Review Checklist

### 1. Core Components (CRITICAL)

#### 1.1 FeatureGate Component

**Verify** implementation:
- [ ] Renders children when user has feature access
- [ ] Renders LockedFeature when user lacks access
- [ ] Accepts `fallback` prop for custom locked UI
- [ ] Shows loading state while fetching tier data
- [ ] Uses `useTierData` hook for tier access

**Issues to Flag**:
- ❌ Doesn't check feature access correctly
- ❌ No loading state
- ❌ Fallback prop not working

#### 1.2 LockedFeature Component

**Verify**:
- [ ] Displays feature name and description
- [ ] Shows upgrade CTA button
- [ ] Opens UpgradeModal on click
- [ ] Uses correct feature details for each feature type

**Issues to Flag**:
- ❌ Generic messaging (doesn't specify feature)
- ❌ Button doesn't open modal
- ❌ Missing visual lock icon

#### 1.3 TierBadge Component

**Verify**:
- [ ] Displays correct tier (Free, Pro, Creator)
- [ ] Shows crown icon for Pro tier
- [ ] Supports compact and default variants
- [ ] Shows loading state while fetching

**Issues to Flag**:
- ❌ Incorrect tier displayed
- ❌ No icon for Pro tier
- ❌ Variant prop not working

#### 1.4 UpgradeModal Component

**Verify**:
- [ ] Opens when triggered from LockedFeature
- [ ] Shows feature-specific benefits
- [ ] Displays pricing ($10/mo)
- [ ] "Upgrade to Pro" button redirects to billing page
- [ ] Modal closes on "Maybe Later"

**Issues to Flag**:
- ❌ Generic benefits (not feature-specific)
- ❌ Upgrade button doesn't redirect
- ❌ Modal doesn't close properly

#### 1.5 UpgradeBanner Component

**Verify**:
- [ ] Shows only for Free tier users
- [ ] Displays at 80%+ monthly quota usage
- [ ] Shows at max podcast limit
- [ ] Upgrade button links to pricing page
- [ ] Hidden for Pro users

**Issues to Flag**:
- ❌ Shows for Pro users
- ❌ Shows below 80% quota
- ❌ No quota percentage displayed

#### 1.6 DowngradeDialog Component

**Verify**:
- [ ] Fetches downgrade preview from API
- [ ] Displays affected podcasts list
- [ ] Shows read-only and unpublish warnings
- [ ] "Confirm Downgrade" cancels subscription
- [ ] Closes on "Keep Pro"

**Issues to Flag**:
- ❌ Doesn't fetch preview
- ❌ No affected podcasts list
- ❌ Confirmation doesn't cancel subscription

---

### 2. Pages (CRITICAL)

#### 2.1 Pricing Page

**Verify**:
- [ ] Displays all 3 tiers (Free, Pro, Creator)
- [ ] Shows quota comparison (minutes, podcasts, duration)
- [ ] Shows feature comparison (checkmarks/X icons)
- [ ] FAQ section is interactive
- [ ] Unauthenticated users can view page
- [ ] "Upgrade to Pro" button works for authenticated users

**Issues to Flag**:
- ❌ Missing tier cards
- ❌ Incorrect quota values
- ❌ Requires authentication (should be public)

#### 2.2 PricingTable Component

**Verify**:
- [ ] Fetches tiers from `GET /api/v1/tiers`
- [ ] Displays quota and feature comparison
- [ ] "Most Popular" badge on Pro tier
- [ ] Buttons redirect correctly (signup vs billing)

**Issues to Flag**:
- ❌ Doesn't fetch from API (hardcoded data)
- ❌ Incorrect button redirects

---

### 3. API Integration (CRITICAL)

#### 3.1 useTierData Hook

**Verify**:
- [ ] Uses TanStack Query for data fetching
- [ ] Fetches from `GET /api/v1/users/me/tier`
- [ ] Caches data for 5 minutes (`staleTime: 1000 * 60 * 5`)
- [ ] Refetches on window focus
- [ ] Returns `tierData`, `isLoading`, `error`, `refetch`

**Issues to Flag**:
- ❌ Doesn't use TanStack Query
- ❌ No caching (fetches every render)
- ❌ Incorrect API endpoint

#### 3.2 Upgrade Modal Store

**Verify**:
- [ ] Uses Zustand for state management
- [ ] Stores `isOpen` and `feature` state
- [ ] `open(feature)` sets feature and opens modal
- [ ] `close()` clears state

**Issues to Flag**:
- ❌ Doesn't use Zustand (uses useState in component)
- ❌ State not persisted across components

---

### 4. Feature Gate Integration (CRITICAL)

**Verify** FeatureGate applied to:
- [ ] Analytics page: `has_analytics` feature
- [ ] Publish page: `can_publish_publicly` feature
- [ ] YouTube settings: `has_youtube_integration` feature
- [ ] RSS feeds: `has_rss_feeds` feature

**Test**: Free user accessing analytics page should see LockedFeature

**Issues to Flag**:
- ❌ Feature gates not applied
- ❌ Free users can access Pro features

---

### 5. Tests (CRITICAL)

#### 5.1 Component Tests (Vitest)

**Verify** tests exist for:
- [ ] FeatureGate (renders children vs LockedFeature)
- [ ] TierBadge (Free vs Pro display)
- [ ] LockedFeature (displays correct feature details)

**Run tests**:
```bash
cd frontend
npm run test
```

**Verify** coverage:
- [ ] FeatureGate: 95%+ coverage
- [ ] LockedFeature: 90%+ coverage
- [ ] TierBadge: 85%+ coverage

**Issues to Flag**:
- ❌ Test coverage < 80%
- ❌ Critical scenarios not tested
- ❌ Any test failures

#### 5.2 E2E Tests (Playwright)

**Verify** tests exist for:
- [ ] Free user sees locked features
- [ ] Pro user accesses all features
- [ ] Pricing page displays correctly
- [ ] Upgrade modal shows feature benefits
- [ ] Downgrade dialog shows consequences
- [ ] Upgrade banner appears at 80% quota

**Run E2E tests**:
```bash
npm run test:e2e
```

**Issues to Flag**:
- ❌ Missing E2E tests
- ❌ Tests don't cover critical user flows
- ❌ Any test failures

---

### 6. Accessibility (CRITICAL - WCAG 2.1 AA)

**Run automated checks**:
```bash
npm run test:a11y
```

**Verify**:
- [ ] All buttons have accessible labels
- [ ] Color contrast ≥ 4.5:1 for text
- [ ] Keyboard navigation works (Tab, Enter, Esc)
- [ ] Screen reader announcements for tier changes
- [ ] ARIA labels on icon buttons
- [ ] Modal dialogs trap focus

**Manual testing**:
- [ ] Navigate pricing page with keyboard only
- [ ] Open/close upgrade modal with keyboard
- [ ] Read page content with screen reader

**Issues to Flag**:
- ❌ Color contrast < 4.5:1
- ❌ Buttons not keyboard-accessible
- ❌ Missing ARIA labels
- ❌ Modal doesn't trap focus

---

### 7. Code Quality (RECOMMENDED)

**Run linters**:
```bash
npm run lint
npm run type-check
```

**Verify**:
- [ ] No ESLint errors
- [ ] No TypeScript errors
- [ ] Components use TypeScript (not JavaScript)
- [ ] Props have type definitions

**Issues to Flag**:
- ⚠️ Linting errors
- ⚠️ TypeScript errors
- ⚠️ Missing type definitions

---

### 8. Performance (RECOMMENDED)

**Verify**:
- [ ] API data cached with TanStack Query
- [ ] Components memoized where needed (React.memo)
- [ ] Modals lazy-loaded (dynamic import)
- [ ] Images optimized (Next.js Image component)

**Run Lighthouse**:
```bash
npm run build
npm start
# Open localhost:3000/pricing in Chrome
# Run Lighthouse audit
```

**Verify** Core Web Vitals:
- [ ] LCP < 2.5s
- [ ] FID < 100ms
- [ ] CLS < 0.1

**Issues to Flag**:
- ⚠️ API data not cached
- ⚠️ Poor Core Web Vitals scores
- ⚠️ Large bundle size (modals not lazy-loaded)

---

### 9. Responsive Design (IMPORTANT)

**Test breakpoints**:
- [ ] Mobile (320px - 768px)
- [ ] Tablet (768px - 1024px)
- [ ] Desktop (1024px+)

**Verify**:
- [ ] Pricing table stacks on mobile
- [ ] Modal fits mobile screens
- [ ] Upgrade banner doesn't overflow
- [ ] Navigation tier badge visible on all sizes

**Test with Chrome DevTools**:
```
1. Open pricing page
2. Toggle device toolbar (Cmd+Shift+M)
3. Test iPhone SE (375px), iPad (768px), Desktop (1280px)
```

**Issues to Flag**:
- ⚠️ Content overflows on mobile
- ⚠️ Modal doesn't fit mobile screen
- ⚠️ Buttons too small on mobile (< 44x44px)

---

### 10. Security (CRITICAL)

**Verify**:
- [ ] No sensitive data in client code (API keys, secrets)
- [ ] Authentication tokens in httpOnly cookies (not localStorage)
- [ ] No XSS vulnerabilities (sanitized user input)
- [ ] API calls use authenticated client

**Issues to Flag**:
- ❌ API keys in client code
- ❌ Tokens in localStorage
- ❌ Unsanitized user input

---

## Review Report Template

```markdown
# F048 Frontend Implementation Code Review Report

**Reviewed By**: [Agent Name]
**Review Date**: 2025-11-18
**Status**: APPROVED / CHANGES REQUIRED / BLOCKED

---

## Executive Summary

[Brief summary]

**Test Results**:
- Component tests: X/Y passing (XX% coverage)
- E2E tests: X/Y passing
- Accessibility: PASS / FAIL (WCAG 2.1 AA)
- Overall coverage: XX% (80% required)

---

## Critical Issues (MUST FIX)

[List with locations and fixes]

---

## Important Issues (SHOULD FIX)

[List]

---

## Recommended Improvements

[List]

---

## What Went Well ✅

[Positive aspects]

---

## Accessibility Audit Results

- Color contrast: PASS / FAIL
- Keyboard navigation: PASS / FAIL
- Screen reader: PASS / FAIL
- ARIA labels: PASS / FAIL

---

## Approval Status

- ✅ **APPROVED**: Zero critical, <3 important, 80%+ coverage, accessibility PASS
- ⚠️ **CHANGES REQUIRED**: 1-2 critical OR accessibility issues
- ❌ **BLOCKED**: 3+ critical issues OR major accessibility violations

---

## Next Steps

[Action items]
```

---

## Approval Criteria

**APPROVED** if:
- Zero critical issues
- <3 important issues
- Test coverage ≥ 80%
- WCAG 2.1 AA compliance
- All tests pass

**CHANGES REQUIRED** if:
- 1-2 critical issues
- Accessibility violations (fixable)
- Test coverage 70-80%

**BLOCKED** if:
- 3+ critical issues
- Major accessibility violations
- Test coverage < 70%

---

## Output Instructions

1. Review all components systematically
2. Run all tests (component + E2E + accessibility)
3. Test responsiveness on all breakpoints
4. Run Lighthouse audit
5. Generate review report
6. Provide specific fixes for all issues

---

**Agent**: Accessibility is non-negotiable - this affects users' ability to access pricing and upgrade
**Priority**: Accessibility > Correctness > Performance
**Goal**: Ensure frontend is production-ready, accessible, and provides excellent UX
