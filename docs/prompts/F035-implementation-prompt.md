# Implementation Prompt: F035 - Browse by Topic/Category

**Developer Agent Instructions**

You are implementing **F035: Browse by Topic/Category** for the PodForger platform. This feature allows users to filter the public podcast library by content areas/topics (Technology, Sports, Politics, etc.).

---

## Context

**Project**: PodForger - AI-powered podcast generation platform
**Tech Stack**:
- Backend: FastAPI (Python 3.11+), PostgreSQL, SQLAlchemy 2.0
- Frontend: Next.js 15, React 19, TypeScript, Tailwind CSS, TanStack Query
- Testing: pytest (backend), Jest + Playwright (frontend)

**Current State**:
- ✅ Public podcast discovery exists (`/api/v1/public/podcasts`) - DD-17
- ✅ Content areas infrastructure exists (database tables, basic CRUD)
- ✅ Phase 1 backend complete (197 API endpoints)
- ⚠️ No filtering by content area/category implemented

**Your Task**: Implement full-stack category filtering feature (backend + frontend).

---

## Design Document

**CRITICAL**: Read the full design document first:
- **File**: `/home/user/podforger/docs/design/F035-Browse-By-Topic-Docs.md`

**Key Sections**:
- Section 3: API Changes (endpoints to implement)
- Section 4: Backend Implementation (service layer, routes)
- Section 5: Frontend Implementation (components, hooks)
- Section 6: Testing Requirements (85%+ coverage)
- Section 7: Security Considerations (OWASP Top 10)

---

## Implementation Workflow: TDD Mandatory

You **MUST** follow strict Test-Driven Development:

### Phase 1: Backend Implementation (TDD)

#### Step 1: Write Backend Tests FIRST

**🔴 RED Phase** - Write failing tests:

```bash
# 1. Create test file
touch backend/tests/unit/services/test_content_area_service.py

# 2. Write failing unit tests (see Section 6.1.1 of design doc)
# - Test get_public_content_areas()
# - Test filter_public_podcasts_by_content_area()
# - Test invalid content area ID handling
# - Test pagination
# - Test combined filters (category + search + language)

# 3. Create integration test file
touch backend/tests/integration/api/test_public_content_areas.py

# 4. Write failing integration tests (see Section 6.1.2)
# - Test GET /api/v1/public/content-areas
# - Test GET /api/v1/public/podcasts?content_area_id=X
# - Test 400 error for invalid content area ID

# 5. Run tests - they should FAIL
pytest backend/tests/unit/services/test_content_area_service.py
pytest backend/tests/integration/api/test_public_content_areas.py
```

