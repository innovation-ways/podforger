# Development Workflow Guide for Backend Developers

## Current Situation Analysis

You're experiencing permission issues because you're **mixing two incompatible development approaches**:

1. **Running frontend in Docker** (with `docker-compose.dev.yml`)
2. **Running frontend locally** (with `npm run dev`)

This causes cache directories to be created with different ownership:
- Docker creates files as `node` user (UID 1001)
- Local runs create files as your user (your UID)
- Result: Permission conflicts when switching between modes

---

## Recommended Architecture for Backend Developers

As a **backend-focused developer working with AI-generated frontend**, you have three viable approaches:

### **Option 1: Full Docker Development (RECOMMENDED for your use case)**

**Best for**: Backend developers who want consistent, isolated environments across machines

**Advantages**:
- ✅ Consistent environment across all machines
- ✅ No local Node.js installation needed
- ✅ Frontend hot-reload works through Docker volumes
- ✅ All services communicate properly via Docker network
- ✅ Easy to switch machines - just `docker-compose up`

**Setup**:
```bash
# One-time setup
docker network create podforger-network

# Start all services (run this every time you work)
docker-compose -f docker-compose.dev.yml up -d

# View logs (optional)
docker-compose -f docker-compose.dev.yml logs -f frontend

# Stop all services when done
docker-compose -f docker-compose.dev.yml down
```

**Frontend Development**:
```bash
# Make changes to frontend code - hot reload works automatically via volumes
# Docker watches: ./frontend → /app (mounted in container)

# Named volumes prevent permission issues:
# - frontend_node_modules:/app/node_modules
# - frontend_next:/app/.next

# If you need to rebuild (rare):
docker-compose -f docker-compose.dev.yml build frontend
docker-compose -f docker-compose.dev.yml up -d frontend
```

**Access Points**:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- Dozzle (logs): http://localhost:8888
- Langfuse: http://localhost:3001
- MinIO Console: http://localhost:9001

---

### **Option 2: Hybrid (Backend Docker + Frontend Local)**

**Best for**: Backend developers who occasionally need to debug frontend deeply

**Advantages**:
- ✅ Full frontend dev tools (React DevTools, browser debugging)
- ✅ Faster frontend startup
- ✅ Backend stays isolated and consistent

**Disadvantages**:
- ⚠️ Need to maintain Node.js locally
- ⚠️ Manual coordination between frontend/backend
- ⚠️ Different setup on each machine

**Setup**:
```bash
# 1. Start backend services only
docker-compose -f docker-compose.dev.yml up -d postgres minio api worker scheduler

# 2. Run frontend locally
cd frontend
npm install
npm run dev

# OR use the clean script if permission issues:
npm run dev:clean
```

**When to Clean Cache**:
```bash
# After switching from Docker to local
cd frontend
npm run clean

# After switching from local to Docker
docker-compose -f docker-compose.dev.yml restart frontend
```

---

### **Option 3: Full Local Development**

**Best for**: Frontend specialists who need maximum control

**Not recommended for your use case** - requires maintaining local Postgres, MinIO, Redis, etc.

---

## Solving Your Specific Problem

### Current Issue
You're running **Docker containers** (as intended) but the cache cleanup scripts assume **local development**.

### Solution: Choose Your Approach

#### **If Using Full Docker (Recommended)**:

1. **Never run `npm run dev` locally** - always use Docker
2. **Cache is inside named volumes** - permission issues resolved automatically
3. **If frontend breaks**, rebuild container:
   ```bash
   docker-compose -f docker-compose.dev.yml down frontend
   docker volume rm frontend_node_modules frontend_next
   docker-compose -f docker-compose.dev.yml up -d --build frontend
   ```

