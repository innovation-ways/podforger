# DD-F005 Implementation Prompt: Episode Management Module

**Module**: Frontend Module 5 - Episode Management & Playback
**Type**: TDD-Driven Frontend Implementation
**Standards**: WCAG 2.1 AA, TypeScript 5.3+, Next.js 15, TDD Compliance

---

## Overview

You are implementing **Module 5: Episode Management & Playback** for PodForger following strict **Test-Driven Development (TDD)** methodology. This module allows users to view, play, and manage podcast episodes.

**CRITICAL TDD Requirements**:
- 🔴 **RED**: Write failing test FIRST
- 🟢 **GREEN**: Write minimal code to pass test
- 🔵 **REFACTOR**: Clean up code while keeping tests green
- **Coverage**: 80%+ required for all new code
- **No exceptions**: Every feature must follow RED-GREEN-REFACTOR

---

## Required Reading

1. **`CLAUDE.md`** - PodForger TDD standards and quality gates
2. **`docs/design/DD-F005-Episode-Management.md`** - Complete specification
3. **`docs/frontend-architecture.md`** - Frontend patterns and structure
4. **`docs/api-design.md`** - Backend API contracts

---

## Implementation Phases

### Phase 1: Backend API Endpoints (2-3 days)

#### 🔴 RED Phase: Write Backend Tests First

**File**: `backend/tests/unit/api/test_episodes.py`

```python
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_get_episodes_list(client: AsyncClient, test_user_token: str):
    """Should return episodes list for podcast"""
    response = await client.get(
        "/api/v1/podcasts/1/episodes",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0
    assert "episode_id" in data[0]
    assert "title" in data[0]
    assert "status" in data[0]


@pytest.mark.asyncio
async def test_get_episodes_filter_by_status(client: AsyncClient, test_user_token: str):
    """Should filter episodes by status"""
    response = await client.get(
        "/api/v1/podcasts/1/episodes?status=completed",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert all(ep["status"] == "completed" for ep in data)


@pytest.mark.asyncio
async def test_get_episodes_sort_by_date(client: AsyncClient, test_user_token: str):
    """Should sort episodes by date"""
    response = await client.get(
        "/api/v1/podcasts/1/episodes?sort_by=date_desc",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    dates = [ep["created_at"] for ep in data]
    assert dates == sorted(dates, reverse=True)


@pytest.mark.asyncio
async def test_get_episodes_unauthorized(client: AsyncClient):
    """Should return 401 without auth token"""
    response = await client.get("/api/v1/podcasts/1/episodes")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_episodes_wrong_owner(client: AsyncClient, other_user_token: str):
    """Should return 403 if user doesn't own podcast"""
    response = await client.get(
        "/api/v1/podcasts/999/episodes",
        headers={"Authorization": f"Bearer {other_user_token}"}
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_generate_episode(client: AsyncClient, test_user_token: str):
    """Should create new episode and start generation"""
    response = await client.post(
        "/api/v1/episodes/generate",
        json={"podcast_id": 1},
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 202  # Accepted
    data = response.json()
    assert "episode_id" in data
    assert "message" in data
    assert data["message"] == "Episode generation started"


@pytest.mark.asyncio
async def test_get_episode_detail(client: AsyncClient, test_user_token: str):
    """Should return episode with segments, topics, and sources"""
    response = await client.get(
        "/api/v1/episodes/1",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert "episode_id" in data
    assert "segments" in data
    assert "topics" in data
    assert "source_articles" in data
    assert isinstance(data["segments"], list)
    assert isinstance(data["topics"], list)


@pytest.mark.asyncio
async def test_get_episode_not_found(client: AsyncClient, test_user_token: str):
    """Should return 404 for non-existent episode"""
    response = await client.get(
        "/api/v1/episodes/99999",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_retry_failed_episode(client: AsyncClient, test_user_token: str):
    """Should restart generation for failed episode"""
    # First create a failed episode (mock)
    # Then retry it
    response = await client.post(
        "/api/v1/episodes/3/retry",  # Assuming episode 3 is failed
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Episode generation restarted"


@pytest.mark.asyncio
async def test_retry_non_failed_episode(client: AsyncClient, test_user_token: str):
    """Should return 400 if episode is not failed"""
    response = await client.post(
        "/api/v1/episodes/1/retry",  # Completed episode
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 400
    assert "only retry failed episodes" in response.json()["detail"].lower()
```

