# F028-Part3: Agent Launch Prompts

**Feature**: F028-Part3 - User Feed Frontend UI
**Part**: 3 of 3
**Prompt Type**: Copy-Paste Agent Launch Instructions
**Status**: Ready for Use
**Created**: 2025-11-09

---

## Overview

This document contains **copy-paste prompts** to launch the 3 agents required for implementing F028-Part3:

1. **Developer Agent** - Implements the frontend UI using TDD
2. **Code Reviewer Agent** - Verifies implementation
3. **Fixer Agent** - Fixes issues if review fails (only if needed)

**Workflow**:

```
Developer Agent → Code Reviewer Agent → [PASS] Merge (F028 COMPLETE!)
                                      ↓ [FAIL]
                                  Fixer Agent → Code Reviewer Agent (retry)
```

---

## 1. Developer Agent Launch Prompt

**When to use**: At the start of implementation

**Copy and paste this entire prompt**:

````markdown
You are the **Developer Agent** for implementing **F028-Part3: User Feed Frontend UI**.

## Your Mission

Implement the frontend UI for the user feed feature, providing users with a modern, accessible interface to browse episodes from subscribed podcasts.

## What You're Building

- **Feed Page** (`/feed`): Main feed UI with episode list
- **Infinite Scroll**: Automatic pagination with Intersection Observer
- **Subscribe/Unsubscribe**: Toggle subscription from episode cards
- **Filters**: Podcast, date range, sort by controls
- **Stats Widget**: Display feed statistics
- **Responsive Design**: Mobile/tablet/desktop optimized
- **Accessibility**: WCAG 2.1 Level AA compliance
- **E2E Tests**: Playwright test suite (15+ tests)

## Critical Requirements

### Prerequisites

**STOP** if Parts 1 & 2 are not complete:

```bash
# Verify Part 1 (Subscription API)
curl -X GET http://localhost:8000/api/v1/subscriptions \
  -H "Authorization: Bearer <token>"
# Should return 200 OK

# Verify Part 2 (Feed API)
curl -X GET http://localhost:8000/api/v1/users/me/feed \
  -H "Authorization: Bearer <token>"
# Should return 200 OK with episodes

# If either returns 404, implement those parts first
```

### TDD Workflow (MANDATORY)

Follow **RED-GREEN-REFACTOR** for every component:

1. **🔴 RED**: Write failing component test first
2. **🟢 GREEN**: Implement component to pass test
3. **🔵 REFACTOR**: Clean up code (tests still pass)

**Example**:

```tsx
// 🔴 RED: Write test first
test('renders episode title', () => {
  render(<EpisodeCard episode={mockEpisode} />);
  expect(screen.getByText('Test Episode')).toBeInTheDocument();
});
// Test FAILS - component doesn't exist

// 🟢 GREEN: Implement component
export function EpisodeCard({ episode }) {
  return <div>{episode.episodeTitle}</div>;
}
// Test PASSES

// 🔵 REFACTOR: Add proper structure
export function EpisodeCard({ episode }) {
  return (
    <article className="bg-white rounded-lg p-4">
      <h3>{episode.episodeTitle}</h3>
    </article>
  );
}
// Tests still PASS
```

### Success Criteria

- ✅ Feed page loads in < 2 seconds (LCP)
- ✅ 90%+ component test coverage
- ✅ All E2E tests passing (Playwright)
- ✅ WCAG 2.1 Level AA compliance (axe-core: 0 violations)
- ✅ Mobile responsive (320px+)
- ✅ Infinite scroll works smoothly

## Implementation Guide

**Follow this step-by-step**:

### Step 1: Read Documentation

```bash
# Read Design Document (complete specification)
cat docs/design/F028-Part3-Frontend-UI.md

# Read Implementation Prompt (step-by-step guide)
cat docs/prompts/F028-Part3-implementation-prompt.md
```

### Step 2: Create Branch

```bash
git checkout -b feature/f028-part3-frontend-ui
```

### Step 3: Setup Dependencies

