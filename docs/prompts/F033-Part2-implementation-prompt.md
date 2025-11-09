# Implementation Prompt: F033-Part2 - Listen Later Queue (Frontend)

**Feature**: Listen Later Queue - Frontend Implementation
**Developer Role**: Frontend Developer
**Estimated Time**: 3-4 days
**Testing Required**: YES (Unit + E2E tests)
**Test Coverage Target**: Critical flows covered with E2E

---

## 📋 Overview

Implement the frontend UI for Listen Later queue feature. Backend API is complete and deployed.

**What You're Building**:
- Listen Later queue page (`/dashboard/listen-later`)
- "Add to Listen Later" button on episode cards
- 5 TanStack Query hooks (API integration)
- 5 React components
- Reordering UI (up/down arrows)
- E2E tests (5-7 scenarios)

**Success Criteria**:
- ✅ All components working and responsive
- ✅ All 5 backend endpoints integrated
- ✅ Optimistic UI updates (instant feedback)
- ✅ E2E tests pass (5+ scenarios)
- ✅ Mobile responsive (320px+)
- ✅ Accessibility (keyboard nav, screen readers)

---

## 🎯 Implementation Steps

### Phase 1: Project Setup & API Hooks (Day 1 - 3 hours)

#### Step 1.1: Create API Client Utilities

**File**: `frontend/app/lib/api-client.ts`

```typescript
const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export function getAuthHeaders() {
  const token = localStorage.getItem('access_token');
  return {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json',
  };
}

export async function fetchAPI(endpoint: string, options: RequestInit = {}) {
  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers: {
      ...getAuthHeaders(),
      ...options.headers,
    },
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || `API error: ${response.status}`);
  }

  if (response.status === 204) {
    return null;
  }

  return response.json();
}
```

#### Step 1.2: Create TanStack Query Hooks

**File**: `frontend/app/hooks/use-listen-later.ts`

**Implement all 5 hooks**:

1. `useListenLaterQueue(options)` - GET queue
2. `useAddToListenLater()` - POST add episode
3. `useRemoveFromListenLater()` - DELETE remove episode
4. `useReorderListenLater()` - PATCH reorder
5. `useMarkListened()` - PATCH mark listened

**Template for each hook**:
```typescript
export function useHookName() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (payload) => {
      return fetchAPI('/listen-later/...', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
    },

    // Optimistic update
    onMutate: async (payload) => {
      await queryClient.cancelQueries({ queryKey: ['listen-later'] });
      const previousQueue = queryClient.getQueryData(['listen-later']);

      // Update cache optimistically
      queryClient.setQueryData(['listen-later'], (old: any) => {
        // ... update logic
      });

      return { previousQueue };
    },

    onError: (err, payload, context) => {
      queryClient.setQueryData(['listen-later'], context?.previousQueue);
      toast.error('Operation failed');
    },

    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['listen-later'] });
      toast.success('Success');
    },
  });
}
```

**Refer to design doc** (section 3.1) for complete implementations.

**✅ Checkpoint**: All hooks created, can be imported.

---

### Phase 2: Core Components (Day 1-2 - 4 hours)

#### Step 2.1: AddToListenLaterButton Component

**File**: `frontend/app/components/listen-later/AddToListenLaterButton.tsx`

**Features**:
- 3 variants: `icon`, `button`, `text`
- States: `idle`, `loading`, `success`, `error`
- Optimistic feedback (instant icon change)
- Toast notifications

**Component Structure**:
```typescript
interface AddToListenLaterButtonProps {
  episodeId: number;
  variant?: 'icon' | 'button' | 'text';
  size?: 'sm' | 'md' | 'lg';
  showLabel?: boolean;
}

export function AddToListenLaterButton({ episodeId, variant = 'icon', ... }: Props) {
  const [state, setState] = useState<'idle' | 'loading' | 'success' | 'error'>('idle');
  const addMutation = useAddToListenLater();

  const handleClick = async () => {
    setState('loading');
    try {
      await addMutation.mutateAsync({ episode_id: episodeId });
      setState('success');
      setTimeout(() => setState('idle'), 2000);
    } catch (error) {
      setState('error');
      setTimeout(() => setState('idle'), 3000);
    }
  };

  return (
    <button onClick={handleClick} disabled={state === 'loading'}>
      {state === 'loading' && <Spinner />}
      {state === 'success' && <CheckIcon />}
      {state === 'idle' && <BookmarkIcon />}
      {showLabel && 'Add to Listen Later'}
    </button>
  );
}
```

