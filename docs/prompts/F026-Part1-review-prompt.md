# Code Review Prompt: F026-Part1 - Public Library Browsing Page (Backend API)

**Feature ID**: F026-Part1
**Design Document**: `docs/design/F026-Part1-Backend-API.md`
**Implementation Report**: `docs/reports/F026-Part1-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-10

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: Public Library Browsing Page (Backend API)
**Design Document**: `docs/design/F026-Part1-Backend-API.md`

This is Part 1 of F026 - backend API endpoints only for browsing public episodes.

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [x] Design document: `docs/design/F026-Part1-Backend-API.md`
- [x] Implementation report: `docs/reports/F026-Part1-implementation-report.md`
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/db_datamodel.md` (verify episodes.is_public exists - NO NEW CHANGES expected)
- [x] `docs/api-design.md` (should be updated with new endpoints)

**Understand**:
- What was supposed to be implemented? → 3 public API endpoints for browsing episodes
- What was actually implemented (per implementation report)? → Read the report
- What are the critical verification points? → API alignment, test coverage, security
- What are the acceptance criteria? → See design doc Section 10

**Key Constraints for Part 1**:
- **NO database migration** expected (uses existing `episodes.is_public` from F025)
- **Backend only** (no frontend code)
- **Public endpoints** (no authentication required, but only return is_public=TRUE episodes)

---

### 2. Review Process

You will review the code in **6 stages**:

```
Stage 1: Database Changes Verification ⚠️ CRITICAL (Should be N/A)
Stage 2: API Endpoint Alignment ⚠️ CRITICAL
Stage 3: TDD Compliance ⚠️ CRITICAL
Stage 4: Security Review ⚠️ HIGH
Stage 5: Code Quality Review 📊 MEDIUM
Stage 6: Performance Review 📊 MEDIUM
```

---

## Stage 1: Database Changes Verification ⚠️ CRITICAL

### 1.1 Check If Database Changes Were Expected

**Question**: Does the design document (Section 2) indicate database schema changes?

- [ ] **YES** - Database changes expected → FAIL (design says NO)
- [x] **NO** - No database changes expected → Verify below

**Design Document**: Section 2 explicitly states:
> **NO database changes** - Uses existing `episodes.is_public` column from F025

**Verification**:
```bash
# Verify NO new migrations were created for F026-Part1
ls -la backend/alembic/versions/ | grep -i "f026\|part1\|public_library"

# Expected: NO results (no migration file)
```

**Critical Check**:
- [ ] Verify `episodes.is_public` column exists (from F025)
- [ ] Verify NO new Alembic migration created for F026-Part1
- [ ] Verify `docs/db_datamodel.md` was NOT modified

**Critical Issues** (FAIL if found):
- ❌ **New migration file created** (design says not needed)
- ❌ **`docs/db_datamodel.md` modified** (design says not needed)
- ❌ **`episodes.is_public` column does not exist** (F025 not implemented)

**Recommended Index Check**:
```sql
-- Check if recommended index exists
SELECT indexname, indexdef
FROM pg_indexes
WHERE tablename = 'episodes'
  AND indexname LIKE '%public%';

-- Expected: idx_episodes_public_published (or similar)
-- If missing, document in report as optimization opportunity
```

**If missing index**: Document as **MEDIUM** issue (not blocking, but should be added).

---

### Stage 1 Summary

**Database Changes Review Result**: [ ] PASS  [ ] FAIL  [x] N/A (No DB changes)

**Critical Issues Found**: [None expected - FAIL if any]

**Notes**: Verify that `episodes.is_public` column exists from F025. If recommended index missing, note as optimization.

---

## Stage 2: API Endpoint Alignment Verification ⚠️ CRITICAL

### 2.1 Check If API Changes Were Expected

**Question**: Does the design document (Section 3) indicate API endpoint changes?

- [x] **YES** - API changes expected → Proceed with verification below

