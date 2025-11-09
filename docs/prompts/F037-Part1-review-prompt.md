# Code Review Prompt: F037-Part1 - Episode Likes/Reactions (Backend)

**Feature ID**: F037-Part1
**Design Document**: `docs/design/F037-Part1-Backend-API.md`
**Implementation Report**: `docs/reports/F037-Part1-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the backend implementation of episode likes/reactions for PodForger.

**Feature**: Episode Likes/Reactions - Backend Implementation
**Design Document**: `docs/design/F037-Part1-Backend-API.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [x] Design document: `docs/design/F037-Part1-Backend-API.md`
- [x] Implementation report: `docs/reports/F037-Part1-implementation-report.md`
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/db_datamodel.md` (database schema reference)
- [x] `docs/api-design.md` (API design patterns)

**Understand**:
- **Expected**: 1 new table (episode_likes), 5 new API endpoints, 73+ tests, 85%+ coverage
- **Acceptance Criteria**: See design doc Section 1.5 "Success Criteria"
- **Critical Verification Points**:
  - Database migration works (upgrade + downgrade)
  - All tests pass with 85%+ coverage
  - API endpoints functional and documented
  - Security checks enforced (auth, authz, validation)
  - docs/db_datamodel.md and docs/api-design.md updated

---

### 2. Review Process

You will review the code in **6 stages**:

```
Stage 1: Database Changes Verification ⚠️ CRITICAL
Stage 2: API Endpoint Alignment ⚠️ CRITICAL
Stage 3: TDD Compliance ⚠️ CRITICAL
Stage 4: Security Review ⚠️ HIGH
Stage 5: Code Quality Review 📊 MEDIUM
Stage 6: Performance Review 📊 MEDIUM
```

For each stage:
1. Run verification commands
2. Check against checklists
3. Document findings with severity levels (CRITICAL 🔴, HIGH 🟠, MEDIUM 🟡, LOW ⚪)
4. Make PASS/FAIL determination

---

## Stage 1: Database Changes Verification ⚠️ CRITICAL

### 1.1 Alembic Migration Verification

**Commands to Run**:
```bash
# List recent migrations
ls -la backend/alembic/versions/ | tail -5

# Check current migration status
cd backend && alembic current

