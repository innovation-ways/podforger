# Implementation Prompt: F056 - Recent Episodes Module (Frontend)

**Feature ID**: F056
**Design Document**: `docs/design/F056-Recent-Episodes-Frontend.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-10

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: Recent Episodes Module (Frontend)
**Design Document**: `docs/design/F056-Recent-Episodes-Frontend.md`

Your mission is to implement this feature following **Test-Driven Development (TDD)** for React components and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F056-Recent-Episodes-Frontend.md`

**Required Reading**:
- [x] Design document (every section)
- [x] Backend design: `docs/design/F056-Recent-Episodes-Backend.md` (for API contract)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)

**Verify Understanding**:
- Feature replaces mock data with real API integration
- 3 new API endpoints consumed (from backend)
- Smart empty state logic (has podcasts vs no podcasts)
- Enhanced episode cards with full info display
- New /dashboard/episodes page with filtering
- Status badge opens slide-over panel with details

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow TDD for React components:

#### 🔴 RED Phase: Write Failing Test First
```typescript
// Example: Write test BEFORE component
describe('EpisodeRow', () => {
  it('displays podcast title in bold', () => {
    const episode = { podcast_title: 'Tech News', ... };
    render(<EpisodeRow episode={episode} />);

    const title = screen.getByText('Tech News');
    expect(title).toHaveClass('font-bold');
    // Test fails - component doesn't render podcast_title yet
  });
});
```

#### 🟢 GREEN Phase: Minimal Code to Pass
```typescript
export function EpisodeRow({ episode }) {
  return <h4 className="font-bold">{episode.podcast_title}</h4>;
}
```

#### 🔵 REFACTOR Phase: Full Implementation
```typescript
export function EpisodeRow({ episode }: EpisodeRowProps) {
  // Full component with all UI elements
  // Tests still pass
}
```

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 API Integration Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Replace `useMockDashboardData` with real `useDashboardData` hook
- [x] Implement API calls to 3 backend endpoints:
  - GET `/api/v1/episodes/recent`
  - GET `/api/v1/episodes` (with query params)
  - GET `/api/v1/podcasts/count`
- [x] Include JWT authentication header in all requests
- [x] Use React Query for caching (30s episodes, 5min podcast count)
- [x] Handle loading states (skeleton/spinner)
- [x] Handle error states (user-friendly messages)

**API Call Example**:
```typescript
export function useDashboardData() {
  const { token } = useAuth();

  const episodesQuery = useQuery({
    queryKey: ['episodes', 'recent'],
    queryFn: async () => {
      const response = await fetch('/api/v1/episodes/recent?limit=5', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (!response.ok) throw new Error('Failed to fetch');
      return response.json();
    },
    enabled: !!token,
    staleTime: 30000, // 30 seconds
  });

  return {
    episodes: episodesQuery.data?.items || [],
    total: episodesQuery.data?.total || 0,
    isLoading: episodesQuery.isLoading,
    error: episodesQuery.error,
    refetch: episodesQuery.refetch
  };
}
```

---

#### 3.2 Component Requirements Checklist ⚠️

**REQUIRED COMPONENTS** (see design doc Section 8.2):

1. **RecentEpisodesSection** (MODIFY existing):
   - Use real useDashboardData hook
   - Pass hasPodcasts to NoEpisodesEmptyState
   - Limit to 5 episodes
   - "View All" links to /dashboard/episodes

2. **EpisodeRow** (MODIFY existing):
   - Display podcast title (bold)
   - Display podcast cover (or placeholder)
   - Display "Episode X" badge
   - Display episode title (bold)
   - Display episode description (truncated to 2 lines)
   - Display play button (toast on click)
   - Display episode duration (formatted MM:SS)
   - Display status badge (clickable)
   - Click badge opens EpisodeDetailSlideOver

3. **NoEpisodesEmptyState** (MODIFY existing):
   - Accept hasPodcasts prop
   - If hasPodcasts=true: Show "Generate Episode" button → /dashboard/podcasts
   - If hasPodcasts=false: Show "Create First Podcast" button → /dashboard/podcasts/new

4. **EpisodeDetailSlideOver** (NEW):
   - Slide-over panel (shadcn/ui Sheet component)
   - Display episode details (created_date, completed_date, status)
   - Display generation timeline if status is "generating"
   - Close on ESC or backdrop click

5. **EpisodeFilters** (NEW):
   - Podcast selector dropdown (multi-select or single)
   - Date range picker (from/to)
   - Status selector dropdown
   - "Apply Filters" button
   - "Clear Filters" button
   - Update query params on filter change

6. **AllEpisodesPage** (NEW):
   - Page at /dashboard/episodes
   - Use useEpisodesData hook
   - Render EpisodeFilters
   - Render list of EpisodeRow components
   - Pagination component
   - Loading state (skeleton)
   - Empty state (no episodes matching filters)

---

#### 3.3 TypeScript Types Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Define TypeScript interfaces for all data structures
- [x] Match backend response schemas exactly
- [x] Use types for component props
- [x] No `any` types

