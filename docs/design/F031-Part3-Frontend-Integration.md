# F031-Part3 - Playback History and Resume: Frontend Integration

**Feature ID**: F031-Part3
**Version**: 1.0
**Last Updated**: 2025-11-09
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: TBD

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Frontend Changes](#4-frontend-changes)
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

This is **Part 3 of 3** for F031: Playback History and Resume. This part implements the user-facing frontend integration that delivers the seamless resume experience to end users.

**What Part 3 Delivers**:
- Enhanced audio player with auto-resume and progress tracking
- Listening history page with pagination and filters
- "Continue listening" widget on dashboard
- E2E tests with Playwright
- Accessible UI components (WCAG 2.1 AA compliant)

**Prerequisites**: Part 1 (database + services) AND Part 2 (API endpoints) must be complete.

**UX Goal**: Match the seamless resume experience of Spotify/YouTube where users can pick up exactly where they left off across devices.

### Feature ID
- **ID**: F031-Part3
- **Phase**: Phase 2 - Frontend & Admin UI
- **Priority**: HIGH (user-facing feature, competitive parity)
- **Effort Estimate**: Medium (2-3 days)

### Dependencies
- **Depends On**:
  - F031-Part1: Database Schema & Backend Core Services (MUST be complete)
  - F031-Part2: Backend API Endpoints (MUST be complete)
- **Blocks**: None (final part of F031)

### Affected Modules
- [ ] Backend (Python/FastAPI) - handled in Parts 1-2
- [x] Frontend (Next.js/React) - THIS PART
- [ ] Database (PostgreSQL) - handled in Part 1
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Parent Feature**: F031 - Playback History and Resume (all 3 parts)
- **Part 1 (Dependency)**: `docs/design/F031-Part1-Database-Services.md`
- **Part 2 (Dependency)**: `docs/design/F031-Part2-Backend-API.md`
- **API Design**: `docs/api-design.md`
- **Architecture**: `docs/architecture.md`

---

## 2. Database Changes

### Schema Changes Required
- [ ] **NO** - No database changes (handled in Part 1)

**Justification**: Part 3 consumes the database schema and API endpoints from Parts 1-2. No schema modifications needed.

---

## 3. API Changes

### API Changes Required
- [ ] **NO** - No API changes (handled in Part 2)

**Justification**: Part 3 consumes the 8 API endpoints created in Part 2. No new endpoints needed.

**API Endpoints Used**:
1. POST `/api/v1/playback/progress` - Record playback progress
2. GET `/api/v1/playback/progress/{episode_id}` - Get resume position
3. DELETE `/api/v1/playback/progress/{episode_id}` - Delete progress
4. GET `/api/v1/playback/history` - Get listening history
5. PATCH `/api/v1/playback/history/{episode_id}/complete` - Mark completed
6. PATCH `/api/v1/playback/history/{episode_id}/favorite` - Toggle favorite
7. GET `/api/v1/playback/continue-listening` - Continue listening widget
8. GET `/api/v1/playback/stats` - Playback statistics

---

## 4. Frontend Changes

### Frontend Changes Required
- [x] **YES** - Frontend components will be added/modified (complete sections below)

---

### 4.1 Audio Player Enhancement

**File**: `frontend/components/episodes/EpisodeAudioPlayer.tsx`

**Current State** (from existing code):
- Uses `useAudioPlayer` hook
- Has play/pause, seek, volume controls
- Client component ('use client')
- No auto-resume functionality
- No progress tracking

**Required Changes**:

#### Change 1: Auto-Resume on Play

**Feature**: When user clicks play, automatically resume from last saved position (if exists).

**Implementation**:
1. On component mount, check if episode has saved progress:
   - Call `GET /api/v1/playback/progress/{episode_id}`
   - If 200 OK: Extract `currentPositionSeconds` from response
   - If 404 Not Found: Start from 0 (no saved progress)
2. Set initial playback position to `currentPositionSeconds`
3. Show resume indicator UI ("Resume from X:XX" button)

**UX Flow**:
```
User clicks episode → Player loads
  ↓
Check for saved progress (API call)
  ↓
  ├─ Progress found (200 OK)
  │  ↓
  │  Show "Resume from 3:45" button
  │  User clicks "Resume" → Seek to 3:45, auto-play
  │  User clicks "Restart" → Seek to 0:00, auto-play
  │
  └─ No progress (404)
     ↓
     Start from 0:00
```

**Code Pattern**:
```typescript
// useAudioPlayer hook enhancement
const [resumePosition, setResumePosition] = useState<number | null>(null);
const [showResumePrompt, setShowResumePrompt] = useState(false);

useEffect(() => {
  async function fetchResumePosition() {
    try {
      const response = await fetch(`/api/v1/playback/progress/${episodeId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });

      if (response.ok) {
        const data = await response.json();
        setResumePosition(data.currentPositionSeconds);
        setShowResumePrompt(true);
      }
    } catch (error) {
      // No saved progress, start from beginning
      setResumePosition(null);
    }
  }

  fetchResumePosition();
}, [episodeId]);
```

#### Change 2: Progress Tracking

**Feature**: Automatically save playback progress every 30 seconds while playing.

**Implementation**:
1. Create interval that fires every 30 seconds while `isPlaying === true`
2. On interval tick, call `POST /api/v1/playback/progress` with:
   - `episodeId`: Current episode ID
   - `currentPositionSeconds`: Math.floor(currentTime)
   - `episodeDurationSeconds`: Math.floor(duration)
   - `completionPercentage`: Math.floor((currentTime / duration) * 100)
   - `listenTimeSeconds`: 30 (increment for each save)
   - `device`: "web"
3. Handle errors gracefully (don't block playback)
4. Clear interval on pause or component unmount

**Debounce Logic**:
- Save every 30 seconds during playback
- Save immediately on pause
- Save immediately on seek (after 1 second delay to avoid rapid seeks)
- Save immediately on unmount (component cleanup)

**Code Pattern**:
```typescript
// Progress tracking interval
useEffect(() => {
  if (!isPlaying) return;

  const interval = setInterval(async () => {
    await saveProgress();
  }, 30000); // 30 seconds

  return () => clearInterval(interval);
}, [isPlaying, currentTime, duration]);

