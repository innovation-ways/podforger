# Unit Test Agent Prompts - Ready to Copy-Paste

**Generated**: 2025-12-01
**Total Prompts**: 16 modules
**Usage**: Copy the entire prompt section (between the `---` lines) and paste into a new Claude session

---

## Table of Contents

| # | Module | Priority | Files |
|---|--------|----------|-------|
| 1 | [workers](#1-workers) | HIGH | 3 |
| 2 | [services-billing](#2-services-billing) | HIGH | 3 |
| 3 | [auth](#3-auth) | HIGH | 5 |
| 4 | [core](#4-core) | HIGH | 9 |
| 5 | [services-audio](#5-services-audio) | HIGH | 6 |
| 6 | [services-episode](#6-services-episode) | HIGH | 4 |
| 7 | [services-user](#7-services-user) | HIGH | 5 |
| 8 | [services-content](#8-services-content) | HIGH | 5 |
| 9 | [services-infra](#9-services-infra) | HIGH | 6 |
| 10 | [tasks](#10-tasks) | MEDIUM | 4 |
| 11 | [schemas-batch1](#11-schemas-batch1) | MEDIUM | 7 |
| 12 | [schemas-batch2](#12-schemas-batch2) | MEDIUM | 7 |
| 13 | [schemas-batch3](#13-schemas-batch3) | MEDIUM | 7 |
| 14 | [middleware](#14-middleware) | MEDIUM | 2 |
| 15 | [services-tts-providers](#15-services-tts-providers) | LOW | 1 |
| 16 | [utils](#16-utils) | LOW | 1 |

--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------

## 1. workers  (DONE)

**Priority**: HIGH | **Files**: 3 | **Current Coverage**: 0%

---

# Unit Test Implementation Task: workers

## Objective
Fix any failing existing unit tests, identify missing test coverage, and write comprehensive unit tests for the workers module to achieve 80%+ coverage.

## Target Module
- **Source Path**: `backend/app/workers`
- **Test Path**: `backend/tests/unit/workers`
- **Target Files**:
  - `queue_worker.py`
  - `scheduler_daemon.py`
  - `tts_worker.py`

## Instructions

### Phase 1: Assessment (Do First)
1. Read all source files in the target module:
   - `backend/app/workers/queue_worker.py`
   - `backend/app/workers/scheduler_daemon.py`
   - `backend/app/workers/tts_worker.py`
2. Read all existing test files for this module (if any exist)
3. Run existing tests to identify failures:
   ```bash
   cd backend && python -m pytest tests/unit/workers/ -v --tb=short 2>&1 | head -100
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

2. **Create test file** following the pattern `tests/unit/workers/test_{filename}.py`

3. **Write tests following this pattern**:
   ```python
   """Unit tests for {module_name}."""
   import pytest
   from unittest.mock import AsyncMock, MagicMock, patch

   # Import the module under test
   from app.workers.{module} import {ClassOrFunction}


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
   cd backend && python -m pytest tests/unit/workers/ -v --tb=short
   ```
2. Check coverage:
   ```bash
   cd backend && python -m pytest tests/unit/workers/ --cov=app/workers --cov-report=term-missing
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
## Summary: workers
- Tests fixed: X
- Tests written: Y
- Files covered: Z
- Final result: ALL PASSING / X FAILURES
- Coverage: XX%
```

--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------

## 2. services-billing (DONE)

**Priority**: HIGH | **Files**: 3 | **Current Coverage**: 0%

---

# Unit Test Implementation Task: services-billing

## Objective
Fix any failing existing unit tests, identify missing test coverage, and write comprehensive unit tests for the billing services module to achieve 80%+ coverage.

## Target Module
- **Source Path**: `backend/app/services`
- **Test Path**: `backend/tests/unit/services`
- **Target Files**:
  - `billing_service.py`
  - `stripe_service.py`
  - `subscription_service.py`

## Instructions

### Phase 1: Assessment (Do First)
1. Read all source files in the target module:
   - `backend/app/services/billing_service.py`
   - `backend/app/services/stripe_service.py`
   - `backend/app/services/subscription_service.py`
2. Read all existing test files for this module (if any exist)
3. Run existing tests to identify failures:
   ```bash
   cd backend && python -m pytest tests/unit/services/test_billing*.py tests/unit/services/test_stripe*.py tests/unit/services/test_subscription*.py -v --tb=short 2>&1 | head -100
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
   - Note any external dependencies that need mocking (especially Stripe API)

2. **Create test file** following the pattern `tests/unit/services/test_{filename}.py`

3. **Write tests following this pattern**:
   ```python
   """Unit tests for {module_name}."""
   import pytest
   from unittest.mock import AsyncMock, MagicMock, patch

   from app.services.{module} import {ClassOrFunction}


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
   - Mock Stripe API calls completely
   - Mock external dependencies (database, HTTP, file I/O)
   - Use `pytest.raises` for expected exceptions
   - Use `@pytest.mark.asyncio` for async functions
   - Aim for 80%+ line coverage per file

### Phase 4: Verification
1. Run all tests for this module:
   ```bash
   cd backend && python -m pytest tests/unit/services/test_billing*.py tests/unit/services/test_stripe*.py tests/unit/services/test_subscription*.py -v --tb=short
   ```
2. Check coverage:
   ```bash
   cd backend && python -m pytest tests/unit/services/test_billing*.py tests/unit/services/test_stripe*.py tests/unit/services/test_subscription*.py --cov=app/services/billing_service --cov=app/services/stripe_service --cov=app/services/subscription_service --cov-report=term-missing
   ```
3. ALL tests must pass before completion

## Constraints
- Do NOT stop to ask questions - make reasonable decisions and continue
- Do NOT skip tests or mark them as xfail/skip
- Do NOT leave TODO comments - complete everything
- Mock external services (database, HTTP, Stripe API)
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
## Summary: services-billing
- Tests fixed: X
- Tests written: Y
- Files covered: Z
- Final result: ALL PASSING / X FAILURES
- Coverage: XX%
```

--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------

## 3. auth (DONE)

**Priority**: HIGH | **Files**: 5 | **Current Coverage**: ~38%

---

# Unit Test Implementation Task: auth

## Objective
Fix any failing existing unit tests, identify missing test coverage, and write comprehensive unit tests for the auth module to achieve 80%+ coverage.

## Target Module
- **Source Path**: `backend/app/auth`
- **Test Path**: `backend/tests/unit/auth`
- **Target Files**:
  - `backend.py`
  - `dependencies.py`
  - `jwt_manager.py`
  - `metrics.py`
  - `user_manager.py`
- **Existing Tests** (may need fixes/expansion):
  - `test_jwt_tokens.py`
  - `test_password_validation.py`
  - `test_permissions.py`

## Instructions

### Phase 1: Assessment (Do First)
1. Read all source files in the target module:
   - `backend/app/auth/backend.py`
   - `backend/app/auth/dependencies.py`
   - `backend/app/auth/jwt_manager.py`
   - `backend/app/auth/metrics.py`
   - `backend/app/auth/user_manager.py`
   - `backend/app/auth/password.py`
   - `backend/app/auth/password_validator.py`
   - `backend/app/auth/permissions.py`
2. Read all existing test files:
   - `backend/tests/unit/auth/test_jwt_tokens.py`
   - `backend/tests/unit/auth/test_password_validation.py`
   - `backend/tests/unit/auth/test_permissions.py`
3. Run existing tests to identify failures:
   ```bash
   cd backend && python -m pytest tests/unit/auth/ -v --tb=short 2>&1 | head -100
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

2. **Create test file** following the pattern `tests/unit/auth/test_{filename}.py`

3. **Write tests following this pattern**:
   ```python
   """Unit tests for {module_name}."""
   import pytest
   from unittest.mock import AsyncMock, MagicMock, patch

   from app.auth.{module} import {ClassOrFunction}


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
   cd backend && python -m pytest tests/unit/auth/ -v --tb=short
   ```
2. Check coverage:
   ```bash
   cd backend && python -m pytest tests/unit/auth/ --cov=app/auth --cov-report=term-missing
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
## Summary: auth
- Tests fixed: X
- Tests written: Y
- Files covered: Z
- Final result: ALL PASSING / X FAILURES
- Coverage: XX%
```

--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------

## 4. core (DONE)

**Priority**: HIGH | **Files**: 9 | **Current Coverage**: ~18%

---

# Unit Test Implementation Task: core

## Objective
Fix any failing existing unit tests, identify missing test coverage, and write comprehensive unit tests for the core module to achieve 80%+ coverage.

## Target Module
- **Source Path**: `backend/app/core`
- **Test Path**: `backend/tests/unit/core`
- **Target Files**:
  - `celery_app.py`
  - `database.py`
  - `episode_context.py`
  - `episode_metrics.py`
  - `episode_stage.py`
  - `exceptions.py`
  - `feature_gates.py`
  - `langfuse_client.py`
  - `metrics.py`
- **Existing Tests** (may need fixes/expansion):
  - `test_config.py`
  - `test_logging.py`

## Instructions

### Phase 1: Assessment (Do First)
1. Read all source files in the target module:
   - `backend/app/core/celery_app.py`
   - `backend/app/core/config.py`
   - `backend/app/core/database.py`
   - `backend/app/core/episode_context.py`
   - `backend/app/core/episode_metrics.py`
   - `backend/app/core/episode_stage.py`
   - `backend/app/core/exceptions.py`
   - `backend/app/core/feature_gates.py`
   - `backend/app/core/langfuse_client.py`
   - `backend/app/core/logging.py`
   - `backend/app/core/metrics.py`
2. Read all existing test files:
   - `backend/tests/unit/core/test_config.py`
   - `backend/tests/unit/core/test_logging.py`
3. Run existing tests to identify failures:
   ```bash
   cd backend && python -m pytest tests/unit/core/ -v --tb=short 2>&1 | head -100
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

2. **Create test file** following the pattern `tests/unit/core/test_{filename}.py`

3. **Write tests following this pattern**:
   ```python
   """Unit tests for {module_name}."""
   import pytest
   from unittest.mock import AsyncMock, MagicMock, patch

   from app.core.{module} import {ClassOrFunction}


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
   - Mock external dependencies (database, HTTP, file I/O, Celery, Langfuse)
   - Use `pytest.raises` for expected exceptions
   - Use `@pytest.mark.asyncio` for async functions
   - Aim for 80%+ line coverage per file

### Phase 4: Verification
1. Run all tests for this module:
   ```bash
   cd backend && python -m pytest tests/unit/core/ -v --tb=short
   ```
2. Check coverage:
   ```bash
   cd backend && python -m pytest tests/unit/core/ --cov=app/core --cov-report=term-missing
   ```
3. ALL tests must pass before completion

## Constraints
- Do NOT stop to ask questions - make reasonable decisions and continue
- Do NOT skip tests or mark them as xfail/skip
- Do NOT leave TODO comments - complete everything
- Mock external services (database, HTTP, Celery, Langfuse)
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
## Summary: core
- Tests fixed: X
- Tests written: Y
- Files covered: Z
- Final result: ALL PASSING / X FAILURES
- Coverage: XX%
```

--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------

## 5. services-audio (DONE)

**Priority**: HIGH | **Files**: 6 | **Current Coverage**: Partial

---

# Unit Test Implementation Task: services-audio

## Objective
Fix any failing existing unit tests, identify missing test coverage, and write comprehensive unit tests for the audio services module to achieve 80%+ coverage.

## Target Module
- **Source Path**: `backend/app/services`
- **Test Path**: `backend/tests/unit/services`
- **Target Files**:
  - `audio_concatenation_service.py`
  - `audio_file_service.py`
  - `audio_generation_service.py`
  - `audio_processing_service.py`
  - `audio_storage_service.py`
  - `vibevoice_client.py`
- **Existing Tests** (may need fixes/expansion):
  - `test_audio_streaming_service.py`

## Instructions

### Phase 1: Assessment (Do First)
1. Read all source files in the target module:
   - `backend/app/services/audio_concatenation_service.py`
   - `backend/app/services/audio_file_service.py`
   - `backend/app/services/audio_generation_service.py`
   - `backend/app/services/audio_processing_service.py`
   - `backend/app/services/audio_storage_service.py`
   - `backend/app/services/audio_streaming_service.py`
   - `backend/app/services/vibevoice_client.py`
2. Read all existing test files:
   - `backend/tests/unit/services/test_audio_streaming_service.py`
3. Run existing tests to identify failures:
   ```bash
   cd backend && python -m pytest tests/unit/services/test_audio*.py -v --tb=short 2>&1 | head -100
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
   - Note any external dependencies that need mocking (file I/O, HTTP, TTS API)

2. **Create test file** following the pattern `tests/unit/services/test_{filename}.py`

3. **Write tests following this pattern**:
   ```python
   """Unit tests for {module_name}."""
   import pytest
   from unittest.mock import AsyncMock, MagicMock, patch

   from app.services.{module} import {ClassOrFunction}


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
   - Mock file I/O operations completely
   - Mock HTTP/TTS API calls
   - Mock external dependencies (database, HTTP, file I/O)
   - Use `pytest.raises` for expected exceptions
   - Use `@pytest.mark.asyncio` for async functions
   - Aim for 80%+ line coverage per file

### Phase 4: Verification
1. Run all tests for this module:
   ```bash
   cd backend && python -m pytest tests/unit/services/test_audio*.py tests/unit/services/test_vibevoice*.py -v --tb=short
   ```
2. Check coverage:
   ```bash
   cd backend && python -m pytest tests/unit/services/test_audio*.py tests/unit/services/test_vibevoice*.py --cov=app/services/audio_concatenation_service --cov=app/services/audio_file_service --cov=app/services/audio_generation_service --cov=app/services/audio_processing_service --cov=app/services/audio_storage_service --cov=app/services/audio_streaming_service --cov=app/services/vibevoice_client --cov-report=term-missing
   ```
3. ALL tests must pass before completion

## Constraints
- Do NOT stop to ask questions - make reasonable decisions and continue
- Do NOT skip tests or mark them as xfail/skip
- Do NOT leave TODO comments - complete everything
- Mock external services (database, HTTP, file system, TTS API)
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
## Summary: services-audio
- Tests fixed: X
- Tests written: Y
- Files covered: Z
- Final result: ALL PASSING / X FAILURES
- Coverage: XX%
```

--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------

## 6. services-episode (DONE)

**Priority**: HIGH | **Files**: 4 | **Current Coverage**: 0%

---

# Unit Test Implementation Task: services-episode

## Objective
Fix any failing existing unit tests, identify missing test coverage, and write comprehensive unit tests for the episode scheduling services module to achieve 80%+ coverage.

## Target Module
- **Source Path**: `backend/app/services`
- **Test Path**: `backend/tests/unit/services`
- **Target Files**:
  - `episode_scheduling_service.py`
  - `schedule_execution_service.py`
  - `expiration_service.py`
  - `episode_publishing_rate_limiter.py`

## Instructions

### Phase 1: Assessment (Do First)
1. Read all source files in the target module:
   - `backend/app/services/episode_scheduling_service.py`
   - `backend/app/services/schedule_execution_service.py`
   - `backend/app/services/expiration_service.py`
   - `backend/app/services/episode_publishing_rate_limiter.py`
2. Read related existing test files for context:
   - `backend/tests/unit/services/test_schedule_run_history_service.py`
3. Run existing tests to identify failures:
   ```bash
   cd backend && python -m pytest tests/unit/services/test_*schedul*.py tests/unit/services/test_*expir*.py -v --tb=short 2>&1 | head -100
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

2. **Create test file** following the pattern `tests/unit/services/test_{filename}.py`

3. **Write tests following this pattern**:
   ```python
   """Unit tests for {module_name}."""
   import pytest
   from unittest.mock import AsyncMock, MagicMock, patch
   from datetime import datetime, timezone

   from app.services.{module} import {ClassOrFunction}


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
   - Test date/time edge cases carefully
   - Aim for 80%+ line coverage per file

### Phase 4: Verification
1. Run all tests for this module:
   ```bash
   cd backend && python -m pytest tests/unit/services/test_episode_scheduling*.py tests/unit/services/test_schedule_execution*.py tests/unit/services/test_expiration*.py tests/unit/services/test_episode_publishing*.py -v --tb=short
   ```
2. Check coverage:
   ```bash
   cd backend && python -m pytest tests/unit/services/test_episode_scheduling*.py tests/unit/services/test_schedule_execution*.py tests/unit/services/test_expiration*.py tests/unit/services/test_episode_publishing*.py --cov=app/services/episode_scheduling_service --cov=app/services/schedule_execution_service --cov=app/services/expiration_service --cov=app/services/episode_publishing_rate_limiter --cov-report=term-missing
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
## Summary: services-episode
- Tests fixed: X
- Tests written: Y
- Files covered: Z
- Final result: ALL PASSING / X FAILURES
- Coverage: XX%
```

--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------

## 7. services-user (DONE)

**Priority**: HIGH | **Files**: 5 | **Current Coverage**: Partial

---

# Unit Test Implementation Task: services-user

## Objective
Fix any failing existing unit tests, identify missing test coverage, and write comprehensive unit tests for the user-related services module to achieve 80%+ coverage.

## Target Module
- **Source Path**: `backend/app/services`
- **Test Path**: `backend/tests/unit/services`
- **Target Files**:
  - `email_change_service.py`
  - `email_verification_rate_limiter.py`
  - `brevo_email_service.py`
  - `notification_service.py`
  - `rbac_service.py`
- **Existing Tests** (may need fixes/expansion):
  - `test_user_notification_service.py`

## Instructions

### Phase 1: Assessment (Do First)
1. Read all source files in the target module:
   - `backend/app/services/email_change_service.py`
   - `backend/app/services/email_verification_rate_limiter.py`
   - `backend/app/services/brevo_email_service.py`
   - `backend/app/services/notification_service.py`
   - `backend/app/services/rbac_service.py`
2. Read all existing test files:
   - `backend/tests/unit/services/test_user_notification_service.py`
3. Run existing tests to identify failures:
   ```bash
   cd backend && python -m pytest tests/unit/services/test_*email*.py tests/unit/services/test_*notification*.py tests/unit/services/test_*rbac*.py -v --tb=short 2>&1 | head -100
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
   - Note any external dependencies that need mocking (email API, database)

2. **Create test file** following the pattern `tests/unit/services/test_{filename}.py`

3. **Write tests following this pattern**:
   ```python
   """Unit tests for {module_name}."""
   import pytest
   from unittest.mock import AsyncMock, MagicMock, patch

   from app.services.{module} import {ClassOrFunction}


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
   - Mock Brevo/email API calls completely
   - Mock external dependencies (database, HTTP, file I/O)
   - Use `pytest.raises` for expected exceptions
   - Use `@pytest.mark.asyncio` for async functions
   - Aim for 80%+ line coverage per file

### Phase 4: Verification
1. Run all tests for this module:
   ```bash
   cd backend && python -m pytest tests/unit/services/test_email*.py tests/unit/services/test_brevo*.py tests/unit/services/test_notification*.py tests/unit/services/test_rbac*.py -v --tb=short
   ```
2. Check coverage:
   ```bash
   cd backend && python -m pytest tests/unit/services/test_email*.py tests/unit/services/test_brevo*.py tests/unit/services/test_notification*.py tests/unit/services/test_rbac*.py --cov=app/services/email_change_service --cov=app/services/email_verification_rate_limiter --cov=app/services/brevo_email_service --cov=app/services/notification_service --cov=app/services/rbac_service --cov-report=term-missing
   ```
3. ALL tests must pass before completion

## Constraints
- Do NOT stop to ask questions - make reasonable decisions and continue
- Do NOT skip tests or mark them as xfail/skip
- Do NOT leave TODO comments - complete everything
- Mock external services (database, HTTP, email API)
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
## Summary: services-user
- Tests fixed: X
- Tests written: Y
- Files covered: Z
- Final result: ALL PASSING / X FAILURES
- Coverage: XX%
```

--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------

## 8. services-content (DONE)

**Priority**: HIGH | **Files**: 5 | **Current Coverage**: Partial

---

# Unit Test Implementation Task: services-content

## Objective
Fix any failing existing unit tests, identify missing test coverage, and write comprehensive unit tests for the content-related services module to achieve 80%+ coverage.

## Target Module
- **Source Path**: `backend/app/services`
- **Test Path**: `backend/tests/unit/services`
- **Target Files**:
  - `article_classification_service.py`
  - `article_selection_service.py`
  - `caster_matching_service.py`
  - `caster_reference_service.py`
  - `caster_service.py`
  - `prompt_template_service.py`

## Instructions

### Phase 1: Assessment (Do First)
1. Read all source files in the target module:
   - `backend/app/services/article_classification_service.py`
   - `backend/app/services/article_selection_service.py`
   - `backend/app/services/caster_matching_service.py`
   - `backend/app/services/caster_reference_service.py`
   - `backend/app/services/caster_service.py`
   - `backend/app/services/prompt_template_service.py`
2. Read related existing test files for context:
   - `backend/tests/unit/services/test_classification_job_service.py`
3. Run existing tests to identify failures:
   ```bash
   cd backend && python -m pytest tests/unit/services/test_article*.py tests/unit/services/test_caster*.py tests/unit/services/test_prompt*.py -v --tb=short 2>&1 | head -100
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
   - Note any external dependencies that need mocking (LLM API, database)

2. **Create test file** following the pattern `tests/unit/services/test_{filename}.py`

3. **Write tests following this pattern**:
   ```python
   """Unit tests for {module_name}."""
   import pytest
   from unittest.mock import AsyncMock, MagicMock, patch

   from app.services.{module} import {ClassOrFunction}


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
   - Mock LLM API calls completely
   - Mock external dependencies (database, HTTP, file I/O)
   - Use `pytest.raises` for expected exceptions
   - Use `@pytest.mark.asyncio` for async functions
   - Aim for 80%+ line coverage per file

### Phase 4: Verification
1. Run all tests for this module:
   ```bash
   cd backend && python -m pytest tests/unit/services/test_article*.py tests/unit/services/test_caster*.py tests/unit/services/test_prompt*.py -v --tb=short
   ```
2. Check coverage:
   ```bash
   cd backend && python -m pytest tests/unit/services/test_article*.py tests/unit/services/test_caster*.py tests/unit/services/test_prompt*.py --cov=app/services/article_classification_service --cov=app/services/article_selection_service --cov=app/services/caster_matching_service --cov=app/services/caster_reference_service --cov=app/services/caster_service --cov=app/services/prompt_template_service --cov-report=term-missing
   ```
3. ALL tests must pass before completion

## Constraints
- Do NOT stop to ask questions - make reasonable decisions and continue
- Do NOT skip tests or mark them as xfail/skip
- Do NOT leave TODO comments - complete everything
- Mock external services (database, HTTP, LLM API)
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
## Summary: services-content
- Tests fixed: X
- Tests written: Y
- Files covered: Z
- Final result: ALL PASSING / X FAILURES
- Coverage: XX%
```

--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------


## 9. services-infra (DONE)

**Priority**: HIGH | **Files**: 6 | **Current Coverage**: 0%

---

# Unit Test Implementation Task: services-infra

## Objective
Fix any failing existing unit tests, identify missing test coverage, and write comprehensive unit tests for the infrastructure services module to achieve 80%+ coverage.

## Target Module
- **Source Path**: `backend/app/services`
- **Test Path**: `backend/tests/unit/services`
- **Target Files**:
  - `audit_service.py`
  - `config_service.py`
  - `storage_factory.py`
  - `task_executor.py`
  - `task_queue_service.py`
  - `webhook_service.py`

## Instructions

### Phase 1: Assessment (Do First)
1. Read all source files in the target module:
   - `backend/app/services/audit_service.py`
   - `backend/app/services/config_service.py`
   - `backend/app/services/storage_factory.py`
   - `backend/app/services/task_executor.py`
   - `backend/app/services/task_queue_service.py`
   - `backend/app/services/webhook_service.py`
2. Read related existing test files for context:
   - `backend/tests/unit/services/test_task_scheduler_unit.py`
3. Run existing tests to identify failures:
   ```bash
   cd backend && python -m pytest tests/unit/services/test_audit*.py tests/unit/services/test_config*.py tests/unit/services/test_storage*.py tests/unit/services/test_task*.py tests/unit/services/test_webhook*.py -v --tb=short 2>&1 | head -100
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

2. **Create test file** following the pattern `tests/unit/services/test_{filename}.py`

3. **Write tests following this pattern**:
   ```python
   """Unit tests for {module_name}."""
   import pytest
   from unittest.mock import AsyncMock, MagicMock, patch

   from app.services.{module} import {ClassOrFunction}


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
   - Mock external dependencies (database, HTTP, file I/O, S3)
   - Use `pytest.raises` for expected exceptions
   - Use `@pytest.mark.asyncio` for async functions
   - Aim for 80%+ line coverage per file

### Phase 4: Verification
1. Run all tests for this module:
   ```bash
   cd backend && python -m pytest tests/unit/services/test_audit*.py tests/unit/services/test_config*.py tests/unit/services/test_storage*.py tests/unit/services/test_task_executor*.py tests/unit/services/test_task_queue*.py tests/unit/services/test_webhook*.py -v --tb=short
   ```
2. Check coverage:
   ```bash
   cd backend && python -m pytest tests/unit/services/test_audit*.py tests/unit/services/test_config*.py tests/unit/services/test_storage*.py tests/unit/services/test_task_executor*.py tests/unit/services/test_task_queue*.py tests/unit/services/test_webhook*.py --cov=app/services/audit_service --cov=app/services/config_service --cov=app/services/storage_factory --cov=app/services/task_executor --cov=app/services/task_queue_service --cov=app/services/webhook_service --cov-report=term-missing
   ```
3. ALL tests must pass before completion

## Constraints
- Do NOT stop to ask questions - make reasonable decisions and continue
- Do NOT skip tests or mark them as xfail/skip
- Do NOT leave TODO comments - complete everything
- Mock external services (database, HTTP, file system, S3)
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
## Summary: services-infra
- Tests fixed: X
- Tests written: Y
- Files covered: Z
- Final result: ALL PASSING / X FAILURES
- Coverage: XX%
```

--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------

## 10. tasks (DONE)

**Priority**: MEDIUM | **Files**: 4 | **Current Coverage**: ~43%

---

# Unit Test Implementation Task: tasks

## Objective
Fix any failing existing unit tests, identify missing test coverage, and write comprehensive unit tests for the tasks module to achieve 80%+ coverage.

## Target Module
- **Source Path**: `backend/app/tasks`
- **Test Path**: `backend/tests/unit/tasks`
- **Target Files**:
  - `classification_tasks.py`
  - `cleanup_tasks.py`
  - `episode_tasks.py`
  - `rss_tasks.py`
- **Existing Tests** (may need fixes/expansion):
  - `test_audio_tasks_consumption.py`
  - `test_registry.py`
  - `test_scheduled_episode_creation.py`

## Instructions

### Phase 1: Assessment (Do First)
1. Read all source files in the target module:
   - `backend/app/tasks/audio_tasks.py`
   - `backend/app/tasks/classification_tasks.py`
   - `backend/app/tasks/cleanup_tasks.py`
   - `backend/app/tasks/episode_tasks.py`
   - `backend/app/tasks/example_tasks.py`
   - `backend/app/tasks/registry.py`
   - `backend/app/tasks/rss_tasks.py`
2. Read all existing test files:
   - `backend/tests/unit/tasks/test_audio_tasks_consumption.py`
   - `backend/tests/unit/tasks/test_registry.py`
   - `backend/tests/unit/tasks/test_scheduled_episode_creation.py`
3. Run existing tests to identify failures:
   ```bash
   cd backend && python -m pytest tests/unit/tasks/ -v --tb=short 2>&1 | head -100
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

2. **Create test file** following the pattern `tests/unit/tasks/test_{filename}.py`

3. **Write tests following this pattern**:
   ```python
   """Unit tests for {module_name}."""
   import pytest
   from unittest.mock import AsyncMock, MagicMock, patch

   from app.tasks.{module} import {ClassOrFunction}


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
   - Mock external dependencies (database, HTTP, file I/O, Celery)
   - Use `pytest.raises` for expected exceptions
   - Use `@pytest.mark.asyncio` for async functions
   - Aim for 80%+ line coverage per file

### Phase 4: Verification
1. Run all tests for this module:
   ```bash
   cd backend && python -m pytest tests/unit/tasks/ -v --tb=short
   ```
2. Check coverage:
   ```bash
   cd backend && python -m pytest tests/unit/tasks/ --cov=app/tasks --cov-report=term-missing
   ```
3. ALL tests must pass before completion

## Constraints
- Do NOT stop to ask questions - make reasonable decisions and continue
- Do NOT skip tests or mark them as xfail/skip
- Do NOT leave TODO comments - complete everything
- Mock external services (database, HTTP, file system, Celery)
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
## Summary: tasks
- Tests fixed: X
- Tests written: Y
- Files covered: Z
- Final result: ALL PASSING / X FAILURES
- Coverage: XX%
```

--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------

## 11. schemas-batch1 (DONE)

**Priority**: MEDIUM | **Files**: 7 | **Current Coverage**: ~16%

---

# Unit Test Implementation Task: schemas-batch1

## Objective
Fix any failing existing unit tests, identify missing test coverage, and write comprehensive unit tests for the schemas module (batch 1) to achieve 80%+ coverage.

## Target Module
- **Source Path**: `backend/app/schemas`
- **Test Path**: `backend/tests/unit/schemas`
- **Target Files**:
  - `billing.py`
  - `caster.py`
  - `caster_reference.py`
  - `content_area.py`
  - `episode.py`
  - `episodes_generated.py`
  - `notification.py`

## Instructions

### Phase 1: Assessment (Do First)
1. Read all source files in the target module:
   - `backend/app/schemas/billing.py`
   - `backend/app/schemas/caster.py`
   - `backend/app/schemas/caster_reference.py`
   - `backend/app/schemas/content_area.py`
   - `backend/app/schemas/episode.py`
   - `backend/app/schemas/episodes_generated.py`
   - `backend/app/schemas/notification.py`
2. Read existing test files for patterns:
   - `backend/tests/unit/schemas/test_llm_config_schema.py`
   - `backend/tests/unit/schemas/test_podcast_wizard_schemas.py`
   - `backend/tests/unit/schemas/test_pricing_schema.py`
   - `backend/tests/unit/schemas/test_rss_source_schema.py`
3. Run existing tests to identify failures:
   ```bash
   cd backend && python -m pytest tests/unit/schemas/ -v --tb=short 2>&1 | head -100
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
   - Identify all Pydantic models
   - Identify validators and computed fields
   - Identify edge cases for field validation

2. **Create test file** following the pattern `tests/unit/schemas/test_{filename}.py`

3. **Write tests following this pattern**:
   ```python
   """Unit tests for {schema_name} schemas."""
   import pytest
   from pydantic import ValidationError

   from app.schemas.{module} import {SchemaClass}


   class TestSchemaName:
       """Tests for SchemaName."""

       def test_valid_creation(self):
           """Test schema with valid data."""
           data = {"field": "value"}
           schema = SchemaClass(**data)
           assert schema.field == "value"

       def test_invalid_field_validation(self):
           """Test schema rejects invalid data."""
           with pytest.raises(ValidationError):
               SchemaClass(field="invalid")

       def test_optional_fields(self):
           """Test optional fields have correct defaults."""
           schema = SchemaClass(required_field="value")
           assert schema.optional_field is None
   ```

4. **Testing requirements**:
   - Test valid schema creation with all required fields
   - Test validation errors for invalid inputs
   - Test optional fields and defaults
   - Test validators and computed fields
   - Test serialization (model_dump, model_dump_json)
   - Aim for 80%+ line coverage per file

### Phase 4: Verification
1. Run all tests for this module:
   ```bash
   cd backend && python -m pytest tests/unit/schemas/ -v --tb=short
   ```
2. Check coverage:
   ```bash
   cd backend && python -m pytest tests/unit/schemas/ --cov=app/schemas/billing --cov=app/schemas/caster --cov=app/schemas/caster_reference --cov=app/schemas/content_area --cov=app/schemas/episode --cov=app/schemas/episodes_generated --cov=app/schemas/notification --cov-report=term-missing
   ```
3. ALL tests must pass before completion

## Constraints
- Do NOT stop to ask questions - make reasonable decisions and continue
- Do NOT skip tests or mark them as xfail/skip
- Do NOT leave TODO comments - complete everything
- Follow existing test patterns in the codebase
- Keep tests focused and independent

## Output
When complete, provide a brief summary:
```
## Summary: schemas-batch1
- Tests fixed: X
- Tests written: Y
- Files covered: Z
- Final result: ALL PASSING / X FAILURES
- Coverage: XX%
```

--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------

## 12. schemas-batch2 (DONE)

**Priority**: MEDIUM | **Files**: 7 | **Current Coverage**: ~16%

---

# Unit Test Implementation Task: schemas-batch2

## Objective
Fix any failing existing unit tests, identify missing test coverage, and write comprehensive unit tests for the schemas module (batch 2) to achieve 80%+ coverage.

## Target Module
- **Source Path**: `backend/app/schemas`
- **Test Path**: `backend/tests/unit/schemas`
- **Target Files**:
  - `podcast.py`
  - `podcast_f004.py`
  - `public_podcast.py`
  - `quota.py`
  - `scheduled_task.py`
  - `tier.py`
  - `topic.py`

## Instructions

### Phase 1: Assessment (Do First)
1. Read all source files in the target module:
   - `backend/app/schemas/podcast.py`
   - `backend/app/schemas/podcast_f004.py`
   - `backend/app/schemas/public_podcast.py`
   - `backend/app/schemas/quota.py`
   - `backend/app/schemas/scheduled_task.py`
   - `backend/app/schemas/tier.py`
   - `backend/app/schemas/topic.py`
2. Read existing test files for patterns:
   - `backend/tests/unit/schemas/test_llm_config_schema.py`
   - `backend/tests/unit/schemas/test_podcast_wizard_schemas.py`
3. Run existing tests to identify failures:
   ```bash
   cd backend && python -m pytest tests/unit/schemas/ -v --tb=short 2>&1 | head -100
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
   - Identify all Pydantic models
   - Identify validators and computed fields
   - Identify edge cases for field validation

2. **Create test file** following the pattern `tests/unit/schemas/test_{filename}.py`

3. **Write tests following this pattern**:
   ```python
   """Unit tests for {schema_name} schemas."""
   import pytest
   from pydantic import ValidationError

   from app.schemas.{module} import {SchemaClass}


   class TestSchemaName:
       """Tests for SchemaName."""

       def test_valid_creation(self):
           """Test schema with valid data."""
           data = {"field": "value"}
           schema = SchemaClass(**data)
           assert schema.field == "value"

       def test_invalid_field_validation(self):
           """Test schema rejects invalid data."""
           with pytest.raises(ValidationError):
               SchemaClass(field="invalid")

       def test_optional_fields(self):
           """Test optional fields have correct defaults."""
           schema = SchemaClass(required_field="value")
           assert schema.optional_field is None
   ```

4. **Testing requirements**:
   - Test valid schema creation with all required fields
   - Test validation errors for invalid inputs
   - Test optional fields and defaults
   - Test validators and computed fields
   - Test serialization (model_dump, model_dump_json)
   - Aim for 80%+ line coverage per file

### Phase 4: Verification
1. Run all tests for this module:
   ```bash
   cd backend && python -m pytest tests/unit/schemas/ -v --tb=short
   ```
2. Check coverage:
   ```bash
   cd backend && python -m pytest tests/unit/schemas/ --cov=app/schemas/podcast --cov=app/schemas/podcast_f004 --cov=app/schemas/public_podcast --cov=app/schemas/quota --cov=app/schemas/scheduled_task --cov=app/schemas/tier --cov=app/schemas/topic --cov-report=term-missing
   ```
3. ALL tests must pass before completion

## Constraints
- Do NOT stop to ask questions - make reasonable decisions and continue
- Do NOT skip tests or mark them as xfail/skip
- Do NOT leave TODO comments - complete everything
- Follow existing test patterns in the codebase
- Keep tests focused and independent

## Output
When complete, provide a brief summary:
```
## Summary: schemas-batch2
- Tests fixed: X
- Tests written: Y
- Files covered: Z
- Final result: ALL PASSING / X FAILURES
- Coverage: XX%
```

--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------

## 13. schemas-batch3 (DONE)

**Priority**: MEDIUM | **Files**: 7 | **Current Coverage**: ~16%

---

# Unit Test Implementation Task: schemas-batch3

## Objective
Fix any failing existing unit tests, identify missing test coverage, and write comprehensive unit tests for the schemas module (batch 3) to achieve 80%+ coverage.

## Target Module
- **Source Path**: `backend/app/schemas`
- **Test Path**: `backend/tests/unit/schemas`
- **Target Files**:
  - `user.py`
  - `user_podcast.py`
  - `user_preference.py`
  - `user_profile.py`
  - `admin_user.py`
  - `f058.py`
  - `admin/` (all files in admin subdirectory)

## Instructions

### Phase 1: Assessment (Do First)
1. Read all source files in the target module:
   - `backend/app/schemas/user.py`
   - `backend/app/schemas/user_podcast.py`
   - `backend/app/schemas/user_preference.py`
   - `backend/app/schemas/user_profile.py`
   - `backend/app/schemas/admin_user.py`
   - `backend/app/schemas/f058.py`
   - `backend/app/schemas/admin/` (all files)
2. Read existing test files for patterns:
   - `backend/tests/unit/schemas/test_llm_config_schema.py`
3. Run existing tests to identify failures:
   ```bash
   cd backend && python -m pytest tests/unit/schemas/ -v --tb=short 2>&1 | head -100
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
   - Identify all Pydantic models
   - Identify validators and computed fields
   - Identify edge cases for field validation

2. **Create test file** following the pattern `tests/unit/schemas/test_{filename}.py`

3. **Write tests following this pattern**:
   ```python
   """Unit tests for {schema_name} schemas."""
   import pytest
   from pydantic import ValidationError

   from app.schemas.{module} import {SchemaClass}


   class TestSchemaName:
       """Tests for SchemaName."""

       def test_valid_creation(self):
           """Test schema with valid data."""
           data = {"field": "value"}
           schema = SchemaClass(**data)
           assert schema.field == "value"

       def test_invalid_field_validation(self):
           """Test schema rejects invalid data."""
           with pytest.raises(ValidationError):
               SchemaClass(field="invalid")

       def test_optional_fields(self):
           """Test optional fields have correct defaults."""
           schema = SchemaClass(required_field="value")
           assert schema.optional_field is None
   ```

4. **Testing requirements**:
   - Test valid schema creation with all required fields
   - Test validation errors for invalid inputs
   - Test optional fields and defaults
   - Test validators and computed fields
   - Test serialization (model_dump, model_dump_json)
   - Aim for 80%+ line coverage per file

### Phase 4: Verification
1. Run all tests for this module:
   ```bash
   cd backend && python -m pytest tests/unit/schemas/ -v --tb=short
   ```
2. Check coverage:
   ```bash
   cd backend && python -m pytest tests/unit/schemas/ --cov=app/schemas/user --cov=app/schemas/user_podcast --cov=app/schemas/user_preference --cov=app/schemas/user_profile --cov=app/schemas/admin_user --cov=app/schemas/f058 --cov-report=term-missing
   ```
3. ALL tests must pass before completion

## Constraints
- Do NOT stop to ask questions - make reasonable decisions and continue
- Do NOT skip tests or mark them as xfail/skip
- Do NOT leave TODO comments - complete everything
- Follow existing test patterns in the codebase
- Keep tests focused and independent

## Output
When complete, provide a brief summary:
```
## Summary: schemas-batch3
- Tests fixed: X
- Tests written: Y
- Files covered: Z
- Final result: ALL PASSING / X FAILURES
- Coverage: XX%
```

--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------

## 14. middleware (DONE)

**Priority**: MEDIUM | **Files**: 2 | **Current Coverage**: 0%

---

# Unit Test Implementation Task: middleware

## Objective
Fix any failing existing unit tests, identify missing test coverage, and write comprehensive unit tests for the middleware module to achieve 80%+ coverage.

## Target Module
- **Source Path**: `backend/app/middleware`
- **Test Path**: `backend/tests/unit/middleware`
- **Target Files**:
  - `cors_middleware.py`
  - `request_tracing.py`

## Instructions

### Phase 1: Assessment (Do First)
1. Read all source files in the target module:
   - `backend/app/middleware/cors_middleware.py`
   - `backend/app/middleware/request_tracing.py`
2. Check if test directory exists, create if needed:
   ```bash
   mkdir -p backend/tests/unit/middleware
   touch backend/tests/unit/middleware/__init__.py
   ```
3. Run existing tests to identify failures:
   ```bash
   cd backend && python -m pytest tests/unit/middleware/ -v --tb=short 2>&1 | head -100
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

2. **Create test file** following the pattern `tests/unit/middleware/test_{filename}.py`

3. **Write tests following this pattern**:
   ```python
   """Unit tests for {module_name}."""
   import pytest
   from unittest.mock import AsyncMock, MagicMock, patch
   from starlette.testclient import TestClient

   from app.middleware.{module} import {ClassOrFunction}


   class TestMiddleware:
       """Tests for Middleware."""

       @pytest.fixture
       def mock_app(self):
           """Create mock ASGI app."""
           async def app(scope, receive, send):
               pass
           return app

       def test_middleware_processes_request(self):
           """Test middleware processes request correctly."""
           pass

       def test_middleware_handles_error(self):
           """Test middleware handles errors gracefully."""
           pass
   ```

4. **Testing requirements**:
   - Test middleware with various request types
   - Test error handling
   - Test header manipulation
   - Mock external dependencies
   - Use `@pytest.mark.asyncio` for async functions
   - Aim for 80%+ line coverage per file

### Phase 4: Verification
1. Run all tests for this module:
   ```bash
   cd backend && python -m pytest tests/unit/middleware/ -v --tb=short
   ```
2. Check coverage:
   ```bash
   cd backend && python -m pytest tests/unit/middleware/ --cov=app/middleware --cov-report=term-missing
   ```
3. ALL tests must pass before completion

## Constraints
- Do NOT stop to ask questions - make reasonable decisions and continue
- Do NOT skip tests or mark them as xfail/skip
- Do NOT leave TODO comments - complete everything
- Mock external services (database, HTTP, file system)
- Follow existing test patterns in the codebase
- Keep tests focused and independent

## Output
When complete, provide a brief summary:
```
## Summary: middleware
- Tests fixed: X
- Tests written: Y
- Files covered: Z
- Final result: ALL PASSING / X FAILURES
- Coverage: XX%
```

--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------

## 15. services-tts-providers (WIP)

**Priority**: LOW | **Files**: 1 | **Current Coverage**: ~67%

---

# Unit Test Implementation Task: services-tts-providers

## Objective
Fix any failing existing unit tests, identify missing test coverage, and write comprehensive unit tests for the TTS providers module to achieve 80%+ coverage.

## Target Module
- **Source Path**: `backend/app/services/tts_providers`
- **Test Path**: `backend/tests/unit/services/tts_providers`
- **Target Files**:
  - `factory.py`
- **Existing Tests** (may need fixes/expansion):
  - `test_base.py`
  - `test_vibevoice_provider.py`

## Instructions

### Phase 1: Assessment (Do First)
1. Read all source files in the target module:
   - `backend/app/services/tts_providers/base.py`
   - `backend/app/services/tts_providers/factory.py`
   - `backend/app/services/tts_providers/vibevoice_provider.py`
2. Read all existing test files:
   - `backend/tests/unit/services/tts_providers/test_base.py`
   - `backend/tests/unit/services/tts_providers/test_vibevoice_provider.py`
3. Run existing tests to identify failures:
   ```bash
   cd backend && python -m pytest tests/unit/services/tts_providers/ -v --tb=short 2>&1 | head -100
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

2. **Create test file** following the pattern `tests/unit/services/tts_providers/test_{filename}.py`

3. **Write tests following this pattern**:
   ```python
   """Unit tests for {module_name}."""
   import pytest
   from unittest.mock import AsyncMock, MagicMock, patch

   from app.services.tts_providers.{module} import {ClassOrFunction}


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
   - Mock external dependencies (HTTP, file I/O)
   - Use `pytest.raises` for expected exceptions
   - Use `@pytest.mark.asyncio` for async functions
   - Aim for 80%+ line coverage per file

### Phase 4: Verification
1. Run all tests for this module:
   ```bash
   cd backend && python -m pytest tests/unit/services/tts_providers/ -v --tb=short
   ```
2. Check coverage:
   ```bash
   cd backend && python -m pytest tests/unit/services/tts_providers/ --cov=app/services/tts_providers --cov-report=term-missing
   ```
3. ALL tests must pass before completion

## Constraints
- Do NOT stop to ask questions - make reasonable decisions and continue
- Do NOT skip tests or mark them as xfail/skip
- Do NOT leave TODO comments - complete everything
- Mock external services (HTTP, file system)
- Follow existing test patterns in the codebase
- Keep tests focused and independent

## Output
When complete, provide a brief summary:
```
## Summary: services-tts-providers
- Tests fixed: X
- Tests written: Y
- Files covered: Z
- Final result: ALL PASSING / X FAILURES
- Coverage: XX%
```

--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------

## 16. utils (WIP)

**Priority**: LOW | **Files**: 1 | **Current Coverage**: 0%

---

# Unit Test Implementation Task: utils

## Objective
Fix any failing existing unit tests, identify missing test coverage, and write comprehensive unit tests for the utils module to achieve 80%+ coverage.

## Target Module
- **Source Path**: `backend/app/utils`
- **Test Path**: `backend/tests/unit/utils`
- **Target Files**:
  - `audio_paths.py`

## Instructions

### Phase 1: Assessment (Do First)
1. Read all source files in the target module:
   - `backend/app/utils/audio_paths.py`
2. Check if test directory exists, create if needed:
   ```bash
   mkdir -p backend/tests/unit/utils
   touch backend/tests/unit/utils/__init__.py
   ```
3. Run existing tests to identify failures:
   ```bash
   cd backend && python -m pytest tests/unit/utils/ -v --tb=short 2>&1 | head -100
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

2. **Create test file** following the pattern `tests/unit/utils/test_{filename}.py`

3. **Write tests following this pattern**:
   ```python
   """Unit tests for {module_name}."""
   import pytest
   from unittest.mock import MagicMock, patch

   from app.utils.{module} import {ClassOrFunction}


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
   - Mock file system operations
   - Use `pytest.raises` for expected exceptions
   - Aim for 80%+ line coverage per file

### Phase 4: Verification
1. Run all tests for this module:
   ```bash
   cd backend && python -m pytest tests/unit/utils/ -v --tb=short
   ```
2. Check coverage:
   ```bash
   cd backend && python -m pytest tests/unit/utils/ --cov=app/utils --cov-report=term-missing
   ```
3. ALL tests must pass before completion

## Constraints
- Do NOT stop to ask questions - make reasonable decisions and continue
- Do NOT skip tests or mark them as xfail/skip
- Do NOT leave TODO comments - complete everything
- Mock file system operations
- Follow existing test patterns in the codebase
- Keep tests focused and independent

## Output
When complete, provide a brief summary:
```
## Summary: utils
- Tests fixed: X
- Tests written: Y
- Files covered: Z
- Final result: ALL PASSING / X FAILURES
- Coverage: XX%
```

--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------

## Quick Reference

| # | Module | Copy From Line |
|---|--------|----------------|
| 1 | workers | Line 58 |
| 2 | services-billing | Line 175 |
| 3 | auth | Line 292 |
| 4 | core | Line 420 |
| 5 | services-audio | Line 555 |
| 6 | services-episode | Line 690 |
| 7 | services-user | Line 820 |
| 8 | services-content | Line 950 |
| 9 | services-infra | Line 1080 |
| 10 | tasks | Line 1210 |
| 11 | schemas-batch1 | Line 1340 |
| 12 | schemas-batch2 | Line 1450 |
| 13 | schemas-batch3 | Line 1560 |
| 14 | middleware | Line 1670 |
| 15 | services-tts-providers | Line 1790 |
| 16 | utils | Line 1900 |
