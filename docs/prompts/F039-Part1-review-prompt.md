# Code Review Prompt: F039-Part1 - Trending/Popular Algorithm - Backend Implementation

**Feature ID**: F039-Part1
**Design Document**: `docs/design/F039-Part1-Backend-Algorithm-Database.md`
**Implementation Report**: `docs/reports/F039-Part1-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the backend implementation of PodForger's trending and popularity algorithm.

**Feature**: Trending/Popular Algorithm - Backend Algorithm & Database Implementation
**Design Document**: `docs/design/F039-Part1-Backend-Algorithm-Database.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [x] Design document: `docs/design/F039-Part1-Backend-Algorithm-Database.md`
- [x] Implementation report: `docs/reports/F039-Part1-implementation-report.md`
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards and severity levels)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/db_datamodel.md` (database schema reference)
- [x] `docs/api-design.md` (API design standards)

**Understand**:
- What was supposed to be implemented? (Trending algorithm, materialized views, 5 API endpoints, scheduled refresh)
- What was actually implemented? (Per implementation report)
- What are the critical verification points? (Database migration, API alignment, algorithm correctness)
- What are the acceptance criteria? (Section 10 of design doc)

---

### 2. Review Process

You will review the code in **7 stages**, each with specific checklists and verification steps:

```
Stage 1: Database Changes Verification ⚠️ CRITICAL
Stage 2: API Endpoint Alignment ⚠️ CRITICAL
Stage 3: TDD Compliance ⚠️ CRITICAL
Stage 4: Algorithm Correctness ⚠️ HIGH
Stage 5: Security Review ⚠️ HIGH
Stage 6: Code Quality Review 📊 MEDIUM
Stage 7: Performance Review 📊 MEDIUM
```

For each stage, you will:
1. Run verification commands
2. Check against checklists
3. Document findings with severity levels (CRITICAL/HIGH/MEDIUM/LOW)
4. Make PASS/FAIL determination for that stage

**FINAL DECISION**: PASS only if ALL CRITICAL and HIGH stages pass.

---

## Stage 1: Database Changes Verification ⚠️ CRITICAL

### 1.1 Alembic Migration Verification

**Commands to Run**:
```bash
# List recent migrations
ls -la backend/alembic/versions/ | tail -5

