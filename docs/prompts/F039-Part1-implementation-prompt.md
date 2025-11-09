# Implementation Prompt: F039-Part1 - Trending/Popular Algorithm - Backend Implementation

**Feature ID**: F039-Part1
**Design Document**: `docs/design/F039-Part1-Backend-Algorithm-Database.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09
**Estimated Effort**: 2-3 days
**Test Coverage Target**: 85%+

---

## Mission

You are an **AI Developer Agent** tasked with implementing the backend infrastructure for PodForger's trending and popularity algorithm.

**Feature**: Trending/Popular Algorithm - Backend Algorithm & Database Implementation
**Design Document**: `docs/design/F039-Part1-Backend-Algorithm-Database.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F039-Part1-Backend-Algorithm-Database.md`

**Required Reading**:
- [x] Design document (every section - **CRITICAL**: Read entire doc before coding)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [x] `docs/db_datamodel.md` (database schema reference)
- [x] `docs/api-design.md` (API design standards)
- [x] `docs/design/Future_Enhancements_Phase3_overview.md` (F039 functional requirements)

**Verify Understanding**:
- What is the trending algorithm trying to achieve?
- What are the configurable weights and what do they control?
- How often are materialized views refreshed?
- What are the 5 API endpoints being implemented?
- What are the critical acceptance criteria?

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code.

#### Example TDD Workflow for Trending Score Calculation

**🔴 RED Phase: Write Failing Test**
```python
# backend/tests/unit/services/test_trending_score_service.py
import pytest
from app.services.trending_score_service import TrendingScoreService

class TestTrendingScoreCalculation:
    @pytest.mark.asyncio
    async def test_trending_score_with_default_weights(self, test_db):
        """Test trending score calculation uses default weights from config"""
        # Arrange: Create test data
        podcast = await create_test_podcast(test_db, title="Tech News")
        episode = await create_test_episode(
            test_db,
            podcast_id=podcast.podcast_id,
            published_date=datetime.utcnow() - timedelta(days=1)  # Recent
        )

        # Simulate engagement metrics
        await create_listen_history(test_db, episode_id=episode.episode_id, count=100)
        await create_likes(test_db, episode_id=episode.episode_id, count=50)

        # Act: Calculate trending score
        service = TrendingScoreService(test_db)
        score = await service.calculate_trending_score(episode.episode_id)

        # Assert: Score should be calculated correctly
        # Expected: (100 * 1.0) + (50 * 2.0) + 10 (recency bonus) = 210
        assert score == pytest.approx(210.0, rel=0.01)
```

**Run test**: `pytest backend/tests/unit/services/test_trending_score_service.py -v`

**Expected**: Test fails because `TrendingScoreService` doesn't exist yet.

---

**🟢 GREEN Phase: Minimal Implementation**
```python
# backend/app/services/trending_score_service.py
class TrendingScoreService:
    def __init__(self, db):
        self.db = db

    async def calculate_trending_score(self, episode_id: int) -> float:
        # Minimal implementation to pass test
        return 210.0  # Hardcoded for now
```

**Run test**: `pytest backend/tests/unit/services/test_trending_score_service.py -v`

**Expected**: Test passes with minimal implementation.

---

**🔵 REFACTOR Phase: Real Implementation**
```python
# backend/app/services/trending_score_service.py
class TrendingScoreService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def calculate_trending_score(self, episode_id: int) -> float:
        """
        Calculate trending score for an episode using configurable weights.

        Formula:
            (listens_7d * weight_listens_7d) +
            (likes_7d * weight_likes_7d) +
            (subscriptions_7d * weight_subscriptions_7d) +
            (avg_rating * rating_count * weight_rating_quality) +
            recency_bonus (if published ≤ 3 days)

        Args:
            episode_id: Episode identifier

        Returns:
            Calculated trending score
        """
        # Fetch algorithm weights from config
        weights = await self._get_algorithm_weights()

        # Fetch engagement metrics
        metrics = await self._get_engagement_metrics(episode_id)

        # Calculate score
        score = (
            metrics['listens_7d'] * weights['weight_listens_7d'] +
            metrics['likes_7d'] * weights['weight_likes_7d'] +
            metrics['subscriptions_7d'] * weights['weight_subscriptions_7d'] +
            metrics['avg_rating'] * metrics['rating_count'] * weights['weight_rating_quality']
        )

        # Add recency bonus
        if metrics['days_since_published'] <= 3:
            score += weights['recency_bonus']

        return score

    async def _get_algorithm_weights(self) -> dict:
        """Fetch algorithm weights from trending_algorithm_config table"""
        # Implementation details...

    async def _get_engagement_metrics(self, episode_id: int) -> dict:
        """Fetch engagement metrics for episode"""
        # Implementation details...
