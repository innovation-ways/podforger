# F057 - Backend Testing Restructure: Implementation Prompt

**For**: AI Developer Agent
**Task**: Implement backend test restructuring
**Parent Document**: `docs/design/F057-Backend-Testing-Restructure.md`
**Guidelines**: Follow `docs/AI_DEVELOPMENT_GUIDELINE.md`

---

## Task Overview

You are tasked with restructuring the PodForger backend test suite to separate unit, integration, and E2E tests, removing database dependencies from unit tests, and migrating all 1,421 tests to the new structure.

---

## Pre-Implementation Requirements

### 1. Read Required Documents

**MUST READ before starting:**
- `docs/design/F057-Backend-Testing-Restructure.md` - Complete design specification
- `CLAUDE.md` - PodForger development guidelines and TDD requirements
- `docs/AI_DEVELOPMENT_GUIDELINE.md` - AI development workflow
- `TESTING.md` - Testing guidelines

### 2. Understand Current State

**Review these files:**
- `backend/tests/conftest.py` - Current fixture structure (PROBLEMATIC)
- `backend/pytest.ini` or `backend/pyproject.toml` - Current pytest config
- Sample test files to understand patterns

**Key Problem to Fix:**
```python
# backend/tests/conftest.py line 28
@pytest.fixture(scope="session", autouse=True)  # ← REMOVE autouse=True
def setup_test_db():
    ...
```

### 3. Verify Environment

```bash
# Ensure PostgreSQL test database is running (for integration tests)
docker-compose -f docker-compose.dev.yml up -d postgres-test

# Verify connection
psql -h localhost -p 5433 -U podforger -d podforger_test -c "SELECT 1"
```

---

## Implementation Phases

### Phase 1: Create Test Infrastructure (Week 1, Days 1-2)

#### Task 1.1: Create Test Utilities Module

**File**: `backend/tests/utils/__init__.py`
```python
"""Test utilities for PodForger backend tests."""
```

**File**: `backend/tests/utils/mocks.py`
- Implement `MockDatabaseSession` class
- Implement `MockLLMClient` class
- Implement `MockTTSClient` class
- Implement `MockS3Client` class
- Implement `create_mock_http_response()` function
- **Source**: See design doc Section 8 "Mock Utilities and Factories"

**File**: `backend/tests/utils/factories.py`
- Implement `PodcastFactory` class
- Implement `EpisodeFactory` class
- Implement `ArticleFactory` class
- Implement `UserFactory` class
- **Source**: See design doc Section 8 "Mock Utilities and Factories"

**File**: `backend/tests/utils/assertions.py`
- Implement `assert_recent_timestamp()`
- Implement `assert_valid_uuid()`
- Implement `assert_valid_url()`
- Implement `assert_audio_data()`
- **Source**: See design doc Section 8 "Mock Utilities and Factories"

**Verification**:
```bash
# Test imports work
python -c "from tests.utils.mocks import MockDatabaseSession; print('✓')"
python -c "from tests.utils.factories import PodcastFactory; print('✓')"
```

#### Task 1.2: Update Root conftest.py

**File**: `backend/tests/conftest.py`

**Changes**:
1. **Remove `autouse=True`** from `setup_test_db` fixture (line 28)
2. Keep all other fixtures (session, client, admin_user, admin_token, etc.)
3. Add pytest_configure() to register markers
4. **CRITICAL**: Verify `session` fixture explicitly depends on `setup_test_db`

**Source**: See design doc Section 7 "Conftest Architecture" → "Root conftest.py"

**Verification**:
```bash
# Verify autouse is removed
grep "autouse=True" backend/tests/conftest.py
# Expected: NO matches (or only in integration conftest later)
```

#### Task 1.3: Create Unit Tests conftest.py

**File**: `backend/tests/unit/conftest.py`

**Create**:
- Mock fixtures only (no database)
- `@pytest.fixture def mock_db_session()`
- `@pytest.fixture def mock_ollama_client()`
- `@pytest.fixture def mock_openai_client()`
- `@pytest.fixture def mock_http_client()`
- Test data factories
- Add `pytestmark = pytest.mark.unit`

**Source**: See design doc Section 7 "Conftest Architecture" → "Unit Tests conftest.py"

#### Task 1.4: Create Integration Tests conftest.py

**File**: `backend/tests/integration/conftest.py`

**Create**:
- Database setup fixture with `autouse=True` (OK for integration directory)
- Reuse session fixture from root conftest
- Add `pytestmark = pytest.mark.integration`

**Source**: See design doc Section 7 "Conftest Architecture" → "Integration Tests conftest.py"

#### Task 1.5: Create E2E Tests conftest.py