#### Step 2.2: ListenLaterQueueItem Component

**File**: `frontend/app/components/listen-later/ListenLaterQueueItem.tsx`

**Features**:
- Display episode info (title, podcast, duration)
- Actions: Play, Remove, Mark Listened
- Reorder controls (Move Up/Down arrows)
- Listened badge (checkmark)

```typescript
interface Props {
  queueEntry: QueueEntry;
  onRemove: () => void;
  onMarkListened: (listened: boolean) => void;
  onPlay: () => void;
  onMoveUp?: () => void;
  onMoveDown?: () => void;
  isFirst: boolean;
  isLast: boolean;
}

export function ListenLaterQueueItem({ queueEntry, ... }: Props) {
  return (
    <div className="border rounded-lg p-4 flex items-center gap-4">
      {/* Reorder controls */}
      <div className="flex flex-col">
        <button onClick={onMoveUp} disabled={isFirst} aria-label="Move up">
          <ChevronUpIcon />
        </button>
        <button onClick={onMoveDown} disabled={isLast} aria-label="Move down">
          <ChevronDownIcon />
        </button>
      </div>

      {/* Episode info */}
      <div className="flex-1">
        <h3 className="font-semibold">
          {queueEntry.episode.title}
          {queueEntry.is_listened && <CheckBadge />}
        </h3>
        <p className="text-sm text-gray-600">
          {queueEntry.episode.podcast_title} · {formatDuration(queueEntry.episode.duration_seconds)}
        </p>
      </div>

      {/* Actions */}
      <div className="flex gap-2">
        <button onClick={onPlay} className="btn-primary">
          <PlayIcon /> Play
        </button>
        <button onClick={onRemove} className="btn-secondary">
          <TrashIcon /> Remove
        </button>
        <button
          onClick={() => onMarkListened(!queueEntry.is_listened)}
          className="btn-secondary"
        >
          {queueEntry.is_listened ? 'Mark Unlistened' : 'Mark Listened'}
        </button>
      </div>
    </div>
  );
}
```

#### Step 2.3: ListenLaterQueue Component

**File**: `frontend/app/components/listen-later/ListenLaterQueue.tsx`

**Features**:
- Fetch queue with `useListenLaterQueue`
- Render list of `ListenLaterQueueItem`
- Handle reordering (move up/down)
- Loading/error states

```typescript
export function ListenLaterQueue() {
  const { data, isLoading, isError } = useListenLaterQueue();
  const removeMutation = useRemoveFromListenLater();
  const reorderMutation = useReorderListenLater();
  const markListenedMutation = useMarkListened();

  const handleMoveUp = (index: number) => {
    if (index === 0) return;
    const newOrder = [...data.items];
    [newOrder[index - 1], newOrder[index]] = [newOrder[index], newOrder[index - 1]];
    const episodeOrder = newOrder.map(item => item.episode_id);
    reorderMutation.mutate(episodeOrder);
  };

  const handleMoveDown = (index: number) => {
    if (index === data.items.length - 1) return;
    const newOrder = [...data.items];
    [newOrder[index], newOrder[index + 1]] = [newOrder[index + 1], newOrder[index]];
    const episodeOrder = newOrder.map(item => item.episode_id);
    reorderMutation.mutate(episodeOrder);
  };

  if (isLoading) return <Skeleton count={3} />;
  if (isError) return <ErrorMessage />;
  if (data.items.length === 0) return <ListenLaterEmptyState />;

  return (
    <div className="space-y-4">
      <div className="text-sm text-gray-600">
        {data.total} episodes · {data.unlistened_count} unlistened
      </div>

      {data.items.map((item, index) => (
        <ListenLaterQueueItem
          key={item.queue_id}
          queueEntry={item}
          onRemove={() => removeMutation.mutate(item.episode_id)}
          onMarkListened={(listened) => markListenedMutation.mutate({ episode_id: item.episode_id, is_listened: listened })}
          onPlay={() => playEpisode(item.episode_id)}
          onMoveUp={() => handleMoveUp(index)}
          onMoveDown={() => handleMoveDown(index)}
          isFirst={index === 0}
          isLast={index === data.items.length - 1}
        />
      ))}
    </div>
  );
}
```

#### Step 2.4: ListenLaterEmptyState Component

**File**: `frontend/app/components/listen-later/ListenLaterEmptyState.tsx`

