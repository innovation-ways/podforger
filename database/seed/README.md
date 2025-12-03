# PodForger Database Seeds

Database seed data for PodForger development and testing environments.

## Quick Start

```bash
# After running migrations, seed the database:
cd database/seed

# Run core seeds only (required for system to function)
./run_seeds.sh

# Run all seeds including demo data
./run_seeds.sh --all
```

## Seed Categories

### Core Seeds (001-099) - Required

These seeds are **required** for the system to function properly:

| File | Purpose |
|------|---------|
| `001_llm_configurations.sql` | LLM model configurations (Ollama, OpenAI) |
| `001a_content_areas.sql` | Content area categories (required before casters) |
| `002_casters_reference.sql` | Global caster voice templates (19 voices) |
| `003_prompt_templates.sql` | LLM prompt templates (DD-18) |
| `004_scheduled_tasks.sql` | Background task schedules |
| `005_episode_status_mappings.sql` | Episode status display mappings (F056) |
| `006_subscription_tiers.sql` | Subscription plans (Free/Pro) and tier feature gates |

### Demo Seeds (100+) - Optional

These seeds create **sample data** for development/testing:

| File | Purpose |
|------|---------|
| `100_demo_user.sql` | Demo user accounts |
| `101_demo_podcast.sql` | Sample podcast with casters and RSS sources |

## Usage

### Using the Runner Script

The script automatically reads database credentials from the project root `.env` file.

```bash
# Make script executable (first time only)
chmod +x run_seeds.sh

# Run core seeds only (production-safe)
./run_seeds.sh

# Run all seeds (development)
./run_seeds.sh --all

# Run demo seeds only
./run_seeds.sh --demo

# Run specific seed file
./run_seeds.sh --file 001

# Use custom .env file
./run_seeds.sh --env /path/to/custom/.env --all
```

### Configuration

The script reads from `../../.env` (project root) by default:

```env
# Expected variables in .env
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=podforger
POSTGRES_USER=podforger
POSTGRES_PASSWORD=your_password
```

### Environment Variable Override

Environment variables take precedence over `.env` file:

```bash
# Override specific values
POSTGRES_DB=podforger_test ./run_seeds.sh --all

# Or use standard PG* variables
PGDATABASE=podforger_test ./run_seeds.sh --all
```

### Via Docker

```bash
# Run single seed file
docker exec -i podforger-postgres psql -U podforger < 001_llm_configurations.sql

# Run all seeds
for f in 0*.sql 1*.sql; do
    echo "Running $f..."
    docker exec -i podforger-postgres psql -U podforger < "$f"
done
```

### Via psql Directly

```bash
# Connect and run manually
psql -h localhost -U podforger -d podforger

# Then in psql:
\i 001_llm_configurations.sql
\i 002_casters_reference.sql
# ... etc
```

## Demo Credentials

After running demo seeds (`100_demo_user.sql`):

| Account | Email | Password |
|---------|-------|----------|
| Demo User | `demo@podforger.local` | `demo123` |
| Admin User | `admin@podforger.local` | `password` |

**WARNING**: Do not use demo seeds in production!

## Idempotency

All seed files are **idempotent** - safe to run multiple times:

- Core seeds use `ON CONFLICT DO NOTHING` or `ON CONFLICT DO UPDATE`
- Demo seeds use `ON CONFLICT DO NOTHING` and `WHERE NOT EXISTS` patterns
- Re-running seeds will not duplicate data or cause errors

## Adding New Seeds

1. **Naming Convention**: Use 3-digit prefix
   - `001-099`: Core/required seeds
   - `100-199`: Demo/optional seeds
   - `200-299`: Test fixtures (if needed)

2. **Template**:
```sql
-- ============================================================================
-- NNN_descriptive_name.sql - Brief Description
-- ============================================================================
-- Purpose: What this seed does
-- Idempotent: Yes (explain mechanism)
-- Dependencies: List any required seeds
-- ============================================================================

-- Your INSERT statements here with ON CONFLICT handling

-- ============================================================================
-- Verification Query
-- ============================================================================
SELECT count(*) FROM your_table;
```

3. **Make it idempotent**: Always use conflict handling:
```sql
-- Option 1: Skip duplicates
INSERT INTO table (...) VALUES (...)
ON CONFLICT (unique_column) DO NOTHING;

-- Option 2: Update on conflict
INSERT INTO table (...) VALUES (...)
ON CONFLICT (unique_column) DO UPDATE SET column = EXCLUDED.column;

-- Option 3: Check existence
INSERT INTO table (...)
SELECT ... WHERE NOT EXISTS (SELECT 1 FROM table WHERE ...);
```

## Seed Order

Seeds are executed in **alphabetical order** by filename. The numeric prefix ensures correct dependency order:

1. `001_*` - Base configurations (no dependencies)
2. `001a_*` - Content areas (depends on migrations only)
3. `002_*` - Reference data (casters_ref depends on content_areas)
4. `003_*` - Templates
5. `004_*` - Scheduled tasks
6. `005_*` - Status mappings
7. `006_*` - Subscription tiers (plans + features)
8. `100_*` - Demo users (depends on nothing)
9. `101_*` - Demo podcasts (depends on 100_*)

## Troubleshooting

### "relation does not exist"
Run Alembic migrations first:
```bash
cd backend
alembic upgrade head
```

### "permission denied"
Check database user permissions or run as superuser.

### "duplicate key value"
Seeds are idempotent - this shouldn't happen. Check for manual data that conflicts.

### psql not found
Install PostgreSQL client or use Docker method.

## Related Documentation

- `docs/db_datamodel.md` - Database schema reference
- `backend/alembic/` - Database migrations
- `CLAUDE.md` - Development guidelines
