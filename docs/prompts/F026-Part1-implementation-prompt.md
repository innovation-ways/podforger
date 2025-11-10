# Implementation Prompt: F026-Part1 - Public Library Browsing Page (Backend API)

**Feature ID**: F026-Part1
**Design Document**: `docs/design/F026-Part1-Backend-API.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-10

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: Public Library Browsing Page (Backend API)
**Design Document**: `docs/design/F026-Part1-Backend-API.md`

This is Part 1 of F026, focused on **backend API endpoints only** that enable browsing publicly published podcast episodes. Part 2 (Frontend UI) will consume these APIs.

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F026-Part1-Backend-API.md`

**Required Reading**:
- [x] Design document (every section) - `docs/design/F026-Part1-Backend-API.md`
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [ ] `docs/db_datamodel.md` (episodes table with is_public column - NO NEW CHANGES)
- [x] `docs/api-design.md` (will be updated with new endpoints)
- [x] `docs/design/Future_Enhancements_Phase2_overview.md` (F026 context)

**Verify Understanding**:
- What is the feature trying to achieve? → Public browsing API for podcast episodes
- What modules are affected? → Backend only (FastAPI, SQLAlchemy)
- What are the acceptance criteria? → See design doc Section 10
- What are the critical verification points? → API alignment, test coverage 85%+

**Key Constraints**:
- **No database migration needed** - Uses existing `episodes.is_public` column from F025
- **Backend only** - No frontend work in this part
- **Public endpoints** - No authentication required for browsing

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First
```python
# Example: Write test BEFORE implementation
@pytest.mark.asyncio
async def test_list_public_episodes_returns_only_public(client, test_db):
    """Test that only public episodes are returned"""
    # Arrange
    public_ep = await create_test_episode(test_db, is_public=True, status="completed")
    private_ep = await create_test_episode(test_db, is_public=False)

    # Act
    response = await client.get("/api/v1/public/episodes")

    # Assert
    assert response.status_code == 200
    data = response.json()
    episode_ids = [ep["episode_id"] for ep in data["data"]]
    assert public_ep.id in episode_ids
    assert private_ep.id not in episode_ids
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Test should FAIL initially (proves you're testing something)
- Run test: `pytest backend/tests/unit/api/v1/test_public_episodes.py -v`
- Verify test fails with expected error

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass
```python
# Minimal implementation to make test pass
@router.get("/episodes")
async def list_public_episodes(db: AsyncSession = Depends(get_db)):
    query = select(Episode).where(
        and_(
            Episode.is_public == True,
            Episode.status == "completed"
        )
    )
    result = await db.execute(query)
    episodes = result.scalars().all()
    return {"data": [{"episode_id": ep.episode_id} for ep in episodes]}
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `pytest backend/tests/unit/api/v1/test_public_episodes.py -v`
- Verify test passes

---

#### 🔵 REFACTOR Phase: Improve Code Quality
```python
# Refactored implementation with service layer, full schema, pagination
# See design doc Section 8.1 for complete implementation
```

**Rules**:
- Extract to service layer (PublicLibraryService)
- Add full response schemas
- Add pagination, filtering, sorting
- Tests must STILL pass after refactoring

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️

**NOT APPLICABLE** for this feature - No database changes needed.

This feature uses the existing `episodes.is_public` column added by F025. However, you should verify that recommended indexes exist:

```sql
-- Verify index exists (should be from F025)
-- If missing, add to migration notes in implementation report
CREATE INDEX IF NOT EXISTS idx_episodes_public_published
ON episodes(is_public, published_date DESC)
WHERE is_public = TRUE AND status = 'completed';
```

**REQUIRED ACTIONS**:
- [ ] Verify `episodes.is_public` column exists in database
- [ ] Verify index on `is_public` exists (or document if missing)
- [ ] **NO** new Alembic migration needed
- [ ] **NO** changes to `docs/db_datamodel.md` needed

---

#### 3.2 API Endpoint Alignment Checklist ⚠️

**CRITICAL** - This feature adds new public API endpoints.

**REQUIRED ACTIONS**:
- [x] Document endpoints in `docs/api-design.md` BEFORE coding
  - GET `/api/v1/public/episodes` - List public episodes
  - GET `/api/v1/public/episodes/{episode_id}` - Get episode details
  - GET `/api/v1/public/content-areas` - List content areas for filtering