```typescript
export function ListenLaterEmptyState() {
  return (
    <div className="flex flex-col items-center justify-center py-12 text-center">
      <BookmarkIcon className="w-16 h-16 text-gray-400 mb-4" />
      <h2 className="text-xl font-semibold mb-2">Your queue is empty</h2>
      <p className="text-gray-600 mb-6">
        Add episodes you want to listen to soon. Browse podcasts to get started.
      </p>
      <Link href="/dashboard/podcasts" className="btn-primary">
        Browse Podcasts
      </Link>
    </div>
  );
}
```

**✅ Checkpoint**: All components created.

---

### Phase 3: Page Implementation (Day 2 - 2 hours)

#### Step 3.1: Listen Later Page

**File**: `frontend/app/dashboard/listen-later/page.tsx`

```typescript
export default function ListenLaterPage() {
  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-6">Listen Later Queue</h1>
      <ListenLaterQueue />
    </div>
  );
}
```

#### Step 3.2: Navigation Integration

**File**: `frontend/app/components/dashboard/Sidebar.tsx`

**Add navigation item**:
```typescript
const navItems = [
  // ... existing items
  {
    label: 'Listen Later',
    href: '/dashboard/listen-later',
    icon: BookmarkIcon,
    badge: <ListenLaterBadge />,
  },
];
```

#### Step 3.3: ListenLaterBadge Component

**File**: `frontend/app/components/listen-later/ListenLaterBadge.tsx`

```typescript
export function ListenLaterBadge() {
  const { data } = useListenLaterQueue({ showListened: false });

  if (!data || data.unlistened_count === 0) return null;

  return (
    <span className="ml-2 px-2 py-1 text-xs bg-blue-500 text-white rounded-full">
      {data.unlistened_count}
    </span>
  );
}
```

**✅ Checkpoint**: Page accessible, navigation works.

---

### Phase 4: Integration Points (Day 2-3 - 2 hours)

#### Step 4.1: Episode Card Integration

**File**: `frontend/app/components/episodes/EpisodeCard.tsx`

**Add button to episode cards**:
```typescript
<EpisodeCard
  episode={episode}
  actions={
    <>
      <PlayButton episodeId={episode.id} />
      <AddToListenLaterButton episodeId={episode.id} variant="icon" />
    </>
  }
/>
```

#### Step 4.2: Episode Detail Page Integration

**File**: `frontend/app/dashboard/episodes/[id]/page.tsx`

**Add prominent button**:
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

**✅ Checkpoint**: Can add episodes from multiple locations.

---

### Phase 5: Styling & Responsive Design (Day 3 - 3 hours)

#### Step 5.1: Responsive Breakpoints

**Tailwind Classes**:

**Mobile (< 640px)**:
```typescript
<div className="flex flex-col gap-2 sm:flex-row sm:items-center">
  {/* Stacked on mobile, horizontal on tablet+ */}
</div>
```

**Touch Targets** (mobile):
```typescript
<button className="min-h-[44px] min-w-[44px] touch-manipulation">
  {/* WCAG 2.1 AA compliant */}
</button>
```

#### Step 5.2: Animations

**Add/Remove transitions**:
```typescript
<div className="transition-all duration-300 ease-in-out">
  {/* Smooth opacity/height changes */}
</div>
```

**Success state animation**:
```typescript
{state === 'success' && (
  <CheckIcon className="animate-bounce" />
)}
```

**✅ Checkpoint**: UI responsive, animations smooth.

---

### Phase 6: Testing (Day 3-4 - 4 hours)

#### Step 6.1: Unit Tests

**File**: `frontend/app/components/listen-later/__tests__/AddToListenLaterButton.test.tsx`

```typescript
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { AddToListenLaterButton } from '../AddToListenLaterButton';

describe('AddToListenLaterButton', () => {
  it('renders button with label', () => {
    render(<AddToListenLaterButton episodeId={101} variant="button" showLabel />);
    expect(screen.getByText('Add to Listen Later')).toBeInTheDocument();
  });

  it('shows loading state when adding', async () => {
    const user = userEvent.setup();
    render(<AddToListenLaterButton episodeId={101} />);

    const button = screen.getByRole('button');
    await user.click(button);

    expect(button).toBeDisabled();
    expect(screen.getByRole('status')).toBeInTheDocument();
  });

  it('shows success toast after adding', async () => {
    const user = userEvent.setup();
    render(<AddToListenLaterButton episodeId={101} />);

    await user.click(screen.getByRole('button'));

    await waitFor(() => {
      expect(screen.getByText('Added to Listen Later')).toBeInTheDocument();
    });
  });
});
```