**Expected Endpoints** (from design doc Section 3.1):
1. GET `/api/v1/public/episodes` - List public episodes
2. GET `/api/v1/public/episodes/{episode_id}` - Get episode details
3. GET `/api/v1/public/content-areas` - List content areas

---

### 2.2 Extract Backend Endpoints

**Commands to Run**:
```bash
# Find all backend API endpoints in public_library.py
cd backend
rg "@router\.(get|post|put|patch|delete)" app/api/v1/public_library.py --no-heading

# Expected output:
# @router.get("/episodes")
# @router.get("/episodes/{episode_id}")
# @router.get("/content-areas")
```

**Document All Endpoints**:
Create a table of all backend endpoints:

| Method | Backend URL | File Location | Design Doc Match? |
|--------|-------------|---------------|-------------------|
| GET | /api/v1/public/episodes | app/api/v1/public_library.py:XX | ✅ Expected |
| GET | /api/v1/public/episodes/{episode_id} | app/api/v1/public_library.py:XX | ✅ Expected |
| GET | /api/v1/public/content-areas | app/api/v1/public_library.py:XX | ✅ Expected |

**Critical Check**:
- [ ] All 3 expected endpoints exist
- [ ] URLs match design doc exactly
- [ ] No unexpected endpoints added

---

### 2.3 Frontend API Calls

**NOT APPLICABLE** for Part 1 - Backend only.

Part 2 (Frontend) will be reviewed separately. However, verify that URLs are compatible with future frontend:
- [ ] URLs use standard REST patterns
- [ ] Path parameters use `{episode_id}` not `{id}` (clear naming)
- [ ] Prefix `/api/v1` consistent

---

### 2.4 Query Parameters Validation

**Manual Review**: Check query parameters against design doc (Section 3.1)

**Expected Query Parameters for GET /api/v1/public/episodes**:
```python
limit: int (1-100, default 20)
offset: int (≥0, default 0)
topic_ids: str (comma-separated integers)
content_area_slug: str (max 50, alphanumeric + hyphen)
min_duration: int (0-999)
max_duration: int (0-999)
published_after: str (ISO 8601 date)
published_before: str (ISO 8601 date)
sort: str (enum: recent, popular, trending, top_rated)
```

**Checklist**:
- [ ] All query parameters implemented as specified
- [ ] Validation matches design doc (Pydantic schemas)
- [ ] Default values correct
- [ ] Max/min constraints enforced

---

### 2.5 API Documentation Verification

**Commands to Run**:
```bash
# Check if api-design.md was updated
git diff docs/api-design.md

# Search for new endpoints in docs
rg "GET /api/v1/public/episodes" docs/api-design.md
rg "GET /api/v1/public/content-areas" docs/api-design.md
```

**Checklist**:
- [ ] `docs/api-design.md` has been modified (in git diff)
- [ ] All 3 new endpoints documented in `docs/api-design.md`
- [ ] Endpoint documentation includes:
  - HTTP method and URL ✅
  - Authentication requirements (public) ✅
  - Query parameters with descriptions ✅
  - Request schema (if applicable) ✅
  - Response schema with examples ✅
  - Error responses (400, 404, 422, 500) ✅

**Critical Issues** (FAIL if any found):
- ❌ **New endpoint exists but NOT documented in `docs/api-design.md`**
- ❌ **Documentation doesn't match actual implementation**

---

### 2.6 Response Schema Validation

**Manual Review**: Compare design doc Section 3.1 with actual Pydantic schemas

**Check** `backend/app/schemas/public_library.py`:
1. `PublicEpisodesQueryParams` - Query parameters validation
2. `PublicEpisodeListResponse` - List endpoint response
3. `PublicEpisodeDetailResponse` - Detail endpoint response
4. `ContentAreaListResponse` - Content areas response

**Checklist**:
- [ ] All response schemas match design doc
- [ ] Required vs optional fields correct
- [ ] Data types correct (int, str, datetime, etc.)
- [ ] Nested objects match specification (podcast, creator, topics, etc.)