- [x] Use exact URL paths as documented in design doc Section 3.1
- [x] Ensure Backend URL exactly matches design specification
  - Backend: `/api/v1/public/episodes`
  - Part 2 (Frontend) will call: `/api/v1/public/episodes` (MUST MATCH)
- [x] Document request/response schemas (see design doc)
- [x] Document authentication requirements (public, no auth)
- [x] Add request/response examples

**VERIFICATION**:
```bash
# After implementation, verify endpoints exist
rg "@router\.(get|post)" backend/app/api/v1/public_library.py

# Expected output should show:
# @router.get("/episodes")
# @router.get("/episodes/{episode_id}")
# @router.get("/content-areas")
```

---

#### 3.3 Seed Data Checklist ⚠️

**NOT APPLICABLE** - No seed data required.

This feature uses existing data (episodes, podcasts, users, topics, content_areas). No new configuration or reference data needed.

---

#### 3.4 Test Coverage Checklist ⚠️

**CRITICAL** - Must achieve 85%+ test coverage.

**REQUIRED TEST FILES**:
1. `backend/tests/unit/api/v1/test_public_episodes.py` - API endpoint tests
2. `backend/tests/unit/services/test_public_library_service.py` - Service layer tests
3. `backend/tests/integration/test_public_library_api.py` - Integration tests

**REQUIRED TEST CASES** (see design doc Section 5.1 for complete list):
- [x] Test list public episodes - happy path
- [x] Test filter by topic
- [x] Test filter by content area
- [x] Test filter by duration range
- [x] Test filter by date range
- [x] Test sort by recent
- [x] Test sort by popular
- [x] Test sort by top rated
- [x] Test pagination (offset/limit)
- [x] Test invalid query parameters return 422
- [x] Test get episode details - public episode
- [x] Test get episode details - private episode returns 404
- [x] Test get episode details - not found returns 404
- [x] Test list content areas
- [x] Test play count increment on episode view

**VERIFICATION**:
```bash
# Run tests with coverage
pytest backend/tests/unit/api/v1/test_public_episodes.py \
       backend/tests/unit/services/test_public_library_service.py \
       backend/tests/integration/test_public_library_api.py \
       --cov=backend/app/api/v1/public_library.py \
       --cov=backend/app/services/public_library_service.py \
       --cov=backend/app/schemas/public_library.py \
       --cov-report=term-missing \
       --cov-report=html

# Coverage must be ≥ 85%
```

---

#### 3.5 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Use parameterized queries (SQLAlchemy ORM prevents SQL injection)
- [x] Validate all query parameters (use Pydantic)
- [x] Prevent enumeration attacks (same 404 for "not found" and "not public")
- [x] Limit pagination max (100 per page max to prevent resource exhaustion)
- [x] Sanitize user-generated content before returning (episode titles, descriptions)
- [ ] **NO authentication required** (public endpoints)
- [ ] **NO authorization required** (public access, but only to is_public=TRUE episodes)
- [ ] **NO secrets** in this feature
- [x] Run security scan: `bandit -r backend/app/api/v1/public_library.py backend/app/services/public_library_service.py`

**Example Secure Code**:
```python
# GOOD: Parameterized query with SQLAlchemy ORM
query = select(Episode).where(
    and_(
        Episode.is_public == True,
        Episode.status == "completed"
    )
)

# GOOD: Pydantic validation
class PublicEpisodesQueryParams(BaseModel):
    limit: int = Field(20, ge=1, le=100)  # Limit max to prevent abuse
    topic_ids: Optional[List[int]] = None

    @validator('topic_ids')
    def validate_topic_ids(cls, v):
        if v and len(v) > 20:
            raise ValueError('Maximum 20 topic IDs allowed')
        return v
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Create Feature Branch
```bash
git checkout -b feature/F026-part1-public-library-api
```

#### Step 2: Write Pydantic Schemas First (TDD Foundation)
Before writing any tests, create the Pydantic schemas that define request/response structure:

**File**: `backend/app/schemas/public_library.py`

```python
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class SortOption(str, Enum):
    RECENT = "recent"
    POPULAR = "popular"
    TRENDING = "trending"
    TOP_RATED = "top_rated"

