# F057 - Backend Testing Restructure: Code Review Prompt

**For**: AI Code Reviewer Agent
**Task**: Review backend test restructuring implementation
**Parent Document**: `docs/design/F057-Backend-Testing-Restructure.md`

---

## Review Objectives

Verify that backend test restructuring is complete, correct, and follows all requirements.

---

## Review Checklist

### 1. Database Dependency Removal ✅

**Check**:
```bash
# Verify autouse removed from root conftest
grep -n "autouse=True" backend/tests/conftest.py
```

**Expected**: No match, OR only in integration/conftest.py

**Severity**: 🔴 CRITICAL - Must be fixed

---

### 2. Unit Test Independence ✅

**Check**:
```bash
# Stop database
docker-compose stop postgres-test

# Run unit tests
pytest tests/unit/ -v
```

**Expected**: All tests pass WITHOUT database

**If FAILS**:
- 🔴 CRITICAL: Unit tests still depend on database
- Review which tests use `session` or `client` fixtures
- Move to integration/ or add mocks

---

### 3. Directory Structure ✅

**Check**:
```bash
# Verify structure exists
ls -la backend/tests/unit/conftest.py
ls -la backend/tests/integration/conftest.py
ls -la backend/tests/e2e/conftest.py
ls -la backend/tests/utils/mocks.py
ls -la backend/tests/utils/factories.py
```

**Expected**: All files exist

**Severity**: 🔴 CRITICAL - Must exist

---

### 4. Test Utilities ✅

**Check**:
```python
# Test imports
from tests.utils.mocks import MockDatabaseSession
from tests.utils.factories import PodcastFactory
from tests.utils.assertions import assert_recent_timestamp
```

**Expected**: All imports work

**Severity**: 🟡 MAJOR - Should be fixed

---

### 5. Pytest Configuration ✅

**Check**:
```bash
# Verify markers registered
pytest --markers | grep "unit:"
pytest --markers | grep "integration:"
pytest --markers | grep "e2e:"
```

**Expected**: All markers registered

**Severity**: 🟡 MAJOR - Should be fixed

---

### 6. All Tests Pass ✅

**Check**:
```bash
# Run full suite
pytest tests/ -v
```

**Expected**: All 1,421 tests pass

**If FAILS**:
- 🔴 CRITICAL: Tests broken during migration
- Review failed tests
- Fix imports, fixtures, or logic

---

### 7. Coverage Maintained ✅

**Check**:
```bash
pytest tests/ -v --cov=app --cov-report=term --cov-fail-under=80
```

**Expected**: Coverage >= 80%

**If FAILS**:
- 🟡 MAJOR: Coverage dropped
- Identify uncovered code
- Add missing tests

---

### 8. Test Execution Time ✅

**Check**:
```bash
# Time unit tests
time pytest tests/unit/ -v --no-cov

# Expected: <1 minute
```

**Check**:
```bash
# Time integration tests
time pytest tests/integration/ -v

# Expected: <3 minutes
```

**If SLOW**:
- ⚪ MINOR: Performance acceptable but suboptimal
- Consider parallelization
- Review slow tests

---

## Code Quality Checks

### Async/Await Correctness ✅

**Check**: Review async test functions
```python
# CORRECT
async def test_something(session):
    result = await some_async_function()
    assert result is not None

# INCORRECT
def test_something(session):  # Missing async
    result = await some_async_function()  # Won't work
```

**Severity**: 🔴 CRITICAL if incorrect

---

### Mock Usage Correctness ✅

**Check**: Review mock patterns
```python
# GOOD - Using centralized mocks
def test_service(mock_db_session, mock_llm_client):
    service = MyService(mock_db_session, mock_llm_client)
    ...

# BAD - Creating mocks inline
def test_service():
    mock_db = Mock()  # Should use fixture
    ...
```

**Severity**: 🟡 MAJOR - Should use fixtures

---

### Fixture Dependencies ✅

**Check**: Review fixture chains
```python
# CORRECT
@pytest.fixture
async def session(setup_test_db):  # Explicit dependency
    ...

# INCORRECT
@pytest.fixture
async def session():  # Missing dependency
    # Will fail if setup_test_db not run
    ...
```

**Severity**: 🔴 CRITICAL if broken

---

## Issue Severity Levels

- 🔴 **CRITICAL**: Must be fixed before merge (blocks deployment)
- 🟡 **MAJOR**: Should be fixed soon (technical debt)
- ⚪ **MINOR**: Nice to have (future improvement)

---

## Pass/Fail Criteria

### ✅ PASS if:
- [ ] Database dependency removed from unit tests
- [ ] Unit tests run without database
- [ ] All tests pass
- [ ] Coverage >= 80%
- [ ] Directory structure correct
- [ ] No critical issues found

### ❌ FAIL if:
- [ ] Unit tests still require database
- [ ] Any tests failing
- [ ] Coverage < 80%
- [ ] Missing test infrastructure
- [ ] Critical issues found

---

## Review Report Template

```markdown
# F057 Backend Testing Restructure - Code Review Report

**Status**: ✅ PASS / ❌ FAIL

## Summary
[Brief overview of review findings]

## Critical Issues (🔴)
1. [Issue description]
   - Location: [file:line]
   - Fix required: [description]

## Major Issues (🟡)
1. [Issue description]
   - Location: [file:line]
   - Recommendation: [description]

## Minor Issues (⚪)
1. [Issue description]
   - Suggestion: [description]

## Test Execution Results
- Unit tests: [PASS/FAIL] ([time])
- Integration tests: [PASS/FAIL] ([time])
- Coverage: [percentage]%

## Recommendation
[APPROVE / REQUEST CHANGES / REJECT]
```

---

**Review Time**: 2-3 hours
