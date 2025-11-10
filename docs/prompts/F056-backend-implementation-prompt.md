# Implementation Prompt: F056 - Recent Episodes Module (Backend)

**Feature ID**: F056
**Design Document**: `docs/design/F056-Recent-Episodes-Backend.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-10

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: Recent Episodes Module (Backend)
**Design Document**: `docs/design/F056-Recent-Episodes-Backend.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F056-Recent-Episodes-Backend.md`

**Required Reading**:
- [x] Design document (every section)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [x] `docs/db_datamodel.md` (database schema reference)
- [x] `docs/api-design.md` (API standards)

**Verify Understanding**:
- Feature adds 3 new API endpoints for episodes
- Feature adds 1 new database table (episode_status_mappings)
- Feature requires seed data for 11 status mappings
- Feature enhances existing EpisodeService with new methods
- All queries must use JOINs (no N+1 queries)

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First
```python
# Example: Write test BEFORE implementation
@pytest.mark.asyncio
async def test_get_recent_episodes_returns_user_episodes(db_session, sample_user, sample_podcasts):
    """Test that recent episodes returns only user's episodes"""
    # Arrange
    service = EpisodeService(db_session)
    user_id = sample_user.user_id

    # Act
    result = await service.get_recent_episodes(user_id, limit=5)

    # Assert
    assert len(result["items"]) <= 5
    assert result["total"] >= 0
    # Test fails - method doesn't exist yet
```

#### 🟢 GREEN Phase: Write Minimal Code to Pass
```python
# Minimal implementation
async def get_recent_episodes(self, user_id: int, limit: int = 5) -> Dict:
    return {"total": 0, "items": []}
```

#### 🔵 REFACTOR Phase: Improve Code Quality
```python
# Full implementation with JOIN, error handling, etc.
async def get_recent_episodes(self, user_id: int, limit: int = 5) -> Dict:
    # Real implementation with SQL JOIN
    # Tests still pass
```

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Create Alembic migration: `2025_11_10_1800_f056_add_episode_status_mappings.py`
  - Complete `upgrade()` function (CREATE TABLE episode_status_mappings)
  - Complete `downgrade()` function (DROP TABLE episode_status_mappings)
- [x] Test migration: `alembic upgrade head`
- [x] Test rollback: `alembic downgrade -1`
- [x] Update `docs/db_datamodel.md`:
  - Update table count (42 → 43)
  - Add episode_status_mappings table documentation
  - Include all fields, indexes, constraints
- [x] Create seed data: `database/seed/F056_seed.sql`
  - Insert 11 status mappings (from design doc Section 4.1)
  - Make it idempotent (ON CONFLICT DO UPDATE)
  - Test manually: `psql -d podforger < database/seed/F056_seed.sql`

**VERIFICATION**:
```bash
# Test migration
cd backend
alembic upgrade head
alembic current  # Should show new migration

# Test rollback
alembic downgrade -1
alembic current  # Should show previous migration

# Re-apply
alembic upgrade head

# Test seed data
psql -d podforger < database/seed/F056_seed.sql
psql -d podforger -c "SELECT * FROM episode_status_mappings;"  # Should show 11 rows
```

---

#### 3.2 API Endpoint Alignment Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Implement 3 new endpoints in `backend/app/api/v1/episodes.py`:
  - GET `/api/v1/episodes/recent` (query param: limit)
  - GET `/api/v1/episodes` (query params: page, per_page, podcast_id, status, date_from, date_to)
  - GET `/api/v1/podcasts/count` (no params)
- [x] Ensure URLs match frontend exactly (already aligned in design)
- [x] Document endpoints in `docs/api-design.md` (Section 3.3 of design doc)
- [x] Use Pydantic schemas for request validation
- [x] Use Pydantic schemas for response serialization

**VERIFICATION**:
```bash
# Search for new endpoints
rg "@router\.get.*episodes/recent" backend/
rg "@router\.get.*episodes\?" backend/
rg "@router\.get.*podcasts/count" backend/