**Run tests** (they should FAIL):
```bash
pytest tests/unit/api/test_episodes.py -v
# Expected: 10/10 FAILING (endpoints don't exist yet)
```

---

#### 🟢 GREEN Phase: Implement Backend Endpoints

**File**: `backend/app/api/v1/episodes.py`

```python
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, and_, or_, desc, asc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.user import User
from app.models.podcast import Podcast
from app.models.episode import Episode
from app.models.episode_segment import EpisodeSegment
from app.models.topic import Topic
from app.models.rss_article import RssArticle
from app.schemas.episode import (
    EpisodeListResponse,
    EpisodeDetailResponse,
    EpisodeGenerateRequest,
    EpisodeGenerateResponse,
    EpisodeRetryResponse,
)
from app.services.episode_generation import trigger_episode_generation

router = APIRouter(prefix="/api/v1", tags=["episodes"])


@router.get("/podcasts/{podcast_id}/episodes", response_model=list[EpisodeListResponse])
async def get_episodes(
    podcast_id: int,
    status: str | None = Query(None, description="Filter by episode status"),
    sort_by: str = Query("date_desc", regex="^(date_asc|date_desc)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all episodes for a podcast with optional filtering and sorting"""

    # Verify podcast ownership
    stmt = select(Podcast).where(Podcast.podcast_id == podcast_id)
    result = await db.execute(stmt)
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(status_code=404, detail="Podcast not found")

    if podcast.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    # Build query
    query = select(Episode).where(Episode.podcast_id == podcast_id)

    # Apply status filter
    if status:
        query = query.where(Episode.status == status)

    # Apply sorting
    if sort_by == "date_desc":
        query = query.order_by(desc(Episode.created_at))
    else:
        query = query.order_by(asc(Episode.created_at))

    result = await db.execute(query)
    episodes = result.scalars().all()

    return episodes


@router.post("/episodes/generate", response_model=EpisodeGenerateResponse, status_code=status.HTTP_202_ACCEPTED)
async def generate_episode(
    request: EpisodeGenerateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Trigger episode generation for a podcast"""

    # Verify podcast ownership
    stmt = select(Podcast).where(Podcast.podcast_id == request.podcast_id)
    result = await db.execute(stmt)
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(status_code=404, detail="Podcast not found")

    if podcast.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    # Get next episode number
    max_episode_query = select(Episode.episode_number).where(
        Episode.podcast_id == request.podcast_id
    ).order_by(desc(Episode.episode_number)).limit(1)
    result = await db.execute(max_episode_query)
    max_episode_number = result.scalar_one_or_none() or 0

    # Create new episode
    episode = Episode(
        podcast_id=request.podcast_id,
        episode_number=max_episode_number + 1,
        title=f"Episode {max_episode_number + 1}",  # Will be updated during generation
        status="pending",
    )

    db.add(episode)
    await db.commit()
    await db.refresh(episode)

    # Trigger background generation (async task)
    await trigger_episode_generation(episode.episode_id, db)

    return EpisodeGenerateResponse(
        episode_id=episode.episode_id,
        message="Episode generation started"
    )


@router.get("/episodes/{episode_id}", response_model=EpisodeDetailResponse)
async def get_episode_detail(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get detailed episode information with segments, topics, and sources"""

    # Query with all relationships loaded
    stmt = (
        select(Episode)
        .where(Episode.episode_id == episode_id)
        .options(
            selectinload(Episode.segments).selectinload(EpisodeSegment.casters),
            selectinload(Episode.topics).selectinload(Topic.research_sources),
            selectinload(Episode.source_articles),
            selectinload(Episode.podcast),
        )
    )

    result = await db.execute(stmt)
    episode = result.scalar_one_or_none()

    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")

    # Verify ownership
    if episode.podcast.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    return episode


@router.post("/episodes/{episode_id}/retry", response_model=EpisodeRetryResponse)
async def retry_episode_generation(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retry generation for a failed episode"""

    stmt = select(Episode).where(Episode.episode_id == episode_id).options(
        selectinload(Episode.podcast)
    )
    result = await db.execute(stmt)
    episode = result.scalar_one_or_none()

    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")

    if episode.podcast.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    if episode.status != "failed":
        raise HTTPException(
            status_code=400,
            detail="Can only retry failed episodes"
        )

    # Reset episode status
    episode.status = "pending"
    episode.error_message = None

    await db.commit()

    # Trigger background generation
    await trigger_episode_generation(episode.episode_id, db)

    return EpisodeRetryResponse(message="Episode generation restarted")
```

