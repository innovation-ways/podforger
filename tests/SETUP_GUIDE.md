# Test Infrastructure Setup Guide

This guide helps you set up the test infrastructure to fix the "Test results not found" error.

## Problem

Running `make test-unit` or `make dashboard` fails with:
- ❌ Test results not found: tests/output/reports/test-results.json
- No output generated in tests/output/ folder
- Database connection errors

## Root Cause

The test infrastructure requires:
1. **Virtual environment** with all dependencies installed
2. **Test database** running on port 5433 (separate from main database on port 5432)
3. **Database migrations** applied to the test database

## Solution: Step-by-Step Setup

### Step 1: Install Dependencies (if not done already)

```bash
# This creates backend/.venv/ and installs all packages
make install
```

**Expected output**: `✓ Dependencies installed`

### Step 2: Start the Test Database

The test database runs on **port 5433** (not 5432). Check if it's running:

```bash
# Check if postgres container is running on port 5433
docker ps | grep 5433

# OR check if there's a local postgres on 5433
pg_isready -h localhost -p 5433
```

**If database is NOT running**, you have two options:

#### Option A: Use Docker Compose (Recommended)

```bash
# Start postgres container on port 5433
docker compose up -d postgres

# Verify it's running
docker compose ps
```

#### Option B: Use Local PostgreSQL

If you have PostgreSQL installed locally:

```bash
# Create test database
createdb -h localhost -p 5433 -U podforger podforger_test

# Or connect and create manually
psql -h localhost -p 5433 -U postgres
CREATE DATABASE podforger_test;
CREATE USER podforger WITH PASSWORD 'test';
GRANT ALL PRIVILEGES ON DATABASE podforger_test TO podforger;
```

### Step 3: Apply Database Migrations

Now apply migrations to the **test database** (port 5433):

```bash
# Set the test database URL
export TEST_DATABASE_URL="postgresql+asyncpg://podforger:test@localhost:5433/podforger_test"

# Apply migrations using the test database
cd backend
TEST_DATABASE_URL="postgresql+asyncpg://podforger:test@localhost:5433/podforger_test" \
  ../backend/.venv/bin/alembic upgrade head

# Go back to project root
cd ..
```

**Expected output**:
```
INFO  [alembic.runtime.migration] Running upgrade ... -> ...
```

### Step 4: Verify Setup

```bash
# Validate that everything is ready
make test-validate
```

**Expected output**:
```
✓ Database connection successful
✓ All migrations applied
✓ All 18 tables exist
✓ Infrastructure Ready
```

### Step 5: Run Tests

```bash
# Run unit tests (this generates the JSON report)
make test-unit

# Generate dashboard from the test results
make dashboard
```

**Expected output**:
```
✓ Dashboard: file:///path/to/tests/output/dashboards/test-dashboard.html
```

## Quick Checklist

Before running tests, verify:

- [ ] Virtual environment exists: `ls backend/.venv/bin/python`
- [ ] Dependencies installed: `backend/.venv/bin/pip list | grep pytest-json-report`
- [ ] Test database running: `pg_isready -h localhost -p 5433`
- [ ] Migrations applied: `make test-validate` shows all green checkmarks
- [ ] Environment variables: `export TEST_DATABASE_URL=postgresql+asyncpg://podforger:test@localhost:5433/podforger_test`

## Troubleshooting

### "Connection refused" on port 5433

**Problem**: Database is not running on port 5433.

**Solution**:
```bash
# Start the database container
docker compose up -d postgres

# OR if using local postgres, make sure it's listening on port 5433
# Check: psql -h localhost -p 5433 -U podforger -d podforger_test
```

### "No migrations applied"

**Problem**: Migrations were applied to wrong database (port 5432 instead of 5433).

**Solution**: Re-apply migrations with explicit test database URL (see Step 3 above).

### Tests run but no JSON report generated

**Problem**: Missing pytest-json-report plugin.

**Solution**:
```bash
# Reinstall test dependencies
backend/.venv/bin/pip install -r backend/requirements-test.txt
backend/.venv/bin/pip install -r tests/requirements.txt
```

### "Import errors" when running tests

**Problem**: Using wrong Python interpreter (system instead of venv).

**Solution**:
```bash
# Always use the venv python
backend/.venv/bin/pytest backend/tests/unit/

# OR activate venv first
source backend/.venv/bin/activate
pytest backend/tests/unit/
```

## Database Port Reference

| Database | Port | Purpose |
|----------|------|---------|
| `podforger` | 5432 | Main development database |
| `podforger_test` | 5433 | **Test database** (isolated) |

**Important**: Tests use port **5433** to avoid interfering with your development database.

## Summary

1. `make install` → Creates venv and installs dependencies
2. Start database on port 5433
3. Apply migrations to test database: `TEST_DATABASE_URL=... alembic upgrade head`
4. `make test-validate` → Verify setup
5. `make test-unit` → Run tests and generate JSON report
6. `make dashboard` → Generate visual dashboard

After this setup, you can run `make test-unit` anytime and it will work correctly.
