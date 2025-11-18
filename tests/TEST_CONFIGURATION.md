# Test Configuration Guide

This document explains how test configuration is isolated from development configuration in PodForger.

## Overview

PodForger uses **separate configuration systems** for development and testing to ensure:
- Tests never modify development data
- Test database is isolated on a different port
- Configuration is centralized and maintainable
- Easy switching between test and dev environments

## Configuration Architecture

### Development Configuration
- **Location**: `backend/app/core/config.py`
- **Environment File**: `.env.dev`
- **Database**: `localhost:5432` (port 5432)
- **Usage**: Application runtime, development server

### Test Configuration
- **Location**: `tests/config/settings.py`
- **Environment File**: `.env.test` (optional)
- **Database**: `localhost:5433` (port 5433 - **separate database!**)
- **Usage**: All test infrastructure, pytest, database manager

## Configuration Flow

### Backend Tests (`backend/tests/`)

```python
# backend/tests/conftest.py

# 1. Import centralized test config FIRST
from config.settings import get_database_url
TEST_DATABASE_URL = get_database_url()

# 2. Override environment variable BEFORE importing app code
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

# 3. NOW safe to import app code - it will use test database
from app.core.database import Base
from app.models import *
```

**Why this works:**
- `app.core.config.Settings` reads from `DATABASE_URL` environment variable
- By setting it before import, app code automatically uses test database
- No dev configuration contamination

### Test Infrastructure (`tests/`)

```python
# tests/infrastructure/database_manager.py

# Always uses test configuration
from tests.config.settings import get_database_url

db_manager = TestDatabaseManager(
    database_url=get_database_url()  # ← Test DB URL
)

# When running alembic, override environment
env = os.environ.copy()
env['DATABASE_URL'] = self.database_url  # ← Force test DB
subprocess.run(["alembic", "upgrade", "head"], env=env)
```

## Environment Variables

### For Tests (`.env.test`)

```bash
# Test Database (REQUIRED)
TEST_DATABASE_URL=postgresql+asyncpg://podforger:test@localhost:5433/podforger_test

# Test Infrastructure Settings (optional - have defaults)
TEST_REQUIRE_DB_VALIDATION=true
TEST_DB_CONNECTION_TIMEOUT=10
TEST_MIGRATION_TIMEOUT=120
TEST_PARALLEL_WORKERS=4
TEST_COVERAGE_THRESHOLD=80

# Security (test-only values)
SECRET_KEY=test-secret-key-do-not-use-in-production-12345
```

### For Development (`.env.dev`)

```bash
# Development Database
DATABASE_URL=postgresql+asyncpg://podforger:podforger_dev@localhost:5432/podforger

# Application settings
APP_NAME=PodForger
ENVIRONMENT=development
DEBUG=true

# External Services
OLLAMA_URL=http://iw-dev-01:11434
AUDIO_API_URL=http://localhost:5055
```

## Database Isolation

### Port Separation
- **Dev DB**: Port 5432 (`podforger` database)
- **Test DB**: Port 5433 (`podforger_test` database)

### Docker Compose Setup
```yaml
# docker-compose.dev.yml
services:
  postgres:
    ports:
      - "5432:5432"  # Dev database

  postgres-test:
    ports:
      - "5433:5432"  # Test database (different port!)
    environment:
      POSTGRES_PASSWORD: test
      POSTGRES_DB: podforger_test
```

## Configuration Loading Priority

### Test Settings (`tests/config/settings.py`)

```python
class TestSettings(BaseSettings):
    TEST_DATABASE_URL: str = "postgresql+asyncpg://..."

    class Config:
        env_file = ".env.test"
        env_prefix = "TEST_"  # ← Reads TEST_* variables
```

**Priority (highest to lowest):**
1. Environment variable `TEST_DATABASE_URL`
2. `.env.test` file value
3. Default value in `TestSettings`

### Application Settings (`backend/app/core/config.py`)

```python
class Settings(BaseSettings):
    DATABASE_URL: str

    model_config = SettingsConfigDict(
        env_file=".env.dev",
        env_file_encoding="utf-8",
    )
```

**Priority (highest to lowest):**
1. Environment variable `DATABASE_URL` ← **Set by test fixtures!**
2. `.env.dev` file value
3. No default (required field)

## Critical Files

