# Implementation Prompt: F037-Part1 - Episode Likes/Reactions (Backend)

**Feature ID**: F037-Part1
**Design Document**: `docs/design/F037-Part1-Backend-API.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing the backend infrastructure for episode likes/reactions for PodForger.

**Feature**: Episode Likes/Reactions - Backend Implementation
**Design Document**: `docs/design/F037-Part1-Backend-API.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F037-Part1-Backend-API.md`

**Required Reading**:
- [x] Design document `docs/design/F037-Part1-Backend-API.md` (every section)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [x] `docs/db_datamodel.md` (database schema reference)
- [x] `docs/api-design.md` (API design patterns)

**Verify Understanding**:
- **Goal**: Enable users to like/unlike episodes, track like counts, surface popular content
- **Modules Affected**: Backend (database, API, service layer)
- **Database Changes**: 1 new table (`episode_likes`), 4 indexes, 2 foreign keys
- **API Changes**: 5 new endpoints, 2 modified endpoints
- **Success Criteria**: 85%+ test coverage, all tests pass, API endpoints working, migration complete

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code.

#### Test Development Sequence

**Phase 1: Model Tests** (Start here)
1. Write tests for `EpisodeLike` model
2. Implement model
3. Run tests, verify they pass

**Phase 2: Service Tests**
1. Write tests for `EpisodeLikeService` methods
2. Implement service layer
3. Run tests, verify they pass

**Phase 3: API Tests**
1. Write tests for each API endpoint
2. Implement API router
3. Run tests, verify they pass

**Test File Structure**:
```
backend/tests/
├── unit/
│   ├── models/
│   │   └── test_episode_like.py (8+ tests)
│   └── services/
│       └── test_episode_like_service.py (25+ tests)
├── integration/
│   └── test_episode_likes_api.py (30+ tests)
└── security/
    └── test_episode_likes_security.py (10+ tests)
```

#### Example TDD Flow

**🔴 RED Phase**:
```python
# backend/tests/unit/models/test_episode_like.py
def test_episode_like_model_creates_successfully(test_db):
    """Test episode like model creation"""
    episode_like = EpisodeLike(
        episode_id=1,
        user_id=1
    )
    test_db.add(episode_like)
    test_db.commit()

    assert episode_like.like_id is not None
    assert episode_like.created_at is not None
```

Run test → Should FAIL (EpisodeLike not defined yet)

**🟢 GREEN Phase**:
```python
# backend/app/models/episode_like.py
from sqlalchemy import Column, Integer, ForeignKey, TIMESTAMP
from app.core.database import Base

class EpisodeLike(Base):
    __tablename__ = "episode_likes"

    like_id = Column(Integer, primary_key=True)
    episode_id = Column(Integer, ForeignKey("episodes.episode_id"))
    user_id = Column(Integer, ForeignKey("users.user_id"))
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
```

Run test → Should PASS

**🔵 REFACTOR Phase**:
```python
# Add constraints, indexes, relationships
# (See design doc Section 7.2 for complete model)
```

Run test → Should still PASS

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️ CRITICAL

**REQUIRED ACTIONS**:
- [ ] Create Alembic migration:
  - File: `backend/alembic/versions/YYYY_MM_DD_HHMM_f037_part1_episode_likes.py`
  - Complete `upgrade()` function with:
    - CREATE TABLE episode_likes
    - ADD PRIMARY KEY
    - ADD UNIQUE CONSTRAINT (episode_id, user_id)
    - ADD FOREIGN KEYS with ON DELETE CASCADE
    - CREATE INDEXES (4 indexes - see design doc Section 2.1)
  - Complete `downgrade()` function with:
    - DROP INDEXES
    - DROP FOREIGN KEYS
    - DROP UNIQUE CONSTRAINT
    - DROP TABLE
- [ ] Test migration:
  ```bash
  alembic upgrade head
  alembic current  # Verify applied
  alembic downgrade -1
  alembic current  # Verify rolled back
  alembic upgrade head  # Re-apply
  ```
- [ ] Update `docs/db_datamodel.md`:
  - Update table count in header: 42 → 43 tables
  - Add `episode_likes` table documentation in "Episodes & Audio Tables" section
  - Update `episodes` table "Referenced By" section (add episode_likes)
  - Update `users` table "Referenced By" section (add episode_likes)
  - Document all fields, indexes, foreign keys, constraints
- [ ] Verify test database updated:
  - Tests run successfully against new schema
  - `backend/tests/conftest.py` may need fixture updates

**VERIFICATION**:
```bash
# Test migration
alembic upgrade head
alembic current