# Verify docs updated
git diff docs/api-design.md
```

---

#### 3.3 Seed Data Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Create `database/seed/F056_seed.sql`
- [x] Use idempotent pattern (ON CONFLICT DO UPDATE)
- [x] Insert all 11 status mappings from design doc Section 4.1
- [x] Test seed file twice to verify idempotency

**Seed File Content** (from design doc):
```sql
-- Copy the exact SQL from design doc Section 4.1
-- Includes all 11 statuses: pending, script_generation, audio_generation, etc.
```

---

#### 3.4 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Achieve ≥ 85% test coverage
- [x] Write 18+ unit tests (see design doc Section 5.1)
- [x] Write 8+ integration tests (see design doc Section 5.2)
- [x] Test happy paths
- [x] Test error cases (invalid input, authentication failure)
- [x] Test edge cases (empty results, pagination boundaries)
- [x] No skipped tests

**VERIFICATION**:
```bash
# Run tests with coverage
cd backend
pytest --cov=app --cov-report=term-missing --cov-report=html

# Coverage must be ≥ 85%
```

---

#### 3.5 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Use parameterized queries (SQLAlchemy - automatic)
- [x] Validate all input via Pydantic schemas
- [x] Verify JWT authentication on all endpoints
- [x] Verify authorization (user can only see own episodes)
- [x] No hardcoded secrets
- [x] Run security scan: `bandit -r backend/app/`

**Security Patterns**:
```python
# GOOD: Parameterized query via SQLAlchemy
result = await session.execute(
    select(Episode)
    .join(Podcast)
    .where(Podcast.user_id == user_id)
)

# GOOD: Input validation via Pydantic
class EpisodeListQueryParams(BaseModel):
    page: int = Field(1, ge=1)
    per_page: int = Field(20, ge=1, le=100)
    date_from: Optional[str] = Field(None, regex=r'^\d{4}-\d{2}-\d{2}$')

# GOOD: Authorization check
has_access = await service.check_podcast_access(user_id, podcast_id, role="viewer")
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Create Feature Branch
```bash
git checkout -b feature/F056-recent-episodes-backend
```

#### Step 2: Create Database Migration (RED Phase)
```bash
# Generate migration
cd backend
alembic revision -m "F056: Add episode_status_mappings table"

# Edit migration file
# Location: backend/alembic/versions/2025_11_10_XXXX_f056_add_episode_status_mappings.py

# Write upgrade() - CREATE TABLE episode_status_mappings
# Write downgrade() - DROP TABLE episode_status_mappings
```

**Migration Template**:
```python
def upgrade() -> None:
    op.execute("""
    CREATE TABLE episode_status_mappings (
        mapping_id SERIAL PRIMARY KEY,
        db_status VARCHAR(50) NOT NULL UNIQUE,
        display_status VARCHAR(50) NOT NULL,
        description TEXT,
        icon VARCHAR(50),
        color VARCHAR(50),
        created_date TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
        updated_date TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
    );

    CREATE INDEX idx_episode_status_mappings_db_status
    ON episode_status_mappings(db_status);
    """)

def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS idx_episode_status_mappings_db_status;")
    op.execute("DROP TABLE IF EXISTS episode_status_mappings;")
```

#### Step 3: Test Migration
```bash
# Apply migration
alembic upgrade head

# Verify table exists
psql -d podforger -c "\d episode_status_mappings"

# Test rollback
alembic downgrade -1

# Re-apply
alembic upgrade head
```

#### Step 4: Create Seed Data
```bash
# Create file: database/seed/F056_seed.sql
# Copy SQL from design doc Section 4.1

# Test seed data
psql -d podforger < database/seed/F056_seed.sql

# Verify data
psql -d podforger -c "SELECT * FROM episode_status_mappings ORDER BY mapping_id;"

# Test idempotency (run again)
psql -d podforger < database/seed/F056_seed.sql
```

#### Step 5: Write Tests for Models (RED Phase)
```bash
# Create test file
touch backend/tests/unit/test_episode_status_mapping_model.py
```

**Test Example**:
```python
@pytest.mark.asyncio
async def test_episode_status_mapping_creation(db_session):
    """Test creating episode status mapping"""
    mapping = EpisodeStatusMapping(
        db_status='completed',
        display_status='Completed',
        icon='CheckCircle',
        color='#10B981'
    )

    db_session.add(mapping)
    await db_session.commit()

    assert mapping.mapping_id is not None
    assert mapping.db_status == 'completed'
```