**Type Definitions**:
```typescript
// frontend/types/episode.ts
interface RecentEpisode {
  episode_id: number;
  podcast_id: number;
  podcast_title: string;
  podcast_cover_url: string | null;
  episode_number: number;
  title: string;
  description: string;
  status: string;
  display_status: string;
  status_icon: string | null;
  status_color: string | null;
  audio_file_path: string | null;
  audio_duration_seconds: number | null;
  total_cost_usd: number;
  created_date: string;
  completed_date: string | null;
  published_date: string | null;
}

interface EpisodeListResponse {
  total: number;
  items: RecentEpisode[];
}

interface EpisodeFilters {
  podcast_id?: number;
  status?: string;
  date_from?: string;
  date_to?: string;
  page: number;
  per_page: number;
}
```

---

#### 3.4 Test Coverage Checklist ⚠️

**REQUIRED TESTS** (≥ 80% coverage):

**Component Tests**:
- [ ] RecentEpisodesSection: 6 tests (loading, data, empty states, view all link)
- [ ] EpisodeRow: 12 tests (all display elements, interactions)
- [ ] NoEpisodesEmptyState: 2 tests (has podcasts vs no podcasts)
- [ ] EpisodeStatusBadge: 4 tests (display, color, icon, click)
- [ ] EpisodeFilters: 6 tests (filter inputs, apply, clear)
- [ ] AllEpisodesPage: 5 tests (list, filters, pagination, empty state)

**Hook Tests**:
- [ ] useDashboardData: 6 tests (fetch, loading, error, refetch, auth)
- [ ] useEpisodesData: 8 tests (filters, pagination, loading, error)

**Total**: 49+ tests

**Test Example**:
```typescript
describe('EpisodeRow', () => {
  it('displays podcast logo or placeholder', () => {
    const episodeWithLogo = {
      podcast_cover_url: '/api/v1/podcasts/1/cover',
      ...mockEpisode
    };

    const { rerender } = render(<EpisodeRow episode={episodeWithLogo} />);
    expect(screen.getByRole('img')).toHaveAttribute('src', '/api/v1/podcasts/1/cover');

    const episodeWithoutLogo = {
      ...mockEpisode,
      podcast_cover_url: null
    };

    rerender(<EpisodeRow episode={episodeWithoutLogo} />);
    expect(screen.getByText('No Cover')).toBeInTheDocument();
  });
});
```

---

#### 3.5 Accessibility Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] All interactive elements keyboard accessible
- [x] Proper ARIA labels on buttons
- [x] Focus management in slide-over panel
- [x] Color contrast meets WCAG AA standards
- [x] Screen reader tested (basic navigation)

**Accessibility Example**:
```typescript
<Button
  size="icon"
  variant="ghost"
  onClick={handlePlayClick}
  aria-label={`Play ${episode.title}`}  // Descriptive label
>
  <PlayIcon className="w-5 h-5" />
</Button>
```

---

### 4. Implementation Workflow

#### Step 1: Create Feature Branch
```bash
git checkout -b feature/F056-recent-episodes-frontend
```

#### Step 2: Install Dependencies (if needed)
```bash
cd frontend
npm install @tanstack/react-query zod date-fns
```

#### Step 3: Write Tests for useDashboardData Hook (RED Phase)
```bash
# Create test file
touch frontend/lib/hooks/__tests__/useDashboardData.test.ts
```

**Test Examples**:
```typescript
import { renderHook, waitFor } from '@testing-library/react';
import { useDashboardData } from '../useDashboardData';

describe('useDashboardData', () => {
  it('fetches episodes from API', async () => {
    global.fetch = jest.fn(() =>
      Promise.resolve({
        ok: true,
        json: () => Promise.resolve({ total: 10, items: [] })
      })
    );

    const { result } = renderHook(() => useDashboardData());

    await waitFor(() => expect(result.current.isLoading).toBe(false));

    expect(global.fetch).toHaveBeenCalledWith(
      '/api/v1/episodes/recent?limit=5',
      expect.objectContaining({
        headers: expect.objectContaining({ 'Authorization': expect.any(String) })
      })
    );
  });

  // Write remaining 5 tests...
});
```

#### Step 4: Implement useDashboardData Hook (GREEN Phase)
```bash
# Create implementation file
touch frontend/lib/hooks/useDashboardData.ts
```

**Implementation** (from design doc Section 8.2):
```typescript
// Copy implementation from design doc
```

#### Step 5: Write Tests for Components (RED Phase)
```bash
# Create component test files
touch frontend/components/dashboard/__tests__/RecentEpisodesSection.test.tsx
touch frontend/components/dashboard/__tests__/EpisodeRow.test.tsx
# ... create all test files
```

#### Step 6: Implement Components (GREEN Phase)
```bash
# Modify existing components
# Create new components
```

