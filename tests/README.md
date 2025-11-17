# PodForger Test Infrastructure

Professional test management with database lifecycle, validation, and comprehensive reporting.

## Quick Start

```bash
# Install dependencies
pip install -r tests/requirements.txt

# Check database status
./podtest db status

# Run tests
./podtest run integration

# View latest results
./podtest report latest
```

## Architecture

```
tests/
├── infrastructure/       # Core test infrastructure
│   ├── database_manager.py   # Database lifecycle & validation
│   └── reporter.py            # Multi-format reporting (.log, .ctrl, .json)
├── cli/                  # Command-line interface
│   ├── main.py               # Entry point
│   └── commands/             # Command modules
│       ├── run.py            # Run tests
│       ├── db.py             # Database operations
│       ├── report.py         # View reports
│       ├── validate.py       # Infrastructure validation
│       └── clean.py          # Clean artifacts
├── fixtures/             # Shared test fixtures
├── config/               # Test configuration
│   └── settings.py           # Settings management
└── output/               # Test execution outputs (not committed)
    ├── logs/                 # Full test logs
    ├── reports/              # JSON reports
    └── summaries/            # Machine-readable ctrl files
```

## Commands

### Run Tests

```bash
./podtest run all              # Run all tests
./podtest run integration      # Run integration tests only
./podtest run unit             # Run unit tests only
./podtest run --parallel       # Run tests in parallel
./podtest run --coverage       # Generate coverage report
```

### Database Management

```bash
./podtest db status            # Check database health
./podtest db migrate           # Apply migrations
./podtest db rebuild           # Nuclear: rebuild from scratch
./podtest db verify            # Quick verification (exit code 0/1)
```

### Reports

```bash
./podtest report latest        # Show latest run summary
./podtest report list          # List recent runs
./podtest report show <run_id> # Show specific run
./podtest report clean         # Clean old reports
```

### Validation

```bash
./podtest validate             # Check infrastructure
./podtest validate --fix       # Auto-fix issues
```

### Cleanup

```bash
./podtest clean                # Clean test artifacts
./podtest clean --all          # Clean everything including venv
```

## How It Works

### Pre-Test Validation

Before running tests, the infrastructure performs comprehensive validation:

1. **Database Connection** - Verifies PostgreSQL is accessible
2. **Migration Status** - Checks alembic migrations are up to date
3. **Schema Integrity** - Validates all 18 expected tables exist

If any check fails, tests are **blocked** with clear remediation steps.

### Transaction Isolation

Each test runs in an isolated transaction that's automatically rolled back:

```python
@pytest.fixture
async def session() -> AsyncSession:
    """Each test gets isolated transaction"""
    session = await db_manager.get_session()
    await session.begin()

    try:
        yield session  # Test runs here
    finally:
        await session.rollback()  # Undo all changes
        await session.close()
```

**Benefits:**
- ✅ Fast (no table truncation)
- ✅ Perfect isolation
- ✅ Supports parallel tests
- ✅ No cleanup code needed

### Multi-Format Reporting

Every test run generates three output formats:

#### 1. .log - Human Readable

```
================================================================================
PodForger Test Suite Execution
================================================================================
Run ID:       20251117_143022
Started:      2025-11-17 14:30:22
Branch:       claude/fix-integration-tests
Commit:       359518e
================================================================================

[14:30:22] 🔍 Validating Test Infrastructure
[14:30:22] ✓ Database connection successful
[14:30:22] ✓ Migrations up to date (rev: abc123)
[14:30:22] ✓ All 18 tables exist
...
```

#### 2. .ctrl - Machine Readable (INI format)

```ini
[metadata]
run_id=20251117_143022
timestamp=2025-11-17T14:30:22Z
duration=323
branch=claude/fix-integration-tests

[results]
total=1415
passed=1203
failed=187
success_rate=85.02
exit_code=1
```

**Usage in CI/CD:**
```bash
success_rate=$(grep "success_rate" tests/output/summaries/latest.ctrl | cut -d= -f2)
if (( $(echo "$success_rate < 80.0" | bc -l) )); then
    echo "❌ Quality gate failed"
    exit 1
fi
```

#### 3. .json - Structured Data

```json
{
  "run_id": "20251117_143022",
  "duration": 323,
  "results": {
    "total": 1415,
    "passed": 1203,
    "failed": 187,
    "success_rate": 85.02
  },
  "failures": [...]
}
```

## Configuration

Edit `tests/config/settings.py` or use environment variables:

```bash
# Database
export TEST_DATABASE_URL="postgresql+asyncpg://user:pass@localhost:5433/podforger_test"

# Execution
export TEST_PARALLEL_WORKERS=4
export TEST_TIMEOUT=300

# Coverage
export TEST_COVERAGE_THRESHOLD=80
```

## Integration with Makefile

The existing Makefile has been updated to use podtest:

```bash
make test-integration    # Uses: ./podtest run integration
make test-db-status      # Uses: ./podtest db status
make test-db-migrate     # Uses: ./podtest db migrate
make test-db-rebuild     # Uses: ./podtest db rebuild
```

## Troubleshooting

### Tests fail with "Connection refused"

**Cause:** PostgreSQL not running

**Fix:**
```bash
# Check if PostgreSQL is running
./podtest db status

# If not, start it (method depends on your setup)
docker-compose up -d postgres   # Docker
# or
pg_ctl start                    # Local PostgreSQL
```

### Tests fail with "Migrations out of date"

**Cause:** Database schema doesn't match code

**Fix:**
```bash
./podtest db migrate
```

### Tests fail with "Expected 18 tables, found X"

**Cause:** Database schema is incomplete or corrupted

**Fix:**
```bash
./podtest db rebuild --force
```

### All tests fail immediately

**Cause:** Pre-validation failed

**Fix:**
```bash
# Check what's wrong
./podtest validate

# Try auto-fix
./podtest validate --fix

# If that doesn't work, check status
./podtest db status
```

## Development

### Adding New Tests

Test files stay in their current locations:
- `backend/tests/unit/` - Unit tests
- `backend/tests/integration/` - Integration tests

Shared fixtures go in:
- `tests/fixtures/` - Reusable fixtures

### Adding Infrastructure Features

Infrastructure code lives in `tests/infrastructure/`:
- `database_manager.py` - Database operations
- `reporter.py` - Reporting functionality
- Add new modules as needed

### Adding CLI Commands

1. Create new file in `tests/cli/commands/`
2. Implement command using Click
3. Register in `tests/cli/main.py`

## Performance

Typical execution times:
- Unit tests: ~30s (600 tests)
- Integration tests: ~5-8min (1415 tests, sequential)
- Integration tests (parallel): ~2-3min (with `-p`)

## Links

- **Testing Strategy**: `docs/TESTING_STRATEGY.md`
- **Testing Guide**: `docs/testing-guide.md`
- **Database Model**: `docs/db_datamodel.md`
