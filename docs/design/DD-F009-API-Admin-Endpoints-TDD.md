# DD-F009: API Admin Endpoints - Test Coverage Implementation

**Status:** PENDING
**Priority:** CRITICAL
**Coverage Impact:** 38% → 55% (+17%)
**Estimated Tests:** ~150 integration tests
**Target Coverage:** 80%+ for all admin API endpoints

---

## Executive Summary

This document specifies comprehensive test coverage requirements for **11 admin API endpoint modules** currently at **0% test coverage**. These endpoints handle critical administrative operations including analytics, security auditing, podcast management, and system monitoring.

**Critical Gaps:**
- All 11 admin endpoint files have **zero test coverage**
- Admin operations lack integration tests for authorization, input validation, and error handling
- No tests for RBAC (Role-Based Access Control) enforcement
- Missing tests for pagination, filtering, and data transformation

---

## Files Requiring Tests

### Admin API Endpoints (11 files - 0% coverage)

| File | Lines | Function | Priority |
|------|-------|----------|----------|
| `app/api/v1/admin/analytics.py` | 51 | Analytics aggregation & metrics | HIGH |
| `app/api/v1/admin/audit_security.py` | 48 | Security events & audit logs | CRITICAL |
| `app/api/v1/admin/casters.py` | 107 | Caster management CRUD | HIGH |
| `app/api/v1/admin/dashboard.py` | 76 | Dashboard stats & summaries | MEDIUM |
| `app/api/v1/admin/episodes.py` | 160 | Episode admin operations | HIGH |
| `app/api/v1/admin/launch_processes.py` | 27 | Process execution control | MEDIUM |
| `app/api/v1/admin/metrics.py` | 30 | System metrics export | MEDIUM |
| `app/api/v1/admin/podcasts.py` | 184 | Podcast admin CRUD | HIGH |
| `app/api/v1/admin/rss_sources.py` | 85 | RSS feed management | HIGH |
| `app/api/v1/admin/task_queue.py` | 96 | Task queue monitoring | MEDIUM |
| `app/api/v1/admin/users.py` | 32 | User management | CRITICAL |

**Total Lines:** 896 lines requiring test coverage

---

## Test Requirements

### Coverage Targets

**Minimum Requirements:**
- **80% line coverage** for each file
- **90%+ coverage** for critical security/auth endpoints
- **100% coverage** for error handling paths
- **All HTTP methods tested:** GET, POST, PATCH, DELETE
- **All status codes tested:** 200, 201, 400, 401, 403, 404, 422, 500

### Test Categories Required

#### 1. Authentication Tests (CRITICAL)
**For ALL endpoints:**
```python
# Test: Unauthenticated access returns 401
async def test_{endpoint}_requires_authentication():
    response = await client.get("/api/v1/admin/{resource}")
    assert response.status_code == 401
    assert "detail" in response.json()
```

#### 2. Authorization Tests (CRITICAL)
**For ALL endpoints:**
```python
# Test: Non-admin access returns 403
async def test_{endpoint}_requires_admin_role():
    # User with 'user' role (not admin)
    response = await client_user.get("/api/v1/admin/{resource}")
    assert response.status_code == 403

# Test: Admin access succeeds
async def test_{endpoint}_admin_access_allowed():
    response = await client_admin.get("/api/v1/admin/{resource}")
    assert response.status_code == 200
```

#### 3. CRUD Operation Tests
**For each resource:**

**Create (POST):**
```python
async def test_create_{resource}_success():
    data = {...}  # Valid payload
    response = await client_admin.post(f"/api/v1/admin/{resource}", json=data)
    assert response.status_code == 201
    assert response.json()["id"] is not None

async def test_create_{resource}_validation_error():
    data = {...}  # Invalid payload
    response = await client_admin.post(f"/api/v1/admin/{resource}", json=data)
    assert response.status_code == 422

async def test_create_{resource}_duplicate():
    # Create once
    await client_admin.post(f"/api/v1/admin/{resource}", json=data)
    # Attempt duplicate
    response = await client_admin.post(f"/api/v1/admin/{resource}", json=data)
    assert response.status_code in [400, 409]
```

**Read (GET):**
```python
async def test_list_{resource}_success():
    response = await client_admin.get(f"/api/v1/admin/{resource}")
    assert response.status_code == 200
    assert "items" in response.json()
    assert "total" in response.json()

async def test_get_{resource}_by_id_success():
    response = await client_admin.get(f"/api/v1/admin/{resource}/1")
    assert response.status_code == 200

async def test_get_{resource}_not_found():
    response = await client_admin.get(f"/api/v1/admin/{resource}/999999")
    assert response.status_code == 404
```