```

**Run test**: `pytest backend/tests/unit/services/test_trending_score_service.py -v`

**Expected**: Test still passes with real implementation.

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️ **CRITICAL**

This feature modifies database schema with materialized views.

**REQUIRED ACTIONS**:
- [ ] Create Alembic migration: `2025_11_09_1400_f039_part1_trending_algorithm.py`
  - Location: `backend/alembic/versions/`
  - Complete `upgrade()` function (create table + materialized views + indexes + seed data)
  - Complete `downgrade()` function (drop views + drop table)
- [ ] Test migration: `alembic upgrade head` (no errors)
- [ ] Test rollback: `alembic downgrade -1` (successful)
- [ ] Verify materialized views created: `psql -c "\d trending_episodes"`
- [ ] Verify indexes created: `psql -c "\d+ trending_episodes"`
- [ ] Update `docs/db_datamodel.md`:
  - Add new section "Materialized Views" after "Topics & Research Tables"
  - Document `trending_episodes` view (all fields, indexes)
  - Document `popular_podcasts` view (all fields, indexes)
  - Document `trending_algorithm_config` table
  - Update table count in header (add 1 new table)
- [ ] Verify no seed data SQL file needed (seed data in migration)

**Auto-Fail Criteria**:
- ❌ Migration exists but `docs/db_datamodel.md` NOT updated
- ❌ Migration missing `downgrade()` function
- ❌ Materialized views cannot be refreshed concurrently
- ❌ Algorithm config table missing seed data

---

#### 3.2 API Endpoint Alignment Checklist ⚠️ **CRITICAL**

This feature adds 5 new API endpoints.

**REQUIRED ACTIONS**:
- [ ] Implement all 5 endpoints in `backend/app/api/v1/trending.py`:
  - GET `/api/v1/public/trending/episodes`
  - GET `/api/v1/public/popular/podcasts`
  - GET `/api/v1/admin/trending/config`
  - PATCH `/api/v1/admin/trending/config/{parameter_name}`
  - POST `/api/v1/admin/trending/refresh`
- [ ] Register router in `backend/app/main.py`:
  ```python
  from app.api.v1.trending import router as trending_router
  app.include_router(trending_router)
  ```
- [ ] Update `docs/api-design.md`:
  - Add new section "Trending & Discovery APIs"
  - Document all 5 endpoints (request/response schemas, auth requirements)
  - Include example requests and responses
- [ ] Verify with `curl` or Postman:
  ```bash
  curl http://localhost:8000/api/v1/public/trending/episodes?limit=10
  ```

**Auto-Fail Criteria**:
- ❌ Endpoint implemented but NOT documented in `docs/api-design.md`
- ❌ Request/response schemas don't match design doc
- ❌ Admin endpoints don't require authentication
- ❌ Endpoints return different status codes than design doc

---

#### 3.3 TDD Compliance Checklist ⚠️ **CRITICAL**

**REQUIRED ACTIONS**:
- [ ] Write tests BEFORE implementation (RED-GREEN-REFACTOR)
- [ ] Test coverage ≥ 85% for all new code:
  ```bash
  pytest --cov=backend/app/services/trending_score_service --cov-report=term-missing
  pytest --cov=backend/app/services/algorithm_config_service --cov-report=term-missing
  pytest --cov=backend/app/api/v1/trending --cov-report=term-missing
  ```
- [ ] All tests pass: `pytest backend/tests/ -v`
- [ ] No skipped tests in production code

**Test Files to Create** (see design doc Section 5 for complete test list):
1. `backend/tests/unit/services/test_trending_score_service.py` (15+ tests)
2. `backend/tests/unit/services/test_algorithm_config_service.py` (10+ tests)
3. `backend/tests/integration/api/test_trending_api.py` (20+ tests)
4. `backend/tests/integration/test_trending_algorithm_accuracy.py` (10+ tests)
5. `backend/tests/performance/test_trending_query_performance.py` (5+ tests)

**Auto-Fail Criteria**:
- ❌ Test coverage < 85%
- ❌ Any tests failing
- ❌ Critical code paths not tested
- ❌ No tests for error handling

---

### 4. Implementation Sequence (Step-by-Step)

Follow this exact sequence:

#### Step 1: Database Migration (TDD: Write migration test first)

1. **Test migration** (create test to verify tables exist after migration):
   ```python
   # backend/tests/integration/test_migrations.py
   def test_f039_part1_migration_creates_tables():
       """Test that F039 Part1 migration creates all required objects"""
       # Run migration
       alembic_upgrade_head()

       # Verify table exists
       result = db.execute("SELECT COUNT(*) FROM trending_algorithm_config")
       assert result.scalar() == 9  # 9 seed parameters

       # Verify materialized view exists
       result = db.execute("SELECT * FROM trending_episodes LIMIT 1")
       assert result is not None
   ```

2. **Create migration** following design doc Section 2.4:
   - File: `backend/alembic/versions/2025_11_09_1400_f039_part1_trending_algorithm.py`
   - Copy complete migration code from design doc
   - Update `down_revision` to previous migration

3. **Run migration**:
   ```bash
   cd backend
   alembic upgrade head
   ```

4. **Verify**:
   ```bash
   psql -U podforger -d podforger -c "\d trending_algorithm_config"
   psql -U podforger -d podforger -c "\d trending_episodes"
   psql -U podforger -d podforger -c "SELECT COUNT(*) FROM trending_algorithm_config"  # Should be 9
   ```

5. **Update docs/db_datamodel.md** (see design doc Section 2.5 for exact structure)

---

#### Step 2: SQLAlchemy Models (TDD: Write model tests first)

1. **Test models**:
   ```python
   # backend/tests/unit/models/test_trending_models.py
   def test_trending_algorithm_config_model():
       """Test TrendingAlgorithmConfig model instantiation"""
       config = TrendingAlgorithmConfig(
           parameter_name="test_weight",
           parameter_value=1.5,
           description="Test parameter",
           value_type="float",
           min_value=0.0,
           max_value=10.0
       )
       assert config.parameter_name == "test_weight"
       assert config.parameter_value == 1.5
   ```

2. **Create models**:
   - `backend/app/models/trending_algorithm_config.py` (see design doc Section 8.4)
   - `backend/app/models/trending_episode.py` (see design doc Section 8.4)
   - `backend/app/models/popular_podcast.py` (similar to trending_episode)

3. **Run tests**:
   ```bash
   pytest backend/tests/unit/models/test_trending_models.py -v
   ```

---

#### Step 3: Backend Services (TDD: Write service tests first)

**For each service, follow RED-GREEN-REFACTOR cycle**:

**Service 1: TrendingScoreService**

1. **RED**: Write test (see design doc Section 5.2 for complete test list)
   ```python
   # backend/tests/unit/services/test_trending_score_service.py
   class TestTrendingScoreService:
       @pytest.mark.asyncio
       async def test_get_trending_episodes_returns_list(self, test_db):
           # Create test data (episodes, engagement)
           # Call service method
           # Assert correct response structure
   ```

2. **GREEN**: Implement `TrendingScoreService` (see design doc Section 8.1 for complete code)
   - File: `backend/app/services/trending_score_service.py`
   - Methods:
     - `get_trending_episodes(limit, offset, language, min_score)`
     - `get_popular_podcasts(limit, offset, language, min_score)`
     - `_serialize_trending_episode(episode)`
     - `_calculate_next_refresh()`

3. **REFACTOR**: Add error handling, logging, documentation

4. **Run tests**:
   ```bash
   pytest backend/tests/unit/services/test_trending_score_service.py -v --cov=backend/app/services/trending_score_service --cov-report=term-missing
   ```

**Service 2: AlgorithmConfigService**

1. **RED**: Write tests (see design doc Section 5.2)
2. **GREEN**: Implement (see design doc Section 8.1)
   - File: `backend/app/services/algorithm_config_service.py`
   - Methods:
     - `get_all_config()`
     - `get_config_parameter(parameter_name)`
     - `update_config_parameter(parameter_name, new_value, user_id)`
     - `_serialize_config(config)`
3. **REFACTOR**: Add validation, error handling
4. **Run tests**:
   ```bash
   pytest backend/tests/unit/services/test_algorithm_config_service.py -v --cov
   ```

---

#### Step 4: API Endpoints (TDD: Write integration tests first)

**For each endpoint, follow RED-GREEN-REFACTOR cycle**:

1. **RED**: Write integration test
   ```python
   # backend/tests/integration/api/test_trending_api.py
   class TestTrendingAPI:
       @pytest.mark.asyncio
       async def test_get_trending_episodes_returns_200(self, test_client):
           response = await test_client.get("/api/v1/public/trending/episodes?limit=10")
           assert response.status_code == 200
           data = response.json()
           assert "episodes" in data
           assert "pagination" in data
   ```

2. **GREEN**: Implement endpoint (see design doc Section 8.3 for complete code)
   - File: `backend/app/api/v1/trending.py`
   - Implement all 5 endpoints with FastAPI route decorators

3. **REFACTOR**: Add request validation, error handling, logging

4. **Register router** in `backend/app/main.py`:
   ```python
   from app.api.v1.trending import router as trending_router
   app.include_router(trending_router)
   ```

5. **Run tests**:
   ```bash
   pytest backend/tests/integration/api/test_trending_api.py -v --cov
   ```

6. **Manual test with curl**:
   ```bash
   # Test public endpoint
   curl http://localhost:8000/api/v1/public/trending/episodes?limit=5

   # Test admin endpoint (with JWT token)
   curl -H "Authorization: Bearer YOUR_JWT_TOKEN" \
        http://localhost:8000/api/v1/admin/trending/config
   ```

7. **Update docs/api-design.md** (see design doc Section 3 for exact structure)

---

#### Step 5: Scheduled Task (TDD: Write task tests first)

1. **RED**: Write test for scheduled task
   ```python
   # backend/tests/unit/tasks/test_trending_refresh_task.py
   @pytest.mark.asyncio
   async def test_refresh_trending_materialized_views():
       """Test that refresh task executes successfully"""
       await refresh_trending_materialized_views()

       # Verify views were refreshed
       result = await db.execute("SELECT last_refreshed_at FROM trending_episodes LIMIT 1")
       last_refresh = result.scalar()
       assert (datetime.utcnow() - last_refresh).seconds < 10  # Refreshed within 10s
   ```

2. **GREEN**: Implement task (see design doc Section 8.2)
   - File: `backend/app/tasks/trending_refresh_task.py`
   - Function: `refresh_trending_materialized_views()`
   - Function: `register_trending_refresh_task(scheduler)`

3. **Register with worker**:
   - Update `backend/app/worker/scheduler.py` to call `register_trending_refresh_task()`

4. **REFACTOR**: Add logging, error handling, performance monitoring

5. **Run tests**:
   ```bash
   pytest backend/tests/unit/tasks/test_trending_refresh_task.py -v
   ```

6. **Manual test** (run worker locally):
   ```bash
   python -m backend.app.worker.main
   # Wait for next hour (:00 minutes) and verify refresh executes
   ```

---

### 5. Pain Point Mitigations (From AI Development Guidelines)

#### Mitigation 1: Database Documentation Sync

**Action**: Immediately after creating migration, update `docs/db_datamodel.md`

**Checklist**:
- [ ] Table count updated in header
- [ ] New table `trending_algorithm_config` documented
- [ ] Materialized view `trending_episodes` documented
- [ ] Materialized view `popular_podcasts` documented
- [ ] All indexes documented
- [ ] All foreign keys documented

**Auto-Fail**: If migration exists but docs NOT updated.

---

#### Mitigation 2: API Documentation Sync

**Action**: Immediately after implementing endpoint, update `docs/api-design.md`

**Checklist**:
- [ ] New section "Trending & Discovery APIs" added
- [ ] All 5 endpoints documented with:
  - Request parameters
  - Request body schema (if applicable)
  - Response schema (200 OK)
  - Error responses (400, 401, 403, 404, 500)
  - Example requests with curl
  - Example responses (JSON)

**Auto-Fail**: If endpoint implemented but NOT in `docs/api-design.md`.

---

#### Mitigation 3: No TODOs or Placeholders

**Forbidden Patterns**:
```python
# ❌ WRONG - TODO comments
def calculate_score(episode_id):
    # TODO: Implement recency bonus
    pass