**File**: `backend/tests/e2e/conftest.py`

**Create**:
- E2E system setup fixture
- `wait_for_job_completion` helper
- Add `pytestmark = pytest.mark.e2e`

**Source**: See design doc Section 7 "Conftest Architecture" → "E2E Tests conftest.py"

#### Task 1.6: Update pytest Configuration

**File**: `pytest.ini` (root level)

**Update**:
- Add test markers (unit, integration, e2e, slow, requires_db)
- Configure asyncio mode
- Configure coverage settings
- Update testpaths

**Source**: See design doc Section 10 "Pytest Configuration"

**Verification**:
```bash
# Verify markers registered
pytest --markers | grep "unit:"
pytest --markers | grep "integration:"
pytest --markers | grep "e2e:"
```

---

### Phase 2: Migrate Unit Tests (Week 1, Days 3-5)

#### Task 2.1: Audit and Categorize Tests

**Process**:
1. Read each test file in `backend/tests/unit/`
2. For each test function, determine:
   - Uses `session` or `client` fixture? → Integration test
   - Uses only mocks? → True unit test
   - Tests full workflow? → E2E test

3. Create categorization list:
   ```
   File: tests/unit/tasks/test_registry.py
   - test_register_task_decorator_exists → STAYS (pure logic)
   - test_register_task_adds_to_registry → STAYS (pure logic)

   File: tests/unit/models/test_podcast_model.py
   - test_podcast_creation_with_required_fields → MOVE to integration/models/
   - test_podcast_title_required → MOVE to integration/models/
   ```

**Deliverable**: Complete categorization of all test files

#### Task 2.2: Migrate Pure Logic Tests (Priority 1)

**Files to migrate (STAY in unit/, just update fixtures)**:
- `tests/unit/tasks/test_registry.py` - Pure logic, no DB
- `tests/unit/schemas/test_*.py` - Pydantic validation
- `tests/unit/auth/test_password_validation.py` - Pure logic
- `tests/unit/auth/test_jwt_tokens.py` - Token logic

**Process**:
1. Update imports to use `tests.utils.mocks`
2. Replace DB fixtures with mock fixtures
3. Run tests to verify they pass WITHOUT database

**Example**:
```python
# BEFORE
async def test_something(session):
    podcast = Podcast(...)
    session.add(podcast)
    await session.commit()

# AFTER
def test_something(mock_db_session, podcast_factory):
    podcast_data = podcast_factory()
    # Test logic without DB
```

**Verification**:
```bash
# Stop database
docker-compose stop postgres-test

# Run unit tests (should NOT fail)
pytest tests/unit/tasks/test_registry.py -v

# Expected: All tests pass WITHOUT database
```

#### Task 2.3: Split Model Tests (Priority 2)

**Files to split**:
- `tests/unit/models/test_podcast_model.py`
- `tests/unit/models/test_episode_model.py`
- `tests/unit/models/test_caster_model.py`

**Split into**:
1. **Unit**: `tests/unit/models/test_podcast_validation.py`
   - Test field validation
   - Test default values
   - Test schema definitions
   - NO database operations

2. **Integration**: `tests/integration/models/test_podcast_crud.py`
   - Test database CREATE
   - Test database READ
   - Test database UPDATE
   - Test database DELETE
   - Test relationships

**Verification**:
```bash
# Unit tests (no DB)
docker-compose stop postgres-test
pytest tests/unit/models/ -v

# Integration tests (with DB)
docker-compose start postgres-test
pytest tests/integration/models/ -v
```

#### Task 2.4: Split Service Tests (Priority 3)

**Files to split**:
- `tests/unit/services/test_article_classification_service.py`
- `tests/unit/services/test_script_generation_service.py`
- `tests/unit/services/test_topic_discovery_service.py`

**Split into**:
1. **Unit**: `tests/unit/services/test_*_logic.py`
   - Mock LLM clients
   - Mock database session
   - Test business logic only

2. **Integration**: `tests/integration/services/test_*.py`
   - Real database
   - Mock LLM clients (optional)
   - Test service with DB persistence

---

### Phase 3: Migrate Integration Tests (Week 2, Days 1-2)

#### Task 3.1: Move API Tests to Integration

**Files to move**:
- `tests/unit/api/admin/test_analytics.py` → `tests/integration/api/admin/test_analytics_api.py`
- `tests/unit/api/admin/test_dashboard.py` → `tests/integration/api/admin/test_dashboard_api.py`
- `tests/unit/api/admin/test_podcasts_crud.py` → `tests/integration/api/admin/test_podcasts_api.py`

