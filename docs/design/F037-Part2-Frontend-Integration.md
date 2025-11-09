# Design Document: F037-Part2 - Episode Likes/Reactions (Frontend)

**Feature ID**: F037-Part2
**Feature Name**: Episode Likes/Reactions - Frontend Integration
**Priority**: MEDIUM
**Effort Estimate**: Small-Medium (0.5-1 day)
**Dependencies**: F037-Part1 (Backend + API) - MUST BE COMPLETE
**Phase**: 2 Completion
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Implement frontend UI components and user experience for episode likes/reactions, enabling users to like/unlike episodes, view like counts, and discover popular content.

### 1.2 Problem Statement

**Current State**:
- Backend APIs are complete (F037-Part1)
- No frontend UI to interact with episode likes
- Users cannot express appreciation for episodes
- No visual feedback for like counts
- No way to browse popular/liked episodes

**Consequences Without Frontend UI**:
1. **Unusable Feature**: Backend APIs exist but users can't access them
2. **No User Engagement**: No visual way to interact with episodes
3. **Missing Social Proof**: Can't see which episodes are popular
4. **Incomplete Feature**: F037 not usable until frontend complete

### 1.3 Goals

**Primary Goals**:
- Render like button on all episode cards/pages
- Show like count prominently
- Toggle like/unlike with single click (optimistic UI)
- Display user's liked episodes in dedicated page
- Surface popular episodes based on likes
- Provide instant visual feedback (<100ms perceived latency)

**Secondary Goals**:
- Accessible (keyboard navigation, ARIA labels, screen reader support)
- Mobile responsive (touch targets ≥44px)
- Loading states during API calls
- Error handling with user-friendly messages
- Animations for like action (heart animation)

### 1.4 Non-Goals

- **Real-time like count updates** (websockets) - Future enhancement
- **Like notifications** (F048) - Separate notification feature
- **Multiple reaction types** (heart, fire, etc.) - Keep simple for MVP
- **Like activity feed** (F049) - Separate activity feed feature
- **Social sharing** (share liked episodes) - Future enhancement

### 1.5 Success Criteria

✅ Like button renders on episode cards and episode detail page
✅ Clicking like button updates UI immediately (<100ms perceived latency)
✅ Like count displays correctly (0, 1, 42, 1.2K, etc.)
✅ User can view their liked episodes (/liked-episodes page)
✅ Popular episodes section displays episodes sorted by likes
✅ Accessible (keyboard nav, ARIA, screen reader tested)
✅ Mobile responsive (works on 320px-2560px viewports)
✅ Component tests pass (React Testing Library)
✅ E2E tests pass (Playwright: like/unlike flow)
✅ Error states handled gracefully (API failures, network errors)
✅ Loading states prevent double-clicks

---

## 2. Database Changes

**No database changes** (frontend only).

Backend database already configured in F037-Part1.

---

## 3. Frontend Components

### 3.1 Component Architecture

**Component Hierarchy**:
```
<EpisodeCard>
├── <LikeButton> ← New component
└── <LikeCount> ← New component

<EpisodeDetailPage>
├── <LikeButton> ← Reuse component
└── <LikeCount> ← Reuse component

<LikedEpisodesPage> ← New page
└── <EpisodeCard[]> (filtered)

<PopularEpisodesSection> ← New section
└── <EpisodeCard[]> (sorted by likes)
```

---

### 3.2 Component: `<LikeButton>`

**Purpose**: Toggle like/unlike for an episode with visual feedback.

**Location**: `frontend/components/episodes/LikeButton.tsx`

**Props**:
```typescript
interface LikeButtonProps {
  episodeId: number;
  initialLiked: boolean;         // Initial liked state from server
  onLikeChange?: (liked: boolean, newCount: number) => void; // Callback for parent updates
  size?: 'sm' | 'md' | 'lg';     // Button size (default: 'md')
  disabled?: boolean;             // Disable button
  className?: string;             // Additional CSS classes
}
```

**State**:
```typescript
const [isLiked, setIsLiked] = useState<boolean>(initialLiked);
const [isAnimating, setIsAnimating] = useState<boolean>(false);
```

**Behavior**:
1. **Initial Render**: Shows heart icon (filled if liked, outline if not)
2. **Click Event**:
   - Optimistic update: Toggle UI immediately
   - Trigger like/unlike mutation via TanStack Query
   - Show animation (heart scale + color change)
   - On success: Keep new state
   - On error: Revert to previous state + show error toast
