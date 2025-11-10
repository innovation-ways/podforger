# F032-Part2 Implementation Prompt: Episode Bookmarking Frontend UI

**Agent Type**: Frontend Developer Agent
**Feature**: F032-Part2 - Episode Bookmarking/Favorites - Frontend UI
**Design Document**: `docs/design/F032-Part2-Frontend-UI.md`
**Estimated Time**: 1-2 days
**Implementation Mode**: TDD (Test-Driven Development)

---

## Instructions for AI Developer Agent

You are an AI Frontend Developer Agent implementing the user-facing UI for episode bookmarking (F032-Part2). You must follow Test-Driven Development (TDD) strictly, use React 19 + Next.js 15, and adhere to PodForger frontend standards.

---

## Prerequisites

Before starting implementation, read these documents completely:

1. **Design Document**: `docs/design/F032-Part2-Frontend-UI.md` (PRIMARY REFERENCE)
2. **Backend API**: `docs/design/F032-Part1-Backend-API.md` (understand API contracts)
3. **Project Guidelines**: `CLAUDE.md` (frontend standards, testing requirements)
4. **Architecture**: `docs/architecture.md` (tech stack, component patterns)

**CRITICAL**: Verify F032-Part1 (Backend API) is complete and deployed before starting Part 2.

---

## Development Workflow: TDD for Frontend

### 🔴 RED Phase
1. Write a failing component/hook test first
2. Test must fail for the right reason
3. Test describes expected behavior

### 🟢 GREEN Phase
1. Write minimal code to pass the test
2. Don't add extra features not covered by test
3. Get to green as quickly as possible

### 🔵 REFACTOR Phase
1. Extract components, improve naming
2. All tests must still pass
3. Optimize performance if needed

---

## Implementation Order (MANDATORY SEQUENCE)

Follow this exact sequence to minimize integration issues:

### Phase 1: API Integration Layer (TDD)

**Step 1.1**: Create API Client Functions
- 🔴 RED: Write test for `bookmarksApi.create()`
  ```typescript
  // frontend/lib/api/bookmarks.test.ts
  import { bookmarksApi } from './bookmarks';
  import { apiClient } from './client';

  jest.mock('./client');

  describe('bookmarksApi', () => {
    test('create should POST to /bookmarks endpoint', async () => {
      const mockResponse = {
        bookmarkId: 123,
        userId: 456,
        episodeId: 789,
        bookmarkedAt: '2025-11-10T14:30:00Z',
      };

      (apiClient.post as jest.Mock).mockResolvedValue({
        data: mockResponse,
      });

      const result = await bookmarksApi.create(789);

      expect(apiClient.post).toHaveBeenCalledWith('/bookmarks', {
        episode_id: 789,
      });
      expect(result).toEqual(mockResponse);
    });
  });
  ```
- 🟢 GREEN: Implement `bookmarksApi` object in `frontend/lib/api/bookmarks.ts`
  - Copy exact implementation from design document
  - All 4 methods: `create`, `delete`, `list`, `checkStatus`
- 🔵 REFACTOR: Add JSDoc comments, improve error handling
- ✅ TEST: Run API client tests

**Target: 8 API client tests**

---

### Phase 2: State Management Hooks (TDD - CRITICAL)

**Step 2.1**: Create `useBookmark` Hook

- 🔴 RED: Write test for initial bookmark status
  ```typescript
  // frontend/hooks/useBookmarks.test.ts
  import { renderHook, waitFor } from '@testing-library/react';
  import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
  import { useBookmark } from './useBookmarks';
  import { bookmarksApi } from '@/lib/api/bookmarks';

  jest.mock('@/lib/api/bookmarks');

  const createWrapper = () => {
    const queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
        mutations: { retry: false },
      },
    });
    return ({ children }) => (
      <QueryClientProvider client={queryClient}>
        {children}
      </QueryClientProvider>
    );
  };

  test('useBookmark returns initial bookmark status', async () => {
    (bookmarksApi.checkStatus as jest.Mock).mockResolvedValue({
      isBookmarked: true,
      bookmarkId: 123,
    });

    const { result } = renderHook(() => useBookmark(789), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isBookmarked).toBe(true);
    });
  });
  ```
- 🟢 GREEN: Implement basic `useBookmark` hook
- 🔴 RED: Write test for `toggleBookmark` (bookmark action)
- 🟢 GREEN: Implement `toggleBookmark` with mutations
- 🔴 RED: Write test for optimistic updates
- 🟢 GREEN: Add optimistic update logic
- 🔴 RED: Write test for error rollback
- 🟢 GREEN: Add error handling and rollback
- 🔵 REFACTOR: Extract mutation logic, improve types
- ✅ TEST: Run hook tests