**Response Schemas** (`backend/app/schemas/episode.py`):

```python
from pydantic import BaseModel, Field
from datetime import datetime

class EpisodeListResponse(BaseModel):
    episode_id: int
    episode_number: int
    title: str
    status: str
    publish_date: datetime | None
    duration_seconds: int | None
    audio_url: str | None
    thumbnail_url: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class EpisodeGenerateRequest(BaseModel):
    podcast_id: int = Field(..., gt=0)


class EpisodeGenerateResponse(BaseModel):
    episode_id: int
    message: str


class EpisodeRetryResponse(BaseModel):
    message: str


# Detail response with nested relationships
class CasterInSegment(BaseModel):
    caster_id: int
    name: str
    voice_description: str | None

    model_config = {"from_attributes": True}


class SegmentResponse(BaseModel):
    episode_segment_id: int
    segment_type: str
    segment_order: int
    duration_seconds: int | None
    audio_url: str | None
    script: str
    casters: list[CasterInSegment]

    model_config = {"from_attributes": True}


class ResearchSourceResponse(BaseModel):
    source_id: int
    url: str
    title: str
    description: str
    retrieved_at: datetime

    model_config = {"from_attributes": True}


class TopicResponse(BaseModel):
    topic_id: int
    title: str
    description: str
    is_manual: bool
    research_sources: list[ResearchSourceResponse]

    model_config = {"from_attributes": True}


class SourceArticleResponse(BaseModel):
    article_id: int
    title: str
    url: str
    summary: str
    published_at: datetime
    rss_source: dict  # {source_id, name}

    model_config = {"from_attributes": True}


class PodcastInEpisode(BaseModel):
    podcast_id: int
    title: str
    cover_image_url: str | None

    model_config = {"from_attributes": True}


class EpisodeDetailResponse(BaseModel):
    episode_id: int
    episode_number: int
    title: str
    status: str
    publish_date: datetime | None
    duration_seconds: int | None
    audio_url: str | None
    thumbnail_url: str | None
    created_at: datetime
    updated_at: datetime
    error_message: str | None

    segments: list[SegmentResponse]
    topics: list[TopicResponse]
    source_articles: list[SourceArticleResponse]
    podcast: PodcastInEpisode

    model_config = {"from_attributes": True}
```

**Run tests again** (they should PASS):
```bash
pytest tests/unit/api/test_episodes.py -v
# Expected: 10/10 PASSING
```

---

#### 🔵 REFACTOR Phase: Clean Up Backend Code

**Refactoring Tasks**:
1. Extract query building to separate functions
2. Add docstrings to all endpoints
3. Ensure consistent error messages
4. Add input validation

---

### Phase 2: Frontend Setup & Mock Data (1 day)

#### 🔴 RED Phase: Create Mock Data Structure

**File**: `frontend/lib/mock-data/episodes.ts`

```typescript
import { EpisodeListItem, EpisodeDetail, EpisodeStatus, SegmentType } from '@/types/episode';

export const MOCK_EPISODES: EpisodeListItem[] = [
  {
    episode_id: 1,
    episode_number: 5,
    title: 'AI Breakthroughs and Climate Tech',
    status: 'completed',
    publish_date: '2025-10-28T09:00:00Z',
    duration_seconds: 1245,
    audio_url: '/audio/episode-5.mp3',
    thumbnail_url: '/images/episode-5-thumb.jpg',
    created_at: '2025-10-27T12:00:00Z',
    updated_at: '2025-10-27T14:30:00Z',
  },
  {
    episode_id: 2,
    episode_number: 4,
    title: 'Software Development Trends 2025',
    status: 'generating_audio',
    publish_date: null,
    duration_seconds: null,
    audio_url: null,
    thumbnail_url: null,
    created_at: '2025-10-27T08:00:00Z',
    updated_at: '2025-10-27T10:15:00Z',
  },
  // ... more episodes
];

export const MOCK_EPISODE_DETAIL: EpisodeDetail = {
  // ... complete mock from design doc
};

export function useMockEpisodes(podcastId: number) {
  return {
    data: MOCK_EPISODES,
    isLoading: false,
    error: null,
    refetch: () => Promise.resolve(),
  };
}

export function useMockEpisode(episodeId: number) {
  return {
    data: MOCK_EPISODE_DETAIL,
    isLoading: false,
    error: null,
    refetch: () => Promise.resolve(),
  };
}
```