3. **Keyboard**: Space/Enter triggers like action
4. **Loading**: Disable button during API call (prevent double-clicks)

**Visual States**:
- **Unliked**: Gray heart outline, hover → pink heart outline
- **Liked**: Pink heart filled, hover → darker pink heart filled
- **Loading**: Spinning indicator or disabled state
- **Error**: Revert to previous state + shake animation

**Accessibility**:
- `role="button"`
- `aria-label="Like episode" / "Unlike episode"`
- `aria-pressed={isLiked}`
- Keyboard accessible (Tab, Space/Enter)

**Example JSX**:
```tsx
<LikeButton
  episodeId={episode.id}
  initialLiked={episode.user_has_liked}
  onLikeChange={(liked, newCount) => {
    // Update parent state if needed
    setEpisode({ ...episode, user_has_liked: liked, like_count: newCount });
  }}
  size="md"
/>
```

---

### 3.3 Component: `<LikeCount>`

**Purpose**: Display like count with formatted numbers.

**Location**: `frontend/components/episodes/LikeCount.tsx`

**Props**:
```typescript
interface LikeCountProps {
  count: number;              // Like count (0+)
  showIcon?: boolean;         // Show heart icon (default: true)
  size?: 'sm' | 'md' | 'lg';  // Text size (default: 'md')
  className?: string;         // Additional CSS classes
}
```

**Behavior**:
- Format numbers: 0, 1, 42, 1.2K, 5.3M
- Animate count changes (smooth counter animation)
- Show heart icon (filled) next to count (optional)

**Number Formatting**:
```typescript
function formatLikeCount(count: number): string {
  if (count === 0) return '0';
  if (count < 1000) return count.toString();
  if (count < 1_000_000) return `${(count / 1000).toFixed(1)}K`;
  return `${(count / 1_000_000).toFixed(1)}M`;
}
```

**Example JSX**:
```tsx
<LikeCount
  count={episode.like_count}
  showIcon={true}
  size="md"
/>
// Renders: "❤️ 1.2K"
```

---

### 3.4 Page: `<LikedEpisodesPage>`

**Purpose**: Display all episodes the user has liked.

**Route**: `/liked-episodes` (authenticated only)

**Location**: `frontend/app/(authenticated)/liked-episodes/page.tsx`

**Layout**:
```
┌─────────────────────────────────────┐
│ My Liked Episodes                   │
├─────────────────────────────────────┤
│ Sort: [Most Recent ▼] [Episode Date]│
├─────────────────────────────────────┤
│ <EpisodeCard> (with unlike button)  │
│ <EpisodeCard>                        │
│ <EpisodeCard>                        │
│ ...                                  │
├─────────────────────────────────────┤
│ [Load More] (pagination)             │
└─────────────────────────────────────┘
```

**Features**:
- Authentication required (redirect to /login if not authenticated)
- Fetch liked episodes via API: GET /api/v1/users/me/liked-episodes
- Pagination (load 20 per page)
- Sort options:
  - Most Recent (liked_at DESC) - default
  - Episode Date (published_date DESC)
- Empty state: "You haven't liked any episodes yet"
- Loading state: Skeleton loaders
- Error state: "Failed to load liked episodes" + retry button

**TanStack Query Hook**:
```typescript
const {
  data,
  isLoading,
  isError,
  error,
  fetchNextPage,
  hasNextPage,
} = useInfiniteQuery({
  queryKey: ['liked-episodes', sortBy],
  queryFn: ({ pageParam = 0 }) => fetchLikedEpisodes({
    limit: 20,
    offset: pageParam,
    order_by: sortBy === 'recent' ? 'liked_at' : 'episode_date',
    order_direction: 'desc',
  }),
  getNextPageParam: (lastPage, pages) => {
    const totalFetched = pages.length * 20;
    return totalFetched < lastPage.total ? totalFetched : undefined;
  },
});
```

---

### 3.5 Component: `<PopularEpisodesSection>`

**Purpose**: Display popular episodes sorted by like count.

**Location**: `frontend/components/episodes/PopularEpisodesSection.tsx`

**Props**:
```typescript
interface PopularEpisodesSectionProps {
  timeWindow?: '24h' | '7d' | '30d' | 'all'; // Time filter (default: '7d')
  limit?: number;                              // Number to show (default: 10)
  minLikes?: number;                           // Minimum likes filter (default: 1)
  showTimeFilter?: boolean;                    // Show time filter dropdown (default: true)
}
```

