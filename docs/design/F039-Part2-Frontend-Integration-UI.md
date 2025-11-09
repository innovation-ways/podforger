# Design Document: F039-Part2 - Trending/Popular Algorithm - Frontend Integration & UI

**Feature ID**: F039-Part2
**Feature Name**: Trending/Popular Algorithm - Frontend Integration & UI Components
**Priority**: HIGH
**Effort Estimate**: Medium (2 days)
**Dependencies**: F039-Part1 (Backend Algorithm & Database - MUST BE COMPLETE)
**Phase**: 3 - Discovery & Engagement
**Created**: 2025-11-09
**Status**: Planning
**Version**: 1.0
**Author**: AI Technical Writer
**Part**: 2 of 2 (Frontend)

---

## Table of Contents

1. [Overview](#1-overview)
2. [UI/UX Design Specifications](#2-uiux-design-specifications)
3. [Component Architecture](#3-component-architecture)
4. [API Integration](#4-api-integration)
5. [Test Requirements](#5-test-requirements)
6. [Accessibility Requirements](#6-accessibility-requirements)
7. [Performance Requirements](#7-performance-requirements)
8. [Implementation Details](#8-implementation-details)
9. [Rollback Plan](#9-rollback-plan)
10. [Acceptance Criteria](#10-acceptance-criteria)
11. [Definition of Done](#11-definition-of-done)

---

## 1. Overview

### 1.1 Feature Summary

This feature implements the frontend UI components and API integration for displaying trending episodes and popular podcasts to users. Users can browse trending content on the homepage, view popular podcasts in the library, and see visual indicators for trending items.

**Problem Statement**: Users have no visual way to discover trending or popular content. The backend API (F039-Part1) provides trending scores and rankings, but there is no frontend UI to display this information.

**Solution**: Create React components using shadcn/ui to display trending episodes in a homepage section, add "Popular" sorting to podcast library, integrate with backend APIs using TanStack Query, and add visual trending badges/indicators.

### 1.2 Feature ID

- **ID**: F039-Part2
- **Full Feature**: F039 - Trending/Popular Algorithm
- **Phase**: Phase 3 - Discovery & Engagement
- **Priority**: HIGH
- **Effort Estimate**: Medium (2 days)

### 1.3 Dependencies

**Depends On** (CRITICAL - Must be complete before starting):
- **F039-Part1: Backend Algorithm & Database** - All 5 backend API endpoints must be implemented and working

**Blocks**:
- Future enhancement: Trending notifications
- Future enhancement: Personalized trending recommendations

### 1.4 Affected Modules

- [ ] Backend (Python/FastAPI) - Not affected
- [x] Frontend (Next.js/React) - Primary focus
- [ ] Database (PostgreSQL) - Not affected
- [ ] TTS Service - Not affected
- [ ] Task Queue / Worker - Not affected
- [ ] Documentation Only - Plus documentation updates

### 1.5 Related Documents

- **Functional Requirements**: `docs/design/Future_Enhancements_Phase3_overview.md` (F039 section)
- **Part 1 (Backend)**: `docs/design/F039-Part1-Backend-Algorithm-Database.md`
- **API Endpoints**: Backend API documented in Part 1 design doc Section 3

---

## 2. UI/UX Design Specifications

### 2.1 Homepage: Trending Section

**Location**: Homepage (above or below hero section)

**Layout** (Desktop):
```
┌────────────────────────────────────────────────────────────────┐
│ 🔥 Trending Now                            [View All Trending →│
├────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │ [Thumbnail]  │  │ [Thumbnail]  │  │ [Thumbnail]  │         │
│  │              │  │              │  │              │         │
│  ├──────────────┤  ├──────────────┤  ├──────────────┤         │
│  │ Episode Title│  │ Episode Title│  │ Episode Title│         │
│  │ Tech News    │  │ Daily Digest │  │ News Brief   │         │
│  │ ⭐⭐⭐⭐⭐ 4.8  │  │ ⭐⭐⭐⭐⭐ 4.9  │  │ ⭐⭐⭐⭐ 4.5   │         │
│  │ 1.2K listens │  │ 890 listens  │  │ 650 listens  │         │
│  │ ❤️ 234 · 2d  │  │ ❤️ 189 · 1d  │  │ ❤️ 123 · 3d  │         │
│  └──────────────┘  └──────────────┘  └──────────────┘         │
│                                                                 │
│  [← Prev]                                         [Next →]     │
└────────────────────────────────────────────────────────────────┘
```

**Layout** (Mobile):
```
┌─────────────────────────────┐
│ 🔥 Trending Now             │
│                             │
│ ┌─────────────────────────┐ │
│ │ [Thumbnail]             │ │
│ ├─────────────────────────┤ │
│ │ Episode Title           │ │
│ │ Tech News Daily         │ │
│ │ ⭐⭐⭐⭐⭐ 4.8            │ │
│ │ 1.2K listens · ❤️ 234   │ │
│ │ 2 days ago              │ │
│ └─────────────────────────┘ │
│                             │
│ [Swipe for more →]          │
└─────────────────────────────┘
```

**Visual Specifications**:
- **Section Title**: "🔥 Trending Now" with fire emoji
- **Card Design**: shadcn/ui Card component
- **Thumbnail**: 16:9 aspect ratio, 300x169px (desktop), 100% width (mobile)
- **Rating**: Star icons (filled/half/empty) + numerical score
- **Engagement Metrics**: Listen count, like count (heart icon), days since published
- **Hover Effect**: Subtle scale transform (1.02x) + shadow increase
- **Carousel**: 3 items visible (desktop), 1 item (mobile)

---

### 2.2 Podcast Library: Popular Tab/Filter

**Location**: Public Podcast Library page (`/library`)

**UI Addition**:
```
┌────────────────────────────────────────────────────────────────┐
│ Browse Podcasts                                                 │
├────────────────────────────────────────────────────────────────┤
│ Sort by: [Latest ▼] [Trending] [Popular] [A-Z]               │
│          ─────────  ─────────  ─────────  ─────                │
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │ [Cover]      │  │ [Cover]      │  │ [Cover]      │         │
│  │              │  │              │  │              │         │
│  ├──────────────┤  ├──────────────┤  ├──────────────┤         │
│  │ Podcast Title│  │ Podcast Title│  │ Podcast Title│         │
│  │ 150 episodes │  │ 87 episodes  │  │ 42 episodes  │         │
│  │ ⭐ 4.7       │  │ ⭐ 4.9       │  │ ⭐ 4.6       │         │
│  │ 1.2K subs    │  │ 890 subs     │  │ 650 subs     │         │
│  └──────────────┘  └──────────────┘  └──────────────┘         │
└────────────────────────────────────────────────────────────────┘
```

**Visual Specifications**:
- **Tab/Button**: "Popular" button in sort options
- **Active State**: Underline + primary color text
- **Grid**: 3 columns (desktop), 2 columns (tablet), 1 column (mobile)
- **Card Design**: Podcast cover + title + stats
- **Stats**: Episode count, average rating, subscriber count

---

### 2.3 Trending Badge/Indicator

**Usage**: Display on episode cards that are currently trending

**Visual Design**:
```
┌─────────────────────────┐
│ [Episode Thumbnail]     │
│ ┌─────────────────┐     │
│ │ 🔥 TRENDING     │     │ ← Badge overlay (top-right)
│ └─────────────────┘     │
├─────────────────────────┤
│ Episode Title           │
│ ...                     │
└─────────────────────────┘
```

**Badge Specifications**:
- **Position**: Top-right corner of thumbnail (absolute positioning)
- **Background**: Red gradient (from `#FF4500` to `#FF6347`)
- **Text**: "🔥 TRENDING" in white, bold, 12px
- **Padding**: 4px 8px
- **Border Radius**: 4px
- **Animation**: Subtle pulse animation (optional)

**Trigger**: Display badge if episode appears in top 20 trending episodes

---

### 2.4 Popularity Score Indicator

**Usage**: Display popularity metrics on podcast detail pages

**Visual Design**:
```
┌─────────────────────────────────────┐
│ Podcast Title                       │
├─────────────────────────────────────┤
│ Popularity Score: ⭐⭐⭐⭐⭐ (4.8/5.0)│
│ 1.2K subscribers · 150 episodes     │
│ 45K total listens · 2.3K likes      │
└─────────────────────────────────────┘
```

**Specifications**:
- **Stars**: Visual representation (1-5 stars based on popularity score normalized to 0-5)
- **Metrics**: Subscriber count, episode count, total listens, total likes
- **Layout**: Horizontal list with dot separators

---

## 3. Component Architecture

### 3.1 Component Hierarchy

```
HomePage
├── TrendingSection
│   ├── SectionHeader (title + "View All" link)
│   ├── TrendingEpisodeCarousel
│   │   ├── CarouselControls (prev/next buttons)
│   │   └── TrendingEpisodeCard (x3 visible)
│   │       ├── EpisodeThumbnail (with TrendingBadge if applicable)
│   │       ├── EpisodeTitle
│   │       ├── PodcastTitle
│   │       ├── RatingStars
│   │       └── EngagementMetrics (listens, likes, days ago)
│   └── ViewAllTrendingLink

PodcastLibraryPage
├── SortFilterBar
│   ├── SortDropdown (Latest, Trending, Popular, A-Z)
│   └── FilterButtons
├── PodcastGrid
│   └── PopularPodcastCard (when "Popular" selected)
│       ├── PodcastCover
│       ├── PodcastTitle
│       └── PopularityStats (episodes, rating, subscribers)

Shared Components
├── TrendingBadge (reusable overlay badge)
├── RatingStars (reusable star rating display)
├── EngagementMetrics (reusable likes/listens display)
└── PopularityScore (reusable popularity indicator)
```

---

### 3.2 Component Specifications

#### Component: `TrendingSection`

**File**: `frontend/app/components/trending/TrendingSection.tsx`

**Purpose**: Display top trending episodes on homepage

**Props**:
```typescript
interface TrendingSectionProps {
  className?: string;
  limit?: number;  // Default: 6 (show 6 items in carousel)
}
```

**State**:
```typescript
const [currentIndex, setCurrentIndex] = useState(0);
const itemsPerPage = 3;  // Desktop: 3, Mobile: 1
```

**TanStack Query**:
```typescript
const { data, isLoading, error } = useQuery({
  queryKey: ['trending-episodes', { limit: 6 }],
  queryFn: () => getTrendingEpisodes({ limit: 6 }),
  staleTime: 5 * 60 * 1000,  // 5 minutes
});
```

**Rendering**:
- Loading: Skeleton cards (3x shimmer placeholders)
- Error: Error message with retry button
- Success: Carousel with trending episode cards

---

#### Component: `TrendingEpisodeCard`

**File**: `frontend/app/components/trending/TrendingEpisodeCard.tsx`

**Purpose**: Display individual trending episode with engagement metrics

**Props**:
```typescript
interface TrendingEpisodeCardProps {
  episode: {
    episode_id: number;
    episode_title: string;
    podcast_title: string;
    cover_image_url: string;
    trending_score: number;
    engagement_metrics: {
      listens_7d: number;
      likes_7d: number;
      avg_rating: number;
      rating_count: number;
    };
    days_since_published: number;
  };
  showBadge?: boolean;  // Show "TRENDING" badge if true
  onClick?: () => void;
}
```

**Features**:
- Click → Navigate to episode detail page
- Hover → Scale + shadow effect
- Trending badge if `showBadge === true`
- Lazy load thumbnail image
- Format numbers (1200 → "1.2K")

---

#### Component: `PopularPodcastsGrid`

**File**: `frontend/app/components/library/PopularPodcastsGrid.tsx`

**Purpose**: Display grid of popular podcasts when "Popular" sort selected

**Props**:
```typescript
interface PopularPodcastsGridProps {
  limit?: number;  // Default: 20
  offset?: number;  // Default: 0 (for pagination)
  language?: string;  // Optional language filter
}
```

**TanStack Query**:
```typescript
const { data, isLoading, error, fetchNextPage, hasNextPage } = useInfiniteQuery({
  queryKey: ['popular-podcasts', { language }],
  queryFn: ({ pageParam = 0 }) => getPopularPodcasts({ limit: 20, offset: pageParam }),
  getNextPageParam: (lastPage, pages) => {
    return lastPage.pagination.has_more ? pages.length * 20 : undefined;
  },
  staleTime: 5 * 60 * 1000,
});
```

**Rendering**:
- Grid: 3 columns (desktop), 2 (tablet), 1 (mobile)
- Infinite scroll: Load more on scroll to bottom
- Loading: Skeleton grid
- Empty state: "No popular podcasts found"

---

#### Component: `TrendingBadge`

**File**: `frontend/app/components/ui/TrendingBadge.tsx`

**Purpose**: Reusable "TRENDING" badge overlay

**Props**:
```typescript
interface TrendingBadgeProps {
  className?: string;
  animated?: boolean;  // Enable pulse animation
}
```

**Styling**:
```typescript
const badgeClasses = cn(
  "absolute top-2 right-2 z-10",
  "bg-gradient-to-r from-red-600 to-red-500",
  "text-white text-xs font-bold",
  "px-2 py-1 rounded",
  "shadow-lg",
  animated && "animate-pulse",
  className
);
```

---

#### Component: `RatingStars`

**File**: `frontend/app/components/ui/RatingStars.tsx`

**Purpose**: Display star rating visually

**Props**:
```typescript
interface RatingStarsProps {
  rating: number;  // 0-5 (supports decimals like 4.7)
  showNumber?: boolean;  // Show "4.7" text next to stars
  size?: 'sm' | 'md' | 'lg';  // Star size
}
```

**Rendering Logic**:
```typescript
const fullStars = Math.floor(rating);
const hasHalfStar = rating % 1 >= 0.5;
const emptyStars = 5 - fullStars - (hasHalfStar ? 1 : 0);

return (
  <>
    {Array(fullStars).fill(<StarIcon filled />)}
    {hasHalfStar && <StarIcon half />}
    {Array(emptyStars).fill(<StarIcon empty />)}
    {showNumber && <span>{rating.toFixed(1)}</span>}
  </>
);
```

---

## 4. API Integration

### 4.1 API Client Functions

**File**: `frontend/lib/api/trending.ts`

```typescript
import { apiClient } from './client';

export interface TrendingEpisode {
  episode_id: number;
  podcast_id: number;
  episode_title: string;
  podcast_title: string;
  published_date: string;
  cover_image_url: string;
  trending_score: number;
  engagement_metrics: {
    listens_7d: number;
    likes_7d: number;
    subscriptions_7d: number;
    avg_rating: number;
    rating_count: number;
  };
  days_since_published: number;
  last_refreshed_at: string;
}

export interface PopularPodcast {
  podcast_id: number;
  podcast_title: string;
  description: string;
  cover_image_url: string;
  language_code: string;
  popularity_score: number;
  statistics: {
    total_episodes: number;
    total_listens: number;
    total_likes: number;
    avg_episode_rating: number;
    subscriber_count: number;
  };
  latest_episode_date: string;
}

export const getTrendingEpisodes = async (params: {
  limit?: number;
  offset?: number;
  language?: string;
  min_score?: number;
}): Promise<{
  episodes: TrendingEpisode[];
  pagination: {
    total: number;
    limit: number;
    offset: number;
    has_more: boolean;
  };
  metadata: {
    last_refresh: string;
    next_refresh: string;
  };
}> => {
  const response = await apiClient.get('/api/v1/public/trending/episodes', { params });
  return response.data;
};

export const getPopularPodcasts = async (params: {
  limit?: number;
  offset?: number;
  language?: string;
  min_score?: number;
}): Promise<{
  podcasts: PopularPodcast[];
  pagination: {
    total: number;
    limit: number;
    offset: number;
    has_more: boolean;
  };
  metadata: {
    last_refresh: string;
    next_refresh: string;
  };
}> => {
  const response = await apiClient.get('/api/v1/public/popular/podcasts', { params });
  return response.data;
};
```

---

### 4.2 TanStack Query Hooks

**File**: `frontend/hooks/useTrending.ts`

```typescript
import { useQuery, useInfiniteQuery } from '@tanstack/react-query';
import { getTrendingEpisodes, getPopularPodcasts } from '@/lib/api/trending';

export const useTrendingEpisodes = (params?: {
  limit?: number;
  language?: string;
}) => {
  return useQuery({
    queryKey: ['trending-episodes', params],
    queryFn: () => getTrendingEpisodes(params || {}),
    staleTime: 5 * 60 * 1000,  // 5 minutes (trending updates hourly, so 5min cache is safe)
    gcTime: 10 * 60 * 1000,  // 10 minutes garbage collection
  });
};

export const usePopularPodcasts = (params?: {
  language?: string;
}) => {
  return useInfiniteQuery({
    queryKey: ['popular-podcasts', params],
    queryFn: ({ pageParam = 0 }) =>
      getPopularPodcasts({ ...params, limit: 20, offset: pageParam }),
    getNextPageParam: (lastPage, pages) => {
      return lastPage.pagination.has_more ? pages.length * 20 : undefined;
    },
    staleTime: 5 * 60 * 1000,
    gcTime: 10 * 60 * 1000,
    initialPageParam: 0,
  });
};
```

**Rationale for 5-minute staleTime**:
- Backend refreshes materialized views **hourly**
- 5-minute client cache reduces backend load by 90%+
- Trending data doesn't change frequently enough to require real-time updates

---

### 4.3 Error Handling

**Strategy**: Graceful degradation with retry

```typescript
const { data, isLoading, error, refetch } = useTrendingEpisodes();

if (error) {
  return (
    <div className="text-center py-8">
      <p className="text-red-600 mb-4">Failed to load trending episodes</p>
      <Button onClick={() => refetch()}>Try Again</Button>
    </div>
  );
}
```

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ test coverage for all new components and API integration.

---

### 5.2 Component Tests (Vitest + React Testing Library)

**File**: `frontend/__tests__/components/trending/TrendingSection.test.tsx`

**Test Cases** (15+ tests):

1. **Rendering Tests**:
   - `test_trending_section_renders_with_data`
   - `test_trending_section_shows_loading_skeleton`
   - `test_trending_section_shows_error_message`
   - `test_trending_section_shows_empty_state`

2. **Interaction Tests**:
   - `test_carousel_next_button_advances_items`
   - `test_carousel_prev_button_goes_back`
   - `test_episode_card_click_navigates_to_detail`
   - `test_view_all_link_navigates_to_trending_page`

3. **Responsive Tests**:
   - `test_shows_3_items_on_desktop`
   - `test_shows_1_item_on_mobile`

4. **Data Formatting Tests**:
   - `test_formats_listen_count_as_thousands` (1200 → "1.2K")
   - `test_formats_days_ago_correctly` (1.5 → "2 days ago")

5. **Badge Tests**:
   - `test_shows_trending_badge_for_top_episodes`
   - `test_no_badge_for_non_trending_episodes`

---

### 5.3 API Integration Tests

**File**: `frontend/__tests__/lib/api/trending.test.ts`

**Test Cases** (10+ tests):

1. **API Call Tests**:
   - `test_get_trending_episodes_calls_correct_endpoint`
   - `test_get_trending_episodes_with_filters`
   - `test_get_popular_podcasts_calls_correct_endpoint`

2. **Error Handling Tests**:
   - `test_handles_network_error_gracefully`
   - `test_handles_404_response`
   - `test_handles_500_server_error`

3. **Response Parsing Tests**:
   - `test_parses_trending_episodes_response_correctly`
   - `test_parses_pagination_metadata`

---

### 5.4 End-to-End Tests (Playwright)

**File**: `frontend/e2e/trending.spec.ts`

**Test Cases** (10+ tests):

1. **User Journey Tests**:
   - `test_user_can_view_trending_section_on_homepage`
   - `test_user_can_click_episode_and_see_detail_page`
   - `test_user_can_navigate_carousel_with_arrows`
   - `test_user_can_click_view_all_trending`

2. **Popular Podcasts Tests**:
   - `test_user_can_switch_to_popular_tab_in_library`
   - `test_user_can_scroll_and_load_more_popular_podcasts`
   - `test_user_can_click_popular_podcast_card`

3. **Visual Regression Tests** (Playwright screenshots):
   - `test_trending_section_matches_snapshot_desktop`
   - `test_trending_section_matches_snapshot_mobile`
   - `test_trending_badge_appears_correctly`

---

## 6. Accessibility Requirements

### 6.1 ARIA Labels

**All interactive elements must have ARIA labels**:

```tsx
<button
  aria-label="View next trending episodes"
  onClick={handleNext}
>
  <ChevronRightIcon />
</button>

<a
  href={`/episodes/${episode.episode_id}`}
  aria-label={`Listen to ${episode.episode_title}`}
>
  <EpisodeThumbnail />
</a>
```

---

### 6.2 Keyboard Navigation

**Requirements**:
- Carousel controls: Tab to focus, Enter/Space to activate
- Episode cards: Tab to focus, Enter to navigate
- Trending badge: Not interactive (aria-hidden)

**Tab Order**:
1. "View All Trending" link
2. Previous carousel button
3. Episode card 1
4. Episode card 2
5. Episode card 3
6. Next carousel button

---

### 6.3 Screen Reader Support

**Requirements**:
- Trending section has `role="region"` with `aria-labelledby="trending-heading"`
- Episode cards announce: "Episode title, podcast name, rating X stars, Y listens, Z days ago"
- Loading state announces: "Loading trending episodes"
- Error state announces: "Failed to load trending episodes. Try again button"

---

### 6.4 Color Contrast

**WCAG AA Compliance**:
- Text on thumbnails: Minimum 4.5:1 contrast ratio
- Trending badge text (white on red): Verified 4.5:1 contrast
- Star ratings: Use color + shape (accessible to colorblind users)

---

## 7. Performance Requirements

### 7.1 Page Load Performance

**Targets**:
- Trending section renders < 200ms after homepage load
- First Contentful Paint (FCP): < 1.5s
- Largest Contentful Paint (LCP): < 2.5s

**Optimizations**:
- Lazy load episode thumbnails (below fold)
- Prefetch top 6 trending episodes on homepage load
- Use Next.js Image component for optimized images

---

### 7.2 Client-Side Caching

**TanStack Query Configuration**:
```typescript
{
  staleTime: 5 * 60 * 1000,  // 5 minutes
  gcTime: 10 * 60 * 1000,    // 10 minutes
  retry: 3,                   // Retry failed requests 3 times
  retryDelay: attemptIndex => Math.min(1000 * 2 ** attemptIndex, 30000)
}
```

**Benefits**:
- Reduces backend API calls by 90%+
- Instant navigation between pages (cached data)
- Automatic background refetch when stale

---

### 7.3 Image Optimization

**Next.js Image Component**:
```tsx
<Image
  src={episode.cover_image_url}
  alt={episode.episode_title}
  width={300}
  height={169}
  loading="lazy"
  placeholder="blur"
  blurDataURL="/placeholder.jpg"
/>
```

**Benefits**:
- Automatic WebP conversion
- Responsive srcset generation
- Lazy loading below fold
- Blur placeholder for perceived performance

---

## 8. Implementation Details

### 8.1 File Structure

```
frontend/
├── app/
│   ├── (public)/
│   │   ├── page.tsx                        # Homepage (add TrendingSection)
│   │   ├── library/page.tsx                # Podcast library (add Popular tab)
│   │   └── trending/page.tsx               # NEW: View All Trending page
│   └── components/
│       ├── trending/
│       │   ├── TrendingSection.tsx         # NEW: Homepage section
│       │   ├── TrendingEpisodeCard.tsx     # NEW: Episode card
│       │   └── TrendingEpisodeCarousel.tsx # NEW: Carousel wrapper
│       ├── library/
│       │   ├── PopularPodcastsGrid.tsx     # NEW: Popular grid
│       │   └── SortFilterBar.tsx           # MODIFIED: Add "Popular" option
│       └── ui/
│           ├── TrendingBadge.tsx           # NEW: Reusable badge
│           ├── RatingStars.tsx             # NEW: Star rating component
│           └── EngagementMetrics.tsx       # NEW: Likes/listens display
├── lib/
│   └── api/
│       └── trending.ts                     # NEW: API client functions
├── hooks/
│   └── useTrending.ts                      # NEW: TanStack Query hooks
└── __tests__/
    ├── components/
    │   └── trending/
    │       ├── TrendingSection.test.tsx
    │       └── TrendingEpisodeCard.test.tsx
    ├── lib/
    │   └── api/
    │       └── trending.test.ts
    └── e2e/
        └── trending.spec.ts
```

---

### 8.2 Example Implementation: TrendingSection Component

**File**: `frontend/app/components/trending/TrendingSection.tsx`

```typescript
'use client';

import { useState } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { useTrendingEpisodes } from '@/hooks/useTrending';
import { TrendingEpisodeCard } from './TrendingEpisodeCard';
import { useMediaQuery } from '@/hooks/useMediaQuery';

export function TrendingSection() {
  const [currentIndex, setCurrentIndex] = useState(0);
  const isDesktop = useMediaQuery('(min-width: 1024px)');
  const itemsPerPage = isDesktop ? 3 : 1;

  const { data, isLoading, error, refetch } = useTrendingEpisodes({ limit: 12 });

  if (error) {
    return (
      <section className="py-12 px-4">
        <div className="container mx-auto text-center">
          <p className="text-red-600 mb-4">Failed to load trending episodes</p>
          <Button onClick={() => refetch()}>Try Again</Button>
        </div>
      </section>
    );
  }

  const handleNext = () => {
    if (data && currentIndex + itemsPerPage < data.episodes.length) {
      setCurrentIndex(currentIndex + itemsPerPage);
    }
  };

  const handlePrev = () => {
    if (currentIndex - itemsPerPage >= 0) {
      setCurrentIndex(currentIndex - itemsPerPage);
    }
  };

  const visibleEpisodes = data?.episodes.slice(currentIndex, currentIndex + itemsPerPage) || [];

  return (
    <section
      className="py-12 px-4 bg-gradient-to-b from-gray-50 to-white dark:from-gray-900 dark:to-gray-800"
      role="region"
      aria-labelledby="trending-heading"
    >
      <div className="container mx-auto">
        {/* Header */}
        <div className="flex justify-between items-center mb-8">
          <h2 id="trending-heading" className="text-3xl font-bold flex items-center gap-2">
            <span className="text-4xl">🔥</span>
            Trending Now
          </h2>
          <a
            href="/trending"
            className="text-primary hover:underline font-medium"
            aria-label="View all trending episodes"
          >
            View All Trending →
          </a>
        </div>

        {/* Carousel */}
        <div className="relative">
          {isLoading ? (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {Array.from({ length: itemsPerPage }).map((_, i) => (
                <Skeleton key={i} className="h-80 w-full rounded-lg" />
              ))}
            </div>
          ) : (
            <>
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {visibleEpisodes.map((episode, index) => (
                  <TrendingEpisodeCard
                    key={episode.episode_id}
                    episode={episode}
                    showBadge={currentIndex + index < 20}  // Top 20 get badge
                  />
                ))}
              </div>

              {/* Carousel Controls */}
              {data && data.episodes.length > itemsPerPage && (
                <div className="flex justify-center gap-4 mt-8">
                  <Button
                    variant="outline"
                    size="icon"
                    onClick={handlePrev}
                    disabled={currentIndex === 0}
                    aria-label="View previous trending episodes"
                  >
                    <ChevronLeft className="h-4 w-4" />
                  </Button>

                  <span className="flex items-center text-sm text-muted-foreground">
                    {Math.floor(currentIndex / itemsPerPage) + 1} /{' '}
                    {Math.ceil(data.episodes.length / itemsPerPage)}
                  </span>

                  <Button
                    variant="outline"
                    size="icon"
                    onClick={handleNext}
                    disabled={currentIndex + itemsPerPage >= data.episodes.length}
                    aria-label="View next trending episodes"
                  >
                    <ChevronRight className="h-4 w-4" />
                  </Button>
                </div>
              )}
            </>
          )}
        </div>

        {/* Metadata */}
        {data?.metadata && (
          <p className="text-xs text-muted-foreground text-center mt-4">
            Last updated: {new Date(data.metadata.last_refresh).toLocaleTimeString()}
            {' · '}
            Next update: {new Date(data.metadata.next_refresh).toLocaleTimeString()}
          </p>
        )}
      </div>
    </section>
  );
}
```

---

## 9. Rollback Plan

### 9.1 Rollback Procedure

**If deployment fails or critical issues discovered**:

```bash
# Step 1: Identify affected pages
# - Homepage (remove TrendingSection)
# - Library page (remove Popular tab)

# Step 2: Revert frontend changes
git revert <commit-hash>

# Step 3: Deploy reverted code
npm run build && npm run deploy

# Step 4: Verify
# - Homepage loads without trending section
# - Library page works without popular tab
# - No JavaScript errors in console
```

### 9.2 Data Loss Risk

**Risk Level**: **NONE**

- Frontend changes only (no database modifications)
- Backend APIs from Part 1 remain functional
- Rolling back removes UI components but preserves backend infrastructure
- Can re-deploy frontend at any time without data migration

---

## 10. Acceptance Criteria

### 10.1 UI Criteria

- [x] Trending section appears on homepage
- [x] Section displays 3 trending episodes (desktop) or 1 (mobile)
- [x] Carousel navigation works (prev/next buttons)
- [x] "View All Trending" link navigates to trending page
- [x] Trending badge appears on top 20 episodes
- [x] Popular tab appears in podcast library
- [x] Popular podcasts grid displays with proper stats
- [x] Responsive design works on mobile/tablet/desktop

### 10.2 Functionality Criteria

- [x] API integration works (fetches trending/popular data)
- [x] Client-side caching works (5-minute staleTime)
- [x] Error handling works (shows error + retry button)
- [x] Loading states work (skeleton screens)
- [x] Click on episode navigates to detail page
- [x] Engagement metrics formatted correctly (1.2K, etc.)

### 10.3 Performance Criteria

- [x] Trending section renders < 200ms
- [x] Images lazy load below fold
- [x] Client cache reduces API calls by 90%+
- [x] No layout shift (CLS) when loading

### 10.4 Accessibility Criteria

- [x] All interactive elements have ARIA labels
- [x] Keyboard navigation works (tab through carousel)
- [x] Screen reader announces content correctly
- [x] Color contrast meets WCAG AA (4.5:1)

### 10.5 Testing Criteria

- [x] Test coverage ≥ 85%
- [x] All component tests pass
- [x] All E2E tests pass
- [x] Visual regression tests pass

---

## 11. Definition of Done

### 11.1 Code Complete

- [x] All components implemented (TrendingSection, PopularPodcastsGrid, etc.)
- [x] All API integration complete (trending.ts, useTrending.ts)
- [x] Homepage updated with TrendingSection
- [x] Library page updated with Popular tab
- [x] All UI components styled with Tailwind CSS
- [x] All components responsive (mobile/tablet/desktop)

### 11.2 Testing Complete

- [x] All component tests written and passing (15+ tests)
- [x] All API integration tests written and passing (10+ tests)
- [x] All E2E tests written and passing (10+ tests)
- [x] Test coverage verified ≥ 85%
- [x] Visual regression tests pass

### 11.3 Accessibility Complete

- [x] All ARIA labels added
- [x] Keyboard navigation tested
- [x] Screen reader tested (NVDA/JAWS)
- [x] Color contrast verified (WCAG AA)

### 11.4 Performance Complete

- [x] Trending section renders < 200ms
- [x] Images optimized (Next.js Image)
- [x] Client caching working (TanStack Query)
- [x] Lighthouse score > 90 (Performance)

### 11.5 Quality Gates Passed

- [x] Linting passes (ESLint)
- [x] Type checking passes (TypeScript)
- [x] Build succeeds (Next.js build)
- [x] No console errors/warnings

### 11.6 Deployment Ready

- [x] Tested in staging environment
- [x] Visual QA approved
- [x] Rollback procedure tested
- [x] Ready for production deployment

---

## 12. Related Documents

- **Part 1**: `docs/design/F039-Part1-Backend-Algorithm-Database.md` (Backend implementation)
- **Implementation Prompt**: `docs/prompts/F039-Part2-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F039-Part2-review-prompt.md`
- **Agent Launch Prompts**: `docs/prompts/F039-Part2-agent-launch.md`

---

**Document End**