async function saveProgress() {
  const completionPercentage = Math.floor((currentTime / duration) * 100);

  try {
    await fetch('/api/v1/playback/progress', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`
      },
      body: JSON.stringify({
        episodeId: episodeId,
        currentPositionSeconds: Math.floor(currentTime),
        episodeDurationSeconds: Math.floor(duration),
        completionPercentage: Math.min(completionPercentage, 100),
        listenTimeSeconds: 30,
        device: 'web'
      })
    });
  } catch (error) {
    console.error('Failed to save progress:', error);
    // Don't block playback on error
  }
}
```

#### Change 3: Mark as Completed

**Feature**: Automatically mark episode as completed when user reaches 95%+ completion.

**Implementation**:
1. Watch `currentTime` and `duration`
2. When `(currentTime / duration) >= 0.95`:
   - Call `PATCH /api/v1/playback/history/{episode_id}/complete`
   - Show completion toast notification
   - Delete saved progress (restart next time)
3. Mark episode only once per playback session

**Code Pattern**:
```typescript
const [hasMarkedComplete, setHasMarkedComplete] = useState(false);

useEffect(() => {
  const completionRatio = currentTime / duration;

  if (completionRatio >= 0.95 && !hasMarkedComplete) {
    markAsCompleted();
  }
}, [currentTime, duration, hasMarkedComplete]);

async function markAsCompleted() {
  setHasMarkedComplete(true);

  try {
    await fetch(`/api/v1/playback/history/${episodeId}/complete`, {
      method: 'PATCH',
      headers: { Authorization: `Bearer ${token}` }
    });

    // Delete progress (start from beginning next time)
    await fetch(`/api/v1/playback/progress/${episodeId}`, {
      method: 'DELETE',
      headers: { Authorization: `Bearer ${token}` }
    });

    toast.success('Episode completed!');
  } catch (error) {
    console.error('Failed to mark complete:', error);
  }
}
```

---

### 4.2 Listening History Page

**New Page**: `frontend/app/(dashboard)/history/page.tsx`

**Route**: `/dashboard/history`

**Purpose**: Display user's listening history with pagination, filters, and actions.

**Components to Create**:

#### Component 1: HistoryPage (Main Page)

**Features**:
- Display paginated list of episodes user has played
- Show episode metadata (title, podcast, cover image, last played date)
- Show completion percentage with progress bar
- Show play count and total listen time
- Filters: Show completed/incomplete, filter by podcast
- Actions: Play, Mark complete, Toggle favorite, Restart (delete progress)

**Layout**:
```
┌─────────────────────────────────────────────────┐
│ Listening History                    [Filters]  │
├─────────────────────────────────────────────────┤
│                                                  │
│  ┌──────────────────────────────────────────┐  │
│  │ [Cover] Episode Title            45% ▓▓░░│  │
│  │         Podcast Title                    │  │
│  │         Last played: 2 hours ago         │  │
│  │         [▶ Play] [✓ Complete] [★ Fav]    │  │
│  └──────────────────────────────────────────┘  │
│                                                  │
│  ┌──────────────────────────────────────────┐  │
│  │ [Cover] Episode Title           100% ▓▓▓▓│  │
│  │         Podcast Title                 ✓  │  │
│  │         Last played: 1 day ago        ★  │  │
│  │         [▶ Play] [Restart]               │  │
│  └──────────────────────────────────────────┘  │
│                                                  │
│  [← Previous]          Page 1 of 5   [Next →]  │
└─────────────────────────────────────────────────┘
```

**API Integration**:
- GET `/api/v1/playback/history?limit=20&offset=0&includeCompleted=true`
- PATCH `/api/v1/playback/history/{episode_id}/complete`
- PATCH `/api/v1/playback/history/{episode_id}/favorite`
- DELETE `/api/v1/playback/progress/{episode_id}` (restart)

**Code Structure**:
```typescript
// frontend/app/(dashboard)/history/page.tsx
'use client';

import { useState, useEffect } from 'react';
import { HistoryList } from '@/components/history/HistoryList';
import { HistoryFilters } from '@/components/history/HistoryFilters';
import { Pagination } from '@/components/shared/Pagination';

export default function HistoryPage() {
  const [history, setHistory] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [includeCompleted, setIncludeCompleted] = useState(true);
  const [podcastId, setPodcastId] = useState<number | null>(null);

  useEffect(() => {
    fetchHistory();
  }, [page, includeCompleted, podcastId]);

  async function fetchHistory() {
    const offset = (page - 1) * 20;
    const params = new URLSearchParams({
      limit: '20',
      offset: String(offset),
      includeCompleted: String(includeCompleted),
      ...(podcastId && { podcastId: String(podcastId) })
    });

    const response = await fetch(`/api/v1/playback/history?${params}`, {
      headers: { Authorization: `Bearer ${token}` }
    });

    const data = await response.json();
    setHistory(data.history);
    setTotal(data.total);
  }

  return (
    <div className="container py-8">
      <h1>Listening History</h1>

      <HistoryFilters
        includeCompleted={includeCompleted}
        onIncludeCompletedChange={setIncludeCompleted}
        podcastId={podcastId}
        onPodcastIdChange={setPodcastId}
      />

      <HistoryList history={history} onUpdate={fetchHistory} />

      <Pagination
        currentPage={page}
        totalPages={Math.ceil(total / 20)}
        onPageChange={setPage}
      />
    </div>
  );
}
```

#### Component 2: HistoryEpisodeCard

**File**: `frontend/components/history/HistoryEpisodeCard.tsx`

**Features**:
- Display episode metadata (title, podcast, cover image)
- Show completion percentage with progress bar
- Show last played timestamp (relative: "2 hours ago")
- Show completed/favorite badges
- Action buttons: Play, Mark complete, Toggle favorite, Restart

**Props**:
```typescript
interface HistoryEpisodeCardProps {
  historyId: number;
  episodeId: number;
  podcastId: number;
  episodeTitle: string;
  podcastTitle: string;
  coverImage: string | null;
  lastPlayedAt: string;
  listenCount: number;
  totalListenTimeSeconds: number;
  completionPercentage: number;
  isCompleted: boolean;
  isFavorite: boolean;
  onUpdate: () => void;
}
```

**Actions**:
- **Play**: Navigate to episode page and auto-play
- **Mark Complete**: PATCH `/api/v1/playback/history/{episode_id}/complete`
- **Toggle Favorite**: PATCH `/api/v1/playback/history/{episode_id}/favorite`
- **Restart**: DELETE `/api/v1/playback/progress/{episode_id}` with confirmation dialog

#### Component 3: HistoryFilters

**File**: `frontend/components/history/HistoryFilters.tsx`

**Features**:
- Toggle: Show completed episodes (default: true)
- Dropdown: Filter by podcast (all podcasts by default)

**Code Pattern**:
```typescript
interface HistoryFiltersProps {
  includeCompleted: boolean;
  onIncludeCompletedChange: (value: boolean) => void;
  podcastId: number | null;
  onPodcastIdChange: (value: number | null) => void;
}
```

---

### 4.3 Continue Listening Dashboard Widget

**File**: `frontend/components/dashboard/ContinueListeningSection.tsx`

**Location**: Dashboard page (`/dashboard`)

**Purpose**: Show 3-5 recent in-progress episodes for quick resume access.

**Features**:
- Display 3-5 most recent incomplete episodes
- Show episode cover, title, podcast name
- Show completion percentage and resume position
- Click episode to navigate to episode page and auto-resume
- "View all" link to history page

**Layout**:
```
┌──────────────────────────────────────────────────┐
│ Continue Listening                   [View All]  │
├──────────────────────────────────────────────────┤
│                                                   │
│  ┌───────────┐  ┌───────────┐  ┌───────────┐   │
│  │  [Cover]  │  │  [Cover]  │  │  [Cover]  │   │
│  │           │  │           │  │           │   │
│  │  Episode  │  │  Episode  │  │  Episode  │   │
│  │  Title    │  │  Title    │  │  Title    │   │
│  │           │  │           │  │           │   │
│  │  45% ▓▓░░ │  │  78% ▓▓▓░ │  │  12% ▓░░░ │   │
│  │  3:45/8:20│  │  6:15/8:00│  │  1:00/8:30│   │
│  └───────────┘  └───────────┘  └───────────┘   │
└──────────────────────────────────────────────────┘
```

**API Integration**:
- GET `/api/v1/playback/continue-listening?limit=5`

**Code Structure**:
```typescript
// frontend/components/dashboard/ContinueListeningSection.tsx
'use client';

import { useState, useEffect } from 'react';
import { ContinueListeningCard } from './ContinueListeningCard';
import Link from 'next/link';

export function ContinueListeningSection() {
  const [episodes, setEpisodes] = useState([]);

  useEffect(() => {
    fetchContinueListening();
  }, []);

  async function fetchContinueListening() {
    const response = await fetch('/api/v1/playback/continue-listening?limit=5', {
      headers: { Authorization: `Bearer ${token}` }
    });

    const data = await response.json();
    setEpisodes(data.episodes);
  }

  if (episodes.length === 0) return null;

  return (
    <section className="mb-8">
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-2xl font-bold">Continue Listening</h2>
        <Link href="/dashboard/history" className="text-primary hover:underline">
          View All
        </Link>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-5 gap-4">
        {episodes.map((episode) => (
          <ContinueListeningCard key={episode.episodeId} episode={episode} />
        ))}
      </div>
    </section>
  );
}
```

**Component**: ContinueListeningCard
- Display episode cover image
- Display episode title (truncated)
- Display podcast title (muted text)
- Display completion percentage (progress bar)
- Display resume position ("3:45 / 8:20")
- Click to navigate to episode page

---

### 4.4 Playback Statistics (Optional)

**File**: `frontend/components/dashboard/PlaybackStatsCard.tsx`

**Location**: Dashboard page or user profile

**Purpose**: Show user's listening statistics.

**Features**:
- Total episodes played
- Total listen time (hours)
- Episodes completed
- Episodes in progress
- Favorite episodes count
- Most played podcast

**API Integration**:
- GET `/api/v1/playback/stats`

**Layout**:
```
┌─────────────────────────────────┐
│ Your Listening Stats            │
├─────────────────────────────────┤
│ Total Episodes:          42     │
│ Total Listen Time:    12.5 hrs  │
│ Completed:               30     │
│ In Progress:             12     │
│ Favorites:                5     │
│ Most Played:  Tech News Daily   │
└─────────────────────────────────┘
```

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Component Tests (React Testing Library)

**Test File**: `frontend/components/episodes/__tests__/EpisodeAudioPlayer.test.tsx`

**Test Cases Required** (20+ tests):

#### Audio Player Enhancement Tests (10 tests)
```typescript
describe('EpisodeAudioPlayer - Auto Resume', () => {
  it('fetches resume position on mount')
  it('shows resume prompt when progress exists (200 OK)')
  it('starts from beginning when no progress (404)')
  it('resumes from saved position when user clicks Resume')
  it('restarts from 0:00 when user clicks Restart')
  it('handles API error gracefully (network failure)')
});

describe('EpisodeAudioPlayer - Progress Tracking', () => {
  it('saves progress every 30 seconds while playing')
  it('does not save progress while paused')
  it('saves progress immediately on pause')
  it('saves progress immediately on unmount')
  it('calls POST /progress with correct payload')
  it('handles save errors gracefully (network failure)')
});

describe('EpisodeAudioPlayer - Mark as Completed', () => {
  it('marks episode as completed at 95% completion')
  it('shows completion toast notification')
  it('deletes saved progress after marking complete')
  it('does not mark complete multiple times')
});
```

**Test File**: `frontend/components/history/__tests__/HistoryEpisodeCard.test.tsx`

**Test Cases Required** (8 tests):
```typescript
describe('HistoryEpisodeCard', () => {
  it('displays episode metadata correctly')
  it('shows completion percentage with progress bar')
  it('shows completed badge when isCompleted = true')
  it('shows favorite badge when isFavorite = true')
  it('calls mark complete API on Complete button click')
  it('calls toggle favorite API on Favorite button click')
  it('shows confirmation dialog before restarting')
  it('deletes progress on Restart confirmation')
});
```

**Test File**: `frontend/components/dashboard/__tests__/ContinueListeningSection.test.tsx`

**Test Cases Required** (5 tests):
```typescript
describe('ContinueListeningSection', () => {
  it('fetches continue listening data on mount')
  it('displays episode cards with resume position')
  it('hides section when no episodes to continue')
  it('navigates to episode page on card click')
  it('limits display to 5 episodes')
});
```

---

### 5.2 Integration Tests

**Not applicable** - Component tests cover frontend integration.

---

### 5.3 E2E Tests (Playwright)

**Test File**: `frontend/tests/e2e/playback-history.spec.ts`

**Test Cases Required** (15+ tests):

#### E2E Flow 1: Auto-Resume
```typescript
test('user can resume playback from saved position', async ({ page }) => {
  // Login
  await page.goto('/login');
  await login(page, 'user@example.com', 'password');

  // Play episode, let it play for 2 minutes
  await page.goto('/episodes/123');
  await page.click('[data-testid="play-button"]');
  await page.waitForTimeout(120000); // 2 minutes
  await page.click('[data-testid="pause-button"]');

  // Navigate away
  await page.goto('/dashboard');

  // Return to episode
  await page.goto('/episodes/123');

  // Verify resume prompt appears
  await expect(page.locator('text=Resume from 2:00')).toBeVisible();

  // Click Resume
  await page.click('text=Resume');

  // Verify playback resumed from 2:00 (not 0:00)
  const currentTime = await page.locator('[data-testid="current-time"]').textContent();
  expect(currentTime).toContain('2:0');
});
```

#### E2E Flow 2: Progress Tracking
```typescript
test('progress is saved automatically while playing', async ({ page }) => {
  await page.goto('/episodes/123');
  await page.click('[data-testid="play-button"]');

  // Wait 35 seconds (should trigger progress save)
  await page.waitForTimeout(35000);

  // Verify POST /progress was called
  const requests = await page.context().waitForEvent('request', {
    predicate: (req) => req.url().includes('/api/v1/playback/progress') && req.method() === 'POST'
  });

  expect(requests).toBeTruthy();
});
```

#### E2E Flow 3: History Page
```typescript
test('user can view listening history', async ({ page }) => {
  await page.goto('/dashboard/history');

  // Verify history items displayed
  await expect(page.locator('[data-testid="history-item"]').first()).toBeVisible();

  // Verify pagination
  await expect(page.locator('text=Page 1 of')).toBeVisible();

  // Toggle favorite
  await page.click('[data-testid="favorite-button"]').first();
  await expect(page.locator('[data-testid="favorite-badge"]').first()).toBeVisible();
});
```

#### E2E Flow 4: Continue Listening Widget
```typescript
test('dashboard shows continue listening widget', async ({ page }) => {
  await page.goto('/dashboard');

  // Verify widget visible
  await expect(page.locator('text=Continue Listening')).toBeVisible();

  // Verify episodes displayed
  await expect(page.locator('[data-testid="continue-listening-card"]')).toHaveCount(5, { timeout: 5000 });

  // Click episode card
  await page.click('[data-testid="continue-listening-card"]').first();

  // Verify navigated to episode page
  await expect(page).toHaveURL(/\/episodes\/\d+/);

  // Verify auto-resume
  await expect(page.locator('text=Resume from')).toBeVisible();
});
```

#### E2E Flow 5: Mark as Completed
```typescript
test('episode marked as completed at 95%', async ({ page }) => {
  await page.goto('/episodes/123');
  await page.click('[data-testid="play-button"]');

  // Seek to 95% of duration
  const duration = await page.locator('[data-testid="duration"]').textContent();
  const seekPosition = parseDuration(duration) * 0.95;
  await page.click('[data-testid="seek-slider"]', { position: { x: seekPosition, y: 0 } });

  // Wait for completion
  await expect(page.locator('text=Episode completed!')).toBeVisible({ timeout: 10000 });
});
```

---

### 5.4 Accessibility Tests

**Test File**: `frontend/tests/a11y/playback-accessibility.spec.ts`

**Test Cases Required** (8 tests):

#### WCAG 2.1 AA Compliance
```typescript
test('audio player is keyboard accessible', async ({ page }) => {
  await page.goto('/episodes/123');

  // Tab to play button
  await page.keyboard.press('Tab');
  await expect(page.locator('[data-testid="play-button"]')).toBeFocused();

  // Press Enter to play
  await page.keyboard.press('Enter');
  await expect(page.locator('[data-testid="pause-button"]')).toBeVisible();

  // Tab to seek slider
  await page.keyboard.press('Tab');
  await expect(page.locator('[data-testid="seek-slider"]')).toBeFocused();

  // Arrow keys to seek
  await page.keyboard.press('ArrowRight');
  // Verify position changed
});

test('audio player has ARIA labels', async ({ page }) => {
  await page.goto('/episodes/123');

  // Verify ARIA labels
  await expect(page.locator('[aria-label="Play"]')).toBeVisible();
  await expect(page.locator('[aria-label="Seek"]')).toBeVisible();
  await expect(page.locator('[aria-label="Mute"]')).toBeVisible();
});

test('history page is screen reader accessible', async ({ page }) => {
  await page.goto('/dashboard/history');

  // Verify semantic HTML
  await expect(page.locator('main')).toBeVisible();
  await expect(page.locator('h1')).toHaveText('Listening History');

  // Verify list structure
  await expect(page.locator('ul[role="list"]')).toBeVisible();
});
```

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: YES (JWT token for all API calls)
- [x] **Authorization Required**: User can only access their own data (enforced by API)
- [x] **Input Validation**: All API payloads validated on backend
- [x] **Output Sanitization**: React auto-escapes, no dangerouslySetInnerHTML

---

### 6.1 Security Checklist

- [x] **XSS Prevention**: React auto-escapes, no dangerouslySetInnerHTML used
- [x] **CSRF Prevention**: Not applicable (stateless JWT auth)
- [x] **Authentication**: JWT token included in all API requests (Authorization header)
- [x] **Authorization**: Backend enforces user-scoped data (user_id from JWT)
- [x] **HTTPS Only**: Enforced at infrastructure level
- [x] **No Secrets in Frontend**: API calls use backend endpoints (no direct database access)

**JWT Token Handling**:
```typescript
// NEVER hardcode tokens
const token = getAccessToken(); // From secure storage

// ALWAYS use Authorization header
const headers = {
  'Content-Type': 'application/json',
  Authorization: `Bearer ${token}`
};
```

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Component Render Time | < 100ms | React DevTools Profiler |
| API Request Time (p95) | < 200ms | Network tab |
| Dashboard Load Time | < 1s | Lighthouse |
| Audio Player Load Time | < 500ms | Custom performance marks |
| E2E Test Duration | < 5 min | Playwright report |

---

### 7.1 Frontend Performance

**Optimizations Required**:
- [x] Lazy load history page (use dynamic import)
- [x] Debounce progress saves (30 second interval)
- [x] Use SWR/React Query for caching (continue listening widget)
- [x] Virtualize history list for large datasets (react-window)
- [x] Optimize images (Next.js Image component with blur placeholder)

**Example - Lazy Loading**:
```typescript
// Lazy load history page
const HistoryPage = dynamic(() => import('@/app/(dashboard)/history/page'), {
  loading: () => <LoadingSpinner />,
  ssr: false
});
```

**Example - Caching with SWR**:
```typescript
import useSWR from 'swr';

function ContinueListeningSection() {
  const { data, error, mutate } = useSWR(
    '/api/v1/playback/continue-listening?limit=5',
    fetcher,
    {
      revalidateOnFocus: false,
      dedupingInterval: 60000 // 1 minute
    }
  );

  if (error) return null;
  if (!data) return <LoadingSpinner />;

  return <>{/* Render episodes */}</>;
}
```

---

## 8. Implementation Details

### 8.1 Frontend Implementation

**Files to Create/Modify**:

#### New Files (Create)
- `frontend/app/(dashboard)/history/page.tsx` - History page
- `frontend/components/history/HistoryEpisodeCard.tsx` - Episode card for history
- `frontend/components/history/HistoryFilters.tsx` - Filter controls
- `frontend/components/dashboard/ContinueListeningSection.tsx` - Continue listening widget
- `frontend/components/dashboard/ContinueListeningCard.tsx` - Episode card for widget
- `frontend/components/dashboard/PlaybackStatsCard.tsx` - Statistics card (optional)
- `frontend/lib/api/playback.ts` - API client for playback endpoints

#### Modified Files (Update)
- `frontend/components/episodes/EpisodeAudioPlayer.tsx` - Add auto-resume + progress tracking
- `frontend/lib/hooks/useAudioPlayer.ts` - Enhanced hook with progress tracking
- `frontend/app/(dashboard)/dashboard/page.tsx` - Add continue listening widget

---

### 8.2 API Client Layer

**File**: `frontend/lib/api/playback.ts`

**Purpose**: Centralize all playback API calls with proper error handling.

**Code Structure**:
```typescript
// frontend/lib/api/playback.ts
import { getAccessToken } from '@/lib/auth';

const BASE_URL = '/api/v1/playback';

interface PlaybackProgressRequest {
  episodeId: number;
  currentPositionSeconds: number;
  episodeDurationSeconds: number;
  completionPercentage: number;
  listenTimeSeconds: number;
  device: string;
}

interface PlaybackProgressResponse {
  progressId: number;
  userId: number;
  episodeId: number;
  currentPositionSeconds: number;
  episodeDurationSeconds: number | null;
  lastUpdatedAt: string;
  lastDevice: string | null;
}

export async function recordProgress(data: PlaybackProgressRequest): Promise<PlaybackProgressResponse> {
  const token = getAccessToken();
  const response = await fetch(`${BASE_URL}/progress`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`
    },
    body: JSON.stringify(data)
  });

  if (!response.ok) {
    throw new Error('Failed to record progress');
  }

  return response.json();
}