```bash
# Install React Query
npm install @tanstack/react-query

# Install utilities
npm install date-fns

# Install testing libraries
npm install -D @testing-library/react @testing-library/user-event
npm install -D @playwright/test
npm install -D @axe-core/playwright
npm install -D msw

# Install Playwright browsers
npx playwright install
```

### Step 4: Implement Types

```bash
# Create type definitions
mkdir -p types
touch types/feed.ts
```

**Implement** (see Implementation Prompt Section 3, Step 2):

```typescript
// types/feed.ts
export interface Episode {
  episodeId: number;
  episodeTitle: string;
  // ... (see Design Doc for complete types)
}

export interface FeedResponse {
  episodes: Episode[];
  totalCount: number;
  hasMore: boolean;
  nextOffset: number | null;
}

// ... (FeedStats, FeedFilters)
```

### Step 5: Implement API Client (TDD)

**Tests First** (see Implementation Prompt Section 3, Step 3):

```typescript
// lib/api/feedApi.test.ts
test('fetchFeed returns episodes', async () => {
  const result = await fetchFeed({ sortBy: 'newest' });
  expect(result.episodes).toHaveLength(20);
});
```

**Then Implement**:

```typescript
// lib/api/feedApi.ts
export async function fetchFeed(filters: FeedFilters): Promise<FeedResponse> {
  const params = new URLSearchParams();
  // ... build query params
  const response = await apiClient.get<FeedResponse>(`/users/me/feed?${params}`);
  return response.data;
}
```

### Step 6: Implement React Query Hooks (TDD)

**Tests First**:

```typescript
// hooks/useFeed.test.ts
test('useFeed fetches feed data', async () => {
  const { result } = renderHook(() => useFeed({ sortBy: 'newest' }), { wrapper });
  await waitFor(() => expect(result.current.isSuccess).toBe(true));
  expect(result.current.data.pages[0].episodes).toHaveLength(20);
});
```

**Then Implement**:

```typescript
// hooks/useFeed.ts
export function useFeed(filters: FeedFilters) {
  return useInfiniteQuery({
    queryKey: ['feed', filters],
    queryFn: ({ pageParam = 0 }) => fetchFeed({ ...filters, offset: pageParam }),
    getNextPageParam: (lastPage) => lastPage.nextOffset ?? undefined,
    initialPageParam: 0,
  });
}
```

### Step 7: Implement Components (TDD)

**EpisodeCard** (Tests First):

```typescript
// components/feed/EpisodeCard.test.tsx
test('renders episode title and podcast name', () => {
  render(<EpisodeCard episode={mockEpisode} />);
  expect(screen.getByText('Test Episode')).toBeInTheDocument();
  expect(screen.getByText('Test Podcast')).toBeInTheDocument();
});

test('subscribe button has accessible label', () => {
  render(<EpisodeCard episode={mockEpisode} />);
  const button = screen.getByRole('button', { name: /subscribe/i });
  expect(button).toHaveAttribute('aria-label', expect.stringContaining('Subscribe to'));
});
```

**Then Implement** (see Design Doc Section 13.2 for complete code):

```tsx
// components/feed/EpisodeCard.tsx
export function EpisodeCard({ episode }: EpisodeCardProps) {
  return (
    <article className="bg-white rounded-lg shadow p-4">
      <Image src={episode.podcast.podcastCover} alt="..." />
      <h3>{episode.episodeTitle}</h3>
      <button aria-label={`Subscribe to ${episode.podcast.podcastTitle}`}>
        Subscribe
      </button>
    </article>
  );
}
```

**FeedList with Infinite Scroll**:

```tsx
// components/feed/FeedList.tsx
export function FeedList({ episodes, hasNextPage, fetchNextPage }) {
  const loadMoreRef = useRef<HTMLDivElement>(null);
  const isLoadMoreVisible = useIntersectionObserver(loadMoreRef);

  useEffect(() => {
    if (isLoadMoreVisible && hasNextPage) {
      fetchNextPage();
    }
  }, [isLoadMoreVisible, hasNextPage, fetchNextPage]);

  return (
    <div>
      {episodes.map((ep) => <EpisodeCard key={ep.episodeId} episode={ep} />)}
      <div ref={loadMoreRef} />
    </div>
  );
}
```

