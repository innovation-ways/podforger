# Code Review Prompt: F035 - Browse by Topic/Category

**Reviewer Agent Instructions**

You are reviewing the implementation of **F035: Browse by Topic/Category** for the PodForger platform. Conduct a comprehensive code review following the 7-stage systematic process.

---

## Context

**Feature**: F035 - Browse by Topic/Category
**Scope**: Full-stack (Backend + Frontend)
**Design Document**: `/home/user/podforger/docs/design/F035-Browse-By-Topic-Docs.md`
**Implementation Prompt**: `/home/user/podforger/docs/prompts/F035-implementation-prompt.md`

**Files to Review**:

**Backend**:
- `backend/app/services/content_area_service.py`
- `backend/app/api/v1/public_content_areas.py`
- `backend/app/api/v1/public.py` (enhanced)
- `backend/app/schemas/content_area.py` (enhanced)
- `backend/tests/unit/services/test_content_area_service.py`
- `backend/tests/integration/api/test_public_content_areas.py`

**Frontend**:
- `frontend/components/browse/ContentAreaBrowser.tsx`
- `frontend/components/browse/FilteredPodcastList.tsx`
- `frontend/hooks/useContentAreas.ts`
- `frontend/hooks/usePublicPodcasts.ts` (enhanced)
- `frontend/app/(public)/browse/page.tsx` (enhanced)
- `frontend/__tests__/components/ContentAreaBrowser.test.tsx`
- `frontend/e2e/browse-by-category.spec.ts`

---

## Review Process: 7-Stage Systematic Analysis

### Stage 1: Functional Requirements Verification ✅

**Objective**: Verify all acceptance criteria from design document are met.

**Review Checklist**:

#### FR-1: Users can view all active content areas on /browse page
- [ ] `ContentAreaBrowser` component renders on `/browse` page
- [ ] Component fetches from `GET /api/v1/public/content-areas`
- [ ] Only `is_active=true` content areas displayed
- [ ] Content areas ordered by `display_order` ASC

**Test**:
```bash
# Manual: Navigate to /browse, verify categories appear
curl http://localhost:8000/api/v1/public/content-areas | jq '.content_areas[] | .name'
```

#### FR-2: Clicking a category filters podcasts to that category only
- [ ] Clicking category button calls `onSelectCategory(content_area_id)`
- [ ] `FilteredPodcastList` fetches with `content_area_id` parameter
- [ ] API correctly filters podcasts by category
- [ ] Only podcasts in selected category displayed

**Test**:
```bash
# Click "Technology" category, verify API call
curl http://localhost:8000/api/v1/public/podcasts?content_area_id=1 | jq '.podcasts[] | .title'
```

#### FR-3: "All Topics" button clears filter
- [ ] "All Topics" button exists
- [ ] Clicking calls `onSelectCategory(null)`
- [ ] `FilteredPodcastList` fetches without `content_area_id`
- [ ] All public podcasts displayed

**Test**:
```bash
# Click "All Topics", verify unfiltered results
curl http://localhost:8000/api/v1/public/podcasts | jq '.total'
```

#### FR-4: Podcast counts display next to each category name
- [ ] `podcast_count` field in API response
- [ ] `Badge` component displays count
- [ ] Count updates when podcasts published/unpublished

**Test**:
```bash
curl http://localhost:8000/api/v1/public/content-areas | jq '.content_areas[] | {name, podcast_count}'
```

#### FR-5: Empty state appears when category has 0 podcasts
- [ ] Empty state component exists in `FilteredPodcastList`
- [ ] Displayed when `podcasts.length === 0`
- [ ] Message: "No podcasts in this category yet"
- [ ] Suggests browsing other categories

**Test**: Select category with 0 podcasts, verify empty state appears.

#### FR-6: URL updates with ?category=ID parameter when filtering
- [ ] URL changes to `/browse?category=5` when category selected
- [ ] URL changes to `/browse` when "All Topics" selected
- [ ] URL state managed correctly

