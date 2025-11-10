# F056 - Recent Episodes Module (Frontend)

**Feature ID**: F056
**Version**: 1.0
**Last Updated**: 2025-11-10
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: TBD

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Seed Data / Configuration](#4-seed-data--configuration)
5. [Test Requirements](#5-test-requirements)
6. [Security Considerations](#6-security-considerations)
7. [Performance Requirements](#7-performance-requirements)
8. [Implementation Details](#8-implementation-details)
9. [Rollback Plan](#9-rollback-plan)
10. [Acceptance Criteria](#10-acceptance-criteria)
11. [Definition of Done](#11-definition-of-done)

---

## 1. Overview

### Feature Summary

The Recent Episodes Module (Frontend) implements the user interface components and pages to display episodes from the backend API. This replaces the current mock data implementation with real data integration, providing users with an accurate view of their episodes across all podcasts.

**Key Frontend Capabilities**:
- Dashboard section showing 5 most recent episodes
- Smart empty state ("Generate Episode" if has podcasts, "Create First Podcast" if none)
- Enhanced episode cards with podcast logo, episode number, title, description
- Click able status badges showing generation details (slide-over panel)
- Play button integration (mocked for now, ready for future player)
- "View All" page at `/dashboard/episodes` with filtering
- Episode filters: podcast selector, date range picker, status selector
- Full pagination support for large episode lists

### Feature ID
- **ID**: F056
- **Phase**: Phase 0 - Foundation Stage
- **Priority**: HIGH
- **Effort Estimate**: Medium (2-4 days)

### Dependencies
- **Depends On**:
  - F056-Backend: Backend API endpoints must be implemented first
  - Existing UI component library (shadcn/ui)
- **Blocks**: None

### Affected Modules
Check all that apply:
- [ ] Backend (Python/FastAPI)
- [x] Frontend (Next.js/React)
- [ ] Database (PostgreSQL)
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Backend Design**: `docs/design/F056-Recent-Episodes-Backend.md`
- **API Design**: `docs/api-design.md` (backend endpoints)

---

## 2. Database Changes

### Schema Changes Required
- [ ] **YES** - Database schema will be modified
- [x] **NO** - No database changes (frontend only) → Skip to Section 3

---

## 3. API Changes

### API Changes Required
- [ ] **YES** - API endpoints will be added/modified
- [x] **NO** - Frontend consumes existing backend APIs (F056-Backend) → Skip to Section 4

**Note**: This module does NOT create new API endpoints. It consumes the three endpoints created by F056-Backend:
- `GET /api/v1/episodes/recent`
- `GET /api/v1/episodes`
- `GET /api/v1/podcasts/count`

---

## 4. Seed Data / Configuration

### Seed Data Required
- [ ] **YES** - Seed data needed
- [x] **NO** - No seed data required (frontend only) → Skip to Section 5

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 80% (frontend standards)
- **Target Coverage**: 85%+

---

### 5.1 Unit Tests

**Test Files**:
- `frontend/components/dashboard/__tests__/RecentEpisodesSection.test.tsx`
- `frontend/components/dashboard/__tests__/EpisodeRow.test.tsx`
- `frontend/components/dashboard/__tests__/NoEpisodesEmptyState.test.tsx`
- `frontend/components/dashboard/__tests__/EpisodeStatusBadge.test.tsx`
- `frontend/components/episodes/__tests__/EpisodeFilters.test.tsx`
- `frontend/lib/__tests__/useDashboardData.test.ts`
- `frontend/lib/__tests__/useEpisodesData.test.ts`

**Test Cases Required (Components)**:

#### RecentEpisodesSection Component
```typescript
describe('RecentEpisodesSection', () => {
  it('renders loading state while fetching data', () => {
    // Mock hook to return loading=true
    // Render component
    // Assert loading skeleton displayed
  });

  it('renders episodes list when data loaded', () => {
    // Mock hook to return sample episodes
    // Render component
    // Assert episode rows rendered
  });

  it('renders empty state when user has no episodes and no podcasts', () => {
    // Mock hook to return empty episodes, has_podcasts=false
    // Render component
    // Assert "Create First Podcast" button displayed
  });

  it('renders empty state when user has podcasts but no episodes', () => {
    // Mock hook to return empty episodes, has_podcasts=true
    // Render component
    // Assert "Generate Episode" button displayed
  });

  it('limits displayed episodes to 5', () => {
    // Mock hook to return 10 episodes
    // Render component
    // Assert only 5 episodes displayed
  });

  it('clicking View All navigates to /dashboard/episodes', () => {
    // Render component
    // Click "View All" button
    // Assert navigation occurred
  });
});
```

#### EpisodeRow Component
```typescript
describe('EpisodeRow', () => {
  it('displays podcast title in bold', () => {
    // Render with sample episode
    // Assert podcast title rendered and bold
  });

  it('displays podcast cover image', () => {
    // Render with episode that has podcast_cover_url
    // Assert image rendered with correct src
  });

  it('displays placeholder image when cover missing', () => {
    // Render with episode where podcast_cover_url is null
    // Assert placeholder image displayed
  });

  it('displays episode number tag', () => {
    // Render with episode_number=12
    // Assert "Episode 12" tag displayed
  });

  it('displays episode title in bold', () => {
    // Render component
    // Assert episode title displayed and bold
  });

  it('displays episode description', () => {
    // Render component
    // Assert description text displayed
  });

  it('displays play button', () => {
    // Render component
    // Assert play button present
  });

  it('clicking play button shows toast (mocked player)', () => {
    // Render component
    // Click play button
    // Assert toast "Audio player coming soon!" displayed
  });

  it('displays episode duration formatted correctly', () => {
    // Render with duration_seconds=754
    // Assert "12:34" displayed
  });

  it('displays status badge with correct display_status', () => {
    // Render with episode status='completed', display_status='Completed'
    // Assert badge shows "Completed"
  });

  it('clicking status badge opens detail slide-over', () => {
    // Render component
    // Click status badge
    // Assert slide-over panel opened
  });

  it('clicking card navigates to episode detail page', () => {
    // Render component
    // Click card (not on play button or status)
    // Assert navigation to /episodes/{episode_id}
  });
});
```

#### EpisodeStatusBadge Component
```typescript
describe('EpisodeStatusBadge', () => {
  it('renders display_status text', () => {
    // Render with display_status='Published'
    // Assert "Published" text displayed
  });

  it('applies correct color class based on status_color', () => {
    // Render with status_color='#10B981'
    // Assert badge has green color class
  });

  it('displays status icon when provided', () => {
    // Render with status_icon='CheckCircle'
    // Assert CheckCircle icon rendered
  });

  it('is clickable and opens detail modal', () => {
    // Render component
    // Click badge
    // Assert onClick handler called
  });
});
```

**Test Cases Required (Hooks)**:

#### useDashboardData Hook
```typescript
describe('useDashboardData', () => {
  it('fetches data from /api/v1/episodes/recent', async () => {
    // Mock fetch to return sample data
    // Call hook
    // Assert fetch called with correct URL
  });

  it('fetches podcast count from /api/v1/podcasts/count', async () => {
    // Mock fetch
    // Call hook
    // Assert podcast count fetched
  });

  it('returns loading state while fetching', () => {
    // Call hook
    // Assert isLoading=true initially
  });

  it('returns error state when fetch fails', async () => {
    // Mock fetch to reject
    // Call hook
    // Assert error returned
  });

  it('returns data after successful fetch', async () => {
    // Mock fetch to resolve with data
    // Call hook
    // Assert data returned
  });

  it('supports refetch function', async () => {
    // Call hook
    // Call refetch()
    // Assert data re-fetched
  });
});
```

---

### 5.2 Integration Tests

Integration tests not critical for frontend (covered by E2E if needed).

---

### 5.3 Frontend Tests (if applicable)

All tests in Section 5.1 are frontend tests.

---

### 5.4 E2E Tests (if applicable)

**Test File**: `frontend/e2e/episodes.spec.ts`

**User Flow to Test**:
1. User logs in
2. User navigates to dashboard
3. User sees recent episodes section
4. User clicks "View All"
5. User sees episodes page with filters
6. User filters by podcast
7. User sees filtered results
8. User clicks episode to view details

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes - All pages require authentication
- [x] **Authorization Required**: User sees only their own episodes
- [x] **Input Validation**: Filter inputs validated before API calls
- [x] **Output Sanitization**: React auto-escapes output

---

### 6.1 Input Validation

**Fields to Validate (Client-Side)**:
| Field | Validation Rules |
|-------|------------------|
| date_from | Valid date format, not future date |
| date_to | Valid date format, not before date_from |
| podcast_id | Integer, from user's podcast list |
| status | String, from status mappings list |
| page | Integer, min 1 |
| per_page | Integer, min 1, max 100 |

**Validation Implementation**:
```typescript
import { z } from 'zod';

const episodeFiltersSchema = z.object({
  podcast_id: z.number().int().positive().optional(),
  status: z.string().optional(),
  date_from: z.string().regex(/^\d{4}-\d{2}-\d{2}$/).optional(),
  date_to: z.string().regex(/^\d{4}-\d{2}-\d{2}$/).optional(),
  page: z.number().int().min(1).default(1),
  per_page: z.number().int().min(1).max(100).default(20)
}).refine((data) => {
  if (data.date_from && data.date_to) {
    return new Date(data.date_from) <= new Date(data.date_to);
  }
  return true;
}, {
  message: "date_from must be before or equal to date_to"
});
```

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: N/A (frontend, backend handles)
- [x] **XSS Prevention**: React auto-escapes, no dangerouslySetInnerHTML used
- [x] **CSRF Prevention**: N/A (JWT token auth, stateless)
- [x] **Authentication**: JWT token sent with all API requests
- [x] **Authorization**: Backend enforces (frontend just displays)
- [x] **Secrets Management**: No secrets in frontend
- [x] **HTTPS Only**: Enforced by infrastructure
- [x] **Input Sanitization**: User input sanitized before display

---

### 6.3 Security Scanning

**Tools to Run**:
- [ ] `npm audit` (Frontend dependency vulnerabilities)
- [ ] Manual review of any third-party components
- [ ] Check for console.log statements with sensitive data

**Expected Result**: No HIGH or CRITICAL vulnerabilities

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Initial Page Load | < 2s | Lighthouse |
| Episode Card Render | < 100ms | React DevTools Profiler |
| Filter Apply Time | < 200ms | Performance API |
| Pagination Navigation | < 300ms | Performance API |

---

### 7.1 Database Performance

N/A (frontend) - Backend handles database queries

---

### 7.2 Caching Strategy

**Caching Needed**: [x] Yes [ ] No

**Cache Implementation**:
| Data | Cache Type | TTL | Invalidation Strategy |
|------|------------|-----|----------------------|
| Recent episodes | React Query | 30 seconds | On manual refetch or mutation |
| All episodes (filtered) | React Query | 30 seconds | On filter change or manual refetch |
| Podcast count | React Query | 5 minutes | On new podcast creation |
| Status mappings | React Query (persisted) | 1 day | On app update |

**Implementation**:
```typescript
import { useQuery } from '@tanstack/react-query';

export function useDashboardData() {
  const episodesQuery = useQuery({
    queryKey: ['episodes', 'recent'],
    queryFn: () => fetch('/api/v1/episodes/recent?limit=5').then(r => r.json()),
    staleTime: 30000, // 30 seconds
    cacheTime: 300000, // 5 minutes
  });

  const podcastCountQuery = useQuery({
    queryKey: ['podcasts', 'count'],
    queryFn: () => fetch('/api/v1/podcasts/count').then(r => r.json()),
    staleTime: 300000, // 5 minutes
    cacheTime: 600000, // 10 minutes
  });

  return {
    episodes: episodesQuery.data?.items || [],
    total: episodesQuery.data?.total || 0,
    hasPodcasts: podcastCountQuery.data?.has_podcasts || false,
    isLoading: episodesQuery.isLoading || podcastCountQuery.isLoading,
    error: episodesQuery.error || podcastCountQuery.error,
    refetch: () => {
      episodesQuery.refetch();
      podcastCountQuery.refetch();
    }
  };
}
```

---

## 8. Implementation Details

### 8.1 Backend Implementation

N/A (frontend only) - Backend covered in F056-Backend design document

---

### 8.2 Frontend Implementation

**Files to Create/Modify**:

**New Files**:
- `frontend/lib/hooks/useDashboardData.ts` - Replace mock hook with real API integration
- `frontend/lib/hooks/useEpisodesData.ts` - Hook for /dashboard/episodes page
- `frontend/lib/api/episodes.ts` - API client functions for episodes
- `frontend/app/(dashboard)/dashboard/episodes/page.tsx` - All episodes page
- `frontend/components/episodes/EpisodeFilters.tsx` - Filter components
- `frontend/components/episodes/EpisodeDetailSlideOver.tsx` - Status detail panel
- `frontend/types/episode.ts` - TypeScript types for episodes

**Modified Files**:
- `frontend/components/dashboard/RecentEpisodesSection.tsx` - Use real data hook
- `frontend/components/dashboard/EpisodeRow.tsx` - Enhanced display with all required fields
- `frontend/components/dashboard/NoEpisodesEmptyState.tsx` - Smart empty state logic
- `frontend/components/shared/EpisodeStatusBadge.tsx` - Click able badge with detail modal

---

**Key Components**:

#### useDashboardData Hook
```typescript
import { useQuery } from '@tanstack/react-query';
import { useAuth } from './useAuth';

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

interface DashboardData {
  episodes: RecentEpisode[];
  total: number;
  hasPodcasts: boolean;
  isLoading: boolean;
  error: Error | null;
  refetch: () => void;
}

export function useDashboardData(): DashboardData {
  const { token } = useAuth();

  const episodesQuery = useQuery({
    queryKey: ['episodes', 'recent'],
    queryFn: async () => {
      const response = await fetch('/api/v1/episodes/recent?limit=5', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });

      if (!response.ok) {
        throw new Error('Failed to fetch recent episodes');
      }

      return response.json();
    },
    enabled: !!token,
    staleTime: 30000,
  });

  const podcastCountQuery = useQuery({
    queryKey: ['podcasts', 'count'],
    queryFn: async () => {
      const response = await fetch('/api/v1/podcasts/count', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });

      if (!response.ok) {
        throw new Error('Failed to fetch podcast count');
      }

      return response.json();
    },
    enabled: !!token,
    staleTime: 300000,
  });

  return {
    episodes: episodesQuery.data?.items || [],
    total: episodesQuery.data?.total || 0,
    hasPodcasts: podcastCountQuery.data?.has_podcasts || false,
    isLoading: episodesQuery.isLoading || podcastCountQuery.isLoading,
    error: episodesQuery.error || podcastCountQuery.error,
    refetch: () => {
      episodesQuery.refetch();
      podcastCountQuery.refetch();
    }
  };
}
```

---

#### Enhanced EpisodeRow Component
```typescript
'use client';

import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import Image from 'next/image';
import { PlayIcon } from 'lucide-react';
import { useRouter } from 'next/navigation';
import { toast } from 'sonner';
import { EpisodeStatusBadge } from '@/components/shared/EpisodeStatusBadge';
import { formatDuration } from '@/lib/utils/format';
import { useState } from 'react';
import { EpisodeDetailSlideOver } from '@/components/episodes/EpisodeDetailSlideOver';

interface EpisodeRowProps {
  episode: {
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
    audio_duration_seconds: number | null;
    created_date: string;
    completed_date: string | null;
  };
}

export function EpisodeRow({ episode }: EpisodeRowProps) {
  const router = useRouter();
  const [showDetailPanel, setShowDetailPanel] = useState(false);

  const handleRowClick = () => {
    router.push(`/episodes/${episode.episode_id}`);
  };

  const handlePlayClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    toast.info('Audio player coming soon!');
  };

  const handleStatusClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    setShowDetailPanel(true);
  };

  return (
    <>
      <Card
        className="cursor-pointer hover:shadow-md transition-shadow"
        onClick={handleRowClick}
        data-testid="episode-row"
      >
        <CardContent className="flex items-start gap-4 p-4">
          {/* Podcast Logo */}
          <div className="w-16 h-16 relative rounded-lg overflow-hidden shrink-0">
            {episode.podcast_cover_url ? (
              <Image
                src={episode.podcast_cover_url}
                alt={episode.podcast_title}
                fill
                className="object-cover"
              />
            ) : (
              <div className="w-full h-full bg-gray-200 flex items-center justify-center text-gray-400">
                <span className="text-xs">No Cover</span>
              </div>
            )}
          </div>

          {/* Episode Info */}
          <div className="flex-1 min-w-0">
            {/* Podcast Title (Bold) */}
            <h4 className="font-bold text-sm text-gray-700 dark:text-gray-300 mb-1">
              {episode.podcast_title}
            </h4>

            {/* Episode Number Tag */}
            <Badge variant="outline" className="mb-2">
              Episode {episode.episode_number}
            </Badge>

            {/* Episode Title (Bold) */}
            <h3 className="font-bold text-base truncate mb-1">
              {episode.title}
            </h3>

            {/* Episode Description */}
            <p className="text-sm text-gray-600 dark:text-gray-400 line-clamp-2">
              {episode.description}
            </p>
          </div>

          {/* Status, Duration, Play Button */}
          <div className="flex flex-col items-end gap-2 shrink-0">
            {/* Status Badge (Clickable) */}
            <EpisodeStatusBadge
              status={episode.status}
              displayStatus={episode.display_status}
              icon={episode.status_icon}
              color={episode.status_color}
              onClick={handleStatusClick}
            />

            {/* Duration and Play Button */}
            <div className="flex items-center gap-2">
              {episode.audio_duration_seconds && (
                <span className="text-sm text-gray-600 dark:text-gray-400">
                  {formatDuration(episode.audio_duration_seconds)}
                </span>
              )}
              <Button
                size="icon"
                variant="ghost"
                onClick={handlePlayClick}
                aria-label={`Play ${episode.title}`}
              >
                <PlayIcon className="w-5 h-5" />
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Episode Detail Slide-Over */}
      <EpisodeDetailSlideOver
        episode={episode}
        open={showDetailPanel}
        onClose={() => setShowDetailPanel(false)}
      />
    </>
  );
}
```

---

#### NoEpisodesEmptyState Component (Smart Logic)
```typescript
import { Button } from '@/components/ui/button';
import { Mic, Plus } from 'lucide-react';
import Link from 'next/link';

interface NoEpisodesEmptyStateProps {
  hasPodcasts: boolean;
}

export function NoEpisodesEmptyState({ hasPodcasts }: NoEpisodesEmptyStateProps) {
  if (hasPodcasts) {
    // User has podcasts but no episodes - show "Generate Episode" button
    return (
      <div className="text-center py-12" data-testid="no-episodes-empty-state">
        <Mic className="w-16 h-16 text-gray-400 dark:text-gray-600 mx-auto mb-4" />
        <h3 className="text-lg font-semibold mb-2">
          No episodes generated yet
        </h3>
        <p className="text-gray-600 dark:text-gray-400 mb-6">
          Generate your first episode to get started
        </p>
        <Button asChild>
          <Link href="/dashboard/podcasts">
            <Plus className="w-4 h-4 mr-2" />
            Generate Episode
          </Link>
        </Button>
      </div>
    );
  }

  // User has no podcasts - show "Create First Podcast" button
  return (
    <div className="text-center py-12" data-testid="no-episodes-empty-state-no-podcasts">
      <Mic className="w-16 h-16 text-gray-400 dark:text-gray-600 mx-auto mb-4" />
      <h3 className="text-lg font-semibold mb-2">
        You haven&apos;t created any podcasts yet
      </h3>
      <p className="text-gray-600 dark:text-gray-400 mb-6">
        Create your first podcast to start generating episodes
      </p>
      <Button asChild>
        <Link href="/dashboard/podcasts/new">
          <Plus className="w-4 h-4 mr-2" />
          Create Your First Podcast
        </Link>
      </Button>
    </div>
  );
}
```

---

#### All Episodes Page
```typescript
// frontend/app/(dashboard)/dashboard/episodes/page.tsx
'use client';

import { useState } from 'react';
import { useEpisodesData } from '@/lib/hooks/useEpisodesData';
import { EpisodeRow } from '@/components/dashboard/EpisodeRow';
import { EpisodeFilters } from '@/components/episodes/EpisodeFilters';
import { Pagination } from '@/components/ui/pagination';

export default function AllEpisodesPage() {
  const [filters, setFilters] = useState({
    podcast_id: undefined,
    status: undefined,
    date_from: undefined,
    date_to: undefined,
    page: 1,
    per_page: 20
  });

  const { episodes, total, isLoading, error } = useEpisodesData(filters);

  if (isLoading) {
    return <div>Loading...</div>; // TODO: Skeleton
  }

  if (error) {
    return <div>Error loading episodes</div>;
  }

  return (
    <div className="p-8">
      <h1 className="text-3xl font-bold mb-6">All Episodes</h1>

      {/* Filters */}
      <EpisodeFilters
        filters={filters}
        onFiltersChange={setFilters}
      />

      {/* Episodes List */}
      <div className="space-y-3 mt-6">
        {episodes.map((episode) => (
          <EpisodeRow key={episode.episode_id} episode={episode} />
        ))}
      </div>

      {/* Pagination */}
      {total > filters.per_page && (
        <Pagination
          currentPage={filters.page}
          totalPages={Math.ceil(total / filters.per_page)}
          onPageChange={(page) => setFilters({ ...filters, page })}
        />
      )}
    </div>
  );
}
```

---

### 8.3 TDD Implementation Workflow

Follow **TDD for React Components**:

**Step 1: RED (Write Failing Test)**
```typescript
it('renders podcast title in bold', () => {
  const episode = { podcast_title: 'Tech News', ... };
  render(<EpisodeRow episode={episode} />);

  const title = screen.getByText('Tech News');
  expect(title).toHaveClass('font-bold');
  // Test fails - component doesn't render podcast_title yet
});
```

**Step 2: GREEN (Minimal Code to Pass)**
```typescript
export function EpisodeRow({ episode }: EpisodeRowProps) {
  return (
    <div>
      <h4 className="font-bold">{episode.podcast_title}</h4>
    </div>
  );
}
```

**Step 3: REFACTOR (Full Implementation)**
```typescript
export function EpisodeRow({ episode }: EpisodeRowProps) {
  // Full implementation with layout, styling, interaction
  // Tests still pass
}
```

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [x] Deployment causes UI errors
- [x] API integration broken
- [x] Performance degrades significantly
- [x] User experience severely impacted

---

### 9.1 Rollback Steps

**Step 1: Revert Frontend Code**
```bash
git revert <commit-sha>
git push origin main
```

**Step 2: Clear Build Cache**
```bash
cd frontend
rm -rf .next
npm run build
```

**Step 3: Redeploy Frontend**
```bash
# Deploy to production
npm run deploy
```

**Step 4: Verify Application**
```bash
# Check homepage loads
curl https://podforger.com/dashboard

# Check mock data still works
# (useMockDashboardData should still be available as fallback)
```

---

### 9.2 Rollback Testing

- [ ] Rollback procedure documented above
- [ ] Rollback tested in staging environment
- [ ] Mock data fallback available
- [ ] Team notified of rollback procedure

---

## 10. Acceptance Criteria

All criteria must be met for feature to be considered complete:

### Functional Criteria
- [ ] Dashboard shows recent 5 episodes (real data from API)
- [ ] Empty state shows "Create First Podcast" button when user has no podcasts
- [ ] Empty state shows "Generate Episode" button when user has podcasts but no episodes
- [ ] Episode cards display podcast title (bold)
- [ ] Episode cards display podcast logo (or placeholder)
- [ ] Episode cards display "Episode X" tag below podcast title
- [ ] Episode cards display episode title (bold)
- [ ] Episode cards display episode description
- [ ] Episode cards display play button (shows toast on click)
- [ ] Episode cards display episode duration (formatted as MM:SS)
- [ ] Episode cards display status badge (clickable)
- [ ] Clicking status badge opens detail slide-over panel
- [ ] Slide-over shows generation details (created_date, completed_date, status)
- [ ] "View All" button navigates to /dashboard/episodes
- [ ] All episodes page shows all user episodes with pagination
- [ ] Filters work: podcast selector, date range, status selector
- [ ] Applying filters updates episode list
- [ ] Pagination works correctly
- [ ] UI is responsive (works on desktop and mobile)

### Technical Criteria
- [ ] useDashboardData hook fetches from /api/v1/episodes/recent
- [ ] useEpisodesData hook fetches from /api/v1/episodes
- [ ] API calls include JWT authentication
- [ ] API calls handle errors gracefully
- [ ] React Query caching configured (30s for episodes, 5min for podcast count)
- [ ] TypeScript types defined for all data structures
- [ ] No console errors or warnings
- [ ] No XSS vulnerabilities
- [ ] Performance targets met (< 2s page load)

### Testing Criteria
- [ ] All component tests pass (RecentEpisodesSection, EpisodeRow, etc.)
- [ ] All hook tests pass (useDashboardData, useEpisodesData)
- [ ] Test coverage ≥ 80%
- [ ] Manual testing completed (all user flows)
- [ ] Accessibility tested (keyboard navigation, screen reader)

---

## 11. Definition of Done

All items must be checked before feature is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before components)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 80% (verified with coverage report)
- [ ] No linting errors (`npm run lint` passes)
- [ ] No type errors (`tsc --noEmit` passes)
- [ ] No accessibility violations (axe-core scan clean)

### Documentation ✅
- [ ] This design document complete
- [ ] Component props documented (JSDoc comments)
- [ ] Hooks documented (usage examples)
- [ ] README updated (if new patterns introduced)

### Frontend ✅
- [ ] All components implemented
- [ ] All hooks implemented
- [ ] All pages implemented
- [ ] API integration complete
- [ ] TypeScript types defined
- [ ] Responsive design verified (desktop, tablet, mobile)
- [ ] Dark mode support verified

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Feature works in staging environment
- [ ] Rollback procedure documented
- [ ] Performance requirements met
- [ ] Accessibility requirements met
- [ ] Browser compatibility verified (Chrome, Firefox, Safari)

---

## Cross-References

### Related Documents
- **Backend Design**: `docs/design/F056-Recent-Episodes-Backend.md`
- **Implementation Prompt**: `docs/prompts/F056-frontend-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F056-frontend-review-prompt.md`
- **Agent Launch**: `docs/prompts/F056-agent-launch.md`
- **Implementation Report**: `docs/reports/F056-frontend-implementation-report.md` (generated during implementation)
- **Code Review Report**: `docs/reports/F056-frontend-code-review-report.md` (generated during review)

### Related Features
- **Depends On**: F056-Backend (API endpoints)
- **Blocks**: None
- **Related**: Dashboard UI components

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F056-recent-episodes-frontend`
- **Git Commits**: TBD

---

**Document End**
