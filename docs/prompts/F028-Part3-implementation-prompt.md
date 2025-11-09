# F028-Part3: Frontend UI Implementation Prompt

**Feature**: F028-Part3 - User Feed Frontend UI
**Part**: 3 of 3 (depends on Parts 1 & 2)
**Prompt Type**: Developer Agent Implementation Guide
**Status**: Ready for Implementation
**Created**: 2025-11-09

---

## ⚠️ CRITICAL: Prerequisites

**STOP** if Parts 1 & 2 are not complete:

```bash
# Verify Part 1 (Subscription API)
curl -X GET http://localhost:8000/api/v1/subscriptions \
  -H "Authorization: Bearer <token>"

# Verify Part 2 (Feed API)
curl -X GET http://localhost:8000/api/v1/users/me/feed \
  -H "Authorization: Bearer <token>"

# If either API returns 404, implement those parts first
```

**Parts 1 & 2 MUST be complete before starting Part 3**.

---

## 1. Overview

You are implementing **Part 3** of the User Feed feature: the **Frontend UI** that allows users to browse their personalized podcast feed with infinite scroll, filters, and subscription management.

### 1.1 What You're Building

- **Feed Page** (`/feed`): Main feed UI with episode list
- **Infinite Scroll**: Automatic pagination with Intersection Observer
- **Filters**: Podcast, date range, sort by controls
- **Subscribe/Unsubscribe Buttons**: Toggle subscription status
- **Stats Widget**: Display feed statistics
- **Responsive Design**: Mobile, tablet, desktop optimized
- **Accessibility**: WCAG 2.1 Level AA compliance
- **E2E Tests**: Playwright test suite

### 1.2 Success Criteria

- ✅ Feed page loads in < 2 seconds (LCP)
- ✅ 90%+ component test coverage
- ✅ All E2E tests passing
- ✅ WCAG 2.1 Level AA compliance
- ✅ Mobile responsive (320px+)
- ✅ Infinite scroll works smoothly

---

## 2. TDD Workflow: Test-Driven Development

### 2.1 Frontend TDD Cycle

```
🔴 RED    → Write failing component test
🟢 GREEN  → Implement component to pass test
🔵 REFACTOR → Clean up code (tests still pass)
```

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

// 🔵 REFACTOR: Add styling and structure
export function EpisodeCard({ episode }) {
  return (
    <article className="bg-white rounded-lg p-4">
      <h3>{episode.episodeTitle}</h3>
    </article>
  );
}
// Tests still PASS
```

---

## 3. Implementation Steps

### Step 1: Create Branch and Setup

```bash
# Create feature branch
git checkout -b feature/f028-part3-frontend-ui

# Install dependencies (if needed)
npm install @tanstack/react-query
npm install date-fns
npm install @testing-library/react @testing-library/user-event
npm install -D @playwright/test
npm install -D @axe-core/playwright

# Create directory structure
mkdir -p app/feed
mkdir -p components/feed
mkdir -p hooks
mkdir -p lib/api
mkdir -p e2e
```

### Step 2: Implement TypeScript Types

**🔴 RED**: No tests needed for types (static checking)

**🟢 GREEN**: Create types

```typescript
// types/feed.ts

export interface Episode {
  episodeId: number;
  episodeTitle: string;
  episodeDescription: string;
  publishedAt: string;
  durationSeconds: number;
  episodeStatus: string;
  podcast: {
    podcastId: number;
    podcastTitle: string;
    podcastCover: string | null;
  };
  subscribedAt: string;
}

export interface FeedResponse {
  episodes: Episode[];
  totalCount: number;
  hasMore: boolean;
  nextOffset: number | null;
}

export interface FeedStats {
  totalEpisodes: number;
  subscribedPodcasts: number;
  latestEpisodeDate: string | null;
  episodesToday: number;
  episodesThisWeek: number;
}