**Test**: Click category, check browser URL bar.

#### FR-7: Back/forward browser buttons preserve filter state
- [ ] Browser back button restores previous category
- [ ] Browser forward button navigates forward
- [ ] State persists across navigation

**Test**: Click category, navigate away, use back button.

#### FR-8: Search and language filters work combined with category filter
- [ ] Can combine `content_area_id` + `search` + `language`
- [ ] API applies all filters correctly
- [ ] Results match all criteria

**Test**:
```bash
curl "http://localhost:8000/api/v1/public/podcasts?content_area_id=1&search=AI&language=en" | jq '.total'
```

**Stage 1 Decision**:
- ✅ **PASS**: All functional requirements verified → Proceed to Stage 2
- ❌ **FAIL**: Missing requirements → Create fix list, return to developer

---

### Stage 2: Test Coverage & Quality Analysis 🧪

**Objective**: Verify 85%+ test coverage and test quality.

**Coverage Requirements**:
- Backend: 85%+ coverage for service + API routes
- Frontend: 85%+ coverage for components + hooks
- E2E: All critical user flows covered

#### Backend Test Coverage

**Run Coverage**:
```bash
cd backend
pytest --cov=app/services/content_area_service --cov=app/api/v1/public_content_areas --cov-report=term-missing --cov-report=html
```

**Review**:
- [ ] Overall coverage ≥ 85%
- [ ] `ContentAreaService.get_public_content_areas()` fully covered
- [ ] `ContentAreaService.filter_public_podcasts_by_content_area()` fully covered
- [ ] All error paths tested (invalid ID, inactive category)
- [ ] Edge cases tested (empty results, large offsets)
- [ ] Performance tests exist

**Test Quality Checklist**:
- [ ] Tests follow AAA pattern (Arrange-Act-Assert)
- [ ] Tests are independent (no shared state)
- [ ] Tests use descriptive names (`test_filters_podcasts_by_content_area`)
- [ ] Tests use fixtures for data setup
- [ ] No hardcoded IDs/values (use factories)
- [ ] Tests clean up after themselves

**Example Quality Check**:
```python
# ❌ BAD: Unclear test name, hardcoded IDs
def test_filtering():
    result = service.filter(1, 20, 0)
    assert len(result) == 5

# ✅ GOOD: Descriptive name, clear assertions
@pytest.mark.asyncio
async def test_filter_podcasts_by_content_area_returns_only_matching_podcasts(
    test_db, seed_technology_podcasts
):
    """Should return only podcasts in Technology category."""
    service = ContentAreaService(test_db)
    podcasts, total = await service.filter_public_podcasts_by_content_area(
        content_area_id=TECHNOLOGY_CATEGORY_ID,
        limit=20,
        offset=0
    )

    assert total == 5
    assert all("Tech" in p.title or "AI" in p.title for p in podcasts)
```

#### Frontend Test Coverage

**Run Coverage**:
```bash
cd frontend
npm test -- --coverage --collectCoverageFrom='components/browse/**' --collectCoverageFrom='hooks/useContentAreas.ts'
```

**Review**:
- [ ] Component coverage ≥ 85%
- [ ] Hook coverage ≥ 85%
- [ ] All user interactions tested (click, keyboard nav)
- [ ] Loading/error/empty states tested
- [ ] Accessibility attributes tested (aria-pressed, aria-label)

**E2E Test Coverage**:
```bash
npx playwright test browse-by-category.spec.ts
```

**Review**:
- [ ] Browse flow tested (view categories, filter, unfilter)
- [ ] URL state tested (back/forward navigation)
- [ ] Empty state tested
- [ ] Combined filters tested (category + search)

**Stage 2 Decision**:
- ✅ **PASS**: Coverage ≥ 85%, tests high quality → Proceed to Stage 3
- ❌ **FAIL**: Coverage < 85% or low-quality tests → Create fix list

---

### Stage 3: Security Vulnerability Assessment 🔒