**Layout**:
```
┌─────────────────────────────────────┐
│ 🔥 Popular Episodes                 │
│ Time: [Last 7 Days ▼]               │
├─────────────────────────────────────┤
│ 1. <EpisodeCard> (1.5K likes)       │
│ 2. <EpisodeCard> (987 likes)        │
│ 3. <EpisodeCard> (654 likes)        │
│ ...                                  │
│ 10. <EpisodeCard> (42 likes)        │
└─────────────────────────────────────┘
```

**Features**:
- Fetch popular episodes via API: GET /api/v1/episodes/popular
- Time filters: Last 24 hours, Last 7 days, Last 30 days, All time
- Show ranking numbers (1, 2, 3, ...)
- Like count displayed prominently
- Click episode → navigate to episode detail page

**TanStack Query Hook**:
```typescript
const { data, isLoading, isError } = useQuery({
  queryKey: ['popular-episodes', timeWindow, limit, minLikes],
  queryFn: () => fetchPopularEpisodes({
    time_window: timeWindow,
    limit,
    min_likes: minLikes,
  }),
  staleTime: 5 * 60 * 1000, // Cache for 5 minutes
});
```

---

## 4. API Integration (TanStack Query)

### 4.1 API Client Functions

**Location**: `frontend/lib/api/episode-likes.ts`

```typescript
import { apiClient } from './client';

interface LikeEpisodeResponse {
  episode_id: number;
  user_id: number;
  liked: boolean;
  like_count: number;
  created_at: string;
  message?: string;
}

interface LikeStatusResponse {
  episode_id: number;
  like_count: number;
  user_has_liked: boolean | null;
  trending_rank: number | null;
}

interface LikedEpisode {
  episode_id: number;
  podcast_id: number;
  title: string;
  description: string;
  audio_url: string;
  duration_seconds: number;
  published_date: string;
  like_count: number;
  liked_at: string;
}

interface PopularEpisode extends Omit<LikedEpisode, 'liked_at'> {
  trending_rank: number;
  user_has_liked: boolean;
}

// Like an episode
export async function likeEpisode(episodeId: number): Promise<LikeEpisodeResponse> {
  const response = await apiClient.post(`/api/v1/episodes/${episodeId}/like`);
  return response.data;
}

// Unlike an episode
export async function unlikeEpisode(episodeId: number): Promise<void> {
  await apiClient.delete(`/api/v1/episodes/${episodeId}/like`);
}

// Get like status
export async function getLikeStatus(episodeId: number): Promise<LikeStatusResponse> {
  const response = await apiClient.get(`/api/v1/episodes/${episodeId}/likes`);
  return response.data;
}

// Get liked episodes (paginated)
export async function fetchLikedEpisodes(params: {
  limit?: number;
  offset?: number;
  order_by?: 'liked_at' | 'episode_date';
  order_direction?: 'asc' | 'desc';
}): Promise<{ items: LikedEpisode[]; total: number; limit: number; offset: number }> {
  const response = await apiClient.get('/api/v1/users/me/liked-episodes', { params });
  return response.data;
}

// Get popular episodes
export async function fetchPopularEpisodes(params: {
  limit?: number;
  offset?: number;
  time_window?: '24h' | '7d' | '30d' | 'all';
  min_likes?: number;
}): Promise<{ items: PopularEpisode[]; total: number; limit: number; offset: number }> {
  const response = await apiClient.get('/api/v1/episodes/popular', { params });
  return response.data;
}
```

---

### 4.2 TanStack Query Hooks

**Location**: `frontend/hooks/use-episode-likes.ts`

