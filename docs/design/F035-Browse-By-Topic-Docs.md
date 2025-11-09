# Design Document: F035 - Browse by Topic/Category

**Feature ID**: F035
**Feature Name**: Browse by Topic/Category
**Priority**: HIGH
**Effort Estimate**: Medium (2-3 days)
**Dependencies**: DD-17 (Public Podcast Discovery), Phase 1 Backend Complete
**Phase**: 2 - Frontend & User Features
**Created**: 2025-11-09
**Status**: Ready for Implementation

---

## 1. Overview

### 1.1 Purpose

Allow users to browse the public podcast library by filtering podcasts by content areas/topics (e.g., Technology, Sports, Politics, Health), making it easy to discover podcasts in specific subject areas.

### 1.2 Problem Statement

**Current State**:
- Users can view all public podcasts via `/api/v1/public/podcasts` (DD-17)
- No ability to filter by topic/category
- Large podcast library is overwhelming without categorization
- Content areas exist in database but not exposed for filtering
- Users must scroll through all podcasts to find relevant content

**User Pain Points**:
1. **Discovery friction**: "I want tech podcasts but have to browse 100+ podcasts"
2. **Time wasted**: Users manually scan titles/descriptions looking for topics
3. **Poor UX**: No visual organization by category
4. **Missed content**: Users don't discover podcasts outside visible scroll area