export async function getResumePosition(episodeId: number): Promise<PlaybackProgressResponse | null> {
  const token = getAccessToken();
  const response = await fetch(`${BASE_URL}/progress/${episodeId}`, {
    headers: { Authorization: `Bearer ${token}` }
  });

  if (response.status === 404) {
    return null; // No saved progress
  }

  if (!response.ok) {
    throw new Error('Failed to fetch resume position');
  }

  return response.json();
}

export async function deleteProgress(episodeId: number): Promise<void> {
  const token = getAccessToken();
  const response = await fetch(`${BASE_URL}/progress/${episodeId}`, {
    method: 'DELETE',
    headers: { Authorization: `Bearer ${token}` }
  });

  if (!response.ok && response.status !== 404) {
    throw new Error('Failed to delete progress');
  }
}

export async function markAsCompleted(episodeId: number): Promise<void> {
  const token = getAccessToken();
  const response = await fetch(`${BASE_URL}/history/${episodeId}/complete`, {
    method: 'PATCH',
    headers: { Authorization: `Bearer ${token}` }
  });

  if (!response.ok) {
    throw new Error('Failed to mark as completed');
  }
}

export async function toggleFavorite(episodeId: number): Promise<void> {
  const token = getAccessToken();
  const response = await fetch(`${BASE_URL}/history/${episodeId}/favorite`, {
    method: 'PATCH',
    headers: { Authorization: `Bearer ${token}` }
  });

  if (!response.ok) {
    throw new Error('Failed to toggle favorite');
  }
}

