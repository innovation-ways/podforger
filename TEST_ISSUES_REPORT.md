# Test Issues Report - 2025-11-10

## Summary

This report documents test infrastructure issues found and fixed during test execution analysis.

## Critical Issues Fixed ✅

### 1. Database Connection Misconfiguration
**Status**: FIXED ✅
**Impact**: HIGH - prevented all tests from running correctly

**Problem**:
- `.env.test` had incorrect DATABASE_URL pointing to dev database
- Port: 5432 (dev) instead of 5433 (test)
- Password: dev_password instead of test
- Database: tests tried to connect to `podforger` instead of `podforger_test`

**Error Message**:
```
FATAL: database "podforger" does not exist
```

**Solution**:
1. Fixed `.env.test` line 5:
   ```bash
   DATABASE_URL=postgresql+asyncpg://podforger:test@localhost:5433/podforger_test
   ```

2. Created `/mnt/c/dev/podforger/scripts/test-setup.sh`:
   - 4-step validation process
   - Auto-fixes configuration issues
   - Creates database if missing
   - Self-healing for container rebuilds

**Verification**:
- Test run completed 1278/1412 tests (91%) without database errors
- No more "FATAL: database does not exist" errors

---

## Remaining Issues to Fix

### 2. Test Data Using Outdated Model Fields
**Status**: IDENTIFIED - needs systematic fix
**Impact**: MEDIUM - causes 200+ test failures

**Problem**:
Tests use old field names that no longer exist in models after database schema updates.

**Affected Model**: `Podcast`
- Tests use `name` → Model has `title`
- Tests use `topics` → Model has `topic_focus`
- Tests missing required field: `user_id` (NOT NULL)

**Example Failure**:
```
File "tests/unit/services/test_article_classification_service.py", line 30
podcast = Podcast(
    podcast_id=1,
    name="Tech News Daily",  # ❌ Invalid field
    ...
)

TypeError: 'name' is an invalid keyword argument for Podcast
```

**Solution Required**:
Systematic search and replace across all test files:

```bash
# Find all affected tests
grep -r "name=" backend/tests/unit/ | grep "Podcast("

# Update field names:
name= → title=
topics= → topic_focus=
description= → description= (unchanged)

# Add missing required fields:
user_id=1  # Required NOT NULL field
```

**Files to Fix** (estimated 50+ test files):
- `tests/unit/services/test_article_classification_service.py`
- `tests/unit/services/test_podcast_service.py`
- `tests/unit/services/test_user_podcast_service.py`
- `tests/unit/api/admin/test_podcasts_crud.py`
- And many more...

### 3. TypeError: 'coroutine' is not iterable
**Status**: NOT REPRODUCED in current run
**Impact**: UNKNOWN - user reported seeing this but not found in current test output

**Possible Causes**:
1. **Database fix may have resolved it**: The errors may have been caused by database connection failures
2. **Async/await issues**: Code using `in` operator on unawaited coroutines
3. **Intermittent**: May only occur under specific conditions

**Pattern to Search For**:
```python
# WRONG - causes "argument of type 'coroutine' is not iterable"
if value in async_function():  # Missing await
    ...

# CORRECT
if value in await async_function():
    ...
```

**Action Required**:
- Monitor future test runs for this error
- If it reappears, capture full stack trace
- Search codebase for unawaited coroutines in conditional statements

---

## Test Statistics (After Database Fix)

**Test Execution**:
- Total tests: 1412
- Tests run: 1278 (91%)
- Tests passed: ~800 (estimated based on output)
- Tests failed: ~400+ (test data issues, model field mismatches)
- Tests with errors: ~80+ (imports, fixtures)

**Common Failure Categories**:
1. **Model field name mismatches**: ~200 failures (systematic fix needed)
2. **Missing required fields**: ~150 failures (user_id, etc.)
3. **Import/fixture errors**: ~80 errors (various causes)
4. **Logic errors**: ~50 failures (actual bugs to investigate)

---

## Recommendations

### Immediate Actions (Next 2 hours):
1. ✅ **DONE**: Fix database configuration in .env.test
2. ✅ **DONE**: Create test-setup.sh for automated validation
3. **TODO**: Run systematic find-replace for Podcast model field names
4. **TODO**: Add user_id=1 to all Podcast test instances

### Short-term Actions (Next 1-2 days):
1. Fix all model field mismatches across test files
2. Run full test suite and verify 80%+ pass rate
3. Document common test patterns for future test writers
4. Update `docs/testing-guide.md` with setup instructions

### Medium-term Actions (Next week):
1. Create model factories for consistent test data
2. Add pre-commit hooks to catch model field mismatches
3. Improve test fixtures to automatically handle required fields
4. Add database schema validation tests

---

## Usage Instructions

### Running Tests After Fix:

```bash
# 1. Ensure test database is configured (auto-fixes issues)
./scripts/test-setup.sh

# 2. Run unit tests
make test-unit

# Or specific test file:
cd backend
source .venv/bin/activate
pytest tests/unit/services/test_podcast_service.py -xvs
```

### Manual Database Reset (if needed):

```bash
# Drop and recreate test database
docker exec podforger-postgres-test psql -U podforger -c "DROP DATABASE IF EXISTS podforger_test;"
docker exec podforger-postgres-test psql -U podforger -c "CREATE DATABASE podforger_test;"

# Or restart test container
docker-compose -f docker-compose.dev.yml restart postgres-test
./scripts/test-setup.sh
```

---

## Files Modified

### Configuration Files:
- ✅ `/mnt/c/dev/podforger/.env.test` - Fixed DATABASE_URL (line 5)

### New Files Created:
- ✅ `/mnt/c/dev/podforger/scripts/test-setup.sh` - Test environment validator (101 lines)
- ✅ `/mnt/c/dev/podforger/TEST_ISSUES_REPORT.md` - This report

### Files Requiring Updates:
- `tests/unit/services/test_article_classification_service.py` - Fix Podcast field names
- ~50 other test files with Podcast model usage

---

## Appendix: Model Schema Reference

### Podcast Model (Current Schema)
```python
class Podcast(Base):
    __tablename__ = "podcasts"

    # Primary Key
    podcast_id = Column(Integer, primary_key=True)

    # Foreign Keys
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)  # REQUIRED

    # Core Fields
    title = Column(String(200), nullable=False)  # NOT 'name'
    description = Column(Text, nullable=True)
    language_code = Column(String(10), nullable=False, server_default="en")
    target_duration_minutes = Column(Integer, nullable=False, server_default="15")
    topic_focus = Column(Text, nullable=True)  # NOT 'topics'

    # ... other fields ...
```

### Test Data Template:
```python
# Correct test data creation
podcast = Podcast(
    podcast_id=1,
    user_id=1,  # REQUIRED
    title="Tech News Daily",  # NOT name=
    description="Daily tech news",
    language_code="en",
    target_duration_minutes=15,
    topic_focus="AI, Machine Learning",  # NOT topics=
    status="active",
    is_public=False
)
```

---

## Contact

For questions about this report or test infrastructure:
- Review git history for implementation details
- Check `/mnt/c/dev/podforger/scripts/test-setup.sh` for automation
- Refer to `docs/testing-guide.md` for testing standards
