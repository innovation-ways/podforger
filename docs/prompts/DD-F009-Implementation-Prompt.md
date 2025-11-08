# DD-F009: API Admin Endpoints - Implementation Prompt

## Task Overview

You are tasked with implementing comprehensive test coverage for **11 admin API endpoint modules** currently at **0% coverage**. This is a **CRITICAL** priority task that will improve overall project coverage from **38% to 55%** (+17%).

**Design Document:** `/mnt/c/dev/podforger/docs/design/DD-F009-API-Admin-Endpoints-TDD.md`

---

## Task Scope

### Files Requiring Tests (11 files, 896 lines, 0% coverage → 80%+)

1. `app/api/v1/admin/analytics.py` (51 lines)
2. `app/api/v1/admin/audit_security.py` (48 lines)
3. `app/api/v1/admin/casters.py` (107 lines)
4. `app/api/v1/admin/dashboard.py` (76 lines)
5. `app/api/v1/admin/episodes.py` (160 lines)
6. `app/api/v1/admin/launch_processes.py` (27 lines)
7. `app/api/v1/admin/metrics.py` (30 lines)
8. `app/api/v1/admin/podcasts.py` (184 lines)
9. `app/api/v1/admin/rss_sources.py` (85 lines)
10. `app/api/v1/admin/task_queue.py` (96 lines)
11. `app/api/v1/admin/users.py` (32 lines)

### Test Files to Create (11 files, ~150 integration tests)

```
tests/integration/api/admin/
├── test_analytics_api.py           (15-20 tests)
├── test_audit_security_api.py      (15-20 tests)
├── test_casters_api.py             (20-25 tests)
├── test_dashboard_api.py           (10-15 tests)
├── test_episodes_api.py            (25-30 tests)
├── test_launch_processes_api.py    (8-12 tests)
├── test_metrics_api.py             (8-12 tests)
├── test_podcasts_api.py            (25-30 tests)
├── test_rss_sources_api.py         (15-20 tests)
├── test_task_queue_api.py          (15-20 tests)
└── test_users_api.py               (10-15 tests)
```

---

## CRITICAL REQUIREMENTS

### ⚠️ COMPLETION MANDATE

**YOU MUST COMPLETE ALL TASKS BEFORE STOPPING**

This is not optional. You are required to:
1. ✅ Create ALL 11 test files
2. ✅ Write ALL ~150 integration tests
3. ✅ Achieve ≥80% coverage for EACH of the 11 admin endpoint files
4. ✅ Ensure ALL tests pass
5. ✅ Verify coverage with `pytest --cov` command
6. ✅ Update documentation if needed

**DO NOT:**
- ❌ Stop after creating only some test files
- ❌ Create partial test implementations
- ❌ Leave TODO comments in test code
- ❌ Skip any test categories (authentication, authorization, CRUD, validation, etc.)
- ❌ Mark task complete until ALL acceptance criteria are met

---

## Test Categories (MANDATORY for each endpoint)

### 1. Authentication Tests (CRITICAL)
```python
async def test_{endpoint}_requires_authentication():
    """Test unauthenticated access returns 401."""
    response = await client.get("/api/v1/admin/{resource}")
    assert response.status_code == 401
```

### 2. Authorization Tests (CRITICAL)
```python
async def test_{endpoint}_requires_admin_role():
    """Test non-admin access returns 403."""
    response = await client_user.get("/api/v1/admin/{resource}")
    assert response.status_code == 403

async def test_{endpoint}_admin_access_allowed():
    """Test admin access succeeds."""
    response = await client_admin.get("/api/v1/admin/{resource}")
    assert response.status_code == 200
```

### 3. CRUD Operations (Required)
- **Create (POST):** Success, validation errors, duplicates
- **Read (GET):** List, get by ID, not found
- **Update (PATCH):** Success, not found, validation
- **Delete (DELETE):** Success, not found, cascade

### 4. Pagination & Filtering
- Pagination with limit/offset
- Filtering by fields
- Sorting (asc/desc)

### 5. Input Validation
- SQL injection prevention
- XSS prevention
- Invalid data types

### 6. Business Logic
- Endpoint-specific functionality
- State transitions
- Workflow validations

---

## Implementation Workflow

### Phase 1: Setup (30 minutes)
1. Create `tests/integration/api/admin/` directory if needed
2. Update `tests/conftest.py` with admin fixtures:
   ```python
   @pytest.fixture
   async def client_admin(client: AsyncClient, admin_user: User):
       """Authenticated admin client."""
       # Login as admin, return authenticated client

   @pytest.fixture
   async def client_user(client: AsyncClient, regular_user: User):
       """Authenticated regular user (non-admin)."""
       # Login as regular user, return authenticated client
   ```
