# PodForger Test Suite

Comprehensive test suite for PodForger with 80%+ code coverage requirement.

## Test Structure

```
tests/
├── conftest.py                          # Shared fixtures and configuration
├── unit/                                # Unit tests (fast, isolated)
│   ├── models/
│   │   └── test_tts_job.py             # TTSJob model tests
│   ├── api/
│   │   └── test_tts_jobs_api.py        # TTS API endpoint tests
│   └── services/
│       └── test_vibevoice_client.py    # VibeVoiceClient tests
└── integration/                         # Integration tests (slower, DB required)
    └── test_tts_async_workflow.py      # End-to-end workflow tests
```

## Running Tests

### Prerequisites

1. **Install test dependencies**:
```bash
pip install -r requirements-dev.txt
```

2. **Set up test database**:
```bash
# Create test database
createdb podforger_test

# Run migrations
cd backend
alembic upgrade head
```

3. **Configure environment variables**:
```bash
export TEST_DATABASE_URL=postgresql://podforger:dev_password@localhost:5432/podforger_test
```

### Run All Tests

```bash
# Run all tests with coverage report
pytest

# Expected output:
# - 80%+ code coverage
# - All tests passing
# - Coverage report in terminal
# - HTML coverage report in htmlcov/
```

### Run Specific Test Categories

```bash
# Unit tests only (fast, ~10 seconds)
pytest -m unit

# Integration tests only (slower, ~30 seconds)
pytest -m integration

# Tests requiring database
pytest -m requires_db

# Exclude slow tests
pytest -m "not slow"
```

### Run Specific Test Files

```bash
# Run TTS job model tests
pytest tests/unit/models/test_tts_job.py

# Run TTS API tests
pytest tests/unit/api/test_tts_jobs_api.py

# Run VibeVoiceClient tests
pytest tests/unit/services/test_vibevoice_client.py

# Run integration tests
pytest tests/integration/test_tts_async_workflow.py
```

### Run Specific Tests

```bash
# Run single test by name
pytest tests/unit/models/test_tts_job.py::test_create_tts_job_with_required_fields

# Run tests matching pattern
pytest -k "test_submit"

# Run tests with verbose output
pytest -v
```

## Coverage Reports

### View Coverage in Terminal

```bash
pytest --cov-report=term-missing
```

### Generate HTML Coverage Report

```bash
pytest --cov-report=html
open htmlcov/index.html  # macOS/Linux
start htmlcov/index.html  # Windows
```

### Check Coverage Threshold

Tests will fail if coverage drops below 80%:

```bash
pytest --cov-fail-under=80
```

## Test Fixtures

### Database Fixtures

- `test_db`: Async database session with automatic rollback
- `sync_test_db`: Synchronous database session
- `test_engine`: Async SQLAlchemy engine

### TTS Job Fixtures

- `pending_tts_job`: Pending job ready for processing
- `processing_tts_job`: Job currently being processed
- `completed_tts_job`: Completed job with audio file
- `failed_tts_job`: Failed job with error message

### Mock Fixtures

- `mock_vibevoice_response`: Mocked audio data
- `mock_tts_api_base_url`: Mock TTS API URL

### Environment Fixtures

- `test_env_vars`: Set test environment variables

## Writing New Tests

### Unit Test Template

```python
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

@pytest.mark.unit
@pytest.mark.asyncio
async def test_something(test_db: AsyncSession):
    """Test description"""
    # Arrange
    ...

    # Act
    ...

    # Assert
    assert expected == actual
```

### Integration Test Template

```python
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_workflow(test_db: AsyncSession):
    """Test end-to-end workflow"""
    # Step 1: Setup
    ...

    # Step 2: Execute workflow
    ...

    # Step 3: Verify results
    assert expected == actual
```

## Test Markers

Use markers to categorize tests:

```python
@pytest.mark.unit           # Fast, isolated unit test
@pytest.mark.integration    # Integration test with dependencies
@pytest.mark.slow           # Test takes >5 seconds
@pytest.mark.requires_gpu   # Test requires NVIDIA GPU
@pytest.mark.requires_db    # Test requires PostgreSQL
```

## Debugging Tests

### Run with Debug Output

```bash
pytest -vv --tb=long  # Verbose with full tracebacks
```

### Run with Print Statements

```bash
pytest -s  # Show print() output
```

### Run with PDB Debugger

```bash
pytest --pdb  # Drop into debugger on failures
```

### Run Single Test with Debug

```bash
pytest tests/unit/models/test_tts_job.py::test_create_tts_job_with_required_fields -vv -s
```

## Continuous Integration

Tests run automatically on every commit via CI/CD pipeline:

1. **Linting** - Code style checks (black, isort, flake8)
2. **Type Checking** - MyPy static analysis
3. **Unit Tests** - Fast isolated tests
4. **Integration Tests** - Database integration tests
5. **Coverage Report** - Verify 80%+ coverage

## Troubleshooting

### Database Connection Errors

```bash
# Verify database exists
psql -l | grep podforger_test

# Verify connection
psql postgresql://podforger:dev_password@localhost:5432/podforger_test
```

### Import Errors

```bash
# Ensure project is in PYTHONPATH
export PYTHONPATH=$PYTHONPATH:$(pwd)

# Or install package in editable mode
pip install -e .
```

### Async Test Errors

```bash
# Ensure pytest-asyncio is installed
pip install pytest-asyncio

# Check pytest.ini has asyncio_mode = auto
```

## Performance Targets

- **Unit tests**: <10 seconds total
- **Integration tests**: <30 seconds total
- **Full test suite**: <60 seconds total
- **Coverage**: >=80% for all code

## References

- **Pytest Documentation**: https://docs.pytest.org/
- **pytest-asyncio**: https://pytest-asyncio.readthedocs.io/
- **Coverage.py**: https://coverage.readthedocs.io/
- **TDD Workflow**: See `CLAUDE.md` for TDD requirements
