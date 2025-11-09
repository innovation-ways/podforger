# F028-Part3: Frontend UI Integration

**Feature ID**: F028-Part3
**Feature Name**: User Feed Frontend UI
**Part**: 3 of 3 (depends on Parts 1 & 2)
**Status**: Design Complete, Implementation Pending
**Created**: 2025-11-09
**Last Updated**: 2025-11-09
**Owner**: AI Development Team

---

## Table of Contents

1. [Overview](#1-overview)
2. [Dependencies](#2-dependencies)
3. [Component Architecture](#3-component-architecture)
4. [User Interface Design](#4-user-interface-design)
5. [State Management](#5-state-management)
6. [API Integration](#6-api-integration)
7. [Routing & Navigation](#7-routing--navigation)
8. [Accessibility](#8-accessibility)
9. [Performance Optimization](#9-performance-optimization)
10. [Testing Requirements](#10-testing-requirements)
11. [Error Handling](#11-error-handling)
12. [Responsive Design](#12-responsive-design)
13. [Code Examples](#13-code-examples)
14. [Integration Points](#14-integration-points)
15. [Acceptance Criteria](#15-acceptance-criteria)

---

## 1. Overview

### 1.1 Purpose

Part 3 implements the **Frontend UI** for the User Feed feature, providing users with a modern, accessible, and performant interface to browse episodes from their subscribed podcasts.

### 1.2 Scope

**In Scope**:
- Feed page component (`/feed`) with episode list
- Infinite scroll pagination
- Filter and sort controls
- Subscribe/unsubscribe buttons on podcast cards
- Stats widget showing feed statistics
- Responsive design (mobile, tablet, desktop)
- Accessibility compliance (WCAG 2.1 Level AA)
- E2E tests with Playwright
- Loading states, skeletons, error boundaries

**Out of Scope**:
- Audio player (separate feature)
- Download functionality (separate feature)
- Read/unread tracking (future feature)
- Personalized recommendations (future feature)

### 1.3 Success Metrics

- Feed page loads in < 2 seconds (LCP)
- Infinite scroll loads next page in < 500ms
- 100% keyboard navigation support
- WCAG 2.1 Level AA compliance
- 90%+ test coverage for components
- Mobile responsiveness verified on 5+ devices
- All E2E tests passing

---

## 2. Dependencies

### 2.1 Required Implementations

**CRITICAL**: Part 3 **depends on Parts 1 & 2** being fully implemented:

- ✅ Part 1: Subscription system (subscribe/unsubscribe API)
- ✅ Part 2: Feed API (`/users/me/feed`, `/users/me/feed/stats`)

### 2.2 Technology Stack

| Technology | Version | Purpose |
|------------|---------|---------|
| Next.js | 15.x | React framework with App Router |
| React | 19.x | UI library |
| TypeScript | 5.x | Type safety |
| Tailwind CSS | 3.x | Utility-first styling |
| React Query (TanStack Query) | 5.x | Server state management |
| React Hook Form | 7.x | Form handling (filters) |
| Playwright | 1.40+ | E2E testing |
| Vitest | 1.x | Unit testing |
| React Testing Library | 14.x | Component testing |

### 2.3 API Endpoints (from Parts 1 & 2)

**From Part 1**:
- `POST /api/v1/subscriptions` - Subscribe to podcast
- `DELETE /api/v1/subscriptions/{podcast_id}` - Unsubscribe
- `GET /api/v1/subscriptions` - List user subscriptions

**From Part 2**:
- `GET /api/v1/users/me/feed` - Get episode feed (with pagination, filters)
- `GET /api/v1/users/me/feed/stats` - Get feed statistics

---

## 3. Component Architecture

### 3.1 Component Hierarchy

```
app/
└── feed/
    └── page.tsx                    # Feed page route (Server Component)
        ├── FeedPage                # Client component wrapper
        │   ├── FeedHeader          # Header with title + stats
        │   │   └── FeedStatsWidget # Stats display
        │   ├── FeedFilters         # Filter and sort controls
        │   │   ├── PodcastFilter   # Dropdown: All podcasts / Specific
        │   │   ├── DateRangeFilter # Date range picker
        │   │   └── SortBySelect    # Sort: newest, oldest, podcast
        │   ├── FeedList            # Episode list with infinite scroll
        │   │   ├── EpisodeCard     # Single episode card (repeated)
        │   │   │   ├── PodcastInfo # Podcast title, cover image
        │   │   │   ├── EpisodeInfo # Title, description, date
        │   │   │   └── EpisodeActions # Play, subscribe/unsubscribe
        │   │   ├── LoadingSpinner  # Loading indicator
        │   │   └── EndOfFeedMessage # "You've reached the end"
        │   └── ErrorBoundary       # Error handling
        └── EmptyState              # No subscriptions message
```

### 3.2 Component Responsibilities

**FeedPage** (Client Component):
- Manages feed state (React Query)
- Handles pagination (infinite scroll)
- Manages filters and sorting
- Error boundary wrapper

**FeedHeader**:
- Displays page title
- Shows feed statistics widget
- Responsive layout

**FeedStatsWidget**:
- Fetches and displays stats from API
- Shows: total episodes, subscribed podcasts, latest episode date
- Updates when subscriptions change

**FeedFilters**:
- Podcast filter dropdown
- Date range picker
- Sort by selector
- Triggers feed refetch on filter changes

**FeedList**:
- Renders episode cards
- Infinite scroll with Intersection Observer
- Loading states and skeletons
- End-of-feed message

**EpisodeCard**:
- Displays episode metadata
- Subscribe/unsubscribe button
- Play button (future integration)
- Responsive card layout

---

## 4. User Interface Design

### 4.1 Feed Page Layout (Desktop)

```
┌─────────────────────────────────────────────────────────────┐
│ Header: Your Feed                            [Stats Widget] │
├─────────────────────────────────────────────────────────────┤
│ Filters:                                                    │
│ [All Podcasts ▼]  [Date Range ▼]  [Sort: Newest ▼]        │
├─────────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ [Cover]  Episode Title                     Nov 9, 2025  │ │
│ │          Podcast Name                                    │ │
│ │          Episode description preview...                  │ │
│ │          [Play] [Subscribe/Unsubscribe]   15 min       │ │
│ └─────────────────────────────────────────────────────────┘ │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ [Cover]  Another Episode                   Nov 8, 2025  │ │
│ │          ... (repeat)                                    │ │
│ └─────────────────────────────────────────────────────────┘ │
│ ... (more episodes)                                         │
│ [Loading more...]                                           │
└─────────────────────────────────────────────────────────────┘
```

### 4.2 Feed Page Layout (Mobile)

```
┌─────────────────────┐
│ Your Feed           │
│ [Stats Widget]      │
├─────────────────────┤
│ Filters:            │
│ [All Podcasts ▼]   │
│ [Date Range ▼]     │
│ [Sort: Newest ▼]   │
├─────────────────────┤
│ ┌─────────────────┐ │
│ │ [Cover]         │ │
│ │ Episode Title   │ │
│ │ Podcast Name    │ │
│ │ Nov 9, 2025     │ │
│ │ Description...  │ │
│ │ [Play] [Sub]    │ │
│ └─────────────────┘ │
│ ┌─────────────────┐ │
│ │ ... (repeat)    │ │
│ └─────────────────┘ │
│ [Loading more...]  │
└─────────────────────┘
```

### 4.3 Stats Widget Design

```
┌──────────────────────────────────────────┐
│ Your Feed Stats                          │
├──────────────────────────────────────────┤
│ 🎧 150 Episodes       📻 12 Podcasts    │
│ 📅 Latest: Nov 9, 2025                   │
│ 📊 Today: 5           This Week: 42      │
└──────────────────────────────────────────┘
```

### 4.4 Empty State Design

```
┌─────────────────────────────────────────┐
│           🎙️                            │
│      No Podcasts Yet!                   │
│                                         │
│ Subscribe to podcasts to see new       │
│ episodes in your feed.                  │
│                                         │
│      [Browse Podcasts]                  │
└─────────────────────────────────────────┘
```

### 4.5 Color Scheme & Styling

**Tailwind CSS Classes**:

```typescript
const styles = {
  page: "min-h-screen bg-gray-50 dark:bg-gray-900",
  header: "bg-white dark:bg-gray-800 shadow-sm p-6",
  filters: "bg-white dark:bg-gray-800 p-4 mb-4 rounded-lg shadow",
  episodeCard: "bg-white dark:bg-gray-800 rounded-lg shadow-md p-4 mb-4 hover:shadow-lg transition-shadow",
  statsWidget: "bg-blue-50 dark:bg-blue-900 rounded-lg p-4 border border-blue-200 dark:border-blue-700",
};
```

**Accessibility Colors**:
- Contrast ratio: >= 4.5:1 for normal text
- Contrast ratio: >= 3:1 for large text
- Focus indicators: 2px solid blue outline

---

## 5. State Management

### 5.1 Server State (React Query)

**Feed Data**:

```typescript
// hooks/useFeed.ts
import { useInfiniteQuery } from '@tanstack/react-query';

export function useFeed(filters: FeedFilters) {
  return useInfiniteQuery({
    queryKey: ['feed', filters],
    queryFn: ({ pageParam = 0 }) => fetchFeed({ ...filters, offset: pageParam }),
    getNextPageParam: (lastPage) => lastPage.nextOffset ?? undefined,
    staleTime: 5 * 60 * 1000, // 5 minutes (matches backend cache TTL)
  });
}
```

**Feed Stats**:

```typescript
// hooks/useFeedStats.ts
import { useQuery } from '@tanstack/react-query';

export function useFeedStats() {
  return useQuery({
    queryKey: ['feed', 'stats'],
    queryFn: fetchFeedStats,
    staleTime: 10 * 60 * 1000, // 10 minutes
  });
}
```

**Subscription Mutations**:

```typescript
// hooks/useSubscription.ts
import { useMutation, useQueryClient } from '@tanstack/react-query';

export function useSubscribe() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (podcastId: number) => subscribeToPodcast(podcastId),
    onSuccess: () => {
      // Invalidate feed queries to refetch
      queryClient.invalidateQueries({ queryKey: ['feed'] });
    },
  });
}

export function useUnsubscribe() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (podcastId: number) => unsubscribeFromPodcast(podcastId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['feed'] });
    },
  });
}
```

### 5.2 Client State (React useState)

**Filter State**:

```typescript
// In FeedPage component
const [filters, setFilters] = useState<FeedFilters>({
  podcastId: null,
  startDate: null,
  endDate: null,
  sortBy: 'newest',
});
```

**UI State**:

```typescript
const [isFilterOpen, setIsFilterOpen] = useState(false); // Mobile filter drawer
const [selectedEpisode, setSelectedEpisode] = useState<number | null>(null);
```

---

## 6. API Integration

### 6.1 API Client Setup

**File**: `lib/api/feedApi.ts`

```typescript
import { apiClient } from '@/lib/api/client';

export interface FeedFilters {
  podcastId?: number | null;
  startDate?: string | null;
  endDate?: string | null;
  sortBy: 'newest' | 'oldest' | 'podcast_name';
  limit?: number;
  offset?: number;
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

export async function fetchFeed(filters: FeedFilters): Promise<FeedResponse> {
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

### 6.2 Subscription API Integration

**File**: `lib/api/subscriptionApi.ts`

```typescript
export async function subscribeToPodcast(podcastId: number): Promise<void> {
  await apiClient.post('/subscriptions', { podcastId });
}

export async function unsubscribeFromPodcast(podcastId: number): Promise<void> {
  await apiClient.delete(`/subscriptions/${podcastId}`);
}

export async function checkSubscriptionStatus(podcastId: number): Promise<boolean> {
  const response = await apiClient.get<{ isSubscribed: boolean }>(
    `/subscriptions/status/${podcastId}`
  );
  return response.data.isSubscribed;
}
```

---

## 7. Routing & Navigation

### 7.1 Routes

**Feed Page**:

- Route: `/feed`
- File: `app/feed/page.tsx`
- Authentication: Required (protected route)

**Navigation**:

```tsx
// In Header component
<nav>
  <Link href="/feed" className="text-blue-600 hover:text-blue-800">
    Your Feed
  </Link>
</nav>
```

### 7.2 Protected Route

**File**: `app/feed/page.tsx`

```tsx
import { redirect } from 'next/navigation';
import { getServerSession } from 'next-auth';

export default async function FeedRoute() {
  const session = await getServerSession();

  if (!session) {
    redirect('/login');
  }

  return <FeedPage />;
}
```

---

## 8. Accessibility

### 8.1 WCAG 2.1 Level AA Requirements

**Keyboard Navigation**:

- All interactive elements accessible via Tab key
- Focus indicators visible (2px solid outline)
- Escape key closes modals/filters
- Enter/Space activates buttons

**Screen Reader Support**:

- Semantic HTML (`<main>`, `<article>`, `<button>`)
- ARIA labels for icon-only buttons
- ARIA live regions for dynamic content (loading, errors)
- Alt text for podcast cover images

**Color Contrast**:

- Text: 4.5:1 minimum ratio
- Large text: 3:1 minimum ratio
- Focus indicators: 3:1 against background

### 8.2 ARIA Implementation

**Feed List**:

```tsx
<main role="main" aria-label="Your Podcast Feed">
  <h1 id="feed-heading">Your Feed</h1>

  <section aria-labelledby="feed-heading">
    <ul role="list" aria-label="Episodes">
      {episodes.map((episode) => (
        <li key={episode.episodeId}>
          <EpisodeCard episode={episode} />
        </li>
      ))}
    </ul>
  </section>

  <div role="status" aria-live="polite" aria-atomic="true">
    {isLoading && "Loading more episodes..."}
    {isError && "Failed to load episodes. Please try again."}
  </div>
</main>
```

**Subscribe Button**:

```tsx
<button
  aria-label={isSubscribed ? `Unsubscribe from ${podcast.title}` : `Subscribe to ${podcast.title}`}
  aria-pressed={isSubscribed}
  onClick={handleToggleSubscribe}
>
  {isSubscribed ? 'Unsubscribe' : 'Subscribe'}
</button>
```

### 8.3 Focus Management

**Infinite Scroll**:

- Announce new episodes loaded via ARIA live region
- Maintain focus position after loading
- Allow keyboard navigation to new items

**Filters**:

- Focus trap in filter modal (mobile)
- Return focus to filter button on close
- Clear focus indication

---

## 9. Performance Optimization

### 9.1 Code Splitting

**Dynamic Imports**:

```tsx
// Lazy load heavy components
import dynamic from 'next/dynamic';

const DateRangePicker = dynamic(() => import('./DateRangePicker'), {
  loading: () => <Skeleton className="h-10 w-48" />,
});
```

### 9.2 Image Optimization

**Next.js Image Component**:

```tsx
import Image from 'next/image';

<Image
  src={podcast.coverImage}
  alt={`${podcast.title} cover`}
  width={100}
  height={100}
  className="rounded-lg"
  loading="lazy"
  placeholder="blur"
  blurDataURL={podcast.blurDataURL}
/>
```

### 9.3 Infinite Scroll Optimization

**Intersection Observer**:

```tsx
// hooks/useIntersectionObserver.ts
export function useIntersectionObserver(
  ref: RefObject<Element>,
  options: IntersectionObserverInit = {}
) {
  const [isIntersecting, setIsIntersecting] = useState(false);

  useEffect(() => {
    const observer = new IntersectionObserver(([entry]) => {
      setIsIntersecting(entry.isIntersecting);
    }, options);

    if (ref.current) {
      observer.observe(ref.current);
    }

    return () => observer.disconnect();
  }, [ref, options]);

  return isIntersecting;
}

// In FeedList component
const loadMoreRef = useRef<HTMLDivElement>(null);
const isLoadMoreVisible = useIntersectionObserver(loadMoreRef);

useEffect(() => {
  if (isLoadMoreVisible && hasNextPage && !isFetchingNextPage) {
    fetchNextPage();
  }
}, [isLoadMoreVisible, hasNextPage, isFetchingNextPage, fetchNextPage]);
```

### 9.4 Virtual Scrolling (Optional)

For feeds with thousands of episodes, use `react-virtual`:

```tsx
import { useVirtualizer } from '@tanstack/react-virtual';

const rowVirtualizer = useVirtualizer({
  count: episodes.length,
  getScrollElement: () => parentRef.current,
  estimateSize: () => 150, // Estimated row height
  overscan: 5,
});
```

---

## 10. Testing Requirements

### 10.1 Unit Tests (Component Testing)

**Test Files**:

- `components/FeedPage.test.tsx`
- `components/EpisodeCard.test.tsx`
- `components/FeedFilters.test.tsx`
- `hooks/useFeed.test.ts`

**Example Test** (React Testing Library):

```tsx
// components/EpisodeCard.test.tsx
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { EpisodeCard } from './EpisodeCard';

describe('EpisodeCard', () => {
  const mockEpisode = {
    episodeId: 123,
    episodeTitle: 'Test Episode',
    podcast: { podcastId: 45, podcastTitle: 'Test Podcast' },
    publishedAt: '2025-11-09T09:00:00Z',
  };

  test('renders episode title and podcast name', () => {
    render(<EpisodeCard episode={mockEpisode} />);

    expect(screen.getByText('Test Episode')).toBeInTheDocument();
    expect(screen.getByText('Test Podcast')).toBeInTheDocument();
  });

  test('displays formatted publish date', () => {
    render(<EpisodeCard episode={mockEpisode} />);

    expect(screen.getByText(/Nov 9, 2025/i)).toBeInTheDocument();
  });

  test('calls onSubscribe when subscribe button clicked', async () => {
    const onSubscribe = vi.fn();
    render(<EpisodeCard episode={mockEpisode} onSubscribe={onSubscribe} />);

    const subscribeButton = screen.getByRole('button', { name: /subscribe/i });
    await userEvent.click(subscribeButton);

    expect(onSubscribe).toHaveBeenCalledWith(45);
  });

  test('is keyboard accessible', async () => {
    render(<EpisodeCard episode={mockEpisode} />);

    const subscribeButton = screen.getByRole('button', { name: /subscribe/i });
    subscribeButton.focus();

    expect(subscribeButton).toHaveFocus();

    await userEvent.keyboard('{Enter}');
    // Verify button activation
  });
});
```

### 10.2 Integration Tests (React Query)

```tsx
// hooks/useFeed.test.ts
import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useFeed } from './useFeed';
import { server } from '@/tests/mocks/server';
import { http, HttpResponse } from 'msw';

describe('useFeed', () => {
  const queryClient = new QueryClient();
  const wrapper = ({ children }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );

  test('fetches feed data successfully', async () => {
    const { result } = renderHook(() => useFeed({ sortBy: 'newest' }), { wrapper });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(result.current.data).toHaveProperty('pages');
    expect(result.current.data.pages[0].episodes).toHaveLength(20);
  });

  test('handles fetch error', async () => {
    server.use(
      http.get('/api/v1/users/me/feed', () => {
        return HttpResponse.json({ error: 'Server error' }, { status: 500 });
      })
    );

    const { result } = renderHook(() => useFeed({ sortBy: 'newest' }), { wrapper });

    await waitFor(() => expect(result.current.isError).toBe(true));

    expect(result.current.error).toBeDefined();
  });

  test('fetches next page on fetchNextPage call', async () => {
    const { result } = renderHook(() => useFeed({ sortBy: 'newest' }), { wrapper });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    result.current.fetchNextPage();

    await waitFor(() => expect(result.current.data.pages).toHaveLength(2));
  });
});
```

### 10.3 E2E Tests (Playwright)

**Test File**: `e2e/feed.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('Feed Page', () => {
  test.beforeEach(async ({ page }) => {
    // Login
    await page.goto('/login');
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'password');
    await page.click('button[type="submit"]');

    // Navigate to feed
    await page.goto('/feed');
  });

  test('displays episode feed', async ({ page }) => {
    await expect(page.locator('h1')).toContainText('Your Feed');
    await expect(page.locator('[data-testid="episode-card"]')).toHaveCount(20);
  });

  test('infinite scroll loads more episodes', async ({ page }) => {
    // Scroll to bottom
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));

    // Wait for new episodes to load
    await expect(page.locator('[data-testid="episode-card"]')).toHaveCount(40);
  });

  test('filters episodes by podcast', async ({ page }) => {
    // Open podcast filter
    await page.click('[data-testid="podcast-filter"]');

    // Select specific podcast
    await page.click('text=Tech News Daily');

    // Verify filtered results
    await expect(page.locator('[data-testid="episode-card"]')).toContainText('Tech News Daily');
  });

  test('subscribe button toggles subscription', async ({ page }) => {
    const subscribeButton = page.locator('[data-testid="subscribe-button"]').first();

    await expect(subscribeButton).toContainText('Subscribe');

    // Click to subscribe
    await subscribeButton.click();

    await expect(subscribeButton).toContainText('Unsubscribe');

    // Click to unsubscribe
    await subscribeButton.click();

    await expect(subscribeButton).toContainText('Subscribe');
  });

  test('keyboard navigation works', async ({ page }) => {
    // Tab to first episode card
    await page.keyboard.press('Tab');
    await page.keyboard.press('Tab');

    // Verify focus on subscribe button
    const focusedElement = await page.locator(':focus');
    await expect(focusedElement).toHaveAttribute('aria-label', /subscribe/i);

    // Activate with keyboard
    await page.keyboard.press('Enter');

    // Verify subscription toggled
    await expect(focusedElement).toContainText('Unsubscribe');
  });

  test('displays empty state when no subscriptions', async ({ page }) => {
    // Unsubscribe from all podcasts
    // ...

    await page.goto('/feed');

    await expect(page.locator('[data-testid="empty-state"]')).toBeVisible();
    await expect(page.locator('text=No Podcasts Yet!')).toBeVisible();
  });

  test('handles API errors gracefully', async ({ page }) => {
    // Mock API error
    await page.route('/api/v1/users/me/feed', (route) => route.abort());

    await page.goto('/feed');

    await expect(page.locator('[data-testid="error-message"]')).toBeVisible();
    await expect(page.locator('text=Failed to load feed')).toBeVisible();
  });
});
```

### 10.4 Accessibility Tests (axe-core)

```typescript
import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test.describe('Feed Page Accessibility', () => {
  test('should not have any automatically detectable accessibility issues', async ({ page }) => {
    await page.goto('/feed');

    const accessibilityScanResults = await new AxeBuilder({ page }).analyze();

    expect(accessibilityScanResults.violations).toEqual([]);
  });

  test('keyboard navigation works for all interactive elements', async ({ page }) => {
    await page.goto('/feed');

    // Tab through all interactive elements
    const focusableElements = await page.locator('button, a, input, select').count();

    for (let i = 0; i < focusableElements; i++) {
      await page.keyboard.press('Tab');
      const focused = await page.locator(':focus').evaluate((el) => el.tagName);
      expect(['BUTTON', 'A', 'INPUT', 'SELECT']).toContain(focused);
    }
  });
});
```

### 10.5 Test Coverage Requirements

**Minimum Coverage**: 90%

```bash
# Run tests with coverage
vitest run --coverage

# Coverage report should show:
# - Components: >= 90%
# - Hooks: >= 90%
# - Utils: >= 95%
```

---

## 11. Error Handling

### 11.1 Error Boundary

**File**: `components/ErrorBoundary.tsx`

```tsx
'use client';

import { Component, ReactNode } from 'react';

interface Props {
  children: ReactNode;
  fallback?: ReactNode;
}

interface State {
  hasError: boolean;
  error?: Error;
}

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('ErrorBoundary caught error:', error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        this.props.fallback || (
          <div className="text-center p-8">
            <h2 className="text-2xl font-bold text-red-600">Something went wrong</h2>
            <p className="text-gray-600 mt-2">Please refresh the page and try again.</p>
            <button
              onClick={() => this.setState({ hasError: false })}
              className="mt-4 px-4 py-2 bg-blue-600 text-white rounded"
            >
              Try Again
            </button>
          </div>
        )
      );
    }

    return this.props.children;
  }
}
```

### 11.2 API Error Handling

**React Query Error Handling**:

```tsx
const { data, isError, error } = useFeed({ sortBy: 'newest' });

if (isError) {
  return (
    <div role="alert" className="bg-red-50 border border-red-200 rounded-lg p-4">
      <h3 className="text-red-800 font-semibold">Failed to load feed</h3>
      <p className="text-red-600 mt-1">
        {error instanceof Error ? error.message : 'An unexpected error occurred'}
      </p>
      <button
        onClick={() => refetch()}
        className="mt-2 text-blue-600 hover:text-blue-800 underline"
      >
        Retry
      </button>
    </div>
  );
}
```

### 11.3 Loading States

**Skeleton Loading**:

```tsx
// components/EpisodeCardSkeleton.tsx
export function EpisodeCardSkeleton() {
  return (
    <div className="animate-pulse bg-white rounded-lg shadow p-4">
      <div className="flex gap-4">
        <div className="w-24 h-24 bg-gray-300 rounded-lg" />
        <div className="flex-1 space-y-3">
          <div className="h-4 bg-gray-300 rounded w-3/4" />
          <div className="h-3 bg-gray-300 rounded w-1/2" />
          <div className="h-3 bg-gray-300 rounded w-full" />
        </div>
      </div>
    </div>
  );
}

// In FeedList
{isLoading &&
  Array.from({ length: 3 }).map((_, i) => <EpisodeCardSkeleton key={i} />)}
```

---

## 12. Responsive Design

### 12.1 Breakpoints

```typescript
// tailwind.config.ts
const config = {
  theme: {
    screens: {
      sm: '640px',
      md: '768px',
      lg: '1024px',
      xl: '1280px',
    },
  },
};
```

### 12.2 Mobile-First Approach

```tsx
// Feed page responsive layout
<div className="
  container mx-auto px-4
  sm:px-6
  md:px-8
  lg:max-w-6xl
">
  {/* Header: Stack on mobile, side-by-side on desktop */}
  <div className="
    flex flex-col gap-4
    md:flex-row md:justify-between md:items-center
  ">
    <h1 className="text-2xl md:text-3xl font-bold">Your Feed</h1>
    <FeedStatsWidget />
  </div>

  {/* Filters: Full width on mobile, inline on desktop */}
  <div className="
    grid grid-cols-1 gap-4 mt-6
    md:grid-cols-3
  ">
    <PodcastFilter />
    <DateRangeFilter />
    <SortBySelect />
  </div>

  {/* Episode cards: 1 column mobile, 2 columns tablet, 3 desktop */}
  <div className="
    grid grid-cols-1 gap-4 mt-6
    md:grid-cols-2
    lg:grid-cols-3
  ">
    {episodes.map((episode) => (
      <EpisodeCard key={episode.episodeId} episode={episode} />
    ))}
  </div>
</div>
```

### 12.3 Touch Optimization

```tsx
// Increase touch target size for mobile
<button className="
  px-4 py-2
  md:px-3 md:py-1.5
  min-h-[44px] min-w-[44px]  // iOS minimum touch target
  active:scale-95 transition-transform
">
  Subscribe
</button>
```

---

## 13. Code Examples

### 13.1 FeedPage Component

**File**: `components/FeedPage.tsx`

```tsx
'use client';

import { useState } from 'react';
import { useFeed, useFeedStats } from '@/hooks/useFeed';
import { FeedHeader } from './FeedHeader';
import { FeedFilters } from './FeedFilters';
import { FeedList } from './FeedList';
import { EmptyState } from './EmptyState';
import { ErrorBoundary } from './ErrorBoundary';

export interface FeedFilters {
  podcastId?: number | null;
  startDate?: string | null;
  endDate?: string | null;
  sortBy: 'newest' | 'oldest' | 'podcast_name';
}

export function FeedPage() {
  const [filters, setFilters] = useState<FeedFilters>({
    sortBy: 'newest',
  });

  const { data, isLoading, isError, error, fetchNextPage, hasNextPage, isFetchingNextPage } =
    useFeed(filters);

  const { data: stats } = useFeedStats();

  if (isLoading) {
    return <FeedPageSkeleton />;
  }

  if (isError) {
    return (
      <div role="alert" className="bg-red-50 border border-red-200 rounded-lg p-4">
        <h3 className="text-red-800 font-semibold">Failed to load feed</h3>
        <p className="text-red-600 mt-1">
          {error instanceof Error ? error.message : 'An unexpected error occurred'}
        </p>
      </div>
    );
  }

  const allEpisodes = data?.pages.flatMap((page) => page.episodes) || [];

  if (allEpisodes.length === 0 && !filters.podcastId) {
    return <EmptyState />;
  }

  return (
    <ErrorBoundary>
      <main className="min-h-screen bg-gray-50 dark:bg-gray-900">
        <div className="container mx-auto px-4 py-6 max-w-6xl">
          <FeedHeader stats={stats} />

          <FeedFilters filters={filters} onChange={setFilters} />

          <FeedList
            episodes={allEpisodes}
            hasNextPage={hasNextPage}
            isFetchingNextPage={isFetchingNextPage}
            fetchNextPage={fetchNextPage}
          />
        </div>
      </main>
    </ErrorBoundary>
  );
}
```

### 13.2 EpisodeCard Component

**File**: `components/EpisodeCard.tsx`

```tsx
'use client';

import Image from 'next/image';
import { formatDistanceToNow } from 'date-fns';
import { useSubscribe, useUnsubscribe } from '@/hooks/useSubscription';
import type { Episode } from '@/types';

interface Props {
  episode: Episode;
}

export function EpisodeCard({ episode }: Props) {
  const { mutate: subscribe, isPending: isSubscribing } = useSubscribe();
  const { mutate: unsubscribe, isPending: isUnsubscribing } = useUnsubscribe();

  const isSubscribed = false; // TODO: Get from subscription status

  const handleToggleSubscribe = () => {
    if (isSubscribed) {
      unsubscribe(episode.podcast.podcastId);
    } else {
      subscribe(episode.podcast.podcastId);
    }
  };

  return (
    <article
      className="bg-white dark:bg-gray-800 rounded-lg shadow-md p-4 hover:shadow-lg transition-shadow"
      data-testid="episode-card"
    >
      <div className="flex gap-4">
        {/* Podcast Cover */}
        <div className="flex-shrink-0">
          <Image
            src={episode.podcast.podcastCover || '/placeholder-cover.jpg'}
            alt={`${episode.podcast.podcastTitle} cover`}
            width={100}
            height={100}
            className="rounded-lg"
            loading="lazy"
          />
        </div>

        {/* Episode Info */}
        <div className="flex-1 min-w-0">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white truncate">
            {episode.episodeTitle}
          </h3>

          <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
            {episode.podcast.podcastTitle}
          </p>

          <time className="text-xs text-gray-500 dark:text-gray-500 mt-1 block">
            {formatDistanceToNow(new Date(episode.publishedAt), { addSuffix: true })}
          </time>

          <p className="text-sm text-gray-700 dark:text-gray-300 mt-2 line-clamp-2">
            {episode.episodeDescription}
          </p>

          {/* Actions */}
          <div className="flex gap-2 mt-4">
            <button
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
              aria-label={`Play ${episode.episodeTitle}`}
            >
              Play
            </button>

            <button
              onClick={handleToggleSubscribe}
              disabled={isSubscribing || isUnsubscribing}
              className={`
                px-4 py-2 rounded-lg border transition-colors
                ${
                  isSubscribed
                    ? 'bg-gray-100 text-gray-700 border-gray-300 hover:bg-gray-200'
                    : 'bg-white text-blue-600 border-blue-600 hover:bg-blue-50'
                }
                disabled:opacity-50 disabled:cursor-not-allowed
              `}
              aria-label={
                isSubscribed
                  ? `Unsubscribe from ${episode.podcast.podcastTitle}`
                  : `Subscribe to ${episode.podcast.podcastTitle}`
              }
              aria-pressed={isSubscribed}
              data-testid="subscribe-button"
            >
              {isSubscribing || isUnsubscribing
                ? 'Loading...'
                : isSubscribed
                ? 'Unsubscribe'
                : 'Subscribe'}
            </button>
          </div>
        </div>
      </div>
    </article>
  );
}
```

### 13.3 FeedList with Infinite Scroll

**File**: `components/FeedList.tsx`

```tsx
'use client';

import { useRef, useEffect } from 'react';
import { EpisodeCard } from './EpisodeCard';
import { EpisodeCardSkeleton } from './EpisodeCardSkeleton';
import { useIntersectionObserver } from '@/hooks/useIntersectionObserver';
import type { Episode } from '@/types';

interface Props {
  episodes: Episode[];
  hasNextPage: boolean;
  isFetchingNextPage: boolean;
  fetchNextPage: () => void;
}

export function FeedList({ episodes, hasNextPage, isFetchingNextPage, fetchNextPage }: Props) {
  const loadMoreRef = useRef<HTMLDivElement>(null);
  const isLoadMoreVisible = useIntersectionObserver(loadMoreRef, {
    threshold: 0.5,
  });

  useEffect(() => {
    if (isLoadMoreVisible && hasNextPage && !isFetchingNextPage) {
      fetchNextPage();
    }
  }, [isLoadMoreVisible, hasNextPage, isFetchingNextPage, fetchNextPage]);

  return (
    <div className="mt-6">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {episodes.map((episode) => (
          <EpisodeCard key={episode.episodeId} episode={episode} />
        ))}
      </div>

      {/* Infinite scroll trigger */}
      <div ref={loadMoreRef} className="h-20 flex items-center justify-center mt-4">
        {isFetchingNextPage && <EpisodeCardSkeleton />}
        {!hasNextPage && episodes.length > 0 && (
          <p className="text-gray-500 dark:text-gray-400">You've reached the end</p>
        )}
      </div>

      {/* Loading announcement for screen readers */}
      <div role="status" aria-live="polite" aria-atomic="true" className="sr-only">
        {isFetchingNextPage && 'Loading more episodes'}
      </div>
    </div>
  );
}
```

---

## 14. Integration Points

### 14.1 Dependencies on Parts 1 & 2

**Part 1 APIs**:
- Subscribe/unsubscribe functionality
- Subscription status checking

**Part 2 APIs**:
- Feed retrieval with pagination
- Feed statistics
- Filter and sort support

**Integration**:

```tsx
// FeedPage depends on both Part 1 and Part 2 APIs
const { data: feed } = useFeed({ sortBy: 'newest' }); // Part 2
const { data: stats } = useFeedStats(); // Part 2
const { mutate: subscribe } = useSubscribe(); // Part 1
const { mutate: unsubscribe } = useUnsubscribe(); // Part 1
```

### 14.2 Authentication Integration

```tsx
// Protected route wrapper
import { getServerSession } from 'next-auth';
import { redirect } from 'next/navigation';

export default async function FeedRoute() {
  const session = await getServerSession();

  if (!session) {
    redirect('/login?callbackUrl=/feed');
  }

  return <FeedPage />;
}
```

---

## 15. Acceptance Criteria

### 15.1 Functional Requirements

- ✅ Feed page displays episodes from subscribed podcasts
- ✅ Infinite scroll pagination loads next page automatically
- ✅ Users can filter by podcast, date range
- ✅ Users can sort by newest, oldest, podcast name
- ✅ Subscribe/unsubscribe buttons toggle subscription
- ✅ Stats widget displays accurate counts
- ✅ Empty state shown when no subscriptions
- ✅ Error states displayed gracefully

### 15.2 Performance Requirements

- ✅ Feed page loads in < 2 seconds (LCP)
- ✅ Infinite scroll loads next page in < 500ms
- ✅ Images lazy-loaded and optimized
- ✅ No layout shift (CLS < 0.1)

### 15.3 Accessibility Requirements

- ✅ WCAG 2.1 Level AA compliance
- ✅ 100% keyboard navigation support
- ✅ Screen reader announcements for dynamic content
- ✅ Focus indicators visible (2px outline)
- ✅ Color contrast ratios meet standards

### 15.4 Testing Requirements

- ✅ 90%+ component test coverage
- ✅ All E2E tests passing (Playwright)
- ✅ Accessibility tests passing (axe-core)
- ✅ Visual regression tests passing

### 15.5 Responsive Design

- ✅ Mobile responsive (320px - 768px)
- ✅ Tablet optimized (768px - 1024px)
- ✅ Desktop optimized (1024px+)
- ✅ Touch targets >= 44px on mobile

---

**End of Design Document**

**Next Steps**: Use this document to guide frontend implementation via the Implementation Prompt (F028-Part3-implementation-prompt.md).
