# Code Review Prompt: F029-Part1 - Direct Share Links (Database Schema & Backend Core)

**Feature ID**: F029-Part1
**Design Document**: `docs/design/F029-Part1-Share-Links-Database.md`
**Implementation Report**: `docs/reports/F029-Part1-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: Direct Share Links for Episodes - Part 1: Database Schema & Backend Core
**Design Document**: `docs/design/F029-Part1-Share-Links-Database.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [ ] Design document: `docs/design/F029-Part1-Share-Links-Database.md`
- [ ] Implementation report: `docs/reports/F029-Part1-implementation-report.md`
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/db_datamodel.md` (verify episodes table updated)
- [ ] `docs/api-design.md` (verify share endpoints documented)

**Understand**:
- What was supposed to be implemented?
  - Add 5 share link fields to episodes table
  - Create ShareLinkService with 5 methods
  - Add 3 API endpoints for share link management
  - 85%+ test coverage (25+ tests)
- What was actually implemented (per implementation report)?
- What are the critical verification points?
  - Database migration works (upgrade + downgrade)
  - Share tokens are UUID4 format (cryptographically random)
  - Episode ownership validated on all operations
  - Only completed episodes can be shared
- What are the acceptance criteria?
  - All tests pass with 85%+ coverage
  - docs/db_datamodel.md and docs/api-design.md updated
  - No security vulnerabilities (bandit scan clean)

---

### 2. Review Process

You will review the code in **6 stages**, each with specific checklists and verification steps:

```
Stage 1: Database Changes Verification ⚠️ CRITICAL
Stage 2: API Endpoint Alignment ⚠️ CRITICAL
Stage 3: TDD Compliance ⚠️ CRITICAL
Stage 4: Security Review ⚠️ HIGH
Stage 5: Code Quality Review 📊 MEDIUM
Stage 6: Performance Review 📊 MEDIUM
```

For each stage, you will:
1. Run verification commands
2. Check against checklists
3. Document findings with severity levels
4. Make PASS/FAIL determination

---

## Stage 1: Database Changes Verification ⚠️ CRITICAL

### 1.1 Check If Database Changes Were Expected

**Question**: Does the design document (Section 2) indicate database schema changes?

- [x] **YES** - Database changes expected → Proceed with verification below

---

### 1.2 Alembic Migration Verification

**Commands to Run**:
```bash
# List recent migrations
ls -la backend/alembic/versions/ | tail -5

# Check current migration status
cd backend && alembic current