# Test rollback
alembic downgrade -1
alembic current

# Verify docs updated
git diff docs/db_datamodel.md
```

---

#### 3.2 API Endpoint Alignment Checklist ⚠️ CRITICAL

**REQUIRED ACTIONS**:
- [ ] Document endpoints in `docs/api-design.md` (append to "Episode Management" section)
- [ ] Ensure exact URL patterns (from design doc Section 3.1):
  - `POST /api/v1/episodes/{episode_id}/like`
  - `DELETE /api/v1/episodes/{episode_id}/like`
  - `GET /api/v1/episodes/{episode_id}/likes`
  - `GET /api/v1/users/me/liked-episodes`
  - `GET /api/v1/episodes/popular`
- [ ] Document request/response schemas (use Pydantic examples from design doc)
- [ ] Document authentication requirements (all except popular require JWT)
- [ ] Document rate limits (60/min for writes, 300/min for reads)
- [ ] Add example requests/responses

**VERIFICATION**:
```bash
# Search backend endpoints
rg "@router\.(post|delete|get)" backend/app/api/

# Verify URLs match design doc EXACTLY
# No typos, no extra /api prefix, no missing /v1
```

---

#### 3.3 Seed Data Checklist ⚠️

**NOT APPLICABLE** for this feature (episode likes are user-generated data, no seed data needed).

---

#### 3.4 Test Coverage Checklist ⚠️ CRITICAL

**REQUIRED ACTIONS**:
- [ ] Achieve ≥ 85% test coverage overall
- [ ] **Unit tests** (8+ model tests, 25+ service tests):
  - Test model creation, constraints, timestamps
  - Test service methods (like, unlike, get status, get liked episodes, get popular)
  - Test idempotency (multiple likes = 1 like)
  - Test cascade deletes
  - Test edge cases (episode not found, user not authorized, etc.)
- [ ] **Integration tests** (30+ API tests):
  - Test each endpoint (success cases, error cases)
  - Test authentication/authorization
  - Test rate limiting (F022 integration)
  - Test pagination, sorting, filtering
  - Test concurrent likes (race conditions)
- [ ] **Security tests** (10+ tests):
  - Test authentication required for protected endpoints
  - Test authorization (cannot like private episodes)
  - Test input validation
  - Test SQL injection prevention
- [ ] No skipped tests

**VERIFICATION**:
```bash
# Run tests with coverage
pytest --cov=backend --cov-report=term-missing --cov-report=html

# Check coverage percentage (must be ≥ 85%)
open htmlcov/index.html  # View coverage report
```

---

#### 3.5 Security Checklist ⚠️ CRITICAL

**REQUIRED ACTIONS**:
- [ ] Use parameterized queries (SQLAlchemy ORM prevents SQL injection)
- [ ] Validate all input:
  - `episode_id`: Positive integer, exists in database
  - `limit`: 1-100
  - `offset`: ≥0
  - `order_by`: Whitelist of allowed fields only
  - `time_window`: Whitelist ("24h", "7d", "30d", "all")
- [ ] Authentication checks:
  - Like/unlike require `get_current_user` dependency
  - Get liked episodes requires `get_current_user`
  - Popular episodes optional authentication (`get_optional_user`)
- [ ] Authorization checks:
  - Cannot like private episodes unless user is owner
  - Users can only see their own liked episodes
- [ ] Rate limiting (F022 integration):
  - Like/unlike: 60 requests/minute per user
  - Read operations: 300 requests/minute per user
- [ ] No hardcoded secrets
- [ ] Run security scan:
  ```bash
  bandit -r backend/app/
  # Must show no HIGH or CRITICAL issues
  ```

**Example Secure Code**:
```python
# GOOD: Authorization check
async def like_episode(episode_id: int, user_id: int):
    episode = await get_episode(episode_id)

    # Check if episode is private
    if not episode.podcast.is_public:
        if episode.podcast.user_id != user_id:
            raise HTTPException(403, "Cannot like private episode")

    # Proceed with like