**TypeScript Types** (`frontend/types/episode.ts`):

```typescript
export type EpisodeStatus =
  | 'pending'
  | 'generating_content'
  | 'generating_topics'
  | 'writing_script'
  | 'generating_audio'
  | 'processing_audio'
  | 'concatenating_audio'
  | 'completed'
  | 'failed';

export type SegmentType =
  | 'intro'
  | 'news'
  | 'main_transition'
  | 'topic'
  | 'quick_transition'
  | 'outro';

export interface EpisodeListItem {
  episode_id: number;
  episode_number: number;
  title: string;
  status: EpisodeStatus;
  publish_date: string | null;
  duration_seconds: number | null;
  audio_url: string | null;
  thumbnail_url: string | null;
  created_at: string;
  updated_at: string;
}

export interface EpisodeSegment {
  episode_segment_id: number;
  segment_type: SegmentType;
  segment_order: number;
  duration_seconds: number | null;
  audio_url: string | null;
  script: string;
  casters: {
    caster_id: number;
    name: string;
    voice_description: string | null;
  }[];
}

export interface ResearchSource {
  source_id: number;
  url: string;
  title: string;
  description: string;
  retrieved_at: string;
}

export interface EpisodeTopic {
  topic_id: number;
  title: string;
  description: string;
  is_manual: boolean;
  research_sources: ResearchSource[];
}

export interface SourceArticle {
  article_id: number;
  title: string;
  url: string;
  summary: string;
  published_at: string;
  rss_source: {
    source_id: number;
    name: string;
  };
}

export interface EpisodeDetail {
  episode_id: number;
  episode_number: number;
  title: string;
  status: EpisodeStatus;
  publish_date: string | null;
  duration_seconds: number | null;
  audio_url: string | null;
  thumbnail_url: string | null;
  created_at: string;
  updated_at: string;
  error_message: string | null;

  segments: EpisodeSegment[];
  topics: EpisodeTopic[];
  source_articles: SourceArticle[];
  podcast: {
    podcast_id: number;
    title: string;
    cover_image_url: string | null;
  };
}
```

---

### Phase 3: Episode List Page (2-3 days)

#### 🔴 RED Phase: Write Playwright Tests First

**File**: `tests/e2e/episodes-list.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('Episode List Page', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login');
    await page.fill('[name="email"]', 'test@example.com');
    await page.fill('[name="password"]', 'password123');
    await page.click('button[type="submit"]');
    await page.waitForURL('/dashboard');
    await page.goto('/podcasts/1/episodes');
  });

  test('displays episode list header with podcast title', async ({ page }) => {
    await expect(page.locator('[data-testid="episode-list-header"]')).toBeVisible();
    await expect(page.locator('h1')).toContainText('Tech News Daily');
    await expect(page.locator('[data-testid="generate-episode-button"]')).toBeVisible();
  });

  test('shows episodes as stacked cards', async ({ page }) => {
    const cards = page.locator('[data-testid="episode-card"]');
    await expect(cards).toHaveCount.greaterThanOrEqual(3);

    const firstCard = cards.first();
    await expect(firstCard.locator('img')).toBeVisible();
    await expect(firstCard.locator('[data-testid="play-button"]')).toBeVisible();
    await expect(firstCard.locator('[data-testid="view-details-button"]')).toBeVisible();
  });

  test('filters episodes by status', async ({ page }) => {
    await page.selectOption('[data-testid="status-filter"]', 'completed');
    await page.waitForTimeout(500);

    const cards = page.locator('[data-testid="episode-card"]');
    const count = await cards.count();
    expect(count).toBeGreaterThan(0);

    // All visible cards should have completed status
    for (let i = 0; i < count; i++) {
      const badge = cards.nth(i).locator('[data-testid="episode-status-badge"]');
      await expect(badge).toContainText('Completed');
    }
  });

  test('sorts episodes by date', async ({ page }) => {
    await page.selectOption('[data-testid="sort-selector"]', 'date_asc');
    await page.waitForTimeout(500);

    const firstCard = page.locator('[data-testid="episode-card"]').first();
    await expect(firstCard).toContainText('Episode #1');
  });

  test('generates new episode on button click', async ({ page }) => {
    await page.click('[data-testid="generate-episode-button"]');

    await expect(page).toHaveURL(/\/episodes\/\d+/);
    await expect(page.locator('[data-testid="episode-detail-header"]')).toBeVisible();
  });

  test('displays empty state when no episodes', async ({ page }) => {
    await page.goto('/podcasts/999/episodes');

    await expect(page.locator('[data-testid="episodes-empty-state"]')).toBeVisible();
    await expect(page.locator('text=No episodes yet')).toBeVisible();
  });

  test('expands inline player when play button clicked', async ({ page }) => {
    const firstCard = page.locator('[data-testid="episode-card"]').first();
    await firstCard.locator('[data-testid="play-button"]').click();

    await expect(firstCard.locator('[data-testid="inline-audio-player"]')).toBeVisible();
  });

  test('navigates to detail page on view details click', async ({ page }) => {
    const firstCard = page.locator('[data-testid="episode-card"]').first();
    await firstCard.locator('[data-testid="view-details-button"]').click();

    await expect(page).toHaveURL(/\/episodes\/\d+/);
  });
});
```