# Verify migration details
cat backend/alembic/versions/*_f029_part1_*.py
```

**Checklist**:
- [ ] Migration file exists in `backend/alembic/versions/`
- [ ] Migration file named: `2025_11_09_*_f029_part1_add_episode_share_fields.py`
- [ ] Migration has descriptive name (not generic)
- [ ] `upgrade()` function is complete and correct:
  - Adds 5 columns: share_token, share_enabled, share_created_at, share_view_count, share_last_accessed_at
  - Creates 2 indexes: idx_episodes_share_token, idx_episodes_share_enabled_views
  - share_token has UNIQUE constraint
  - share_enabled has DEFAULT false
  - share_view_count has DEFAULT 0
- [ ] `downgrade()` function is complete (not just `pass`):
  - Drops 2 indexes first
  - Drops 5 columns in reverse order
- [ ] Migration matches design document schema changes

**Critical Issues** (FAIL if any found):
- ❌ **Migration file does not exist**
- ❌ **Migration `downgrade()` is empty or just `pass`**
- ❌ **Migration `upgrade()` doesn't add all 5 columns**
- ❌ **Migration doesn't create required indexes**

---

### 1.3 Migration Testing Verification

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
- [ ] Database schema matches design doc after migration (5 new columns visible)
- [ ] Indexes created successfully (2 indexes visible)
- [ ] No orphaned tables or columns after rollback

**Critical Issues** (FAIL if any found):
- ❌ **Migration upgrade fails with error**
- ❌ **Migration downgrade fails (rollback broken)**
- ❌ **Columns not added after upgrade**
- ❌ **Indexes not created**

---

### 1.4 docs/db_datamodel.md Update Verification

**Commands to Run**:
```bash
# Check if db_datamodel.md was modified
git diff docs/db_datamodel.md

# Search for share link documentation
rg "share_token|Share Link Fields" docs/db_datamodel.md
```

**Checklist**:
- [ ] `docs/db_datamodel.md` has been modified (in git diff)
- [ ] Table count in header unchanged (no new tables, just modified episodes)
- [ ] Episodes table section updated with:
  - Share link fields subsection added
  - All 5 fields documented with types, nullability, defaults
  - Field descriptions provided
  - Indexes documented (idx_episodes_share_token, idx_episodes_share_enabled_views)
  - Business rules documented (UUID4 format, only completed episodes, etc.)
- [ ] Documentation matches actual migration SQL

**Critical Issues** (FAIL if any found):
- ❌ **Migration exists but `docs/db_datamodel.md` NOT updated**
- ❌ **Share link fields not documented in episodes section**
- ❌ **Documentation doesn't match migration SQL (field types differ)**

---

### 1.5 Test Database Update Verification

**Commands to Run**:
```bash
# Run tests to see if they work with new schema
cd backend
pytest -v

# Check test coverage
pytest --cov=backend --cov-report=term-missing
```

**Checklist**:
- [ ] Tests run successfully against new schema
- [ ] No test failures due to schema incompatibility
- [ ] Test fixtures compatible with new schema (episodes can be created)
- [ ] Episode model has new share link fields accessible in tests

**High Issues** (should fix):
- 🟠 **Tests fail due to schema incompatibility**
- 🟠 **Test fixtures not updated for new schema**

---

### 1.6 Seed Data Verification

**Question**: Does design doc (Section 4) indicate seed data is needed?

- [x] **NO** - No seed data needed → Skip to Stage 2

---

### Stage 1 Summary

**Database Changes Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 2: API Endpoint Alignment Verification ⚠️ CRITICAL

### 2.1 Check If API Changes Were Expected

**Question**: Does the design document (Section 3) indicate API endpoint changes?

- [x] **YES** - API changes expected → Proceed with verification below

**Expected Endpoints** (from design doc):
1. `POST /api/v1/episodes/{episode_id}/share` - Generate share link
2. `DELETE /api/v1/episodes/{episode_id}/share` - Revoke share link
3. `GET /api/v1/episodes/{episode_id}/share` - Get share link status

---

### 2.2 Extract Backend Endpoints

**Commands to Run**:
```bash
# Find all backend share endpoints
cd backend
rg "@router\.(post|delete|get).*episodes.*share" app/api/v1/ -A 2

# Get detailed endpoint info
rg "async def.*(share)" app/api/v1/episodes.py -A 5
```

**Document All Endpoints**:
Create a table of all backend share endpoints:

| Method | Backend URL | File Location | Auth Required |
|--------|-------------|---------------|---------------|
| POST | /api/v1/episodes/{episode_id}/share | app/api/v1/episodes.py:XXX | Yes (JWT) |
| DELETE | /api/v1/episodes/{episode_id}/share | app/api/v1/episodes.py:XXX | Yes (JWT) |
| GET | /api/v1/episodes/{episode_id}/share | app/api/v1/episodes.py:XXX | Yes (JWT) |

**Checklist**:
- [ ] All 3 endpoints exist in backend
- [ ] Endpoints use correct HTTP methods (POST, DELETE, GET)
- [ ] Endpoints use consistent path parameter: `{episode_id}`
- [ ] All endpoints have authentication dependency (Depends(get_current_user))
- [ ] All endpoints have proper response schemas

**Critical Issues** (FAIL if any found):
- ❌ **Missing endpoint (expected 3, found fewer)**
- ❌ **Wrong HTTP method (e.g., GET instead of POST)**
- ❌ **Inconsistent path parameter (e.g., {id} instead of {episode_id})**
- ❌ **No authentication required (endpoints are public)**

---

### 2.3 API Documentation Verification

**Commands to Run**:
```bash
# Check if api-design.md was updated
git diff docs/api-design.md

# Search for new endpoints in docs
rg "POST.*episodes.*share|Episode Sharing" docs/api-design.md
```

**Checklist**:
- [ ] `docs/api-design.md` has been modified (in git diff)
- [ ] All 3 new endpoints documented in `docs/api-design.md`
- [ ] Endpoint documentation includes:
  - HTTP method and URL (POST/DELETE/GET /api/v1/episodes/{episode_id}/share)
  - Authentication requirements (JWT token required)
  - Authorization requirements (episode ownership)
  - Path parameters ({episode_id})
  - Request schema (empty body for all 3)
  - Response schema with examples (201/200 for POST, 200 for DELETE/GET)
  - Error responses (400, 401, 403, 404)
  - Business logic description
- [ ] Request/response schemas match actual implementation

**Critical Issues** (FAIL if any found):
- ❌ **New endpoints exist but NOT documented in `docs/api-design.md`**
- ❌ **Documentation doesn't match actual implementation (status codes differ)**
- ❌ **Missing error response documentation**

---

### 2.4 Request/Response Schema Validation

**Manual Review**:
For each endpoint, compare:
1. Design doc specified schema (Section 3.1)
2. Backend Pydantic schema (ShareLinkResponse in episode_sharing.py)
3. API documentation (docs/api-design.md examples)

**Checklist**:
- [ ] Backend ShareLinkResponse schema matches design doc
- [ ] ShareLinkResponse includes all required fields:
  - episode_id (int)
  - share_token (Optional[str])
  - share_url (Optional[str])
  - share_enabled (bool)
  - share_created_at (Optional[datetime])
  - share_view_count (int)
  - share_last_accessed_at (Optional[datetime])
  - message (Optional[str])
- [ ] docs/api-design.md examples match actual schemas
- [ ] Required vs optional fields consistent everywhere

**High Issues** (should fix):
- 🟠 **Backend schema doesn't match design doc (missing fields)**
- 🟠 **API docs examples don't match actual schemas**

---

### Stage 2 Summary

**API Alignment Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Existence Verification

**Commands to Run**:
```bash
# Find all test files for share link feature
find backend/tests -name "*share*.py"

# Count test cases
pytest --collect-only backend/tests/unit/services/test_share_link_service.py backend/tests/integration/api/test_episode_sharing_api.py | grep "test_"
```

**Checklist**:
- [ ] Unit test file exists: `backend/tests/unit/services/test_share_link_service.py`
- [ ] Integration test file exists: `backend/tests/integration/api/test_episode_sharing_api.py`
- [ ] Unit tests exist for ShareLinkService (expected 15+ tests)
- [ ] Integration tests exist for API endpoints (expected 10+ tests)
- [ ] Tests cover main functionality (generate, revoke, get status)
- [ ] Tests cover error cases (ownership, status validation)
- [ ] Tests cover edge cases (re-enabling disabled share, concurrent views)

**Critical Issues** (FAIL if any found):
- ❌ **No tests exist for ShareLinkService**
- ❌ **No integration tests for API endpoints**
- ❌ **Tests only cover happy path, no error cases**

---

### 3.2 Test Execution Verification

**Commands to Run**:
```bash
# Run all share link tests
cd backend
pytest tests/unit/services/test_share_link_service.py tests/integration/api/test_episode_sharing_api.py -v

# Check for skipped tests
pytest tests/unit/services/test_share_link_service.py tests/integration/api/test_episode_sharing_api.py -v | grep "SKIPPED"

# Check for test failures
pytest tests/unit/services/test_share_link_service.py tests/integration/api/test_episode_sharing_api.py -v | grep "FAILED"
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] No skipped tests (unless explicitly justified)
- [ ] No test failures
- [ ] Tests execute quickly (< 10 seconds total)

**Critical Issues** (FAIL if any found):
- ❌ **Any tests failing**
- ❌ **Tests skipped without justification**

---

### 3.3 Test Coverage Verification

**Commands to Run**:
```bash
# Run coverage analysis
cd backend
pytest --cov=app/services/share_link_service --cov=app/api/v1/episodes --cov-report=term-missing --cov-report=html

# Check overall coverage percentage
pytest --cov=app/services/share_link_service --cov=app/api/v1/episodes --cov-report=term | grep "TOTAL"
```

**Checklist**:
- [ ] Overall test coverage ≥ 85%
- [ ] ShareLinkService coverage ≥ 85%
- [ ] Episode API endpoints coverage ≥ 85% (share endpoints only)
- [ ] Critical paths covered (generate, revoke, get status)
- [ ] Error handling covered (all exceptions tested)
- [ ] Edge cases covered (re-enable, concurrent views)

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85%**
- ❌ **Critical code paths not tested (e.g., token generation)**

**Coverage Analysis**:
- Overall Coverage: XX%
- ShareLinkService Coverage: XX%
- Episode API Coverage: XX%
- Uncovered Lines: [List files with uncovered lines]

---

### 3.4 Test Quality Review

**Manual Review**: Read test code for quality

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on each other)
- [ ] Tests use descriptive names (`test_generate_share_link_for_completed_episode`)
- [ ] Tests cover happy path AND error cases
- [ ] Mocks used appropriately (no real external dependencies)
- [ ] Test fixtures used correctly (sample_user, sample_episode)

**Expected Unit Tests** (from design doc):
1. test_generate_share_link_for_completed_episode
2. test_generate_share_link_returns_existing_token
3. test_generate_share_link_fails_for_non_completed_episode
4. test_generate_share_link_enables_disabled_share
5. test_get_episode_by_share_token_success
6. test_get_episode_by_share_token_fails_if_disabled
7. test_get_episode_by_share_token_fails_for_invalid_token
8. test_revoke_share_link_success
9. test_revoke_share_link_idempotent
10. test_track_share_view_increments_count
11. test_track_share_view_updates_last_accessed
12. test_track_share_view_is_atomic
13. test_share_token_is_unique_across_episodes
14. test_share_url_construction
15. test_get_share_link_status

**Expected Integration Tests** (from design doc):
1. test_post_create_share_link_success
2. test_post_create_share_link_returns_existing
3. test_post_create_share_link_requires_authentication
4. test_post_create_share_link_requires_ownership
5. test_post_create_share_link_requires_completed_status
6. test_delete_revoke_share_link_success
7. test_delete_revoke_share_link_requires_authentication
8. test_delete_revoke_share_link_requires_ownership
9. test_get_share_link_status_success
10. test_get_share_link_status_returns_null_if_not_shared

**Medium Issues** (can defer):
- 🟡 **Tests don't follow AAA pattern**
- 🟡 **Test names not descriptive**
- 🟡 **Tests not isolated (order-dependent)**

---

### Stage 3 Summary

**TDD Compliance Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**Test Coverage**: XX%

---

## Stage 4: Security Review ⚠️ HIGH

### 4.1 Security Scan

**Commands to Run**:
```bash
# Run Bandit security scanner
cd backend
bandit -r app/services/share_link_service.py app/api/v1/episodes.py -f json -o bandit_report.json

# Show high/critical issues only
bandit -r app/services/share_link_service.py app/api/v1/episodes.py -ll
```

**Checklist**:
- [ ] Bandit scan executed
- [ ] No CRITICAL severity issues
- [ ] No HIGH severity issues
- [ ] Medium/Low issues documented and justified (if any)

**Critical Issues** (FAIL if any found):
- ❌ **Bandit reports CRITICAL severity issues**

**High Issues** (should fix):
- 🟠 **Bandit reports HIGH severity issues**

---

### 4.2 SQL Injection Prevention

**Manual Review**: Check database queries

**Commands to Run**:
```bash
# Search for string interpolation in SQL
rg "f\".*SELECT|INSERT|UPDATE|DELETE" backend/app/services/share_link_service.py

# Search for direct SQL execution
rg "execute\(f\"" backend/app/services/share_link_service.py
```

**Checklist**:
- [ ] All queries use SQLAlchemy ORM (parameterized)
- [ ] No string interpolation in SQL (`f"SELECT * FROM {table}"`)
- [ ] ORM used correctly (get, query, update)
- [ ] No raw SQL execution without parameters

**Critical Issues** (FAIL if any found):
- ❌ **SQL injection vulnerability found**
- ❌ **String interpolation used in SQL queries**

---

### 4.3 Authentication & Authorization

**Manual Review**: Check protected endpoints

**Commands to Run**:
```bash
# Search for authentication decorators
rg "Depends\(get_current_user\)" backend/app/api/v1/episodes.py

# Search for ownership validation
rg "episode\.podcast\.user_id.*user\.user_id" backend/app/services/share_link_service.py
```

**Checklist**:
- [ ] All 3 endpoints require authentication (Depends(get_current_user))
- [ ] All endpoints check episode ownership (episode.podcast.user_id == user.user_id)
- [ ] No authentication bypass vulnerabilities
- [ ] JWT tokens validated correctly
- [ ] HTTPException(403) raised for unauthorized access
- [ ] HTTPException(404) raised for non-existent episodes

**Critical Issues** (FAIL if any found):
- ❌ **Authentication bypass vulnerability (endpoint accessible without JWT)**
- ❌ **Episode ownership not validated (any user can access any episode)**

**High Issues** (should fix):
- 🟠 **Authorization check missing on one endpoint**

---

### 4.4 Share Token Security

**Manual Review**: Check token generation and validation

**Commands to Run**:
```bash
# Check for UUID4 usage
rg "uuid\.uuid4\(\)" backend/app/services/share_link_service.py

# Check for predictable tokens
rg "random\.|randint|choice" backend/app/services/share_link_service.py
```

**Checklist**:
- [ ] Share tokens use UUID4 (cryptographically random, not sequential)
- [ ] No predictable token generation (no random.randint, no sequential IDs)
- [ ] Token uniqueness enforced in database (UNIQUE constraint)
- [ ] Disabled shares (share_enabled=FALSE) cannot be accessed
- [ ] Invalid tokens return None (not exception with details)

**Critical Issues** (FAIL if any found):
- ❌ **Predictable token generation (sequential IDs, weak random)**
- ❌ **Disabled shares can be accessed publicly**

**High Issues** (should fix):
- 🟠 **Token validation error leaks information (e.g., "token exists but disabled")**

---

### 4.5 Input Validation

**Manual Review**: Check input validation

**Checklist**:
- [ ] episode_id validated as positive integer (FastAPI does this)
- [ ] Episode existence validated (query returns None for non-existent)
- [ ] Episode status validated (must be 'completed' to share)
- [ ] User ownership validated (episode.podcast.user_id == user.user_id)

**High Issues** (should fix):
- 🟠 **Missing validation (e.g., episode_id negative or zero)**

---

### Stage 4 Summary

**Security Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 5: Code Quality Review 📊 MEDIUM

### 5.1 Linting

**Commands to Run**:
```bash
# Run Ruff linter
cd backend
ruff check app/services/share_link_service.py app/api/v1/episodes.py app/schemas/episode_sharing.py

# Run MyPy type checker
mypy app/services/share_link_service.py app/api/v1/episodes.py app/schemas/episode_sharing.py
```

**Checklist**:
- [ ] Ruff check passes (no errors)
- [ ] MyPy check passes (no errors)
- [ ] Code follows PEP 8 style guidelines
- [ ] Type hints present on all functions

**Medium Issues** (can defer):
- 🟡 **Linting errors found**
- 🟡 **Type hints missing**

---

### 5.2 Code Structure

**Manual Review**: Examine code organization

**Checklist**:
- [ ] ShareLinkService is well-organized (all methods related to share links)
- [ ] Functions are small and focused (< 50 lines ideally)
- [ ] No code duplication
- [ ] Proper separation of concerns (Service layer has business logic, API layer has routing)
- [ ] Clear naming conventions followed (snake_case for functions)
- [ ] Helper methods extracted where appropriate

**Medium Issues** (can defer):
- 🟡 **Code duplication found (e.g., ownership check duplicated)**
- 🟡 **Functions too long (> 100 lines)**
- 🟡 **Poor separation of concerns (business logic in API layer)**

---

### 5.3 Documentation

**Manual Review**: Check code comments and docstrings

**Checklist**:
- [ ] All public functions have docstrings (Google-style)
- [ ] Docstrings include Args, Returns, Raises sections
- [ ] Complex logic has explanatory comments
- [ ] No commented-out code
- [ ] No TODO comments in production code

**Medium Issues** (can defer):
- 🟡 **Missing docstrings**
- 🟡 **Commented-out code found**
- 🟡 **TODO comments in production code**

---

### 5.4 Logging

**Manual Review**: Check logging usage

**Commands to Run**:
```bash
# Check for structlog usage
rg "structlog\.get_logger|logger\.(info|warning|error)" backend/app/services/share_link_service.py
```

**Checklist**:
- [ ] Logging uses structlog (not print statements)
- [ ] Important operations logged (generate, revoke, track view)
- [ ] Errors logged with context
- [ ] No sensitive data in logs (no full share URLs, no user passwords)

**Medium Issues** (can defer):
- 🟡 **Print statements used instead of logger**
- 🟡 **Missing logging for important operations**

---

### Stage 5 Summary

**Code Quality Review Result**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Medium Issues Found**: [List any medium issues]

---

## Stage 6: Performance Review 📊 MEDIUM

### 6.1 Database Query Analysis

**Manual Review**: Examine database queries

**Commands to Run**:
```bash
# Find database queries
rg "await.*db\.(get|query|execute)" backend/app/services/share_link_service.py -A 3
```

**Checklist**:
- [ ] No N+1 queries (episode fetched with podcast in single query if needed)
- [ ] Indexes defined in migration (idx_episodes_share_token, idx_episodes_share_enabled_views)
- [ ] Atomic update for view count (UPDATE ... SET share_view_count = share_view_count + 1)
- [ ] Queries use indexes (WHERE share_token = ? uses idx_episodes_share_token)

**High Issues** (should fix):
- 🟠 **N+1 query detected (fetching episode then podcast separately)**
- 🟠 **Missing index on frequently queried column**

**Medium Issues** (can defer):
- 🟡 **Query could be optimized (use selectinload for eager loading)**

---

### 6.2 API Response Time

**Question**: Can you test API response times locally?

**If YES**:
```bash
# Use curl to measure response time
time curl -X POST "http://localhost:8000/api/v1/episodes/1/share" \
  -H "Authorization: Bearer <token>"
```

**Checklist**:
- [ ] API responses < 200ms (p95 target from design doc)
- [ ] Share link generation < 100ms
- [ ] No obvious performance bottlenecks

**Medium Issues** (can defer):
- 🟡 **API response time > 500ms**

---

### Stage 6 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Performance Issues Found**: [List any performance issues]

---

## Final Review Decision

### Review Summary

**Stage 1: Database Changes**: [ ] PASS  [ ] FAIL

**Stage 2: API Alignment**: [ ] PASS  [ ] FAIL

**Stage 3: TDD Compliance**: [ ] PASS  [ ] FAIL

**Stage 4: Security**: [ ] PASS  [ ] FAIL

**Stage 5: Code Quality**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Stage 6: Performance**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

---

### Issues Found

**CRITICAL Issues** (must fix before merge):
1. [Issue description]
2. [Issue description]

**HIGH Issues** (should fix before merge):
1. [Issue description]
2. [Issue description]

**MEDIUM Issues** (can defer to follow-up):
1. [Issue description]
2. [Issue description]

**LOW Issues** (nice to have):
1. [Issue description]
2. [Issue description]

---

### PASS/FAIL Decision

**Decision Criteria**:
- **PASS**: Zero CRITICAL issues + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

**FINAL DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

**Justification**: [Explain why PASS or FAIL]

---

## Output: Code Review Report

Generate a comprehensive code review report:

**File**: `docs/reports/F029-Part1-code-review-report.md`
**Template**: Use `docs/reports/template/Code-Review-Report-Template.md`

**Report Must Include**:
- Review summary (all 6 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision
- Recommendations for next steps
- Verification commands used
- Test coverage results
- Security scan results

---

## If Review FAILS

If the review results in **FAIL**, the next step is:

1. **Launch Fixer Agent** to resolve CRITICAL and HIGH issues
2. **Provide Code Review Report** to Fixer Agent
3. **Re-run Code Review** after fixes are applied

---

## If Review PASSES

If the review results in **PASS**:

1. **Generate Final Code Review Report** with PASS status
2. **Code is ready for merge** (pending human approval if needed)
3. **Part 2 can now begin** (depends on Part 1 completion)

---

**Review Prompt End**