**Process**:
1. Move file to integration directory
2. Update imports
3. Verify tests use `client` and `session` fixtures
4. Run tests with database

**Verification**:
```bash
# Start database
docker-compose up -d postgres-test

# Run integration API tests
pytest tests/integration/api/ -v

# Expected: All tests pass with real database
```

#### Task 3.2: Consolidate Integration Tests

**Review existing integration tests**:
- `tests/integration/api/` - Already in correct location
- `tests/integration/tasks/` - Already in correct location

**Verify**:
- All use real database
- All have proper cleanup
- All are in integration/ directory

---

### Phase 4: Create E2E Tests (Week 2, Day 3)

#### Task 4.1: Create E2E Test Directory

**Create**:
- `backend/tests/e2e/__init__.py`
- `backend/tests/e2e/conftest.py`

#### Task 4.2: Write Initial E2E Tests

**File**: `backend/tests/e2e/test_episode_generation_pipeline.py`

**Test**: Full episode generation workflow
1. Create podcast
2. Add RSS sources
3. Fetch RSS feeds
4. Classify articles
5. Discover topics
6. Generate scripts
7. Generate audio
8. Verify episode file

**Source**: See design doc Section 5 "Test Type Definitions" → "E2E Tests"

---

### Phase 5: Final Verification (Week 2, Days 4-5)

#### Task 5.1: Run Complete Test Suite

```bash
# 1. Unit tests (no DB)
docker-compose stop postgres-test
pytest tests/unit/ -v
# Expected: All pass in <1 minute

# 2. Integration tests (with DB)
docker-compose start postgres-test
pytest tests/integration/ -v
# Expected: All pass in <3 minutes

# 3. Full suite with coverage
pytest tests/ -v --cov=app --cov-report=html --cov-fail-under=80
# Expected: 80%+ coverage
```

#### Task 5.2: Update Documentation

**Update**:
- `docs/testing-guide.md` - Add new test structure
- `TESTING.md` - Update quick reference

#### Task 5.3: Clean Up

**Delete old files** (after verification):
- Any duplicate test files
- Old conftest files (if created backups)

---

## TDD Requirements

### Red-Green-Refactor Discipline

**🔴 RED**: Write infrastructure code first
- Create test utilities
- Create conftest files
- Verify imports work

**🟢 GREEN**: Migrate tests
- One test file at a time
- Verify each file passes before moving next

**🔵 REFACTOR**: Optimize
- Remove code duplication
- Improve mock reusability

### Coverage Requirements

- Maintain 80%+ overall coverage
- Unit tests: 90%+ coverage of business logic
- Integration tests: 80%+ coverage of APIs

---

## Pain Point Mitigations

### Issue 1: Database Connection Failures

**Problem**: Tests fail with "Connection refused"

**Solution**:
- Check conftest.py - remove `autouse=True` from `setup_test_db`
- Verify unit tests don't use `session` or `client` fixtures
- Use mock_db_session instead

### Issue 2: Import Errors

**Problem**: Cannot import test utilities

**Solution**:
- Verify `backend/tests/utils/__init__.py` exists
- Check PYTHONPATH includes backend directory
- Use relative imports: `from tests.utils.mocks import ...`

### Issue 3: Fixture Not Found

**Problem**: `fixture 'mock_db_session' not found`

**Solution**:
- Check `tests/unit/conftest.py` defines the fixture
- Verify test file is in correct directory (`tests/unit/`)
- Check fixture name spelling

---

## Verification Checklist

Before marking task complete, verify:

- [ ] All test utilities created and importable
- [ ] Root conftest.py has NO `autouse=True` on `setup_test_db`
- [ ] Unit, integration, E2E conftest files created
- [ ] pytest.ini updated with markers
- [ ] Unit tests run WITHOUT database
- [ ] Integration tests run WITH database
- [ ] All 1,421 tests still pass
- [ ] 80%+ coverage maintained
- [ ] Documentation updated

---

## Acceptance Criteria

### Functional ✅

- [ ] Unit tests run in <1 minute
- [ ] Integration tests run in <3 minutes
- [ ] All tests pass
- [ ] 80%+ coverage

### Structural ✅

- [ ] Clear directory separation (unit/integration/e2e)
- [ ] No database dependency in unit tests
- [ ] Mock utilities reusable
- [ ] Conftest architecture clean

---

## References

- Design Doc: `docs/design/F057-Backend-Testing-Restructure.md`
- Guidelines: `docs/AI_DEVELOPMENT_GUIDELINE.md`
- Project Guidelines: `CLAUDE.md`
- Testing Guide: `TESTING.md`

---

**Ready to implement!** Follow phases sequentially, commit after each phase, and verify before proceeding to next phase.
