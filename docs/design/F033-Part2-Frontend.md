# Design Document: F033-Part2 - Listen Later Queue (Frontend)

**Feature ID**: F033-Part2
**Feature Name**: Listen Later Queue - Frontend Implementation
**Priority**: HIGH
**Effort Estimate**: Medium (3-4 days)
**Dependencies**: F033-Part1 complete (backend API deployed)
**Phase**: 2+ (Enhancement)
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Implement frontend UI components and pages for the Listen Later queue feature, allowing users to manage their saved episodes through an intuitive interface.

### 1.2 Problem Statement

**Current State** (Post Part 1):
- Backend API fully functional (5 endpoints)
- Database storing listen later queue
- NO user interface to interact with queue
- Users cannot see or manage their saved episodes

**Consequences Without Frontend**:
1. **Unusable Feature**: Backend exists but users can't access it
2. **Poor UX**: No visual feedback for queue operations
3. **Missing Discoverability**: Users don't know feature exists
4. **No Mobile Support**: Need responsive design for mobile podcast listening

### 1.3 Goals

**Primary Goals**:
- Create Listen Later queue page (/dashboard/listen-later)
- Add "Add to Listen Later" buttons on episode cards
- Implement drag-and-drop reordering (or up/down arrows)
- Show queue count badge in navigation
- Integrate with backend API (all 5 endpoints)
- Achieve responsive design (mobile-first)
- Implement optimistic UI updates (instant feedback)
- 100% E2E test coverage for critical flows

**Secondary Goals**:
- Smooth animations for add/remove operations
- Toast notifications for user feedback
- Empty state with helpful messaging
- Keyboard shortcuts (optional)
- Accessibility compliance (WCAG 2.1 AA)

### 1.4 Non-Goals

- **Audio player modifications** (use existing player component)
- **Queue auto-play** (future enhancement)
- **Multiple queues** (single queue per user for MVP)
- **Queue sharing** (future enhancement)
- **Offline queue sync** (PWA feature, future)

### 1.5 Success Criteria

✅ Listen Later page created and accessible
✅ "Add to Listen Later" button on all episode views
✅ Queue reordering works (drag-and-drop or arrows)
✅ All 5 API endpoints integrated
✅ Optimistic UI updates (instant visual feedback)
✅ Loading states, error states, success toasts
✅ Mobile responsive (works on 320px width)
✅ Touch-friendly (tap targets >= 44px)
✅ E2E tests cover all user flows (5+ scenarios)
✅ No visual regressions
✅ Accessibility: keyboard navigation, screen reader support

---

## 2. UI/UX Design

### 2.1 Page Structure

#### Listen Later Queue Page (`/dashboard/listen-later`)

**Layout**:
```
┌─────────────────────────────────────────────┐
│  Dashboard Navigation                       │
│  [Podcasts] [Episodes] [Listen Later] (✨3) │
├─────────────────────────────────────────────┤
│  Listen Later Queue                         │
│  ━━━━━━━━━━━━━━━━━━━━━━━━                  │
│                                             │
│  3 episodes · 2 unlistened                  │
│                                             │
│  ┌───────────────────────────────────────┐ │
│  │ [☰] Tech News - Nov 9, 2025      [✓]  │ │
│  │     Tech Daily · 30 min               │ │
│  │     [Play] [Remove]                   │ │
│  └───────────────────────────────────────┘ │
│                                             │
│  ┌───────────────────────────────────────┐ │
│  │ [☰] AI Breakthrough in Healthcare     │ │
│  │     Science Weekly · 45 min           │ │
│  │     [Play] [Remove] [✓ Mark Listened] │ │
│  └───────────────────────────────────────┘ │
│                                             │
│  ┌───────────────────────────────────────┐ │
│  │ [☰] Climate Change Updates            │ │
│  │     News Daily · 20 min               │ │
│  │     [Play] [Remove] [✓ Mark Listened] │ │
│  └───────────────────────────────────────┘ │
│                                             │
└─────────────────────────────────────────────┘
```