4. **Update your workflow**:
   ```bash
   # Create quick-start aliases (add to ~/.bashrc or ~/.zshrc)
   alias pf-start='cd /mnt/c/dev/podforger && docker-compose -f docker-compose.dev.yml up -d'
   alias pf-stop='cd /mnt/c/dev/podforger && docker-compose -f docker-compose.dev.yml down'
   alias pf-logs='cd /mnt/c/dev/podforger && docker-compose -f docker-compose.dev.yml logs -f'
   alias pf-restart-fe='cd /mnt/c/dev/podforger && docker-compose -f docker-compose.dev.yml restart frontend'
   ```

#### **If Switching to Hybrid**:

1. **Modify docker-compose.dev.yml** to exclude frontend:
   ```bash
   # Start backend only
   docker-compose -f docker-compose.dev.yml up -d postgres minio api worker scheduler dozzle langfuse-web
   ```

2. **Run frontend locally**:
   ```bash
   cd frontend
   npm run dev:clean  # Clean cache and start
   ```

3. **Update API URLs** in `frontend/.env.local`:
   ```env
   NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
   NEXT_PUBLIC_AUTH_URL=http://localhost:8000
   ```

---

## Quick Reference: Commands by Approach

### Full Docker (Recommended)
```bash
# Daily workflow
docker-compose -f docker-compose.dev.yml up -d     # Start everything
# Edit code, watch it reload automatically
docker-compose -f docker-compose.dev.yml down      # Stop when done

# Troubleshooting
docker-compose -f docker-compose.dev.yml restart frontend
docker-compose -f docker-compose.dev.yml logs -f frontend
docker volume ls | grep frontend  # Check volumes
```

### Hybrid (Backend Docker, Frontend Local)
```bash
# Daily workflow
docker-compose -f docker-compose.dev.yml up -d postgres minio api worker scheduler
cd frontend && npm run dev

# Troubleshooting
npm run clean          # If frontend has permission issues
npm run clean:full     # Nuclear option - reinstall everything
```

---

## Architecture Improvements for Multi-Machine Development

### Current Setup (Good)
✅ Docker Compose with named volumes prevents most permission issues
✅ `docker-compose.dev.yml` has proper volume configuration:
   - `frontend_node_modules:/app/node_modules` (persistent)
   - `frontend_next:/app/.next` (persistent)
   - `./frontend:/app` (source code hot-reload)

✅ Dockerfile.dev uses `node` user (non-root) for security

### Recommendations

#### 1. **Add Docker Compose Profiles** (Optional but Nice)
Create selective service startup without modifying compose file:

```yaml
# In docker-compose.dev.yml, add profiles:
  frontend:
    profiles: ["frontend", "full"]
    # ... rest of config

  api:
    profiles: ["backend", "full"]
    # ... rest of config
```

Then use:
```bash
# Backend only
docker-compose -f docker-compose.dev.yml --profile backend up -d

# Full stack
docker-compose -f docker-compose.dev.yml --profile full up -d
```

#### 2. **Add Development Helper Script**
Create `scripts/dev.sh`:
```bash
#!/bin/bash
# PodForger Development Helper

case "$1" in
  start)
    docker-compose -f docker-compose.dev.yml up -d
    echo "✅ PodForger started"
    echo "   Frontend: http://localhost:3000"
    echo "   Backend:  http://localhost:8000"
    echo "   Dozzle:   http://localhost:8888"
    ;;
  stop)
    docker-compose -f docker-compose.dev.yml down
    echo "✅ PodForger stopped"
    ;;
  restart-frontend)
    docker-compose -f docker-compose.dev.yml restart frontend
    echo "✅ Frontend restarted"
    ;;
  clean-frontend)
    docker-compose -f docker-compose.dev.yml down frontend
    docker volume rm podforger_frontend_node_modules podforger_frontend_next 2>/dev/null
    docker-compose -f docker-compose.dev.yml up -d --build frontend
    echo "✅ Frontend cleaned and rebuilt"
    ;;
  logs)
    docker-compose -f docker-compose.dev.yml logs -f "${2:-}"
    ;;
  *)
    echo "Usage: $0 {start|stop|restart-frontend|clean-frontend|logs [service]}"
    exit 1
    ;;
esac
```