```

---

### 4. Implementation Workflow

Follow this step-by-step workflow:

#### Step 1: Create Feature Branch
```bash
git checkout -b feature/f037-part1-episode-likes-backend
```

#### Step 2: Create Database Migration
```bash
# Generate migration file
alembic revision -m "f037_part1_episode_likes"

# Edit generated file: backend/alembic/versions/YYYY_MM_DD_HHMM_f037_part1_episode_likes.py
# Add upgrade() logic (create table, indexes, foreign keys)
# Add downgrade() logic (drop everything in reverse order)

# Test migration
alembic upgrade head
alembic downgrade -1
alembic upgrade head
```

#### Step 3: Write Model Tests (RED Phase)
```bash
# Create test file
touch backend/tests/unit/models/test_episode_like.py

# Write 8+ tests (see design doc Section 5.2 for test cases)
# Run tests: pytest backend/tests/unit/models/test_episode_like.py -v
# Verify tests FAIL
```

#### Step 4: Implement Model (GREEN Phase)
```bash
# Create model file
touch backend/app/models/episode_like.py

# Implement EpisodeLike model (see design doc Section 7.2)
# Run tests: pytest backend/tests/unit/models/test_episode_like.py -v
# Verify tests PASS
```

#### Step 5: Write Service Tests (RED Phase)
```bash
# Create test file
touch backend/tests/unit/services/test_episode_like_service.py

# Write 25+ tests (see design doc Section 5.2 for test cases)
# Run tests: pytest backend/tests/unit/services/ -v
# Verify tests FAIL
```

#### Step 6: Implement Service (GREEN Phase)
```bash
# Create service file
touch backend/app/services/episode_like_service.py

# Implement EpisodeLikeService (see design doc Section 7.1)
# Run tests: pytest backend/tests/unit/services/ -v
# Verify tests PASS
```

#### Step 7: Write Pydantic Schemas
```bash
# Create schema file
touch backend/app/schemas/episode_like.py

# Implement schemas (see design doc Section 3.3):
# - EpisodeLikeResponse
# - EpisodeLikeStatusResponse
# - LikedEpisodeResponse
# - PopularEpisodeResponse
```

#### Step 8: Write API Tests (RED Phase)
```bash
# Create test file
touch backend/tests/integration/test_episode_likes_api.py

# Write 30+ tests (see design doc Section 5.3 for test cases)
# Run tests: pytest backend/tests/integration/test_episode_likes_api.py -v
# Verify tests FAIL
```

#### Step 9: Implement API Router (GREEN Phase)
```bash
# Create router file
touch backend/app/api/v1/episode_likes.py

# Implement 5 endpoints (see design doc Section 7.3)
# Add router to main app (backend/app/main.py)
# Run tests: pytest backend/tests/integration/test_episode_likes_api.py -v
# Verify tests PASS
```

#### Step 10: Write Security Tests
```bash
# Create test file
touch backend/tests/security/test_episode_likes_security.py

# Write 10+ tests (see design doc Section 5.4 for test cases)
# Run tests: pytest backend/tests/security/ -v
# Verify all pass
```

#### Step 11: Update Existing Endpoints
```bash
# Modify existing episode endpoints to include like data:
# - backend/app/api/v1/episodes.py
# Update GET /episodes and GET /episodes/{id} to include:
#   - like_count
#   - user_has_liked (if authenticated)
#   - trending_rank (if applicable)

# Update tests for modified endpoints
# Verify tests still pass
```

#### Step 12: Verify Coverage
```bash
pytest --cov=backend --cov-report=term-missing --cov-report=html
# Must show ≥ 85% coverage
```

#### Step 13: Run Linting & Type Checking
```bash
ruff check backend/
mypy backend/
# Fix any errors
```

#### Step 14: Run Security Scan
```bash
bandit -r backend/app/
# Must show no HIGH or CRITICAL issues
```

#### Step 15: Update Documentation

**Update `docs/db_datamodel.md`**:
1. Change header table count: 42 → 43 tables
2. Add `episode_likes` table in "Episodes & Audio Tables" section:
   ```markdown
   #### Table: `episode_likes`

   Junction table tracking user likes on episodes.

   **Fields**:
   | Field | Type | Nullable | Default | Description |
   |-------|------|----------|---------|-------------|
   | like_id | INTEGER (PK) | NO | auto | Primary key |
   | episode_id | INTEGER (FK) | NO | - | Foreign key to episodes |
   | user_id | INTEGER (FK) | NO | - | Foreign key to users |
   | created_at | TIMESTAMP WITH TIME ZONE | NO | now() | When like was created |

   [... continue with full documentation from design doc Section 2.1]
   ```
3. Update `episodes` table "Referenced By": Add `episode_likes`
4. Update `users` table "Referenced By": Add `episode_likes`

**Update `docs/api-design.md`**:
1. Add to "Implemented Endpoint Summary" table:
   ```markdown
   | **Episode Likes** | 5 | Like/unlike episodes, get like counts, popular episodes | ✅ Complete |
   ```
2. Add new section "Episode Likes" with all 5 endpoints documented (from design doc Section 3.1)

#### Step 16: Commit Code
```bash
git add .
git commit -m "Implement F037-Part1: Episode Likes Backend