# ❌ WRONG - Stub function
def get_trending_episodes():
    raise NotImplementedError()

# ❌ WRONG - Hardcoded placeholder
def get_algorithm_weights():
    return {"weight_listens_7d": 1.0}  # FIXME: Load from database
```

**Correct Patterns**:
```python
# ✅ CORRECT - Complete implementation
async def calculate_score(episode_id: int) -> float:
    """Calculate trending score with all components."""
    weights = await self._get_algorithm_weights()  # Real implementation
    metrics = await self._get_engagement_metrics(episode_id)

    score = (
        metrics['listens_7d'] * weights['weight_listens_7d'] +
        metrics['likes_7d'] * weights['weight_likes_7d'] +
        metrics['subscriptions_7d'] * weights['weight_subscriptions_7d'] +
        metrics['avg_rating'] * metrics['rating_count'] * weights['weight_rating_quality']
    )

    if metrics['days_since_published'] <= 3:
        score += weights['recency_bonus']

    return score
```

**Auto-Fail**: If ANY TODO, FIXME, NotImplementedError, or stub functions found.

---

### 6. Quality Gates (Must Pass)

#### 6.1 Linting
```bash
cd backend
ruff check app/services/trending_score_service.py
ruff check app/services/algorithm_config_service.py
ruff check app/api/v1/trending.py
ruff check app/tasks/trending_refresh_task.py
```

**Expected**: Zero errors, zero warnings.

---

#### 6.2 Type Checking
```bash
mypy backend/app/services/trending_score_service.py
mypy backend/app/services/algorithm_config_service.py
mypy backend/app/api/v1/trending.py
```

**Expected**: Zero errors.

---

#### 6.3 Security Scan
```bash
bandit -r backend/app/services/
bandit -r backend/app/api/v1/trending.py
```

**Expected**: No HIGH or CRITICAL severity issues.

---

#### 6.4 Test Coverage
```bash
pytest --cov=backend/app/services/trending_score_service \
       --cov=backend/app/services/algorithm_config_service \
       --cov=backend/app/api/v1/trending \
       --cov=backend/app/tasks/trending_refresh_task \
       --cov-report=html \
       --cov-report=term-missing