export async function getHistory(params: {
  limit?: number;
  offset?: number;
  includeCompleted?: boolean;
  podcastId?: number;
}) {
  const token = getAccessToken();
  const searchParams = new URLSearchParams({
    limit: String(params.limit || 20),
    offset: String(params.offset || 0),
    includeCompleted: String(params.includeCompleted ?? true),
    ...(params.podcastId && { podcastId: String(params.podcastId) })
  });

  const response = await fetch(`${BASE_URL}/history?${searchParams}`, {
    headers: { Authorization: `Bearer ${token}` }
  });

  if (!response.ok) {
    throw new Error('Failed to fetch history');
  }

  return response.json();
}

export async function getContinueListening(limit: number = 5) {
  const token = getAccessToken();
  const response = await fetch(`${BASE_URL}/continue-listening?limit=${limit}`, {
    headers: { Authorization: `Bearer ${token}` }
  });

  if (!response.ok) {
    throw new Error('Failed to fetch continue listening');
  }

  return response.json();
}

export async function getStats() {
  const token = getAccessToken();
  const response = await fetch(`${BASE_URL}/stats`, {
    headers: { Authorization: `Bearer ${token}` }
  });

  if (!response.ok) {
    throw new Error('Failed to fetch stats');
  }

  return response.json();
}
```

---

### 8.3 TDD Implementation Workflow

Follow strict **Component-Driven Development** with **TDD**:

**Phase 1: Audio Player Enhancement (TDD)**
1. 🔴 RED: Write test for fetching resume position
2. 🟢 GREEN: Implement API call in useEffect
3. 🔵 REFACTOR: Extract to custom hook
4. Repeat for progress tracking, mark as completed

**Phase 2: History Page (Component-Driven)**
1. 🔴 RED: Write test for HistoryEpisodeCard rendering
2. 🟢 GREEN: Create basic card component
3. 🔵 REFACTOR: Add actions (mark complete, favorite)
4. 🔴 RED: Write test for HistoryPage
5. 🟢 GREEN: Implement page with pagination
6. 🔵 REFACTOR: Add filters

**Phase 3: Continue Listening Widget (TDD)**
1. 🔴 RED: Write test for widget rendering
2. 🟢 GREEN: Create basic widget
3. 🔵 REFACTOR: Add SWR caching
4. Integrate into dashboard page

**Phase 4: E2E Tests (Test-After)**
1. Write E2E tests for complete user flows
2. Verify auto-resume, progress tracking, history page
3. Run Playwright tests in CI

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [ ] Component crashes or errors in production
- [ ] API integration breaks (500 errors)
- [ ] Performance degrades significantly (> 3s dashboard load)
- [ ] Accessibility issues reported (keyboard navigation broken)

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
# Revert commit
git revert <commit-sha>
git push origin claude/f031-playback-history-docs-011CUxyzSMWPMHthdarXhryZ
```