**Target: 8 tests for `useBookmark`, 5 tests for `useBookmarks`**

---

### Phase 3: BookmarkButton Component (TDD)

**Step 3.1**: Create BookmarkButton Component

- 🔴 RED: Write test for initial render
  ```typescript
  // frontend/components/bookmarks/BookmarkButton.test.tsx
  import { render, screen } from '@testing-library/react';
  import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
  import { BookmarkButton } from './BookmarkButton';

  const createWrapper = () => {
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    return ({ children }) => (
      <QueryClientProvider client={queryClient}>
        {children}
      </QueryClientProvider>
    );
  };

  test('renders with unbookmarked state', () => {
    render(<BookmarkButton episodeId={123} isBookmarked={false} />, {
      wrapper: createWrapper(),
    });

    const button = screen.getByRole('button', { name: /bookmark episode/i });
    expect(button).toBeInTheDocument();
  });
  ```
- 🟢 GREEN: Create basic `BookmarkButton` component
- 🔴 RED: Write test for click interaction
- 🟢 GREEN: Add click handler calling `toggleBookmark`
- 🔴 RED: Write test for optimistic UI update
- 🟢 GREEN: Implement optimistic update (heart fills immediately)
- 🔴 RED: Write test for error state
- 🟢 GREEN: Add error handling and shake animation
- 🔴 RED: Write test for keyboard accessibility
- 🟢 GREEN: Add keyboard support (Enter/Space)
- 🔵 REFACTOR: Extract animations, improve accessibility
- ✅ TEST: Run component tests

**Target: 10 BookmarkButton tests, 85%+ coverage**

---

### Phase 4: Favorites Page (TDD)

**Step 4.1**: Create Favorites Page Component

- 🔴 RED: Write test for loading state
  ```typescript
  // frontend/app/favorites/page.test.tsx
  import { render, screen } from '@testing-library/react';
  import FavoritesPage from './page';
  import { useBookmarks } from '@/hooks/useBookmarks';

  jest.mock('@/hooks/useBookmarks');

  test('renders loading state initially', () => {
    (useBookmarks as jest.Mock).mockReturnValue({
      bookmarks: [],
      isLoading: true,
      error: null,
    });

    render(<FavoritesPage />);

    expect(screen.getByText(/my favorites/i)).toBeInTheDocument();
    // Should show skeleton loaders
    expect(document.querySelectorAll('.skeleton')).toHaveLength(5);
  });
  ```
- 🟢 GREEN: Create basic page with loading skeletons
- 🔴 RED: Write test for rendering bookmarks list
- 🟢 GREEN: Add bookmarks list rendering
- 🔴 RED: Write test for empty state
- 🟢 GREEN: Add empty state illustration and message
- 🔴 RED: Write test for pagination
- 🟢 GREEN: Add pagination with "Load More" button
- 🔴 RED: Write test for error state
- 🟢 GREEN: Add error state with retry button
- 🔵 REFACTOR: Extract sub-components, improve layout
- ✅ TEST: Run page tests

**Target: 8 Favorites page tests, 85%+ coverage**

---

### Phase 5: Integration with Existing Components

**Step 5.1**: Add BookmarkButton to Episode Cards

- 🟢 GREEN: Modify `EpisodeCard` component to include `BookmarkButton`
  - Add bookmark button in top-right corner of card
  - Pass `episodeId` from episode data
  - Size: 'sm', variant: 'icon-only'
- ✅ TEST: Verify bookmark button appears on episode cards
- ✅ TEST: Verify clicking works

**Step 5.2**: Add Favorites Link to Navigation

- 🟢 GREEN: Add "Favorites" link to main navigation
  - Icon: Heart icon
  - Link: `/favorites`
  - Show only when user authenticated
- ✅ TEST: Verify link appears in navigation
- ✅ TEST: Verify link navigates to /favorites

**Step 5.3**: Add BookmarkButton to Episode Detail Page

- 🟢 GREEN: Add bookmark button to episode detail page
  - Position: Near play button
  - Size: 'lg', variant: 'with-text'
  - Shows "Add to Favorites" or "Remove from Favorites"
- ✅ TEST: Verify button appears on detail page
- ✅ TEST: Verify text updates correctly

---

### Phase 6: End-to-End Tests (Playwright)

**Step 6.1**: Create E2E Test Suite

