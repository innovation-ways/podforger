# Langfuse Setup Guide

**Last Updated**: 2025-11-06
**Status**: Ready for deployment

---

## Overview

Langfuse is now configured as a dedicated containerized service for LLM observability in PodForger. This guide covers deployment, configuration, and usage.

### Architecture

```
┌─────────────────────────────────────────────────────────┐
│  PODFORGER APPLICATION                                  │
├─────────────────────────────────────────────────────────┤
│  ┌──────────────┐         ┌──────────────┐            │
│  │  FastAPI     │────────▶│  Langfuse    │            │
│  │  (API)       │ Track   │  Python SDK  │            │
│  └──────────────┘         └──────┬───────┘            │
│  ┌──────────────┐                │                     │
│  │  Worker      │────────────────┘                     │
│  │  (Tasks)     │ Track                                │
│  └──────────────┘                                       │
└─────────────────────────────────────────────────────────┘
                         │
                         │ HTTP API
                         ▼
┌─────────────────────────────────────────────────────────┐
│  LANGFUSE CONTAINERS (Port 3001)                       │
├─────────────────────────────────────────────────────────┤
│  ┌──────────────┐         ┌──────────────┐            │
│  │  langfuse-   │◀────────┤  PostgreSQL  │            │
│  │  web         │  Read   │  (Shared DB) │            │
│  └──────────────┘         └──────────────┘            │
│  ┌──────────────┐                                      │
│  │  langfuse-   │                                      │
│  │  worker      │                                      │
│  └──────────────┘                                      │
└─────────────────────────────────────────────────────────┘
```

### Key Features

- **Containerized Deployment**: Two containers (web + worker) in docker-compose.dev.yml
- **Shared Database**: Uses existing PostgreSQL container (no additional database needed)
- **Port 3001**: Web UI and API accessible at http://localhost:3001
- **Auto-generated Secrets**: Development secrets included (regenerate for production)
- **Health Checks**: Proper health monitoring and dependencies

---

## Deployment

### 1. Start Langfuse Services (Fully Automated)

**No manual steps required!** The database is created automatically.

```bash
# Start only Langfuse services (if other services are already running)
docker-compose -f docker-compose.dev.yml up -d langfuse-web langfuse-worker

# Or start all services including Langfuse
docker-compose -f docker-compose.dev.yml up -d
```

**What happens automatically:**
1. ✅ **langfuse-db-init** container runs first
2. ✅ Checks if `langfuse` database exists
3. ✅ Creates it if missing (safe if already exists)
4. ✅ **langfuse-web** starts after database is ready
5. ✅ **langfuse-worker** starts after web is ready

**Monitor the automatic setup:**
```bash
# Watch init container (should complete in seconds)
docker logs -f podforger-langfuse-db-init

# Expected output:
# ✅ PostgreSQL is ready
# 📝 Creating Langfuse database...
# ✅ Langfuse database created successfully
# 🎉 Database initialization complete
```

### 2. Wait for Services to Initialize

Langfuse requires 2-3 minutes to initialize on first start. It will:
- Create database tables in the dedicated `langfuse` database
- Initialize NextAuth configuration
- Start the web server and worker

**Monitor startup logs**:

```bash
# Watch Langfuse web container logs
docker logs -f podforger-langfuse-web

# Watch Langfuse worker container logs
docker logs -f podforger-langfuse-worker

# Or use Dozzle (visual log viewer)
open http://localhost:8888
```

**Expected logs** (langfuse-web):
```
[timestamp] INFO: Database connection successful
[timestamp] INFO: Running database migrations...
[timestamp] INFO: Migrations complete
[timestamp] INFO: Server starting on 0.0.0.0:3000
[timestamp] INFO: Ready
```

### 3. Verify Deployment

```bash
# Check container status
docker ps | grep langfuse

# Expected output:
# podforger-langfuse-web     Up X minutes (healthy)
# podforger-langfuse-worker  Up X minutes (healthy)

# Test health endpoint
curl http://localhost:3001/api/public/health

# Expected output:
# {"status":"OK"}
```

### 4. Access Langfuse UI

Open in browser: **http://localhost:3001**

**First-time setup**:
1. You'll see the Langfuse welcome screen
2. Click "Sign up" to create the first admin account
3. Enter email and password (local account, no external auth)
4. You'll be logged in to the Langfuse dashboard

---

## Configuration

### Environment Variables

All configuration is in `docker-compose.dev.yml` and `backend/.env.example`.