class PublicEpisodesQueryParams(BaseModel):
    """Query parameters for listing public episodes"""
    limit: int = Field(20, ge=1, le=100, description="Results per page")
    offset: int = Field(0, ge=0, description="Pagination offset")
    cursor: Optional[str] = Field(None, max_length=500)
    topic_ids: Optional[List[int]] = None
    content_area_slug: Optional[str] = Field(None, max_length=50, regex=r'^[a-z0-9-]+$')
    min_duration: Optional[int] = Field(None, ge=0, le=999)
    max_duration: Optional[int] = Field(None, ge=0, le=999)
    published_after: Optional[datetime] = None
    published_before: Optional[datetime] = None
    sort: SortOption = Field(SortOption.RECENT)

    @validator('max_duration')
    def validate_duration_range(cls, v, values):
        if v is not None and 'min_duration' in values and values['min_duration'] is not None:
            if v < values['min_duration']:
                raise ValueError('max_duration must be >= min_duration')
        return v

    @validator('topic_ids')
    def validate_topic_ids(cls, v):
        if v is not None:
            if len(v) > 20:
                raise ValueError('Maximum 20 topic IDs allowed')
            if any(tid <= 0 for tid in v):
                raise ValueError('Topic IDs must be positive integers')
        return v

# Add other schemas: PublicEpisodeListResponse, PublicEpisodeDetailResponse, etc.
# See design doc Section 3.1 for complete schema definitions
```

#### Step 3: Write Tests (RED Phase)

Create test files and write comprehensive test cases:

**File 1**: `backend/tests/unit/api/v1/test_public_episodes.py`

Write at least 15 test cases covering:
- List endpoints with various filters
- Sort options
- Pagination
- Invalid parameters
- Get episode details (public, private, not found)
- Content areas list

**File 2**: `backend/tests/unit/services/test_public_library_service.py`

Write service layer tests covering:
- Service methods directly
- Query building logic
- Filtering logic
- Sorting logic
- Response formatting

**File 3**: `backend/tests/integration/test_public_library_api.py`

Write integration tests covering:
- End-to-end flows
- Multi-filter combinations
- Database persistence

See design doc Section 5 for complete test specifications.

Run tests: `pytest backend/tests/ -v`
Verify tests FAIL (no implementation yet)

#### Step 4: Write Service Layer (GREEN Phase)

**File**: `backend/app/services/public_library_service.py`

Implement `PublicLibraryService` class with methods:
- `list_public_episodes(params: PublicEpisodesQueryParams) -> PublicEpisodeListResponse`
- `get_episode_details(episode_id: int) -> Optional[PublicEpisodeDetailResponse]`
- `list_content_areas(active_only: bool = True) -> ContentAreaListResponse`

See design doc Section 8.1 for complete implementation reference.

Run tests: `pytest backend/tests/ -v`
Verify tests START PASSING

#### Step 5: Write API Router (GREEN Phase Continued)

**File**: `backend/app/api/v1/public_library.py`

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.core.database import get_db
from app.services.public_library_service import PublicLibraryService
from app.schemas.public_library import (
    PublicEpisodesQueryParams,
    PublicEpisodeListResponse,
    PublicEpisodeDetailResponse,
    ContentAreaListResponse
)

router = APIRouter(prefix="/public", tags=["Public Library"])

@router.get("/episodes", response_model=PublicEpisodeListResponse)
async def list_public_episodes(
    limit: int = Query(20, ge=1, le=100, description="Results per page"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    topic_ids: Optional[str] = Query(None, description="Comma-separated topic IDs"),
    content_area_slug: Optional[str] = Query(None, max_length=50),
    min_duration: Optional[int] = Query(None, ge=0, le=999),
    max_duration: Optional[int] = Query(None, ge=0, le=999),
    published_after: Optional[str] = Query(None),
    published_before: Optional[str] = Query(None),
    sort: str = Query('recent', regex='^(recent|popular|trending|top_rated)$'),
    db: AsyncSession = Depends(get_db)
):
    """List all public podcast episodes with filtering, sorting, and pagination."""
    # Parse topic_ids, build params, call service
    # See design doc Section 8.1 for complete implementation
    pass

# Add other endpoints...
```

**Register router** in `backend/app/main.py`:
```python
from app.api.v1 import public_library

app.include_router(public_library.router, prefix="/api/v1")
```

Run tests: `pytest backend/tests/ -v`
Verify ALL tests PASS

#### Step 6: Refactor (BLUE Phase)
- Improve code structure
- Add comprehensive error handling
- Add docstrings
- Extract helper functions
- Optimize database queries

Run tests again: `pytest backend/tests/ -v`
Verify tests still PASS