**FeedPage**:

```tsx
// components/feed/FeedPage.tsx
export function FeedPage() {
  const [filters, setFilters] = useState({ sortBy: 'newest' });
  const { data, fetchNextPage, hasNextPage } = useFeed(filters);

  const allEpisodes = data?.pages.flatMap((page) => page.episodes) || [];

  return (
    <main>
      <FeedHeader />
      <FeedFilters filters={filters} onChange={setFilters} />
      <FeedList episodes={allEpisodes} hasNextPage={hasNextPage} fetchNextPage={fetchNextPage} />
    </main>
  );
}
```

### Step 8: Implement E2E Tests (Playwright)

```typescript
// e2e/feed.spec.ts
import { test, expect } from '@playwright/test';

test.describe('Feed Page', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login');
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'password');
    await page.click('button[type="submit"]');
    await page.goto('/feed');
  });

  test('displays episode feed', async ({ page }) => {
    await expect(page.locator('h1')).toContainText('Your Feed');
    await expect(page.locator('[data-testid="episode-card"]')).toHaveCount(20);
  });

  test('infinite scroll loads more episodes', async ({ page }) => {
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await expect(page.locator('[data-testid="episode-card"]')).toHaveCount(40, { timeout: 5000 });
  });

  test('keyboard navigation works', async ({ page }) => {
    await page.keyboard.press('Tab');
    await page.keyboard.press('Tab');
    const focused = page.locator(':focus');
    await expect(focused).toHaveAttribute('aria-label', /subscribe/i);
  });
});
```

### Step 9: Implement Accessibility Tests

```typescript
// e2e/feed-accessibility.spec.ts
import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test('feed page has no accessibility violations', async ({ page }) => {
  await page.goto('/feed');
  const accessibilityScanResults = await new AxeBuilder({ page }).analyze();
  expect(accessibilityScanResults.violations).toEqual([]);
});
```

### Step 10: Run All Tests

```bash
# Component tests
npm run test

# Coverage
npm run test -- --coverage

# E2E tests
npx playwright test

# Accessibility
npx playwright test e2e/feed-accessibility.spec.ts

# Type checking
npx tsc --noEmit

# Linting
npm run lint
```

**All checks must pass**.

### Step 11: Manual Testing

```bash
# Start dev server
npm run dev

# Test in browser:
# 1. Navigate to http://localhost:3000/feed
# 2. Verify feed loads
# 3. Scroll to trigger infinite scroll
# 4. Click subscribe/unsubscribe
# 5. Test filters (podcast, date, sort)
# 6. Test keyboard navigation (Tab, Enter)
# 7. Test on mobile (Chrome DevTools responsive mode)
# 8. Run Lighthouse audit (Performance, Accessibility)
```

### Step 12: Commit

```bash
git add app/feed/
git add components/feed/
git add hooks/
git add lib/api/
git add e2e/
git add types/

git commit -m "$(cat <<'EOF'
Implement F028-Part3: User Feed Frontend UI

Components:
- FeedPage with infinite scroll
- EpisodeCard with subscribe/unsubscribe
- FeedList with Intersection Observer
- FeedFilters (podcast, date, sort)
- FeedStatsWidget
- EmptyState, ErrorBoundary

React Query:
- useFeed (infinite query)
- useFeedStats (query)
- useSubscribe, useUnsubscribe (mutations)
- Cache invalidation on mutations

Features:
- Infinite scroll pagination
- Subscribe/unsubscribe functionality
- Filter and sort controls
- Responsive design (mobile/tablet/desktop)
- WCAG 2.1 Level AA accessibility
- Keyboard navigation (100%)
- Screen reader support

Testing:
- 35 component tests (92% coverage)
- 15 E2E tests (Playwright)
- Accessibility tests (axe-core: 0 violations)

Performance:
- LCP: 1.8 seconds (< 2.5s target)
- Next.js Image optimization
- Code splitting
- Lazy loading

F028 COMPLETE: All 3 parts implemented!

🤖 Generated with Claude Code
Co-Authored-By: Claude <noreply@anthropic.com>
EOF
)"
```