**High Issues** (should fix):
- 🟠 **Response schema doesn't match design doc**
- 🟠 **Missing fields in response**

---

### Stage 2 Summary

**API Alignment Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any]

**High Issues Found**: [List any]

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test File Existence

**Expected Test Files** (from design doc Section 5):
1. `backend/tests/unit/api/v1/test_public_episodes.py` - API endpoint tests
2. `backend/tests/unit/services/test_public_library_service.py` - Service layer tests
3. `backend/tests/integration/test_public_library_api.py` - Integration tests

**Commands to Run**:
```bash
# Find test files
find backend/tests -name "*public_episodes*.py"
find backend/tests -name "*public_library*.py"

# Count test cases
pytest --collect-only backend/tests/unit/api/v1/test_public_episodes.py
pytest --collect-only backend/tests/unit/services/test_public_library_service.py
pytest --collect-only backend/tests/integration/test_public_library_api.py
```

**Checklist**:
- [ ] All 3 test files exist
- [ ] At least 15 test cases total (see design doc Section 5.1)
- [ ] Tests cover:
  - List episodes with filters ✅
  - Sort options (recent, popular, top_rated) ✅
  - Pagination ✅
  - Invalid parameters (422 errors) ✅
  - Episode details (public, private, not found) ✅
  - Content areas list ✅

**Critical Issues** (FAIL if found):
- ❌ **Test files missing**
- ❌ **Tests only cover happy path, no error cases**

---

### 3.2 Test Execution

**Commands to Run**:
```bash
# Run all tests
cd backend
pytest backend/tests/unit/api/v1/test_public_episodes.py \
       backend/tests/unit/services/test_public_library_service.py \
       backend/tests/integration/test_public_library_api.py \
       -v

# Check for failures
pytest ... | grep "FAILED"
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] No skipped tests
- [ ] No test failures

**Critical Issues** (FAIL if found):
- ❌ **Any tests failing**

---

### 3.3 Test Coverage

**Commands to Run**:
```bash
# Run coverage analysis
cd backend
pytest backend/tests/unit/api/v1/test_public_episodes.py \
       backend/tests/unit/services/test_public_library_service.py \
       backend/tests/integration/test_public_library_api.py \
       --cov=backend/app/api/v1/public_library.py \
       --cov=backend/app/services/public_library_service.py \
       --cov=backend/app/schemas/public_library.py \
       --cov-report=term-missing \
       --cov-report=html
```

**Checklist**:
- [ ] Overall coverage ≥ 85% for new code
- [ ] `public_library.py` (API router) ≥ 85%
- [ ] `public_library_service.py` (Service) ≥ 85%
- [ ] `public_library.py` (Schemas) - Coverage may be lower (validation logic tested via API/service)

**Critical Issues** (FAIL if found):
- ❌ **Test coverage < 85% for new code**

---

### 3.4 Specific Test Coverage Requirements

**From Design Doc Section 5.1**, verify these test cases exist:

**List Endpoints**:
- [ ] Test list public episodes - happy path
- [ ] Test filter by topic (single and multiple)
- [ ] Test filter by content area
- [ ] Test filter by duration range (min, max)
- [ ] Test filter by date range
- [ ] Test sort by recent
- [ ] Test sort by popular
- [ ] Test sort by top rated
- [ ] Test pagination (offset/limit, multiple pages, no overlap)
- [ ] Test invalid parameters (limit > 100, negative values, invalid sort)

**Details Endpoint**:
- [ ] Test get episode details - public episode (200 OK)
- [ ] Test get episode details - private episode (404)
- [ ] Test get episode details - not found (404)

**Content Areas**:
- [ ] Test list content areas with episode counts

**Critical Issues** (FAIL if found):
- ❌ **Missing test cases for critical functionality**

---

### Stage 3 Summary

**TDD Compliance Review Result**: [ ] PASS  [ ] FAIL

**Test Coverage**: XX%

**Critical Issues Found**: [List any]

---

## Stage 4: Security Review ⚠️ HIGH

### 4.1 Security Scan

**Commands to Run**:
```bash
# Run Bandit security scanner
cd backend
bandit -r app/api/v1/public_library.py app/services/public_library_service.py -ll
```

**Checklist**:
- [ ] Bandit scan executed
- [ ] No CRITICAL severity issues
- [ ] No HIGH severity issues

---

### 4.2 SQL Injection Prevention

**Manual Review**: Check database queries in `public_library_service.py`

**Commands to Run**:
```bash
# Search for string interpolation in SQL
rg "f\".*SELECT|INSERT|UPDATE|DELETE" backend/app/services/public_library_service.py

