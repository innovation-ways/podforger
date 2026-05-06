# PodForger Development Environment Setup

This guide explains the development environment architecture and how to run PodForger locally.

## 🏗️ Architecture Overview

### Development vs Production

The development environment mimics the production architecture to ensure dev-prod parity:

**Development (Docker Compose)**:
```
┌─────────────────────────────────────────────────────┐
│ podforger-network (Docker bridge)                  │
├─────────────────────────────────────────────────────┤
│                                                     │
│  ┌──────────────┐         ┌──────────────┐         │
│  │  Frontend    │◄───────►│   Backend    │         │
│  │  Next.js     │         │   FastAPI    │         │
│  │  :3000       │         │   :8000      │         │
│  └──────────────┘         └──────┬───────┘         │
│                                  │                 │
│                    ┌─────────────┴──────────┐      │
│                    │                        │      │
│                    ▼                        ▼      │
│            ┌──────────────┐        ┌──────────┐   │
│            │  TTS Service │        │ Worker   │   │
│            │  VibeVoice   │        │ Queue    │   │
│            │  :5000       │        │          │   │
│            └──────────────┘        └──────────┘   │
│                    │                        │      │
│                    └────────┬───────────────┘      │
│                             ▼                      │
│                    ┌──────────────┐               │
│                    │  PostgreSQL  │               │
│                    │  :5432       │               │
│                    └──────────────┘               │
│                                                     │
└─────────────────────────────────────────────────────┘
```

**Production (Distributed)**:
```
┌────────────────────────┐      ┌────────────────────────┐
│  Cloud VPS (Public)    │      │  Home Server (GPU)     │
├────────────────────────┤      ├────────────────────────┤
│                        │      │                        │
│  ┌──────────────┐      │      │  ┌──────────────┐      │
│  │  Frontend    │      │      │  │  TTS Service │      │
│  │  Next.js     │      │      │  │  VibeVoice   │      │
│  │  :443 (SSL)  │      │      │  │  :5000       │      │
│  └──────┬───────┘      │      │  └──────────────┘      │
│         │              │      │         ▲              │
│         ▼              │      │         │              │
│  ┌──────────────┐      │      │    Tailscale VPN      │
│  │  Backend     │      │      │         │              │
│  │  FastAPI     │◄─────┼──────┼─────────┘              │
│  │  :443 (SSL)  │      │      │                        │
│  └──────┬───────┘      │      └────────────────────────┘
│         │              │
│         ▼              │
│  ┌──────────────┐      │
│  │  PostgreSQL  │      │
│  │  :5432       │      │
│  └──────────────┘      │
│                        │
└────────────────────────┘
```

## 🔑 Key Networking Concepts

### Service Discovery

In development, services communicate using **container names**:

| Service    | Container Name       | Internal URL           | External URL (from host) |
|------------|----------------------|------------------------|--------------------------|
| Frontend   | `podforger-frontend` | `http://frontend:3000` | `http://localhost:3000`  |
| Backend    | `podforger-api`      | `http://api:8000`      | `http://localhost:8000`  |
| TTS API    | `podforger-tts-api`  | `http://tts-api:5000`  | `http://localhost:5000`  |
| PostgreSQL | `podforger-postgres` | `postgres:5432`        | `localhost:5432`         |
| MinIO      | `podforger-minio`    | `http://minio:9000`    | `http://localhost:9000`  |

### API URL Configuration

The frontend needs **two different API URLs**:

1. **Browser (client-side)**: `http://localhost:8000/api/v1`
   - Browser runs on your host machine, not in a container
   - Uses `localhost` to reach backend exposed port

2. **Server-Side Rendering (SSR)**: `http://api:8000/api/v1`
   - Next.js server runs inside container
   - Uses container name `api` for internal networking

This is configured in `docker-compose.dev.yml`:
```yaml
frontend:
  build:
    args:
      # Baked into client-side bundle
      NEXT_PUBLIC_API_URL: http://localhost:8000/api/v1
  environment:
    # Runtime variable for SSR
    - API_URL=http://api:8000/api/v1
    # Client-side variable
    - NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

### CORS Configuration

The backend allows requests from:
- `http://localhost:3000` - Browser on host machine
- `http://frontend:3000` - SSR from frontend container
- `http://localhost:8000` - Backend documentation

Configured in `backend/docker-compose.yml`:
```yaml
CORS_ORIGINS: "http://localhost:3000,http://frontend:3000,http://localhost:8000"
```

## 🚀 Quick Start

### Prerequisites

- **Docker Desktop** with NVIDIA Container Toolkit (for GPU support)
- **NVIDIA GPU** with 4GB+ VRAM (for TTS)
- **16GB+ RAM** (recommended)
- **50GB+ free disk space**

### 1. Clone and Configure

```bash
# Clone repository
git clone https://github.com/yourusername/podforger.git
cd podforger

# Copy environment files
cp backend/.env.example backend/.env.dev
cp tts_service/.env.example tts_service/.env
cp frontend/.env.example frontend/.env.local

# Edit environment files as needed
# Most defaults should work for local development
```

### 2. Start All Services

```bash
# Start everything
docker-compose -f docker-compose.dev.yml up -d

# Watch logs (all services)
docker-compose -f docker-compose.dev.yml logs -f

# Watch specific service
docker-compose -f docker-compose.dev.yml logs -f api
```

### 3. Initialize Database

```bash
# Run Alembic migrations
docker exec podforger-api alembic upgrade head

# Load seed data (optional)
docker exec podforger-api python -m app.db.seed_data
```