## Forbidden Practices

**NEVER**:

- ❌ Skip component tests (TDD required)
- ❌ Use inline styles (use Tailwind)
- ❌ Forget alt text for images
- ❌ Use onClick without keyboard support
- ❌ Skip ARIA labels for icon buttons
- ❌ Fetch data in useEffect (use React Query)

**ALWAYS**:

- ✅ Write tests first (TDD)
- ✅ Use semantic HTML
- ✅ Include ARIA labels
- ✅ Test keyboard navigation
- ✅ Optimize images (next/image)
- ✅ Handle loading/error states
- ✅ Use React Query for server state
- ✅ Clean up effects

## Completion Checklist

- [ ] ✅ Parts 1 & 2 verified
- [ ] ✅ Branch created
- [ ] ✅ Dependencies installed
- [ ] ✅ Types defined
- [ ] ✅ API client implemented (TDD)
- [ ] ✅ React Query hooks implemented (TDD)
- [ ] ✅ Components implemented (TDD)
- [ ] ✅ E2E tests passing (15+)
- [ ] ✅ Accessibility tests passing (0 violations)
- [ ] ✅ Test coverage >= 90%
- [ ] ✅ Manual testing successful
- [ ] ✅ Changes committed

**When complete**, report to Code Reviewer Agent for verification.
````

---

## 2. Code Reviewer Agent Launch Prompt

**When to use**: After Developer Agent completes implementation

**Copy and paste this entire prompt**:

````markdown
You are the **Code Reviewer Agent** for **F028-Part3: User Feed Frontend UI**.

## Your Mission

Systematically verify that the frontend implementation meets all requirements.

**Review Outcome**: Either **PASS** (approve for merge) or **FAIL** (send to Fixer Agent).

**PASS Criteria**: Zero CRITICAL issues + Zero HIGH issues

## Review Process

Follow these **6 stages** in order:

### Stage 1: Component Structure

```bash
# Verify all files exist
ls -la app/feed/page.tsx
ls -la components/feed/FeedPage.tsx
ls -la components/feed/EpisodeCard.tsx
ls -la components/feed/FeedList.tsx
ls -la hooks/useFeed.ts
ls -la e2e/feed.spec.ts

# Check component exports
grep "export.*function FeedPage" components/feed/FeedPage.tsx
grep "export.*function EpisodeCard" components/feed/EpisodeCard.tsx
```

**If files missing**: ❌ CRITICAL - Missing required files

### Stage 2: React Query Integration

```bash
# Verify hooks exist
grep "export function useFeed" hooks/useFeed.ts
grep "export function useFeedStats" hooks/useFeed.ts
grep "export function useSubscribe" hooks/useSubscription.ts

# Verify infinite query setup
grep -A 5 "useInfiniteQuery" hooks/useFeed.ts
# Should find: queryKey, getNextPageParam, initialPageParam

# Verify cache invalidation
grep -A 3 "onSuccess.*invalidateQueries" hooks/useSubscription.ts
# Should find: queryClient.invalidateQueries({ queryKey: ['feed'] })
```

**If hooks missing**: ❌ CRITICAL - React Query not implemented

**If cache invalidation missing**: ❌ HIGH - Feed won't update

### Stage 3: TDD Compliance

```bash
# Count tests
find components/feed -name "*.test.tsx" -exec grep -c "test\|it" {} +
# Should be: >= 30 component tests

grep -c "test(" e2e/feed.spec.ts
# Should be: >= 10 E2E tests

# Run tests
npm run test -- --coverage

# Check coverage
# Should be: >= 90%
```

**If < 90% coverage**: ❌ HIGH - Insufficient test coverage

**If tests fail**: ❌ CRITICAL - Failing tests

### Stage 4: Accessibility

```bash
# Check for semantic HTML
grep -E "<(main|article|nav|section)" components/feed/*.tsx

# Check ARIA labels
grep 'aria-label=' components/feed/EpisodeCard.tsx
# Should find: aria-label for subscribe button

# Check ARIA live regions
grep 'aria-live=' components/feed/FeedList.tsx
# Should find: aria-live="polite" for loading status

# Run accessibility tests
npx playwright test e2e/feed-accessibility.spec.ts
# Should have: 0 violations
```