```typescript
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { likeEpisode, unlikeEpisode, getLikeStatus } from '@/lib/api/episode-likes';
import { toast } from '@/components/ui/use-toast';

// Hook for liking/unliking an episode
export function useEpisodeLike(episodeId: number) {
  const queryClient = useQueryClient();

  const likeMutation = useMutation({
    mutationFn: () => likeEpisode(episodeId),
    onMutate: async () => {
      // Optimistic update
      await queryClient.cancelQueries({ queryKey: ['episode-like-status', episodeId] });
      const previousStatus = queryClient.getQueryData(['episode-like-status', episodeId]);
      queryClient.setQueryData(['episode-like-status', episodeId], (old: any) => ({
        ...old,
        user_has_liked: true,
        like_count: (old?.like_count || 0) + 1,
      }));
      return { previousStatus };
    },
    onError: (error, variables, context) => {
      // Revert on error
      queryClient.setQueryData(['episode-like-status', episodeId], context?.previousStatus);
      toast({
        title: 'Failed to like episode',
        description: 'Please try again',
        variant: 'destructive',
      });
    },
    onSuccess: () => {
      // Invalidate related queries
      queryClient.invalidateQueries({ queryKey: ['popular-episodes'] });
      queryClient.invalidateQueries({ queryKey: ['liked-episodes'] });
    },
  });

  const unlikeMutation = useMutation({
    mutationFn: () => unlikeEpisode(episodeId),
    onMutate: async () => {
      // Optimistic update
      await queryClient.cancelQueries({ queryKey: ['episode-like-status', episodeId] });
      const previousStatus = queryClient.getQueryData(['episode-like-status', episodeId]);
      queryClient.setQueryData(['episode-like-status', episodeId], (old: any) => ({
        ...old,
        user_has_liked: false,
        like_count: Math.max((old?.like_count || 1) - 1, 0),
      }));
      return { previousStatus };
    },
    onError: (error, variables, context) => {
      // Revert on error
      queryClient.setQueryData(['episode-like-status', episodeId], context?.previousStatus);
      toast({
        title: 'Failed to unlike episode',
        description: 'Please try again',
        variant: 'destructive',
      });
    },
    onSuccess: () => {
      // Invalidate related queries
      queryClient.invalidateQueries({ queryKey: ['popular-episodes'] });
      queryClient.invalidateQueries({ queryKey: ['liked-episodes'] });
    },
  });

  return {
    like: likeMutation.mutate,
    unlike: unlikeMutation.mutate,
    isLiking: likeMutation.isPending,
    isUnliking: unlikeMutation.isPending,
  };
}

// Hook for fetching like status
export function useEpisodeLikeStatus(episodeId: number) {
  return useQuery({
    queryKey: ['episode-like-status', episodeId],
    queryFn: () => getLikeStatus(episodeId),
    staleTime: 60 * 1000, // Cache for 1 minute
  });
}
```

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: Not applicable (frontend tests don't have coverage metrics like backend).

**Quality Target**: All user interactions tested (click, keyboard, error states).

---

### 5.2 Component Tests (React Testing Library)

**File**: `frontend/__tests__/components/episodes/LikeButton.test.tsx`

**Test Cases** (15+ tests):

1. **Rendering**:
   - `test_like_button_renders_with_unliked_state`
   - `test_like_button_renders_with_liked_state`
   - `test_like_button_renders_with_custom_size`

2. **Click Interaction**:
   - `test_clicking_like_button_calls_like_mutation`
   - `test_clicking_unlike_button_calls_unlike_mutation`
   - `test_like_button_disabled_during_mutation`
   - `test_like_button_shows_loading_state`

3. **Optimistic UI**:
   - `test_like_updates_ui_immediately`
   - `test_unlike_updates_ui_immediately`
   - `test_like_reverts_on_error`

4. **Keyboard Accessibility**:
   - `test_like_button_accessible_via_keyboard_space`
   - `test_like_button_accessible_via_keyboard_enter`

5. **Error Handling**:
   - `test_like_shows_error_toast_on_failure`
   - `test_unlike_shows_error_toast_on_failure`

6. **Accessibility**:
   - `test_like_button_has_aria_label`
   - `test_like_button_has_aria_pressed`

---

**File**: `frontend/__tests__/components/episodes/LikeCount.test.tsx`

**Test Cases** (8+ tests):
- `test_like_count_displays_zero`
- `test_like_count_displays_small_number`
- `test_like_count_displays_thousands_formatted`
- `test_like_count_displays_millions_formatted`
- `test_like_count_shows_icon_when_enabled`
- `test_like_count_hides_icon_when_disabled`
- `test_like_count_custom_size`
- `test_like_count_animates_on_change`

---

**File**: `frontend/__tests__/pages/liked-episodes.test.tsx`

**Test Cases** (10+ tests):
- `test_liked_episodes_page_requires_authentication`
- `test_liked_episodes_page_displays_episodes`
- `test_liked_episodes_page_shows_empty_state`
- `test_liked_episodes_page_shows_loading_state`
- `test_liked_episodes_page_shows_error_state`
- `test_liked_episodes_page_pagination_works`
- `test_liked_episodes_page_sort_by_recent`
- `test_liked_episodes_page_sort_by_episode_date`
- `test_liked_episodes_page_unlike_removes_from_list`
- `test_liked_episodes_page_retry_button_works`

---

**File**: `frontend/__tests__/components/episodes/PopularEpisodesSection.test.tsx`

**Test Cases** (8+ tests):
- `test_popular_episodes_displays_episodes_sorted_by_likes`
- `test_popular_episodes_time_filter_24h`
- `test_popular_episodes_time_filter_7d`
- `test_popular_episodes_time_filter_30d`
- `test_popular_episodes_time_filter_all`
- `test_popular_episodes_shows_loading_state`
- `test_popular_episodes_shows_error_state`
- `test_popular_episodes_displays_ranking_numbers`

---

### 5.3 E2E Tests (Playwright)

**File**: `frontend/e2e/episode-likes.spec.ts`

**Test Cases** (12+ tests):

1. **Like/Unlike Flow**:
   - `test_user_can_like_episode_from_episode_card`
   - `test_user_can_unlike_episode_from_episode_card`
   - `test_user_can_like_episode_from_episode_detail_page`
   - `test_like_count_updates_after_like`
   - `test_like_button_state_persists_across_page_navigation`

2. **Liked Episodes Page**:
   - `test_user_can_view_liked_episodes_page`
   - `test_liked_episodes_page_shows_all_liked_episodes`
   - `test_user_can_unlike_from_liked_episodes_page`
   - `test_liked_episodes_page_empty_state`

3. **Popular Episodes**:
   - `test_popular_episodes_section_displays`
   - `test_popular_episodes_sorted_by_likes`
   - `test_popular_episodes_time_filter_works`

---

### 5.4 Accessibility Tests

**Tools**: jest-axe, Playwright accessibility scanner

**Test Cases** (8+ tests):
- `test_like_button_keyboard_accessible`
- `test_like_button_screen_reader_accessible`
- `test_like_button_has_sufficient_color_contrast`
- `test_like_button_touch_target_size_adequate` (≥44px)
- `test_liked_episodes_page_keyboard_navigable`
- `test_focus_visible_on_interactive_elements`
- `test_aria_labels_present`
- `test_no_axe_violations`

---

## 6. UI/UX Specifications

### 6.1 Visual Design

**Colors** (using Tailwind CSS):
- Unliked heart: `text-gray-400` (hover: `text-pink-400`)
- Liked heart: `text-pink-500` (hover: `text-pink-600`)
- Like count: `text-gray-700` (dark mode: `text-gray-300`)
- Loading state: `text-gray-400 animate-pulse`

**Icons**:
- Unliked: Heart outline icon (Heroicons: `HeartIcon` outline)
- Liked: Heart filled icon (Heroicons: `HeartIcon` solid)

**Sizes**:
- Small: 16px icon, 12px text
- Medium: 20px icon, 14px text
- Large: 24px icon, 16px text

**Animations**:
- Like: Scale up 1.2x + fade pink (150ms ease-out)
- Unlike: Scale down 0.8x + fade gray (150ms ease-out)
- Count change: Smooth counter animation (300ms)

---

### 6.2 Responsive Design

**Breakpoints** (Tailwind):
- Mobile: 320px-639px (sm)
- Tablet: 640px-1023px (md)
- Desktop: 1024px+ (lg)

**Touch Targets**:
- Like button: ≥44px × 44px (WCAG AAA)
- Clickable area includes icon + padding

**Layout Adjustments**:
- Mobile: Stack like button below episode title
- Tablet/Desktop: Like button to the right of episode title

---

### 6.3 Loading States

**Initial Load**:
- Skeleton loaders for episode cards (shimmer effect)
- Skeleton heart icon (gray pulse)

**Mutation Loading**:
- Like button disabled
- Spinning indicator or pulse animation
- Prevent double-clicks

**Empty States**:
- Liked episodes page: "You haven't liked any episodes yet" + explore button
- Popular episodes: "No popular episodes found" (rare)

---

### 6.4 Error States

**API Failure**:
- Toast notification: "Failed to like episode. Please try again."
- Revert optimistic update
- Retry button

**Network Error**:
- Toast notification: "Network error. Check your connection."
- Revert optimistic update

**Authentication Error**:
- Redirect to login page
- Message: "Please log in to like episodes"

---

## 7. Implementation Details

### 7.1 File Structure

```
frontend/
├── components/
│   └── episodes/
│       ├── LikeButton.tsx         (Like/unlike button component)
│       ├── LikeCount.tsx          (Like count display component)
│       ├── PopularEpisodesSection.tsx (Popular episodes section)
│       └── EpisodeCard.tsx        (Modified to include like button)
├── app/
│   └── (authenticated)/
│       └── liked-episodes/
│           └── page.tsx           (Liked episodes page)
├── hooks/
│   └── use-episode-likes.ts      (TanStack Query hooks)
├── lib/
│   └── api/
│       └── episode-likes.ts       (API client functions)
├── __tests__/
│   ├── components/
│   │   └── episodes/
│   │       ├── LikeButton.test.tsx
│   │       ├── LikeCount.test.tsx
│   │       └── PopularEpisodesSection.test.tsx
│   └── pages/
│       └── liked-episodes.test.tsx
└── e2e/
    └── episode-likes.spec.ts      (Playwright E2E tests)
```

---

### 7.2 Integration Points

**Episode Card Component** (Existing):
- Import `<LikeButton>` and `<LikeCount>`
- Pass episode.id, episode.user_has_liked, episode.like_count
- Update episode state when like changes

**Episode Detail Page** (Existing):
- Import `<LikeButton>` and `<LikeCount>`
- Display prominently near episode title
- Show trending rank if applicable

**Home Page** (Existing):
- Add `<PopularEpisodesSection>` below hero section
- Show top 10 popular episodes (last 7 days)

---

## 8. Security Considerations

### 8.1 Authentication

**API Calls**:
- Like/unlike: Requires JWT token (axios interceptor handles)
- Get liked episodes: Requires JWT token
- Get popular episodes: No authentication (public)

**Route Protection**:
- `/liked-episodes` page: Redirect to `/login` if not authenticated
- Use Next.js middleware for route protection

---

### 8.2 Input Validation

**Episode ID**:
- Validated by backend (frontend trusts data from API)
- No direct user input for episode IDs

**Rate Limiting**:
- Backend enforces rate limits (60/min for writes)
- Frontend doesn't implement additional client-side rate limiting
- User receives 429 error if rate limited (show friendly message)

---

## 9. Performance Considerations

### 9.1 Optimistic UI

**Why**: Instant feedback (<100ms perceived latency)

**How**:
- Update UI immediately on click (before API call)
- Revert if API call fails
- TanStack Query's `onMutate` handles optimistic updates

**Benefits**:
- Feels instant to users
- Reduces perceived latency
- Better UX than waiting for API response

---

### 9.2 Caching Strategy

**TanStack Query Cache**:
- Like status: Cache for 1 minute (`staleTime: 60000`)
- Popular episodes: Cache for 5 minutes (`staleTime: 300000`)
- Liked episodes: Cache for 1 minute
- Invalidate cache on like/unlike actions

---

### 9.3 Bundle Size

**Component Size**:
- LikeButton: ~2KB (gzipped)
- LikeCount: ~1KB (gzipped)
- Total episode likes feature: ~8KB (gzipped)

**Code Splitting**:
- Liked episodes page: Lazy loaded (not on initial bundle)
- Popular episodes section: Included in home page bundle

---

## 10. Rollback Procedures

### 10.1 Frontend Rollback

**If bugs found after deployment**:
1. Revert git commit
2. Rebuild and redeploy frontend
3. Backend APIs remain (no data loss)
4. Like button disappears from UI (graceful degradation)

### 10.2 Feature Flag

**Optional**: Use feature flag to enable/disable like button:
```typescript
const FEATURE_EPISODE_LIKES_ENABLED = process.env.NEXT_PUBLIC_FEATURE_EPISODE_LIKES === 'true';

{FEATURE_EPISODE_LIKES_ENABLED && (
  <LikeButton episodeId={episode.id} initialLiked={episode.user_has_liked} />
)}
```

---

## 11. Documentation Updates

**Not applicable** (frontend doesn't modify database or API docs).

---

## 12. Summary

**F037-Part2 delivers**:
- ✅ Complete frontend UI for episode likes
- ✅ 4 new React components (LikeButton, LikeCount, PopularEpisodesSection, LikedEpisodesPage)
- ✅ TanStack Query integration with optimistic updates
- ✅ Accessible (keyboard, ARIA, screen reader)
- ✅ Mobile responsive (320px-2560px)
- ✅ Component tests (40+ tests)
- ✅ E2E tests (12+ tests)
- ✅ Error handling with user-friendly messages
- ✅ Loading states prevent double-clicks
- ✅ Instant visual feedback (<100ms perceived latency)

**Ready for**:
- Production deployment
- User acceptance testing
- F037 complete (Backend + Frontend integrated)

---

**Document End**