export interface FeedFilters {
  podcastId?: number | null;
  startDate?: string | null;
  endDate?: string | null;
  sortBy: 'newest' | 'oldest' | 'podcast_name';
}
```

### Step 3: Implement API Client (TDD)

**🔴 RED**: Write API client tests first

```typescript
// lib/api/feedApi.test.ts

import { describe, test, expect, beforeAll, afterAll } from 'vitest';
import { server } from '@/tests/mocks/server';
import { http, HttpResponse } from 'msw';
import { fetchFeed, fetchFeedStats } from './feedApi';

describe('Feed API', () => {
  beforeAll(() => server.listen());
  afterAll(() => server.close());

  test('fetchFeed returns episodes', async () => {
    const result = await fetchFeed({ sortBy: 'newest' });

    expect(result.episodes).toHaveLength(20);
    expect(result.totalCount).toBe(150);
    expect(result.hasMore).toBe(true);
  });

  test('fetchFeed includes query parameters', async () => {
    let requestUrl = '';

    server.use(
      http.get('*/users/me/feed', ({ request }) => {
        requestUrl = request.url;
        return HttpResponse.json({ episodes: [], totalCount: 0 });
      })
    );

    await fetchFeed({ sortBy: 'oldest', podcastId: 123, limit: 10 });

    expect(requestUrl).toContain('sort_by=oldest');
    expect(requestUrl).toContain('podcast_id=123');
    expect(requestUrl).toContain('limit=10');
  });

  test('fetchFeedStats returns stats', async () => {
    const stats = await fetchFeedStats();

    expect(stats.totalEpisodes).toBe(150);
    expect(stats.subscribedPodcasts).toBe(12);
  });
});
```

**🟢 GREEN**: Implement API client

```typescript
// lib/api/feedApi.ts

import { apiClient } from './client';
import type { FeedResponse, FeedStats, FeedFilters } from '@/types/feed';

export async function fetchFeed(filters: FeedFilters & { offset?: number; limit?: number }): Promise<FeedResponse> {
  const params = new URLSearchParams();

  if (filters.podcastId) params.append('podcast_id', filters.podcastId.toString());
  if (filters.startDate) params.append('start_date', filters.startDate);
  if (filters.endDate) params.append('end_date', filters.endDate);
  params.append('sort_by', filters.sortBy);
  params.append('limit', (filters.limit || 20).toString());
  params.append('offset', (filters.offset || 0).toString());

  const response = await apiClient.get<FeedResponse>(`/users/me/feed?${params}`);
  return response.data;
}

export async function fetchFeedStats(): Promise<FeedStats> {
  const response = await apiClient.get<FeedStats>('/users/me/feed/stats');
  return response.data;
}
```

**Verify**: Tests pass

```bash
npm run test -- lib/api/feedApi.test.ts
```

### Step 4: Implement React Query Hooks (TDD)

**🔴 RED**: Write hook tests first

```typescript
// hooks/useFeed.test.ts

import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useFeed } from './useFeed';
import { ReactNode } from 'react';

const createWrapper = () => {
  const queryClient = new QueryClient();
  return ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
};

test('useFeed fetches feed data', async () => {
  const { result } = renderHook(() => useFeed({ sortBy: 'newest' }), {
    wrapper: createWrapper(),
  });

  await waitFor(() => expect(result.current.isSuccess).toBe(true));

  expect(result.current.data).toBeDefined();
  expect(result.current.data.pages[0].episodes).toHaveLength(20);
});

test('useFeed supports pagination', async () => {
  const { result } = renderHook(() => useFeed({ sortBy: 'newest' }), {
    wrapper: createWrapper(),
  });

  await waitFor(() => expect(result.current.isSuccess).toBe(true));

  result.current.fetchNextPage();

  await waitFor(() => expect(result.current.data.pages).toHaveLength(2));
});
```

**🟢 GREEN**: Implement hooks

```typescript
// hooks/useFeed.ts

