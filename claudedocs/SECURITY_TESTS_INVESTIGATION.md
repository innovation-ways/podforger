# Security Integration Tests Investigation

**Date**: 2025-12-25
**Status**: Tests disabled due to app initialization hang
**Priority**: HIGH - Security tests are critical for production readiness

## Problem Summary

Integration tests in `tests/integration/security/` cannot run because the FastAPI app initialization hangs indefinitely during test collection.

## Root Cause Analysis

### The Hang Chain

1. **Test imports client fixture** (`tests/conftest.py:344`)
   - Client fixture imports `from app.main import app`

2. **App initialization includes routers** (`app/main.py`)
   - Includes `app.api.v1.audio` router (line 122)

3. **Audio router imports task functions** (`app/api/v1/audio.py:19-23`)
   ```python
   from app.tasks.audio_tasks import (
       execute_episode_audio_generation,
       execute_episode_concatenation,
       execute_segment_audio_generation,
   )
   ```

4. **Tasks package executes circular import** (`app/tasks/__init__.py:7-14`)
   - `__init__.py` imports all task modules at package initialization
   - This triggers `audio_tasks` import even when just importing registry

5. **Celery initialization blocks** (`app/core/celery_app.py:15-19`)
   ```python
   celery_app = Celery(
       "podforger",
       broker=settings.CELERY_BROKER_URL,  # redis://localhost:6379/0
       backend=settings.CELERY_RESULT_BACKEND,  # redis://localhost:6379/1
   )
   ```
   - **Celery tries to connect to Redis during module import**
   - **If Redis is not running, connection attempt hangs indefinitely**
   - No timeout configured for connection attempt

### Key Evidence

- Log shows task registration succeeds: `task_executor_registered func_name=execute_full_episode_audio_pipeline`
- Hang occurs **after** registration completes
- Isolated imports work fine:
  - `from app.core.config import settings` ✅
  - `from app.core.database import Base` ✅
  - `from app.services.audio_generation_service import AudioGenerationService` ✅
- Combined import hangs:
  - `from app.main import app` ❌ (timeout)
  - `from app.api.v1 import audio` ❌ (timeout)
  - `from app.tasks import audio_tasks` ❌ (timeout)
  - `from app.tasks.registry import register_task` ❌ (timeout due to __init__.py)

## Affected Tests

**File**: `tests/integration/security/test_dd17_security.py`

### Test Classes
1. `TestAuthenticationRequirements` - 4 tests
   - Verify 401 responses for unauthenticated requests
   - Endpoints: `/api/v1/users/me/profile`, `/api/v1/users/me/activity`, etc.

2. `TestAuthorizationRules` - 3 tests
   - Verify users can't access other users' resources
   - Test role-based access control (viewer vs owner)

3. `TestPublicEndpointAccess` - 3 tests
   - Verify public endpoints accessible without auth
   - Endpoints: `/api/v1/podcasts/public`, `/api/v1/casters/references`

4. `TestInputValidation` - 3 tests
   - SQL injection prevention
   - Email format validation
   - Pagination parameter validation

5. `TestRateLimiting` - 1 test (skipped - not implemented)

6. `TestCORSPolicy` - 1 test
   - Verify CORS headers on public endpoints

7. `TestTokenExpiration` - 1 test (skipped - infrastructure not ready)

**Total**: 16 tests (14 active, 2 skipped by design)

## Recommended Fixes (Priority Order)

### Option 1: Lazy Celery Initialization (RECOMMENDED)
**Pros**: Clean architecture, no runtime overhead
**Cons**: Requires code refactoring

**Implementation**:
```python
# app/core/celery_app.py
class CeleryAppFactory:
    _instance = None

    @classmethod
    def get_app(cls):
        if cls._instance is None:
            cls._instance = Celery(
                "podforger",
                broker=settings.CELERY_BROKER_URL,
                backend=settings.CELERY_RESULT_BACKEND,
            )
            # ... configuration
        return cls._instance

# Usage in tasks
def execute_task():
    celery_app = CeleryAppFactory.get_app()
    # ... use celery_app
```

### Option 2: Environment-Based Celery Initialization
**Pros**: Simple, minimal code change
**Cons**: Adds environment-specific logic

**Implementation**:
```python
# app/core/celery_app.py
if os.getenv("SKIP_CELERY_INIT", "false").lower() == "true":
    celery_app = None
    logger.warning("Celery initialization skipped (SKIP_CELERY_INIT=true)")
else:
    celery_app = Celery(...)
```

Then in test conftest:
```python
os.environ["SKIP_CELERY_INIT"] = "true"
```

### Option 3: Mock Celery in Tests
**Pros**: No production code changes
**Cons**: May hide real integration issues

**Implementation**:
```python
# tests/conftest.py
@pytest.fixture(autouse=True)
def mock_celery_connection(monkeypatch):
    """Mock Celery to prevent Redis connection during tests."""
    from unittest.mock import MagicMock

    mock_celery = MagicMock()
    monkeypatch.setattr("app.core.celery_app.Celery", lambda *args, **kwargs: mock_celery)
    return mock_celery
```

### Option 4: Start Redis for Tests
**Pros**: Tests real production behavior
**Cons**: Adds test infrastructure dependency

**Implementation**:
```bash
# Add to test setup
docker run -d --name redis-test -p 6379:6379 redis:7-alpine

# Add to conftest.py
import redis
@pytest.fixture(scope="session", autouse=True)
def ensure_redis():
    """Ensure Redis is available for Celery during tests."""
    client = redis.Redis(host='localhost', port=6379)
    try:
        client.ping()
    except redis.ConnectionError:
        pytest.skip("Redis not available - start with: docker run -d -p 6379:6379 redis:7-alpine")
```

## Current Workaround

Tests are disabled via:
1. `collect_ignore` in `tests/integration/security/conftest.py`
2. `pytestmark = pytest.mark.skip(...)` in test file

**Impact**: Security test coverage gap - **16 critical security tests not running**

## Action Items

- [ ] **CRITICAL**: Implement Option 1 (Lazy Celery) or Option 2 (Environment flag)
- [ ] Remove `collect_ignore` from security conftest
- [ ] Remove `pytestmark` skip from test file
- [ ] Run full security test suite: `pytest tests/integration/security/ -v`
- [ ] Verify all 14 active tests pass
- [ ] Add to CI/CD pipeline

## Files Modified

1. `tests/integration/security/conftest.py` - Updated comment with root cause
2. `tests/integration/security/test_dd17_security.py` - Re-added skip marker with explanation

## Related Issues

- Affects **ALL** integration tests that import `app.main`
- May cause issues in production if Redis connection is slow/unavailable
- Blocking time: ~2 minutes before timeout (observed in multiple test runs)

## Investigation Timeline

- Started with: "test_dd17_security.py is in collect_ignore due to missing app.auth.backend module"
- Found: Fixtures actually use `JWTManager` correctly (not deprecated module)
- Discovered: App initialization hangs during `from app.main import app`
- Traced: Celery initialization in `app/core/celery_app.py` connecting to Redis
- Verified: Redis connection is root cause via isolated import testing

## Next Steps

1. Choose and implement one of the recommended fixes (suggest Option 1 or 2)
2. Test with: `pytest tests/integration/security/ -v --no-cov`
3. If successful, remove workarounds
4. Consider adding connection timeout to Celery initialization as defense-in-depth