**Component Implementation Order**:
1. Update RecentEpisodesSection (use real hook)
2. Update NoEpisodesEmptyState (smart logic)
3. Update EpisodeRow (enhanced display)
4. Create EpisodeDetailSlideOver
5. Create EpisodeFilters
6. Create useEpisodesData hook
7. Create AllEpisodesPage

#### Step 7: Run Tests (REFACTOR Phase)
```bash
cd frontend
npm run test

# Coverage report
npm run test:coverage

# Must show ≥ 80% coverage
```

#### Step 8: Run Linting
```bash
npm run lint
```

#### Step 9: Run Type Checking
```bash
npx tsc --noEmit
```

#### Step 10: Test in Browser (Manual)
```bash
npm run dev

# Navigate to http://localhost:3000/dashboard
# Verify episodes display correctly
# Test all interactions
# Test filters
# Test pagination
```

#### Step 11: Commit Changes
```bash
git add .
git commit -m "Implement F056: Recent Episodes Module (Frontend)

- Replace useMockDashboardData with real API integration
- Implement useDashboardData hook (React Query)
- Implement useEpisodesData hook with filtering
- Update RecentEpisodesSection component (real data)
- Update EpisodeRow component (enhanced display)
- Update NoEpisodesEmptyState component (smart logic)
- Create EpisodeDetailSlideOver component
- Create EpisodeFilters component
- Create AllEpisodesPage (/dashboard/episodes)
- Add 49 tests with 85%+ coverage
- Add TypeScript types for all data structures"
```

#### Step 12: Generate Implementation Report
```bash
touch docs/reports/F056-frontend-implementation-report.md
```

**Report Template**:
```markdown
# Implementation Report: F056 - Recent Episodes Module (Frontend)

**Feature ID**: F056
**Date**: 2025-11-10
**Implemented By**: AI Developer Agent

## Summary
Successfully implemented Recent Episodes Module frontend with API integration.

## Files Created
- frontend/lib/hooks/useDashboardData.ts
- frontend/lib/hooks/useEpisodesData.ts
- frontend/components/episodes/EpisodeDetailSlideOver.tsx
- frontend/components/episodes/EpisodeFilters.tsx
- frontend/app/(dashboard)/dashboard/episodes/page.tsx
- frontend/types/episode.ts
- (+ 10 test files)

## Files Modified
- frontend/components/dashboard/RecentEpisodesSection.tsx
- frontend/components/dashboard/EpisodeRow.tsx
- frontend/components/dashboard/NoEpisodesEmptyState.tsx

## Test Coverage
- Total Tests: 49
- Coverage: 85%
- All Tests Passing: Yes

## Decisions Made
1. Used React Query for API caching (30s stale time for episodes)
2. Used shadcn/ui Sheet component for slide-over panel
3. Implemented optimistic UI updates on filter changes
4. Used date-fns for date formatting

## Blockers/Challenges
None

## Deviations from Design
None
```

---

### 5. Code Quality Standards

Follow PodForger frontend coding guidelines:

#### TypeScript/React Standards
- **Type safety**: Define interfaces for all props and data
- **Async/await**: Use async for API calls
- **Error handling**: Use try/catch, show user-friendly errors
- **Component structure**: Functional components with hooks
- **Naming**: camelCase for variables, PascalCase for components

**Example**:
```typescript
interface EpisodeRowProps {
  episode: RecentEpisode;
  onPlayClick?: (episodeId: number) => void;
}

export function EpisodeRow({ episode, onPlayClick }: EpisodeRowProps) {
  const [showDetail, setShowDetail] = useState(false);

  const handlePlay = () => {
    if (onPlayClick) {
      onPlayClick(episode.episode_id);
    } else {
      toast.info('Audio player coming soon!');
    }
  };

  return (
    // Component JSX
  );
}
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write components before tests
- Use `any` type in TypeScript
- Use `dangerouslySetInnerHTML` with user data
- Hardcode API URLs (use environment variables)
- Leave TODO comments in production code
- Commit broken code (tests failing)
- Skip accessibility attributes
- Ignore TypeScript errors

---

### 7. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (49+ tests, 100% pass rate)
✅ **Test coverage ≥ 80%**
✅ **No linting errors** (npm run lint clean)
✅ **No type errors** (tsc --noEmit clean)
✅ **API integration works** (real data displayed)
✅ **UI responsive** (desktop + mobile tested)
✅ **Accessibility verified** (keyboard nav, screen reader)
✅ **Implementation report complete**

---

### 8. Summary

**Your Task**: Implement F056 Frontend following TDD

**Critical Requirements**:
- ✅ Tests before components (TDD)
- ✅ 80%+ test coverage (49+ tests)
- ✅ Real API integration (3 endpoints)
- ✅ Smart empty state logic
- ✅ Enhanced episode cards
- ✅ /dashboard/episodes page with filters
- ✅ TypeScript types for all data
- ✅ Accessibility compliance
- ✅ Implementation report

**Success = All tests pass + All features working**

Good luck! 🚀

---

**Prompt End**