**Objective**: Verify OWASP Top 10 mitigations and security best practices.

**Security Checklist**:

#### 3.1 SQL Injection Prevention (A03:2021)

**Review**:
- [ ] No raw SQL queries with user input
- [ ] All queries use SQLAlchemy ORM
- [ ] Parameters properly escaped

**Code Review**:
```python
# ❌ VULNERABLE: Raw SQL with user input
query = f"SELECT * FROM podcasts WHERE content_area_id = {content_area_id}"

# ✅ SAFE: SQLAlchemy ORM with parameters
stmt = select(Podcast).where(PodcastContentArea.content_area_id == content_area_id)
```

**Test**:
```bash
# Try SQL injection via content_area_id
curl "http://localhost:8000/api/v1/public/podcasts?content_area_id=1%20OR%201=1"
# Should return 400 Bad Request (validation error)
```

#### 3.2 Information Disclosure Prevention (A01:2021)

**Review**:
- [ ] Error messages are generic (no database details)
- [ ] Invalid content area ID returns 400, not 404
- [ ] Stack traces not exposed in production
- [ ] Logging sanitized (no sensitive data)

**Code Review**:
```python
# ❌ BAD: Exposes database details
raise HTTPException(status_code=404, detail=f"Content area {content_area_id} not found in database")

# ✅ GOOD: Generic error message
raise HTTPException(status_code=400, detail="Invalid content area")
```

**Test**:
```bash
curl http://localhost:8000/api/v1/public/podcasts?content_area_id=99999
# Response should not reveal database structure
```

#### 3.3 Denial of Service (DoS) Prevention (A05:2021)

**Review**:
- [ ] Query parameter validation (limit: 1-100, offset: 0-10,000)
- [ ] Query timeout set (5 seconds max)
- [ ] Database indexes used (no sequential scans)
- [ ] Rate limiting planned (F022 - separate feature)

**Code Review**:
```python
# ✅ GOOD: Parameter validation
limit: int = Query(20, ge=1, le=100)
offset: int = Query(0, ge=0, le=10000)

# ✅ GOOD: Query timeout
stmt = stmt.execution_options(timeout=5)
```

**Test**:
```bash
# Try deep pagination attack
curl "http://localhost:8000/api/v1/public/podcasts?offset=999999"
# Should return 400 Bad Request (offset > 10,000)
```

#### 3.4 Input Validation (A03:2021)

**Review**:
- [ ] All query parameters validated via Pydantic/FastAPI
- [ ] `content_area_id` validated as positive integer
- [ ] `search` sanitized (max 100 chars, no special chars)
- [ ] `language` validated as ISO 639-1 code

**Code Review**:
```python
# ✅ GOOD: Pydantic validation
content_area_id: Optional[int] = Query(None, ge=1)
search: Optional[str] = Query(None, max_length=100)

# ✅ GOOD: Search sanitization
@validator('search')
def sanitize_search(cls, v):
    if v:
        return v.replace('%', '').replace('_', '')
    return v
```

#### 3.5 Frontend Security

**Review**:
- [ ] No XSS vulnerabilities (React auto-escapes by default)
- [ ] API endpoints use HTTPS in production
- [ ] CORS configured correctly
- [ ] No sensitive data in localStorage

**Test**:
```bash
# Try XSS via search parameter
curl "http://localhost:8000/api/v1/public/podcasts?search=<script>alert('XSS')</script>"
# Should be sanitized/escaped
```

**Stage 3 Decision**:
- ✅ **PASS**: No security vulnerabilities found → Proceed to Stage 4
- ⚠️ **WARNING**: Minor issues (log for future fix) → Proceed with notes
- ❌ **CRITICAL**: Security vulnerabilities found → BLOCK, create fix list

---

### Stage 4: Performance & Scalability Review ⚡

**Objective**: Verify performance targets met and code scales efficiently.