### Test Configuration
- `tests/config/settings.py` - Centralized test settings
- `.env.test` - Test environment variables (optional)
- `backend/tests/conftest.py` - Pytest fixtures that override DATABASE_URL

### Test Infrastructure
- `tests/infrastructure/database_manager.py` - Database operations
- `tests/cli/commands/db.py` - Database CLI commands
- `podtest` - Test CLI wrapper script

### Development Configuration
- `backend/app/core/config.py` - Application settings
- `.env.dev` - Development environment variables
- `backend/alembic/env.py` - Alembic migration config

## Common Issues and Solutions

### Issue: Migrations run against dev database

**Symptom**: `podtest db rebuild` creates tables in dev database instead of test database

**Cause**: `alembic` reads `DATABASE_URL` from app config

**Solution**: Already fixed in `database_manager.py`:
```python
env = os.environ.copy()
env['DATABASE_URL'] = self.database_url  # Force test DB
subprocess.run(["alembic", "..."], env=env)
```

### Issue: Tests modify development data

**Symptom**: Test data appears in dev database

**Cause**: `DATABASE_URL` not overridden before importing app code

**Solution**: Check `backend/tests/conftest.py` line 30:
```python
os.environ["DATABASE_URL"] = TEST_DATABASE_URL  # MUST be before imports
```

### Issue: Cannot connect to test database

**Symptom**: `[Errno 111] Connect call failed ('127.0.0.1', 5433)`

**Cause**: Test database not running

**Solution**:
```bash
# Start test database
docker-compose up -d postgres-test

# Or rebuild test database
make test-db-rebuild
```

### Issue: Wrong configuration loaded

**Symptom**: Tests use dev URLs/settings

**Cause**: Importing from wrong config module

**Solution**: Always use test config in test code:
```python
# ✅ CORRECT
from tests.config.settings import get_database_url

# ❌ WRONG - Don't import dev config in tests!
from app.core.config import settings
```

## Verification

### Check Configuration Isolation

```bash
# 1. Verify test database manager uses test DB
python3 -c "
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd() / 'tests'))
from config.settings import get_database_url
print(f'Test DB: {get_database_url()}')
"

# 2. Verify dev config uses dev DB
python3 -c "
import sys
sys.path.insert(0, 'backend')
import os
os.environ.pop('DATABASE_URL', None)  # Clear override
from app.core.config import settings
print(f'Dev DB: {settings.DATABASE_URL}')
"
```

**Expected Output:**
```
Test DB: postgresql+asyncpg://podforger:test@localhost:5433/podforger_test
Dev DB: postgresql+asyncpg://podforger:podforger_dev@localhost:5432/podforger
```

### Check Database Isolation

```bash
# Test database status
./podtest db status

# Should show port 5433, not 5432
# ✓ Database connection successful
# ✓ Migrations up to date
# ✓ All 18 tables exist
```

## Best Practices

### DO ✅
- Use `tests.config.settings` for test configuration
- Set `DATABASE_URL` in `conftest.py` before app imports
- Use separate ports for dev (5432) and test (5433) databases
- Pass custom `env` dict when running alembic in tests
- Keep test and dev configs in separate files

### DON'T ❌
- Import `app.core.config` directly in test infrastructure code
- Hardcode database URLs in test files (use centralized config)
- Share databases between dev and test environments
- Modify `.env.dev` for test configuration
- Run migrations without setting `DATABASE_URL` environment variable

## Testing the Setup

Run these commands to verify configuration is correct:

```bash
# 1. Start test database
docker-compose up -d postgres-test

# 2. Rebuild test database
make test-db-rebuild

# 3. Verify 18 tables created
./podtest db status

# 4. Run unit tests (should use test DB)
pytest backend/tests/unit

# 5. Run integration tests (should use test DB)
pytest backend/tests/integration

# 6. Verify dev database unchanged
psql -h localhost -p 5432 -U podforger -d podforger -c "\dt"
```

## Summary

**Key Principle**: Test configuration is **completely isolated** from development configuration through:

1. **Separate config modules**: `tests/config/settings.py` vs `backend/app/core/config.py`
2. **Environment variable override**: `os.environ["DATABASE_URL"]` set before imports
3. **Different database ports**: 5433 (test) vs 5432 (dev)
4. **Explicit environment passing**: `subprocess.run(..., env=custom_env)`

This ensures **zero risk** of test operations affecting development data or configuration.