**Update (PATCH/PUT):**
```python
async def test_update_{resource}_success():
    data = {"field": "new_value"}
    response = await client_admin.patch(f"/api/v1/admin/{resource}/1", json=data)
    assert response.status_code == 200
    assert response.json()["field"] == "new_value"

async def test_update_{resource}_not_found():
    response = await client_admin.patch(f"/api/v1/admin/{resource}/999999", json=data)
    assert response.status_code == 404

async def test_update_{resource}_validation_error():
    invalid_data = {"field": "invalid"}
    response = await client_admin.patch(f"/api/v1/admin/{resource}/1", json=invalid_data)
    assert response.status_code == 422
```

**Delete (DELETE):**
```python
async def test_delete_{resource}_success():
    response = await client_admin.delete(f"/api/v1/admin/{resource}/1")
    assert response.status_code == 204

async def test_delete_{resource}_not_found():
    response = await client_admin.delete(f"/api/v1/admin/{resource}/999999")
    assert response.status_code == 404

async def test_delete_{resource}_cascade():
    # Verify related records are handled correctly
    response = await client_admin.delete(f"/api/v1/admin/{resource}/1")
    assert response.status_code == 204
    # Verify related records deleted or nullified
```

#### 4. Pagination & Filtering Tests
```python
async def test_{resource}_pagination():
    response = await client_admin.get(
        f"/api/v1/admin/{resource}",
        params={"limit": 10, "offset": 0}
    )
    assert response.status_code == 200
    assert len(response.json()["items"]) <= 10

async def test_{resource}_filtering():
    response = await client_admin.get(
        f"/api/v1/admin/{resource}",
        params={"filter_field": "value"}
    )
    assert response.status_code == 200
    # Verify filtering works correctly

async def test_{resource}_sorting():
    response = await client_admin.get(
        f"/api/v1/admin/{resource}",
        params={"sort_by": "created_at", "order": "desc"}
    )
    assert response.status_code == 200
    items = response.json()["items"]
    # Verify items are sorted correctly
```

#### 5. Input Validation Tests
```python
async def test_{resource}_sql_injection_prevention():
    malicious_input = "'; DROP TABLE users; --"
    response = await client_admin.get(
        f"/api/v1/admin/{resource}",
        params={"search": malicious_input}
    )
    assert response.status_code == 200  # Should handle safely

async def test_{resource}_xss_prevention():
    xss_input = "<script>alert('xss')</script>"
    response = await client_admin.post(
        f"/api/v1/admin/{resource}",
        json={"name": xss_input}
    )
    # Should sanitize or reject

async def test_{resource}_invalid_types():
    response = await client_admin.post(
        f"/api/v1/admin/{resource}",
        json={"numeric_field": "not_a_number"}
    )
    assert response.status_code == 422
```

#### 6. Business Logic Tests
**Specific to each endpoint:**

**Analytics:**
```python
async def test_analytics_aggregation_accuracy():
    # Create test data
    # Fetch analytics
    # Verify aggregation calculations are correct

async def test_analytics_date_range_filtering():
    # Test date range queries return correct data
```

**Audit Security:**
```python
async def test_audit_log_creation_on_admin_action():
    # Perform admin action
    # Verify audit log entry created

async def test_security_incident_detection():
    # Trigger security event
    # Verify incident logged
```

**Task Queue:**
```python
async def test_task_queue_status_updates():
    # Enqueue task
    # Update status
    # Verify status change

async def test_task_queue_retry_mechanism():
    # Simulate task failure
    # Verify retry scheduled
```

---

## Test File Organization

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

Total: ~150 integration tests
```

---

## Test Fixtures Required

### Common Fixtures (in conftest.py)

```python
@pytest.fixture
async def client_admin(client: AsyncClient, admin_user: User):
    """Authenticated admin client."""
    # Login as admin
    # Return authenticated client

@pytest.fixture
async def client_user(client: AsyncClient, regular_user: User):
    """Authenticated regular user client (non-admin)."""
    # Login as regular user
    # Return authenticated client

@pytest.fixture
async def sample_podcast(session: AsyncSession):
    """Create sample podcast for testing."""

@pytest.fixture
async def sample_episode(session: AsyncSession, sample_podcast: Podcast):
    """Create sample episode for testing."""

@pytest.fixture
async def sample_caster(session: AsyncSession):
    """Create sample caster for testing."""