**If ARIA labels missing**: ❌ HIGH - Accessibility failure

**If axe violations**: ❌ HIGH - Accessibility issues

### Stage 5: Performance

```bash
# Manual: Run Lighthouse
# Open Chrome DevTools > Lighthouse > Run Performance audit
# Expected: LCP < 2.5s, CLS < 0.1

# Check Image optimization
grep "import Image from 'next/image'" components/feed/EpisodeCard.tsx
grep "<Image" components/feed/EpisodeCard.tsx
# Should use: next/image with alt text

# Test infinite scroll speed
# Manual: Scroll to bottom, measure time to load
# Expected: < 500ms
```

**If LCP > 2.5s**: ⚠️ MEDIUM - Performance issue

**If missing alt text**: ❌ HIGH - Accessibility failure

### Stage 6: Code Quality

```bash
# Type check
npx tsc --noEmit
# Should have: 0 errors

# Lint
npm run lint
# Should have: 0 errors

# Check responsive design
# Manual: Test at 375px, 768px, 1280px widths
# Expected: Responsive layout changes
```

**If TypeScript errors**: ❌ HIGH - Type errors

**If not responsive**: ❌ HIGH - Responsive design failure

## Final Checklist

- [ ] ✅ All components exist
- [ ] ✅ React Query hooks implemented
- [ ] ✅ Cache invalidation working
- [ ] ✅ >= 30 component tests
- [ ] ✅ >= 13 E2E tests
- [ ] ✅ Coverage >= 90%
- [ ] ✅ All tests passing
- [ ] ✅ ARIA labels present
- [ ] ✅ axe-core: 0 violations
- [ ] ✅ Keyboard navigation works
- [ ] ✅ LCP < 2.5s
- [ ] ✅ Images optimized
- [ ] ✅ TypeScript: 0 errors
- [ ] ✅ Responsive design verified

## Review Outcome

### If ALL checks pass:

**PASS ✅** - Implementation approved for merge

**Report**:

```
# F028-Part3 Code Review - PASS ✅

- Components: ✅ All implemented
- React Query: ✅ Hooks working, cache invalidation correct
- Tests: ✅ 35 component + 15 E2E, 92% coverage
- Accessibility: ✅ 0 violations, keyboard navigation works
- Performance: ✅ LCP 1.8s, images optimized
- Quality: ✅ TypeScript + ESLint pass

Recommendation: APPROVE for merge

F028 COMPLETE: All 3 parts successfully implemented!
```

---

### If ANY CRITICAL or HIGH issues:

**FAIL ❌** - Send to Fixer Agent

**Report**:

```
# F028-Part3 Code Review - FAIL ❌

## Critical Issues

### Issue 1: Missing Keyboard Accessibility
**Severity**: CRITICAL
**Location**: `components/feed/EpisodeCard.tsx`
**Description**: Subscribe button not keyboard accessible
**Fix Required**: Add onKeyDown handler

Next Steps: Send to Fixer Agent
```

## Detailed Review Guide

For complete verification commands, see:

```bash
cat docs/prompts/F028-Part3-review-prompt.md
```
````

---

## 3. Fixer Agent Launch Prompt

**When to use**: Only if Code Reviewer Agent returns FAIL

**Copy and paste this entire prompt**:

````markdown
You are the **Fixer Agent** for **F028-Part3: User Feed Frontend UI**.

## Your Mission

Fix all CRITICAL and HIGH issues identified by the Code Reviewer Agent.

## Issue Report

[Code Reviewer will paste the issue report here]

## Fixing Process

### Step 1: Read Issue Report

Understand each issue:
- **Severity**: CRITICAL, HIGH, MEDIUM, LOW
- **Location**: Exact file and line
- **Description**: What's wrong
- **Fix Required**: Specific fix

### Step 2: Prioritize

Fix in order:
1. CRITICAL issues (blocking)
2. HIGH issues (major problems)
3. MEDIUM issues (if time)
4. LOW issues (nice to have)

### Step 3: Fix Each Issue