# View migration file content
cat backend/alembic/versions/*f037_part1_episode_likes*.py
```

**Checklist**:
- [ ] Migration file exists: `backend/alembic/versions/YYYY_MM_DD_HHMM_f037_part1_episode_likes.py`
- [ ] Migration file has descriptive name (not generic)
- [ ] `upgrade()` function complete with:
  - CREATE TABLE episode_likes (like_id, episode_id, user_id, created_at)
  - PRIMARY KEY on like_id
  - UNIQUE CONSTRAINT on (episode_id, user_id)
  - FOREIGN KEY episode_id → episodes(episode_id) ON DELETE CASCADE
  - FOREIGN KEY user_id → users(user_id) ON DELETE CASCADE
  - INDEX on (episode_id)
  - INDEX on (user_id)
  - INDEX on (created_at)
- [ ] `downgrade()` function complete (not just `pass`):
  - DROP INDEXES (all 4 indexes)
  - DROP FOREIGN KEYS
  - DROP UNIQUE CONSTRAINT
  - DROP TABLE episode_likes

**Critical Issues** (FAIL if any found):
- ❌ **Migration file does not exist**
- ❌ **Migration `downgrade()` is empty or just `pass`**
- ❌ **Migration `upgrade()` missing required indexes (4 indexes required)**
- ❌ **Foreign keys missing ON DELETE CASCADE**
- ❌ **UNIQUE CONSTRAINT on (episode_id, user_id) missing**

---

### 1.2 Migration Testing Verification

**Commands to Run**:
```bash
# Test upgrade
cd backend
alembic upgrade head

# Check current version
alembic current

# Test downgrade (rollback)
alembic downgrade -1

# Check reverted version
alembic current

# Upgrade again
alembic upgrade head
```

**Checklist**:
- [ ] `alembic upgrade head` executes without errors
- [ ] `alembic downgrade -1` executes without errors (rollback works)
- [ ] Database schema matches design doc after migration:
  - Table `episode_likes` exists
  - 4 columns: like_id, episode_id, user_id, created_at
  - 4 indexes present
  - 2 foreign keys present with CASCADE
  - Unique constraint present
- [ ] No orphaned tables/columns after rollback

**Critical Issues** (FAIL if any found):
- ❌ **Migration upgrade fails with error**
- ❌ **Migration downgrade fails (rollback broken)**

**Verification Query** (run after upgrade):
```sql
-- Check table exists
SELECT table_name FROM information_schema.tables WHERE table_name = 'episode_likes';

-- Check columns
SELECT column_name, data_type, is_nullable FROM information_schema.columns WHERE table_name = 'episode_likes';

-- Check indexes
SELECT indexname FROM pg_indexes WHERE tablename = 'episode_likes';

-- Check foreign keys
SELECT conname FROM pg_constraint WHERE conrelid = 'episode_likes'::regclass;
```

---

### 1.3 docs/db_datamodel.md Update Verification

**Commands to Run**:
```bash
# Check if db_datamodel.md was modified
git diff docs/db_datamodel.md

# Count tables in header
rg "Total: [0-9]+ tables" docs/db_datamodel.md

# Search for episode_likes documentation
rg "episode_likes" docs/db_datamodel.md
```

**Checklist**:
- [ ] `docs/db_datamodel.md` has been modified (in git diff)
- [ ] Table count in header updated: 42 → 43 tables
- [ ] `episode_likes` table documented in "Episodes & Audio Tables" section with:
  - Table name header: `#### Table: episode_likes`
  - Description: "Junction table tracking user likes on episodes"
  - **Fields table** with columns: Field, Type, Nullable, Default, Description
  - All 4 fields documented: like_id, episode_id, user_id, created_at
  - **Indexes section** listing all 4 indexes
  - **Foreign Keys section** listing both FKs with CASCADE
  - **Referenced By section** (empty for this table)
- [ ] `episodes` table "Referenced By" updated: Add `episode_likes`
- [ ] `users` table "Referenced By" updated: Add `episode_likes`
- [ ] Documentation matches actual migration SQL

**Critical Issues** (FAIL if any found):
- ❌ **Migration exists but `docs/db_datamodel.md` NOT updated**
- ❌ **Table count in header not updated (should be 43)**
- ❌ **episode_likes table not documented**
- ❌ **episodes or users "Referenced By" sections not updated**

---

### 1.4 Seed Data Verification

**Design Doc Section 4 Check**: Seed data required?

**Answer**: NO - Design doc Section 4 states "Not applicable - Episode likes are user-generated data. No seed data required."

**Action**: Skip seed data verification (not applicable for this feature).

---

### Stage 1 Summary

**Database Changes Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: _[List any critical issues or "None"]_

**High Issues Found**: _[List any high issues or "None"]_

**Notes**: _[Any additional observations]_

---

## Stage 2: API Endpoint Alignment Verification ⚠️ CRITICAL

### 2.1 Extract Backend Endpoints

**Commands to Run**:
```bash
# Find all backend API endpoints for episode likes
cd backend
rg "@router\.(get|post|delete)" app/api/v1/episode_likes.py --no-heading

# Get detailed endpoint info
rg "@router\.(post|delete|get)\(" app/api/v1/episode_likes.py -A 3
```

**Expected Endpoints** (from design doc Section 3.1):
1. POST /api/v1/episodes/{episode_id}/like
2. DELETE /api/v1/episodes/{episode_id}/like
3. GET /api/v1/episodes/{episode_id}/likes
4. GET /api/v1/users/me/liked-episodes
5. GET /api/v1/episodes/popular

**Checklist**:
- [ ] All 5 endpoints implemented in `backend/app/api/v1/episode_likes.py`
- [ ] Router registered in `backend/app/main.py`
- [ ] Endpoint URLs match design doc EXACTLY (no typos, no extra prefixes)
- [ ] HTTP methods correct (POST for like, DELETE for unlike, GET for reads)

**Critical Issues** (FAIL if any found):
- ❌ **Endpoint missing** (fewer than 5 endpoints implemented)
- ❌ **URL mismatch** (e.g., `/episodes/like/{id}` instead of `/episodes/{id}/like`)
- ❌ **HTTP method mismatch** (e.g., POST for unlike instead of DELETE)

---

### 2.2 Modified Endpoints Verification

**Design Doc Section 3.2**: Existing episode endpoints must include like data.

**Commands to Run**:
```bash
# Check GET /api/v1/episodes endpoint
rg "def.*get_episodes|def.*list_episodes" backend/app/api/v1/episodes.py -A 20

# Check GET /api/v1/episodes/{id} endpoint
rg "def.*get_episode\(" backend/app/api/v1/episodes.py -A 20
```

**Checklist**:
- [ ] GET /api/v1/episodes response includes:
  - `like_count` field (integer)
  - `user_has_liked` field (boolean or null)
- [ ] GET /api/v1/episodes/{episode_id} response includes:
  - `like_count` field (integer)
  - `user_has_liked` field (boolean or null)
  - `trending_rank` field (integer or null)

**High Issues** (should fix):
- 🟠 **Modified endpoints missing like data fields**

---

### 2.3 API Documentation Verification

**Commands to Run**:
```bash
# Check if api-design.md was updated
git diff docs/api-design.md

# Search for new endpoints
rg "POST /api/v1/episodes/\{episode_id\}/like" docs/api-design.md
rg "GET /api/v1/episodes/popular" docs/api-design.md
```

**Checklist**:
- [ ] `docs/api-design.md` has been modified (in git diff)
- [ ] New section "Episode Likes" added (or endpoints added to existing section)
- [ ] All 5 endpoints documented with:
  - HTTP method and full URL
  - Authentication requirements (Required/Optional)
  - Path/Query parameters
  - Request schema (if applicable)
  - Response schema with example
  - Error responses (400, 401, 403, 404, 429)
  - Rate limit info (60/min for writes, 300/min for reads)
- [ ] Request/response examples match Pydantic schemas

**Critical Issues** (FAIL if any found):
- ❌ **Endpoint exists but NOT documented in `docs/api-design.md`**
- ❌ **Documentation missing required sections (request/response schemas)**

---

### 2.4 Request/Response Schema Validation

**Manual Review**: For each endpoint, verify Pydantic schemas match design doc Section 3.3.

**Schemas to Check**:
- [ ] `EpisodeLikeResponse` (POST like endpoint response)
  - Fields: episode_id, user_id, liked, like_count, created_at, message (optional)
- [ ] `EpisodeLikeStatusResponse` (GET likes endpoint response)
  - Fields: episode_id, like_count, user_has_liked (nullable), trending_rank (nullable)
- [ ] `LikedEpisodeResponse` (GET liked-episodes response items)
  - Fields: episode_id, podcast_id, title, description, audio_url, duration_seconds, published_date, like_count, liked_at
- [ ] `PopularEpisodeResponse` (GET popular response items)
  - Similar to LikedEpisodeResponse with trending_rank

**Checklist**:
- [ ] Schemas defined in `backend/app/schemas/episode_like.py`
- [ ] Schemas match design doc Section 3.3
- [ ] Required vs optional fields correct
- [ ] Field types correct (int, str, bool, datetime, etc.)
- [ ] Schemas use camelCase aliases for JSON responses (if applicable)

**High Issues** (should fix):
- 🟠 **Schema doesn't match design doc**
- 🟠 **Missing required fields**
- 🟠 **Incorrect field types**

---

### Stage 2 Summary

**API Alignment Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: _[List any critical issues or "None"]_

**High Issues Found**: _[List any high issues or "None"]_

**Endpoint Verification Table**:

| Endpoint | Backend Implemented | Documented | Schema Correct |
|----------|---------------------|------------|----------------|
| POST /episodes/{id}/like | ✅/❌ | ✅/❌ | ✅/❌ |
| DELETE /episodes/{id}/like | ✅/❌ | ✅/❌ | ✅/❌ |
| GET /episodes/{id}/likes | ✅/❌ | ✅/❌ | ✅/❌ |
| GET /users/me/liked-episodes | ✅/❌ | ✅/❌ | ✅/❌ |
| GET /episodes/popular | ✅/❌ | ✅/❌ | ✅/❌ |

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Existence Verification

**Commands to Run**:
```bash
# Find all test files for episode likes
find backend/tests -name "*episode_like*.py"

# Count test cases
pytest --collect-only backend/tests/ -k "episode_like" | grep "<Function"
```

**Expected Test Files** (from design doc Section 5):
1. `backend/tests/unit/models/test_episode_like.py` (8+ tests)
2. `backend/tests/unit/services/test_episode_like_service.py` (25+ tests)
3. `backend/tests/integration/test_episode_likes_api.py` (30+ tests)
4. `backend/tests/security/test_episode_likes_security.py` (10+ tests)

**Checklist**:
- [ ] All 4 test files exist
- [ ] Unit tests exist for model (8+ tests)
- [ ] Unit tests exist for service (25+ tests)
- [ ] Integration tests exist for API (30+ tests)
- [ ] Security tests exist (10+ tests)
- [ ] Test count ≥ 73 total (8 + 25 + 30 + 10)

**Critical Issues** (FAIL if any found):
- ❌ **No tests exist for implemented code**
- ❌ **Test files missing** (fewer than 4 files)
- ❌ **Test count < 73** (insufficient test coverage)

---

### 3.2 Test Execution Verification

**Commands to Run**:
```bash
# Run all episode likes tests
cd backend
pytest -v tests/unit/models/test_episode_like.py
pytest -v tests/unit/services/test_episode_like_service.py
pytest -v tests/integration/test_episode_likes_api.py
pytest -v tests/security/test_episode_likes_security.py

# Check for skipped tests
pytest -v -k "episode_like" | grep "SKIPPED"

# Check for test failures
pytest -v -k "episode_like" | grep "FAILED"
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] No test failures
- [ ] No skipped tests (unless explicitly justified in implementation report)
- [ ] Tests execute in reasonable time (< 60 seconds total)

**Critical Issues** (FAIL if any found):
- ❌ **Any tests failing**
- ❌ **Tests skipped without justification**

---

### 3.3 Test Coverage Verification

**Commands to Run**:
```bash
# Run coverage analysis for episode likes code
cd backend
pytest --cov=app/models/episode_like --cov=app/services/episode_like_service --cov=app/api/v1/episode_likes --cov=app/schemas/episode_like --cov-report=term-missing --cov-report=html

# Check overall backend coverage
pytest --cov=backend --cov-report=term | grep "TOTAL"
```

**Checklist**:
- [ ] Episode likes code coverage ≥ 85%
- [ ] Model (episode_like.py) coverage ≥ 90%
- [ ] Service (episode_like_service.py) coverage ≥ 85%
- [ ] API router (episode_likes.py) coverage ≥ 85%
- [ ] Schemas (episode_like.py) coverage ≥ 80%
- [ ] Critical paths covered (no untested critical code)
- [ ] Error handling covered (all exceptions tested)
- [ ] Edge cases covered (empty results, invalid IDs, etc.)

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85%**
- ❌ **Critical code paths not tested**

**Coverage Report**:
- Model Coverage: _X%_
- Service Coverage: _X%_
- API Coverage: _X%_
- Overall Coverage: _X%_
- Uncovered Lines: _[List files with uncovered lines]_

---

### 3.4 Test Quality Review

**Manual Review**: Read test code for quality.

**Example Good Test**:
```python
def test_like_episode_creates_new_like(test_db, test_user, test_episode):
    """Test that liking an episode creates a new like record"""
    # Arrange
    service = EpisodeLikeService(test_db)

    # Act
    is_new, like_count = await service.like_episode(
        episode_id=test_episode.episode_id,
        user_id=test_user.user_id
    )

    # Assert
    assert is_new is True
    assert like_count == 1

    # Verify like exists in database
    like = await test_db.execute(
        select(EpisodeLike).where(
            EpisodeLike.episode_id == test_episode.episode_id,
            EpisodeLike.user_id == test_user.user_id
        )
    )
    assert like.scalar_one_or_none() is not None
```

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on execution order)
- [ ] Tests use descriptive names (e.g., `test_like_episode_creates_new_like`)
- [ ] Tests cover happy path AND error cases
- [ ] Mocks used appropriately for external dependencies
- [ ] Tests use fixtures (test_db, test_user, test_episode) not hardcoded values
- [ ] Assertions are specific (not just `assert result`)

**Medium Issues** (can defer):
- 🟡 **Tests don't follow AAA pattern consistently**
- 🟡 **Test names not descriptive**
- 🟡 **Tests not isolated (order-dependent)**

---

### 3.5 Test Scenarios Verification

**Design Doc Section 5.2-5.4** specifies required test cases. Verify all are implemented:

**Model Tests** (8+):
- [ ] Model creation
- [ ] Unique constraint prevents duplicates
- [ ] Cascade delete on episode
- [ ] Cascade delete on user
- [ ] Timestamp auto-generated

**Service Tests** (25+):
- [ ] Like episode (new like)
- [ ] Like episode (idempotent - already liked)
- [ ] Unlike episode (removes like)
- [ ] Unlike episode (idempotent - not liked)
- [ ] Get like status (authenticated user)
- [ ] Get like status (unauthenticated user)
- [ ] Get liked episodes (pagination)
- [ ] Get popular episodes (sorting by likes)
- [ ] Time window filters (24h, 7d, 30d, all)

**API Tests** (30+):
- [ ] POST /like returns 201 for new like
- [ ] POST /like returns 200 for existing like
- [ ] DELETE /like returns 204
- [ ] GET /likes returns correct status
- [ ] Authentication required for protected endpoints
- [ ] Authorization checks (cannot like private episodes)
- [ ] Rate limiting enforced

**Security Tests** (10+):
- [ ] Authentication required
- [ ] Authorization enforced
- [ ] Input validation
- [ ] SQL injection prevention

---

### Stage 3 Summary

**TDD Compliance Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: _[List any critical issues or "None"]_

**Test Coverage**: _X%_ (must be ≥ 85%)

**Test Quality**: _[Good/Acceptable/Needs Improvement]_

---

## Stage 4: Security Review ⚠️ HIGH

### 4.1 Security Scan

**Commands to Run**:
```bash
# Run Bandit security scanner
cd backend
bandit -r app/models/episode_like.py app/services/episode_like_service.py app/api/v1/episode_likes.py

# Show high/critical issues only
bandit -r app/ -ll | grep -A 5 "episode_like"
```

**Checklist**:
- [ ] Bandit scan executed
- [ ] No CRITICAL severity issues in episode likes code
- [ ] No HIGH severity issues in episode likes code
- [ ] Medium/Low issues documented and justified (if any)

**Critical Issues** (FAIL if any found):
- ❌ **Bandit reports CRITICAL severity issues**

**High Issues** (should fix):
- 🟠 **Bandit reports HIGH severity issues**

---

### 4.2 SQL Injection Prevention

**Commands to Run**:
```bash
# Search for string interpolation in SQL
rg "f\".*SELECT|INSERT|UPDATE|DELETE" backend/app/services/episode_like_service.py

# Search for raw SQL execution
rg "execute\(f\"" backend/app/
```

**Checklist**:
- [ ] All queries use SQLAlchemy ORM (parameterized)
- [ ] No string interpolation in SQL queries
- [ ] No raw SQL execution with user input

**Critical Issues** (FAIL if any found):
- ❌ **SQL injection vulnerability found**
- ❌ **String interpolation used in SQL queries**

---

### 4.3 Authentication & Authorization

**Manual Review**: Check endpoint security.

**Commands to Run**:
```bash
# Search for authentication decorators
rg "Depends\(get_current_user\)" backend/app/api/v1/episode_likes.py

# Search for authorization checks
rg "if.*podcast\.is_public|if.*user_id" backend/app/services/episode_like_service.py
```

**Checklist**:
- [ ] Like endpoint requires authentication (`get_current_user`)
- [ ] Unlike endpoint requires authentication (`get_current_user`)
- [ ] Get liked episodes requires authentication (`get_current_user`)
- [ ] Get like status supports optional authentication (`get_optional_user`)
- [ ] Get popular supports optional authentication (`get_optional_user`)
- [ ] Authorization check: Cannot like private episode unless owner
- [ ] User can only see their own liked episodes

**Critical Issues** (FAIL if any found):
- ❌ **Authentication bypass vulnerability**
- ❌ **Protected endpoint accessible without auth**

**High Issues** (should fix):
- 🟠 **Authorization check missing** (can like any private episode)

**Example Authorization Check** (verify exists in code):
```python
# In episode_like_service.py
async def _get_episode_with_access_check(episode_id, user_id):
    episode = await get_episode(episode_id)

    if not episode.podcast.is_public:
        if episode.podcast.user_id != user_id:
            raise HTTPException(403, "Cannot like private episode")

    return episode
```

---

### 4.4 Input Validation

**Manual Review**: Check input validation in API endpoints and service layer.

**Checklist**:
- [ ] `episode_id` validated (positive integer, exists in database)
- [ ] `limit` validated (1-100)
- [ ] `offset` validated (≥0)
- [ ] `order_by` validated (whitelist: "liked_at", "episode_date")
- [ ] `order_direction` validated (whitelist: "asc", "desc")
- [ ] `time_window` validated (whitelist: "24h", "7d", "30d", "all")
- [ ] `min_likes` validated (≥1)

**High Issues** (should fix):
- 🟠 **Input validation missing**
- 🟠 **Negative numbers accepted for IDs**
- 🟠 **No whitelist for order_by (SQL injection risk)**

---

### 4.5 Rate Limiting Integration (F022)

**Design Doc Section 6.2**: Rate limiting required.

**Commands to Run**:
```bash
# Search for rate limit decorators
rg "@limiter\.limit|rate_limit" backend/app/api/v1/episode_likes.py
```

**Checklist**:
- [ ] Rate limiting applied to like endpoint (60/min per user)
- [ ] Rate limiting applied to unlike endpoint (60/min per user)
- [ ] Rate limiting applied to read endpoints (300/min per user)
- [ ] Rate limits documented in API docs

**High Issues** (should fix):
- 🟠 **Rate limiting not applied**
- 🟠 **Rate limits too permissive**

---

### Stage 4 Summary

**Security Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: _[List any critical issues or "None"]_

**High Issues Found**: _[List any high issues or "None"]_

**Security Scan Result**: _[Clean/Issues Found]_

---

## Stage 5: Code Quality Review 📊 MEDIUM

### 5.1 Code Style & Linting

**Commands to Run**:
```bash
# Run ruff linter
cd backend
ruff check app/models/episode_like.py app/services/episode_like_service.py app/api/v1/episode_likes.py

# Run mypy type checker
mypy app/models/episode_like.py app/services/episode_like_service.py app/api/v1/episode_likes.py
```

**Checklist**:
- [ ] No linting errors (ruff clean)
- [ ] No type errors (mypy clean)
- [ ] Code follows snake_case naming (functions, variables)
- [ ] Code follows PascalCase naming (classes)
- [ ] No unused imports
- [ ] No overly complex functions (> 50 lines)

**Medium Issues** (can defer):
- 🟡 **Linting warnings**
- 🟡 **Type hints missing**
- 🟡 **Naming convention violations**

---

### 5.2 Documentation Quality

**Manual Review**: Check docstrings and comments.

**Checklist**:
- [ ] All public functions have docstrings
- [ ] Docstrings follow Google style
- [ ] Docstrings include: Args, Returns, Raises
- [ ] Complex logic has inline comments
- [ ] No TODO comments in production code

**Example Good Docstring**:
```python
async def like_episode(episode_id: int, user_id: int) -> tuple[bool, int]:
    """
    Like an episode (idempotent).

    Args:
        episode_id: Episode ID to like
        user_id: User ID performing the like

    Returns:
        tuple[bool, int]: (is_new_like, total_like_count)

    Raises:
        HTTPException: If episode not found or user lacks access
    """
```

**Medium Issues** (can defer):
- 🟡 **Missing docstrings**
- 🟡 **Incomplete docstrings**
- 🟡 **TODO comments present**

---

### 5.3 Error Handling

**Manual Review**: Check exception handling.

**Checklist**:
- [ ] Specific exceptions raised (not generic Exception)
- [ ] HTTPExceptions have appropriate status codes
- [ ] Error messages are descriptive
- [ ] Database errors caught and handled
- [ ] No silent failures (swallowing exceptions)

**Example Good Error Handling**:
```python
if not episode:
    raise HTTPException(404, f"Episode {episode_id} not found")

if not episode.podcast.is_public and episode.podcast.user_id != user_id:
    raise HTTPException(403, "Cannot like private episode")
```

**Medium Issues** (can defer):
- 🟡 **Generic exceptions used**
- 🟡 **Error messages not descriptive**

---

### Stage 5 Summary

**Code Quality Review Result**: [ ] PASS  [ ] FAIL

**Medium Issues Found**: _[List any medium issues or "None"]_

**Code Quality**: _[Excellent/Good/Acceptable/Needs Improvement]_

---

## Stage 6: Performance Review 📊 MEDIUM

### 6.1 Database Query Optimization

**Manual Review**: Check SQL queries in `episode_like_service.py`.

**Checklist**:
- [ ] No N+1 queries
- [ ] Appropriate indexes defined (4 indexes in migration)
- [ ] Pagination implemented for large result sets (limit/offset)
- [ ] Queries use `select()` with `where()` (ORM best practice)
- [ ] Count queries optimized (`func.count()`)

**Example Efficient Query**:
```python
# GOOD: Single query with COUNT
result = await self.db.execute(
    select(func.count()).select_from(EpisodeLike).where(
        EpisodeLike.episode_id == episode_id
    )
)
return result.scalar() or 0

# BAD: Loading all rows then counting in Python
likes = await self.db.execute(select(EpisodeLike).where(...))
return len(likes.all())  # Inefficient
```

**Medium Issues** (can defer):
- 🟡 **N+1 query detected**
- 🟡 **Missing index for query pattern**
- 🟡 **No pagination for large results**

---

### 6.2 API Response Time

**Manual Review**: Estimate response time based on query complexity.

**Design Doc Section 8.1**: Performance targets:
- Like/unlike action: <100ms p95
- Like count query: <50ms p95
- Popular episodes query: <200ms p95

**Checklist**:
- [ ] Like/unlike queries are simple (INSERT/DELETE single row)
- [ ] Like count uses COUNT query (not loading all rows)
- [ ] Popular episodes uses pagination
- [ ] No blocking operations in API handlers

**Medium Issues** (can defer):
- 🟡 **API response time likely > 200ms**
- 🟡 **Complex query without optimization**

---

### 6.3 Caching Considerations

**Design Doc Section 8.2**: Caching strategy recommended but optional.

**Checklist**:
- [ ] Popular episodes query could benefit from caching (5 min TTL)
- [ ] Like counts could benefit from caching (1 min TTL)
- [ ] Caching documented as future optimization (if not implemented)

**Note**: Caching is NOT required for MVP. If not implemented, this is acceptable.

---

### Stage 6 Summary

**Performance Review Result**: [ ] PASS  [ ] FAIL

**Medium Issues Found**: _[List any medium issues or "None"]_

**Performance Assessment**: _[Excellent/Good/Acceptable/Needs Improvement]_

---

## Final Review Decision

### Overall Review Result

**DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

**Pass Criteria** (from AI_DEVELOPMENT_GUIDELINE.md):
- **PASS**: Zero CRITICAL + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

---

### Issue Summary

**CRITICAL Issues** (🔴 Must Fix):
1. _[List all critical issues or "None"]_

**HIGH Issues** (🟠 Should Fix):
1. _[List all high issues or "None"]_

**MEDIUM Issues** (🟡 Can Defer):
1. _[List all medium issues or "None"]_

**LOW Issues** (⚪ Nice to Have):
1. _[List all low issues or "None"]_

---

### Verification Checklist Results

**Database Changes** ⚠️:
- [ ] Migration exists and works
- [ ] Migration has upgrade + downgrade
- [ ] docs/db_datamodel.md updated
- [ ] Schema matches design doc

**API Alignment** ⚠️:
- [ ] All 5 endpoints implemented
- [ ] docs/api-design.md updated
- [ ] Schemas match design doc

**TDD Compliance** ⚠️:
- [ ] 73+ tests exist
- [ ] All tests pass
- [ ] Coverage ≥ 85%

**Security** 🟠:
- [ ] Authentication enforced
- [ ] Authorization checks present
- [ ] Input validation complete
- [ ] No security vulnerabilities

**Code Quality** 📊:
- [ ] Linting clean
- [ ] Type checking clean
- [ ] Documentation complete

**Performance** 📊:
- [ ] Queries optimized
- [ ] Indexes present
- [ ] Pagination implemented

---

### Recommendations

**If FAIL**:
1. Fix all CRITICAL issues immediately
2. Fix all HIGH issues before merge
3. Document MEDIUM issues for follow-up
4. Re-run code review after fixes

**If PASS**:
1. Address MEDIUM issues in follow-up PR (optional)
2. Proceed to deployment
3. Monitor performance in production
4. Consider caching optimizations if needed

---

### Next Steps

**If Review FAILED**:
- Launch Fixer Agent with this review report
- Fixer Agent must address all CRITICAL and HIGH issues
- Re-run code review after fixes

**If Review PASSED**:
- Feature ready for merge
- Update project_roadmap.md (mark F037-Part1 as ✅ Complete)
- Proceed to F037-Part2 (Frontend Integration)

---

## Code Review Report Output

Generate the final code review report in:
**File**: `docs/reports/F037-Part1-code-review-report.md`

**Report Template**: Use `docs/reports/template/Code-Review-Report-Template.md`

**Report Must Include**:
- Overall PASS/FAIL decision
- Issue summary by severity
- Verification checklist results
- Detailed findings for each stage
- Recommendations for fixes (if FAIL)
- Performance observations
- Security observations
- Code quality observations

---

**Review Prompt End**