**Run tests** (they should FAIL):
```bash
npx playwright test tests/e2e/episodes-list.spec.ts
# Expected: 8/8 FAILING (components don't exist yet)
```

---

#### 🟢 GREEN Phase: Implement Episode List Components

**Step 1**: Create Episode List Page

**File**: `app/podcasts/[podcast_id]/episodes/page.tsx`

```tsx
'use client';

import { useState } from 'react';
import { useFetchEpisodes } from '@/lib/hooks/use-fetch-episodes';
import { EpisodeListHeader } from '@/components/episodes/EpisodeListHeader';
import { EpisodeListFilters } from '@/components/episodes/EpisodeListFilters';
import { EpisodeCard } from '@/components/episodes/EpisodeCard';
import { EpisodesEmptyState } from '@/components/episodes/EpisodesEmptyState';
import { EpisodeStatus } from '@/types/episode';

interface EpisodesPageProps {
  params: {
    podcast_id: string;
  };
}

export default function EpisodesPage({ params }: EpisodesPageProps) {
  const [statusFilter, setStatusFilter] = useState<EpisodeStatus | 'all'>('all');
  const [sortBy, setSortBy] = useState<'date_desc' | 'date_asc'>('date_desc');

  const { data: episodes, isLoading } = useFetchEpisodes(parseInt(params.podcast_id), {
    status: statusFilter,
    sortBy,
  });

  return (
    <div className="container mx-auto py-8 px-4">
      <EpisodeListHeader podcastId={params.podcast_id} />

      <EpisodeListFilters
        statusFilter={statusFilter}
        onStatusChange={setStatusFilter}
        sortBy={sortBy}
        onSortChange={setSortBy}
      />

      {isLoading ? (
        <div>Loading...</div>
      ) : episodes && episodes.length > 0 ? (
        <div className="space-y-4 mt-6">
          {episodes.map((episode) => (
            <EpisodeCard key={episode.episode_id} episode={episode} />
          ))}
        </div>
      ) : (
        <EpisodesEmptyState podcastId={params.podcast_id} />
      )}
    </div>
  );
}
```

**Step 2**: Implement remaining components from design doc:
- `EpisodeListHeader.tsx`
- `EpisodeListFilters.tsx`
- `EpisodeCard.tsx`
- `InlineAudioPlayer.tsx`
- `EpisodesEmptyState.tsx`
- `EpisodeStatusBadge.tsx` (shared component)

**Step 3**: Create TanStack Query hooks

**File**: `lib/hooks/use-fetch-episodes.ts`