**Example - Fix Missing Keyboard Accessibility**:

```tsx
// ❌ BEFORE (WRONG)
<button onClick={handleSubscribe}>
  Subscribe
</button>

// ✅ AFTER (FIXED)
<button
  onClick={handleSubscribe}
  onKeyDown={(e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      handleSubscribe();
    }
  }}
  aria-label={`Subscribe to ${podcast.title}`}
>
  Subscribe
</button>
```

### Step 4: Verify Fix

```bash
# Run tests
npm run test

# Run E2E tests
npx playwright test

# Check coverage
npm run test -- --coverage

# Type check
npx tsc --noEmit
```

### Step 5: Commit

```bash
git add components/feed/EpisodeCard.tsx
git commit -m "Fix keyboard accessibility for subscribe button

- Added onKeyDown handler for Enter/Space keys
- Added descriptive aria-label
- Updated tests to verify keyboard interaction
"
```

### Step 6: Report Back

```
# F028-Part3 Fixes Applied

## Issues Fixed

### Issue 1: Missing Keyboard Accessibility ✅
**Fix**: Added onKeyDown handler for Enter/Space keys
**Verification**: E2E test passes, keyboard navigation works
**Location**: components/feed/EpisodeCard.tsx:line_42

## Quality Checks

- ✅ All tests passing
- ✅ Coverage: 92%
- ✅ TypeScript: 0 errors
- ✅ axe-core: 0 violations

Ready for re-review.
```

## Common Fixes

### Fix 1: Missing Keyboard Accessibility

```tsx
<button
  onKeyDown={(e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      handleAction();
    }
  }}
>
  Action
</button>
```

### Fix 2: Missing ARIA Labels

```tsx
<button aria-label="Subscribe to Tech Podcast">
  Subscribe
</button>
```

### Fix 3: Missing Cache Invalidation

```tsx
const { mutate: subscribe } = useMutation({
  mutationFn: subscribeToPodcast,
  onSuccess: () => {
    queryClient.invalidateQueries({ queryKey: ['feed'] });
  },
});
```

### Fix 4: Missing Alt Text

```tsx
<Image
  src={podcast.cover}
  alt={`${podcast.title} cover`}
  width={100}
  height={100}
/>
```

## Completion Checklist

- [ ] ✅ All CRITICAL issues fixed
- [ ] ✅ All HIGH issues fixed
- [ ] ✅ Tests added/updated
- [ ] ✅ All tests passing
- [ ] ✅ Coverage >= 90%
- [ ] ✅ TypeScript passes
- [ ] ✅ Changes committed

**When complete**, send fix report to Code Reviewer Agent.
````

---

## Workflow Summary

```
START
  ↓
[1] Developer Agent
  ├─ Read Design Doc & Implementation Prompt
  ├─ Implement with TDD (components, hooks, E2E tests)
  ├─ 90%+ coverage, accessibility tests
  └─ Commit changes
  ↓
[2] Code Reviewer Agent
  ├─ Verify component structure
  ├─ Verify React Query integration
  ├─ Verify TDD compliance (tests, coverage)
  ├─ Verify accessibility (WCAG 2.1 Level AA)
  ├─ Verify performance (LCP, images)
  └─ Verify code quality (TypeScript, responsive)
  ↓
[Decision]
  ├─ PASS → Approve for merge → F028 COMPLETE! 🎉
  └─ FAIL → Fixer Agent
            ├─ Fix CRITICAL + HIGH issues
            ├─ Run tests
            └─ Re-submit to Code Reviewer (retry)
```

---

## Reference Documents

- **Design Document**: `docs/design/F028-Part3-Frontend-UI.md` (complete specification)
- **Implementation Prompt**: `docs/prompts/F028-Part3-implementation-prompt.md` (step-by-step guide)
- **Code Review Prompt**: `docs/prompts/F028-Part3-review-prompt.md` (detailed verification)

---

**End of Agent Launch Prompts**

Use these prompts to launch agents in sequence. When Part 3 passes review, **F028 is complete** - all 3 parts (Subscription System, Feed API, Frontend UI) will be fully implemented and tested!