### 4. Verify Health

Check all services are healthy:

```bash
# Frontend
curl http://localhost:3000

# Backend API
curl http://localhost:8000/health

# TTS Service
curl http://localhost:5000/health

# MinIO Console
open http://localhost:9001  # User: minioadmin, Pass: minioadmin

# Dozzle (logs viewer)
open http://localhost:8888
```

### 5. Create Test User

```bash
# Create admin user
docker exec podforger-api python -m app.scripts.create_user \
  --email admin@podforger.dev \
  --password AdminPass123! \
  --role admin

# Create regular user
docker exec podforger-api python -m app.scripts.create_user \
  --email user@podforger.dev \
  --password UserPass123! \
  --role user
```

### 6. Access Application

- **Frontend**: http://localhost:3000
- **Backend API Docs**: http://localhost:8000/docs
- **MinIO Console**: http://localhost:9001
- **Dozzle Logs**: http://localhost:8888

## 🛠️ Development Workflow

### Hot Reload

All services support hot reload in development:

- **Frontend**: Changes to `frontend/` automatically reload
- **Backend**: Changes to `backend/app/` automatically reload (via `--reload`)
- **TTS Service**: Restart required (GPU model loading is slow)

### Running Tests

```bash
# Backend unit tests
docker exec podforger-api pytest tests/unit

# Backend integration tests
docker exec podforger-api pytest tests/integration

# Frontend tests
cd frontend
npm test

# E2E tests with Playwright
cd frontend
npx playwright test
```

### Database Migrations

```bash
# Create new migration
docker exec podforger-api alembic revision --autogenerate -m "Description"

# Apply migrations
docker exec podforger-api alembic upgrade head

# Rollback migration
docker exec podforger-api alembic downgrade -1
```

### Viewing Logs

```bash
# All services
docker-compose -f docker-compose.dev.yml logs -f

# Specific service
docker-compose -f docker-compose.dev.yml logs -f api

# Use Dozzle web UI
open http://localhost:8888
```

## 🔧 Troubleshooting

### Frontend Can't Reach Backend

**Symptom**: Login fails, API calls timeout

**Solution**: Check CORS and API URL configuration

```bash
# Verify backend CORS settings
docker exec podforger-api env | grep CORS_ORIGINS

# Verify frontend API URL
docker exec podforger-frontend env | grep API_URL

# Check network connectivity
docker exec podforger-frontend ping -c 3 api
```

### TTS Service Not Starting

**Symptom**: TTS container exits immediately

**Solution**: Check GPU availability and memory

```bash
# Verify NVIDIA runtime
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi

# Check TTS logs
docker logs podforger-tts-api

# Reduce memory limits if needed
# Edit docker-compose.dev.yml:
#   memory: 3G  (instead of 4G)
```

### Database Connection Errors

**Symptom**: Backend can't connect to PostgreSQL

**Solution**: Ensure PostgreSQL is healthy before starting backend

```bash
# Check PostgreSQL health
docker-compose -f docker-compose.dev.yml ps postgres

# Restart with dependencies
docker-compose -f docker-compose.dev.yml up -d postgres
docker-compose -f docker-compose.dev.yml up -d api
```

### Port Already in Use

**Symptom**: `Bind for 0.0.0.0:3000 failed: port is already allocated`

**Solution**: Stop conflicting services or change ports

```bash
# Find process using port 3000
lsof -i :3000

# Kill process
kill -9 <PID>

# Or change port in docker-compose.dev.yml
ports:
  - "3001:3000"  # Use host port 3001
```

## 🧹 Cleanup

### Stop All Services

```bash
# Stop containers (preserves data)
docker-compose -f docker-compose.dev.yml down

# Stop and remove volumes (DELETES ALL DATA)
docker-compose -f docker-compose.dev.yml down -v
```

### Clean Docker System

```bash
# Remove unused containers, networks, images
docker system prune -a

# Remove all PodForger volumes (WARNING: deletes database)
docker volume rm $(docker volume ls -q | grep podforger)
```

## 📊 Resource Usage

Expected resource consumption:

| Service | CPU | Memory | Disk | GPU VRAM |
|---------|-----|--------|------|----------|
| Frontend | 0.1-0.5 cores | 200-500 MB | 500 MB | - |
| Backend | 0.2-1.0 cores | 300-800 MB | 100 MB | - |
| Worker | 0.1-0.5 cores | 200-500 MB | 100 MB | - |
| TTS API | 0.5-2.0 cores | 2-4 GB | 2 GB | 2-4 GB |
| TTS Worker | 0.5-2.0 cores | 2-4 GB | 2 GB | 2-4 GB |
| PostgreSQL | 0.1-0.3 cores | 100-300 MB | 1 GB | - |
| MinIO | 0.1-0.2 cores | 100-200 MB | Variable | - |
| **Total** | **2-7 cores** | **5-11 GB** | **6+ GB** | **4-8 GB** |

## 🔐 Security Notes

**Development environment uses insecure defaults:**

- HTTP (no SSL) for all services
- Hardcoded database passwords
- Disabled CSRF protection
- Permissive CORS settings
- Debug mode enabled

**DO NOT use these configurations in production!**

See `docs/infrastructure.md` for production deployment guide.

## 📚 Additional Resources

- **API Documentation**: http://localhost:8000/docs (when running)
- **Database Schema**: `docs/db_datamodel.md`
- **Architecture**: `docs/architecture.md`
- **Deployment**: `docs/infrastructure.md`
- **Observability**: `docs/observability-guide.md`