```typescript
import { useQuery } from '@tanstack/react-query';
import { EpisodeListItem, EpisodeStatus } from '@/types/episode';

export function useFetchEpisodes(
  podcastId: number,
  filters: {
    status?: EpisodeStatus | 'all';
    sortBy?: 'date_desc' | 'date_asc';
  } = {}
) {
  return useQuery({
    queryKey: ['episodes', podcastId, filters.status, filters.sortBy],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (filters.status && filters.status !== 'all') {
        params.append('status', filters.status);
      }
      if (filters.sortBy) {
        params.append('sort_by', filters.sortBy);
      }

      const response = await fetch(
        `/api/v1/podcasts/${podcastId}/episodes?${params.toString()}`,
        {
          headers: {
            Authorization: `Bearer ${getToken()}`,
          },
        }
      );

      if (!response.ok) {
        throw new Error('Failed to fetch episodes');
      }

      return response.json() as Promise<EpisodeListItem[]>;
    },
    staleTime: 30000,
    refetchOnWindowFocus: true,
  });
}
```

**File**: `lib/hooks/use-generate-episode.ts`

```typescript
import { useMutation, useQueryClient } from '@tanstack/react-query';

export function useGenerateEpisode() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: { podcast_id: number }) => {
      const response = await fetch('/api/v1/episodes/generate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${getToken()}`,
        },
        body: JSON.stringify(data),
      });

      if (!response.ok) {
        throw new Error('Failed to generate episode');
      }

      return response.json() as Promise<{ episode_id: number; message: string }>;
    },
    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: ['episodes', variables.podcast_id] });
    },
  });
}
```

**Run tests again** (they should PASS):
```bash
npx playwright test tests/e2e/episodes-list.spec.ts
# Expected: 8/8 PASSING
```

---

#### 🔵 REFACTOR Phase

**Refactoring Tasks**:
1. Extract audio player logic to custom hook
2. Optimize re-renders with React.memo
3. Add loading skeletons
4. Improve error handling

---

### Phase 4: Episode Detail Page (3-4 days)

#### 🔴 RED Phase: Write Tests First

**File**: `tests/e2e/episode-detail.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('Episode Detail Page', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login');
    await page.fill('[name="email"]', 'test@example.com');
    await page.fill('[name="password"]', 'password123');
    await page.click('button[type="submit"]');
    await page.waitForURL('/dashboard');
  });

  test('displays episode metadata correctly', async ({ page }) => {
    await page.goto('/episodes/1');

    await expect(page.locator('[data-testid="episode-detail-header"]')).toBeVisible();
    await expect(page.locator('h1')).toContainText('Episode');
    await expect(page.locator('[data-testid="episode-status-badge"]')).toBeVisible();
  });

  test('shows main audio player for completed episodes', async ({ page }) => {
    await page.goto('/episodes/1');

    await expect(page.locator('[data-testid="episode-audio-player"]')).toBeVisible();
    await expect(page.locator('[data-testid="main-play-pause-button"]')).toBeVisible();
  });

  test('displays segment timeline visualization', async ({ page }) => {
    await page.goto('/episodes/1');

    await expect(page.locator('[data-testid="segment-timeline"]')).toBeVisible();
    const segments = page.locator('[data-testid="segment-block"]');
    await expect(segments).toHaveCount.greaterThanOrEqual(3);
  });

  test('opens segment details modal on segment click', async ({ page }) => {
    await page.goto('/episodes/1');

    await page.locator('[data-testid="segment-block"]').first().click();
    await expect(page.locator('[data-testid="segment-details-modal"]')).toBeVisible();
  });

  test('displays topics as clickable badges', async ({ page }) => {
    await page.goto('/episodes/1');

    await expect(page.locator('[data-testid="topic-summary"]')).toBeVisible();
    const badges = page.locator('[data-testid="topic-badge"]');
    await expect(badges).toHaveCount.greaterThanOrEqual(1);
  });

  test('opens topic research modal on topic click', async ({ page }) => {
    await page.goto('/episodes/1');

    await page.locator('[data-testid="topic-badge"]').first().click();
    await expect(page.locator('[data-testid="topic-research-modal"]')).toBeVisible();
  });

  test('displays source articles section', async ({ page }) => {
    await page.goto('/episodes/1');

    await expect(page.locator('[data-testid="source-articles-section"]')).toBeVisible();
  });

  test('shows generation progress for incomplete episodes', async ({ page }) => {
    await page.goto('/episodes/2');

    await expect(page.locator('[data-testid="episode-generation-progress"]')).toBeVisible();
  });

  test('allows retrying failed episode generation', async ({ page }) => {
    await page.goto('/episodes/3');

    await expect(page.locator('[data-testid="retry-button"]')).toBeVisible();
    await page.click('[data-testid="retry-button"]');

    await expect(page.locator('[data-testid="episode-generation-progress"]')).toBeVisible();
  });

  test('downloads audio when download button clicked', async ({ page }) => {
    await page.goto('/episodes/1');

    const downloadPromise = page.waitForEvent('download');
    await page.click('[data-testid="download-button"]');
    const download = await downloadPromise;

    expect(download.suggestedFilename()).toMatch(/\.mp3$/);
  });
});
```

**Run tests** (they should FAIL):
```bash
npx playwright test tests/e2e/episode-detail.spec.ts
# Expected: 10/10 FAILING
```

---

#### 🟢 GREEN Phase: Implement Episode Detail Components

**Implement components from design doc**:
1. `app/episodes/[episode_id]/page.tsx`
2. `EpisodeDetailHeader.tsx`
3. `EpisodeGenerationProgress.tsx` (with polling)
4. `EpisodeAudioPlayer.tsx`
5. `SegmentTimeline.tsx`
6. `SegmentDetailsModal.tsx`
7. `TopicSummary.tsx`
8. `TopicResearchModal.tsx`
9. `SourceArticlesSection.tsx`
10. `ShareButton.tsx` (shared component)

**Key Implementation**: Generation Progress with Polling

```tsx
// components/episodes/EpisodeGenerationProgress.tsx
'use client';