- 🔴 RED: Write E2E test for bookmark flow
  ```typescript
  // frontend/tests/e2e/bookmarks.spec.ts
  import { test, expect } from '@playwright/test';

  test.describe('Bookmark Flow', () => {
    test.beforeEach(async ({ page }) => {
      // Login as test user
      await page.goto('/login');
      await page.fill('[name="email"]', 'test@example.com');
      await page.fill('[name="password"]', 'password');
      await page.click('button[type="submit"]');
      await page.waitForURL('/dashboard');
    });

    test('user can bookmark an episode from episode card', async ({ page }) => {
      // Navigate to episodes page
      await page.goto('/episodes');

      // Find first episode card
      const firstEpisode = page.locator('[data-testid="episode-card"]').first();

      // Click bookmark button (unfilled heart)
      await firstEpisode.locator('button[aria-label="Bookmark episode"]').click();

      // Verify heart is filled
      await expect(
        firstEpisode.locator('button[aria-label="Remove from favorites"]')
      ).toBeVisible();

      // Verify toast notification
      await expect(page.locator('text=Added to Favorites')).toBeVisible();
    });

    test('bookmark persists after page reload', async ({ page }) => {
      // Bookmark an episode
      await page.goto('/episodes');
      const firstEpisode = page.locator('[data-testid="episode-card"]').first();
      const episodeTitle = await firstEpisode.locator('h3').textContent();
      await firstEpisode.locator('button[aria-label="Bookmark episode"]').click();

      // Reload page
      await page.reload();

      // Verify heart is still filled
      const reloadedEpisode = page
        .locator(`[data-testid="episode-card"]:has-text("${episodeTitle}")`)
        .first();
      await expect(
        reloadedEpisode.locator('button[aria-label="Remove from favorites"]')
      ).toBeVisible();
    });
  });
  ```
- 🟢 GREEN: Ensure components have proper test IDs
- 🟢 GREEN: Implement all E2E tests from design document
  - Bookmark flow tests (6 tests)
  - Cross-tab sync tests (2 tests)
  - Error handling tests (3 tests)
- ✅ TEST: Run E2E tests with Playwright

**Target: 11 E2E tests, all passing**

---

### Phase 7: Accessibility & Polish

**Step 7.1**: Accessibility Audit

- ✅ TEST: Keyboard navigation (Tab, Enter, Space)
- ✅ TEST: Screen reader announcements (test with VoiceOver/NVDA)
- ✅ TEST: Color contrast ratios (use axe-core or similar)
- ✅ TEST: Touch target sizes on mobile (min 44x44px)
- ✅ FIX: Any accessibility issues found

**Step 7.2**: Animations & Transitions

- 🟢 GREEN: Add heart fill animation (scale + fade)
- 🟢 GREEN: Add error shake animation
- 🟢 GREEN: Add toast slide-in animation
- ✅ TEST: Verify animations don't cause layout shift
- ✅ TEST: Respect `prefers-reduced-motion` media query

**Step 7.3**: Mobile Responsiveness

- ✅ TEST: Bookmark button on mobile (320px width)
- ✅ TEST: Favorites page on mobile
- ✅ TEST: Touch interactions work correctly
- ✅ FIX: Any layout issues on small screens

---

## Critical Verification Checklist (MUST COMPLETE)

Before marking this implementation as complete, verify ALL items:

### ✅ API Integration Verification

- [ ] API client functions created in `lib/api/bookmarks.ts`
- [ ] All 4 methods implemented: `create`, `delete`, `list`, `checkStatus`
- [ ] TypeScript interfaces match backend schemas
- [ ] 8 API client tests passing
- [ ] Error responses handled correctly

### ✅ State Management Verification

- [ ] `useBookmark` hook created
- [ ] `useBookmarks` hook created
- [ ] Optimistic updates working (instant UI feedback)
- [ ] Query invalidation after mutations
- [ ] Error rollback working (reverts optimistic update)
- [ ] 13 hook tests passing (8 for useBookmark, 5 for useBookmarks)
- [ ] Hook test coverage ≥90%

### ✅ Component Verification

- [ ] `BookmarkButton` component created
- [ ] All variants working: icon-only, with-text
- [ ] All sizes working: sm, md, lg
- [ ] Hover effects working
- [ ] Click animations working
- [ ] Loading state shows pulse animation
- [ ] Error state shows shake animation
- [ ] Keyboard accessible (Enter/Space)
- [ ] Screen reader announcements correct
- [ ] 10 BookmarkButton tests passing
- [ ] Component test coverage ≥85%

### ✅ Favorites Page Verification

