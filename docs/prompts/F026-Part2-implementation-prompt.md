# Implementation Prompt: F026-Part2 - Public Library Browsing Page (Frontend UI)

**Feature ID**: F026-Part2
**Design Document**: `docs/design/F026-Part2-Frontend-UI.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-10

---

## Mission

You are an **AI Developer Agent** implementing F026-Part2: Frontend UI for Public Library Browsing.

**Dependencies**: Part 1 (Backend APIs) MUST be complete with code review PASSED.

Your mission is to create the user-facing library page using Next.js 16 + React 19, following TDD/TDV (Test-Driven Development/Validation).

---

## What You're Building

**Route**: `/library`

**Components**:
1. Library page at `app/library/page.tsx`
2. Episode card component
3. Filter panel (topics, duration, content area)
4. Sort dropdown
5. Pagination controls

**API Integration**: Connect to Part 1 backend APIs

---

## Implementation Workflow

### 1. Verify Part 1 APIs Ready
```bash
# Test backend APIs are working
curl "http://localhost:8000/api/v1/public/episodes?limit=5"
curl "http://localhost:8000/api/v1/public/content-areas"
```

**MUST return data** - if not, Part 1 is not ready.

### 2. Create Feature Branch
```bash
git checkout -b feature/F026-part2-frontend-library-ui
```

### 3. TDD/TDV Approach for Frontend

**Write E2E tests FIRST** (Test-Driven Validation):
```typescript
// frontend/e2e/public-library.spec.ts
test('library page loads and displays episodes', async ({ page }) => {
  await page.goto('/library');
  await expect(page.getByRole('heading', { name: 'Public Library' })).toBeVisible();
  await expect(page.locator('[data-testid="episode-card"]')).toHaveCount(20); // default limit
});
```

**Then implement** to pass tests.

### 4. Create Components

**File**: `app/library/page.tsx`
```typescript
'use client';

import { useQuery } from '@tanstack/react-query';
import { EpisodeCard } from '@/components/library/EpisodeCard';
import { FilterPanel } from '@/components/library/FilterPanel';
import { SortDropdown } from '@/components/library/SortDropdown';
import { PaginationControls } from '@/components/library/PaginationControls';

export default function LibraryPage() {
  const [filters, setFilters] = useState({});
  const [sort, setSort] = useState('recent');
  const [page, setPage] = useState(1);

  const { data, isLoading } = useQuery({
    queryKey: ['public-episodes', filters, sort, page],
    queryFn: () => fetchPublicEpisodes({ ...filters, sort, offset: (page - 1) * 20, limit: 20 })
  });

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-4xl font-bold mb-8">Public Library</h1>
      
      <div className="flex gap-8">
        <FilterPanel filters={filters} onChange={setFilters} />
        
        <div className="flex-1">
          <SortDropdown value={sort} onChange={setSort} />
          
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mt-6">
            {data?.episodes.map(ep => (
              <EpisodeCard key={ep.episode_id} episode={ep} />
            ))}
          </div>
          
          <PaginationControls
            currentPage={page}
            totalCount={data?.pagination.total_count}
            onPageChange={setPage}
          />
        </div>
      </div>
    </div>
  );
}
```

### 5. Mobile Responsive
Use Tailwind breakpoints:
- Mobile: `grid-cols-1`
- Tablet: `md:grid-cols-2`
- Desktop: `lg:grid-cols-3 xl:grid-cols-4`

### 6. Run E2E Tests
```bash
cd frontend
npm run test:e2e -- public-library.spec.ts
```

**MUST PASS** - 10+ tests covering all user flows.

---

## Critical Requirements

✅ Part 1 APIs working (test manually first)
✅ E2E tests written BEFORE implementation
✅ Mobile-responsive (test 3 viewports)
✅ TanStack Query for state management
✅ shadcn/ui components for UI
✅ Performance < 2s page load
✅ No console errors

❌ DO NOT start without Part 1 APIs working
❌ DO NOT skip E2E tests
❌ DO NOT use mock data (use real APIs)

---

## Success Criteria

- Library page accessible at `/library`
- Episodes display in responsive grid
- Filters and sorting functional
- Pagination works correctly
- E2E tests passing (10+)
- Mobile responsive
- Performance targets met

---

**Implementation Prompt End**