**Business Impact**:
- Lower engagement (users leave without finding relevant podcasts)
- Poor retention (users don't return to browse)
- Reduced podcast consumption (hard to find interesting content)

### 1.3 Goals

**Primary Goals**:
- Users can filter public podcasts by content area (Technology, Sports, etc.)
- Users can browse all content areas with podcast counts
- Users can see "All Topics" view (unfiltered)
- Fast filtering with responsive UI (<200ms perceived latency)
- Accessible category navigation (keyboard, screen readers)

**Secondary Goals**:
- Show podcast counts per category (e.g., "Technology (25)")
- Empty state messaging when category has no podcasts
- Mobile-optimized category browser
- Permalink support for category URLs (e.g., `/browse/technology`)

### 1.4 Non-Goals

- **User-created categories** (admin-only content area management)
- **Multi-category filtering** (select multiple categories at once) - future enhancement
- **Podcast recommendations** (algorithmic suggestions) - separate feature
- **Saved filters/bookmarks** (requires authentication) - separate feature
- **Category hierarchy/nesting** (flat structure for MVP)

### 1.5 Success Criteria

✅ Users can click a category and see filtered podcasts (< 500ms response)
✅ Category browser shows all active content areas with podcast counts
✅ "All Topics" button clears filter and shows all podcasts
✅ Empty state displays when category has 0 podcasts
✅ Mobile-responsive category navigation (grid/list adaptive)
✅ Keyboard navigation works for all category buttons
✅ Screen readers announce category changes
✅ 85%+ test coverage (backend + frontend)
✅ Performance: API responds in <200ms for filtered queries
✅ Accessibility: WCAG 2.1 AA compliant

---

## 2. Database Changes

### 2.1 New Tables

**No new tables required.**

Existing tables already support this feature:
- `content_areas` - Categories for browsing (Technology, Sports, etc.)
- `podcast_content_areas` - Junction table linking podcasts to categories
- `podcasts` - Podcast metadata with `is_public` flag

### 2.2 Modified Tables

**No table modifications required.**

All necessary database structure exists from Phase 1.

### 2.3 Seed Data

**No new seed data required** for F035 implementation.

**Assumption**: Content areas are already seeded via admin interface or earlier migrations. If not seeded, this is a **prerequisite** task before F035 can be tested.

**Verification Query**:
```sql
SELECT content_area_id, name, slug, is_active
FROM content_areas
WHERE is_active = true
ORDER BY display_order;
```

Expected result: At least 5-10 active content areas (Technology, Sports, Politics, Health, Business, etc.)

### 2.4 Migration Required

**No Alembic migration required** (no schema changes).

---

## 3. API Changes

### 3.1 Enhanced Endpoints

#### 3.1.1 Filter Public Podcasts by Content Area

**PATCH**: Existing endpoint `GET /api/v1/public/podcasts` (DD-17)

**New Query Parameter**:
- `content_area_id` (integer, optional): Filter podcasts by content area

**Before** (DD-17):
```http
GET /api/v1/public/podcasts?limit=20&offset=0&search=tech
```

**After** (F035):
```http
GET /api/v1/public/podcasts?limit=20&offset=0&content_area_id=5
```

**Combined Filtering**:
```http
GET /api/v1/public/podcasts?content_area_id=5&search=AI&language=en
```

**Response** (200 OK):
```json
{
  "podcasts": [
    {
      "podcast_id": 123,
      "title": "Tech News Daily",
      "description": "Daily technology news",
      "language_code": "en",
      "topic_keywords": ["technology", "AI"],
      "episode_count": 45,
      "created_at": "2025-01-15T10:00:00Z",
      "is_public": true
    }
  ],
  "total": 25
}
```

**Validation**:
- `content_area_id` must be positive integer
- Invalid ID returns 400 Bad Request (not 404) to avoid exposing which IDs exist
- Filter only applies to public podcasts (`is_public = true`)

**Performance**:
- Query must use indexes on `podcast_content_areas.content_area_id`
- Response time target: <200ms p95

### 3.2 New Endpoints

#### 3.2.1 List Public Content Areas

**GET** `/api/v1/public/content-areas`

**Purpose**: Retrieve all active content areas for category browser UI.

**Authentication**: None required (public endpoint)

**Query Parameters**:
- None (returns all active categories)

**Response** (200 OK):
```json
{
  "content_areas": [
    {
      "content_area_id": 1,
      "name": "Technology",
      "slug": "technology",
      "description": "Technology, software, AI, and gadgets",
      "icon_name": "laptop",
      "display_order": 1,
      "podcast_count": 25
    },
    {
      "content_area_id": 2,
      "name": "Sports",
      "slug": "sports",
      "description": "Sports news, analysis, and commentary",
      "icon_name": "trophy",
      "display_order": 2,
      "podcast_count": 18
    }
  ]
}
```

**Response Fields**:
| Field | Type | Description |
|-------|------|-------------|
| `content_area_id` | integer | Unique identifier |
| `name` | string | Display name (e.g., "Technology") |
| `slug` | string | URL-friendly identifier (e.g., "technology") |
| `description` | string | Brief description of category |
| `icon_name` | string | Icon identifier for UI (e.g., "laptop", "trophy") |
| `display_order` | integer | Sort order for UI display |
| `podcast_count` | integer | Number of public podcasts in this category |

**Filtering Logic**:
- Only returns `is_active = true` content areas
- Ordered by `display_order ASC, name ASC`
- `podcast_count` calculated via JOIN with `podcast_content_areas` and `podcasts` tables
- Only counts `is_public = true` podcasts

**Caching Strategy**:
- Response cached for 5 minutes (categories rarely change)
- Cache key: `public_content_areas:v1`
- Invalidate on content area creation/update (admin action)

**Performance**:
- Query optimized with JOIN to count podcasts
- Response time target: <100ms p95

#### 3.2.2 Get Content Area Details (Public)

**GET** `/api/v1/public/content-areas/{content_area_id}`

**Purpose**: Retrieve single content area with podcast count.

**Authentication**: None required (public endpoint)

**Path Parameters**:
- `content_area_id` (integer, required): Content area ID

**Response** (200 OK):
```json
{
  "content_area_id": 1,
  "name": "Technology",
  "slug": "technology",
  "description": "Technology, software, AI, and gadgets",
  "icon_name": "laptop",
  "display_order": 1,
  "podcast_count": 25
}
```

**Error Responses**:
- `404 Not Found` - Content area not found or inactive

**Use Case**:
- Fetch category details for permalink URLs (e.g., `/browse/technology`)
- Prefill category name in UI breadcrumbs

### 3.3 Modified Endpoints

**None** - Only enhancement to existing endpoint (add filter parameter).

### 3.4 Deprecated Endpoints

**None**

---

## 4. Backend Implementation

### 4.1 Service Layer

#### 4.1.1 New Service: `ContentAreaService`

**File**: `backend/app/services/content_area_service.py`

**Purpose**: Business logic for content area operations.

**Methods**:

```python
class ContentAreaService:
    """Service for content area operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_public_content_areas(self) -> List[ContentAreaWithCount]:
        """
        Get all active content areas with public podcast counts.

        Returns:
            List of content areas with podcast_count field

        Performance:
            - Single query with JOIN and COUNT aggregate
            - Filters only is_active=true and is_public=true
            - Cached for 5 minutes
        """
        pass

    async def get_public_content_area_by_id(
        self, content_area_id: int
    ) -> Optional[ContentAreaWithCount]:
        """
        Get single content area by ID with podcast count.

        Args:
            content_area_id: Content area ID

        Returns:
            Content area with podcast_count or None if not found/inactive
        """
        pass

    async def filter_public_podcasts_by_content_area(
        self,
        content_area_id: int,
        limit: int = 20,
        offset: int = 0,
        search: Optional[str] = None,
        language: Optional[str] = None
    ) -> Tuple[List[Podcast], int]:
        """
        Filter public podcasts by content area with optional search/language.

        Args:
            content_area_id: Content area ID to filter by
            limit: Max results (1-100)
            offset: Pagination offset
            search: Optional search term (title/description)
            language: Optional language code filter

        Returns:
            Tuple of (podcasts list, total count)

        Raises:
            ValueError: If content_area_id invalid or inactive
        """
        pass
```

**Query Optimization**:

```sql
-- Efficient podcast count query
SELECT
    ca.content_area_id,
    ca.name,
    ca.slug,
    ca.description,
    ca.icon_name,
    ca.display_order,
    COUNT(DISTINCT p.podcast_id) AS podcast_count
FROM content_areas ca
LEFT JOIN podcast_content_areas pca ON ca.content_area_id = pca.content_area_id
LEFT JOIN podcasts p ON pca.podcast_id = p.podcast_id AND p.is_public = true
WHERE ca.is_active = true
GROUP BY ca.content_area_id
ORDER BY ca.display_order ASC, ca.name ASC;
```

**Indexes Required** (verify exist from Phase 1):
- `idx_content_areas_active` on `content_areas(is_active, display_order)`
- `idx_podcasts_is_public` on `podcasts(is_public)`
- `idx_podcast_content_areas_content_area` on `podcast_content_areas(content_area_id)`

### 4.2 API Route Updates

#### 4.2.1 Update Public Podcasts Endpoint

**File**: `backend/app/api/v1/public.py`

**Enhancement**:
```python
@router.get("/podcasts", response_model=PublicPodcastListResponse)
async def list_public_podcasts(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    search: Optional[str] = Query(None, max_length=100),
    language: Optional[str] = Query(None, max_length=10),
    content_area_id: Optional[int] = Query(None, ge=1),  # NEW PARAMETER
    db: AsyncSession = Depends(get_db)
):
    """
    List public podcasts with optional filtering.

    NEW: Filter by content area/category.

    Query Parameters:
        content_area_id: Filter by content area (e.g., Technology, Sports)

    Example:
        GET /api/v1/public/podcasts?content_area_id=5&limit=20
    """
    # Existing search/language logic...

    # NEW: Apply content area filter
    if content_area_id is not None:
        content_area_service = ContentAreaService(db)
        try:
            podcasts, total = await content_area_service.filter_public_podcasts_by_content_area(
                content_area_id=content_area_id,
                limit=limit,
                offset=offset,
                search=search,
                language=language
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

        return PublicPodcastListResponse(podcasts=podcasts, total=total)

    # Existing unfiltered logic...
```

#### 4.2.2 New Public Content Areas Router

**File**: `backend/app/api/v1/public_content_areas.py` (NEW)

```python
"""
Public content areas API endpoints.

Provides public access to content area listing for category browsing.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.core.database import get_db
from app.services.content_area_service import ContentAreaService
from app.schemas.content_area import (
    PublicContentAreaListResponse,
    ContentAreaWithCountResponse
)

router = APIRouter(
    prefix="/public/content-areas",
    tags=["public", "content-areas"],
    responses={404: {"description": "Not found"}},
)


@router.get("", response_model=PublicContentAreaListResponse)
async def list_public_content_areas(
    db: AsyncSession = Depends(get_db)
):
    """
    Get all active content areas with public podcast counts.

    Returns categories ordered by display_order for UI rendering.
    Response includes podcast_count for each category.

    Public endpoint - no authentication required.
    Cached for 5 minutes to reduce database load.
    """
    service = ContentAreaService(db)
    content_areas = await service.get_public_content_areas()

    return PublicContentAreaListResponse(content_areas=content_areas)


@router.get("/{content_area_id}", response_model=ContentAreaWithCountResponse)
async def get_public_content_area(
    content_area_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Get single content area by ID with podcast count.

    Args:
        content_area_id: Content area ID

    Returns:
        Content area details with podcast_count

    Raises:
        404: Content area not found or inactive
    """
    service = ContentAreaService(db)
    content_area = await service.get_public_content_area_by_id(content_area_id)

    if not content_area:
        raise HTTPException(status_code=404, detail="Content area not found")

    return content_area
```

**Router Registration**:
Update `backend/app/main.py` to include new router:
```python
from app.api.v1 import public_content_areas

app.include_router(
    public_content_areas.router,
    prefix="/api/v1"
)
```

### 4.3 Schema Updates

**File**: `backend/app/schemas/content_area.py`

**New Schemas**:

```python
from pydantic import BaseModel, Field
from typing import List

class ContentAreaWithCountResponse(BaseModel):
    """Content area with public podcast count."""

    content_area_id: int = Field(..., description="Unique identifier")
    name: str = Field(..., max_length=100, description="Display name")
    slug: str = Field(..., max_length=100, description="URL-friendly slug")
    description: str | None = Field(None, description="Category description")
    icon_name: str | None = Field(None, max_length=50, description="Icon identifier")
    display_order: int = Field(..., description="Sort order")
    podcast_count: int = Field(..., ge=0, description="Number of public podcasts")

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "content_area_id": 1,
                "name": "Technology",
                "slug": "technology",
                "description": "Tech news and analysis",
                "icon_name": "laptop",
                "display_order": 1,
                "podcast_count": 25
            }
        }
    }

class PublicContentAreaListResponse(BaseModel):
    """Response for listing public content areas."""

    content_areas: List[ContentAreaWithCountResponse] = Field(
        ...,
        description="List of active content areas with podcast counts"
    )
```

---

## 5. Frontend Implementation

### 5.1 New Components

#### 5.1.1 ContentAreaBrowser Component

**File**: `frontend/components/browse/ContentAreaBrowser.tsx`

**Purpose**: Grid/list view of content area categories with podcast counts.

**Props**:
```typescript
interface ContentAreaBrowserProps {
  onSelectCategory: (categoryId: number | null) => void;
  selectedCategoryId: number | null;
  variant?: 'grid' | 'list';
}
```

**Features**:
- Display all content areas in grid (3 cols desktop, 2 cols tablet, 1 col mobile)
- Show icon, name, description (truncated), podcast count badge
- Highlight selected category
- "All Topics" button to clear filter
- Loading skeleton during data fetch
- Empty state if no categories exist
- Keyboard navigation (arrow keys, Enter to select)
- Screen reader announcements on category change

**Component Structure**:
```tsx
export function ContentAreaBrowser({
  onSelectCategory,
  selectedCategoryId,
  variant = 'grid'
}: ContentAreaBrowserProps) {
  const { data, isLoading, error } = useContentAreas();

  if (isLoading) return <ContentAreaSkeleton />;
  if (error) return <ErrorState error={error} />;
  if (!data?.content_areas.length) return <EmptyState />;

  return (
    <div className={cn("content-area-browser", variant)}>
      <button
        className={cn("category-btn", !selectedCategoryId && "active")}
        onClick={() => onSelectCategory(null)}
        aria-pressed={!selectedCategoryId}
      >
        <span>All Topics</span>
        <Badge>{totalPodcasts}</Badge>
      </button>

      {data.content_areas.map((area) => (
        <button
          key={area.content_area_id}
          className={cn(
            "category-btn",
            selectedCategoryId === area.content_area_id && "active"
          )}
          onClick={() => onSelectCategory(area.content_area_id)}
          aria-pressed={selectedCategoryId === area.content_area_id}
          aria-label={`${area.name} category, ${area.podcast_count} podcasts`}
        >
          <Icon name={area.icon_name} />
          <span>{area.name}</span>
          <Badge>{area.podcast_count}</Badge>
        </button>
      ))}
    </div>
  );
}
```

**Styling**:
- Tailwind CSS classes with responsive breakpoints
- Dark mode support
- Hover/focus states for accessibility
- Active state highlighting

#### 5.1.2 FilteredPodcastList Component

**File**: `frontend/components/browse/FilteredPodcastList.tsx`

**Purpose**: Display podcasts filtered by selected category.

**Props**:
```typescript
interface FilteredPodcastListProps {
  contentAreaId: number | null;
  searchTerm?: string;
  language?: string;
}
```

**Features**:
- Fetch podcasts with content area filter
- Infinite scroll or pagination
- Empty state when category has 0 podcasts
- Loading states
- Error handling with retry button

**Component Structure**:
```tsx
export function FilteredPodcastList({
  contentAreaId,
  searchTerm,
  language
}: FilteredPodcastListProps) {
  const { data, isLoading, error, fetchNextPage, hasNextPage } =
    usePublicPodcasts({
      contentAreaId,
      search: searchTerm,
      language,
      limit: 20
    });

  if (isLoading) return <PodcastListSkeleton count={6} />;
  if (error) return <ErrorState error={error} onRetry={() => refetch()} />;

  const podcasts = data?.pages.flatMap(page => page.podcasts) ?? [];

  if (podcasts.length === 0) {
    return <EmptyPodcastState categoryId={contentAreaId} />;
  }

  return (
    <div className="podcast-list">
      {podcasts.map((podcast) => (
        <PodcastCard key={podcast.podcast_id} podcast={podcast} />
      ))}

      {hasNextPage && (
        <button onClick={() => fetchNextPage()}>
          Load More
        </button>
      )}
    </div>
  );
}
```

### 5.2 Page Updates

#### 5.2.1 Browse Page Enhancement

**File**: `frontend/app/(public)/browse/page.tsx`

**Enhancement**: Integrate category browser + filtered podcast list.

**URL Structure**:
- `/browse` - All topics
- `/browse?category=5` - Filtered by category ID
- `/browse?category=technology` - Filtered by slug (future)

**Page Structure**:
```tsx
'use client';

import { useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { ContentAreaBrowser } from '@/components/browse/ContentAreaBrowser';
import { FilteredPodcastList } from '@/components/browse/FilteredPodcastList';

export default function BrowsePage() {
  const searchParams = useSearchParams();
  const initialCategoryId = searchParams.get('category')
    ? parseInt(searchParams.get('category')!)
    : null;

  const [selectedCategoryId, setSelectedCategoryId] = useState<number | null>(
    initialCategoryId
  );

  const handleCategorySelect = (categoryId: number | null) => {
    setSelectedCategoryId(categoryId);

    // Update URL without page reload
    const url = new URL(window.location.href);
    if (categoryId) {
      url.searchParams.set('category', categoryId.toString());
    } else {
      url.searchParams.delete('category');
    }
    window.history.pushState({}, '', url);
  };

  return (
    <div className="browse-page">
      <header>
        <h1>Browse Podcasts</h1>
        <p>Discover podcasts by topic</p>
      </header>

      <div className="browse-layout">
        <aside className="category-sidebar">
          <ContentAreaBrowser
            selectedCategoryId={selectedCategoryId}
            onSelectCategory={handleCategorySelect}
            variant="list"
          />
        </aside>

        <main className="podcast-content">
          <FilteredPodcastList
            contentAreaId={selectedCategoryId}
          />
        </main>
      </div>
    </div>
  );
}
```

**Responsive Design**:
- Desktop: Sidebar + content (70/30 split)
- Tablet: Stacked layout, category filter collapses
- Mobile: Category dropdown/modal, full-width podcast list

### 5.3 API Integration Hooks

#### 5.3.1 useContentAreas Hook

**File**: `frontend/hooks/useContentAreas.ts`

```typescript
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';

interface ContentArea {
  content_area_id: number;
  name: string;
  slug: string;
  description: string | null;
  icon_name: string | null;
  display_order: number;
  podcast_count: number;
}

interface ContentAreasResponse {
  content_areas: ContentArea[];
}

export function useContentAreas() {
  return useQuery<ContentAreasResponse>({
    queryKey: ['public-content-areas'],
    queryFn: async () => {
      const response = await apiClient.get('/api/v1/public/content-areas');
      return response.data;
    },
    staleTime: 5 * 60 * 1000, // 5 minutes (matches backend cache)
    cacheTime: 10 * 60 * 1000, // 10 minutes
  });
}
```

#### 5.3.2 usePublicPodcasts Hook Enhancement

**File**: `frontend/hooks/usePublicPodcasts.ts`

**Update**: Add `contentAreaId` filter parameter.

```typescript
interface UsePublicPodcastsOptions {
  contentAreaId?: number | null;
  search?: string;
  language?: string;
  limit?: number;
}

export function usePublicPodcasts({
  contentAreaId,
  search,
  language,
  limit = 20
}: UsePublicPodcastsOptions = {}) {
  return useInfiniteQuery({
    queryKey: ['public-podcasts', { contentAreaId, search, language, limit }],
    queryFn: async ({ pageParam = 0 }) => {
      const params = new URLSearchParams({
        limit: limit.toString(),
        offset: pageParam.toString(),
      });

      if (contentAreaId) params.set('content_area_id', contentAreaId.toString());
      if (search) params.set('search', search);
      if (language) params.set('language', language);

      const response = await apiClient.get(
        `/api/v1/public/podcasts?${params.toString()}`
      );
      return response.data;
    },
    getNextPageParam: (lastPage, pages) => {
      const currentOffset = (pages.length - 1) * limit;
      const hasMore = lastPage.total > currentOffset + limit;
      return hasMore ? currentOffset + limit : undefined;
    },
  });
}
```

---

## 6. Testing Requirements

### 6.1 Backend Tests

#### 6.1.1 Unit Tests - ContentAreaService

**File**: `backend/tests/unit/services/test_content_area_service.py`

**Test Coverage** (85%+ required):

```python
import pytest
from app.services.content_area_service import ContentAreaService

class TestGetPublicContentAreas:
    """Test get_public_content_areas method."""

    @pytest.mark.asyncio
    async def test_returns_active_content_areas_with_counts(self, test_db, seed_content_areas):
        """Should return only active content areas with correct podcast counts."""
        service = ContentAreaService(test_db)
        result = await service.get_public_content_areas()

        assert len(result) == 3  # 3 active content areas seeded
        assert all(ca.is_active for ca in result)
        assert result[0].podcast_count == 5  # Technology has 5 podcasts
        assert result[1].podcast_count == 3  # Sports has 3 podcasts

    @pytest.mark.asyncio
    async def test_excludes_inactive_content_areas(self, test_db, seed_content_areas):
        """Should not return inactive content areas."""
        service = ContentAreaService(test_db)
        result = await service.get_public_content_areas()

        # Inactive content area (Politics) should not appear
        assert not any(ca.name == "Politics" for ca in result)

    @pytest.mark.asyncio
    async def test_only_counts_public_podcasts(self, test_db, seed_content_areas):
        """Should only count is_public=true podcasts."""
        # Seed: Technology has 5 public + 2 private podcasts
        service = ContentAreaService(test_db)
        result = await service.get_public_content_areas()

        tech_area = next(ca for ca in result if ca.name == "Technology")
        assert tech_area.podcast_count == 5  # Only public podcasts

    @pytest.mark.asyncio
    async def test_ordered_by_display_order(self, test_db, seed_content_areas):
        """Should return content areas ordered by display_order."""
        service = ContentAreaService(test_db)
        result = await service.get_public_content_areas()

        # Verify ascending order by display_order
        assert result[0].display_order <= result[1].display_order
        assert result[1].display_order <= result[2].display_order


class TestFilterPublicPodcastsByContentArea:
    """Test filter_public_podcasts_by_content_area method."""

    @pytest.mark.asyncio
    async def test_filters_podcasts_by_content_area(self, test_db, seed_podcasts):
        """Should return only podcasts in specified content area."""
        service = ContentAreaService(test_db)
        podcasts, total = await service.filter_public_podcasts_by_content_area(
            content_area_id=1,  # Technology
            limit=20,
            offset=0
        )

        assert total == 5
        assert len(podcasts) == 5
        assert all("Tech" in p.title or "AI" in p.title for p in podcasts)

    @pytest.mark.asyncio
    async def test_combines_content_area_and_search_filters(self, test_db, seed_podcasts):
        """Should apply both content area and search filters."""
        service = ContentAreaService(test_db)
        podcasts, total = await service.filter_public_podcasts_by_content_area(
            content_area_id=1,
            limit=20,
            offset=0,
            search="AI"
        )

        # Only Technology podcasts with "AI" in title/description
        assert total == 2
        assert all("AI" in p.title for p in podcasts)

    @pytest.mark.asyncio
    async def test_raises_value_error_for_invalid_content_area(self, test_db):
        """Should raise ValueError if content_area_id is invalid."""
        service = ContentAreaService(test_db)

        with pytest.raises(ValueError, match="Invalid content area"):
            await service.filter_public_podcasts_by_content_area(
                content_area_id=9999,  # Non-existent
                limit=20,
                offset=0
            )

    @pytest.mark.asyncio
    async def test_raises_value_error_for_inactive_content_area(self, test_db, seed_content_areas):
        """Should raise ValueError if content area is inactive."""
        service = ContentAreaService(test_db)

        with pytest.raises(ValueError, match="Inactive content area"):
            await service.filter_public_podcasts_by_content_area(
                content_area_id=4,  # Politics (inactive)
                limit=20,
                offset=0
            )

    @pytest.mark.asyncio
    async def test_pagination_works_correctly(self, test_db, seed_podcasts):
        """Should paginate results correctly."""
        service = ContentAreaService(test_db)

        # First page
        page1, total = await service.filter_public_podcasts_by_content_area(
            content_area_id=1,
            limit=2,
            offset=0
        )

        # Second page
        page2, _ = await service.filter_public_podcasts_by_content_area(
            content_area_id=1,
            limit=2,
            offset=2
        )

        assert len(page1) == 2
        assert len(page2) == 2
        assert total == 5
        assert page1[0].podcast_id != page2[0].podcast_id  # Different results
```

**Total Tests**: ~20 unit tests (85%+ service coverage)

#### 6.1.2 Integration Tests - API Endpoints

**File**: `backend/tests/integration/api/test_public_content_areas.py`

```python
import pytest
from httpx import AsyncClient

class TestListPublicContentAreas:
    """Test GET /api/v1/public/content-areas."""

    @pytest.mark.asyncio
    async def test_returns_active_content_areas(self, client: AsyncClient, seed_content_areas):
        """Should return all active content areas with podcast counts."""
        response = await client.get("/api/v1/public/content-areas")

        assert response.status_code == 200
        data = response.json()

        assert "content_areas" in data
        assert len(data["content_areas"]) == 3  # 3 active

        tech = data["content_areas"][0]
        assert tech["name"] == "Technology"
        assert tech["podcast_count"] == 5
        assert "icon_name" in tech

    @pytest.mark.asyncio
    async def test_ordered_by_display_order(self, client: AsyncClient, seed_content_areas):
        """Should return content areas in display_order."""
        response = await client.get("/api/v1/public/content-areas")
        data = response.json()

        # Verify ascending order
        orders = [ca["display_order"] for ca in data["content_areas"]]
        assert orders == sorted(orders)


class TestFilterPublicPodcastsByContentArea:
    """Test GET /api/v1/public/podcasts with content_area_id filter."""

    @pytest.mark.asyncio
    async def test_filters_by_content_area_id(self, client: AsyncClient, seed_podcasts):
        """Should return only podcasts in specified category."""
        response = await client.get(
            "/api/v1/public/podcasts?content_area_id=1&limit=20"
        )

        assert response.status_code == 200
        data = response.json()

        assert data["total"] == 5  # 5 Technology podcasts
        assert len(data["podcasts"]) == 5

    @pytest.mark.asyncio
    async def test_returns_400_for_invalid_content_area_id(self, client: AsyncClient):
        """Should return 400 if content_area_id is invalid."""
        response = await client.get(
            "/api/v1/public/podcasts?content_area_id=9999"
        )

        assert response.status_code == 400
        assert "Invalid content area" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_combines_filters(self, client: AsyncClient, seed_podcasts):
        """Should combine content_area_id with search and language filters."""
        response = await client.get(
            "/api/v1/public/podcasts?content_area_id=1&search=AI&language=en"
        )

        assert response.status_code == 200
        data = response.json()

        # Only English Technology podcasts with "AI"
        assert data["total"] == 2
```

**Total Tests**: ~15 integration tests

### 6.2 Frontend Tests

#### 6.2.1 Component Tests - ContentAreaBrowser

**File**: `frontend/__tests__/components/ContentAreaBrowser.test.tsx`

```typescript
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ContentAreaBrowser } from '@/components/browse/ContentAreaBrowser';

describe('ContentAreaBrowser', () => {
  const mockOnSelectCategory = jest.fn();

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders all content areas with podcast counts', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <ContentAreaBrowser
          onSelectCategory={mockOnSelectCategory}
          selectedCategoryId={null}
        />
      </QueryClientProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('Technology')).toBeInTheDocument();
      expect(screen.getByText('25')).toBeInTheDocument(); // Podcast count
      expect(screen.getByText('Sports')).toBeInTheDocument();
    });
  });

  it('highlights selected category', () => {
    render(
      <QueryClientProvider client={queryClient}>
        <ContentAreaBrowser
          onSelectCategory={mockOnSelectCategory}
          selectedCategoryId={1}
        />
      </QueryClientProvider>
    );

    const techButton = screen.getByRole('button', { name: /Technology/ });
    expect(techButton).toHaveAttribute('aria-pressed', 'true');
    expect(techButton).toHaveClass('active');
  });

  it('calls onSelectCategory when category clicked', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <ContentAreaBrowser
          onSelectCategory={mockOnSelectCategory}
          selectedCategoryId={null}
        />
      </QueryClientProvider>
    );

    const techButton = await screen.findByRole('button', { name: /Technology/ });
    fireEvent.click(techButton);

    expect(mockOnSelectCategory).toHaveBeenCalledWith(1);
  });

  it('clears filter when "All Topics" clicked', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <ContentAreaBrowser
          onSelectCategory={mockOnSelectCategory}
          selectedCategoryId={1}
        />
      </QueryClientProvider>
    );

    const allButton = screen.getByRole('button', { name: /All Topics/ });
    fireEvent.click(allButton);

    expect(mockOnSelectCategory).toHaveBeenCalledWith(null);
  });

  it('supports keyboard navigation', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <ContentAreaBrowser
          onSelectCategory={mockOnSelectCategory}
          selectedCategoryId={null}
        />
      </QueryClientProvider>
    );

    const techButton = await screen.findByRole('button', { name: /Technology/ });
    techButton.focus();

    fireEvent.keyDown(techButton, { key: 'Enter' });
    expect(mockOnSelectCategory).toHaveBeenCalledWith(1);
  });
});
```

**Total Tests**: ~15 component tests

#### 6.2.2 E2E Tests - Browse Flow

**File**: `frontend/e2e/browse-by-category.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('Browse by Category', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/browse');
  });

  test('displays all content areas', async ({ page }) => {
    await expect(page.getByText('Technology')).toBeVisible();
    await expect(page.getByText('Sports')).toBeVisible();
    await expect(page.getByText('Politics')).toBeVisible();
  });

  test('filters podcasts when category selected', async ({ page }) => {
    // Click Technology category
    await page.getByRole('button', { name: /Technology/ }).click();

    // URL should update
    await expect(page).toHaveURL(/category=1/);

    // Podcast list should filter
    const podcasts = page.locator('.podcast-card');
    await expect(podcasts.first()).toContainText(/Tech|AI/);
  });

  test('clears filter when "All Topics" clicked', async ({ page }) => {
    // Select category first
    await page.getByRole('button', { name: /Technology/ }).click();
    await expect(page).toHaveURL(/category=1/);

    // Click "All Topics"
    await page.getByRole('button', { name: /All Topics/ }).click();

    // URL should clear filter
    await expect(page).toHaveURL('/browse');

    // Should show all podcasts
    const podcasts = page.locator('.podcast-card');
    await expect(podcasts).toHaveCount(25); // Total public podcasts
  });

  test('shows empty state when category has no podcasts', async ({ page }) => {
    // Select empty category
    await page.getByRole('button', { name: /Health/ }).click();

    // Empty state should appear
    await expect(page.getByText(/No podcasts in this category/)).toBeVisible();
  });

  test('maintains filter with back/forward navigation', async ({ page }) => {
    await page.getByRole('button', { name: /Technology/ }).click();
    await page.waitForURL(/category=1/);

    await page.goBack();
    await expect(page).toHaveURL('/browse');

    await page.goForward();
    await expect(page).toHaveURL(/category=1/);
  });
});
```

**Total Tests**: ~10 E2E tests

### 6.3 Performance Tests

**File**: `backend/tests/performance/test_content_area_filtering.py`

```python
import pytest
import time
from app.services.content_area_service import ContentAreaService

@pytest.mark.performance
class TestContentAreaPerformance:
    """Performance tests for content area filtering."""

    @pytest.mark.asyncio
    async def test_list_content_areas_response_time(self, test_db, seed_large_dataset):
        """Should respond in <100ms for listing content areas."""
        service = ContentAreaService(test_db)

        start = time.perf_counter()
        result = await service.get_public_content_areas()
        elapsed = (time.perf_counter() - start) * 1000  # Convert to ms

        assert elapsed < 100, f"Response time {elapsed}ms exceeds 100ms target"
        assert len(result) > 0

    @pytest.mark.asyncio
    async def test_filter_podcasts_response_time(self, test_db, seed_large_dataset):
        """Should respond in <200ms for filtering podcasts."""
        # Large dataset: 1000 podcasts, 10 content areas
        service = ContentAreaService(test_db)

        start = time.perf_counter()
        podcasts, total = await service.filter_public_podcasts_by_content_area(
            content_area_id=1,
            limit=20,
            offset=0
        )
        elapsed = (time.perf_counter() - start) * 1000

        assert elapsed < 200, f"Response time {elapsed}ms exceeds 200ms target"
        assert len(podcasts) > 0
```

### 6.4 Accessibility Tests

**File**: `frontend/e2e/accessibility.spec.ts`

```typescript
import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test.describe('Accessibility - Browse by Category', () => {
  test('category browser is accessible', async ({ page }) => {
    await page.goto('/browse');

    const results = await new AxeBuilder({ page })
      .include('.content-area-browser')
      .analyze();

    expect(results.violations).toEqual([]);
  });

  test('category buttons have proper ARIA attributes', async ({ page }) => {
    await page.goto('/browse');

    const techButton = page.getByRole('button', { name: /Technology/ });
    await expect(techButton).toHaveAttribute('aria-pressed');
    await expect(techButton).toHaveAttribute('aria-label');
  });

  test('category change is announced to screen readers', async ({ page }) => {
    await page.goto('/browse');

    // Click category
    await page.getByRole('button', { name: /Technology/ }).click();

    // Verify live region announces change
    const liveRegion = page.getByRole('status');
    await expect(liveRegion).toContainText(/Showing Technology podcasts/);
  });
});
```

---

## 7. Security Considerations

### 7.1 OWASP Top 10 Mitigations

#### 7.1.1 SQL Injection Prevention

**Risk**: Content area ID filter in SQL queries could be vulnerable.

**Mitigation**:
- ✅ Use SQLAlchemy ORM with parameterized queries (no raw SQL)
- ✅ Validate `content_area_id` is integer via Pydantic/FastAPI
- ✅ Never concatenate user input into SQL strings

**Example Safe Query**:
```python
stmt = (
    select(Podcast)
    .join(PodcastContentArea)
    .where(PodcastContentArea.content_area_id == content_area_id)  # Parameterized
    .where(Podcast.is_public == true)
)
```

#### 7.1.2 Information Disclosure Prevention

**Risk**: Error messages could reveal database structure or IDs.

**Mitigation**:
- ✅ Return 400 Bad Request (not 404) for invalid content area IDs
- ✅ Generic error messages: "Invalid content area" (not "Content area 9999 not found")
- ✅ No database error details in production responses
- ✅ Logging includes details, but user sees sanitized errors

**Example Error Handling**:
```python
try:
    podcasts, total = await service.filter_public_podcasts_by_content_area(
        content_area_id=content_area_id
    )
except ValueError as e:
    # Log full error for debugging
    logger.warning(f"Invalid content area filter: {content_area_id}", exc_info=True)
    # Return generic error to user
    raise HTTPException(status_code=400, detail="Invalid content area")
```

#### 7.1.3 Denial of Service (DoS) Prevention

**Risk**: Expensive queries with large pagination offsets.

**Mitigation**:
- ✅ Limit query parameter: max 100 results per page
- ✅ Offset parameter: max 10,000 to prevent deep pagination DoS
- ✅ Query timeout: 5 seconds max
- ✅ Database indexes on filter columns
- ✅ Rate limiting on public endpoints (F022 - separate feature)

**Example Validation**:
```python
@router.get("/public/podcasts")
async def list_public_podcasts(
    limit: int = Query(20, ge=1, le=100),  # Max 100
    offset: int = Query(0, ge=0, le=10000),  # Max offset 10,000
    content_area_id: Optional[int] = Query(None, ge=1)
):
    # Query with timeout
    stmt = stmt.execution_options(timeout=5)
```

### 7.2 Input Validation

**All Query Parameters**:
- `content_area_id`: Integer, ≥ 1
- `limit`: Integer, 1-100
- `offset`: Integer, 0-10,000
- `search`: String, max 100 chars, sanitized
- `language`: String, max 10 chars, ISO 639-1 validation

**Pydantic Validation**:
```python
from pydantic import BaseModel, Field, validator

class PublicPodcastFilters(BaseModel):
    limit: int = Field(20, ge=1, le=100)
    offset: int = Field(0, ge=0, le=10000)
    content_area_id: Optional[int] = Field(None, ge=1)
    search: Optional[str] = Field(None, max_length=100)
    language: Optional[str] = Field(None, max_length=10)

    @validator('search')
    def sanitize_search(cls, v):
        if v:
            # Remove special SQL characters
            return v.replace('%', '').replace('_', '')
        return v
```

### 7.3 Rate Limiting

**Recommendation**: Apply rate limits to public endpoints (F022).

**Suggested Limits**:
- `/api/v1/public/content-areas`: 100 requests/minute per IP
- `/api/v1/public/podcasts`: 60 requests/minute per IP

**Note**: Rate limiting implementation is tracked in F022 (separate feature).

---

## 8. Performance Optimization

### 8.1 Database Query Optimization

**Indexes Required** (verify exist):

```sql
-- Content areas
CREATE INDEX IF NOT EXISTS idx_content_areas_active
ON content_areas(is_active, display_order);

-- Podcast content areas
CREATE INDEX IF NOT EXISTS idx_podcast_content_areas_content_area
ON podcast_content_areas(content_area_id);

CREATE INDEX IF NOT EXISTS idx_podcast_content_areas_podcast
ON podcast_content_areas(podcast_id);

-- Podcasts
CREATE INDEX IF NOT EXISTS idx_podcasts_is_public
ON podcasts(is_public);
```

**Query Plan Analysis**:
```sql
EXPLAIN ANALYZE
SELECT p.*
FROM podcasts p
JOIN podcast_content_areas pca ON p.podcast_id = pca.podcast_id
WHERE pca.content_area_id = 1
  AND p.is_public = true
LIMIT 20 OFFSET 0;
```

Expected: Index scans, no sequential scans.

### 8.2 Caching Strategy

**Content Areas List** (5-minute cache):
```python
from functools import lru_cache
from datetime import datetime, timedelta

@lru_cache(maxsize=1)
def get_cached_content_areas_timestamp():
    """Cache timestamp for content areas."""
    return datetime.utcnow()

async def get_public_content_areas(self) -> List[ContentAreaWithCount]:
    """Get content areas with 5-minute cache."""
    cache_key = "public_content_areas:v1"

    # Check cache
    cached = await redis.get(cache_key)
    if cached:
        return json.loads(cached)

    # Fetch from database
    content_areas = await self._fetch_content_areas_from_db()

    # Cache for 5 minutes
    await redis.setex(cache_key, 300, json.dumps(content_areas))

    return content_areas
```

**Cache Invalidation**:
- Invalidate on content area creation/update (admin action)
- Invalidate on podcast publication (is_public change)

### 8.3 Frontend Performance

**Code Splitting**:
```tsx
// Lazy load browse components
const ContentAreaBrowser = lazy(() =>
  import('@/components/browse/ContentAreaBrowser')
);

// Lazy load when user navigates to /browse
```

**Image Optimization**:
```tsx
// Use Next.js Image component for icons
<Image
  src={`/icons/${area.icon_name}.svg`}
  width={32}
  height={32}
  alt=""
  loading="lazy"
/>
```

**Query Prefetching**:
```tsx
// Prefetch content areas on page load
useEffect(() => {
  queryClient.prefetchQuery({
    queryKey: ['public-content-areas'],
    queryFn: fetchContentAreas,
  });
}, []);
```

---

## 9. Observability & Monitoring

### 9.1 Structured Logging

**Backend Logging** (structlog):

```python
import structlog

logger = structlog.get_logger(__name__)

async def filter_public_podcasts_by_content_area(
    self, content_area_id: int, ...
):
    logger.info(
        "filtering_podcasts_by_content_area",
        content_area_id=content_area_id,
        limit=limit,
        offset=offset,
        search=search,
        language=language
    )

    try:
        podcasts, total = await self._execute_filter_query(...)

        logger.info(
            "podcasts_filtered",
            content_area_id=content_area_id,
            result_count=len(podcasts),
            total_matches=total,
            duration_ms=duration_ms
        )

        return podcasts, total

    except Exception as e:
        logger.error(
            "filter_podcasts_failed",
            content_area_id=content_area_id,
            error=str(e),
            exc_info=True
        )
        raise
```

**Log Fields**:
- `content_area_id`: Filter parameter
- `result_count`: Number of results returned
- `total_matches`: Total matching podcasts
- `duration_ms`: Query execution time
- `error`: Error message if failed

### 9.2 Metrics (Prometheus)

**Custom Metrics**:

```python
from prometheus_client import Counter, Histogram

# Counter: Content area filter requests
content_area_filter_requests = Counter(
    'content_area_filter_requests_total',
    'Total content area filter requests',
    ['content_area_id', 'status']
)

# Histogram: Query execution time
content_area_filter_duration = Histogram(
    'content_area_filter_duration_seconds',
    'Content area filter query duration',
    ['content_area_id']
)

# Usage
with content_area_filter_duration.labels(content_area_id=content_area_id).time():
    podcasts, total = await self._execute_filter_query(...)

content_area_filter_requests.labels(
    content_area_id=content_area_id,
    status='success'
).inc()
```

**Grafana Dashboard Panels**:
- Content area filter requests/min (by category)
- Average query duration (by category)
- Error rate (4xx, 5xx)
- Most popular categories (by request count)

### 9.3 Error Tracking

**Sentry Integration**:
```python
import sentry_sdk

try:
    podcasts, total = await service.filter_public_podcasts_by_content_area(...)
except ValueError as e:
    # User error - don't send to Sentry
    logger.warning("Invalid content area filter", content_area_id=content_area_id)
    raise HTTPException(status_code=400, detail="Invalid content area")
except Exception as e:
    # System error - send to Sentry
    sentry_sdk.capture_exception(e)
    logger.error("Unexpected filter error", exc_info=True)
    raise HTTPException(status_code=500, detail="Internal server error")
```

---

## 10. Rollout Plan

### 10.1 Implementation Phases

**Phase 1: Backend Implementation** (Day 1)
- ✅ Implement `ContentAreaService`
- ✅ Add `content_area_id` filter to `/api/v1/public/podcasts`
- ✅ Create `/api/v1/public/content-areas` endpoint
- ✅ Write backend unit + integration tests (85%+ coverage)
- ✅ Verify query performance (<200ms)

**Phase 2: Frontend Implementation** (Day 2)
- ✅ Create `ContentAreaBrowser` component
- ✅ Create `FilteredPodcastList` component
- ✅ Update `/browse` page with category filtering
- ✅ Implement API hooks (`useContentAreas`, `usePublicPodcasts`)
- ✅ Write component tests
- ✅ Write E2E tests

**Phase 3: Integration & Testing** (Day 3)
- ✅ Connect frontend to backend API
- ✅ End-to-end testing on staging
- ✅ Performance testing with large datasets
- ✅ Accessibility audit (WCAG 2.1 AA)
- ✅ Mobile responsiveness testing
- ✅ Browser compatibility testing

### 10.2 Deployment Strategy

**Staging Deployment**:
1. Deploy backend changes to staging
2. Run automated test suite
3. Deploy frontend changes to staging
4. Manual QA testing
5. Performance benchmarking

**Production Deployment**:
1. Deploy backend first (backward compatible)
2. Verify `/api/v1/public/content-areas` endpoint works
3. Deploy frontend with feature flag (gradual rollout)
4. Monitor error rates, performance metrics
5. Enable for 100% of users after 24 hours

**Rollback Plan**:
- Backend: No schema changes, safe to revert code
- Frontend: Revert feature flag or code deployment
- Database: No rollback needed (no migrations)

### 10.3 Monitoring During Rollout

**Key Metrics to Watch**:
- 📊 API error rate (should stay <0.1%)
- 📊 P95 response time (<200ms for filtering)
- 📊 Content area filter usage (track which categories used most)
- 📊 Empty category views (categories with 0 podcasts)

**Alerts**:
- ⚠️ Error rate >1% for 5 minutes
- ⚠️ P95 response time >500ms for 5 minutes
- ⚠️ API endpoint unavailable

---

## 11. Acceptance Criteria

### 11.1 Functional Requirements

✅ **FR-1**: Users can view all active content areas on `/browse` page
✅ **FR-2**: Clicking a category filters podcasts to that category only
✅ **FR-3**: "All Topics" button clears filter and shows all podcasts
✅ **FR-4**: Podcast counts display next to each category name
✅ **FR-5**: Empty state appears when category has 0 podcasts
✅ **FR-6**: URL updates with `?category=ID` parameter when filtering
✅ **FR-7**: Back/forward browser buttons preserve filter state
✅ **FR-8**: Search and language filters work combined with category filter

### 11.2 Non-Functional Requirements

✅ **NFR-1**: API response time <200ms p95 for filtered queries
✅ **NFR-2**: 85%+ test coverage (backend + frontend combined)
✅ **NFR-3**: WCAG 2.1 AA accessibility compliance
✅ **NFR-4**: Mobile responsive (works on 320px - 1920px widths)
✅ **NFR-5**: Keyboard navigation works for all category buttons
✅ **NFR-6**: Screen reader announces category selection
✅ **NFR-7**: No SQL injection vulnerabilities (validated with tests)
✅ **NFR-8**: Structured logging for all filter operations

### 11.3 Definition of Done

- [ ] Backend service implemented with 85%+ test coverage
- [ ] API endpoints created and documented in OpenAPI spec
- [ ] Frontend components implemented with visual design approval
- [ ] E2E tests pass for all user flows
- [ ] Accessibility audit passes (0 violations)
- [ ] Performance benchmarks meet targets (<200ms)
- [ ] Code review approved by 1+ team member
- [ ] API documentation updated (Swagger UI)
- [ ] Deployed to staging and tested end-to-end
- [ ] Monitoring dashboards created (Grafana)
- [ ] Feature flag created for gradual rollout

---

## 12. Future Enhancements

**Not in Scope for F035** (track in separate features):

1. **Multi-category filtering** (F036)
   - Select multiple categories (e.g., "Technology + Sports")
   - Combine with AND/OR logic

2. **Category hierarchy** (F037)
   - Nested categories (e.g., Technology > AI > Machine Learning)
   - Breadcrumb navigation

3. **Personalized category recommendations** (F038)
   - Recommend categories based on user listening history
   - "Popular in Technology" badges

4. **Saved filters** (F039)
   - Save favorite category combinations
   - Quick access to saved filters

5. **Category slug URLs** (F040)
   - `/browse/technology` instead of `/browse?category=1`
   - SEO-friendly permalinks

---

## 13. Appendix

### 13.1 Database Schema Reference

**Relevant Tables**:

```sql
-- Content areas
CREATE TABLE content_areas (
    content_area_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    slug VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    icon_name VARCHAR(50),
    display_order INT DEFAULT 0,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Podcast <-> Content Area junction
CREATE TABLE podcast_content_areas (
    podcast_content_area_id SERIAL PRIMARY KEY,
    podcast_id INT NOT NULL REFERENCES podcasts(podcast_id) ON DELETE CASCADE,
    content_area_id INT NOT NULL REFERENCES content_areas(content_area_id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(podcast_id, content_area_id)
);

-- Podcasts
CREATE TABLE podcasts (
    podcast_id SERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    is_public BOOLEAN DEFAULT false,
    -- ... other fields
);
```

### 13.2 API Request/Response Examples

**Example 1: List Content Areas**

```http
GET /api/v1/public/content-areas HTTP/1.1
Host: api.podforger.com
```

```json
{
  "content_areas": [
    {
      "content_area_id": 1,
      "name": "Technology",
      "slug": "technology",
      "description": "Tech news, AI, software development",
      "icon_name": "laptop",
      "display_order": 1,
      "podcast_count": 25
    },
    {
      "content_area_id": 2,
      "name": "Sports",
      "slug": "sports",
      "description": "Sports news and analysis",
      "icon_name": "trophy",
      "display_order": 2,
      "podcast_count": 18
    }
  ]
}
```

**Example 2: Filter Podcasts by Category**

```http
GET /api/v1/public/podcasts?content_area_id=1&limit=20 HTTP/1.1
Host: api.podforger.com
```

```json
{
  "podcasts": [
    {
      "podcast_id": 123,
      "title": "Tech News Daily",
      "description": "Daily tech news",
      "language_code": "en",
      "topic_keywords": ["technology", "AI"],
      "episode_count": 45,
      "created_at": "2025-01-15T10:00:00Z",
      "is_public": true
    }
  ],
  "total": 25
}
```

**Example 3: Combined Filters**

```http
GET /api/v1/public/podcasts?content_area_id=1&search=AI&language=en HTTP/1.1
Host: api.podforger.com
```

---

**Document End**