- Add episode_likes table with Alembic migration
- Add EpisodeLike model with constraints and indexes
- Add EpisodeLikeService with 5 core methods
- Add 5 API endpoints (like, unlike, get status, liked episodes, popular)
- Add 73+ tests with 85%+ coverage (8 model + 25 service + 30 API + 10 security)
- Update docs/db_datamodel.md (43 tables)
- Update docs/api-design.md (5 new endpoints)
- Integrate with F022 rate limiting (60/min writes, 300/min reads)

Test Results:
- All 73+ tests passing
- Coverage: 87% (exceeds 85% threshold)
- No linting errors (ruff clean)
- No security issues (bandit clean)
- Migration tested (upgrade + downgrade)

Ready for code review."
```

---

### 5. Code Quality Standards

#### Python/Backend Standards

**Type Hints Required**:
```python
async def like_episode(
    episode_id: int,
    user_id: int,
    db: AsyncSession
) -> tuple[bool, int]:
    """
    Like an episode (idempotent).

    Args:
        episode_id: Episode ID to like
        user_id: User ID performing the like
        db: Database session

    Returns:
        tuple[bool, int]: (is_new_like, total_like_count)

    Raises:
        HTTPException: If episode not found or user lacks access
    """
    # Implementation
```

**Async/Await**:
```python
# Use async for all database operations
async def _get_like_count(self, episode_id: int) -> int:
    result = await self.db.execute(
        select(func.count()).select_from(EpisodeLike).where(
            EpisodeLike.episode_id == episode_id
        )
    )
    return result.scalar() or 0
```

**Error Handling**:
```python
# Raise specific exceptions with clear messages
if not episode:
    raise HTTPException(404, f"Episode {episode_id} not found")

if not episode.podcast.is_public and episode.podcast.user_id != user_id:
    raise HTTPException(403, "Cannot like private episode")
```

**Logging with Structlog**:
```python
import structlog

logger = structlog.get_logger(__name__)

logger.info(
    "episode_liked",
    episode_id=episode_id,
    user_id=user_id,
    like_count=like_count,
    is_new_like=is_new
)
```

**Naming Conventions**:
- snake_case: Functions, variables, parameters
- PascalCase: Classes, Pydantic models
- UPPERCASE: Constants

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests before implementation
- Write implementation before tests (violates TDD)
- Commit code with failing tests
- Leave TODO comments in production code
- Hardcode values (use environment variables)
- Use string interpolation for SQL (use ORM parameterized queries)
- Commit secrets or API keys
- Skip database migration for schema changes
- Create endpoints without documenting in `docs/api-design.md`
- Modify database without updating `docs/db_datamodel.md`
- Deploy code with < 85% test coverage
- Ignore linting errors
- Ignore security scan findings (HIGH or CRITICAL)

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F037-Part1-implementation-report.md`

**Report Must Include**:
- **Summary**: What was implemented (1-2 paragraphs)
- **Files Created**:
  - `backend/app/models/episode_like.py`
  - `backend/app/services/episode_like_service.py`
  - `backend/app/schemas/episode_like.py`
  - `backend/app/api/v1/episode_likes.py`
  - `backend/alembic/versions/YYYY_MM_DD_HHMM_f037_part1_episode_likes.py`
  - Test files (4 files)
- **Files Modified**:
  - `backend/app/api/v1/episodes.py` (add like data to responses)
  - `backend/app/main.py` (register new router)
  - `docs/db_datamodel.md` (add episode_likes table)
  - `docs/api-design.md` (add 5 endpoints)
