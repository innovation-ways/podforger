# Code Review Prompt: F056 - Recent Episodes Module (Backend)

**Feature ID**: F056
**Design Document**: `docs/design/F056-Recent-Episodes-Backend.md`
**Implementation Report**: `docs/reports/F056-backend-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-10

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: Recent Episodes Module (Backend)
**Design Document**: `docs/design/F056-Recent-Episodes-Backend.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [x] Design document: `docs/design/F056-Recent-Episodes-Backend.md`
- [x] Implementation report: `docs/reports/F056-backend-implementation-report.md`
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/db_datamodel.md` (verify table count updated)
- [x] `docs/api-design.md` (verify new endpoints documented)

**Understand**:
- Backend adds 3 new API endpoints
- Backend adds 1 new table (episode_status_mappings)
- Backend requires seed data (11 status mappings)
- All queries must use JOINs (no N+1)
- Test coverage must be ≥ 85%

---

## Review Stages

### Stage 1: Database Changes Verification ⚠️ CRITICAL

**Check**: Design doc Section 2 indicates YES for database changes.

#### 1.1 Alembic Migration Verification

**Commands**:
```bash
# List recent migrations
ls -la backend/alembic/versions/ | tail -3

# Check migration file exists
ls backend/alembic/versions/*f056*

# View migration content
cat backend/alembic/versions/*f056*
```

**Checklist**:
- [ ] Migration file exists: `2025_11_10_*_f056_add_episode_status_mappings.py`
- [ ] Migration has descriptive name
- [ ] `upgrade()` creates episode_status_mappings table
- [ ] `upgrade()` creates index idx_episode_status_mappings_db_status
- [ ] `downgrade()` drops index
- [ ] `downgrade()` drops table
- [ ] Table schema matches design doc (Section 2.2)

**Critical Issues** (FAIL if found):
- ❌ Migration file does not exist
- ❌ Migration downgrade() is empty or just `pass`
- ❌ Table schema doesn't match design doc

---

#### 1.2 Migration Testing

**Commands**:
```bash
cd backend

# Test upgrade
alembic upgrade head
echo $?  # Should be 0 (success)

# Check current version
alembic current

# Test downgrade
alembic downgrade -1
echo $?  # Should be 0

# Re-apply
alembic upgrade head
```

**Checklist**:
- [ ] `alembic upgrade head` succeeds (exit code 0)
- [ ] `alembic downgrade -1` succeeds (exit code 0)
- [ ] Migration is idempotent (can run multiple times)

**Critical Issues**:
- ❌ Migration upgrade fails
- ❌ Migration downgrade fails

---

#### 1.3 docs/db_datamodel.md Update

**Commands**:
```bash
# Check if modified
git diff docs/db_datamodel.md

# Check table count
grep "Table Count:" docs/db_datamodel.md

# Search for new table
grep -A 30 "episode_status_mappings" docs/db_datamodel.md
```

**Checklist**:
- [ ] `docs/db_datamodel.md` modified (in git diff)
- [ ] Table count updated: 42 → 43
- [ ] episode_status_mappings table documented
- [ ] All 8 fields documented (mapping_id, db_status, display_status, description, icon, color, created_date, updated_date)
- [ ] Indexes documented (pk + idx_episode_status_mappings_db_status)
- [ ] UNIQUE constraint documented (db_status)
- [ ] Documentation matches migration SQL

**Critical Issues**:
- ❌ docs/db_datamodel.md NOT updated
- ❌ Table count not updated
- ❌ Fields don't match migration

---

#### 1.4 Seed Data Verification

**Commands**:
```bash
# Check seed file exists
ls database/seed/F056_seed.sql

# View seed file
cat database/seed/F056_seed.sql

# Test seed file
psql -d podforger_test < database/seed/F056_seed.sql
echo $?  # Should be 0

# Verify data inserted
psql -d podforger_test -c "SELECT COUNT(*) FROM episode_status_mappings;"
# Should show 11

# Test idempotency (run again)
psql -d podforger_test < database/seed/F056_seed.sql
echo $?  # Should be 0
```

**Checklist**:
- [ ] Seed file exists: `database/seed/F056_seed.sql`
- [ ] Seed file uses ON CONFLICT DO UPDATE
- [ ] All 11 status mappings present (pending, script_generation, audio_generation, completed, failed, generating_content, generating_topics, writing_script, generating_audio, processing_audio, concatenating_audio)
- [ ] Each mapping has: db_status, display_status, icon, color
- [ ] Seed file runs without errors
- [ ] Running twice doesn't fail (idempotent)

**Critical Issues**:
- ❌ Seed file missing
- ❌ Seed file not idempotent
- ❌ Missing status mappings (less than 11)

---

### Stage 1 Summary

**Database Changes Review**: [ ] PASS  [ ] FAIL

**Critical Issues**: [List any]

---

## Stage 2: API Endpoint Alignment ⚠️ CRITICAL

**Check**: Design doc Section 3 indicates YES for API changes.

#### 2.1 Extract Backend Endpoints

**Commands**:
```bash
# Find new endpoints
cd backend
rg "@router\.get.*episodes/recent" app/
rg "@router\.get.*episodes\?" app/  # Note: query params endpoint
rg "@router\.get.*podcasts/count" app/
```

**Expected Endpoints**:
| Method | URL | File |
|--------|-----|------|
| GET | /api/v1/episodes/recent | app/api/v1/episodes.py |
| GET | /api/v1/episodes | app/api/v1/episodes.py |
| GET | /api/v1/podcasts/count | app/api/v1/podcasts.py |

**Checklist**:
- [ ] GET /api/v1/episodes/recent exists
- [ ] GET /api/v1/episodes exists (base episodes endpoint with filters)
- [ ] GET /api/v1/podcasts/count exists
- [ ] All endpoints require authentication (Depends(get_current_user_id))
- [ ] All endpoints use Pydantic response models

**Critical Issues**:
- ❌ Endpoint missing
- ❌ Endpoint not authenticated
- ❌ URL doesn't match design doc

---

#### 2.2 API Documentation

**Commands**:
```bash
# Check if api-design.md updated
git diff docs/api-design.md

# Search for new endpoints in docs
grep "GET /api/v1/episodes/recent" docs/api-design.md
grep "GET /api/v1/episodes" docs/api-design.md
grep "GET /api/v1/podcasts/count" docs/api-design.md
```

**Checklist**:
- [ ] `docs/api-design.md` modified
- [ ] All 3 endpoints documented
- [ ] Each endpoint has: description, auth requirements, query params, response schema, error codes
- [ ] Documentation matches implementation

**Critical Issues**:
- ❌ docs/api-design.md NOT updated
- ❌ Endpoint not documented
- ❌ Documentation doesn't match implementation

---

#### 2.3 Request/Response Schema Validation

**Manual Review**: For each endpoint, verify:

**GET /api/v1/episodes/recent**:
- [ ] Query param: `limit` (optional, int, default=5)
- [ ] Response includes: total, items[]
- [ ] Each item has: episode_id, podcast_id, podcast_title, podcast_cover_url, episode_number, title, description, status, display_status, status_icon, status_color, audio_duration_seconds, created_date, completed_date, published_date

**GET /api/v1/episodes**:
- [ ] Query params: page, per_page, podcast_id, status, date_from, date_to
- [ ] Response includes: total, page, per_page, items[]
- [ ] Pagination works (LIMIT/OFFSET)
- [ ] Filters work (podcast_id, status, date range)

**GET /api/v1/podcasts/count**:
- [ ] Response includes: count, has_podcasts

**Critical Issues**:
- ❌ Response schema doesn't match design doc
- ❌ Required fields missing

---

### Stage 2 Summary

**API Alignment Review**: [ ] PASS  [ ] FAIL

**Critical Issues**: [List any]

---

## Stage 3: TDD Compliance ⚠️ CRITICAL

#### 3.1 Test Execution

**Commands**:
```bash
cd backend
pytest -v

# Check for failures
pytest | grep "FAILED"

# Check for skipped
pytest | grep "SKIPPED"
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] No skipped tests
- [ ] Tests execute in < 30 seconds

**Critical Issues**:
- ❌ Any tests failing
- ❌ Tests skipped without justification

---

#### 3.2 Test Coverage

**Commands**:
```bash
cd backend
pytest --cov=app --cov-report=term-missing --cov-report=html

# Check overall coverage
pytest --cov=app --cov-report=term | grep "TOTAL"
```

**Checklist**:
- [ ] Overall coverage ≥ 85%
- [ ] New code coverage ≥ 85%
- [ ] Service methods tested (get_recent_episodes, get_all_episodes_filtered)
- [ ] API endpoints tested (integration tests)
- [ ] Error cases tested
- [ ] Edge cases tested (empty results, pagination boundaries)

**Coverage Breakdown**:
- Unit tests for EpisodeService: ≥ 18 tests
- Integration tests for API: ≥ 8 tests
- Model tests: ≥ 2 tests

**Critical Issues**:
- ❌ Coverage < 85%
- ❌ Service methods not tested
- ❌ API endpoints not tested

---

#### 3.3 N+1 Query Check

**Manual Review**: Check service implementation for N+1 queries

**Commands**:
```bash
# Search for get_recent_episodes implementation
rg -A 50 "async def get_recent_episodes" backend/app/services/
```

**Checklist**:
- [ ] Uses single query with JOIN for podcasts table
- [ ] Uses LEFT JOIN for episode_status_mappings
- [ ] No loops that execute queries (N+1 pattern)
- [ ] Count query separate from data query (acceptable)

**Example GOOD query**:
```python
query = (
    select(Episode, Podcast.title, EpisodeStatusMapping.display_status)
    .join(Podcast)
    .outerjoin(EpisodeStatusMapping)
    .where(Podcast.user_id == user_id)
)
```

**Example BAD query** (N+1):
```python
episodes = await get_all_episodes()
for episode in episodes:
    podcast = await get_podcast(episode.podcast_id)  # N+1!
```

**Critical Issues**:
- ❌ N+1 query detected

---

### Stage 3 Summary

**TDD Compliance Review**: [ ] PASS  [ ] FAIL

**Test Coverage**: XX%

**Critical Issues**: [List any]

---

## Stage 4: Security Review ⚠️ HIGH

#### 4.1 Security Scan

**Commands**:
```bash
cd backend
bandit -r app/ -ll  # High/Critical only
```

**Checklist**:
- [ ] No CRITICAL severity issues
- [ ] No HIGH severity issues

**Critical Issues**:
- ❌ CRITICAL severity found

**High Issues**:
- 🟠 HIGH severity found

---

#### 4.2 SQL Injection Check

**Commands**:
```bash
# Search for string interpolation in SQL
rg 'f".*SELECT' backend/app/
rg 'f".*INSERT' backend/app/
rg 'f".*UPDATE' backend/app/
```

**Checklist**:
- [ ] All queries use SQLAlchemy (parameterized)
- [ ] No string interpolation in queries

**Critical Issues**:
- ❌ SQL injection vulnerability

---

#### 4.3 Authorization Check

**Manual Review**: Verify user can only see own episodes

**Check**:
```python
# In get_recent_episodes:
.where(Podcast.user_id == user_id)  # Must filter by user_id

# In API endpoint:
user_id: int = Depends(get_current_user_id)  # Must get user from JWT
```

**Checklist**:
- [ ] Endpoints filter by authenticated user_id
- [ ] User cannot access other users' episodes

**Critical Issues**:
- ❌ Authorization bypass (user can see other users' data)

---

### Stage 4 Summary

**Security Review**: [ ] PASS  [ ] FAIL

**Critical Issues**: [List any]

---

## Stage 5: Code Quality Review 📊 MEDIUM

#### 5.1 Linting

**Commands**:
```bash
cd backend
ruff check app/
mypy app/
```

**Checklist**:
- [ ] Ruff passes (no errors)
- [ ] MyPy passes (no type errors)

**Medium Issues**:
- 🟡 Linting errors found

---

#### 5.2 Docstrings

**Manual Review**: Check service methods have docstrings

**Example**:
```python
async def get_recent_episodes(self, user_id: int, limit: int = 5) -> Dict:
    """
    Get recent episodes for user.

    Args:
        user_id: User ID
        limit: Max episodes

    Returns:
        Dict with total and items
    """
```

**Checklist**:
- [ ] All public methods have docstrings
- [ ] Docstrings follow Google style
- [ ] Args, Returns, Raises documented

**Medium Issues**:
- 🟡 Missing docstrings

---

### Stage 5 Summary

**Code Quality Review**: [ ] PASS  [ ] ACCEPTABLE

**Medium Issues**: [List any]

---

## Stage 6: Performance Review 📊 MEDIUM

#### 6.1 Query Performance

**Manual Review**: Check query patterns

**Checklist**:
- [ ] Single query with JOINs (not multiple queries)
- [ ] Index used: idx_episode_status_mappings_db_status
- [ ] Pagination implemented (LIMIT/OFFSET)

**Medium Issues**:
- 🟡 Could optimize query

---

### Stage 6 Summary

**Performance Review**: [ ] GOOD  [ ] ACCEPTABLE

---

## Final Review Decision

### Review Summary

**Stage 1: Database Changes**: [ ] PASS  [ ] FAIL
**Stage 2: API Alignment**: [ ] PASS  [ ] FAIL
**Stage 3: TDD Compliance**: [ ] PASS  [ ] FAIL
**Stage 4: Security**: [ ] PASS  [ ] FAIL
**Stage 5: Code Quality**: [ ] PASS  [ ] ACCEPTABLE
**Stage 6: Performance**: [ ] GOOD  [ ] ACCEPTABLE

### Issues Found

**CRITICAL Issues** (must fix):
1. [Issue]

**HIGH Issues** (should fix):
1. [Issue]

**MEDIUM Issues** (can defer):
1. [Issue]

### PASS/FAIL Decision

**Decision**: [ ] ✅ PASS  [ ] ❌ FAIL

**Justification**: [Explain]

---

## Output: Code Review Report

Generate report at: `docs/reports/F056-backend-code-review-report.md`

**Include**:
- All stage summaries
- All issues categorized by severity
- PASS/FAIL decision
- Test coverage percentage
- Recommendations

---

**Review Prompt End**