#### Step 7: Verify Coverage
```bash
pytest backend/tests/unit/api/v1/test_public_episodes.py \
       backend/tests/unit/services/test_public_library_service.py \
       backend/tests/integration/test_public_library_api.py \
       --cov=backend/app/api/v1/public_library.py \
       --cov=backend/app/services/public_library_service.py \
       --cov=backend/app/schemas/public_library.py \
       --cov-report=term-missing \
       --cov-report=html

# Must show ≥ 85% coverage
```

#### Step 8: Run Linting & Type Checking
```bash
ruff check backend/app/api/v1/public_library.py \
           backend/app/services/public_library_service.py \
           backend/app/schemas/public_library.py

mypy backend/app/api/v1/public_library.py \
     backend/app/services/public_library_service.py \
     backend/app/schemas/public_library.py
```

#### Step 9: Run Security Scan
```bash
bandit -r backend/app/api/v1/public_library.py \
         backend/app/services/public_library_service.py
# Must show no HIGH or CRITICAL issues
```

#### Step 10: Update Documentation

**Update `docs/api-design.md`**:
Add new endpoints section (see design doc Section 3.3 for content to add):
```markdown
### Public Library Endpoints

#### GET /api/v1/public/episodes
[Full documentation from design doc]

#### GET /api/v1/public/episodes/{episode_id}
[Full documentation from design doc]

#### GET /api/v1/public/content-areas
[Full documentation from design doc]
```

**NO changes needed** for:
- `docs/db_datamodel.md` (no database changes)
- `CLAUDE.md` (no new patterns introduced)

#### Step 11: Manual Testing with Swagger UI

Start the backend server and test endpoints manually:
```bash
cd backend
uvicorn app.main:app --reload

# Open browser: http://localhost:8000/docs
# Test each endpoint manually via Swagger UI:
# - GET /api/v1/public/episodes (no auth required)
# - GET /api/v1/public/episodes/{id}
# - GET /api/v1/public/content-areas
```

#### Step 12: Commit Code
```bash
git add .
git commit -m "Implement F026-Part1: Public Library Backend API

- Add GET /api/v1/public/episodes endpoint (list, filter, sort, paginate)
- Add GET /api/v1/public/episodes/{id} endpoint (episode details)
- Add GET /api/v1/public/content-areas endpoint (filtering options)
- Add PublicLibraryService with business logic
- Add Pydantic schemas for request/response validation
- Add 85%+ test coverage (unit + integration tests)
- Update docs/api-design.md with new endpoints
- No database migration needed (uses existing schema)

Related: F026 (Public Library Browsing Page)
Depends On: F025 (episodes.is_public column)
Blocks: F026-Part2 (Frontend UI)"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards
- **Type hints required**: All function parameters and return types
- **Async/await**: Use async functions for database operations
- **Error handling**: Use try/except, raise specific exceptions (HTTPException)
- **Logging**: Use structlog for all logging (optional for this feature, but recommended)
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Docstrings**: Google-style docstrings for all public functions

**Example**:
```python
async def list_public_episodes(
    self,
    params: PublicEpisodesQueryParams
) -> PublicEpisodeListResponse:
    """
    List public episodes with filtering, sorting, and pagination.

    Args:
        params: Query parameters (filters, sort, pagination)

    Returns:
        PublicEpisodeListResponse with episodes and pagination metadata

    Raises:
        ValidationError: If query parameters are invalid
    """
    # Implementation
```

#### Database Query Standards
- Use SQLAlchemy ORM (prevent SQL injection)
- Use async session (`AsyncSession`)
- Use `select()` construct, not raw SQL
- Eager load relationships (joinedload, selectinload) to avoid N+1 queries
- Add indexes for performance (document if missing)

**Example**:
```python
# GOOD: Single query with eager loading
query = select(Episode).where(
    and_(
        Episode.is_public == True,
        Episode.status == 'completed'
    )
).options(
    joinedload(Episode.podcast).joinedload(Podcast.user),
    selectinload(Episode.topics)
).order_by(desc(Episode.published_date))

result = await self.db.execute(query)
episodes = result.unique().scalars().all()