- [ ] Favorites page created at `/app/favorites/page.tsx`
- [ ] Loading state shows skeletons
- [ ] Bookmarks list rendered with pagination
- [ ] Empty state shows illustration and message
- [ ] Error state shows retry button
- [ ] Episode count updates correctly
- [ ] "Load More" pagination working
- [ ] 8 Favorites page tests passing
- [ ] Page test coverage ≥85%

### ✅ Integration Verification

- [ ] BookmarkButton added to episode cards
- [ ] BookmarkButton added to episode detail pages
- [ ] Favorites link added to navigation (appears when authenticated)
- [ ] All integrations tested manually
- [ ] No console errors or warnings

### ✅ E2E Test Verification

- [ ] E2E test file created: `tests/e2e/bookmarks.spec.ts`
- [ ] All 11 E2E tests implemented:
  - [ ] 6 bookmark flow tests
  - [ ] 2 cross-tab sync tests
  - [ ] 3 error handling tests
- [ ] All E2E tests passing
- [ ] Tests run reliably (not flaky)

### ✅ Accessibility Verification

- [ ] Keyboard navigation works (Tab, Enter, Space)
- [ ] Screen reader tested (VoiceOver or NVDA)
- [ ] ARIA labels correct
- [ ] Color contrast ≥4.5:1
- [ ] Touch targets ≥44x44px on mobile
- [ ] Focus indicators visible
- [ ] No functionality relying solely on color

### ✅ Polish Verification

- [ ] Animations smooth and delightful
- [ ] Toast notifications working
- [ ] Mobile responsive (tested at 320px, 768px, 1024px)
- [ ] No console errors or warnings
- [ ] Loading states don't block UI
- [ ] Error messages clear and actionable

### ✅ Test Coverage Verification

- [ ] Component tests: ≥85% coverage
- [ ] Hook tests: ≥90% coverage
- [ ] All tests passing (100% pass rate)
- [ ] No skipped tests
- [ ] No flaky tests

---

## Pain Point Mitigations (CRITICAL)

### 🚨 Pain Point 1: Skipping TDD for Components

**MITIGATION**:
- ❌ NEVER write a component before writing its test
- ✅ Write test first, watch it fail, then implement
- ✅ If you wrote component first, DELETE IT and start with tests
- ✅ Use test-driven approach to drive component API design

### 🚨 Pain Point 2: Missing Optimistic Updates

**MITIGATION**:
- ❌ NEVER wait for API response to update UI
- ✅ Update UI immediately on user action (optimistic)
- ✅ Revert optimistic update on API error
- ✅ Test both success and error paths

### 🚨 Pain Point 3: Poor Accessibility

**MITIGATION**:
- ❌ NEVER ship components without keyboard support
- ✅ Add ARIA labels to all interactive elements
- ✅ Test with keyboard (Tab, Enter, Space)
- ✅ Test with screen reader (VoiceOver/NVDA)
- ✅ Ensure color contrast meets WCAG AA

### 🚨 Pain Point 4: Missing Error Handling

**MITIGATION**:
- ❌ NEVER assume API calls will succeed
- ✅ Add try/catch blocks for all mutations
- ✅ Show toast notifications for errors
- ✅ Revert optimistic updates on error
- ✅ Test error paths with failing API calls

### 🚨 Pain Point 5: Flaky E2E Tests

**MITIGATION**:
- ❌ NEVER use hard-coded timeouts (sleep)
- ✅ Use Playwright's auto-waiting (waitFor, waitForURL)
- ✅ Use data-testid for reliable selectors
- ✅ Avoid text-based selectors (use ARIA roles)
- ✅ Run tests multiple times to verify reliability

---

## Test Coverage Requirements

### Minimum Coverage Targets

- **Component Tests**: 85%+ coverage
- **Hook Tests**: 90%+ coverage
- **E2E Tests**: All critical user flows covered
- **Overall**: 85%+ coverage for all new code

### Coverage Report

After implementation, generate coverage report:

```bash
cd frontend

# Component and hook tests
npm run test:coverage

# View coverage report
open coverage/index.html

# E2E tests
npm run test:e2e
```

### Coverage Enforcement

- ❌ DO NOT commit code with coverage <85%
- ✅ If coverage is low, write more tests before continuing
- ✅ Aim for 90%+ coverage on hooks

---

## Common Mistakes to Avoid

### ❌ MISTAKE 1: Implementing Component Before Tests

```typescript
// WRONG: Writing component first
export function BookmarkButton({ episodeId }) {
  // Implementation...
}

// Then writing tests later
test('renders bookmark button', () => {
  // Test...
});
```

### ✅ CORRECT: TDD Approach