**Step 2: Verify Application**
```bash
# Rebuild frontend
npm run build

# Check for errors
npm run lint
npm run type-check
```

**Note**: No database or API rollback needed (Parts 1-2 remain functional).

---

## 10. Acceptance Criteria

All criteria must be met for Part 3 to be considered complete:

### Functional Criteria
- [ ] Audio player fetches resume position on load
- [ ] Audio player shows "Resume from X:XX" prompt when progress exists
- [ ] Audio player saves progress every 30 seconds while playing
- [ ] Audio player saves progress on pause and unmount
- [ ] Audio player marks episode as completed at 95%
- [ ] History page displays paginated episode list
- [ ] History page filters work (completed/incomplete, by podcast)
- [ ] History page actions work (mark complete, toggle favorite, restart)
- [ ] Continue listening widget displays on dashboard
- [ ] Continue listening widget shows 3-5 recent incomplete episodes
- [ ] Continue listening widget navigates to episode on click
- [ ] All API calls include JWT token (authenticated)
- [ ] Error states handled gracefully (network failures)

### Technical Criteria
- [ ] Components render without errors
- [ ] TypeScript type-checks pass (no any types)
- [ ] All component tests pass (20+ tests)
- [ ] All E2E tests pass (15+ tests)
- [ ] Accessibility tests pass (WCAG 2.1 AA)
- [ ] No console errors or warnings
- [ ] Performance targets met (< 1s dashboard load)