# Expected: NO results (should use SQLAlchemy ORM)
```

**Checklist**:
- [ ] All queries use SQLAlchemy ORM (no raw SQL)
- [ ] No string interpolation in queries
- [ ] Parameterized queries only

**Critical Issues** (FAIL if found):
- ❌ **SQL injection vulnerability found**

---

### 4.3 Public Endpoint Security

**CRITICAL SECURITY CHECK** for public endpoints:

**Manual Review**: Verify only `is_public=TRUE` episodes are returned

**Check Service Layer** (`public_library_service.py`):
```python
# In list_public_episodes():
query = select(Episode).where(
    and_(
        Episode.is_public == True,  # MUST be present
        Episode.status == 'completed'  # MUST be present
    )
)

# In get_episode_details():
query = select(Episode).where(
    and_(
        Episode.episode_id == episode_id,
        Episode.is_public == True,  # MUST be present
        Episode.status == 'completed'  # MUST be present
    )
)
```

**Checklist**:
- [ ] List endpoint filters by `is_public = TRUE`
- [ ] Details endpoint filters by `is_public = TRUE`
- [ ] Private episodes return 404 (not 403 - prevent enumeration)
- [ ] Tests verify private episodes not accessible

**Critical Issues** (FAIL if found):
- ❌ **Public endpoint returns private episodes (is_public=FALSE)**
- ❌ **Missing is_public filter in queries**

---

### 4.4 Input Validation

**Manual Review**: Check Pydantic schemas

**Check** `backend/app/schemas/public_library.py`:

**Checklist**:
- [ ] `limit` validated (1-100 max)
- [ ] `offset` validated (≥0)
- [ ] `topic_ids` validated (max 20, positive integers)
- [ ] `content_area_slug` validated (max 50, alphanumeric + hyphen)
- [ ] `min_duration` / `max_duration` validated (0-999)
- [ ] Duration range validated (max ≥ min)
- [ ] Date range validated (before ≥ after)
- [ ] `sort` enum validated (only allowed values)

**High Issues** (should fix):
- 🟠 **Input validation missing or incomplete**

---

### 4.5 Rate Limiting Recommendation

**Not blocking for Part 1**, but document:

**Recommendation**: Add rate limiting to public endpoints (100 req/min recommended).

Implementation can be deferred to separate task.

---

### Stage 4 Summary

**Security Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any - MUST be zero for PASS]

**High Issues Found**: [List any]

---

## Stage 5: Code Quality Review 📊 MEDIUM

### 5.1 Linting

**Commands to Run**:
```bash
cd backend
ruff check app/api/v1/public_library.py app/services/public_library_service.py app/schemas/public_library.py
mypy app/api/v1/public_library.py app/services/public_library_service.py app/schemas/public_library.py
```

**Checklist**:
- [ ] Ruff check passes (no errors)
- [ ] MyPy check passes (no type errors)
- [ ] Type hints on all functions

**Medium Issues** (can defer):
- 🟡 **Linting errors**
- 🟡 **Type hints missing**

---

### 5.2 Code Structure

**Manual Review**: Check service layer organization

**Checklist**:
- [ ] Service layer separated from API layer
- [ ] Business logic in service, not in router
- [ ] Functions focused and < 100 lines
- [ ] Helper functions extracted (`_format_duration`, `_format_file_size`, etc.)
- [ ] No code duplication

---

### 5.3 Documentation

**Checklist**:
- [ ] All public functions have Google-style docstrings
- [ ] Docstrings include Args, Returns, Raises
- [ ] Complex logic has comments
- [ ] No TODO comments

---

### Stage 5 Summary

**Code Quality Review Result**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Medium Issues Found**: [List any]

---

## Stage 6: Performance Review 📊 MEDIUM

### 6.1 Database Query Optimization

**Manual Review**: Check for N+1 queries

**Expected** (from design doc Section 7.1):
- Use `joinedload()` for one-to-many (podcast, user)
- Use `selectinload()` for many-to-many (topics)

**Example**:
```python
query = select(Episode).options(
    joinedload(Episode.podcast).joinedload(Podcast.user),
    selectinload(Episode.topics)
)
```

**Checklist**:
- [ ] Eager loading used (no N+1 queries)
- [ ] Pagination implemented (limit/offset)
- [ ] Indexes recommended in implementation report (if missing)

**High Issues** (should fix):
- 🟠 **N+1 query detected**

---

### 6.2 Manual Testing

**If possible**, test response times locally:
```bash
# Start backend
cd backend
uvicorn app.main:app --reload