- **Database Changes**:
  - Added `episode_likes` table (43 total tables)
  - Added 4 indexes
  - Added 2 foreign keys with CASCADE delete
  - Added unique constraint on (episode_id, user_id)
- **API Endpoints Added**:
  - POST /api/v1/episodes/{id}/like
  - DELETE /api/v1/episodes/{id}/like
  - GET /api/v1/episodes/{id}/likes
  - GET /api/v1/users/me/liked-episodes
  - GET /api/v1/episodes/popular
- **Test Coverage Achieved**: X% (must be ≥ 85%)
- **Decisions Made**:
  - Chose Option A (no denormalization) for like counts (calculate via COUNT query)
  - Reason: Simplicity, accuracy, acceptable performance with proper indexes
  - Can migrate to Option B (denormalized column) if performance issues arise
- **Challenges Encountered**: (If any)
- **Deviations from Design Doc**: (If any, with justification)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

**1. Working Code**:
- [x] `backend/app/models/episode_like.py` - SQLAlchemy model
- [x] `backend/app/services/episode_like_service.py` - Service layer
- [x] `backend/app/schemas/episode_like.py` - Pydantic schemas
- [x] `backend/app/api/v1/episode_likes.py` - API router (5 endpoints)
- [x] `backend/alembic/versions/YYYY_MM_DD_HHMM_f037_part1_episode_likes.py` - Migration
- [x] `backend/tests/unit/models/test_episode_like.py` - Model tests
- [x] `backend/tests/unit/services/test_episode_like_service.py` - Service tests
- [x] `backend/tests/integration/test_episode_likes_api.py` - API tests
- [x] `backend/tests/security/test_episode_likes_security.py` - Security tests

**2. Documentation Updates**:
- [x] Updated `docs/db_datamodel.md` (table count, episode_likes table, referenced by)
- [x] Updated `docs/api-design.md` (5 new endpoints)

**3. Implementation Report**:
- [x] File: `docs/reports/F037-Part1-implementation-report.md`

**4. Verification Results**:
- [x] Test results: `pytest --cov` output showing ≥ 85% coverage
- [x] Linting results: `ruff check` (clean)
- [x] Type check results: `mypy` (clean)
- [x] Security scan: `bandit` (no HIGH/CRITICAL issues)
- [x] Migration test: `alembic upgrade head` + `alembic downgrade -1` (successful)

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate, 73+ tests)
✅ **Test coverage ≥ 85%** (verified via pytest --cov)
✅ **No linting errors** (ruff check clean)
✅ **No type errors** (mypy clean)
✅ **No security issues** (bandit clean, no HIGH/CRITICAL)
✅ **Database migration works** (upgrade + downgrade tested)
✅ **API endpoints documented** in docs/api-design.md
✅ **Database schema documented** in docs/db_datamodel.md
✅ **Implementation report complete**
✅ **All 5 API endpoints return correct responses**
✅ **Like/unlike idempotency verified** (multiple POST/DELETE don't error)
✅ **Authorization enforced** (cannot like private episodes)
✅ **Rate limiting integrated** (F022 integration verified)

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Document the blocker** in implementation report:
   - What went wrong?
   - What error message or behavior occurred?
   - What have you tried to resolve it?
2. **Isolate the problem**:
   - Can you reproduce it in a test?
   - What specific code causes the issue?
3. **Ask specific questions**:
   - Don't ask "It doesn't work" - explain what you expected vs what happened
   - Provide code snippets and error messages
4. **Do not leave broken code**:
   - Ensure tests pass for what IS implemented
   - Comment out incomplete parts if needed
5. **Mark incomplete parts** in the report

---

## Summary

**Your Task**: Implement F037-Part1 (Episode Likes Backend) following TDD

**Critical Requirements**:
- ✅ TDD: Tests before code (RED-GREEN-REFACTOR)
- ✅ 85%+ test coverage (73+ tests)
- ✅ Database migration + docs (episode_likes table, 4 indexes, 2 FKs)
- ✅ API documentation (5 new endpoints)
- ✅ Security best practices (auth, authz, validation, rate limiting)
- ✅ Implementation report

**Implementation Order**:
1. Migration → 2. Model + Tests → 3. Service + Tests → 4. Schemas → 5. API + Tests → 6. Security Tests → 7. Documentation → 8. Report

**Success = All tests pass + All checklists complete + 85%+ coverage**

Good luck! 🚀

---

**Prompt End**