**Performance Requirements**:
- List content areas: <100ms p95
- Filter podcasts: <200ms p95
- Database query optimization
- Frontend bundle size reasonable

#### 4.1 Backend Performance

**Run Performance Tests**:
```bash
pytest backend/tests/performance/test_content_area_filtering.py -v
```

**Review**:
- [ ] List content areas: <100ms p95 ✅
- [ ] Filter podcasts: <200ms p95 ✅
- [ ] Database indexes used (verify with EXPLAIN ANALYZE)
- [ ] No N+1 query problems

**Database Query Analysis**:
```sql
EXPLAIN ANALYZE
SELECT ca.*, COUNT(DISTINCT p.podcast_id) AS podcast_count
FROM content_areas ca
LEFT JOIN podcast_content_areas pca ON ca.content_area_id = pca.content_area_id
LEFT JOIN podcasts p ON pca.podcast_id = p.podcast_id AND p.is_public = true
WHERE ca.is_active = true
GROUP BY ca.content_area_id;

-- Expected: Index scans only, no sequential scans
-- Execution time: <50ms
```

**Code Review - Optimize Queries**:
```python
# ❌ BAD: N+1 query problem
for area in content_areas:
    area.podcast_count = db.query(Podcast).filter(...).count()

# ✅ GOOD: Single query with JOIN
stmt = (
    select(ContentArea, func.count(Podcast.podcast_id))
    .outerjoin(...)
    .group_by(ContentArea.content_area_id)
)
```

#### 4.2 Frontend Performance

**Bundle Size Analysis**:
```bash
npm run build
# Check bundle size in .next/static/chunks
# Verify code splitting working
```

**Review**:
- [ ] Components lazy loaded (dynamic imports)
- [ ] Images optimized (Next.js Image component)
- [ ] TanStack Query caching configured (5-minute stale time)
- [ ] No unnecessary re-renders

**Code Review - Optimize Re-renders**:
```tsx
// ❌ BAD: Inline function causes re-renders
<Button onClick={() => onSelect(area.id)} />

// ✅ GOOD: Memoized callback
const handleSelect = useCallback(() => onSelect(area.id), [area.id, onSelect]);
<Button onClick={handleSelect} />
```

#### 4.3 Scalability Analysis

**Review**:
- [ ] Pagination works for large datasets (1000+ podcasts)
- [ ] Offset limit prevents deep pagination attacks
- [ ] Query performance doesn't degrade with data growth
- [ ] Caching strategy sound (5-minute cache on content areas)

**Stage 4 Decision**:
- ✅ **PASS**: Performance targets met → Proceed to Stage 5
- ⚠️ **WARNING**: Minor optimizations needed → Note for future
- ❌ **FAIL**: Performance targets missed → Create fix list

---

### Stage 5: Code Quality & Maintainability Review 🏗️

**Objective**: Verify code follows best practices, is maintainable, and documented.

#### 5.1 Code Structure & Organization

**Review**:
- [ ] Services in `backend/app/services/`
- [ ] API routes in `backend/app/api/v1/`
- [ ] Schemas in `backend/app/schemas/`
- [ ] Components in `frontend/components/browse/`
- [ ] Hooks in `frontend/hooks/`
- [ ] Tests mirror source structure

**Naming Conventions**:
- [ ] Backend: snake_case (Python PEP 8)
- [ ] Frontend: camelCase (TypeScript), PascalCase (components)
- [ ] Descriptive names (no abbreviations)

#### 5.2 Code Duplication (DRY)

**Review**:
- [ ] No duplicate query logic
- [ ] Common UI patterns extracted to components
- [ ] Shared types/interfaces defined once
- [ ] Utility functions reused

**Example**:
```python
# ❌ BAD: Duplicate validation logic
def filter_podcasts(...):
    if content_area_id < 1:
        raise ValueError("Invalid ID")

def get_content_area(...):
    if content_area_id < 1:
        raise ValueError("Invalid ID")

# ✅ GOOD: Shared validation function
def validate_content_area_id(content_area_id: int):
    if content_area_id < 1:
        raise ValueError("Invalid content area ID")
```