Usage:
```bash
./scripts/dev.sh start              # Start all services
./scripts/dev.sh logs frontend      # View frontend logs
./scripts/dev.sh restart-frontend   # Restart frontend
./scripts/dev.sh stop               # Stop everything
```

#### 3. **Document Environment Variables**
Create `frontend/.env.example`:
```env
# Frontend Environment Variables
# Copy to .env.local for local development

# API Configuration
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
NEXT_PUBLIC_AUTH_URL=http://localhost:8000

# Development Settings
NODE_ENV=development
```

---

## Best Practices for Your Workflow

### As a Backend Developer Working on Multiple Machines:

1. **Use Full Docker Development**
   - Consistent across all machines
   - No local Node.js version management
   - Just `git pull` + `docker-compose up -d`

2. **When AI Generates Frontend Code**:
   - Commit changes to git
   - Pull on other machine
   - Docker hot-reload picks up changes automatically
   - No manual rebuilds needed

3. **Only Rebuild When**:
   - `package.json` changes (new dependencies)
   - `Dockerfile.dev` changes
   - Major Next.js configuration changes

4. **Debugging Frontend Issues**:
   - Use Dozzle: http://localhost:8888
   - View container logs: `docker logs podforger-frontend -f`
   - Inspect container: `docker exec -it podforger-frontend sh`
   - Check volumes: `docker volume inspect frontend_node_modules`

5. **Backend Focus Workflow**:
   ```bash
   # Morning routine
   docker-compose -f docker-compose.dev.yml up -d

   # Work on backend
   cd backend
   # ... your backend work ...

   # Frontend "just works" in background
   # Access at http://localhost:3000

   # Evening routine
   docker-compose -f docker-compose.dev.yml down
   ```

---

## Migration Plan

### From Current (Mixed) → Full Docker

**Step 1: Clean Local Frontend State**
```bash
cd frontend
rm -rf .next .turbo node_modules/.cache
```

**Step 2: Ensure Docker Setup is Correct**
```bash
# Verify network exists
docker network create podforger-network 2>/dev/null || echo "Network exists"

# Pull latest images
docker-compose -f docker-compose.dev.yml pull
```

**Step 3: Start with Clean Volumes**
```bash
# Remove old volumes (if any permission issues)
docker volume rm frontend_node_modules frontend_next 2>/dev/null || true

# Start everything fresh
docker-compose -f docker-compose.dev.yml up -d --build
```

**Step 4: Verify Everything Works**
```bash
# Check all services are running
docker-compose -f docker-compose.dev.yml ps

# Check frontend logs
docker-compose -f docker-compose.dev.yml logs -f frontend

# Open http://localhost:3000
```

**Step 5: Update Your Habits**
- Never run `npm run dev` locally
- Always use `docker-compose up -d`
- Use Dozzle for log viewing: http://localhost:8888

---

## Conclusion

**For your use case (backend developer, multiple machines, AI-generated frontend):**

### ✅ RECOMMENDED: Full Docker Development
- Start: `docker-compose -f docker-compose.dev.yml up -d`
- Work: Edit code, watch hot-reload
- Stop: `docker-compose -f docker-compose.dev.yml down`
- Switch machines: `git pull` + `docker-compose up -d`

### ❌ AVOID: Mixed Docker + Local
- Causes permission conflicts
- Different behavior on each machine
- Manual cache cleanup needed

### 🎯 Your Action Items:
1. Clean local frontend cache: `cd frontend && rm -rf .next .turbo node_modules/.cache`
2. Commit to full Docker: Always use `docker-compose.dev.yml`
3. Create aliases for quick commands (see above)
4. Use Dozzle for log viewing instead of terminal logs

**This eliminates your permission issues permanently.**