3. Verify test database setup works

### Phase 2: Create Test Files (4-6 hours)
**For each of the 11 endpoint files:**
1. Create test file following naming: `test_{endpoint}_api.py`
2. Implement all test categories (auth, authz, CRUD, validation, business logic)
3. Run tests: `pytest tests/integration/api/admin/test_{endpoint}_api.py -v`
4. Verify ≥80% coverage: `pytest tests/integration/api/admin/test_{endpoint}_api.py --cov=app/api/v1/admin/{endpoint}`
5. Fix any failing tests
6. Move to next file

### Phase 3: Verification (30 minutes)
1. Run ALL admin API tests:
   ```bash
   pytest tests/integration/api/admin/ -v
   ```
2. Check coverage for ALL admin endpoints:
   ```bash
   pytest tests/integration/api/admin/ --cov=app/api/v1/admin --cov-report=term-missing
   ```
3. Verify coverage ≥80% for EACH of the 11 files
4. Verify ALL tests pass (zero failures)

### Phase 4: Final Quality Check (15 minutes)
1. Review test code quality
2. Ensure no TODO comments
3. Verify test names are descriptive
4. Check for duplicate test logic
5. Run full test suite to ensure no regressions

---

## Acceptance Criteria (MUST ALL BE TRUE)

### Per-File Requirements (All 11 files)
- [ ] ≥80% line coverage for EACH admin endpoint file
- [ ] ALL HTTP methods tested (GET, POST, PATCH, DELETE as applicable)
- [ ] Authentication tests (401 when not authenticated)
- [ ] Authorization tests (403 when not admin)
- [ ] Input validation tests (422 for invalid data)
- [ ] Pagination tests (limit, offset)
- [ ] Filtering/search tests
- [ ] SQL injection prevention tests
- [ ] XSS prevention tests

### Module-Wide Requirements
- [ ] ALL 11 test files created
- [ ] ~150 integration tests implemented
- [ ] Overall admin module coverage: ≥85%
- [ ] ZERO failing tests
- [ ] ALL tests pass in CI/CD pipeline
- [ ] Test execution time: <2 minutes
- [ ] All database operations use transactions (rollback after tests)
- [ ] All tests are idempotent (can run multiple times)

---

## Verification Commands

**Run before marking complete:**

```bash
# Run all admin API tests
pytest tests/integration/api/admin/ -v

# Check coverage
pytest tests/integration/api/admin/ --cov=app/api/v1/admin --cov-report=term-missing

# Expected output (all files ≥80%):
# app/api/v1/admin/analytics.py        51      8   84.31%
# app/api/v1/admin/audit_security.py   48      7   85.42%
# app/api/v1/admin/casters.py         107     18   83.18%
# ...
# TOTAL                               896    142   84.15%

# Verify ALL tests pass
pytest tests/integration/api/admin/ --tb=short
```

**If coverage is below 80% for ANY file:** Add more tests for that file until ≥80%

**If ANY tests fail:** Debug and fix before completing

---

## References

- **Design Document:** `docs/design/DD-F009-API-Admin-Endpoints-TDD.md` (MUST READ)
- **Source Code:** `backend/app/api/v1/admin/*.py`
- **Existing Patterns:** `backend/tests/integration/api/test_admin_*.py`
- **API Design:** `docs/api-design.md`
- **Testing Guide:** `docs/testing-guide.md`
- **Database Schema:** `docs/db_datamodel.md`

---

## Common Pitfalls to Avoid

1. **Incomplete Test Coverage:** Don't skip test categories
2. **Hardcoded Credentials:** Use fixtures for auth
3. **Database State Pollution:** Use transactions, rollback after tests
4. **Flaky Tests:** Ensure tests are deterministic
5. **Slow Tests:** Optimize database operations
6. **Missing Error Cases:** Test all error paths (404, 422, 400, 500)
7. **Stopping Early:** DO NOT stop until ALL 11 files reach ≥80% coverage

---

## Success Criteria

**Task is ONLY complete when:**
1. ✅ All 11 test files exist
2. ✅ ~150 integration tests implemented
3. ✅ Coverage ≥80% for EACH admin endpoint file
4. ✅ ALL tests pass
5. ✅ Coverage report generated and verified
6. ✅ No TODO comments in test code
7. ✅ No failing tests

**DO NOT mark this task as complete until ALL criteria above are met.**

---

**Estimated Time:** 6-8 hours
**Priority:** CRITICAL
**Impact:** 38% → 55% overall coverage (+17%)
**Due Date:** Complete ALL tasks, no exceptions