#### 5.3 Documentation Quality

**Review**:
- [ ] All service methods have docstrings
- [ ] Docstrings include Args, Returns, Raises
- [ ] Complex logic has inline comments
- [ ] Frontend components have JSDoc comments
- [ ] API endpoints documented in OpenAPI spec

**Docstring Quality Check**:
```python
# ❌ BAD: No docstring
async def filter_podcasts(self, id, lim, off):
    ...

# ✅ GOOD: Complete docstring
async def filter_public_podcasts_by_content_area(
    self,
    content_area_id: int,
    limit: int = 20,
    offset: int = 0,
) -> Tuple[List[Podcast], int]:
    """
    Filter public podcasts by content area.

    Args:
        content_area_id: Content area ID to filter by
        limit: Maximum results (1-100)
        offset: Pagination offset (0-10,000)

    Returns:
        Tuple of (podcasts list, total count)

    Raises:
        ValueError: If content_area_id is invalid or inactive

    Example:
        >>> service = ContentAreaService(db)
        >>> podcasts, total = await service.filter_public_podcasts_by_content_area(
        ...     content_area_id=1, limit=20, offset=0
        ... )
    """
    ...
```

#### 5.4 Error Handling

**Review**:
- [ ] All exceptions caught appropriately
- [ ] User-facing errors are clear and actionable
- [ ] System errors logged with full context
- [ ] No silent failures

**Code Review**:
```python
# ❌ BAD: Silent failure
try:
    result = await service.filter_podcasts(...)
except Exception:
    pass  # Swallowing error

# ✅ GOOD: Proper error handling
try:
    result = await service.filter_podcasts(...)
except ValueError as e:
    logger.warning("Invalid filter", content_area_id=content_area_id)
    raise HTTPException(status_code=400, detail="Invalid content area")
except Exception as e:
    logger.error("Filter failed", exc_info=True)
    sentry_sdk.capture_exception(e)
    raise HTTPException(status_code=500, detail="Internal server error")
```

#### 5.5 Type Safety

**Review**:
- [ ] Backend: Type hints on all functions
- [ ] Frontend: TypeScript strict mode enabled
- [ ] No `any` types (use proper interfaces)
- [ ] Pydantic models for all API schemas

**Stage 5 Decision**:
- ✅ **PASS**: Code quality excellent → Proceed to Stage 6
- ⚠️ **WARNING**: Minor quality issues → Note for cleanup
- ❌ **FAIL**: Major quality issues → Create fix list

---

### Stage 6: Accessibility Compliance Review ♿

**Objective**: Verify WCAG 2.1 AA compliance.

**Accessibility Requirements**:
- Keyboard navigation works
- Screen readers announce changes
- Proper ARIA attributes
- Color contrast ratios meet AA standards

#### 6.1 Automated Accessibility Testing

**Run axe-core Tests**:
```bash
npx playwright test frontend/e2e/accessibility.spec.ts
```

**Review**:
- [ ] 0 WCAG 2.1 AA violations
- [ ] All interactive elements keyboard accessible
- [ ] Focus indicators visible
- [ ] Color contrast ≥ 4.5:1 (normal text), ≥ 3:1 (large text)

#### 6.2 Keyboard Navigation

**Manual Testing**:
- [ ] Tab key navigates through category buttons
- [ ] Enter/Space activates category selection
- [ ] Shift+Tab navigates backwards
- [ ] Focus indicator visible

**Code Review**:
```tsx
// ❌ BAD: No keyboard support
<div onClick={() => onSelect(id)}>Category</div>

// ✅ GOOD: Button with keyboard support
<button
  onClick={() => onSelect(id)}
  onKeyDown={(e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      onSelect(id);
    }
  }}
>
  Category
</button>
```

#### 6.3 Screen Reader Support