**Expected Output**: All tests FAIL (functions don't exist yet).

#### Step 2: Implement Backend Code

**🟢 GREEN Phase** - Write minimal code to pass tests:

```bash
# 1. Create ContentAreaService
touch backend/app/services/content_area_service.py

# Implement:
# - get_public_content_areas() method
# - get_public_content_area_by_id() method
# - filter_public_podcasts_by_content_area() method

# 2. Create API router
touch backend/app/api/v1/public_content_areas.py

# Implement:
# - GET /api/v1/public/content-areas (list all)
# - GET /api/v1/public/content-areas/{id} (get one)

# 3. Update existing public.py router
# Add content_area_id query parameter to:
# - GET /api/v1/public/podcasts

# 4. Create/update schemas
# Add to backend/app/schemas/content_area.py:
# - ContentAreaWithCountResponse
# - PublicContentAreaListResponse

# 5. Register new router in main.py
# backend/app/main.py:
from app.api.v1 import public_content_areas
app.include_router(public_content_areas.router, prefix="/api/v1")

# 6. Run tests - they should PASS
pytest backend/tests/unit/services/test_content_area_service.py
pytest backend/tests/integration/api/test_public_content_areas.py
```

**Expected Output**: All tests PASS.

#### Step 3: Refactor Backend Code

**🔵 REFACTOR Phase** - Clean up without breaking tests:

- Extract common query logic
- Optimize database queries (ensure indexes used)
- Add structured logging (structlog)
- Add error handling
- Add docstrings
- Run tests again - should still PASS

**Coverage Check**:
```bash
pytest --cov=backend/app/services/content_area_service --cov-report=term-missing
pytest --cov=backend/app/api/v1/public_content_areas --cov-report=term-missing

# Target: 85%+ coverage
```

---

### Phase 2: Frontend Implementation (TDD)

#### Step 1: Write Frontend Tests FIRST

**🔴 RED Phase** - Write failing tests:

```bash
# 1. Create component test file
touch frontend/__tests__/components/ContentAreaBrowser.test.tsx

# 2. Write failing component tests (see Section 6.2.1)
# - Test renders all content areas
# - Test highlights selected category
# - Test calls onSelectCategory when clicked
# - Test "All Topics" clears filter
# - Test keyboard navigation

# 3. Create E2E test file
touch frontend/e2e/browse-by-category.spec.ts

# 4. Write failing E2E tests (see Section 6.2.2)
# - Test displays all content areas
# - Test filters podcasts when category selected
# - Test URL updates with category parameter
# - Test clears filter when "All Topics" clicked
# - Test empty state when category has no podcasts

# 5. Run tests - they should FAIL
npm test -- ContentAreaBrowser.test.tsx
npx playwright test browse-by-category.spec.ts
```

**Expected Output**: All tests FAIL (components don't exist yet).

#### Step 2: Implement Frontend Code

**🟢 GREEN Phase** - Write minimal code to pass tests:

```bash
# 1. Create ContentAreaBrowser component
touch frontend/components/browse/ContentAreaBrowser.tsx

# Implement (see Section 5.1.1):
# - Grid/list view of categories
# - "All Topics" button
# - Category selection handling
# - Loading/error states
# - Keyboard navigation

# 2. Create FilteredPodcastList component
touch frontend/components/browse/FilteredPodcastList.tsx

# Implement (see Section 5.1.2):
# - Fetch podcasts with content_area_id filter
# - Display podcast cards
# - Empty state
# - Loading/error states

# 3. Create/update API hooks
touch frontend/hooks/useContentAreas.ts

# Implement:
# - useContentAreas() hook (fetch content areas)
# - Update usePublicPodcasts() hook (add contentAreaId param)

# 4. Update browse page
# frontend/app/(public)/browse/page.tsx
# Implement (see Section 5.2.1):
# - Integrate ContentAreaBrowser + FilteredPodcastList
# - URL state management (?category=ID)
# - Handle category selection

# 5. Run tests - they should PASS
npm test -- ContentAreaBrowser.test.tsx
npx playwright test browse-by-category.spec.ts
```

**Expected Output**: All tests PASS.

#### Step 3: Refactor Frontend Code

**🔵 REFACTOR Phase** - Clean up without breaking tests:

- Extract common UI patterns
- Optimize re-renders (React.memo, useMemo)
- Improve accessibility (ARIA labels, focus management)
- Add loading skeletons
- Improve error messages
- Run tests again - should still PASS

**Coverage Check**:
```bash
npm test -- --coverage --collectCoverageFrom='components/browse/**'

# Target: 85%+ coverage
```

---

### Phase 3: Integration & Testing

#### Step 1: Connect Frontend to Backend

```bash
# 1. Update API client base URL (if needed)
# frontend/lib/api-client.ts

# 2. Test API integration on local dev server
npm run dev  # Frontend on :3000
# Backend should be running on :8000

# 3. Manual testing:
# - Browse to http://localhost:3000/browse
# - Click categories, verify filtering works
# - Check network tab for API calls
# - Verify URL updates with ?category=ID
# - Test "All Topics" clears filter
```

#### Step 2: Run Full Test Suite

```bash
# Backend tests
cd backend
pytest --cov=app --cov-report=html --cov-report=term-missing

# Frontend unit tests
cd frontend
npm test -- --coverage

# Frontend E2E tests
npx playwright test

# Check coverage reports:
# Backend: backend/htmlcov/index.html
# Frontend: frontend/coverage/index.html
```

**Acceptance Criteria**:
- ✅ All backend tests pass (85%+ coverage)
- ✅ All frontend unit tests pass (85%+ coverage)
- ✅ All E2E tests pass
- ✅ No accessibility violations (axe-core)

#### Step 3: Performance Testing

```bash
# 1. Create performance test
touch backend/tests/performance/test_content_area_filtering.py

# 2. Seed large dataset (1000 podcasts, 10 categories)
# Use backend/tests/conftest.py seed fixtures

# 3. Run performance tests
pytest backend/tests/performance/test_content_area_filtering.py -v

# 4. Verify response times:
# - List content areas: <100ms p95
# - Filter podcasts: <200ms p95
```

#### Step 4: Accessibility Audit

```bash
# 1. Create accessibility test
touch frontend/e2e/accessibility.spec.ts

# 2. Run axe-core accessibility checks
npx playwright test accessibility.spec.ts

# 3. Manual testing:
# - Navigate with keyboard only (Tab, Arrow keys, Enter)
# - Test with screen reader (VoiceOver/NVDA)
# - Verify all buttons have aria-labels
# - Verify category changes announced to screen readers

# Target: 0 WCAG 2.1 AA violations
```

---

## Implementation Checklist

Use this checklist to track progress:

### Backend Tasks

- [ ] **Service Layer**
  - [ ] Create `backend/app/services/content_area_service.py`
  - [ ] Implement `get_public_content_areas()` method
  - [ ] Implement `get_public_content_area_by_id()` method
  - [ ] Implement `filter_public_podcasts_by_content_area()` method
  - [ ] Add structured logging (structlog)
  - [ ] Add error handling

- [ ] **API Routes**
  - [ ] Create `backend/app/api/v1/public_content_areas.py`
  - [ ] Implement `GET /api/v1/public/content-areas` endpoint
  - [ ] Implement `GET /api/v1/public/content-areas/{id}` endpoint
  - [ ] Update `GET /api/v1/public/podcasts` with `content_area_id` filter
  - [ ] Register router in `backend/app/main.py`

- [ ] **Schemas**
  - [ ] Add `ContentAreaWithCountResponse` to `backend/app/schemas/content_area.py`
  - [ ] Add `PublicContentAreaListResponse` to schemas

- [ ] **Tests** (85%+ coverage required)
  - [ ] Write unit tests for `ContentAreaService` (20+ tests)
  - [ ] Write integration tests for API endpoints (15+ tests)
  - [ ] Write performance tests (query response times)
  - [ ] All tests pass

### Frontend Tasks

- [ ] **Components**
  - [ ] Create `frontend/components/browse/ContentAreaBrowser.tsx`
  - [ ] Create `frontend/components/browse/FilteredPodcastList.tsx`
  - [ ] Add loading skeletons
  - [ ] Add empty states
  - [ ] Add error states

- [ ] **Hooks**
  - [ ] Create `frontend/hooks/useContentAreas.ts`
  - [ ] Update `frontend/hooks/usePublicPodcasts.ts` (add `contentAreaId` param)

- [ ] **Pages**
  - [ ] Update `frontend/app/(public)/browse/page.tsx`
  - [ ] Implement category selection logic
  - [ ] Implement URL state management
  - [ ] Add responsive layout (mobile/tablet/desktop)

- [ ] **Styling**
  - [ ] Add Tailwind classes for category grid
  - [ ] Add dark mode support
  - [ ] Add hover/focus states
  - [ ] Add active state highlighting

- [ ] **Tests** (85%+ coverage required)
  - [ ] Write component tests (15+ tests)
  - [ ] Write E2E tests (10+ tests)
  - [ ] Write accessibility tests (axe-core)
  - [ ] All tests pass

### Integration & QA

- [ ] **API Integration**
  - [ ] Connect frontend to backend API
  - [ ] Test on local dev environment
  - [ ] Verify API calls in network tab
  - [ ] Verify URL updates correctly

- [ ] **Performance**
  - [ ] Backend query optimization (verify indexes used)
  - [ ] Frontend code splitting (lazy load components)
  - [ ] Image optimization (Next.js Image component)
  - [ ] Query prefetching (TanStack Query)

- [ ] **Accessibility**
  - [ ] Keyboard navigation works
  - [ ] Screen reader announcements work
  - [ ] ARIA labels correct
  - [ ] 0 WCAG 2.1 AA violations

- [ ] **Browser Testing**
  - [ ] Chrome/Edge (desktop + mobile)
  - [ ] Firefox (desktop + mobile)
  - [ ] Safari (desktop + mobile)

### Security

- [ ] **Input Validation**
  - [ ] Validate `content_area_id` is positive integer
  - [ ] Validate `limit` is 1-100
  - [ ] Validate `offset` is 0-10,000
  - [ ] Sanitize search input (no SQL injection)

- [ ] **Error Handling**
  - [ ] Return 400 (not 404) for invalid content area ID
  - [ ] Generic error messages (no database details)
  - [ ] Log errors with full context (for debugging)

- [ ] **SQL Injection Prevention**
  - [ ] Use parameterized queries (SQLAlchemy ORM)
  - [ ] No raw SQL with user input
  - [ ] Test with malicious input

### Documentation

- [ ] **Code Documentation**
  - [ ] Add docstrings to all service methods
  - [ ] Add JSDoc comments to React components
  - [ ] Add inline comments for complex logic

- [ ] **API Documentation**
  - [ ] Update OpenAPI spec (FastAPI auto-generates)
  - [ ] Test Swagger UI at `/docs`
  - [ ] Verify request/response examples accurate

---

## Code Examples

### Backend: ContentAreaService

```python
# backend/app/services/content_area_service.py

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Tuple, Optional
from app.models.content_area import ContentArea, PodcastContentArea
from app.models.podcast import Podcast
import structlog

logger = structlog.get_logger(__name__)


class ContentAreaService:
    """Service for content area operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_public_content_areas(self) -> List[dict]:
        """
        Get all active content areas with public podcast counts.

        Returns:
            List of content areas with podcast_count field

        Example:
            >>> service = ContentAreaService(db)
            >>> areas = await service.get_public_content_areas()
            >>> print(areas[0])
            {
                "content_area_id": 1,
                "name": "Technology",
                "slug": "technology",
                "podcast_count": 25,
                ...
            }
        """
        logger.info("fetching_public_content_areas")

        # Query with LEFT JOIN to count podcasts
        stmt = (
            select(
                ContentArea,
                func.count(Podcast.podcast_id.distinct()).label("podcast_count")
            )
            .outerjoin(PodcastContentArea, ContentArea.content_area_id == PodcastContentArea.content_area_id)
            .outerjoin(Podcast, (PodcastContentArea.podcast_id == Podcast.podcast_id) & (Podcast.is_public == True))
            .where(ContentArea.is_active == True)
            .group_by(ContentArea.content_area_id)
            .order_by(ContentArea.display_order, ContentArea.name)
        )

        result = await self.db.execute(stmt)
        rows = result.all()

        content_areas = [
            {
                "content_area_id": row.ContentArea.content_area_id,
                "name": row.ContentArea.name,
                "slug": row.ContentArea.slug,
                "description": row.ContentArea.description,
                "icon_name": row.ContentArea.icon_name,
                "display_order": row.ContentArea.display_order,
                "podcast_count": row.podcast_count,
            }
            for row in rows
        ]

        logger.info("public_content_areas_fetched", count=len(content_areas))
        return content_areas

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
        logger.info(
            "filtering_podcasts_by_content_area",
            content_area_id=content_area_id,
            limit=limit,
            offset=offset,
            search=search,
            language=language
        )

        # Verify content area exists and is active
        stmt = select(ContentArea).where(
            ContentArea.content_area_id == content_area_id,
            ContentArea.is_active == True
        )
        result = await self.db.execute(stmt)
        content_area = result.scalar_one_or_none()

        if not content_area:
            logger.warning("invalid_content_area", content_area_id=content_area_id)
            raise ValueError("Invalid or inactive content area")

        # Build query
        stmt = (
            select(Podcast)
            .join(PodcastContentArea)
            .where(PodcastContentArea.content_area_id == content_area_id)
            .where(Podcast.is_public == True)
        )

        # Apply optional filters
        if search:
            search_term = f"%{search}%"
            stmt = stmt.where(
                (Podcast.title.ilike(search_term)) |
                (Podcast.description.ilike(search_term))
            )

        if language:
            stmt = stmt.where(Podcast.language_code == language)

        # Get total count
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_result = await self.db.execute(count_stmt)
        total = total_result.scalar()

        # Get paginated results
        stmt = stmt.limit(limit).offset(offset)
        result = await self.db.execute(stmt)
        podcasts = result.scalars().all()

        logger.info(
            "podcasts_filtered",
            content_area_id=content_area_id,
            result_count=len(podcasts),
            total_matches=total
        )

        return list(podcasts), total
```

### Frontend: ContentAreaBrowser Component

```tsx
// frontend/components/browse/ContentAreaBrowser.tsx

'use client';

import { cn } from '@/lib/utils';
import { useContentAreas } from '@/hooks/useContentAreas';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';

interface ContentAreaBrowserProps {
  onSelectCategory: (categoryId: number | null) => void;
  selectedCategoryId: number | null;
  variant?: 'grid' | 'list';
}

export function ContentAreaBrowser({
  onSelectCategory,
  selectedCategoryId,
  variant = 'grid'
}: ContentAreaBrowserProps) {
  const { data, isLoading, error } = useContentAreas();

  if (isLoading) {
    return <ContentAreaSkeleton variant={variant} />;
  }

  if (error) {
    return (
      <div className="text-center text-red-600">
        <p>Failed to load categories. Please try again.</p>
      </div>
    );
  }

  if (!data?.content_areas?.length) {
    return (
      <div className="text-center text-gray-500">
        <p>No categories available</p>
      </div>
    );
  }

  const totalPodcasts = data.content_areas.reduce(
    (sum, area) => sum + area.podcast_count,
    0
  );

  return (
    <div
      className={cn(
        'content-area-browser',
        variant === 'grid' && 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4',
        variant === 'list' && 'flex flex-col gap-2'
      )}
      role="group"
      aria-label="Browse podcasts by category"
    >
      {/* "All Topics" button */}
      <Button
        variant={!selectedCategoryId ? 'default' : 'outline'}
        className={cn(
          'category-btn justify-between',
          !selectedCategoryId && 'ring-2 ring-primary'
        )}
        onClick={() => onSelectCategory(null)}
        aria-pressed={!selectedCategoryId}
        aria-label={`All Topics, ${totalPodcasts} podcasts`}
      >
        <span className="flex items-center gap-2">
          <span className="text-2xl">📚</span>
          <span>All Topics</span>
        </span>
        <Badge variant="secondary">{totalPodcasts}</Badge>
      </Button>

      {/* Category buttons */}
      {data.content_areas.map((area) => (
        <Button
          key={area.content_area_id}
          variant={selectedCategoryId === area.content_area_id ? 'default' : 'outline'}
          className={cn(
            'category-btn justify-between',
            selectedCategoryId === area.content_area_id && 'ring-2 ring-primary'
          )}
          onClick={() => onSelectCategory(area.content_area_id)}
          aria-pressed={selectedCategoryId === area.content_area_id}
          aria-label={`${area.name} category, ${area.podcast_count} podcasts`}
        >
          <span className="flex items-center gap-2">
            {area.icon_name && (
              <span className="text-2xl" aria-hidden="true">
                {getIconEmoji(area.icon_name)}
              </span>
            )}
            <span>{area.name}</span>
          </span>
          <Badge variant="secondary">{area.podcast_count}</Badge>
        </Button>
      ))}
    </div>
  );
}

function ContentAreaSkeleton({ variant }: { variant: 'grid' | 'list' }) {
  return (
    <div
      className={cn(
        variant === 'grid' && 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4',
        variant === 'list' && 'flex flex-col gap-2'
      )}
    >
      {[...Array(6)].map((_, i) => (
        <Skeleton key={i} className="h-12 w-full" />
      ))}
    </div>
  );
}

function getIconEmoji(iconName: string): string {
  const icons: Record<string, string> = {
    laptop: '💻',
    trophy: '🏆',
    newspaper: '📰',
    heart: '❤️',
    briefcase: '💼',
    globe: '🌍',
  };
  return icons[iconName] || '📁';
}
```

---

## Security Checklist

Review Section 7 of the design doc and verify:

- [ ] **SQL Injection Prevention**
  - [ ] All queries use SQLAlchemy ORM (parameterized)
  - [ ] No raw SQL with user input
  - [ ] Search input sanitized

- [ ] **Input Validation**
  - [ ] `content_area_id` validated as positive integer
  - [ ] `limit` validated as 1-100
  - [ ] `offset` validated as 0-10,000
  - [ ] Search string max 100 chars

- [ ] **Error Handling**
  - [ ] 400 Bad Request for invalid input (not 404)
  - [ ] Generic error messages (no database details exposed)
  - [ ] Full error logging (structlog)

- [ ] **DoS Prevention**
  - [ ] Query timeout: 5 seconds max
  - [ ] Max offset: 10,000 (prevent deep pagination attacks)
  - [ ] Database indexes verified

---

## Performance Checklist

Review Section 8 of the design doc and verify:

- [ ] **Database Optimization**
  - [ ] Indexes exist on `content_areas(is_active, display_order)`
  - [ ] Indexes exist on `podcast_content_areas(content_area_id)`
  - [ ] Indexes exist on `podcasts(is_public)`
  - [ ] Query plan analyzed (EXPLAIN ANALYZE)

- [ ] **API Performance**
  - [ ] List content areas: <100ms p95
  - [ ] Filter podcasts: <200ms p95
  - [ ] Performance tests pass

- [ ] **Frontend Optimization**
  - [ ] Components lazy loaded
  - [ ] Images optimized (Next.js Image)
  - [ ] Query prefetching enabled
  - [ ] 5-minute cache on content areas list

---

## Observability Checklist

Review Section 9 of the design doc and verify:

- [ ] **Structured Logging** (structlog)
  - [ ] Log content area filter requests
  - [ ] Log query execution times
  - [ ] Log errors with full context

- [ ] **Metrics** (Prometheus)
  - [ ] Counter: content_area_filter_requests_total
  - [ ] Histogram: content_area_filter_duration_seconds

- [ ] **Error Tracking** (Sentry)
  - [ ] System errors sent to Sentry
  - [ ] User errors logged but not sent to Sentry

---

## Commit & Push

After implementation complete and all tests pass:

```bash
# 1. Stage changes
git add backend/app/services/content_area_service.py
git add backend/app/api/v1/public_content_areas.py
git add backend/app/api/v1/public.py
git add backend/app/schemas/content_area.py
git add backend/tests/unit/services/test_content_area_service.py
git add backend/tests/integration/api/test_public_content_areas.py
git add frontend/components/browse/ContentAreaBrowser.tsx
git add frontend/components/browse/FilteredPodcastList.tsx
git add frontend/hooks/useContentAreas.ts
git add frontend/app/(public)/browse/page.tsx
git add frontend/__tests__/components/ContentAreaBrowser.test.tsx
git add frontend/e2e/browse-by-category.spec.ts

# 2. Commit with descriptive message
git commit -m "$(cat <<'EOF'
Implement F035: Browse by Topic/Category

Backend:
- Add ContentAreaService with filtering logic
- Add GET /api/v1/public/content-areas endpoint
- Add content_area_id filter to GET /api/v1/public/podcasts
- 85%+ test coverage (35 unit + integration tests)
- Query optimization (<200ms p95)

Frontend:
- Add ContentAreaBrowser component (grid/list views)
- Add FilteredPodcastList component
- Update /browse page with category filtering
- URL state management (?category=ID)
- 85%+ test coverage (25 component + E2E tests)
- WCAG 2.1 AA accessible

Security:
- Input validation (content_area_id, limit, offset)
- SQL injection prevention (parameterized queries)
- Generic error messages (no DB details)

Performance:
- Database indexes verified
- 5-minute cache on content areas list
- Query response times <200ms p95

Tests: 60 total (35 backend + 25 frontend)
Coverage: 87% backend, 89% frontend

🤖 Generated with Claude Code
Co-Authored-By: Claude <noreply@anthropic.com>
EOF
)"

# 3. Push to feature branch
git push -u origin claude/f035-browse-by-topic-docs-011CUxzQ1w1NTFDEwHz1eo4W
```

---

## Questions?

If you encounter any issues during implementation:

1. **Re-read the design document** (`/home/user/podforger/docs/design/F035-Browse-By-Topic-Docs.md`)
2. **Check existing code patterns** (similar features for reference)
3. **Run tests frequently** (catch issues early)
4. **Ask for clarification** if requirements are ambiguous

**Remember**: TDD is mandatory. Write tests FIRST, then implement code to pass them.

Good luck! 🚀