**Empty State**:
```
┌─────────────────────────────────────────────┐
│  Listen Later Queue                         │
│  ━━━━━━━━━━━━━━━━━━━━━━━━                  │
│                                             │
│         🎧                                  │
│    Your queue is empty                      │
│                                             │
│  Add episodes you want to listen to soon.   │
│  Browse podcasts to get started.            │
│                                             │
│  [Browse Podcasts]                          │
│                                             │
└─────────────────────────────────────────────┘
```

### 2.2 Component Breakdown

#### Component 1: `AddToListenLaterButton.tsx`

**Purpose**: Button to add episode to queue

**Props**:
```typescript
interface AddToListenLaterButtonProps {
  episodeId: number;
  variant?: 'icon' | 'button' | 'text';
  size?: 'sm' | 'md' | 'lg';
  showLabel?: boolean;
  onSuccess?: () => void;
  onError?: (error: Error) => void;
}
```

**States**:
- `idle`: Default state, button enabled
- `loading`: Adding to queue (spinner)
- `success`: Added successfully (checkmark, brief)
- `error`: Failed to add (error icon)
- `disabled`: Already in queue (grayed out)

**Behavior**:
```typescript
const handleClick = async () => {
  setState('loading');
  try {
    await addToListenLater({ episode_id: episodeId });
    setState('success');
    toast.success('Added to Listen Later');
    setTimeout(() => setState('idle'), 2000);
    onSuccess?.();
  } catch (error) {
    setState('error');
    toast.error('Failed to add episode');
    setTimeout(() => setState('idle'), 3000);
    onError?.(error);
  }
};
```

**Variants**:
- `icon`: Just icon (bookmark outline → filled)
- `button`: Full button with "Add to Listen Later"
- `text`: Link style "Save for later"

---

#### Component 2: `ListenLaterQueueItem.tsx`

**Purpose**: Single queue item with controls

**Props**:
```typescript
interface ListenLaterQueueItemProps {
  queueEntry: {
    queue_id: number;
    episode_id: number;
    position: number;
    is_listened: boolean;
    added_date: string;
    listened_date: string | null;
    episode: {
      title: string;
      podcast_title: string;
      duration_seconds: number;
      audio_url: string;
    };
  };
  onRemove: (episodeId: number) => Promise<void>;
  onMarkListened: (episodeId: number, listened: boolean) => Promise<void>;
  onPlay: (episodeId: number) => void;
  isDragging?: boolean;
  dragHandleProps?: any; // For drag-and-drop library
}
```

**Layout**:
```
┌───────────────────────────────────────────┐
│ [☰] Episode Title                    [✓]  │
│     Podcast Name · Duration              │
│     [Play] [Remove] [Mark Listened]      │
└───────────────────────────────────────────┘
```

**Actions**:
- **Drag Handle** (`[☰]`): Reorder episode
- **Play**: Start audio playback
- **Remove**: Delete from queue (with confirmation)
- **Mark Listened**: Toggle listened status (checkmark badge)

---

#### Component 3: `ListenLaterQueue.tsx`

**Purpose**: Full queue list with reordering

**Props**:
```typescript
interface ListenLaterQueueProps {
  showListened?: boolean; // Filter option
}
```

**State Management**:
```typescript
const {
  data: queueData,
  isLoading,
  isError,
  error
} = useListenLaterQueue({ showListened });

const removeMutation = useRemoveFromListenLater();
const reorderMutation = useReorderListenLater();
const markListenedMutation = useMarkListened();
```

**Reordering Strategy**:

**Option A: Drag-and-Drop** (react-beautiful-dnd):
```typescript
const handleDragEnd = (result: DropResult) => {
  if (!result.destination) return;

  const newOrder = Array.from(items);
  const [reorderedItem] = newOrder.splice(result.source.index, 1);
  newOrder.splice(result.destination.index, 0, reorderedItem);

  // Optimistic update
  setItems(newOrder);

  // API call
  const episodeOrder = newOrder.map(item => item.episode_id);
  reorderMutation.mutate(episodeOrder, {
    onError: () => {
      // Rollback on error
      queryClient.invalidateQueries(['listen-later']);
    }
  });
};
```