```typescript
// Step 1: Write test FIRST (RED)
test('renders bookmark button with unbookmarked state', () => {
  render(<BookmarkButton episodeId={123} isBookmarked={false} />);
  expect(screen.getByRole('button', { name: /bookmark episode/i })).toBeInTheDocument();
});  // Test FAILS - component doesn't exist

// Step 2: Implement minimal component (GREEN)
export function BookmarkButton({ episodeId, isBookmarked }) {
  return <button aria-label="Bookmark episode">Heart</button>;
}  // Test PASSES

// Step 3: Add more tests (RED again)
test('fills heart when bookmarked', () => {
  // Test bookmarked state...
});
```

### ❌ MISTAKE 2: No Optimistic Updates

```typescript
// WRONG: Waiting for API response
const handleClick = async () => {
  const result = await toggleBookmark();  // Wait for API
  setIsBookmarked(result.isBookmarked);   // Then update UI
};
// Result: Slow, unresponsive feeling
```

### ✅ CORRECT: Optimistic Updates

```typescript
// RIGHT: Update UI immediately
const handleClick = async () => {
  // Optimistic update (instant)
  setIsBookmarked(!isBookmarked);

  try {
    await toggleBookmark();  // API call in background
  } catch (error) {
    // Revert on error
    setIsBookmarked(isBookmarked);
    showError();
  }
};
// Result: Instant, responsive feeling
```

### ❌ MISTAKE 3: Missing Keyboard Accessibility

```typescript
// WRONG: Only mouse/touch support
<div onClick={handleBookmark}>
  <Heart />
</div>
```

### ✅ CORRECT: Full Keyboard Support

```typescript
// RIGHT: Proper button with keyboard support
<button
  onClick={handleBookmark}
  aria-label={isBookmarked ? "Remove from favorites" : "Bookmark episode"}
  aria-pressed={isBookmarked}
>
  <Heart aria-hidden="true" />
</button>
// Automatically works with Enter/Space, focus indicators
```

---

## Implementation Report Requirements

When implementation is complete, create a report:

**File**: `docs/reports/F032-Part2-implementation-report.md`

Include:

1. **Summary**:
   - What was implemented
   - Components created
   - Test coverage achieved

2. **Components**:
   - BookmarkButton (features, variants, states)
   - Favorites page (layout, features)
   - Integration points

3. **State Management**:
   - Hooks created
   - Optimistic update strategy
   - Cache invalidation approach

4. **Test Results**:
   - Component test count and coverage
   - Hook test count and coverage
   - E2E test count (all passing)
   - Overall coverage percentage

5. **Accessibility**:
   - Keyboard navigation tested
   - Screen reader tested
   - WCAG AA compliance verified

6. **Challenges & Solutions**:
   - Any issues encountered
   - How they were resolved

7. **Screenshots**:
   - BookmarkButton (unbookmarked, bookmarked states)
   - Favorites page (with bookmarks, empty state)
   - Mobile views

8. **Next Steps**:
   - Ready for code review
   - Ready for merge after review passes

---

## Definition of Done

This implementation is COMPLETE when ALL of the following are true:

- ✅ All 18 component tests pass
- ✅ All 13 hook tests pass
- ✅ All 11 E2E tests pass
- ✅ Component test coverage ≥85%
- ✅ Hook test coverage ≥90%
- ✅ BookmarkButton component fully functional
- ✅ Favorites page fully functional
- ✅ Integration with episode cards/detail pages complete
- ✅ Optimistic UI working correctly
- ✅ Error handling working correctly
- ✅ Keyboard navigation working
- ✅ Screen reader tested
- ✅ Mobile responsive
- ✅ No console errors or warnings
- ✅ Implementation report created

---

## Final Reminders

### CRITICAL RULES

1. **TDD is MANDATORY**: Write tests BEFORE components/hooks
2. **Optimistic UI Required**: Instant feedback, revert on error
3. **Accessibility Required**: Keyboard + screen reader support
4. **Test Coverage**: 85%+ components, 90%+ hooks
5. **E2E Tests**: Cover all critical user flows
6. **Mobile Support**: Test on small screens (320px+)
7. **No Console Errors**: Clean console in production

### SUCCESS CRITERIA

This implementation succeeds when:
- All tests pass with ≥85% coverage
- Optimistic UI provides instant feedback
- Keyboard and screen reader accessible
- Mobile responsive on all screen sizes
- No console errors or warnings
- Ready for code review (Part 2 complete)
- Backend API integration working correctly

---

**Good luck with implementation! Follow TDD strictly and create a delightful user experience!**

---

**Document End - F032-Part2 Implementation Prompt**