**Key variables**:

```bash
# Langfuse Web UI URL (for browser access)
LANGFUSE_URL=http://localhost:3001

# API Keys (get these from Langfuse UI after setup)
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...

# Security Keys (auto-generated for development)
LANGFUSE_NEXTAUTH_SECRET=0af9eb7c424063c1be6b18f6ff501c0635d97015bd553aa560a05d8052a99c36
LANGFUSE_SALT=cb855e66e89993bb8ece93fd42e1227c86ce55b2e3eefb97b1fd7ae905494ad9
LANGFUSE_ENCRYPTION_KEY=61b74f99f603f9dd945a53f4d8e8ab725962a7321c1031f08d24a5c496dfb44a
```

**⚠️ IMPORTANT FOR PRODUCTION**:
Generate new secrets for production deployments:
```bash
# Generate NEXTAUTH_SECRET
openssl rand -hex 32

# Generate SALT
openssl rand -hex 32

# Generate ENCRYPTION_KEY
openssl rand -hex 32
```

### Getting API Keys

After creating your Langfuse account:

1. Go to **Settings** → **API Keys** in the Langfuse UI
2. Click **"Create new API key"**
3. Give it a name (e.g., "PodForger Development")
4. Copy the **Public Key** (pk-lf-...) and **Secret Key** (sk-lf-...)
5. Add them to `backend/.env.dev`:

```bash
LANGFUSE_PUBLIC_KEY=pk-lf-1234567890abcdef
LANGFUSE_SECRET_KEY=sk-lf-0987654321fedcba
```

6. Restart backend services to use the new keys:

```bash
docker-compose -f docker-compose.dev.yml restart api worker
```

---

## Usage

### Viewing LLM Traces

Once API keys are configured, Langfuse will automatically track all LLM calls:

1. **Open Langfuse UI**: http://localhost:3001
2. **Navigate to "Traces"** in the sidebar
3. You'll see traces for:
   - Topic generation
   - Article classification
   - Script generation
   - Any other LLM operations

### Trace Details

Click on any trace to see:
- **Timeline**: Visual timeline of LLM operations
- **Input/Output**: Complete prompts and responses
- **Token Usage**: Input/output token counts
- **Cost**: Calculated LLM costs (if configured)
- **Metadata**: Episode ID, podcast ID, operation type

### Cost Analysis

1. **Go to "Analytics"** in the sidebar
2. View:
   - Token usage over time
   - Cost breakdown by operation
   - Cost per podcast/episode
   - Model usage distribution

### Prompt Management

1. **Go to "Prompts"** in the sidebar
2. Create prompt templates
3. Version control for prompts
4. A/B testing different prompts

---

## Troubleshooting

### Container Won't Start

**Check logs**:
```bash
docker logs podforger-langfuse-web
```

**Common issues**:

1. **Database connection failed**
   - Ensure PostgreSQL container is running: `docker ps | grep postgres`
   - Check DATABASE_URL is correct in docker-compose.dev.yml

2. **Port 3001 already in use**
   - Check what's using the port: `lsof -i :3001` (macOS/Linux) or `netstat -ano | findstr :3001` (Windows)
   - Stop the conflicting process or change Langfuse port in docker-compose.dev.yml

3. **Health check failing**
   - Wait 2-3 minutes for initialization
   - Check if migrations completed: `docker logs podforger-langfuse-web | grep migration`

### Can't Access UI

1. **Verify container is running**:
   ```bash
   docker ps | grep langfuse-web
   ```

2. **Check port mapping**:
   ```bash
   docker port podforger-langfuse-web
   # Should show: 3000/tcp -> 0.0.0.0:3001
   ```

3. **Test health endpoint**:
   ```bash
   curl http://localhost:3001/api/public/health
   ```

4. **Check firewall/WSL2** (Windows):
   - WSL2 may require port forwarding
   - Try accessing via WSL2 IP: `http://$(hostname -I | awk '{print $1}'):3001`

### No Traces Appearing

1. **Verify API keys are configured**:
   - Check `backend/.env.dev` has LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY
   - Keys must start with `pk-lf-` and `sk-lf-`

2. **Restart backend services**:
   ```bash
   docker-compose -f docker-compose.dev.yml restart api worker
   ```

3. **Check backend logs**:
   ```bash
   docker logs podforger-api | grep langfuse
   # Should see: "Langfuse client initialized"
   ```

4. **Trigger an LLM operation**:
   - Generate an episode or run classification
   - Check Langfuse UI for new traces