**Option B: Up/Down Arrows** (simpler, more accessible):
```typescript
const handleMoveUp = (index: number) => {
  if (index === 0) return;
  const newOrder = [...items];
  [newOrder[index - 1], newOrder[index]] = [newOrder[index], newOrder[index - 1]];
  updateOrder(newOrder);
};

const handleMoveDown = (index: number) => {
  if (index === items.length - 1) return;
  const newOrder = [...items];
  [newOrder[index], newOrder[index + 1]] = [newOrder[index + 1], newOrder[index]];
  updateOrder(newOrder);
};
```

**Recommendation**: Use **Up/Down arrows** for MVP (better accessibility, mobile-friendly). Add drag-and-drop in future iteration.

---

#### Component 4: `ListenLaterEmptyState.tsx`

**Purpose**: Empty state when queue is empty

**Content**:
- Icon (headphones or bookmark)
- Heading: "Your queue is empty"
- Description: "Add episodes you want to listen to soon. Browse podcasts to get started."
- CTA button: "Browse Podcasts" → `/dashboard/podcasts`

---

#### Component 5: `ListenLaterBadge.tsx`

**Purpose**: Count badge in navigation

**Props**:
```typescript
interface ListenLaterBadgeProps {
  count: number; // Unlistened count
}
```

**Display**:
- Show badge only if count > 0
- Format: `(3)` or circle badge with number
- Update in real-time when items added/removed

---

### 2.3 Navigation Integration

**Sidebar Navigation** (`frontend/app/components/dashboard/Sidebar.tsx`):

Add "Listen Later" link:
```typescript
const navItems = [
  { label: 'Podcasts', href: '/dashboard/podcasts', icon: MicrophoneIcon },
  { label: 'Episodes', href: '/dashboard/episodes', icon: PlayIcon },
  { label: 'Listen Later', href: '/dashboard/listen-later', icon: BookmarkIcon, badge: <ListenLaterBadge /> },
  // ... other items
];
```

---

## 3. State Management

### 3.1 TanStack Query Hooks

#### Hook 1: `useListenLaterQueue`

**Purpose**: Fetch user's queue

**File**: `frontend/app/hooks/use-listen-later.ts`

```typescript
interface UseListenLaterQueueOptions {
  showListened?: boolean;
  limit?: number;
  offset?: number;
}

export function useListenLaterQueue(options: UseListenLaterQueueOptions = {}) {
  const { showListened = false, limit = 20, offset = 0 } = options;

  return useQuery({
    queryKey: ['listen-later', { showListened, limit, offset }],
    queryFn: async () => {
      const response = await fetch(
        `/api/v1/listen-later?show_listened=${showListened}&limit=${limit}&offset=${offset}`,
        {
          headers: {
            'Authorization': `Bearer ${getToken()}`,
          }
        }
      );

      if (!response.ok) {
        throw new Error('Failed to fetch listen later queue');
      }

      return response.json();
    },
    staleTime: 1000 * 60, // 1 minute
    refetchOnWindowFocus: true,
  });
}
```

---

#### Hook 2: `useAddToListenLater`

**Purpose**: Add episode to queue

```typescript
interface AddToListenLaterPayload {
  episode_id: number;
}

export function useAddToListenLater() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (payload: AddToListenLaterPayload) => {
      const response = await fetch('/api/v1/listen-later', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${getToken()}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to add episode');
      }

      return response.json();
    },

    // Optimistic update
    onMutate: async (payload) => {
      await queryClient.cancelQueries({ queryKey: ['listen-later'] });

      const previousQueue = queryClient.getQueryData(['listen-later']);

      queryClient.setQueryData(['listen-later'], (old: any) => {
        if (!old) return old;

        return {
          ...old,
          items: [...old.items, { episode_id: payload.episode_id, position: old.items.length }],
          total: old.total + 1,
          unlistened_count: old.unlistened_count + 1,
        };
      });

      return { previousQueue };
    },

    onError: (err, payload, context) => {
      // Rollback on error
      queryClient.setQueryData(['listen-later'], context?.previousQueue);
      toast.error('Failed to add episode to queue');
    },

    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['listen-later'] });
      toast.success('Added to Listen Later');
    },
  });
}
```