```

**Expected**: Coverage ≥ 85% for all modules.

---

### 7. Definition of Done Checklist

Before marking this feature as complete, verify ALL items:

#### Code Complete
- [ ] All services implemented (TrendingScoreService, AlgorithmConfigService)
- [ ] All API endpoints implemented (5 endpoints)
- [ ] All database migrations created and tested
- [ ] Scheduled task (hourly refresh) registered with APScheduler
- [ ] SQLAlchemy models created for all tables/views

#### Documentation Complete
- [ ] `docs/db_datamodel.md` updated (materialized views section added)
- [ ] `docs/api-design.md` updated (trending endpoints section added)
- [ ] API endpoints have complete docstrings
- [ ] Service classes have complete docstrings
- [ ] All functions have Google-style docstrings

#### Testing Complete
- [ ] All unit tests written and passing (40+ tests)
- [ ] All integration tests written and passing (20+ tests)
- [ ] Algorithm validation tests written and passing (10+ tests)
- [ ] Performance tests written and passing (5+ tests)
- [ ] Test coverage verified ≥ 85%

#### Quality Gates Passed
- [ ] Linting passes: `ruff check` (zero errors)
- [ ] Type checking passes: `mypy` (zero errors)
- [ ] Security scan passes: `bandit` (no HIGH/CRITICAL)
- [ ] All tests pass: `pytest` (100% pass rate)

#### Deployment Ready
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)
- [ ] API endpoints tested with curl/Postman
- [ ] Hourly refresh cron job tested in local worker
- [ ] Performance benchmarks met (API < 100ms p95)

---

### 8. Implementation Report

When complete, generate an implementation report in:
**File**: `docs/reports/F039-Part1-implementation-report.md`

**Report Sections**:
1. **Summary**: What was implemented
2. **Files Created/Modified**: Complete list with line counts
3. **Test Results**: Coverage report, test counts
4. **Decisions Made**: Any deviations from design doc (with justification)
5. **Blockers Encountered**: Issues and resolutions
6. **Performance Benchmarks**: API response times, refresh times
7. **Next Steps**: Handoff to Part 2 (Frontend Integration)

**Template**:
```markdown
# Implementation Report: F039-Part1 - Trending Algorithm Backend

