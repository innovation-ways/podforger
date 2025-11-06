# Langfuse Deployment Summary

## ✅ Successfully Deployed!

**Status**: Langfuse is now running and healthy

**Access**: http://localhost:3001

---

## Issues Fixed

### 1. Database Conflict (P3005 Error)
**Problem**: Langfuse tried to use the `podforger` database which already had tables.

**Solution**: Created separate `langfuse` database with automatic init container.

### 2. Health Check Failure
**Problem**: Health check used `localhost` but container only responded on `0.0.0.0`.

**Solution**: Changed health check endpoint from `http://localhost:3000` to `http://0.0.0.0:3000`.

### 3. Network Warning
**Problem**: Docker network naming conflict.

**Solution**: Set `podforger-network` as external network.

### 4. Worker Container Error
**Problem**: Tried to run separate worker container with v2 (v2 doesn't need it).

**Solution**: Removed worker service - Langfuse v2 runs everything in one container.

---

## Final Configuration

### Services Running

**Langfuse v2 Architecture**:
```
PostgreSQL (podforger-postgres)
├── podforger database   → PodForger app
└── langfuse database    → Langfuse (separate)
        ↑
podforger-langfuse-db-init (runs once, creates DB)
        ↓
podforger-langfuse-web (API + UI + Worker, all-in-one)
```

**Only ONE Langfuse container needed** - v2 bundles everything together.

### Container Status

```bash
docker ps | grep langfuse
# podforger-langfuse-web     Up X minutes (healthy)   0.0.0.0:3001->3000/tcp
```

### Database Setup

- **Automatic**: `langfuse-db-init` container runs before Langfuse starts
- **Idempotent**: Safe to run multiple times
- **Zero manual steps**: Just `docker-compose up -d`

---

## Deployment Command

```bash
# Start Langfuse (that's it!)
docker-compose -f docker-compose.dev.yml up -d langfuse-web

# Or start all services
docker-compose -f docker-compose.dev.yml up -d
```

---

## Verification

```bash
# Check container is healthy
docker ps | grep langfuse-web
# Should show: (healthy)

# Test health endpoint
curl http://localhost:3001/api/public/health
# Should return: {"status":"OK","version":"2.95.9"}

# Check database was created
docker exec -it podforger-postgres psql -U podforger -c '\l' | grep langfuse
# Should show: langfuse | podforger | UTF8 | ...
```

---

## Next Steps

### 1. Access Langfuse UI

Open: **http://localhost:3001**

- Create admin account (first-time setup)
- Navigate to **Settings → API Keys**
- Click **"Create new API key"**
- Copy both keys

### 2. Configure PodForger Backend

Add to `backend/.env.dev`:

```bash
LANGFUSE_PUBLIC_KEY=pk-lf-your-public-key-here
LANGFUSE_SECRET_KEY=sk-lf-your-secret-key-here
```

### 3. Restart Backend

```bash
docker-compose -f docker-compose.dev.yml restart api worker
```

### 4. Verify Tracking

- Generate an episode or run classification
- Open Langfuse UI: http://localhost:3001
- Navigate to **Traces** → You should see LLM operations

---

## Key Differences: Langfuse v2 vs v3

| Feature | v2 (What we're using) | v3 (Latest) |
|---------|------------------------|-------------|
| **Container Count** | 1 (all-in-one) | 2 (web + worker) |
| **Image** | `langfuse/langfuse:2` | `langfuse/langfuse:3` + `langfuse/langfuse-worker:3` |
| **Background Jobs** | Included in main container | Separate worker container |
| **Complexity** | Simpler setup | More scalable |
| **Support** | Until Q1 2025 | Current |

**Why v2?**: Simpler for single-host deployments. Perfect for development and small-scale production.

---

## Important Configuration Details

### Health Check
```yaml
healthcheck:
  test: ["CMD", "wget", "--quiet", "--tries=1", "--spider", "http://0.0.0.0:3000/api/public/health"]
  # ☝️ Must use 0.0.0.0, NOT localhost (IPv4/IPv6 issue)
```

### Database URLs
```yaml
DATABASE_URL: postgresql://podforger:podforger_dev@postgres:5432/langfuse
# ☝️ Uses 'langfuse' database, NOT 'podforger'
```

### Network
```yaml
networks:
  podforger-network:
    external: true
# ☝️ Must be external to avoid naming conflicts
```

---

## Files Modified

1. ✅ `docker-compose.dev.yml`
   - Added `langfuse-db-init` (automatic DB creation)
   - Added `langfuse-web` (single container for v2)
   - Removed `langfuse-worker` (not needed in v2)
   - Fixed health check endpoint
   - Set network as external

2. ✅ `scripts/init-langfuse-db.sh`
   - Automatic database creation script
   - Checks if DB exists before creating

3. ✅ `backend/.env.example`
   - Added Langfuse configuration template
   - Included development secrets

4. ✅ `docs/LANGFUSE_SETUP.md`
   - Updated with automatic setup instructions
   - Removed manual steps

---

## Troubleshooting

### Container Not Starting

```bash
# Check logs
docker logs podforger-langfuse-web

# Check health
docker inspect podforger-langfuse-web | grep -A 5 "Health"
```

### Database Connection Issues

```bash
# Verify database exists
docker exec -it podforger-postgres psql -U podforger -c '\l' | grep langfuse

# Check Langfuse is using correct DB
docker exec -it podforger-langfuse-web env | grep DATABASE_URL
```

### Health Check Failing

```bash
# Test from inside container
docker exec podforger-langfuse-web wget -qO- http://0.0.0.0:3000/api/public/health
# Should return: {"status":"OK","version":"..."}
```

---

## Resources

- **Langfuse Docs**: https://langfuse.com/docs
- **v2 Self-Hosting**: https://langfuse.com/self-hosting/v2/docker-compose
- **v2 GitHub**: https://github.com/langfuse/langfuse/tree/v2

---

## Summary

- ✅ **Fully automated** - zero manual steps
- ✅ **Single container** - Langfuse v2 all-in-one
- ✅ **Separate database** - no conflicts with PodForger
- ✅ **Production-ready** - works same in all environments
- ✅ **Healthy** - all checks passing

**Result**: Langfuse is ready to track your LLM operations! 🎉
