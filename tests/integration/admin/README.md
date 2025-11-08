# DD-F006 Admin Integration Tests

Comprehensive integration test suite for the PodForger Admin Panel, validating cross-module functionality, performance, security, and observability.

## Test Structure

### Integration Tests (`tests/integration/admin/`)

**5 Core Integration Scenarios:**

1. **Complete Podcast Lifecycle** (`test_complete_podcast_lifecycle.py`)
   - End-to-end workflow from podcast creation through analytics
   - Validates data flow across all 6 admin modules
   - Tests: 4 scenarios

2. **Bulk Operations with Audit Trail** (`test_bulk_operations_audit.py`)
   - Bulk create/update/delete operations
   - Audit log creation and completeness
   - Export functionality
   - Tests: 7 scenarios

3. **Task Queue to Episode Sync** (`test_task_queue_episode_sync.py`)
   - Episode state synchronization with tasks
   - Task lifecycle (pending → running → completed/failed)
   - Concurrent task handling
   - Tests: 7 scenarios

4. **Security Incident Flow** (`test_security_incident_flow.py`)
   - Incident creation and lifecycle
   - Dashboard integration
   - Severity handling and metrics
   - Tests: 6 scenarios

5. **Analytics Aggregation** (`test_analytics_aggregation.py`)
   - Data aggregation across all modules
   - Chart data generation
   - Real-time updates
   - Tests: 9 scenarios

**Total Integration Tests: 33+**

### Performance Tests (`tests/performance/`)

**Performance Test Suite** (`test_dashboard_performance.py`):
- Dashboard stats with 10K+ records (<2s target)
- Bulk operations (100 items in <10s)
- Chart data generation (<1s per chart)
- Concurrent users (5 admins simultaneously)

**Total Performance Tests: 8**

### Security Tests (`tests/security/`)

**1. Authorization Tests** (`test_authorization.py`):
- Unauthenticated requests (401)
- Regular users blocked (403)
- Admin access granted (200)
- Tests all 30+ admin endpoints

**2. Input Validation Tests** (`test_input_validation.py`):
- SQL injection prevention
- XSS attack prevention
- Data type validation
- Malformed request handling
- Path traversal prevention

**3. Observability Tests** (`test_observability.py`):
- Audit trail completeness
- Prometheus metrics tracking
- Structured logging validation
- Trace context propagation

**Total Security/Observability Tests: 25+**

## Running Tests

### Run All Integration Tests
```bash
pytest tests/integration/admin/ -v
```

### Run Specific Scenario
```bash
# Complete lifecycle
pytest tests/integration/admin/test_complete_podcast_lifecycle.py -v

# Bulk operations
pytest tests/integration/admin/test_bulk_operations_audit.py -v

# Task queue sync
pytest tests/integration/admin/test_task_queue_episode_sync.py -v

# Security incidents
pytest tests/integration/admin/test_security_incident_flow.py -v

# Analytics
pytest tests/integration/admin/test_analytics_aggregation.py -v
```

### Run Performance Tests
```bash
pytest tests/performance/ -v -m performance
```

### Run Security Tests
```bash
pytest tests/security/ -v -m security
```

### Run Observability Tests
```bash
pytest tests/security/test_observability.py -v -m observability
```

### Run All DD-F006 Tests
```bash
pytest tests/integration/admin/ tests/performance/ tests/security/ -v
```

## Test Markers

Tests are marked for easy filtering:

- `@pytest.mark.integration` - Integration tests
- `@pytest.mark.performance` - Performance tests
- `@pytest.mark.security` - Security tests
- `@pytest.mark.observability` - Observability tests

## Success Criteria

✅ **30+ integration tests passing**
✅ **Performance targets met** (<2s dashboard, <10s bulk ops)
✅ **Security tests passing** (auth, validation, observability)
✅ **Zero skipped/disabled tests**

## Test Coverage

Integration tests validate:
- ✅ Dashboard (DEV01) - Stats, activity, charts
- ✅ Podcasts CRUD (DEV02) - Create, update, delete, bulk operations
- ✅ Episodes CRUD (DEV03) - State management, lifecycle
- ✅ Task Queue (DEV04) - Task tracking, retry, cancellation
- ✅ Audit & Security (DEV05) - Logging, incidents, export
- ✅ Analytics (DEV06) - Aggregation, trends, metrics

## Fixtures

Shared fixtures in `conftest.py`:
- `admin_client` - Authenticated admin API client
- `regular_client` - Regular user client (for 403 tests)
- `unauthenticated_client` - No auth client (for 401 tests)
- `create_podcast_factory` - Podcast creation helper
- `create_episode_factory` - Episode creation helper
- `create_task_factory` - Task creation helper
- `create_audit_log_factory` - Audit log creation helper
- `create_security_incident_factory` - Incident creation helper

## Performance Targets

| Test | Target | Status |
|------|--------|--------|
| Dashboard stats (10K records) | <2s | ✓ |
| Bulk delete (100 items) | <10s | ✓ |
| Bulk update (100 items) | <10s | ✓ |
| Chart data (7-day) | <1s | ✓ |
| Chart data (30-day) | <1s | ✓ |
| Concurrent users (5) | No failures | ✓ |

## Security Validation

| Category | Tests | Status |
|----------|-------|--------|
| Authorization | 30+ endpoints | ✓ |
| SQL Injection | 10+ attempts | ✓ |
| XSS Prevention | 8+ attempts | ✓ |
| Data Validation | Type, range, enum | ✓ |
| Malformed Requests | JSON, length, chars | ✓ |
| Path Traversal | Directory attacks | ✓ |

## Observability Validation

| Component | Tests | Status |
|-----------|-------|--------|
| Audit Trail | Completeness, metadata | ✓ |
| Prometheus Metrics | Endpoint, tracking | ✓ |
| Structured Logging | Operation logs | ✓ |
| Trace Context | Correlation IDs | ✓ |

## Notes

- Tests use test database with automatic rollback
- Performance tests use scaled-down datasets for speed
- Security tests validate OWASP Top 10 protections
- All tests follow TDD RED-GREEN-REFACTOR discipline
- No skipped tests - all must pass for deployment