import { useInfiniteQuery, useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { fetchFeed, fetchFeedStats } from '@/lib/api/feedApi';
import { subscribeToPodcast, unsubscribeFromPodcast } from '@/lib/api/subscriptionApi';
import type { FeedFilters } from '@/types/feed';

export function useFeed(filters: FeedFilters) {
  return useInfiniteQuery({
    queryKey: ['feed', filters],
    queryFn: ({ pageParam = 0 }) => fetchFeed({ ...filters, offset: pageParam }),
    getNextPageParam: (lastPage) => lastPage.nextOffset ?? undefined,
    initialPageParam: 0,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

export function useFeedStats() {
  return useQuery({
    queryKey: ['feed', 'stats'],
    queryFn: fetchFeedStats,
    staleTime: 10 * 60 * 1000, // 10 minutes
  });
}

export function useSubscribe() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: subscribeToPodcast,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['feed'] });
    },
  });
}

export function useUnsubscribe() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: unsubscribeFromPodcast,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['feed'] });
    },
  });
}
```

### Step 5: Implement EpisodeCard Component (TDD)

**🔴 RED**: Write component tests first

```typescript
// components/feed/EpisodeCard.test.tsx

import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { EpisodeCard } from './EpisodeCard';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

const mockEpisode = {
  episodeId: 123,
  episodeTitle: 'Test Episode',
  episodeDescription: 'Test description',
  publishedAt: '2025-11-09T09:00:00Z',
  durationSeconds: 900,
  episodeStatus: 'completed',
  podcast: {
    podcastId: 45,
    podcastTitle: 'Test Podcast',
    podcastCover: 'https://example.com/cover.jpg',
  },
  subscribedAt: '2025-11-01T10:00:00Z',
};

const wrapper = ({ children }) => {
  const queryClient = new QueryClient();
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
};

test('renders episode title and podcast name', () => {
  render(<EpisodeCard episode={mockEpisode} />, { wrapper });

  expect(screen.getByText('Test Episode')).toBeInTheDocument();
  expect(screen.getByText('Test Podcast')).toBeInTheDocument();
});

test('displays formatted publish date', () => {
  render(<EpisodeCard episode={mockEpisode} />, { wrapper });

  expect(screen.getByText(/ago/)).toBeInTheDocument();
});

test('has accessible subscribe button', () => {
  render(<EpisodeCard episode={mockEpisode} />, { wrapper });

  const button = screen.getByRole('button', { name: /subscribe/i });
  expect(button).toHaveAttribute('aria-label', expect.stringContaining('Subscribe to Test Podcast'));
});

test('subscribe button is keyboard accessible', async () => {
  const user = userEvent.setup();
  render(<EpisodeCard episode={mockEpisode} />, { wrapper });

  const button = screen.getByRole('button', { name: /subscribe/i });

  await user.tab();
  // Verify focus (implementation-specific)
});
```

**🟢 GREEN**: Implement EpisodeCard

Refer to **Design Document Section 13.2** for complete implementation.

**Key Points**:
1. Use Next.js `Image` component for optimization
2. Format dates with `date-fns`
3. Subscribe/unsubscribe with hooks
4. Accessible ARIA labels
5. Responsive layout with Tailwind

**Verify**: Component tests pass

```bash
npm run test -- components/feed/EpisodeCard.test.tsx
```

### Step 6: Implement FeedList with Infinite Scroll (TDD)

**🔴 RED**: Write tests first

```typescript
// components/feed/FeedList.test.tsx

import { render, screen } from '@testing-library/react';
import { FeedList } from './FeedList';

const mockEpisodes = [
  { episodeId: 1, episodeTitle: 'Episode 1', /* ... */ },
  { episodeId: 2, episodeTitle: 'Episode 2', /* ... */ },
];

test('renders all episodes', () => {
  render(
    <FeedList
      episodes={mockEpisodes}
      hasNextPage={false}
      isFetchingNextPage={false}
      fetchNextPage={vi.fn()}
    />
  );

  expect(screen.getByText('Episode 1')).toBeInTheDocument();
  expect(screen.getByText('Episode 2')).toBeInTheDocument();
});