#### Step 6: Create Model (GREEN Phase)
```bash
# Create file: backend/app/models/episode_status_mapping.py
```

**Model Implementation**:
```python
from sqlalchemy import Column, Integer, String, Text, TIMESTAMP
from sqlalchemy.sql import func
from app.core.database import Base

class EpisodeStatusMapping(Base):
    __tablename__ = 'episode_status_mappings'

    mapping_id = Column(Integer, primary_key=True)
    db_status = Column(String(50), nullable=False, unique=True)
    display_status = Column(String(50), nullable=False)
    description = Column(Text, nullable=True)
    icon = Column(String(50), nullable=True)
    color = Column(String(50), nullable=True)
    created_date = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_date = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
```

#### Step 7: Write Tests for Service (RED Phase)
```bash
# Create test file
touch backend/tests/unit/test_episode_service_recent.py
```

**Test Examples** (write ALL 18 tests from design doc Section 5.1):
```python
@pytest.mark.asyncio
async def test_get_recent_episodes_returns_user_episodes(db_session, sample_user, sample_podcasts, sample_episodes):
    """Test recent episodes with podcast info"""
    service = EpisodeService(db_session)

    result = await service.get_recent_episodes(sample_user.user_id, limit=5)

    assert len(result["items"]) <= 5
    for episode in result["items"]:
        assert episode["podcast_title"] is not None
        assert episode["display_status"] is not None

@pytest.mark.asyncio
async def test_get_recent_episodes_includes_status_mapping(db_session, sample_user, sample_episodes):
    """Test status mapping included"""
    service = EpisodeService(db_session)

    result = await service.get_recent_episodes(sample_user.user_id, limit=5)

    for episode in result["items"]:
        assert episode["status_icon"] is not None or episode["status"] == 'unknown'
        assert episode["status_color"] is not None or episode["status"] == 'unknown'

# ... write remaining 16 tests
```

#### Step 8: Implement Service Methods (GREEN Phase)
```bash
# Modify file: backend/app/services/episode_service.py
```

**Service Implementation** (from design doc Section 8.1):
```python
async def get_recent_episodes(
    self,
    user_id: int,
    limit: int = 5
) -> Dict:
    """Get recent episodes for user across all podcasts"""

    # Build query with JOINs (single query, no N+1)
    query = (
        select(
            Episode,
            Podcast.title.label('podcast_title'),
            Podcast.podcast_id.label('podcast_id'),
            Podcast.cover_image,
            EpisodeStatusMapping.display_status,
            EpisodeStatusMapping.icon.label('status_icon'),
            EpisodeStatusMapping.color.label('status_color')
        )
        .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
        .outerjoin(
            EpisodeStatusMapping,
            Episode.status == EpisodeStatusMapping.db_status
        )
        .where(Podcast.user_id == user_id)
        .order_by(Episode.created_date.desc())
        .limit(limit)
    )

    result = await self.db.execute(query)
    rows = result.all()

    # Count total
    count_query = (
        select(func.count(Episode.episode_id))
        .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
        .where(Podcast.user_id == user_id)
    )
    total_result = await self.db.execute(count_query)
    total = total_result.scalar()

    # Build response
    items = []
    for row in rows:
        episode, podcast_title, podcast_id, cover_image, display_status, icon, color = row

        podcast_cover_url = f"/api/v1/podcasts/{podcast_id}/cover" if cover_image else None

        items.append({
            'episode_id': episode.episode_id,
            'podcast_id': podcast_id,
            'podcast_title': podcast_title,
            'podcast_cover_url': podcast_cover_url,
            'episode_number': episode.episode_number,
            'title': episode.title,
            'description': episode.description,
            'status': episode.status,
            'display_status': display_status or episode.status,
            'status_icon': icon,
            'status_color': color,
            'audio_file_path': episode.audio_file_path,
            'audio_duration_seconds': episode.audio_duration_seconds,
            'total_cost_usd': float(episode.total_cost_usd),
            'created_date': episode.created_date.isoformat(),
            'completed_date': episode.completed_date.isoformat() if episode.completed_date else None,
            'published_date': episode.published_date.isoformat() if episode.published_date else None
        })

    return {
        'total': total,
        'items': items
    }

# Implement get_all_episodes_filtered() similarly
# Implement get_podcast_count() for podcasts service
```