import { useEffect } from 'react';
import { useFetchEpisode } from '@/lib/hooks/use-fetch-episode';

export function EpisodeGenerationProgress({ episode }: { episode: EpisodeDetail }) {
  const { refetch } = useFetchEpisode(episode.episode_id);

  useEffect(() => {
    if (episode.status === 'completed' || episode.status === 'failed') {
      return;
    }

    const interval = setInterval(() => {
      refetch();
    }, 5000);

    return () => clearInterval(interval);
  }, [episode.status, refetch]);

  // ... rest of component
}
```

**Run tests again** (they should PASS):
```bash
npx playwright test tests/e2e/episode-detail.spec.ts
# Expected: 10/10 PASSING
```

---

### Phase 5: Audio Player (1-2 days)

#### 🔴 RED Phase: Write Audio Player Tests

**File**: `tests/e2e/audio-player.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('Audio Player', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login');
    await page.fill('[name="email"]', 'test@example.com');
    await page.fill('[name="password"]', 'password123');
    await page.click('button[type="submit"]');
    await page.waitForURL('/dashboard');
    await page.goto('/episodes/1');
  });

  test('plays and pauses audio', async ({ page }) => {
    const playButton = page.locator('[data-testid="main-play-pause-button"]');

    await playButton.click();
    await page.waitForTimeout(1000);
    await expect(playButton.locator('svg[class*="lucide-pause"]')).toBeVisible();

    await playButton.click();
    await expect(playButton.locator('svg[class*="lucide-play"]')).toBeVisible();
  });

  test('seeks to different position', async ({ page }) => {
    const seekSlider = page.locator('[data-testid="main-seek-slider"]');
    const sliderBox = await seekSlider.boundingBox();

    if (sliderBox) {
      await page.mouse.click(sliderBox.x + sliderBox.width / 2, sliderBox.y + sliderBox.height / 2);
      await page.waitForTimeout(500);
    }
  });

  test('adjusts volume', async ({ page }) => {
    const volumeSlider = page.locator('[data-testid="main-volume-slider"]');
    const sliderBox = await volumeSlider.boundingBox();

    if (sliderBox) {
      await page.mouse.click(sliderBox.x + sliderBox.width / 2, sliderBox.y + sliderBox.height / 2);
    }
  });

  test('mutes and unmutes audio', async ({ page }) => {
    const muteButton = page.locator('[data-testid="main-mute-button"]');

    await muteButton.click();
    await expect(muteButton.locator('svg[class*="lucide-volume-x"]')).toBeVisible();

    await muteButton.click();
    await expect(muteButton.locator('svg[class*="lucide-volume-2"]')).toBeVisible();
  });

  test('displays current time and duration', async ({ page }) => {
    const timeDisplay = page.locator('[data-testid="episode-audio-player"] .font-mono');
    await expect(timeDisplay).toBeVisible();

    const text = await timeDisplay.textContent();
    expect(text).toMatch(/\d+:\d+ \/ \d+:\d+/);
  });
});
```

---

#### 🟢 GREEN Phase: Implement Audio Players

Implement both `InlineAudioPlayer.tsx` and `EpisodeAudioPlayer.tsx` as specified in design doc.

---

### Phase 6: Testing & Polish (2 days)

#### Final Test Suite

**Run all tests**:
```bash
# Backend tests
pytest tests/unit/api/test_episodes.py -v --cov=app/api/v1/episodes