**Write 8-10 tests per component** (see design doc section 7.1).

**Run tests**:
```bash
npm test
```

#### Step 6.2: E2E Tests

**File**: `frontend/tests/e2e/listen-later.spec.ts`

**Scenario 1: Add episode to queue**:
```typescript
test('add episode to listen later queue', async ({ page }) => {
  await page.goto('/dashboard/episodes');

  await page.click('[data-testid="episode-card"] button[aria-label*="Add to Listen Later"]');

  await expect(page.getByText('Added to Listen Later')).toBeVisible();

  await page.click('text=Listen Later');

  await expect(page.getByText('Episode Title')).toBeVisible();
});
```

**Write 5-7 E2E scenarios** (see design doc section 7.2):
1. Add episode to queue
2. Remove episode from queue
3. Reorder queue
4. Mark as listened
5. Empty state display

**Run E2E tests**:
```bash
npx playwright test
```

**✅ Checkpoint**: All tests pass.

---

### Phase 7: Accessibility & Polish (Day 4 - 2 hours)

#### Step 7.1: Keyboard Navigation

**Focus management**:
```typescript
const buttonRef = useRef<HTMLButtonElement>(null);

const handleRemove = () => {
  // Remove item
  // Focus next item or empty state button
  nextItemRef.current?.focus();
};
```

**Keyboard shortcuts** (optional):
```typescript
useEffect(() => {
  const handleKeyPress = (e: KeyboardEvent) => {
    if (e.shiftKey && e.key === 'ArrowUp') {
      onMoveUp?.();
    }
    if (e.shiftKey && e.key === 'ArrowDown') {
      onMoveDown?.();
    }
  };

  window.addEventListener('keydown', handleKeyPress);
  return () => window.removeEventListener('keydown', handleKeyPress);
}, [onMoveUp, onMoveDown]);
```

#### Step 7.2: ARIA Labels

**Screen reader support**:
```typescript
<button
  aria-label={`Remove ${episode.title} from Listen Later queue`}
  onClick={handleRemove}
>
  <TrashIcon />
</button>

<button
  aria-label={`Mark ${episode.title} as ${isListened ? 'unlistened' : 'listened'}`}
  onClick={() => onMarkListened(!isListened)}
>
  {isListened ? <CheckCircleIcon /> : <CircleIcon />}
</button>
```

**Live regions** (announcements):
```typescript
<div aria-live="polite" aria-atomic="true" className="sr-only">
  {announcement}
</div>
```

**✅ Checkpoint**: Accessibility verified.

---

## ✅ Final Checklist

### Components
- [ ] AddToListenLaterButton component
- [ ] ListenLaterQueueItem component
- [ ] ListenLaterQueue component
- [ ] ListenLaterEmptyState component
- [ ] ListenLaterBadge component

### API Integration
- [ ] useListenLaterQueue hook
- [ ] useAddToListenLater hook
- [ ] useRemoveFromListenLater hook
- [ ] useReorderListenLater hook
- [ ] useMarkListened hook
- [ ] Optimistic updates work

### Pages
- [ ] /dashboard/listen-later page created
- [ ] Navigation integration complete
- [ ] Empty state displays correctly

### Integration Points
- [ ] Episode cards have add button
- [ ] Episode detail has add button
- [ ] Audio player integration (optional)

### Testing
- [ ] Unit tests pass (40+ tests)
- [ ] E2E tests pass (5-7 scenarios)
- [ ] No test failures

### Responsive Design
- [ ] Mobile responsive (320px+)
- [ ] Tablet responsive (768px+)
- [ ] Desktop responsive (1024px+)
- [ ] Touch targets >= 44px

### Accessibility
- [ ] Keyboard navigation works
- [ ] Screen reader support (ARIA labels)
- [ ] Focus management correct
- [ ] WCAG 2.1 AA compliant

### UX
- [ ] Loading states show
- [ ] Error states show
- [ ] Success toasts show
- [ ] Smooth animations

### Performance
- [ ] Page loads < 2 seconds
- [ ] Optimistic updates instant
- [ ] Images lazy loaded
- [ ] No layout shift

---

## 🚀 Ready for Review

After completing all checklist items:
1. Run full test suite: `npm test && npx playwright test`
2. Manual testing in browser (all flows)
3. Test on mobile device (responsive)
4. Test accessibility (keyboard nav, screen reader)
5. Commit changes
6. Create pull request
7. Request code review

---

**Good luck! Build a great UX! 🎨**