**Status**: Complete
**Duration**: X hours/days
**Test Coverage**: X%
**Lines of Code**: X

## Summary
[1-2 paragraphs describing what was implemented]

## Files Created
- `backend/alembic/versions/2025_11_09_1400_f039_part1_trending_algorithm.py` (X lines)
- `backend/app/models/trending_algorithm_config.py` (X lines)
- ... [complete list]

## Test Results
- Unit Tests: X/X passed
- Integration Tests: X/X passed
- Coverage: X%

## Performance Benchmarks
- GET /api/v1/public/trending/episodes: X ms (p95)
- Materialized view refresh: X seconds

## Decisions Made
[Any deviations from design doc]

## Blockers Encountered
[Issues and resolutions]

## Next Steps
- Part 2: Frontend Integration (depends on this part)
```

---

### 9. Common Mistakes to Avoid

❌ **Mistake 1**: Writing implementation before tests
✅ **Correct**: Always RED-GREEN-REFACTOR

❌ **Mistake 2**: Forgetting to update `docs/db_datamodel.md` after migration
✅ **Correct**: Update docs immediately after migration

❌ **Mistake 3**: Hardcoding algorithm weights in code
✅ **Correct**: Load weights from `trending_algorithm_config` table

❌ **Mistake 4**: Not testing materialized view concurrent refresh
✅ **Correct**: Test `REFRESH MATERIALIZED VIEW CONCURRENTLY` works

❌ **Mistake 5**: Admin endpoints accessible without authentication
✅ **Correct**: Use `Depends(require_role("admin"))` for admin endpoints

❌ **Mistake 6**: Materialized view refresh blocks read queries
✅ **Correct**: Use `CONCURRENTLY` option and unique index

❌ **Mistake 7**: API response schema doesn't match design doc
✅ **Correct**: Follow exact schema from design doc Section 3

❌ **Mistake 8**: No logging for materialized view refresh
✅ **Correct**: Add structured logging with `structlog`

---

### 10. Helpful Resources

**PodForger Documentation**:
- Design Doc: `docs/design/F039-Part1-Backend-Algorithm-Database.md`
- Coding Guidelines: `CLAUDE.md`
- Database Schema: `docs/db_datamodel.md`
- API Standards: `docs/api-design.md`

**External Resources**:
- PostgreSQL Materialized Views: https://www.postgresql.org/docs/current/sql-creatematerializedview.html
- FastAPI Testing: https://fastapi.tiangolo.com/tutorial/testing/
- SQLAlchemy Async: https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html
- APScheduler: https://apscheduler.readthedocs.io/

---

## Ready to Start?

1. Read the design document completely
2. Set up your development environment
3. Start with Step 1 (Database Migration) following TDD
4. Work through Steps 2-5 sequentially
5. Verify Definition of Done checklist
6. Generate implementation report

**Good luck! Follow TDD strictly and the implementation will be high-quality.**

---

**Document End**
