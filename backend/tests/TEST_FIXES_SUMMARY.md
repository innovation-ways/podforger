# Integration Test Fixes Summary

**Date:** 2025-11-19
**Status:** Critical fixtures fixed, tests ready for individual execution

## Critical Issues Fixed

### 1. ✅ Event Loop Conflicts (asyncio.run() in fixtures)

**Problem:** Using `asyncio.run()` inside fixtures causes event loop conflicts with pytest-asyncio

**Files Fixed:**
- `backend/tests/conftest.py` line 109: `seed_prompt_templates_for_unit_tests`
- `backend/tests/integration/conftest.py` line 142: `seed_prompt_templates_once`

**Solution:** Changed from sync fixture with `asyncio.run()` to `@pytest_asyncio.fixture`

```python
# BEFORE (BROKEN)
@pytest.fixture(scope="session")
def seed_prompt_templates_once():
    async def _do_seed():
        # ... async code
    asyncio.run(_do_seed())  # ❌ Event loop conflict

# AFTER (FIXED)
@pytest_asyncio.fixture(scope="session")
async def seed_prompt_templates_once():
    # ... async code directly  # ✅ Proper async fixture
```

### 2. ✅ Conflicting Session Fixtures

**Problem:** Both main `conftest.py` and `integration/conftest.py` defined `session` fixtures, causing conflicts

**File Fixed:** `backend/tests/integration/conftest.py` line 230-246

**Solution:** Removed duplicate `session` fixture from integration conftest, now inherits from main conftest

```python
# BEFORE (BROKEN)
@pytest_asyncio.fixture(scope="function")
async def session():
    # ... duplicate session creation

# AFTER (FIXED)
# NOTE: Session fixture is inherited from main conftest.py
# DO NOT redefine it here to avoid conflicts
```

### 3. ✅ Duplicate Fixture Definitions

**Problem:** Fixtures `existing_user`, `any_podcast`, `new_podcast`, `editor_user`, `editor_podcast`, `view_only_podcast` were defined TWICE in main conftest

**File Fixed:** `backend/tests/conftest.py` lines 999-1127 (removed)

**Solution:** Removed duplicate definitions (lines 999-1127), kept originals (lines 857-993)

### 4. ✅ User Model Attribute Errors (user.user_id → user.id)

**Problem:** User model maps `id` attribute to `user_id` column. Fixtures were using `.user_id` instead of `.id`

```python
# User model definition:
class User(SQLAlchemyBaseUserTable[int], Base):
    id = Column("user_id", Integer, primary_key=True)  # Attribute is 'id'
```

**Files Fixed:** `backend/tests/conftest.py`
- Line 413: `user_podcast` fixture
- Line 431: `test_podcast` fixture
- Line 485: `other_user_podcast` fixture
- Line 535: `classified_articles` fixture
- Line 594: `sample_podcast` fixture
- Line 900: `any_podcast` fixture
- Line 918: `new_podcast` fixture
- Line 960: `editor_podcast` fixture
- Line 978: `view_only_podcast` fixture

**Solution:** Changed all `user_id=user.user_id` to `user_id=user.id`

```python
# BEFORE (BROKEN)
podcast = Podcast(
    user_id=regular_user.user_id,  # ❌ Wrong attribute
    title="Test"
)

# AFTER (FIXED)
podcast = Podcast(
    user_id=regular_user.id,  # ✅ Correct attribute
    title="Test"
)
```

### 5. ✅ Hardcoded Database URL

**Problem:** Integration conftest had hardcoded `TEST_DATABASE_URL`

**File Fixed:** `backend/tests/integration/conftest.py` lines 74-82

**Solution:** Now uses centralized configuration from `tests/config/settings.py`

```python
# BEFORE (BROKEN)
TEST_DATABASE_URL = "postgresql+asyncpg://podforger:test@localhost:5433/podforger_test"

# AFTER (FIXED)
from config.settings import get_database_url
TEST_DATABASE_URL = get_database_url()
```

## Remaining Issues (Not Fixed Yet)

### ⚠️ User Attribute Errors in Other Test Files

**Problem:** 14 other test files still have `user.user_id` instead of `user.id`

**Affected Files:**
1. `tests/unit/services/test_episode_service_detail.py`
2. `tests/integration/test_episode_ownership.py`
3. `tests/integration/test_episode_api.py`
4. `tests/integration/services/test_user_podcast_service.py`
5. `tests/integration/models/test_podcast_model_updates.py`
6. `tests/integration/api/test_podcast_api.py`
7. `tests/api/test_episode_detail_generated.py`
8. `tests/integration/api/test_topic_api.py`
9. `tests/integration/services/test_rbac_service.py`
10. `tests/integration/api/admin/test_audit_security_api.py`
11. `tests/integration/api/test_podcasts_f058.py`
12. `tests/integration/test_episode_service_f056.py`
13. `tests/integration/services/test_podcast_service.py`
14. `tests/security/test_episode_security.py`

**To Find All Instances:**
```bash
cd backend
grep -rn "user_id=.*\.user_id" tests/ --include="*.py"
```

**To Fix:** Replace `user.user_id` with `user.id` in all 14 files

## Test Execution Strategy

### Recommended Approach

1. **Test by Category** (systematic validation)
   ```bash
   # Core infrastructure tests
   pytest tests/integration/core/ -v

   # Model tests
   pytest tests/integration/models/ -v

   # Service tests (most likely to have issues)
   pytest tests/integration/services/ -v

   # API tests
   pytest tests/integration/api/ -v

   # Worker tests
   pytest tests/integration/workers/ -v
   ```

2. **Individual Problem Tests**
   ```bash
   # The originally hanging test
   pytest tests/integration/workers/test_queue_worker.py::TestQueueWorkerLoop::test_run_worker_loop_creates_session -v
   ```

3. **Parallel Execution** (after fixes verified)
   ```bash
   pytest tests/integration/ -n auto -v
   ```

## Next Steps

1. ✅ **Core fixtures fixed** - Main conftest issues resolved
2. ⏳ **Test individual categories** - Validate fixes work
3. ⏳ **Fix remaining user.user_id issues** - Systematic replacement in 14 files
4. ⏳ **Run full integration suite** - After all fixes verified

## How to Apply Remaining Fixes

### Automated Fix Script

```bash
cd /mnt/c/dev/podforger/backend

# Find all instances
grep -rn "user_id=.*\.user_id" tests/ --include="*.py" > /tmp/user_id_issues.txt

# Review the file
cat /tmp/user_id_issues.txt

# Manual fix (recommended for safety):
# Open each file and replace user.user_id with user.id
```

### Manual Fix Pattern

For each file in the list:
1. Search for `user_id=<variable>.user_id`
2. Replace with `user_id=<variable>.id`
3. Verify the variable is a User model instance

## Success Criteria

- [ ] All integration tests can be run individually without hanging
- [ ] No event loop errors in test output
- [ ] No "user_id" attribute errors
- [ ] Tests complete within reasonable timeframes (<5s per test)
- [ ] Full integration suite passes with 80%+ coverage

## Additional Notes

- **Fixture Scope:** Session fixtures only run once per test session
- **Test Isolation:** Each test gets clean database via cleanup fixture
- **Async Fixtures:** All async operations now use proper pytest-asyncio fixtures
- **Database URL:** Centralized in `tests/config/settings.py`