# Frontend tests
npx playwright test tests/e2e/episodes-list.spec.ts
npx playwright test tests/e2e/episode-detail.spec.ts
npx playwright test tests/e2e/audio-player.spec.ts

# Type checking
npm run type-check

# Linting
npm run lint
```

**Expected Results**:
- Backend: 10/10 tests passing, 80%+ coverage
- Frontend: 23/23 Playwright tests passing
- TypeScript: 0 errors
- ESLint: 0 errors

---

## Accessibility Checklist

### Keyboard Navigation
- [ ] Tab through all interactive elements
- [ ] Enter/Space activates buttons
- [ ] Arrow keys work on sliders
- [ ] Escape closes modals

### ARIA Labels
- [ ] Audio players have descriptive labels
- [ ] Buttons have aria-label when icon-only
- [ ] Modals have aria-labelledby
- [ ] Status changes announced

### Screen Reader
- [ ] Test with NVDA/JAWS
- [ ] Episode status announced
- [ ] Progress updates announced
- [ ] Modal open/close announced

### Color Contrast
- [ ] Text ≥4.5:1 contrast
- [ ] Buttons ≥4.5:1 contrast
- [ ] Status badges ≥3:1 contrast
- [ ] Focus indicators visible

---

## Performance Optimization

### Audio Streaming
- [ ] Use preload="metadata" for list
- [ ] Lazy load audio files
- [ ] Optimize audio format (MP3, AAC)

### Query Optimization
- [ ] Implement proper caching
- [ ] Stop polling when complete
- [ ] Use visibility API for inactive tabs

### Bundle Size
- [ ] Code-split episode detail page
- [ ] Lazy load modals
- [ ] Optimize images with Next.js Image

---

## Completion Checklist

### Backend (Day 1-3)
- [ ] All 10 API endpoint tests passing
- [ ] Episode list endpoint with filtering/sorting
- [ ] Episode detail endpoint with relationships
- [ ] Generate episode endpoint
- [ ] Retry generation endpoint
- [ ] 80%+ code coverage

### Frontend (Day 4-12)
- [ ] Episode list page complete
- [ ] Episode detail page complete
- [ ] Inline audio player working
- [ ] Main audio player working
- [ ] Segment timeline visualization
- [ ] Topic summary with modals
- [ ] Source articles section
- [ ] Share functionality
- [ ] All 23 Playwright tests passing

### Quality (Day 13-14)
- [ ] TypeScript compilation: 0 errors
- [ ] ESLint: 0 errors
- [ ] WCAG 2.1 AA compliant
- [ ] Responsive design tested (375px-1920px)
- [ ] Dark mode verified
- [ ] Performance optimized

---

## Common Pitfalls

### ❌ AVOID
- Writing code before tests
- Skipping TDD cycle
- Implementing features not in spec
- Using `any` types
- Ignoring accessibility
- Not cleaning up intervals/timeouts
- Hardcoding audio URLs

### ✅ DO
- Follow RED-GREEN-REFACTOR religiously
- Write descriptive test names
- Use proper TypeScript types
- Test keyboard navigation
- Clean up side effects
- Handle loading/error states
- Optimize query invalidation

---

## Next Steps

After DD-F005 completion:
1. Code review using DD-F005-Code-Review-Prompt.md
2. Generate DD-F005-CODE-REVIEW-REPORT.md
3. Address any issues found
4. Proceed to Module 6 (if applicable) or integration testing

---

**REMEMBER**: Test-first development is not negotiable. Every single feature must follow RED-GREEN-REFACTOR. No exceptions.