### UX Criteria
- [ ] Auto-resume prompt is clear and intuitive
- [ ] Progress bars show accurate completion percentage
- [ ] Last played timestamps are relative ("2 hours ago")
- [ ] Loading states display for async operations
- [ ] Toast notifications for user actions (completed, favorited)
- [ ] Responsive design (mobile, tablet, desktop)

### Accessibility Criteria
- [ ] Keyboard navigation works (Tab, Enter, Arrow keys)
- [ ] Screen reader announces playback state
- [ ] ARIA labels present on all interactive elements
- [ ] Focus indicators visible
- [ ] Color contrast meets WCAG 2.1 AA (4.5:1 ratio)

---

## 11. Definition of Done

All items must be checked before Part 3 is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before/with implementation)
- [ ] All component tests pass (100% pass rate, 20+ tests)
- [ ] All E2E tests pass (100% pass rate, 15+ tests)
- [ ] Test coverage ≥ 85% (verified with coverage report)
- [ ] No linting errors (`npm run lint` passes)
- [ ] No type errors (`npm run type-check` passes)
- [ ] No accessibility violations (`axe` scan clean)

### Documentation ✅
- [ ] This design document complete
- [ ] Component props documented (JSDoc comments)
- [ ] API client functions documented
- [ ] E2E tests documented (test names describe flow)

### User Experience ✅
- [ ] Feature works in Chrome, Firefox, Safari
- [ ] Feature works on mobile devices
- [ ] Loading states present for all async operations
- [ ] Error messages are user-friendly
- [ ] Responsive design implemented

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Feature works in test environment
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met (< 1s dashboard load)

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F031-Part3-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F031-Part3-review-prompt.md`
- **Agent Launch**: `docs/prompts/F031-Part3-agent-launch.md`
- **Part 1 (Dependency)**: `docs/design/F031-Part1-Database-Services.md` (MUST be complete)
- **Part 2 (Dependency)**: `docs/design/F031-Part2-Backend-API.md` (MUST be complete)

### Related Features
- **Depends On**: F031-Part1, F031-Part2
- **Related**: F024 (Mobile Responsive), F028 (Dashboard Enhancements)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `claude/f031-playback-history-docs-011CUxyzSMWPMHthdarXhryZ`
- **Git Commits**: TBD

---

**Document End**