# BAD: N+1 query problem
episodes = await self.db.execute(select(Episode))
for episode in episodes:
    podcast = await self.db.get(Podcast, episode.podcast_id)  # N+1!
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Hardcode values that should be config
- Use string interpolation for SQL queries (use SQLAlchemy ORM)
- Commit secrets or API keys (not applicable here)
- Skip database migrations for schema changes (N/A - no schema changes)
- Create endpoints without documenting in `docs/api-design.md`
- Modify database without updating `docs/db_datamodel.md` (N/A - no DB changes)
- Create endpoints with authentication (this is a **public** endpoint feature)
- Return private episodes via public endpoints (CRITICAL security issue)

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F026-Part1-implementation-report.md`
**Template**: Use `docs/reports/template/Implementation-Report-Template.md`

**Report Must Include**:
- What was implemented (summary):
  - 3 API endpoints (list, details, content areas)
  - PublicLibraryService with business logic
  - Pydantic schemas for validation
  - 85%+ test coverage
- Files created:
  - `backend/app/api/v1/public_library.py`
  - `backend/app/services/public_library_service.py`
  - `backend/app/schemas/public_library.py`
  - `backend/tests/unit/api/v1/test_public_episodes.py`
  - `backend/tests/unit/services/test_public_library_service.py`
  - `backend/tests/integration/test_public_library_api.py`
- Files modified:
  - `backend/app/main.py` (register router)
  - `docs/api-design.md` (add new endpoints)
- Database changes made: **NONE** (uses existing schema)
- API endpoints added: 3 (see design doc Section 3.1)
- Test coverage achieved: X% (must be ≥ 85%)
- Any decisions made during implementation
- Any blockers or challenges encountered
- Deviations from design document (if any)
- Verification that recommended indexes exist (or document if missing)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - `backend/app/api/v1/public_library.py` - API router (new)
   - `backend/app/services/public_library_service.py` - Service layer (new)
   - `backend/app/schemas/public_library.py` - Pydantic schemas (new)
   - `backend/app/main.py` - Updated to register router (modified)
   - All test files (new)
   - **NO database migration** (not needed)
   - **NO seed data** (not needed)

2. **Documentation Updates**:
   - **NO update to** `docs/db_datamodel.md` (no DB changes)
   - Updated `docs/api-design.md` (add new endpoints)
   - **NO update to** `CLAUDE.md` (no new patterns)

3. **Implementation Report**:
   - File: `docs/reports/F026-Part1-implementation-report.md`
   - Documents what was built and decisions made

4. **Verification Results**:
   - Test results: `pytest --cov` output showing ≥ 85% coverage
   - Linting results: `ruff check` output (no errors)
   - Type check results: `mypy` output (no errors)
   - Security scan: `bandit` output (no HIGH/CRITICAL issues)
   - Manual testing: Screenshots/logs from Swagger UI testing

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate)
✅ **Test coverage ≥ 85%** for new code
✅ **No linting errors** (ruff, mypy clean)
✅ **No security issues** (bandit clean, no HIGH/CRITICAL)
✅ **Database migration works** - N/A (no migration needed)
✅ **API endpoints documented** in `docs/api-design.md`
✅ **Seed data created** - N/A (no seed data needed)
✅ **Implementation report complete**
✅ **Manual testing successful** (Swagger UI)
✅ **Public endpoints only return public episodes** (is_public=TRUE)
✅ **Private episodes return 404** (security verification)
✅ **Pagination, filtering, sorting work correctly**
✅ **Query parameters validated** (Pydantic)

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Document the blocker** in implementation report
2. **Describe what you tried** to resolve it
3. **Ask specific questions** about the blocker
4. **Do not leave broken code** - ensure tests pass for what IS implemented
5. **Mark incomplete parts clearly** in the report

**Common Potential Blockers**:
- **Missing `episodes.is_public` column**: Verify F025 was implemented. If not, document blocker.
- **N+1 query performance**: Use `joinedload()` and `selectinload()` for relationships.
- **Pagination complexity**: Start with offset/limit, cursor can be added later.
- **Test data factories**: Use existing test fixtures or create minimal factories.

---

## Summary

**Your Task**: Implement F026-Part1 backend API following TDD (RED-GREEN-REFACTOR)

**What You're Building**:
- 3 public API endpoints for browsing episodes
- Service layer with filtering, sorting, pagination
- Comprehensive test suite (85%+ coverage)
- API documentation updates

**Critical Requirements**:
- ✅ Tests before code (TDD)
- ✅ 85%+ test coverage
- ✅ **NO** database migration (uses existing schema)
- ✅ API documentation in `docs/api-design.md`
- ✅ **NO** seed data needed
- ✅ Security: Public endpoints only return is_public=TRUE episodes
- ✅ Implementation report
- ✅ Public endpoints (no authentication required)

**Success = All tests pass + 85%+ coverage + API documented + Public endpoints secure**

**Next Step After Part 1**: Part 2 (Frontend UI) will be implemented once Part 1 is complete and reviewed.

Good luck! 🚀

---

**Prompt End**
