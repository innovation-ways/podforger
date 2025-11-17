# PodForger Testing Guide

## Table of Contents
- [Quick Start](#quick-start)
- [Test Organization](#test-organization)
- [Running Tests](#running-tests)
- [Test Coverage](#test-coverage)
- [Writing Tests](#writing-tests)
- [TDD Workflow](#tdd-workflow)
- [CI/CD Integration](#cicd-integration)
- [Troubleshooting](#troubleshooting)

---

## Quick Start

### Install Dependencies
```bash
cd backend
pip install pytest pytest-asyncio pytest-cov pytest-json-report pytest-watch httpx
```

### Run Tests (Multiple Ways)

**Option 1: Using Makefile** (Recommended - Best Visibility)
```bash
make test              # All tests
make test-unit         # Fast unit tests only
make test-coverage     # Full coverage + dashboard
make dashboard         # Generate visual dashboard
```

**Option 2: Using Test Runner Script**
```bash
./test-runner.sh unit              # Unit tests
./test-runner.sh integration       # Integration tests
./test-runner.sh coverage          # With dashboard
./test-runner.sh watch             # TDD mode
```

**Option 3: Direct pytest**
```bash
cd backend
pytest tests/unit/                 # Unit tests
pytest -v --cov=app                # With coverage
```

---

## Test Organization

```
backend/tests/
├── unit/                          # Fast, isolated tests (90%+ coverage)
│   ├── api/                       # API endpoint tests
│   ├── auth/                      # Authentication tests
│   ├── core/                      # Core functionality
│   ├── models/                    # Database model tests
│   ├── schemas/                   # Pydantic schema validation
│   └── services/                  # Business logic tests
├── integration/                   # Component interaction tests
│   ├── api/                       # Full API workflow tests
│   ├── auth/                      # Auth flow tests
│   ├── security/                  # Security integration
│   └── services/                  # Service integration
├── security/                      # Security-focused tests
│   ├── test_episode_security.py
│   └── test_llm_config_security.py
├── performance/                   # Performance tests
└── conftest.py                    # Shared fixtures
```

### Test Categories (Markers)

Tests are categorized with pytest markers:

- `@pytest.mark.unit` - Unit tests (fast, mocked)
- `@pytest.mark.integration` - Integration tests (database required)
- `@pytest.mark.slow` - Slow tests (>5 seconds)
- `@pytest.mark.requires_db` - Requires PostgreSQL
- `@pytest.mark.requires_gpu` - Requires NVIDIA GPU

---

## Running Tests

### Quick Start

```bash
# 1. Check database is ready
make test-db-status

# 2. Run tests
make test-integration

# 3. View results
make test-report
```

### Basic Commands

```bash
# Run all tests
make test

# Run specific test categories
make test-unit              # Unit tests (~30s)
make test-integration       # Integration tests (~5min)
make test-security          # Security tests
make test-performance       # Performance tests
make test-quick             # Fast (no coverage)

# Run specific test file
./test-runner.sh tests/unit/services/test_podcast_service.py

# Run tests matching pattern
./test-runner.sh tests/unit/services/test_*_service.py
```

### Advanced Options

```bash
# Watch mode (TDD - auto-rerun on file changes)
make test-watch

# Re-run only failed tests
make test-failed

# Verbose output
./test-runner.sh verbose
```

## Database Management

PodForger's test infrastructure automatically manages the database lifecycle with validation and transaction isolation.

### Check Database Health

**Verify database is ready:**
```bash
make test-db-status
```

**Output when healthy:**
```
✓ Database connection successful
✓ Migrations up to date (rev: abc123)
✓ All 18 tables exist
```

**Output when not ready:**
```
✗ Migrations out of date!
  Current: abc123
  Latest:  def456
  Run: make test-db-migrate
```

### Apply Migrations

**Update database schema:**
```bash
make test-db-migrate
```

This runs `alembic upgrade head` to apply all pending migrations.

### Rebuild Database

**Nuclear option** - when migrations are conflicted or database is corrupted:

```bash
make test-db-rebuild
```

**⚠️ Warning:** This will:
1. Drop all tables
2. Reset alembic version
3. Re-run all migrations from scratch

### Validate Infrastructure

**Check everything is ready:**
```bash
make test-validate
```

**Auto-fix issues:**
```bash
make test-validate-fix
```

This will automatically apply pending migrations if needed.

### Transaction Isolation

**Each test runs in isolation:**

Every test automatically gets:
- Fresh database transaction
- Automatic rollback after test
- No cleanup code needed
- Perfect isolation

Example:
```python
async def test_create_podcast(session):
    # Create test data
    podcast = Podcast(title="Test")
    session.add(podcast)
    await session.commit()

    # Test assertions
    assert podcast.id is not None

    # After test: automatically rolled back!
    # No cleanup needed!
```

### Pre-Test Validation

**Tests are blocked if infrastructure not ready:**

Before running ANY tests, the system validates:
1. Database connection works
2. Migrations are up to date
3. All expected tables exist

If validation fails, you get clear instructions:
```
❌ TEST INFRASTRUCTURE NOT READY

✗ Migrations out of date!
  Run: make test-db-migrate
```

### Manual Database Operations

For advanced users:

```bash
# Start PostgreSQL (Docker)
docker-compose up -d postgres

# Stop PostgreSQL
docker-compose down postgres

# Reset completely
docker-compose down postgres -v
docker-compose up -d postgres
make test-db-rebuild
```

### Filtering Tests

```bash
# Run specific test function
pytest tests/unit/services/test_podcast_service.py::test_create_podcast

# Run tests by keyword
pytest -k "podcast"              # All tests with "podcast" in name
pytest -k "not slow"             # Exclude slow tests

# Run by marker
pytest -m unit                   # Only unit tests
pytest -m "integration and not slow"  # Integration but not slow
```

---

## Test Coverage

### Coverage Requirements

- **Minimum**: 80% code coverage (enforced)
- **Target**: 90%+ for unit tests
- **Critical paths**: 100% coverage

### Viewing Coverage

**Visual Dashboard** (Recommended):
```bash
make test-coverage
# Opens: file://./backend/test-dashboard.html
```

**HTML Report**:
```bash
make test-coverage
# Opens: file://./backend/htmlcov/index.html
```

**Terminal Output**:
```bash
pytest --cov=backend/app --cov-report=term-missing
```

**JSON Report** (for automation):
```bash
pytest --cov-report=json:backend/coverage.json
```

### Coverage Dashboard Features

The test dashboard (`test-dashboard.html`) provides:

- ✅ Pass/Fail/Skip counts with visual metrics
- 📊 Coverage percentage with progress bar
- ⏱️ Test duration statistics
- 🔴 Failed test details
- 📈 Historical trends (when run repeatedly)

---

## Writing Tests

### Test Structure (TDD)

Follow the **RED-GREEN-REFACTOR** cycle:

#### 1. 🔴 RED: Write Failing Test
```python
# tests/unit/services/test_new_feature.py
import pytest
from app.services.new_feature import process_data

@pytest.mark.unit
@pytest.mark.asyncio
async def test_process_data_returns_valid_result():
    """Should process input data and return valid result"""
    # Arrange
    input_data = {"value": 42}

    # Act
    result = await process_data(input_data)

    # Assert
    assert result["status"] == "success"
    assert result["processed_value"] == 84
    # ❌ Test fails - function doesn't exist yet
```

#### 2. 🟢 GREEN: Minimal Implementation
```python
# app/services/new_feature.py
async def process_data(data: dict) -> dict:
    """Process input data"""
    return {
        "status": "success",
        "processed_value": data["value"] * 2
    }
# ✅ Test passes
```

#### 3. 🔵 REFACTOR: Improve Code
```python
# app/services/new_feature.py
from typing import Dict, Any

async def process_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process input data and double the value.

    Args:
        data: Input dictionary with 'value' key

    Returns:
        Dictionary with status and processed value

    Raises:
        ValueError: If 'value' key missing
    """
    if "value" not in data:
        raise ValueError("Missing 'value' key")

    return {
        "status": "success",
        "processed_value": data["value"] * 2
    }
# ✅ Tests still pass after refactoring
```

### Test Best Practices

#### Use Descriptive Names
```python
# ❌ BAD
def test_user():
    pass

# ✅ GOOD
def test_create_user_with_valid_email_succeeds():
    pass

def test_create_user_with_invalid_email_raises_validation_error():
    pass
```

#### Use Arrange-Act-Assert Pattern
```python
@pytest.mark.asyncio
async def test_generate_episode_creates_segments():
    # Arrange (setup)
    podcast = await create_test_podcast(session)
    articles = await create_test_articles(session, count=5)

    # Act (execute)
    episode = await generate_episode(podcast.id, articles)

    # Assert (verify)
    assert episode.status == "completed"
    assert len(episode.segments) == 3
    assert episode.segments[0].type == "intro"
```

#### Mock External Dependencies
```python
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_classify_article_calls_llm():
    # Mock LLM client
    mock_llm = AsyncMock()
    mock_llm.generate.return_value = {
        "response": '{"is_relevant": true, "score": 95}',
        "tokens": 100
    }

    # Inject mock
    service = ArticleClassificationService(llm_client=mock_llm)
    result = await service.classify(article, podcast)

    # Verify mock was called correctly
    mock_llm.generate.assert_called_once()
    assert result.is_relevant is True
```

#### Use Fixtures for Common Setup
```python
# tests/conftest.py
@pytest_asyncio.fixture
async def sample_podcast(session: AsyncSession):
    """Create sample podcast for testing"""
    podcast = Podcast(
        title="Test Podcast",
        description="Test description",
        language_code="en"
    )
    session.add(podcast)
    await session.commit()
    await session.refresh(podcast)
    return podcast

# tests/unit/services/test_episode.py
@pytest.mark.asyncio
async def test_create_episode(sample_podcast):
    """Use fixture for consistent test data"""
    episode = Episode(podcast_id=sample_podcast.podcast_id)
    # ...
```

---

## TDD Workflow

### Using Make Commands

```bash
# 1. Write failing test
vim tests/unit/services/test_new_feature.py

# 2. Run tests in watch mode (auto-rerun)
make test-watch

# 3. Write minimal implementation
vim app/services/new_feature.py
# Tests auto-run and pass ✅

# 4. Refactor
vim app/services/new_feature.py
# Tests still pass ✅

# 5. Check coverage
make test-coverage
```

### TDD Shortcuts

```bash
make red           # 🔴 Run failed tests (RED phase)
make green         # 🟢 Quick test run (GREEN phase)
make refactor      # 🔵 Run unit tests (REFACTOR phase)
make tdd           # Alias for test-watch
```

---

## CI/CD Integration

### Local CI Simulation

Run full CI pipeline locally before pushing:

```bash
make ci
```

This runs:
1. Unit tests
2. Integration tests
3. Security tests
4. Coverage report
5. Dashboard generation

### GitHub Actions

Copy the example workflow:

```bash
cp .github/workflows/test-quality.yml.example .github/workflows/test-quality.yml
```

The CI pipeline will:
- Run tests on push/PR
- Check 80% coverage requirement
- Upload coverage to Codecov
- Generate test artifacts
- Fail if coverage below threshold

---

## Troubleshooting

### Test Discovery Issues

**Problem**: pytest can't find tests
```bash
ImportError: No module named 'app'
```

**Solution**: Run from correct directory
```bash
cd backend
pytest tests/
```

Or use the test runner:
```bash
./test-runner.sh
```

### Database Connection Errors

**Problem**: Tests fail with database connection errors
```
ConnectionRefusedError: [Errno 111] Connect call failed ('127.0.0.1', 5433)
```

**Solution**: Check database status and fix
```bash
# Check what's wrong
make test-db-status

# If PostgreSQL not running
docker-compose up -d postgres

# If migrations out of date
make test-db-migrate

# If everything is broken
make test-db-rebuild
```

**Prevention**: Always run `make test-db-status` before testing!

### Coverage Below Threshold

**Problem**: Tests pass but coverage fails
```
FAIL Required test coverage of 80% not reached. Total coverage: 75.23%
```

**Solution**: Add tests for uncovered code
```bash
# See which files need coverage
pytest --cov=backend/app --cov-report=term-missing

# Add tests for lines marked with "Missing"
```

### Slow Tests

**Problem**: Tests take too long

**Solution**: Run unit tests only
```bash
make test-unit          # Fast tests only
make test-quick         # Skip coverage calculation
pytest -m "not slow"    # Exclude slow tests
```

### Import Errors

**Problem**: Module import errors
```
ModuleNotFoundError: No module named 'pytest_asyncio'
```

**Solution**: Install test dependencies
```bash
make install
# or
pip install -r backend/requirements.txt
```

---

## Best Practices Summary

### DO ✅
- Write tests BEFORE implementation (TDD)
- Use descriptive test names
- Mock external dependencies (APIs, databases in unit tests)
- Keep unit tests fast (< 1 second each)
- Achieve 80%+ coverage
- Use fixtures for common setup
- Test error conditions and edge cases
- Run tests before committing

### DON'T ❌
- Skip tests (`@pytest.mark.skip`)
- Disable coverage (`# pragma: no cover`)
- Write implementation before tests
- Use production database in tests
- Leave TODO comments in tests
- Commit failing tests
- Trust code without tests

---

## Quick Reference Card

```bash
# FAST FEEDBACK
make test-unit              # Unit tests (~30s)
make test-watch             # TDD mode (auto-rerun)
make test-failed            # Re-run failures

# COMPREHENSIVE
make test-coverage          # Full suite + dashboard
make ci                     # Simulate CI pipeline

# SPECIFIC
./test-runner.sh tests/unit/services/test_podcast_service.py
pytest -k "podcast"         # Keyword filter
pytest -m integration       # By marker

# VISIBILITY
make dashboard              # Visual dashboard
make test-coverage          # Coverage + dashboard
file://backend/test-dashboard.html

# DATABASE
make test-db-up             # Start test DB
make test-db-reset          # Fresh DB

# CLEANUP
make clean                  # Remove artifacts
```

---

## Additional Resources

- [pytest Documentation](https://docs.pytest.org/)
- [pytest-asyncio Documentation](https://pytest-asyncio.readthedocs.io/)
- [pytest-cov Documentation](https://pytest-cov.readthedocs.io/)
- [TDD Best Practices](https://testdriven.io/blog/modern-tdd/)

---

**Happy Testing! 🎙️**
