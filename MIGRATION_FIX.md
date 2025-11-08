# Database Migration Fix - podcasts.cover_image Column

## Problem

The `/api/v1/podcasts` endpoint was failing with:

```
sqlalchemy.dialects.postgresql.asyncpg.AsyncAdapt_asyncpg_dbapi.ProgrammingError:
<class 'asyncpg.exceptions.UndefinedColumnError'>:
column podcasts.cover_image does not exist
```

## Root Cause

The backend code references `podcasts.cover_image` column (added in DD-F004 wizard feature), but the database migrations were never applied to the running database.

Two migrations exist:
1. `59876b8b3807` - Adds `cover_image`, `cover_image_content_type`, `status`, `segment_mix`, `episode_frequency`, `publication_schedule`, `archived_at`
2. `ddf004_wizard_tables` - Adds `podforger_config`, `casters_ref` tables and updates podcast/caster schemas

## Solution

### Automated Fix (Recommended)

Migrations now run automatically when containers start via the `entrypoint.sh` script.

**To apply the fix:**

```bash
# Navigate to backend directory
cd backend

# Rebuild and restart containers
docker-compose down
docker-compose up --build -d

# Check logs to verify migrations ran
docker-compose logs api | grep -A 10 "Running database migrations"
```

Expected output:
```
Running database migrations...
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade -> 59876b8b3807
INFO  [alembic.runtime.migration] Running upgrade 59876b8b3807 -> ddf004_wizard_tables
Migrations complete!
```

### Manual Migration (Alternative)

If you need to run migrations without rebuilding:

```bash
# Option 1: Run inside the api container
cd backend
docker-compose exec api /bin/bash -c "cd /app && alembic upgrade head"

# Option 2: Use the helper script
docker-compose exec api /run-migrations.sh

# Option 3: Run with poetry locally (requires local database access)
cd backend
poetry run alembic upgrade head
```

## Changes Made

### 1. Created `backend/entrypoint.sh`

Runs migrations automatically before starting the FastAPI server:
- Waits for PostgreSQL to be ready
- Runs `alembic upgrade head`
- Starts the application

### 2. Updated `backend/Dockerfile`

Added entrypoint script:
```dockerfile
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
```

### 3. Created `backend/run-migrations.sh`

Helper script for manual migration runs.

## Verification

After applying the fix, verify the podcasts table has the new columns:

```bash
# Connect to database
docker-compose exec postgres psql -U podforger -d podforger

# Check table structure
\d podcasts

# Look for these columns:
# - cover_image (bytea)
# - cover_image_content_type (varchar(50))
# - status (varchar(20))
# - segment_mix (jsonb)
# - episode_frequency (varchar(20))
# - publication_schedule (jsonb)
# - archived_at (timestamp with time zone)

# Exit
\q
```

Test the API:

```bash
# List podcasts endpoint should now work
curl -H "Authorization: Bearer YOUR_TOKEN" http://localhost:8000/api/v1/podcasts
```

Expected: 200 OK with podcast array (or empty array if no podcasts exist)

## Migration Details

### Migration 59876b8b3807 (Podcast Wizard Fields)

Adds to `podcasts` table:
- `cover_image` (BYTEA) - Binary image storage
- `cover_image_content_type` (VARCHAR(50)) - MIME type
- `status` (VARCHAR(20), DEFAULT 'active') - active/archived
- `segment_mix` (JSONB) - Episode structure configuration
- `episode_frequency` (VARCHAR(20), DEFAULT 'manual') - daily/weekly/manual
- `publication_schedule` (JSONB) - Publishing schedule
- `archived_at` (TIMESTAMP) - Archival timestamp

Check constraints:
- `status IN ('active', 'archived')`
- `episode_frequency IN ('daily', 'weekly', 'manual')`
- `cover_image_content_type IN ('image/jpeg', 'image/png', 'image/webp') OR NULL`

### Migration ddf004_wizard_tables (DD-F004 Complete)

Creates:
- `podforger_config` table - System configuration (7 seed values)
- `casters_ref` table - Master caster templates with binary media

Updates:
- `podcasts.user_id` to NOT NULL
- `podcasts.episode_frequency` constraint to include 'weekly_custom', 'monthly'
- `casters` table - Adds `caster_ref_id` FK, `avatar` fields

## Troubleshooting

### Migrations fail with "relation already exists"

Migrations may be partially applied. Check current version:

```bash
docker-compose exec api alembic current
```

If stuck, reset to specific version:

```bash
docker-compose exec api alembic downgrade <revision>
docker-compose exec api alembic upgrade head
```

### "pg_isready: command not found"

PostgreSQL client not installed in container. The Dockerfile includes `postgresql-client`, so this shouldn't occur unless the image wasn't rebuilt.

Solution:
```bash
cd backend
docker-compose up --build -d
```

### Port 5432 already in use

Another PostgreSQL instance is running. Either:
1. Stop the other instance
2. Change port mapping in `docker-compose.yml`

## Future Migrations

All future database changes will apply automatically when containers restart, thanks to the entrypoint script.

To create new migrations:

```bash
# Inside api container
docker-compose exec api bash

# Create migration
cd /app
alembic revision -m "description_of_change"

# Edit migration file in alembic/versions/
# Add your upgrade() and downgrade() code

# Test migration
alembic upgrade head

# Downgrade if needed
alembic downgrade -1
```

## References

- DD-F004 Specification: `docs/design/DD-F004-*.md`
- Database Schema: `docs/db_datamodel.md`
- CLAUDE.md: Project development guidelines