**Review**:
- [ ] Category buttons have `aria-label` with podcast count
- [ ] Selected state announced via `aria-pressed`
- [ ] Category changes announced via live region
- [ ] Empty states have descriptive text

**Code Review**:
```tsx
// ✅ GOOD: Complete ARIA attributes
<button
  onClick={() => onSelectCategory(area.content_area_id)}
  aria-pressed={selectedCategoryId === area.content_area_id}
  aria-label={`${area.name} category, ${area.podcast_count} podcasts`}
>
  {area.name}
  <Badge>{area.podcast_count}</Badge>
</button>

// Live region for announcements
<div role="status" aria-live="polite" className="sr-only">
  {selectedCategory ? `Showing ${selectedCategory.name} podcasts` : 'Showing all podcasts'}
</div>
```

#### 6.4 Visual Design

**Review**:
- [ ] Color not sole indicator of state (use border/icon too)
- [ ] Focus indicators visible (not removed via CSS)
- [ ] Touch targets ≥ 44x44px (mobile)
- [ ] Text resizable to 200% without loss of functionality

**Stage 6 Decision**:
- ✅ **PASS**: 0 accessibility violations → Proceed to Stage 7
- ⚠️ **WARNING**: Minor a11y issues → Note for fix
- ❌ **FAIL**: Accessibility violations → BLOCK, create fix list

---

### Stage 7: Observability & Monitoring Review 📊

**Objective**: Verify logging, metrics, and error tracking configured.

#### 7.1 Structured Logging

**Review**:
- [ ] All service methods log start/end
- [ ] Log fields include: `content_area_id`, `result_count`, `duration_ms`
- [ ] Errors logged with full context (`exc_info=True`)
- [ ] Log levels appropriate (INFO, WARNING, ERROR)

**Code Review**:
```python
# ✅ GOOD: Structured logging
logger.info(
    "filtering_podcasts_by_content_area",
    content_area_id=content_area_id,
    limit=limit,
    offset=offset,
    search=search
)

try:
    podcasts, total = await self._execute_query(...)

    logger.info(
        "podcasts_filtered",
        content_area_id=content_area_id,
        result_count=len(podcasts),
        total_matches=total,
        duration_ms=duration_ms
    )
except Exception as e:
    logger.error(
        "filter_podcasts_failed",
        content_area_id=content_area_id,
        error=str(e),
        exc_info=True
    )
```

#### 7.2 Prometheus Metrics

**Review**:
- [ ] Counter: `content_area_filter_requests_total` (by category, status)
- [ ] Histogram: `content_area_filter_duration_seconds` (by category)
- [ ] Metrics exported on `/metrics` endpoint

**Code Review**:
```python
from prometheus_client import Counter, Histogram

content_area_filter_requests = Counter(
    'content_area_filter_requests_total',
    'Total content area filter requests',
    ['content_area_id', 'status']
)

with content_area_filter_duration.labels(content_area_id=id).time():
    podcasts, total = await self._execute_query(...)

content_area_filter_requests.labels(content_area_id=id, status='success').inc()
```

#### 7.3 Error Tracking (Sentry)

**Review**:
- [ ] System errors sent to Sentry
- [ ] User errors (400) not sent to Sentry
- [ ] Error context includes request details
- [ ] Sensitive data scrubbed from errors

**Code Review**:
```python
except ValueError as e:
    # User error - don't send to Sentry
    logger.warning("Invalid content area", content_area_id=id)
    raise HTTPException(status_code=400, detail="Invalid content area")
except Exception as e:
    # System error - send to Sentry
    sentry_sdk.capture_exception(e)
    logger.error("Unexpected error", exc_info=True)
    raise HTTPException(status_code=500, detail="Internal server error")
```

**Stage 7 Decision**:
- ✅ **PASS**: Observability complete → APPROVE
- ⚠️ **WARNING**: Minor logging gaps → Note for improvement
- ❌ **FAIL**: No observability → Create fix list

---

## Review Decision Matrix

Based on 7-stage review results:

| Stages Passed | Decision | Action |
|---------------|----------|--------|
| All 7 stages | ✅ **APPROVE** | Merge to main branch |
| 5-6 stages (minor warnings) | ⚠️ **APPROVE WITH NOTES** | Merge, create follow-up issues |
| 3-4 stages | ❌ **REQUEST CHANGES** | Return to developer with fix list |
| 0-2 stages | ❌ **REJECT** | Major rework required |

**Critical Blockers** (auto-reject):
- Security vulnerabilities (Stage 3 critical)
- Functional requirements missing (Stage 1)
- Test coverage < 70% (Stage 2)
- Accessibility violations (Stage 6)

---

## Review Report Template

After completing all 7 stages, provide this report:

```markdown
# Code Review Report: F035 - Browse by Topic/Category

**Reviewer**: [Your Name]
**Date**: [Review Date]
**Commit SHA**: [Git commit hash]

---

## Review Summary

**Decision**: ✅ APPROVE / ⚠️ APPROVE WITH NOTES / ❌ REQUEST CHANGES / ❌ REJECT

**Overall Assessment**:
[1-2 paragraph summary of code quality]

---

## Stage-by-Stage Results

### Stage 1: Functional Requirements ✅ PASS / ❌ FAIL
- [x] All 8 functional requirements verified
- [x] Manual testing completed
- [ ] Issue: [describe any issues]

### Stage 2: Test Coverage ✅ PASS / ❌ FAIL
- Backend Coverage: XX%
- Frontend Coverage: XX%
- E2E Tests: All passing
- [ ] Issue: [describe any issues]

### Stage 3: Security ✅ PASS / ⚠️ WARNING / ❌ CRITICAL
- [x] SQL injection prevention verified
- [x] Input validation complete
- [ ] Issue: [describe any issues]

### Stage 4: Performance ✅ PASS / ⚠️ WARNING / ❌ FAIL
- List content areas: XXms p95
- Filter podcasts: XXms p95
- [ ] Issue: [describe any issues]

### Stage 5: Code Quality ✅ PASS / ⚠️ WARNING / ❌ FAIL
- [x] Code structure organized
- [x] Documentation complete
- [ ] Issue: [describe any issues]

### Stage 6: Accessibility ✅ PASS / ⚠️ WARNING / ❌ FAIL
- Violations: 0
- Keyboard navigation: Working
- [ ] Issue: [describe any issues]

### Stage 7: Observability ✅ PASS / ⚠️ WARNING / ❌ FAIL
- [x] Structured logging implemented
- [x] Metrics exported
- [ ] Issue: [describe any issues]

---

## Required Changes (if any)

### Critical (Must Fix Before Merge)
1. [Issue description]
   - **File**: path/to/file.py
   - **Fix**: [specific fix required]

### Important (Should Fix Before Merge)
1. [Issue description]

### Minor (Can Fix in Follow-up)
1. [Issue description]

---

## Approval Checklist

- [ ] All critical issues resolved
- [ ] Test coverage ≥ 85%
- [ ] No security vulnerabilities
- [ ] Performance targets met
- [ ] Documentation complete
- [ ] Accessibility compliant
- [ ] Observability configured

---

## Next Steps

- [ ] Developer addresses required changes
- [ ] Re-review (if changes needed)
- [ ] Merge to main branch
- [ ] Deploy to staging
- [ ] Monitor production rollout
```

---

## Additional Review Resources

**Design Document**: `/home/user/podforger/docs/design/F035-Browse-By-Topic-Docs.md`
**Implementation Prompt**: `/home/user/podforger/docs/prompts/F035-implementation-prompt.md`
**Project Guidelines**: `/home/user/podforger/CLAUDE.md`
**Development Guidelines**: `/home/user/podforger/docs/AI_DEVELOPMENT_GUIDELINE.md`

---

**Remember**: Be thorough but constructive. Provide specific, actionable feedback. Celebrate good code! 🎉