#### Step 9: Write API Endpoint Tests (RED Phase)
```bash
# Create integration test file
touch backend/tests/integration/test_episodes_api_recent.py
```

**Integration Test Examples**:
```python
@pytest.mark.asyncio
async def test_get_recent_episodes_endpoint(client, auth_headers, sample_user, sample_episodes):
    """Test GET /api/v1/episodes/recent endpoint"""
    response = await client.get(
        "/api/v1/episodes/recent?limit=5",
        headers=auth_headers
    )

    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "items" in data
    assert len(data["items"]) <= 5

@pytest.mark.asyncio
async def test_get_recent_episodes_requires_auth(client):
    """Test authentication required"""
    response = await client.get("/api/v1/episodes/recent")

    assert response.status_code == 401
```

#### Step 10: Implement API Endpoints (GREEN Phase)
```bash
# Modify file: backend/app/api/v1/episodes.py
```

**API Implementation**:
```python
@router.get(
    "/recent",
    response_model=RecentEpisodesResponse,
    summary="Get recent episodes",
    description="Get recent episodes for authenticated user across all podcasts"
)
async def get_recent_episodes(
    limit: int = Query(5, ge=1, le=100, description="Number of episodes to return"),
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
) -> RecentEpisodesResponse:
    """Get recent episodes for user"""

    service = EpisodeService(db)
    result = await service.get_recent_episodes(user_id, limit=limit)

    return RecentEpisodesResponse(**result)

# Implement GET /api/v1/episodes endpoint similarly
# Implement GET /api/v1/podcasts/count endpoint
```

#### Step 11: Run All Tests (REFACTOR Phase)
```bash
# Run all tests
cd backend
pytest -v

# Check coverage
pytest --cov=app --cov-report=term-missing

# Must show ≥ 85% coverage
```

#### Step 12: Run Linting & Type Checking
```bash
# Linting
ruff check backend/app/

# Type checking
mypy backend/app/
```

#### Step 13: Run Security Scan
```bash
# Security scan
bandit -r backend/app/

# Must show no HIGH or CRITICAL issues
```

#### Step 14: Update Documentation
```bash
# Update docs/db_datamodel.md
# - Change table count: 42 → 43
# - Add episode_status_mappings section (copy from design doc Section 2.3)

# Update docs/api-design.md
# - Add endpoints section (copy from design doc Section 3.3)

# Verify updates
git diff docs/db_datamodel.md
git diff docs/api-design.md
```

#### Step 15: Commit Changes
```bash
git add .
git commit -m "Implement F056: Recent Episodes Module (Backend)

- Add episode_status_mappings table via Alembic migration
- Add seed data for 11 status mappings
- Implement EpisodeService.get_recent_episodes() method
- Implement EpisodeService.get_all_episodes_filtered() method
- Add GET /api/v1/episodes/recent endpoint
- Add GET /api/v1/episodes endpoint with filtering
- Add GET /api/v1/podcasts/count endpoint
- Add 18 unit tests with 85%+ coverage
- Add 8 integration tests
- Update docs/db_datamodel.md (table count + new table)
- Update docs/api-design.md (3 new endpoints)"
```

#### Step 16: Generate Implementation Report
```bash
# Create report file
touch docs/reports/F056-backend-implementation-report.md
```

