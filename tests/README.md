# PodForger Test Infrastructure

Professional test management with automated database validation, comprehensive reporting, and transaction-based test isolation.

---

## 🚀 Quick Start

```bash
# 1. Install dependencies
make install

# 2. Check database status
make test-db-status

# 3. Run tests
make test-integration

# 4. View results
make test-report
```

That's it! Everything else is automatic.

---

## 📋 Common Commands

### Setup (One-Time)

```bash
make install              # Install all dependencies
```

### Daily Testing Workflow

```bash
make test-db-status       # Check if database is ready
make test-integration     # Run integration tests
make test-report          # View latest test results
```

### Database Management

```bash
make test-db-status       # Check database health
make test-db-migrate      # Apply pending migrations
make test-db-rebuild      # 🔥 Rebuild database from scratch (nuclear option)
make test-validate        # Validate infrastructure is ready
```

### Running Tests

```bash
make test                 # Run all tests with coverage
make test-unit            # Fast unit tests only (~30s)
make test-integration     # Integration tests only (~5min)
make test-quick           # Run without coverage (fastest)
make test-coverage        # Full coverage report + dashboard
```

### Viewing Results

```bash
make test-report          # Show latest test run summary
make test-report-list     # List all recent test runs
make dashboard            # Generate visual dashboard
```

### Cleanup

```bash
make clean                # Clean test artifacts
make clean-all            # Clean everything including venv
```

---

## 💡 How It Works

### Automatic Pre-Test Validation

Before running tests, the system automatically checks:

1. **Database Connection** - Is PostgreSQL accessible?
2. **Migration Status** - Are all migrations applied?
3. **Schema Integrity** - Do all 18 expected tables exist?

If any check fails, tests are **blocked** with clear instructions:

```
❌ TEST INFRASTRUCTURE NOT READY

✗ Migrations out of date!
  Current: abc123
  Latest:  def456
  Run: make test-db-migrate
```

### Transaction Isolation

Each test gets its own transaction that's automatically rolled back:

```python
async def test_create_podcast(session):
    # Create a podcast
    podcast = Podcast(title="Test")
    session.add(podcast)
    await session.commit()

    # Test runs, podcast exists
    assert podcast.id is not None

    # After test: transaction rolled back
    # Podcast automatically deleted!
```

**Benefits:**
- ✅ Perfect test isolation
- ✅ No cleanup code needed
- ✅ Fast (no table truncation)
- ✅ Supports parallel tests

### Comprehensive Reporting

Every test run generates:

**Human-Readable Log** (`tests/output/logs/`)
```
[14:30:22] 🔍 Validating Test Infrastructure
[14:30:22] ✓ Database connection successful
[14:30:22] ✓ Migrations up to date
[14:30:23] 🧪 Running Integration Tests
...
```

**Machine-Readable Summary** (`tests/output/summaries/`)
```ini
[results]
total=1415
passed=1203
failed=187
success_rate=85.02
```

**Structured Data** (`tests/output/reports/`)
```json
{
  "results": {"total": 1415, "passed": 1203},
  "coverage": {"percent": 89.23}
}
```

---

## 🔧 Troubleshooting

### "Connection refused" error

**Problem:** PostgreSQL not running

**Solution:**
```bash
# Start PostgreSQL (Docker)
docker-compose up -d postgres

# Or check if it's running
make test-db-status
```

### "Migrations out of date"

**Problem:** Database schema doesn't match code

**Solution:**
```bash
make test-db-migrate
```

### "Expected 18 tables, found X"

**Problem:** Database schema is incomplete

**Solution:**
```bash
make test-db-rebuild
```

### Tests fail immediately with validation errors

**Problem:** Infrastructure not ready

**Solution:**
```bash
# Check what's wrong
make test-validate

# Try auto-fix
make test-validate-fix
```

---

## 📁 Architecture

The test infrastructure is organized as a dedicated module:

```
tests/
├── infrastructure/       # Core test infrastructure
│   ├── database_manager.py   # Database lifecycle & validation
│   └── reporter.py            # Multi-format reporting
├── cli/                  # Command-line tools (internal)
│   └── commands/             # Database, reporting, validation
├── fixtures/             # Shared test fixtures
├── config/               # Test configuration
└── output/               # Test execution outputs (not committed)
    ├── logs/                 # Full test logs
    ├── reports/              # JSON reports
    └── summaries/            # Machine-readable summaries
```

**Test files stay in their current locations:**
- `backend/tests/unit/` - Unit tests
- `backend/tests/integration/` - Integration tests

---

## 🎯 For Advanced Users

If you need more control, you can use the underlying `podtest` CLI directly:

```bash
# Run tests with custom options
./podtest run integration --parallel --coverage --verbose

# Database operations
./podtest db status
./podtest db rebuild --force

# View reports
./podtest report latest
./podtest report list --limit 20
```

But for most cases, **just use `make` commands** - they're simpler!

---

## 📚 Additional Resources

- **Test Configuration**: `tests/TEST_CONFIGURATION.md` - How test config is isolated from dev
- **Testing Strategy**: `docs/TESTING_STRATEGY.md`
- **Testing Guide**: `docs/testing-guide.md`
- **Database Model**: `docs/db_datamodel.md`
- **All Commands**: Run `make help`

### Configuration Isolation

PodForger uses **completely separate configurations** for development and testing:

- **Test DB**: `localhost:5433` (port 5433) - `podforger_test` database
- **Dev DB**: `localhost:5432` (port 5432) - `podforger` database

**Test configuration** is centralized in:
- `tests/config/settings.py` - Test settings
- `.env.test` - Test environment variables (optional)

**Development configuration** remains in:
- `backend/app/core/config.py` - App settings
- `.env.dev` - Development environment variables

This ensures **zero risk** of tests modifying development data.

**For details**, see [`tests/TEST_CONFIGURATION.md`](TEST_CONFIGURATION.md)

---

## 🎉 Key Benefits

**Before:**
- ❌ Tests fail with cryptic errors
- ❌ No validation (waste time debugging)
- ❌ Manual database management
- ❌ Logs scattered everywhere

**After:**
- ✅ Fail-fast with clear error messages
- ✅ Automatic validation before tests
- ✅ Centralized database management
- ✅ Comprehensive, organized reporting
- ✅ Perfect test isolation
- ✅ Simple `make` interface

---

**Need help?** Run `make help` for all available commands.