# Check for F039 Part1 migration
ls backend/alembic/versions/*f039_part1*

# View migration file
cat backend/alembic/versions/*f039_part1_trending_algorithm.py
```

**Checklist**:
- [ ] Migration file exists: `2025_11_09_1400_f039_part1_trending_algorithm.py`
- [ ] Migration has descriptive name (not generic)
- [ ] `upgrade()` function creates:
  - [ ] `trending_algorithm_config` table
  - [ ] 9 seed parameter rows
  - [ ] `trending_episodes` materialized view
  - [ ] `popular_podcasts` materialized view
  - [ ] Indexes on materialized views (UNIQUE + DESC score indexes)
- [ ] `downgrade()` function drops:
  - [ ] `popular_podcasts` materialized view
  - [ ] `trending_episodes` materialized view
  - [ ] `trending_algorithm_config` table
- [ ] Migration SQL matches design doc Section 2.4 exactly

**Critical Issues** (AUTO-FAIL):
- ❌ **Migration file does not exist**
- ❌ **Migration `downgrade()` is empty or just `pass`**
- ❌ **Migration `upgrade()` doesn't create materialized views**
- ❌ **Seed data missing (< 9 config parameters)**

---

### 1.2 Migration Testing Verification

**Commands to Run**:
```bash
cd backend

# Test upgrade
alembic upgrade head

# Verify current version
alembic current

# Verify tables/views created
psql -U podforger -d podforger -c "\d trending_algorithm_config"
psql -U podforger -d podforger -c "\d trending_episodes"
psql -U podforger -d podforger -c "\d popular_podcasts"

# Verify seed data
psql -U podforger -d podforger -c "SELECT COUNT(*) FROM trending_algorithm_config"  # Should be 9

# Test downgrade (rollback)
alembic downgrade -1

# Verify tables/views removed
psql -U podforger -d podforger -c "\d trending_algorithm_config"  # Should error: relation does not exist

# Upgrade again
alembic upgrade head
```

**Checklist**:
- [ ] `alembic upgrade head` executes without errors
- [ ] `trending_algorithm_config` table created with 9 rows
- [ ] `trending_episodes` materialized view created
- [ ] `popular_podcasts` materialized view created
- [ ] Indexes created successfully
- [ ] `alembic downgrade -1` executes without errors (rollback works)
- [ ] Database schema clean after rollback (no orphaned objects)

**Critical Issues** (AUTO-FAIL):
- ❌ **Migration upgrade fails with SQL error**
- ❌ **Migration downgrade fails (rollback broken)**
- ❌ **Seed data count ≠ 9**

---

### 1.3 Materialized View Concurrent Refresh Verification

**Commands to Run**:
```bash
# Test concurrent refresh (requires UNIQUE index)
psql -U podforger -d podforger -c "REFRESH MATERIALIZED VIEW CONCURRENTLY trending_episodes"
psql -U podforger -d podforger -c "REFRESH MATERIALIZED VIEW CONCURRENTLY popular_podcasts"

# Verify indexes exist (required for CONCURRENTLY)
psql -U podforger -d podforger -c "\d+ trending_episodes" | grep UNIQUE
psql -U podforger -d podforger -c "\d+ popular_podcasts" | grep UNIQUE
```

**Checklist**:
- [ ] `REFRESH MATERIALIZED VIEW CONCURRENTLY trending_episodes` succeeds
- [ ] `REFRESH MATERIALIZED VIEW CONCURRENTLY popular_podcasts` succeeds
- [ ] UNIQUE index exists on `trending_episodes(episode_id)`
- [ ] UNIQUE index exists on `popular_podcasts(podcast_id)`
- [ ] No errors during concurrent refresh

**Critical Issues** (AUTO-FAIL):
- ❌ **Concurrent refresh fails due to missing UNIQUE index**
- ❌ **Materialized view refresh errors**

---

### 1.4 docs/db_datamodel.md Update Verification

**Commands to Run**:
```bash
# Check if db_datamodel.md was modified
git diff docs/db_datamodel.md

# Verify new section exists
rg "Materialized Views" docs/db_datamodel.md

# Verify table count updated
rg "Table Count:" docs/db_datamodel.md
```

**Checklist**:
- [ ] `docs/db_datamodel.md` has been modified (in git)
- [ ] Table count updated in header (+1 new table: `trending_algorithm_config`)
- [ ] New section "Materialized Views" added after "Topics & Research Tables"
- [ ] `trending_episodes` materialized view documented with:
  - [ ] All fields (episode_id, podcast_id, trending_score, etc.)
  - [ ] Field types and descriptions
  - [ ] All indexes listed
  - [ ] Refresh strategy documented ("Refresh hourly via cron")
- [ ] `popular_podcasts` materialized view documented
- [ ] `trending_algorithm_config` table documented with:
  - [ ] All fields (config_id, parameter_name, parameter_value, etc.)
  - [ ] Foreign key to users(user_id)
  - [ ] Indexes listed

**Critical Issues** (AUTO-FAIL):
- ❌ **`docs/db_datamodel.md` NOT modified**
- ❌ **Table count NOT updated**
- ❌ **Materialized views NOT documented**

---

### 1.5 Stage 1 Pass/Fail Decision

**Pass Criteria**: ALL checklists complete + ZERO critical issues

**Decision**:
- [ ] **PASS** - All database changes verified, migration works, documentation updated
- [ ] **FAIL** - Critical issues found (document in findings)

---

## Stage 2: API Endpoint Alignment ⚠️ CRITICAL

### 2.1 Endpoint Implementation Verification

**Commands to Run**:
```bash
# Check API router file exists
ls backend/app/api/v1/trending.py

# Search for endpoint decorators
rg "@router\.(get|post|patch)" backend/app/api/v1/trending.py

# Verify router registration in main.py
rg "trending" backend/app/main.py
```

**Checklist - All 5 Endpoints Implemented**:
- [ ] `GET /api/v1/public/trending/episodes` exists
- [ ] `GET /api/v1/public/popular/podcasts` exists
- [ ] `GET /api/v1/admin/trending/config` exists
- [ ] `PATCH /api/v1/admin/trending/config/{parameter_name}` exists
- [ ] `POST /api/v1/admin/trending/refresh` exists
- [ ] Router registered in `backend/app/main.py`: `app.include_router(trending_router)`

**Critical Issues** (AUTO-FAIL):
- ❌ **Any of the 5 endpoints missing**
- ❌ **Router not registered in main.py**

---

### 2.2 Endpoint Manual Testing

**Commands to Run**:
```bash
# Start FastAPI server
cd backend
uvicorn app.main:app --reload &

# Test public endpoints (no auth)
curl -s http://localhost:8000/api/v1/public/trending/episodes?limit=10 | jq .
curl -s http://localhost:8000/api/v1/public/popular/podcasts?limit=10 | jq .

# Test admin endpoints (requires auth token)
# First, login as admin to get JWT token
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@podforger.com","password":"admin_password"}' \
  | jq -r .access_token)

# Test admin config endpoint
curl -s -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/v1/admin/trending/config | jq .

# Test admin config update
curl -s -X PATCH -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"parameter_value": 1.5}' \
  http://localhost:8000/api/v1/admin/trending/config/weight_listens_7d | jq .

# Test admin manual refresh
curl -s -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"view_name": "trending_episodes"}' \
  http://localhost:8000/api/v1/admin/trending/refresh | jq .
```

**Checklist**:
- [ ] `GET /api/v1/public/trending/episodes` returns 200 OK
- [ ] Response schema matches design doc Section 3.1.1 (episodes array, pagination, metadata)
- [ ] `GET /api/v1/public/popular/podcasts` returns 200 OK
- [ ] Response schema matches design doc Section 3.1.2
- [ ] `GET /api/v1/admin/trending/config` returns 401 without auth, 200 with admin token
- [ ] `PATCH /api/v1/admin/trending/config/{param}` updates parameter and returns 200
- [ ] `POST /api/v1/admin/trending/refresh` returns 200 and triggers refresh

**Critical Issues** (AUTO-FAIL):
- ❌ **Any endpoint returns 500 Internal Server Error**
- ❌ **Response schema doesn't match design doc**
- ❌ **Admin endpoints accessible without authentication**

---

### 2.3 docs/api-design.md Update Verification

**Commands to Run**:
```bash
# Check if api-design.md was modified
git diff docs/api-design.md

# Search for trending section
rg "Trending.*Discovery.*API" docs/api-design.md
```

**Checklist**:
- [ ] `docs/api-design.md` has been modified (in git)
- [ ] New section "Trending & Discovery APIs" added
- [ ] All 5 endpoints documented with:
  - [ ] Endpoint path and method (GET/POST/PATCH)
  - [ ] Description
  - [ ] Authentication requirements (public vs admin)
  - [ ] Request parameters/body
  - [ ] Response schema (200 OK)
  - [ ] Error responses (400, 401, 403, 404, 500)
  - [ ] Example curl request
  - [ ] Example JSON response

**Critical Issues** (AUTO-FAIL):
- ❌ **`docs/api-design.md` NOT modified**
- ❌ **Any of the 5 endpoints NOT documented**

---

### 2.4 Stage 2 Pass/Fail Decision

**Pass Criteria**: ALL endpoints implemented and tested + Documentation updated + ZERO critical issues

**Decision**:
- [ ] **PASS** - All API endpoints verified, responses match design, documentation updated
- [ ] **FAIL** - Critical issues found (document in findings)

---

## Stage 3: TDD Compliance ⚠️ CRITICAL

### 3.1 Test Coverage Verification

**Commands to Run**:
```bash
cd backend

# Run tests with coverage
pytest tests/unit/services/test_trending_score_service.py \
       tests/unit/services/test_algorithm_config_service.py \
       tests/integration/api/test_trending_api.py \
       tests/integration/test_trending_algorithm_accuracy.py \
       tests/performance/test_trending_query_performance.py \
       --cov=app/services/trending_score_service \
       --cov=app/services/algorithm_config_service \
       --cov=app/api/v1/trending \
       --cov=app/tasks/trending_refresh_task \
       --cov-report=html \
       --cov-report=term-missing

# View coverage report
open htmlcov/index.html
```

**Checklist**:
- [ ] Test files exist:
  - [ ] `tests/unit/services/test_trending_score_service.py`
  - [ ] `tests/unit/services/test_algorithm_config_service.py`
  - [ ] `tests/integration/api/test_trending_api.py`
  - [ ] `tests/integration/test_trending_algorithm_accuracy.py`
  - [ ] `tests/performance/test_trending_query_performance.py`
- [ ] Total test count ≥ 60 tests (see design doc Section 5)
- [ ] Coverage report shows:
  - [ ] `trending_score_service.py`: ≥ 85%
  - [ ] `algorithm_config_service.py`: ≥ 85%
  - [ ] `trending.py` (API router): ≥ 85%
  - [ ] `trending_refresh_task.py`: ≥ 85%
- [ ] Overall coverage ≥ 85%
- [ ] No critical paths untested (check coverage report for red lines)

**Critical Issues** (AUTO-FAIL):
- ❌ **Test coverage < 85%**
- ❌ **Any tests failing**
- ❌ **Critical code paths not tested (e.g., trending score calculation)**

---

### 3.2 Test Quality Verification

**Commands to Run**:
```bash
# Run all tests
pytest backend/tests/ -v

# Check for skipped tests
pytest backend/tests/ -v | grep SKIPPED

# Check for test names (should be descriptive)
rg "def test_" backend/tests/unit/services/test_trending_score_service.py
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] No skipped tests (unless explicitly justified in comments)
- [ ] Test names are descriptive (e.g., `test_trending_score_with_recency_bonus_applied`)
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests cover:
  - [ ] Happy path scenarios
  - [ ] Error scenarios (invalid inputs, missing data)
  - [ ] Edge cases (zero engagement, very old episodes)
  - [ ] Algorithm correctness (score calculation)
  - [ ] Admin authorization (403 for non-admin)

**Example of Good Test**:
```python
@pytest.mark.asyncio
async def test_trending_score_with_recency_bonus_applied(test_db):
    """Test that recency bonus is applied to episodes published ≤ 3 days ago"""
    # Arrange: Create recent episode
    episode = await create_test_episode(
        test_db,
        published_date=datetime.utcnow() - timedelta(days=2)  # 2 days ago
    )

    # Act: Calculate score
    service = TrendingScoreService(test_db)
    score = await service.calculate_trending_score(episode.episode_id)

    # Assert: Score includes recency bonus (10.0)
    assert score >= 10.0  # At least the recency bonus
```

**Critical Issues** (AUTO-FAIL):
- ❌ **Any tests failing**
- ❌ **No tests for error handling**
- ❌ **Algorithm logic not tested**

---

### 3.3 Stage 3 Pass/Fail Decision

**Pass Criteria**: Coverage ≥ 85% + All tests pass + Good test quality + ZERO critical issues

**Decision**:
- [ ] **PASS** - TDD compliance verified, tests comprehensive, all passing
- [ ] **FAIL** - Critical issues found (document in findings)

---

## Stage 4: Algorithm Correctness ⚠️ HIGH

### 4.1 Trending Score Calculation Verification

**Commands to Run**:
```bash
# Manually test trending score calculation
python3 << 'EOF'
import asyncio
from app.services.trending_score_service import TrendingScoreService
from app.core.database import get_async_session

async def test_score():
    async with get_async_session() as db:
        service = TrendingScoreService(db)

        # Get trending episodes
        result = await service.get_trending_episodes(limit=10)

        # Print scores
        for ep in result['episodes']:
            print(f"Episode: {ep['episode_title']}")
            print(f"  Trending Score: {ep['trending_score']}")
            print(f"  Metrics: listens={ep['engagement_metrics']['listens_7d']}, "
                  f"likes={ep['engagement_metrics']['likes_7d']}, "
                  f"days_old={ep['days_since_published']}")
            print()

asyncio.run(test_score())
EOF
```

**Checklist - Algorithm Components**:
- [ ] Algorithm uses configurable weights from `trending_algorithm_config` table
- [ ] Trending score formula matches design doc:
  ```
  (listens_7d * weight_listens_7d) +
  (likes_7d * weight_likes_7d) +
  (subscriptions_7d * weight_subscriptions_7d) +
  (avg_rating * rating_count * weight_rating_quality) +
  recency_bonus (if days_since_published ≤ 3)
  ```
- [ ] Recency bonus applied correctly (10.0 for episodes ≤ 3 days old)
- [ ] Recency bonus NOT applied to older episodes (> 3 days)
- [ ] Scores are numerically sensible:
  - [ ] High engagement episodes have higher scores
  - [ ] Recent episodes have bonus applied
  - [ ] Zero-engagement episodes have score ≈ 0 (or just recency bonus)

**Verify with Sample Data**:
```python
# Example expected score calculation:
# Episode published 2 days ago with:
# - 100 listens (100 * 1.0 = 100)
# - 50 likes (50 * 2.0 = 100)
# - 10 subscriptions (10 * 5.0 = 50)
# - Avg rating 4.5, rating count 20 (4.5 * 20 * 0.5 = 45)
# - Recency bonus (≤ 3 days): 10
# Expected score: 100 + 100 + 50 + 45 + 10 = 305

# Verify this manually or with tests
```

**High-Severity Issues** (FAIL if not addressed):
- ⚠️ **Algorithm doesn't use configurable weights (hardcoded values)**
- ⚠️ **Recency bonus not applied correctly**
- ⚠️ **Score calculation doesn't match design doc formula**

---

### 4.2 Popular Podcasts Algorithm Verification

**Checklist**:
- [ ] Popular podcasts algorithm aggregates episode statistics
- [ ] Popularity score formula matches design doc:
  ```
  (total_listens * popular_weight_listens) +
  (total_likes * popular_weight_likes) +
  (subscriber_count * popular_weight_subscribers) +
  (avg_episode_rating * total_episodes * popular_weight_quality)
  ```
- [ ] Uses different weights than trending (popular_weight_* parameters)
- [ ] Only includes podcasts with at least 1 episode

**High-Severity Issues** (FAIL if not addressed):
- ⚠️ **Popularity algorithm doesn't match design doc**
- ⚠️ **Empty podcasts included in popular list**

---

### 4.3 Stage 4 Pass/Fail Decision

**Pass Criteria**: Algorithm calculations correct + Uses configurable weights + Matches design doc

**Decision**:
- [ ] **PASS** - Algorithm correctness verified
- [ ] **FAIL** - High-severity issues found (document in findings)

---

## Stage 5: Security Review ⚠️ HIGH

### 5.1 Authentication & Authorization Verification

**Commands to Run**:
```bash
# Test admin endpoints without auth (should fail)
curl -s http://localhost:8000/api/v1/admin/trending/config

# Test admin endpoints with non-admin user (should fail)
curl -s -H "Authorization: Bearer NON_ADMIN_TOKEN" \
  http://localhost:8000/api/v1/admin/trending/config

# Verify code uses authorization dependency
rg "require_role.*admin" backend/app/api/v1/trending.py
```

**Checklist**:
- [ ] Public endpoints accessible without auth:
  - [ ] `GET /api/v1/public/trending/episodes`
  - [ ] `GET /api/v1/public/popular/podcasts`
- [ ] Admin endpoints require authentication:
  - [ ] `GET /api/v1/admin/trending/config` returns 401 without token
  - [ ] `PATCH /api/v1/admin/trending/config/{param}` returns 401 without token
  - [ ] `POST /api/v1/admin/trending/refresh` returns 401 without token
- [ ] Admin endpoints require admin role:
  - [ ] Returns 403 Forbidden for non-admin users
  - [ ] Code uses `Depends(require_role("admin"))` dependency
- [ ] No authentication bypass vulnerabilities

**High-Severity Issues** (FAIL if not addressed):
- ⚠️ **Admin endpoints accessible without authentication**
- ⚠️ **Admin endpoints accessible to non-admin users**

---

### 5.2 Input Validation Verification

**Commands to Run**:
```bash
# Test invalid limit (> 100)
curl -s "http://localhost:8000/api/v1/public/trending/episodes?limit=999"  # Should return 400

# Test invalid offset (< 0)
curl -s "http://localhost:8000/api/v1/public/trending/episodes?offset=-10"  # Should return 400

# Test invalid parameter value (out of range)
curl -s -X PATCH -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"parameter_value": 999}' \
  http://localhost:8000/api/v1/admin/trending/config/weight_listens_7d  # Should return 400
```

**Checklist**:
- [ ] Query parameter validation:
  - [ ] `limit`: Must be 1 ≤ limit ≤ 100 (returns 400 if violated)
  - [ ] `offset`: Must be ≥ 0 (returns 400 if violated)
  - [ ] `language`: Max length 10 characters
  - [ ] `min_score`: Must be ≥ 0
- [ ] Config update validation:
  - [ ] `parameter_value` must be within min_value and max_value range
  - [ ] Returns 400 Bad Request if out of range
  - [ ] Returns 404 Not Found if parameter_name doesn't exist

**High-Severity Issues** (FAIL if not addressed):
- ⚠️ **No input validation (accepts invalid values)**
- ⚠️ **SQL injection vulnerability (unlikely with ORM, but check raw SQL)**

---

### 5.3 Security Scan

**Commands to Run**:
```bash
# Run Bandit security scanner
bandit -r backend/app/services/trending_score_service.py
bandit -r backend/app/services/algorithm_config_service.py
bandit -r backend/app/api/v1/trending.py
bandit -r backend/app/tasks/trending_refresh_task.py
```

**Checklist**:
- [ ] Bandit scan shows no HIGH or CRITICAL severity issues
- [ ] No hardcoded secrets or API keys
- [ ] No use of `eval()` or `exec()`
- [ ] No SQL injection vulnerabilities (parameterized queries only)

**High-Severity Issues** (FAIL if not addressed):
- ⚠️ **Bandit reports HIGH or CRITICAL severity**
- ⚠️ **Hardcoded secrets found**

---

### 5.4 Stage 5 Pass/Fail Decision

**Pass Criteria**: Authentication correct + Input validation + Security scan clean

**Decision**:
- [ ] **PASS** - Security review passed
- [ ] **FAIL** - High-severity security issues found (document in findings)

---

## Stage 6: Code Quality Review 📊 MEDIUM

### 6.1 Linting Verification

**Commands to Run**:
```bash
cd backend

# Run ruff linter
ruff check app/services/trending_score_service.py
ruff check app/services/algorithm_config_service.py
ruff check app/api/v1/trending.py
ruff check app/tasks/trending_refresh_task.py
ruff check app/models/trending_algorithm_config.py
ruff check app/models/trending_episode.py
```

**Checklist**:
- [ ] Ruff check passes with zero errors
- [ ] Ruff check passes with zero warnings (or warnings are justified)
- [ ] No unused imports
- [ ] No undefined variables
- [ ] Proper indentation and formatting

**Medium-Severity Issues** (Document but don't auto-fail):
- ⚪ Linting warnings present (ask developer to fix)
- ⚪ Code formatting inconsistencies

---

### 6.2 Type Checking Verification

**Commands to Run**:
```bash
# Run mypy type checker
mypy backend/app/services/trending_score_service.py
mypy backend/app/services/algorithm_config_service.py
mypy backend/app/api/v1/trending.py
```

**Checklist**:
- [ ] Mypy passes with zero errors
- [ ] All function signatures have type hints
- [ ] Return types specified for all functions
- [ ] No `Any` types (or justified)

**Medium-Severity Issues** (Document but don't auto-fail):
- ⚪ Missing type hints on some functions
- ⚪ Mypy errors (not critical but should be fixed)

---

### 6.3 Code Structure & Documentation

**Checklist**:
- [ ] All services have class docstrings
- [ ] All public methods have Google-style docstrings:
  ```python
  def method(self, arg: str) -> int:
      """
      One-line summary.

      Args:
          arg: Argument description

      Returns:
          Return value description

      Raises:
          ValueError: When X happens
      """
  ```
- [ ] API endpoints have FastAPI description/summary
- [ ] Complex logic has inline comments explaining "why" (not "what")
- [ ] No TODO comments in production code
- [ ] No commented-out code blocks

**Medium-Severity Issues** (Document but don't auto-fail):
- ⚪ Missing docstrings on some methods
- ⚪ TODO comments found (should use GitHub issues instead)
- ⚪ Commented-out code (should be removed)

---

### 6.4 Stage 6 Pass/Fail Decision

**Pass Criteria**: Linting passes + Type checking clean + Good documentation

**Decision**:
- [ ] **PASS** - Code quality meets standards
- [ ] **CONCERNS** - Medium-severity issues noted (suggest improvements)

---

## Stage 7: Performance Review 📊 MEDIUM

### 7.1 API Response Time Testing

**Commands to Run**:
```bash
# Install Apache Bench if needed
sudo apt-get install apache2-utils

# Test trending episodes endpoint
ab -n 100 -c 10 http://localhost:8000/api/v1/public/trending/episodes?limit=20

# Test popular podcasts endpoint
ab -n 100 -c 10 http://localhost:8000/api/v1/public/popular/podcasts?limit=20
```

**Checklist**:
- [ ] `GET /api/v1/public/trending/episodes` responds < 100ms (p95)
- [ ] `GET /api/v1/public/popular/podcasts` responds < 100ms (p95)
- [ ] Performance tests pass (see `tests/performance/test_trending_query_performance.py`)
- [ ] No N+1 query issues (check query logs)

**Performance Targets** (from design doc Section 7):
- API response time: < 100ms p95 ✅
- Materialized view refresh: < 60s (with 50K episodes) ✅

**Medium-Severity Issues** (Document but don't auto-fail):
- ⚪ API response time > 100ms (but < 500ms) - acceptable but should optimize
- ⚪ Materialized view refresh > 60s - may need optimization

---

### 7.2 Database Query Performance

**Commands to Run**:
```bash
# Check query execution plan
psql -U podforger -d podforger << 'EOF'
EXPLAIN ANALYZE
SELECT * FROM trending_episodes
ORDER BY trending_score DESC
LIMIT 20;
EOF

# Check index usage
psql -U podforger -d podforger -c "\d+ trending_episodes"
```

**Checklist**:
- [ ] Query uses `Index Scan` (not `Seq Scan`) for ORDER BY trending_score
- [ ] All indexes exist as per design doc:
  - [ ] `idx_trending_episodes_episode_id` (UNIQUE)
  - [ ] `idx_trending_episodes_score_desc` (DESC)
  - [ ] `idx_trending_episodes_podcast_id`
  - [ ] `idx_trending_episodes_published_date`
- [ ] Query execution time < 100ms (from EXPLAIN ANALYZE)

**Medium-Severity Issues** (Document but don't auto-fail):
- ⚪ Sequential scan used (missing index - should be added)
- ⚪ Query slower than expected (but within acceptable limits)

---

### 7.3 Materialized View Refresh Performance

**Commands to Run**:
```bash
# Time the refresh
time psql -U podforger -d podforger -c "REFRESH MATERIALIZED VIEW CONCURRENTLY trending_episodes"
time psql -U podforger -d podforger -c "REFRESH MATERIALIZED VIEW CONCURRENTLY popular_podcasts"
```

**Checklist**:
- [ ] `trending_episodes` refresh completes < 60s (or within acceptable time for current data volume)
- [ ] `popular_podcasts` refresh completes < 60s
- [ ] Concurrent refresh doesn't block read queries (test by querying view during refresh)

**Medium-Severity Issues** (Document but don't auto-fail):
- ⚪ Refresh time > 60s (note current data volume - may be acceptable)

---

### 7.4 Stage 7 Pass/Fail Decision

**Pass Criteria**: Performance targets met or close + No blocking issues

**Decision**:
- [ ] **PASS** - Performance acceptable
- [ ] **CONCERNS** - Performance issues noted (suggest optimizations)

---

## Final Review Report

### Instructions for Generating Final Report

After completing all 7 stages, generate a comprehensive code review report in:
**File**: `docs/reports/F039-Part1-code-review-report.md`

**Report Structure**:
```markdown
# Code Review Report: F039-Part1 - Trending Algorithm Backend

**Review Date**: YYYY-MM-DD
**Reviewer**: AI Code Reviewer Agent
**Status**: PASS / FAIL
**Overall Severity**: [CRITICAL/HIGH/MEDIUM/LOW issues found]

---

## Executive Summary

[1-2 paragraphs: What was reviewed, overall assessment]

---

## Stage 1: Database Changes Verification ⚠️ CRITICAL

**Status**: PASS / FAIL

**Findings**:
- ✅ Migration file exists and is correct
- ✅ Migration tested successfully
- ❌ [Critical issue found - describe]

**Critical Issues**:
- [List any CRITICAL issues]

---

## Stage 2: API Endpoint Alignment ⚠️ CRITICAL

**Status**: PASS / FAIL

**Findings**:
- [Detailed findings]

**Critical Issues**:
- [List any CRITICAL issues]

---

[... Continue for all 7 stages ...]

---

## Summary of Issues

| Severity | Count | Issues |
|----------|-------|--------|
| CRITICAL | 0     | -      |
| HIGH     | 0     | -      |
| MEDIUM   | 2     | Missing docstrings, Minor lint warnings |
| LOW      | 1     | Variable naming suggestion |

---

## Final Decision

**PASS Criteria**: Zero CRITICAL issues + Zero HIGH issues

**Decision**: **PASS** / **FAIL**

**Reasoning**:
[Explain final decision]

---

## Recommendations

1. [Recommendation 1]
2. [Recommendation 2]

---

## Next Steps

- [ ] If PASS: Proceed to Part 2 (Frontend Integration)
- [ ] If FAIL: Developer Agent must fix critical/high issues, then re-review

---

**Review Completed**: YYYY-MM-DD HH:MM:SS
```

---

### Final Decision Logic

**PASS** if:
- ✅ Stage 1 (Database): PASS
- ✅ Stage 2 (API Alignment): PASS
- ✅ Stage 3 (TDD Compliance): PASS
- ✅ Stage 4 (Algorithm Correctness): PASS
- ✅ Stage 5 (Security): PASS
- ✅ Stages 6-7 (Code Quality/Performance): PASS or CONCERNS (not FAIL)

**FAIL** if:
- ❌ ANY of Stages 1-5 has CRITICAL or HIGH issues
- ❌ Multiple MEDIUM issues across stages (use judgment)

---

**Document End**