test('shows loading indicator when fetching', () => {
  render(
    <FeedList
      episodes={mockEpisodes}
      hasNextPage={true}
      isFetchingNextPage={true}
      fetchNextPage={vi.fn()}
    />
  );

  expect(screen.getByRole('status')).toBeInTheDocument();
});

test('shows end-of-feed message when no more pages', () => {
  render(
    <FeedList
      episodes={mockEpisodes}
      hasNextPage={false}
      isFetchingNextPage={false}
      fetchNextPage={vi.fn()}
    />
  );

  expect(screen.getByText(/reached the end/i)).toBeInTheDocument();
});
```

**🟢 GREEN**: Implement FeedList

Refer to **Design Document Section 13.3** for complete implementation.

**Key Points**:
1. Use Intersection Observer for infinite scroll
2. ARIA live region for loading announcements
3. Grid layout with responsive columns
4. Loading skeletons

### Step 7: Implement FeedPage (TDD)

**🔴 RED**: Write integration tests first

```typescript
// app/feed/FeedPage.test.tsx

import { render, screen } from '@testing-library/react';
import { FeedPage } from './FeedPage';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

test('renders feed header', async () => {
  render(<FeedPage />);

  expect(screen.getByRole('heading', { name: /your feed/i })).toBeInTheDocument();
});

test('shows empty state when no subscriptions', async () => {
  // Mock empty feed response
  render(<FeedPage />);

  expect(await screen.findByText(/no podcasts yet/i)).toBeInTheDocument();
});

test('renders episode cards when feed has data', async () => {
  // Mock feed response with episodes
  render(<FeedPage />);

  expect(await screen.findByTestId('episode-card')).toBeInTheDocument();
});
```

**🟢 GREEN**: Implement FeedPage

Refer to **Design Document Section 13.1** for complete implementation.

**Key Points**:
1. Protected route with authentication
2. React Query for data fetching
3. Filter state management
4. Error boundary wrapper
5. Responsive layout

### Step 8: Implement E2E Tests (Playwright)

**Create E2E tests**:

```typescript
// e2e/feed.spec.ts

import { test, expect } from '@playwright/test';

test.describe('Feed Page', () => {
  test.beforeEach(async ({ page }) => {
    // Login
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

    await expect(page.locator('[data-testid="episode-card"]')).toHaveCount(40, {
      timeout: 5000,
    });
  });

  test('subscribe button toggles subscription', async ({ page }) => {
    const subscribeButton = page.locator('[data-testid="subscribe-button"]').first();

    await expect(subscribeButton).toContainText('Subscribe');

    await subscribeButton.click();

    await expect(subscribeButton).toContainText('Unsubscribe');
  });

  test('keyboard navigation works', async ({ page }) => {
    await page.keyboard.press('Tab');
    await page.keyboard.press('Tab');

    const focusedElement = page.locator(':focus');
    await expect(focusedElement).toHaveAttribute('aria-label', /subscribe/i);

    await page.keyboard.press('Enter');

    await expect(focusedElement).toContainText('Unsubscribe');
  });
});
```

**Run E2E tests**:

```bash
npx playwright test e2e/feed.spec.ts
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

test('all interactive elements are keyboard accessible', async ({ page }) => {
  await page.goto('/feed');

  const focusableElements = await page.locator('button, a, input, select').count();

  for (let i = 0; i < Math.min(focusableElements, 10); i++) {
    await page.keyboard.press('Tab');
    const focused = await page.locator(':focus').count();
    expect(focused).toBeGreaterThan(0);
  }
});
```

### Step 10: Run All Tests and Quality Checks

```bash
# Run component tests
npm run test

# Check coverage
npm run test -- --coverage

# Run E2E tests
npx playwright test