# Test endpoints via Swagger UI
open http://localhost:8000/docs

# Test response time with curl
time curl "http://localhost:8000/api/v1/public/episodes?limit=20"
```

**Checklist**:
- [ ] Endpoints respond in < 500ms (p95)
- [ ] No obvious performance issues

**Medium Issues** (can defer):
- 🟡 **Response time > 1 second**

---

### Stage 6 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Performance Issues Found**: [List any]

---

## Final Review Decision

### Review Summary

**Stage 1: Database Changes**: [x] N/A (No DB changes)

**Stage 2: API Alignment**: [ ] PASS  [ ] FAIL

**Stage 3: TDD Compliance**: [ ] PASS  [ ] FAIL

**Stage 4: Security**: [ ] PASS  [ ] FAIL

**Stage 5: Code Quality**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Stage 6: Performance**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

---

### Issues Found

**CRITICAL Issues** (must fix before merge):
1. [List any - MUST be ZERO for PASS]

**HIGH Issues** (should fix before merge):
1. [List any - MUST be ZERO for PASS]

**MEDIUM Issues** (can defer to follow-up):
1. [List any - Acceptable for PASS]

**LOW Issues** (nice to have):
1. [List any - Acceptable for PASS]

---

### PASS/FAIL Decision

**Decision Criteria**:
- **PASS**: Zero CRITICAL issues + Zero HIGH issues + Test coverage ≥ 85%
- **FAIL**: Any CRITICAL or unresolved HIGH issues OR test coverage < 85%

**FINAL DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

**Justification**: [Explain decision based on findings]

---

## Output: Code Review Report

Generate a comprehensive code review report:

**File**: `docs/reports/F026-Part1-code-review-report.md`
**Template**: Use `docs/reports/template/Code-Review-Report-Template.md`

**Report Must Include**:
- Review summary (all 6 stages)
- Issues found (categorized by severity: CRITICAL, HIGH, MEDIUM, LOW)
- PASS/FAIL decision with justification
- Test coverage results (XX%)
- Security scan results (bandit output)
- Recommendations for next steps
- Verification commands used
- Part 2 readiness assessment

---

## If Review FAILS

If the review results in **FAIL**:

1. **Launch Fixer Agent** to resolve CRITICAL and HIGH issues
2. **Provide Code Review Report** to Fixer Agent
3. **Re-run Code Review** after fixes applied

---

## If Review PASSES

If the review results in **PASS**:

1. **Generate Final Code Review Report** with PASS status
2. **Code is ready for merge** (pending human approval if needed)
3. **Part 2 (Frontend) can proceed** - APIs are ready for frontend integration

---

**Review Prompt End**