---

#### Hook 3: `useRemoveFromListenLater`

**Purpose**: Remove episode from queue

```typescript
export function useRemoveFromListenLater() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (episodeId: number) => {
      const response = await fetch(`/api/v1/listen-later/${episodeId}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${getToken()}`,
        },
      });

      if (!response.ok) {
        throw new Error('Failed to remove episode');
      }
    },

    onMutate: async (episodeId) => {
      await queryClient.cancelQueries({ queryKey: ['listen-later'] });

      const previousQueue = queryClient.getQueryData(['listen-later']);

      queryClient.setQueryData(['listen-later'], (old: any) => {
        if (!old) return old;

        return {
          ...old,
          items: old.items.filter((item: any) => item.episode_id !== episodeId),
          total: old.total - 1,
          unlistened_count: old.unlistened_count - 1,
        };
      });

      return { previousQueue };
    },

    onError: (err, episodeId, context) => {
      queryClient.setQueryData(['listen-later'], context?.previousQueue);
      toast.error('Failed to remove episode');
    },

    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['listen-later'] });
      toast.success('Removed from Listen Later');
    },
  });
}
```

---

#### Hook 4: `useReorderListenLater`

**Purpose**: Reorder queue

```typescript
interface ReorderPayload {
  episode_order: number[];
}

export function useReorderListenLater() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (episodeOrder: number[]) => {
      const response = await fetch('/api/v1/listen-later/reorder', {
        method: 'PATCH',
        headers: {
          'Authorization': `Bearer ${getToken()}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ episode_order: episodeOrder }),
      });

      if (!response.ok) {
        throw new Error('Failed to reorder queue');
      }

      return response.json();
    },

    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['listen-later'] });
    },

    onError: () => {
      toast.error('Failed to reorder queue');
      queryClient.invalidateQueries({ queryKey: ['listen-later'] });
    },
  });
}
```

---

#### Hook 5: `useMarkListened`

**Purpose**: Mark episode as listened/unlistened

```typescript
interface MarkListenedPayload {
  episode_id: number;
  is_listened: boolean;
}