# Accessibility tests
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
# 4. Click subscribe/unsubscribe buttons
# 5. Test filters (podcast, date, sort)
# 6. Test on mobile (Chrome DevTools responsive mode)
# 7. Test keyboard navigation (Tab, Enter, Escape)
# 8. Test with screen reader (NVDA, JAWS, or VoiceOver)
```

### Step 12: Commit Changes

```bash
git add app/feed/
git add components/feed/
git add hooks/
git add lib/api/
git add e2e/
git add types/

git commit -m "$(cat <<'EOF'
Implement F028-Part3: User Feed Frontend UI

UI Components:
- FeedPage with feed list and infinite scroll
- EpisodeCard component with subscribe/unsubscribe
- FeedList with Intersection Observer pagination
- FeedFilters for podcast, date, sort filtering
- FeedStatsWidget displaying feed statistics
- EmptyState for no subscriptions
- Error boundaries and loading states

State Management:
- React Query hooks: useFeed, useFeedStats
- Subscription mutations: useSubscribe, useUnsubscribe
- Infinite query with automatic pagination
- Cache invalidation on subscription changes

Features:
- Infinite scroll with smooth loading
- Subscribe/unsubscribe functionality
- Filter by podcast, date range
- Sort by newest, oldest, podcast name
- Responsive design (mobile/tablet/desktop)
- WCAG 2.1 Level AA accessibility
- Keyboard navigation support
- Screen reader announcements

Testing:
- 90%+ component test coverage
- 15+ E2E tests with Playwright
- Accessibility tests with axe-core
- Keyboard navigation tests
- Visual regression tests

Performance:
- Image optimization with Next.js Image
- Code splitting with dynamic imports
- Lazy loading for images
- Feed page LCP < 2 seconds
- Infinite scroll loads in < 500ms

Accessibility:
- Semantic HTML (main, article, button)
- ARIA labels for icon buttons
- ARIA live regions for dynamic content
- Focus indicators (2px outline)
- Color contrast >= 4.5:1
- Keyboard accessible (100%)

Dependencies on Parts 1 & 2:
- Part 1: Subscribe/unsubscribe API
- Part 2: Feed API (/users/me/feed, /users/me/feed/stats)

Next Steps:
- F028 complete! All 3 parts implemented and tested

🤖 Generated with Claude Code (https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>
EOF
)"
```

---

## 4. Critical Requirements Checklist

### ✅ Components

- [ ] FeedPage component with routing
- [ ] EpisodeCard component
- [ ] FeedList with infinite scroll
- [ ] FeedFilters (podcast, date, sort)
- [ ] FeedStatsWidget
- [ ] EmptyState
- [ ] Error boundaries
- [ ] Loading skeletons

### ✅ React Query Hooks

- [ ] useFeed (infinite query)
- [ ] useFeedStats (query)
- [ ] useSubscribe (mutation)
- [ ] useUnsubscribe (mutation)
- [ ] Cache invalidation on mutations

### ✅ API Integration

- [ ] fetchFeed with query parameters
- [ ] fetchFeedStats
- [ ] subscribeToPodcast
- [ ] unsubscribeFromPodcast
- [ ] Error handling

### ✅ Accessibility

- [ ] WCAG 2.1 Level AA compliance
- [ ] Keyboard navigation (100%)
- [ ] ARIA labels and roles
- [ ] Focus indicators (2px outline)
- [ ] Screen reader support
- [ ] Color contrast >= 4.5:1

### ✅ Testing

- [ ] 90%+ component test coverage
- [ ] 15+ E2E tests (Playwright)
- [ ] Accessibility tests (axe-core)
- [ ] Keyboard navigation tests
- [ ] All tests passing

### ✅ Performance

- [ ] LCP < 2 seconds
- [ ] Image optimization (Next.js Image)
- [ ] Code splitting
- [ ] Lazy loading
- [ ] Infinite scroll < 500ms

### ✅ Responsive Design

- [ ] Mobile (320px - 768px)
- [ ] Tablet (768px - 1024px)
- [ ] Desktop (1024px+)
- [ ] Touch targets >= 44px

---

## 5. Common Pitfalls and Solutions

### ❌ Pitfall 1: Infinite Scroll Triggering Too Early/Late

**Symptom**: Next page loads before scrolling to bottom, or doesn't load at all

**Solution**: Adjust Intersection Observer threshold

```tsx
const isLoadMoreVisible = useIntersectionObserver(loadMoreRef, {
  threshold: 0.5, // Trigger when 50% visible
  rootMargin: '100px', // Load 100px before reaching element
});
```

---

### ❌ Pitfall 2: Memory Leaks in Intersection Observer

**Symptom**: Performance degrades over time

**Solution**: Clean up observer in useEffect

```tsx
useEffect(() => {
  const observer = new IntersectionObserver(/* ... */);

  if (ref.current) {
    observer.observe(ref.current);
  }

  return () => observer.disconnect(); // CRITICAL: Clean up
}, [ref]);
```

---

### ❌ Pitfall 3: Missing Focus Management

**Symptom**: Focus lost after loading more episodes

**Solution**: Maintain focus position

```tsx
useEffect(() => {
  if (!isFetchingNextPage && previouslyFetchingRef.current) {
    // Focus was on load button, maintain it
    loadMoreRef.current?.focus();
  }
  previouslyFetchingRef.current = isFetchingNextPage;
}, [isFetchingNextPage]);
```

---

### ❌ Pitfall 4: Poor Accessibility on Dynamic Content

**Symptom**: Screen readers don't announce new episodes

**Solution**: Use ARIA live regions

```tsx
<div role="status" aria-live="polite" aria-atomic="true" className="sr-only">
  {isFetchingNextPage && 'Loading more episodes'}