**Report Content**:
```markdown
# Implementation Report: F056 - Recent Episodes Module (Backend)

**Feature ID**: F056
**Date**: 2025-11-10
**Implemented By**: AI Developer Agent

## Summary

Successfully implemented Recent Episodes Module backend following TDD.

## Files Created
- backend/app/models/episode_status_mapping.py
- backend/tests/unit/test_episode_status_mapping_model.py
- backend/tests/unit/test_episode_service_recent.py
- backend/tests/integration/test_episodes_api_recent.py
- database/seed/F056_seed.sql
- backend/alembic/versions/2025_11_10_XXXX_f056_add_episode_status_mappings.py

## Files Modified
- backend/app/services/episode_service.py (added 3 methods)
- backend/app/api/v1/episodes.py (added 2 endpoints)
- backend/app/api/v1/podcasts.py (added 1 endpoint)
- backend/app/schemas/episode.py (added 2 schemas)
- docs/db_datamodel.md (added episode_status_mappings)
- docs/api-design.md (added 3 endpoints)

## Test Coverage
- Total Tests: 26 (18 unit + 8 integration)
- Coverage: 87%
- All Tests Passing: Yes

## Migration Status
- Migration Created: Yes
- Migration Tested: Yes (upgrade + downgrade)
- Seed Data Created: Yes
- Seed Data Tested: Yes (idempotent)

## Decisions Made
1. Used LEFT JOIN for status mappings to handle unknown statuses gracefully
2. Generated podcast cover URL dynamically based on cover_image presence
3. Used single query with JOINs to avoid N+1 queries
4. Implemented caching in StatusMappingService for performance

## Blockers/Challenges
None

## Deviations from Design
None - implemented exactly as designed
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards
- **Type hints required**: All function parameters and return types
- **Async/await**: Use async functions for database operations
- **Error handling**: Use try/except, raise specific exceptions
- **Logging**: Use structlog for all logging
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Docstrings**: Google-style docstrings for all public functions

**Example**:
```python
async def get_recent_episodes(
    self,
    user_id: int,
    limit: int = 5
) -> Dict:
    """
    Get recent episodes for user across all their podcasts.

    Args:
        user_id: User ID from JWT token
        limit: Maximum number of episodes to return

    Returns:
        Dict with 'total' count and 'items' list

    Raises:
        ValueError: If user_id invalid

    Example:
        >>> episodes = await service.get_recent_episodes(123, limit=5)
        >>> print(episodes['total'])
        42
    """
    # Implementation
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Use string interpolation for SQL queries
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Hardcode values that should be in seed data
- Create N+1 queries (use JOINs instead)
- Skip database migration for schema changes
- Modify database without updating docs/db_datamodel.md
- Create endpoints without documenting in docs/api-design.md

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F056-backend-implementation-report.md`
**Template**: See Step 16 above

**Report Must Include**:
- Summary of what was implemented
- Files created/modified
- Database changes made
- API endpoints added
- Test coverage achieved
- Migration status
- Decisions made during implementation
- Blockers/challenges encountered
- Deviations from design (if any)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - All implementation files
   - All test files
   - Database migration
   - Seed data file

2. **Documentation Updates**:
   - Updated `docs/db_datamodel.md`
   - Updated `docs/api-design.md`

3. **Implementation Report**:
   - File: `docs/reports/F056-backend-implementation-report.md`

4. **Verification Results**:
   - Test results: `pytest --cov` output
   - Linting results: `ruff check` output
   - Security scan: `bandit` output
   - Migration test results

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (26+ tests, 100% pass rate)
✅ **Test coverage ≥ 85%**
✅ **No linting errors** (ruff clean)
✅ **No type errors** (mypy clean)
✅ **No security issues** (bandit clean)
✅ **Migration works** (upgrade + downgrade tested)
✅ **Seed data works** (idempotent, tested)
✅ **API endpoints documented**
✅ **DB schema documented**
✅ **Implementation report complete**

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Document the blocker** in implementation report
2. **Describe what you tried** to resolve it
3. **Ask specific questions** about the blocker
4. **Do not leave broken code** - ensure tests pass for what IS implemented
5. **Mark incomplete parts clearly** in the report

---

## Summary

**Your Task**: Implement F056 Backend following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Tests before code (TDD)
- ✅ 85%+ test coverage (26+ tests)
- ✅ Database migration + seed data
- ✅ Update docs/db_datamodel.md
- ✅ Update docs/api-design.md
- ✅ No N+1 queries (use JOINs)
- ✅ Security best practices
- ✅ Implementation report

**Success = All tests pass + All checklists complete**

Good luck! 🚀

---

**Prompt End**