### Worker Not Processing

**Check worker logs**:
```bash
docker logs podforger-langfuse-worker
```

**Verify worker is running**:
```bash
docker ps | grep langfuse-worker
# Should show: Up X minutes (healthy)
```

---

## Maintenance

### Viewing Logs

**Real-time logs** (Dozzle):
```bash
# Open Dozzle UI
open http://localhost:8888

# Search for: langfuse
```

**Command-line logs**:
```bash
# Follow logs
docker logs -f podforger-langfuse-web
docker logs -f podforger-langfuse-worker

# Last 100 lines
docker logs --tail=100 podforger-langfuse-web

# Search for errors
docker logs podforger-langfuse-web 2>&1 | grep -i error
```

### Restarting Services

```bash
# Restart Langfuse services only
docker-compose -f docker-compose.dev.yml restart langfuse-web langfuse-worker

# Stop and start (clears logs)
docker-compose -f docker-compose.dev.yml stop langfuse-web langfuse-worker
docker-compose -f docker-compose.dev.yml up -d langfuse-web langfuse-worker
```

### Updating Langfuse

```bash
# Pull latest Langfuse v2 image
docker pull langfuse/langfuse:2

# Recreate containers with new image
docker-compose -f docker-compose.dev.yml up -d --force-recreate langfuse-web langfuse-worker
```

### Database Cleanup

Langfuse stores data in the shared PostgreSQL database. To clean up:

```bash
# Connect to PostgreSQL
docker exec -it podforger-postgres psql -U podforger -d podforger

# List Langfuse tables
\dt *langfuse*

# Drop all Langfuse data (CAUTION: This deletes all traces!)
DROP SCHEMA langfuse CASCADE;

# Restart Langfuse to recreate schema
docker-compose -f docker-compose.dev.yml restart langfuse-web
```

---

## Production Considerations

### Security

1. **Generate new secrets** (NEVER use development secrets in production):
   ```bash
   export LANGFUSE_NEXTAUTH_SECRET=$(openssl rand -hex 32)
   export LANGFUSE_SALT=$(openssl rand -hex 32)
   export LANGFUSE_ENCRYPTION_KEY=$(openssl rand -hex 32)
   ```

2. **Enable HTTPS** (use reverse proxy like nginx or Traefik)

3. **Restrict API key access** (create separate keys per environment)

4. **Enable authentication** (SSO with OAuth providers)

### Scaling

For high-traffic production environments:

1. **Increase resources** in docker-compose.yml:
   ```yaml
   langfuse-web:
     deploy:
       resources:
         limits:
           cpus: '2'
           memory: 4G
   ```

2. **Use external PostgreSQL** (managed database like RDS)

3. **Consider Kubernetes** (for high availability):
   - Helm chart: https://github.com/langfuse/langfuse-k8s
   - Multiple web replicas
   - Horizontal pod autoscaling

4. **Add Redis cache** (optional, for better performance):
   - See Langfuse docs: https://langfuse.com/self-hosting/configuration/redis

### Monitoring

1. **Add Prometheus metrics** (Langfuse exposes metrics at `/api/public/metrics`)

2. **Set up alerts** for:
   - High error rates
   - Worker job failures
   - Database connection issues

3. **Configure backups** for Langfuse tables in PostgreSQL

---

## Resources

- **Langfuse Docs**: https://langfuse.com/docs
- **Self-Hosting Guide**: https://langfuse.com/self-hosting
- **Docker Compose Deployment**: https://langfuse.com/self-hosting/deployment/docker-compose
- **API Reference**: https://langfuse.com/docs/api
- **Python SDK**: https://langfuse.com/docs/sdk/python

---

## Quick Reference

### URLs
- **Langfuse UI**: http://localhost:3001
- **Langfuse API**: http://localhost:3001/api
- **Dozzle (Logs)**: http://localhost:8888

### Container Names
- `podforger-langfuse-web` - Web UI and API
- `podforger-langfuse-worker` - Background task processor

### Key Commands
```bash
# Start
docker-compose -f docker-compose.dev.yml up -d langfuse-web langfuse-worker

# Stop
docker-compose -f docker-compose.dev.yml stop langfuse-web langfuse-worker

# Logs
docker logs -f podforger-langfuse-web

# Restart
docker-compose -f docker-compose.dev.yml restart langfuse-web langfuse-worker

# Health check
curl http://localhost:3001/api/public/health
```
