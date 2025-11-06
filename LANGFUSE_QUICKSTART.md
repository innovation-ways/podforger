# Langfuse Quick Start

**Issue Fixed**: Langfuse now uses a **separate database** (`langfuse`) with **fully automated setup**.

## ✅ Zero Manual Steps Required

### Start Langfuse (That's It!)

```bash
# Just start Langfuse - database is created automatically!
docker-compose -f docker-compose.dev.yml up -d langfuse-web langfuse-worker
```

**What happens automatically:**
1. ✅ `langfuse-db-init` container runs first
2. ✅ Checks if `langfuse` database exists
3. ✅ Creates it if missing (idempotent - safe to run multiple times)
4. ✅ `langfuse-web` and `langfuse-worker` start automatically

### Monitor Startup (Optional)

```bash
# Watch logs
docker logs -f podforger-langfuse-web

# Look for: "Ready" message
```

### Access Langfuse

Open: **http://localhost:3001**

- Create your admin account
- Get API keys from Settings → API Keys

### Configure Backend

Add to `backend/.env.dev`:
```bash
LANGFUSE_PUBLIC_KEY=pk-lf-your-key-here
LANGFUSE_SECRET_KEY=sk-lf-your-key-here
```

Restart backend:
```bash
docker-compose -f docker-compose.dev.yml restart api worker
```

## What Changed

**Before** (WRONG):
```yaml
# Tried to use main podforger database
DATABASE_URL: postgresql://podforger:podforger_dev@postgres:5432/podforger
# ❌ Prisma complained: "database is not empty"
```

**After** (CORRECT):
```yaml
# Uses separate langfuse database
DATABASE_URL: postgresql://podforger:podforger_dev@postgres:5432/langfuse
# ✅ Clean database, no conflicts
```

## Database Architecture

```
PostgreSQL Container (podforger-postgres)
├── podforger database (PodForger application)
│   ├── podcasts
│   ├── episodes
│   ├── casters
│   └── ...
│
└── langfuse database (Langfuse observability)
    ├── traces
    ├── observations
    ├── prompts
    └── ...
```

## Troubleshooting

**Still getting P3005 error?**

1. Make sure the database was created:
   ```bash
   docker exec -it podforger-postgres psql -U podforger -c '\l' | grep langfuse
   ```

2. Check Langfuse is using the correct database:
   ```bash
   docker exec -it podforger-langfuse-web env | grep DATABASE_URL
   # Should show: DATABASE_URL=postgresql://podforger:podforger_dev@postgres:5432/langfuse
   ```

3. If still failing, clean start:
   ```bash
   # Drop and recreate langfuse database
   docker exec -it podforger-postgres psql -U podforger -c 'DROP DATABASE IF EXISTS langfuse;'
   docker exec -it podforger-postgres psql -U podforger -c 'CREATE DATABASE langfuse;'

   # Restart Langfuse
   docker-compose -f docker-compose.dev.yml restart langfuse-web langfuse-worker
   ```

## Full Documentation

See: `docs/LANGFUSE_SETUP.md` for complete setup guide and troubleshooting.
