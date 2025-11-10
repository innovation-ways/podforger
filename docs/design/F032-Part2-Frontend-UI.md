# F032-Part2: Episode Bookmarking/Favorites - Frontend UI

**Feature ID**: F032-Part2
**Feature Name**: Episode Bookmarking/Favorites - Frontend UI
**Part**: 2 of 2 (Frontend Integration & User Interface)
**Priority**: HIGH
**Effort**: Small (1-2 days)
**Status**: Design Complete - Ready for Implementation
**Created**: 2025-11-10
**Dependencies**: F032-Part1 (Backend API must be complete and deployed)

---

## Table of Contents

1. [Overview](#overview)
2. [Objectives](#objectives)
3. [User Stories](#user-stories)
4. [Component Architecture](#component-architecture)
5. [UI Components](#ui-components)
6. [State Management](#state-management)
7. [API Integration](#api-integration)
8. [User Flows](#user-flows)
9. [Accessibility](#accessibility)
10. [Test Requirements](#test-requirements)
11. [Success Criteria](#success-criteria)
12. [Implementation Checklist](#implementation-checklist)

---

## Overview

### Feature Description

Part 2 implements the user-facing frontend for episode bookmarking/favorites. Users can bookmark episodes with a single click, view their bookmarked episodes on a dedicated Favorites page, and unbookmark episodes from multiple locations. The implementation uses optimistic UI for instant feedback and TanStack Query for robust state management.

### Scope

**In Scope (Part 2)**:
- BookmarkButton component with heart icon
- Optimistic UI (instant visual feedback)
- Favorites page (`/app/favorites/page.tsx`)
- TanStack Query hooks for API integration
- Integration with episode cards/detail pages
- Loading states and error handling
- Empty state for "No bookmarks yet"
- E2E tests (Playwright)

**Out of Scope (Part 2)**:
- Bookmark count display (future enhancement)
- Bookmark collections/playlists (F050)
- Sharing bookmarks with others (future)
- Backend API (completed in Part 1)

### User Value

Users can instantly bookmark episodes they want to revisit, creating a personal collection accessible from a dedicated Favorites page. The optimistic UI provides immediate feedback, making the experience feel fast and responsive.

---

## Objectives

### Primary Objectives

1. **Instant Feedback**: Bookmark actions feel immediate (< 100ms perceived response)
2. **Reliable Syncing**: Bookmark state syncs across tabs and devices
3. **Discoverable**: Bookmark button is easy to find and use
4. **Accessible**: Keyboard navigation and screen reader support

### Non-Functional Requirements

- **Performance**: Optimistic UI updates within 50ms
- **Accessibility**: WCAG 2.1 AA compliance
- **Browser Support**: Chrome, Firefox, Safari, Edge (latest 2 versions)
- **Mobile Responsive**: Works on screens 320px and wider
- **Test Coverage**: 85%+ for new components

---

## User Stories

### Story 1: Bookmark an Episode

**As a** registered user
**I want to** bookmark an episode by clicking a heart icon
**So that** I can save it to my Favorites for easy access later

**Acceptance Criteria**:
- [ ] Heart icon visible on episode cards and detail pages
- [ ] Clicking unfilled heart bookmarks the episode instantly
- [ ] Heart fills with animation on successful bookmark
- [ ] Toast notification: "Added to Favorites"
- [ ] Bookmark persists across page reloads
- [ ] Works on both desktop and mobile

---

### Story 2: View Favorites Page

**As a** registered user
**I want to** view all my bookmarked episodes in one place
**So that** I can easily find episodes I want to revisit

**Acceptance Criteria**:
- [ ] Favorites page accessible at `/favorites`
- [ ] Shows all bookmarked episodes ordered by most recent first
- [ ] Each episode shows: title, podcast, duration, bookmark date
- [ ] Clicking episode navigates to episode detail page
- [ ] Pagination works for > 20 bookmarks
- [ ] Empty state shown when no bookmarks: "No favorites yet. Start bookmarking episodes!"

---

### Story 3: Unbookmark an Episode

**As a** registered user
**I want to** remove an episode from my bookmarks
**So that** I can keep my Favorites list curated

**Acceptance Criteria**:
- [ ] Clicking filled heart unbookmarks instantly
- [ ] Heart empties with animation on successful unbookmark
- [ ] Toast notification: "Removed from Favorites"
- [ ] Works from episode cards, detail pages, and Favorites page
- [ ] Episode removed from Favorites page immediately (optimistic UI)
- [ ] Unbookmark persists across page reloads

---

### Story 4: Bookmark State Syncs

**As a** registered user
**I want** bookmark state to sync across all my open tabs
**So that** I see consistent state everywhere

**Acceptance Criteria**:
- [ ] Bookmarking in Tab A updates heart icon in Tab B
- [ ] Favorites page in Tab B updates when bookmarking in Tab A
- [ ] Syncing happens within 1-2 seconds
- [ ] No stale data after tab focus

---

## Component Architecture

### Directory Structure

```
frontend/
├── app/
│   ├── favorites/
│   │   └── page.tsx                    # Favorites page
│   └── episodes/
│       └── [id]/
│           └── page.tsx                # Episode detail (add bookmark button)
├── components/
│   ├── bookmarks/
│   │   ├── BookmarkButton.tsx          # Main bookmark button component
│   │   ├── BookmarkButton.test.tsx     # Component tests
│   │   └── index.ts                    # Barrel export
│   └── episodes/
│       ├── EpisodeCard.tsx             # Modified to include bookmark button
│       └── EpisodeList.tsx             # Used in favorites page
├── hooks/
│   ├── useBookmarks.ts                 # TanStack Query hooks
│   └── useBookmarks.test.ts            # Hook tests
├── lib/
│   └── api/
│       ├── bookmarks.ts                # API client functions
│       └── bookmarks.test.ts           # API client tests
└── tests/
    └── e2e/
        └── bookmarks.spec.ts           # E2E tests (Playwright)
```

---

## UI Components

### 1. BookmarkButton Component

**File**: `frontend/components/bookmarks/BookmarkButton.tsx`

**Purpose**: Reusable button to bookmark/unbookmark an episode with optimistic UI

**Props**:
```typescript
interface BookmarkButtonProps {
  episodeId: number;
  isBookmarked?: boolean;  // Initial state (if known)
  size?: 'sm' | 'md' | 'lg';
  variant?: 'icon-only' | 'with-text';
  className?: string;
  onBookmarkChange?: (bookmarked: boolean) => void;
}
```

**Features**:
- Heart icon (unfilled when not bookmarked, filled when bookmarked)
- Hover effect: scale 1.1
- Click animation: scale down to 0.9, then bounce to 1.2, settle at 1.0
- Loading state: subtle pulse animation
- Error state: shake animation + revert to previous state
- Optimistic UI: instant visual update before API response
- Keyboard accessible: Enter/Space to toggle
- Screen reader: "Bookmark episode" / "Remove from favorites"

**States**:
1. **Unbookmarked**: Empty heart outline
2. **Bookmarked**: Filled heart (red color)
3. **Loading**: Pulse animation during API call
4. **Error**: Shake animation, revert to previous state

**Variants**:
```typescript
// Icon only (default for episode cards)
<BookmarkButton episodeId={123} size="md" variant="icon-only" />

// With text (for episode detail pages)
<BookmarkButton episodeId={123} size="lg" variant="with-text" />
// Shows: ❤️ "Add to Favorites" or "Remove from Favorites"
```

**Implementation**:
```tsx
import { Heart } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useToast } from '@/components/ui/use-toast';
import { useBookmark } from '@/hooks/useBookmarks';
import { cn } from '@/lib/utils';

export function BookmarkButton({
  episodeId,
  isBookmarked: initialBookmarked,
  size = 'md',
  variant = 'icon-only',
  className,
  onBookmarkChange,
}: BookmarkButtonProps) {
  const { toast } = useToast();
  const {
    isBookmarked,
    toggleBookmark,
    isLoading,
  } = useBookmark(episodeId, initialBookmarked);

  const handleClick = async () => {
    try {
      await toggleBookmark();
      onBookmarkChange?.(isBookmarked);

      toast({
        title: isBookmarked ? "Removed from Favorites" : "Added to Favorites",
        duration: 2000,
      });
    } catch (error) {
      toast({
        title: "Error",
        description: "Failed to update bookmark. Please try again.",
        variant: "destructive",
      });
    }
  };

  const iconSize = {
    sm: 16,
    md: 20,
    lg: 24,
  }[size];

  return (
    <Button
      variant="ghost"
      size={size}
      onClick={handleClick}
      disabled={isLoading}
      className={cn(
        "transition-transform hover:scale-110",
        isBookmarked && "text-red-500",
        className
      )}
      aria-label={isBookmarked ? "Remove from favorites" : "Bookmark episode"}
    >
      <Heart
        size={iconSize}
        fill={isBookmarked ? "currentColor" : "none"}
        className={cn(
          "transition-all",
          isLoading && "animate-pulse"
        )}
      />
      {variant === 'with-text' && (
        <span className="ml-2">
          {isBookmarked ? "Remove from Favorites" : "Add to Favorites"}
        </span>
      )}
    </Button>
  );
}
```

---

### 2. Favorites Page

**File**: `frontend/app/favorites/page.tsx`

**Purpose**: Dedicated page showing all user bookmarks with pagination

**Features**:
- Page title: "My Favorites"
- Breadcrumb: Home > Favorites
- Episode count: "X episodes"
- Sorting: Most recently bookmarked first (DESC)
- Pagination: 20 episodes per page
- Episode cards with bookmark buttons
- Empty state with illustration
- Loading skeleton during initial fetch
- Error state with retry button

**Layout**:
```
┌─────────────────────────────────────────────┐
│  Home > Favorites                           │
├─────────────────────────────────────────────┤
│  My Favorites                               │
│  25 episodes                                │
├─────────────────────────────────────────────┤
│  ┌────────────────────────────────────┐    │
│  │ [Cover] Episode Title       ❤️ 💾  │    │
│  │         Podcast Name               │    │
│  │         30 min • Nov 10, 2025      │    │
│  └────────────────────────────────────┘    │
│  ┌────────────────────────────────────┐    │
│  │ [Cover] Another Episode     ❤️ 💾  │    │
│  │         Another Podcast            │    │
│  │         45 min • Nov 9, 2025       │    │
│  └────────────────────────────────────┘    │
│                                             │
│  [< Previous] [1] [2] [Next >]              │
└─────────────────────────────────────────────┘
```

**Empty State**:
```
┌─────────────────────────────────────────────┐
│  My Favorites                               │
│  0 episodes                                 │
├─────────────────────────────────────────────┤
│                                             │
│          [Bookmark Icon Illustration]       │
│                                             │
│       No favorites yet                      │
│                                             │
│  Start bookmarking episodes to build your   │
│  personal collection of favorites!          │
│                                             │
│  [Browse Episodes Button]                   │
│                                             │
└─────────────────────────────────────────────┘
```

**Implementation**:
```tsx
'use client';

import { useBookmarks } from '@/hooks/useBookmarks';
import { EpisodeCard } from '@/components/episodes/EpisodeCard';
import { Skeleton } from '@/components/ui/skeleton';
import { Button } from '@/components/ui/button';
import { Heart } from 'lucide-react';
import Link from 'next/link';

export default function FavoritesPage() {
  const { bookmarks, isLoading, error, hasNextPage, fetchNextPage } = useBookmarks();

  if (isLoading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold mb-6">My Favorites</h1>
        <div className="grid gap-4">
          {[...Array(5)].map((_, i) => (
            <Skeleton key={i} className="h-32 w-full" />
          ))}
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="container mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold mb-6">My Favorites</h1>
        <div className="text-center py-12">
          <p className="text-destructive mb-4">Failed to load bookmarks</p>
          <Button onClick={() => window.location.reload()}>Retry</Button>
        </div>
      </div>
    );
  }

  if (bookmarks.length === 0) {
    return (
      <div className="container mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold mb-6">My Favorites</h1>
        <div className="text-center py-12">
          <Heart className="mx-auto mb-4 text-muted-foreground" size={64} />
          <h2 className="text-2xl font-semibold mb-2">No favorites yet</h2>
          <p className="text-muted-foreground mb-6">
            Start bookmarking episodes to build your personal collection!
          </p>
          <Button asChild>
            <Link href="/discover">Browse Episodes</Link>
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-2">My Favorites</h1>
      <p className="text-muted-foreground mb-6">
        {bookmarks.length} {bookmarks.length === 1 ? 'episode' : 'episodes'}
      </p>

      <div className="grid gap-4">
        {bookmarks.map((bookmark) => (
          <EpisodeCard
            key={bookmark.episodeId}
            episode={bookmark}
            showBookmark={true}
          />
        ))}
      </div>

      {hasNextPage && (
        <div className="mt-8 text-center">
          <Button onClick={() => fetchNextPage()}>
            Load More
          </Button>
        </div>
      )}
    </div>
  );
}
```

---

## State Management

### TanStack Query Hooks

**File**: `frontend/hooks/useBookmarks.ts`

**Purpose**: Centralized hooks for bookmark operations with caching and optimistic updates

**Hooks Provided**:

1. **`useBookmark(episodeId, initialBookmarked?)`**: Single bookmark status + toggle
2. **`useBookmarks(options?)`**: List all user bookmarks with pagination
3. **`useBookmarkStatus(episodeId)`**: Check if episode is bookmarked (for read-only displays)

**Implementation**:

```typescript
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { bookmarksApi } from '@/lib/api/bookmarks';

// Query keys
const BOOKMARKS_KEYS = {
  all: ['bookmarks'] as const,
  lists: () => [...BOOKMARKS_KEYS.all, 'list'] as const,
  list: (page: number) => [...BOOKMARKS_KEYS.lists(), page] as const,
  status: (episodeId: number) => [...BOOKMARKS_KEYS.all, 'status', episodeId] as const,
};

// Hook 1: Single bookmark with toggle
export function useBookmark(episodeId: number, initialBookmarked?: boolean) {
  const queryClient = useQueryClient();

  // Query bookmark status
  const { data: status, isLoading } = useQuery({
    queryKey: BOOKMARKS_KEYS.status(episodeId),
    queryFn: () => bookmarksApi.checkStatus(episodeId),
    initialData: initialBookmarked !== undefined
      ? { isBookmarked: initialBookmarked, bookmarkId: null }
      : undefined,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  // Create bookmark mutation
  const createMutation = useMutation({
    mutationFn: () => bookmarksApi.create(episodeId),
    onMutate: async () => {
      // Optimistic update
      await queryClient.cancelQueries({ queryKey: BOOKMARKS_KEYS.status(episodeId) });

      const previousStatus = queryClient.getQueryData(BOOKMARKS_KEYS.status(episodeId));

      queryClient.setQueryData(BOOKMARKS_KEYS.status(episodeId), {
        isBookmarked: true,
        bookmarkId: null, // Will be updated on success
      });

      return { previousStatus };
    },
    onError: (err, variables, context) => {
      // Revert optimistic update on error
      queryClient.setQueryData(
        BOOKMARKS_KEYS.status(episodeId),
        context?.previousStatus
      );
    },
    onSuccess: (data) => {
      // Update with real bookmark ID
      queryClient.setQueryData(BOOKMARKS_KEYS.status(episodeId), {
        isBookmarked: true,
        bookmarkId: data.bookmarkId,
      });

      // Invalidate bookmarks list
      queryClient.invalidateQueries({ queryKey: BOOKMARKS_KEYS.lists() });
    },
  });

  // Delete bookmark mutation
  const deleteMutation = useMutation({
    mutationFn: () => bookmarksApi.delete(status?.bookmarkId!),
    onMutate: async () => {
      // Optimistic update
      await queryClient.cancelQueries({ queryKey: BOOKMARKS_KEYS.status(episodeId) });

      const previousStatus = queryClient.getQueryData(BOOKMARKS_KEYS.status(episodeId));

      queryClient.setQueryData(BOOKMARKS_KEYS.status(episodeId), {
        isBookmarked: false,
        bookmarkId: null,
      });

      return { previousStatus };
    },
    onError: (err, variables, context) => {
      // Revert optimistic update on error
      queryClient.setQueryData(
        BOOKMARKS_KEYS.status(episodeId),
        context?.previousStatus
      );
    },
    onSuccess: () => {
      // Invalidate bookmarks list
      queryClient.invalidateQueries({ queryKey: BOOKMARKS_KEYS.lists() });
    },
  });

  const toggleBookmark = async () => {
    if (status?.isBookmarked) {
      await deleteMutation.mutateAsync();
    } else {
      await createMutation.mutateAsync();
    }
  };

  return {
    isBookmarked: status?.isBookmarked ?? false,
    bookmarkId: status?.bookmarkId,
    isLoading: isLoading || createMutation.isPending || deleteMutation.isPending,
    toggleBookmark,
  };
}

// Hook 2: List all bookmarks with pagination
export function useBookmarks(options?: { page?: number; pageSize?: number }) {
  const { page = 1, pageSize = 20 } = options ?? {};

  return useQuery({
    queryKey: BOOKMARKS_KEYS.list(page),
    queryFn: () => bookmarksApi.list(page, pageSize),
    staleTime: 2 * 60 * 1000, // 2 minutes
  });
}

// Hook 3: Read-only bookmark status
export function useBookmarkStatus(episodeId: number) {
  return useQuery({
    queryKey: BOOKMARKS_KEYS.status(episodeId),
    queryFn: () => bookmarksApi.checkStatus(episodeId),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}
```

---

## API Integration

### API Client Functions

**File**: `frontend/lib/api/bookmarks.ts`

**Purpose**: Type-safe API client functions for bookmark operations

```typescript
import { apiClient } from './client';

export interface BookmarkResponse {
  bookmarkId: number;
  userId: number;
  episodeId: number;
  bookmarkedAt: string;
}

export interface BookmarkWithEpisode {
  bookmarkId: number;
  episodeId: number;
  episodeTitle: string;
  episodeDescription?: string;
  podcastId: number;
  podcastTitle: string;
  audioDurationSeconds?: number;
  bookmarkedAt: string;
}

export interface BookmarkListResponse {
  bookmarks: BookmarkWithEpisode[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}

export interface BookmarkStatusResponse {
  isBookmarked: boolean;
  bookmarkId: number | null;
}

export const bookmarksApi = {
  /**
   * Create a bookmark for an episode
   */
  async create(episodeId: number): Promise<BookmarkResponse> {
    const response = await apiClient.post('/bookmarks', {
      episode_id: episodeId,
    });
    return response.data;
  },

  /**
   * Delete a bookmark
   */
  async delete(bookmarkId: number): Promise<void> {
    await apiClient.delete(`/bookmarks/${bookmarkId}`);
  },

  /**
   * List user's bookmarks with pagination
   */
  async list(page = 1, pageSize = 20): Promise<BookmarkListResponse> {
    const response = await apiClient.get('/bookmarks', {
      params: { page, page_size: pageSize },
    });
    return response.data;
  },

  /**
   * Check if episode is bookmarked
   */
  async checkStatus(episodeId: number): Promise<BookmarkStatusResponse> {
    const response = await apiClient.get(`/bookmarks/status/${episodeId}`);
    return response.data;
  },
};
```

---

## User Flows

### Flow 1: Bookmark an Episode from Episode Card

```
1. User sees episode card with empty heart icon
2. User hovers over heart → tooltip "Bookmark episode"
3. User clicks heart
4. Heart fills immediately (optimistic UI)
5. API call sent in background
6. Toast notification: "Added to Favorites"
7. On success: Bookmark persists
8. On error: Heart reverts to empty, toast "Failed to bookmark"
```

### Flow 2: View Favorites Page

```
1. User clicks "Favorites" in navigation
2. Navigate to /favorites
3. Show loading skeletons while fetching
4. Display bookmarked episodes (newest first)
5. Each card shows bookmark date
6. User can click episode to view details
7. User can unbookmark from this page
```

### Flow 3: Unbookmark from Favorites Page

```
1. User on /favorites page
2. User clicks filled heart on an episode
3. Heart empties immediately (optimistic UI)
4. Episode fades out and is removed from list
5. API call sent in background
6. Toast notification: "Removed from Favorites"
7. Episode count updates
8. On error: Episode reappears, toast "Failed to remove"
```

---

## Accessibility

### Keyboard Navigation

- **Tab**: Focus bookmark button
- **Enter / Space**: Toggle bookmark
- **Escape**: Close any error toast

### Screen Reader Support

```tsx
// Bookmark button
<button
  aria-label={isBookmarked ? "Remove from favorites" : "Bookmark episode"}
  aria-pressed={isBookmarked}
>
  <Heart aria-hidden="true" />
</button>

// Favorites page
<main aria-labelledby="favorites-title">
  <h1 id="favorites-title">My Favorites</h1>
  <div role="list" aria-label="Bookmarked episodes">
    {bookmarks.map((bookmark) => (
      <div key={bookmark.bookmarkId} role="listitem">
        {/* Episode card */}
      </div>
    ))}
  </div>
</main>
```

### WCAG 2.1 AA Compliance

- ✅ Color contrast ratio ≥ 4.5:1 for text
- ✅ Focus indicators visible on keyboard navigation
- ✅ Touch targets ≥ 44x44px on mobile
- ✅ No functionality relying solely on color
- ✅ Error messages announced to screen readers

---

## Test Requirements

### Component Tests (Vitest + Testing Library)

**File**: `frontend/components/bookmarks/BookmarkButton.test.tsx`

Test coverage must include:

1. **BookmarkButton Tests** (10 tests):
   - ✅ Renders with correct initial state (bookmarked/unbookmarked)
   - ✅ Clicking unbookmarked heart bookmarks the episode
   - ✅ Clicking bookmarked heart unbookmarks the episode
   - ✅ Shows loading state during API call
   - ✅ Shows error state on API failure
   - ✅ Reverts optimistic update on error
   - ✅ Calls onBookmarkChange callback
   - ✅ Keyboard accessible (Enter/Space)
   - ✅ Screen reader announces state changes
   - ✅ Renders different sizes correctly

2. **Favorites Page Tests** (8 tests):
   - ✅ Renders loading state initially
   - ✅ Renders bookmarked episodes after fetch
   - ✅ Renders empty state when no bookmarks
   - ✅ Pagination works correctly
   - ✅ Unbookmarking removes episode from list
   - ✅ Renders error state on fetch failure
   - ✅ Retry button reloads on error
   - ✅ Episode count updates correctly

**Target: 18 component tests, 85%+ coverage**

### Hook Tests

**File**: `frontend/hooks/useBookmarks.test.ts`

Test coverage must include:

1. **useBookmark Hook Tests** (8 tests):
   - ✅ Returns correct initial bookmark status
   - ✅ toggleBookmark creates bookmark when unbookmarked
   - ✅ toggleBookmark deletes bookmark when bookmarked
   - ✅ Optimistic update applied immediately
   - ✅ Optimistic update reverted on error
   - ✅ Query invalidated on success
   - ✅ isLoading true during mutation
   - ✅ Error state handled correctly

2. **useBookmarks Hook Tests** (5 tests):
   - ✅ Fetches bookmarks list with pagination
   - ✅ Returns correct page data
   - ✅ isLoading true initially
   - ✅ Error state handled correctly
   - ✅ Data cached correctly

**Target: 13 hook tests, 90%+ coverage**

### E2E Tests (Playwright)

**File**: `frontend/tests/e2e/bookmarks.spec.ts`

Test coverage must include:

1. **Bookmark Flow Tests** (6 tests):
   - ✅ User can bookmark an episode from episode card
   - ✅ Bookmark persists after page reload
   - ✅ User can view all bookmarks on Favorites page
   - ✅ User can unbookmark from Favorites page
   - ✅ Bookmark count updates correctly
   - ✅ Empty state shows when all bookmarks removed

2. **Cross-Tab Sync Tests** (2 tests):
   - ✅ Bookmarking in Tab A updates Tab B
   - ✅ Unbookmarking in Tab A updates Tab B

3. **Error Handling Tests** (3 tests):
   - ✅ Error shown when bookmark API fails
   - ✅ Optimistic update reverted on error
   - ✅ Retry works after error

**Target: 11 E2E tests**

---

## Success Criteria

### Functional Requirements

- ✅ Users can bookmark episodes with one click
- ✅ Bookmark button appears on episode cards and detail pages
- ✅ Optimistic UI provides instant feedback (<100ms)
- ✅ Favorites page lists all bookmarked episodes
- ✅ Users can unbookmark from multiple locations
- ✅ Pagination works for > 20 bookmarks
- ✅ Empty state shown when no bookmarks
- ✅ Bookmark state syncs across tabs

### Non-Functional Requirements

- ✅ Optimistic UI updates within 50ms
- ✅ WCAG 2.1 AA accessibility compliance
- ✅ Works on mobile (320px+)
- ✅ Test coverage ≥85% for components
- ✅ All E2E tests pass
- ✅ No console errors or warnings

### User Experience Requirements

- ✅ Bookmark action feels instant and responsive
- ✅ Visual feedback confirms action (toast notification)
- ✅ Heart icon animation delightful but not distracting
- ✅ Error states clearly communicate what went wrong
- ✅ Loading states don't block user interaction

---

## Implementation Checklist

### Component Development
- [ ] Create `BookmarkButton` component with all variants
- [ ] Add hover/click animations
- [ ] Implement optimistic UI logic
- [ ] Add keyboard accessibility
- [ ] Add screen reader announcements
- [ ] Write 10 component tests

### Favorites Page
- [ ] Create Favorites page component
- [ ] Implement pagination
- [ ] Add loading skeletons
- [ ] Add empty state illustration
- [ ] Add error state with retry
- [ ] Write 8 component tests

### State Management
- [ ] Create TanStack Query hooks
- [ ] Implement optimistic updates
- [ ] Set up query invalidation
- [ ] Configure cache staleness
- [ ] Write 13 hook tests

### API Integration
- [ ] Create API client functions
- [ ] Add TypeScript interfaces
- [ ] Handle error responses
- [ ] Test API client

### Integration
- [ ] Add bookmark button to episode cards
- [ ] Add bookmark button to episode detail pages
- [ ] Add Favorites link to navigation
- [ ] Test cross-component interactions

### Testing
- [ ] Write 18 component tests
- [ ] Write 13 hook tests
- [ ] Write 11 E2E tests (Playwright)
- [ ] Verify 85%+ test coverage

### Accessibility
- [ ] Add ARIA labels
- [ ] Test keyboard navigation
- [ ] Test with screen reader
- [ ] Verify color contrast
- [ ] Check touch target sizes

### Polish
- [ ] Add animations
- [ ] Add toast notifications
- [ ] Test on mobile devices
- [ ] Fix any console warnings
- [ ] Review with design team

---

**Document End - F032-Part2**