```

---

## TDD Workflow

### RED-GREEN-REFACTOR Cycle

**🔴 RED Phase:**
1. Write failing test for authentication
2. Write failing test for authorization
3. Write failing test for successful operation
4. Run tests → All fail ✗

**🟢 GREEN Phase:**
1. Tests should already pass (endpoints exist)
2. If endpoint bugs found, fix them
3. Run tests → All pass ✓

**🔵 REFACTOR Phase:**
1. Improve test readability
2. Extract common test utilities
3. Add edge case tests
4. Run tests → All still pass ✓

---

## Acceptance Criteria

### Per-File Requirements

**Each admin endpoint file must have:**
- [ ] ≥80% line coverage
- [ ] ≥90% branch coverage for auth/security logic
- [ ] All HTTP methods tested (GET, POST, PATCH, DELETE as applicable)
- [ ] All error codes tested (400, 401, 403, 404, 422, 500)
- [ ] Authentication tests (401 when not authenticated)
- [ ] Authorization tests (403 when not admin)
- [ ] Input validation tests (422 for invalid data)
- [ ] Pagination tests (limit, offset)
- [ ] Filtering/search tests
- [ ] Sorting tests
- [ ] SQL injection prevention tests
- [ ] XSS prevention tests

### Module-Wide Requirements

**Upon completion:**
- [ ] All 11 files reach ≥80% coverage
- [ ] Overall module coverage: ≥85%
- [ ] Zero failing tests
- [ ] All tests pass in CI/CD pipeline
- [ ] Test execution time: <2 minutes for full suite
- [ ] No hardcoded credentials or secrets in tests
- [ ] All database operations use transactions (rollback after tests)
- [ ] All tests are idempotent (can run multiple times)

---

## Implementation Phases

### Phase 1: Authentication & Authorization (Week 1)
- [ ] Implement auth tests for all 11 endpoints
- [ ] Verify 401/403 responses
- [ ] Coverage: +15%

### Phase 2: CRUD Operations (Week 2)
- [ ] Implement CRUD tests for each resource
- [ ] Test successful operations (200, 201, 204)
- [ ] Test not found errors (404)
- [ ] Coverage: +30%

### Phase 3: Validation & Error Handling (Week 3)
- [ ] Implement input validation tests
- [ ] Test error responses (422, 400)
- [ ] SQL injection & XSS tests
- [ ] Coverage: +20%

### Phase 4: Business Logic & Edge Cases (Week 4)
- [ ] Endpoint-specific business logic tests
- [ ] Pagination, filtering, sorting tests
- [ ] Edge cases and boundary conditions
- [ ] Coverage: +20%

**Total Duration:** 4 weeks
**Final Coverage:** 85%+

---

## Dependencies & References

### Required Reading
- `backend/app/api/v1/admin/*.py` - Source code for all endpoints
- `backend/tests/integration/api/test_admin_*.py` - Existing test patterns
- `docs/api-design.md` - API design standards
- `docs/testing-guide.md` - Testing standards and patterns

### Database Schema
- See `docs/db_datamodel.md` for complete schema
- Key tables: podcasts, episodes, casters, users, rss_sources, audit_logs, task_queue

### Authentication
- FastAPI Users library for auth
- JWT tokens for authentication
- RBAC with admin/user roles

---

## Risk Mitigation

### Potential Issues

**Issue:** Tests may fail due to missing database migrations
**Mitigation:** Run `alembic upgrade head` before test suite

**Issue:** Tests may interfere with each other (shared state)
**Mitigation:** Use database transactions, rollback after each test

**Issue:** Authentication setup complexity
**Mitigation:** Use reusable fixtures for auth clients

**Issue:** Slow test execution
**Mitigation:** Use pytest-xdist for parallel execution

---

## Success Metrics

### Quantitative
- **Line coverage:** 80%+ for each file
- **Branch coverage:** 75%+ overall
- **Test count:** ~150 integration tests
- **Test execution time:** <2 minutes
- **Zero flaky tests**

### Qualitative
- All admin operations have security tests
- All error paths are tested
- Tests serve as API documentation
- Tests catch regressions effectively

---

## Notes for AI Developer

### Important Considerations

1. **Do NOT skip tests** - Complete all 150 tests before marking done
2. **Follow TDD strictly** - Write tests first, verify they work
3. **Use existing patterns** - Reference `tests/integration/api/test_admin_*.py` for style
4. **Database isolation** - Every test must be isolated (use transactions)
5. **No hardcoded values** - Use fixtures for test data
6. **Security first** - Every endpoint needs auth/authz tests
7. **Document assumptions** - Add comments explaining complex test scenarios

### Test Execution Verification

Before marking complete, verify:
```bash
# Run admin API tests only
pytest tests/integration/api/admin/ -v

# Check coverage
pytest tests/integration/api/admin/ --cov=app/api/v1/admin --cov-report=term-missing

# Verify 80%+ coverage for each file
pytest tests/integration/api/admin/ --cov=app/api/v1/admin --cov-report=html
# Open htmlcov/index.html and verify each file
```

Expected output:
```
tests/integration/api/admin/ ............................ [ 100% ]

app/api/v1/admin/analytics.py        51      8   84.31%
app/api/v1/admin/audit_security.py   48      7   85.42%
app/api/v1/admin/casters.py         107     18   83.18%
...
TOTAL                               896    142   84.15%
```

---

**Status:** Ready for implementation
**Last Updated:** 2025-11-08
**Document Version:** 1.0
