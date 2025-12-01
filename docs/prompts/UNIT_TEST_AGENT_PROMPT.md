# Unit Test Agent Prompt

Copy the template below and fill in the `[VARIABLES]` section for your target module.

---

## [VARIABLES] - Fill These In

```
MODULE_NAME: [e.g., services-billing, workers, auth, core]
SOURCE_PATH: [e.g., backend/app/services]
TEST_PATH: [e.g., backend/tests/unit/services]
TARGET_FILES: [e.g., billing_service.py, stripe_service.py, subscription_service.py]
```

---

## PROMPT (Copy Below This Line)

---

# Unit Test Implementation Task: {MODULE_NAME}

## Objective
Fix any failing existing unit tests, identify missing test coverage, and write comprehensive unit tests for the specified module to achieve 80%+ coverage.

## Target Module
- **Source Path**: `{SOURCE_PATH}`
- **Test Path**: `{TEST_PATH}`
- **Target Files**: `{TARGET_FILES}`

## Instructions

### Phase 1: Assessment (Do First)
1. Read all source files in the target module
2. Read all existing test files for this module
3. Run existing tests to identify failures:
   ```bash
   cd backend && python -m pytest {TEST_PATH}/ -v --tb=short 2>&1 | head -100
   ```
4. Note which source files have NO corresponding test file

### Phase 2: Fix Failing Tests
1. For each failing test:
   - Read the test and understand what it's testing
   - Read the source code being tested
   - Fix the test OR fix the source code (prefer fixing tests unless there's a clear bug)
2. Re-run tests to confirm fixes work
3. Do NOT skip or delete failing tests

### Phase 3: Write Missing Tests
For each source file without adequate test coverage:

1. **Analyze the source file**:
   - Identify all public functions/methods
   - Identify edge cases, error conditions, boundary conditions
   - Note any external dependencies that need mocking

2. **Create test file** at `{TEST_PATH}/test_{filename}.py`

3. **Write tests following this pattern**:
   ```python
   """Unit tests for {module_name}."""
   import pytest
   from unittest.mock import AsyncMock, MagicMock, patch

   # Import the module under test
   from app.{module_path} import {ClassOrFunction}


   class TestClassName:
       """Tests for ClassName."""

       def test_method_success_case(self):
           """Test method with valid input."""
           # Arrange
           # Act
           # Assert

       def test_method_edge_case(self):
           """Test method with edge case input."""
           pass

       def test_method_error_handling(self):
           """Test method raises appropriate errors."""
           pass
   ```

4. **Testing requirements**:
   - Test all public methods/functions
   - Test success cases, error cases, edge cases
   - Mock external dependencies (database, HTTP, file I/O)
   - Use `pytest.raises` for expected exceptions
   - Use `@pytest.mark.asyncio` for async functions
   - Aim for 80%+ line coverage per file

### Phase 4: Verification
1. Run all tests for this module:
   ```bash
   cd backend && python -m pytest {TEST_PATH}/ -v --tb=short
   ```
2. Check coverage:
   ```bash
   cd backend && python -m pytest {TEST_PATH}/ --cov={SOURCE_PATH} --cov-report=term-missing
   ```
3. ALL tests must pass before completion

## Constraints
- Do NOT stop to ask questions - make reasonable decisions and continue
- Do NOT skip tests or mark them as xfail/skip
- Do NOT leave TODO comments - complete everything
- Mock external services (database, HTTP, file system)
- Follow existing test patterns in the codebase
- Keep tests focused and independent

## Test Database
Tests should NOT require a running database. Mock all database calls:
```python
@pytest.fixture
def mock_session():
    session = AsyncMock()
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    return session
```

## Output
When complete, provide a brief summary:
```
## Summary: {MODULE_NAME}
- Tests fixed: X
- Tests written: Y
- Files covered: Z
- Final result: ALL PASSING / X FAILURES
- Coverage: XX%
```

---

## Example Module Configurations

### services-billing
```
MODULE_NAME: services-billing
SOURCE_PATH: backend/app/services
TEST_PATH: backend/tests/unit/services
TARGET_FILES: billing_service.py, stripe_service.py, subscription_service.py
```

### workers
```
MODULE_NAME: workers
SOURCE_PATH: backend/app/workers
TEST_PATH: backend/tests/unit/workers
TARGET_FILES: queue_worker.py, scheduler_daemon.py, tts_worker.py
```

### auth
```
MODULE_NAME: auth
SOURCE_PATH: backend/app/auth
TEST_PATH: backend/tests/unit/auth
TARGET_FILES: backend.py, dependencies.py, jwt_manager.py, metrics.py, user_manager.py
```

### core
```
MODULE_NAME: core
SOURCE_PATH: backend/app/core
TEST_PATH: backend/tests/unit/core
TARGET_FILES: celery_app.py, database.py, episode_context.py, episode_metrics.py, episode_stage.py, exceptions.py, feature_gates.py, langfuse_client.py, metrics.py
```

### services-audio
```
MODULE_NAME: services-audio
SOURCE_PATH: backend/app/services
TEST_PATH: backend/tests/unit/services
TARGET_FILES: audio_concatenation_service.py, audio_file_service.py, audio_generation_service.py, audio_processing_service.py, audio_storage_service.py, vibevoice_client.py
```

### tasks
```
MODULE_NAME: tasks
SOURCE_PATH: backend/app/tasks
TEST_PATH: backend/tests/unit/tasks
TARGET_FILES: classification_tasks.py, cleanup_tasks.py, episode_tasks.py, rss_tasks.py
```

### schemas (batch 1)
```
MODULE_NAME: schemas-batch1
SOURCE_PATH: backend/app/schemas
TEST_PATH: backend/tests/unit/schemas
TARGET_FILES: billing.py, caster.py, content_area.py, episode.py, notification.py
```

### middleware
```
MODULE_NAME: middleware
SOURCE_PATH: backend/app/middleware
TEST_PATH: backend/tests/unit/middleware
TARGET_FILES: cors_middleware.py, request_tracing.py
```