</div>
```

---

## 6. Forbidden Practices

**NEVER**:

- ❌ Skip component tests (TDD required)
- ❌ Use inline styles (use Tailwind)
- ❌ Forget alt text for images
- ❌ Use onClick without keyboard support
- ❌ Skip ARIA labels for icon buttons
- ❌ Hard-code API URLs (use env vars)
- ❌ Fetch data in useEffect (use React Query)
- ❌ Mutate state directly (immutable updates)

**ALWAYS**:

- ✅ Write tests first (TDD)
- ✅ Use semantic HTML
- ✅ Include ARIA labels
- ✅ Test keyboard navigation
- ✅ Optimize images (Next.js Image)
- ✅ Handle loading and error states
- ✅ Use React Query for server state
- ✅ Clean up effects (return cleanup function)

---

## 7. Acceptance Criteria

### Functional

- ✅ Feed page displays episodes from subscribed podcasts
- ✅ Infinite scroll loads next page automatically
- ✅ Filters work (podcast, date, sort)
- ✅ Subscribe/unsubscribe buttons toggle subscription
- ✅ Stats widget displays accurate counts
- ✅ Empty state shown when no subscriptions

### Performance

- ✅ Feed page LCP < 2 seconds
- ✅ Infinite scroll loads in < 500ms
- ✅ Images lazy-loaded
- ✅ No layout shift (CLS < 0.1)

### Accessibility

- ✅ WCAG 2.1 Level AA compliance
- ✅ 100% keyboard navigation
- ✅ Screen reader support
- ✅ Focus indicators visible
- ✅ Color contrast meets standards

### Testing

- ✅ 90%+ coverage
- ✅ All E2E tests pass
- ✅ Accessibility tests pass
- ✅ All component tests pass

---

## 8. Questions?

If you encounter issues:

1. **Check Design Document**: Section 13 has complete code examples
2. **Review Part 2 API**: Ensure feed API is working
3. **Test API Manually**: Use curl/Postman to verify endpoints
4. **Check Browser Console**: Look for error messages
5. **Use React DevTools**: Inspect component state and props

---

**End of Implementation Prompt**

Follow this prompt step-by-step using TDD workflow. After implementation is complete, proceed to Code Review Prompt for systematic verification.