export function useMarkListened() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ episode_id, is_listened }: MarkListenedPayload) => {
      const response = await fetch(`/api/v1/listen-later/${episode_id}/mark-listened`, {
        method: 'PATCH',
        headers: {
          'Authorization': `Bearer ${getToken()}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ is_listened }),
      });

      if (!response.ok) {
        throw new Error('Failed to update listened status');
      }

      return response.json();
    },

    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: ['listen-later'] });
      toast.success(variables.is_listened ? 'Marked as listened' : 'Marked as unlistened');
    },

    onError: () => {
      toast.error('Failed to update status');
    },
  });
}
```

---

## 4. Responsive Design

### 4.1 Breakpoints

Following Tailwind CSS defaults:
- `sm`: 640px (mobile landscape)
- `md`: 768px (tablet portrait)
- `lg`: 1024px (desktop)

### 4.2 Mobile Layout (< 640px)

**Queue Item** (stacked):
```
┌───────────────────────┐
│ [☰] Episode Title [✓] │
│ Podcast · 30 min      │
│ [Play] [Remove]       │
│ [Mark Listened]       │
└───────────────────────┘
```

**Touch Targets**:
- Buttons: >= 44x44px (WCAG 2.1 AA)
- Drag handle: >= 48px wide
- Spacing between buttons: >= 8px

### 4.3 Tablet Layout (640px - 1024px)

**Queue Item** (wider, more horizontal space):
```
┌─────────────────────────────────────┐
│ [☰] Episode Title          [✓]      │
│     Podcast · 30 min                │
│     [Play] [Remove] [Mark Listened] │
└─────────────────────────────────────┘
```

### 4.4 Desktop Layout (>= 1024px)

**Queue Item** (full width, all controls inline):
```
┌────────────────────────────────────────────────────┐
│ [☰] Episode Title              [✓] [Play] [Remove] │
│     Podcast · 30 min          [Mark Listened]       │
└────────────────────────────────────────────────────┘
```

---

## 5. Integration Points

### 5.1 Episode Card Integration

**Location**: `frontend/app/components/episodes/EpisodeCard.tsx`

**Add Button**:
```typescript
<EpisodeCard
  episode={episode}
  actions={
    <>
      <PlayButton episodeId={episode.id} />
      <AddToListenLaterButton episodeId={episode.id} variant="icon" />
      {/* Other actions */}
    </>
  }
/>
```

### 5.2 Episode Detail Page Integration

**Location**: `frontend/app/dashboard/episodes/[id]/page.tsx`

**Add Button** (prominent):
```typescript
<div className="flex gap-4">
  <button className="btn-primary">
    <PlayIcon /> Play Now
  </button>
  <AddToListenLaterButton
    episodeId={episode.id}
    variant="button"
    showLabel
  />
</div>
```

### 5.3 Audio Player Integration

**Location**: `frontend/app/components/audio/AudioPlayer.tsx`

**"Play from Queue" Button** (optional enhancement):
```typescript
const { data: queue } = useListenLaterQueue();
const nextEpisode = queue?.items[0]; // First unlistened

{nextEpisode && (
  <button onClick={() => playEpisode(nextEpisode.episode_id)}>
    Play from Listen Later
  </button>
)}
```

---

## 6. Accessibility

### 6.1 Keyboard Navigation

**Queue Page**:
- `Tab`: Navigate between items
- `Space` / `Enter`: Activate buttons
- `Arrow Up/Down`: Move focus between queue items
- `Shift + Arrow Up/Down`: Reorder items (keyboard shortcut)

**Drag Handle**:
- Focusable (tabindex="0")
- Announces "Drag to reorder" to screen readers

### 6.2 Screen Reader Support

**ARIA Labels**:
```typescript
<button
  aria-label={`Remove ${episode.title} from Listen Later queue`}
  onClick={() => handleRemove(episode.id)}
>
  <TrashIcon />
</button>

<button
  aria-label={`Mark ${episode.title} as ${isListened ? 'unlistened' : 'listened'}`}
  onClick={() => handleMarkListened(episode.id, !isListened)}
>
  {isListened ? <CheckCircleIcon /> : <CircleIcon />}
</button>
```

**Live Regions**:
```typescript
<div aria-live="polite" aria-atomic="true" className="sr-only">
  {toastMessage}
</div>
```

### 6.3 Focus Management

**After Remove**:
- Focus moves to next item in queue
- If last item, focus moves to "Browse Podcasts" button (empty state)

**After Add**:
- Focus returns to trigger button
- Success message announced to screen reader

---

## 7. Test Requirements

### 7.1 Unit Tests

**Component Tests** (Vitest + React Testing Library):

**File**: `frontend/app/components/listen-later/__tests__/AddToListenLaterButton.test.tsx`

```typescript
describe('AddToListenLaterButton', () => {
  it('renders button with label', () => {
    render(<AddToListenLaterButton episodeId={101} variant="button" showLabel />);
    expect(screen.getByText('Add to Listen Later')).toBeInTheDocument();
  });

  it('shows loading state when adding', async () => {
    const { user } = setup(<AddToListenLaterButton episodeId={101} />);
    const button = screen.getByRole('button');

    await user.click(button);

    expect(button).toBeDisabled();
    expect(screen.getByRole('status')).toBeInTheDocument(); // spinner
  });

  it('calls API and shows success toast', async () => {
    const { user } = setup(<AddToListenLaterButton episodeId={101} />);

    await user.click(screen.getByRole('button'));

    await waitFor(() => {
      expect(screen.getByText('Added to Listen Later')).toBeInTheDocument();
    });
  });

  it('shows error toast on API failure', async () => {
    server.use(
      http.post('/api/v1/listen-later', () => {
        return HttpResponse.json({ detail: 'Episode not found' }, { status: 404 });
      })
    );

    const { user } = setup(<AddToListenLaterButton episodeId={999} />);

    await user.click(screen.getByRole('button'));

    await waitFor(() => {
      expect(screen.getByText('Failed to add episode')).toBeInTheDocument();
    });
  });
});
```

**Total Unit Tests**: 8-10 tests per component = ~40 tests

---

### 7.2 E2E Tests

**File**: `frontend/tests/e2e/listen-later.spec.ts`

**Scenario 1: Add episode to queue**
```typescript
test('add episode to listen later queue', async ({ page }) => {
  await page.goto('/dashboard/episodes');

  // Find episode card
  const episodeCard = page.locator('[data-testid="episode-card"]').first();

  // Click "Add to Listen Later" button
  await episodeCard.getByRole('button', { name: /add to listen later/i }).click();

  // Verify success toast
  await expect(page.getByText('Added to Listen Later')).toBeVisible();

  // Navigate to Listen Later page
  await page.click('text=Listen Later');

  // Verify episode in queue
  await expect(page.getByText('Episode Title')).toBeVisible();
});
```

**Scenario 2: Remove episode from queue**
```typescript
test('remove episode from listen later queue', async ({ page }) => {
  // Setup: Add episode first (via API or UI)
  await addEpisodeToQueue(101);

  await page.goto('/dashboard/listen-later');

  // Click remove button
  await page.click('[aria-label*="Remove"]');

  // Confirm deletion (if confirmation dialog exists)
  await page.click('text=Confirm');

  // Verify episode removed
  await expect(page.getByText('Episode Title')).not.toBeVisible();

  // Verify success toast
  await expect(page.getByText('Removed from Listen Later')).toBeVisible();
});
```

**Scenario 3: Reorder queue**
```typescript
test('reorder episodes in queue using arrows', async ({ page }) => {
  // Setup: Add 3 episodes
  await addEpisodesToQueue([101, 102, 103]);

  await page.goto('/dashboard/listen-later');

  // Get initial order
  const items = page.locator('[data-testid="queue-item"]');
  const firstTitle = await items.nth(0).textContent();
  const secondTitle = await items.nth(1).textContent();

  // Click "Move down" on first item
  await items.nth(0).getByRole('button', { name: /move down/i }).click();

  // Verify order changed
  await expect(items.nth(0)).toContainText(secondTitle!);
  await expect(items.nth(1)).toContainText(firstTitle!);
});
```

**Scenario 4: Mark episode as listened**
```typescript
test('mark episode as listened', async ({ page }) => {
  await addEpisodeToQueue(101);

  await page.goto('/dashboard/listen-later');

  // Click "Mark as Listened" button
  await page.click('[aria-label*="Mark as listened"]');

  // Verify success toast
  await expect(page.getByText('Marked as listened')).toBeVisible();

  // Verify visual change (checkmark badge)
  await expect(page.locator('[data-testid="listened-badge"]')).toBeVisible();
});
```

**Scenario 5: Empty state**
```typescript
test('show empty state when queue is empty', async ({ page }) => {
  await page.goto('/dashboard/listen-later');

  // Verify empty state message
  await expect(page.getByText('Your queue is empty')).toBeVisible();

  // Verify CTA button
  await expect(page.getByRole('button', { name: /browse podcasts/i })).toBeVisible();
});
```

**Total E2E Tests**: 5-7 scenarios covering all critical flows

---

## 8. Performance Considerations

### 8.1 Optimizations

**Lazy Loading**:
- Queue page: Load on demand (not preloaded)
- Images: Use Next.js `<Image>` with lazy loading

**Pagination**:
- Load 20 items at a time
- Implement infinite scroll or "Load More" button for large queues

**Optimistic Updates**:
- Add/remove/reorder: Update UI immediately, rollback on error
- Reduces perceived latency

**Caching**:
- TanStack Query: Cache queue for 1 minute
- Invalidate cache on mutations

### 8.2 Bundle Size

**Code Splitting**:
- Listen Later page: Dynamic import
- Drag-and-drop library (if used): Lazy load

```typescript
// app/dashboard/listen-later/page.tsx
const ListenLaterQueue = dynamic(() => import('@/components/listen-later/ListenLaterQueue'), {
  loading: () => <Skeleton />,
  ssr: false,
});
```

---

## 9. Error Handling

### 9.1 Network Errors

**Offline**:
```typescript
if (!navigator.onLine) {
  toast.error('You are offline. Changes will sync when online.');
  // Queue changes locally, sync when online (future PWA feature)
}
```

**API Errors**:
- `401 Unauthorized`: Redirect to login
- `404 Not Found`: Show error message, remove from UI
- `409 Conflict`: Episode already in queue (prevent duplicate button click)
- `500 Server Error`: Show generic error, suggest retry

### 9.2 User-Facing Messages

**Success**:
- "Added to Listen Later"
- "Removed from Listen Later"
- "Queue reordered"
- "Marked as listened"

**Errors**:
- "Failed to add episode. Please try again."
- "Failed to remove episode. Please try again."
- "Failed to reorder queue. Please try again."
- "This episode is already in your queue."

---

## 10. Acceptance Criteria Checklist

Before marking Part 2 as complete:

### UI Components
- [ ] `AddToListenLaterButton` component created
- [ ] `ListenLaterQueueItem` component created
- [ ] `ListenLaterQueue` component created
- [ ] `ListenLaterEmptyState` component created
- [ ] `ListenLaterBadge` component created
- [ ] Components styled with Tailwind CSS
- [ ] Components responsive (mobile, tablet, desktop)

### Pages
- [ ] `/dashboard/listen-later` page created
- [ ] Page accessible from navigation
- [ ] Empty state shows when queue is empty
- [ ] Queue items display correctly

### Functionality
- [ ] Add episode to queue works
- [ ] Remove episode from queue works
- [ ] Reorder queue works (arrows or drag-and-drop)
- [ ] Mark as listened/unlistened works
- [ ] Play episode from queue works (integrates with audio player)

### API Integration
- [ ] All 5 backend endpoints integrated
- [ ] TanStack Query hooks created (5 hooks)
- [ ] Optimistic UI updates work
- [ ] Error handling implemented
- [ ] Loading states implemented

### UX
- [ ] Success toasts show for all actions
- [ ] Error toasts show on failures
- [ ] Loading spinners/skeletons show while fetching
- [ ] Smooth animations for add/remove
- [ ] Queue count badge updates in real-time

### Testing
- [ ] Unit tests for all components (8-10 tests each)
- [ ] E2E tests cover all critical flows (5-7 scenarios)
- [ ] All tests pass
- [ ] No visual regressions

### Accessibility
- [ ] Keyboard navigation works
- [ ] Screen reader support (ARIA labels)
- [ ] Touch targets >= 44px (mobile)
- [ ] Focus management correct

### Performance
- [ ] Page loads < 2 seconds
- [ ] Optimistic updates feel instant
- [ ] No layout shift (CLS)
- [ ] Images lazy loaded

---

## 11. Future Enhancements

**Not in scope for Part 2, consider later**:

### Phase 3 Enhancements
- **Auto-play queue**: Play next episode automatically
- **Queue filtering**: Filter by podcast, duration, date added
- **Queue sorting**: Sort by date added, duration, podcast
- **Bulk actions**: Remove all listened, clear queue
- **Keyboard shortcuts**: `A` to add, `R` to remove, etc.
- **Drag-and-drop**: Replace arrows with drag-and-drop UI
- **Queue statistics**: Average duration, total time, completion rate

### Phase 4 Enhancements
- **Offline sync**: PWA with service worker
- **Multiple queues**: "Morning Commute", "Workout", etc.
- **Queue sharing**: Share queue with friends
- **Smart ordering**: AI-suggested order based on listening habits

---

**Document End** - Ready for Implementation
