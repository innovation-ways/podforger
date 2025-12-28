# PodForger Infrastructure Documentation

**Last Updated**: 2025-12-28
**Status**: Pre-Launch - Core infrastructure functional, production setup pending
**Phase**: Phases 1-4 substantially complete (~65% overall)

## Current Infrastructure Status

| Component | Status | Notes |
|-----------|--------|-------|
| PostgreSQL 15+ | ✅ Operational | 59 tables, 67 migrations |
| FastAPI Backend | ✅ Operational | 52 API files, 88 services |
| Next.js Frontend | ✅ Operational | 46 pages, 208 components |
| TTS Services | ✅ Operational | Multi-provider: VibeVoice + Chatterbox on RTX 5090 |
| Ollama LLM | ✅ Operational | Local development |
| Langfuse | ✅ Operational | LLM observability |
| Tailscale VPN | ✅ Configured | Home server connectivity |
| Production VPS | ⏸️ Pending | Setup required before launch |
| Cloudflare CDN | ⏸️ Planned | Future implementation |

---

## Table of Contents

1. [Overview](#overview)
2. [Deployment Architecture](#deployment-architecture)
3. [Development Environment](#development-environment)
4. [Production Environment](#production-environment)
5. [Home Server Services](#home-server-services)
6. [Networking & Integration](#networking--integration)
7. [Environment Variables](#environment-variables)
8. [Secrets Management](#secrets-management)
9. [Volume Management](#volume-management)
10. [SSL/TLS Configuration](#ssltls-configuration)
11. [Backup & Disaster Recovery](#backup--disaster-recovery)
12. [Monitoring & Health Checks](#monitoring--health-checks)
13. [Deployment Procedures](#deployment-procedures)

---

## Overview

PodForger uses a **hybrid deployment architecture** to optimize costs while leveraging GPU hardware:

- **Cloud VPS**: User-facing services (API, Frontend, Worker)
- **Home Server**: GPU-intensive services (TTS, LLM, Trafilatura)

### Infrastructure Goals

- **Cost Optimization**: Use existing home server hardware for expensive GPU workloads
- **Simplicity**: Single Docker Compose deployment for each environment
- **Security**: Encrypted tunnel between cloud and home server
- **Reliability**: Automated health checks, restart policies, backup procedures
- **Scalability**: Easy horizontal scaling of worker processes

---

## Deployment Architecture

### Development Environment (Local Machine)

```
┌─────────────────────────────────────────────────────────────┐
│  LOCAL MACHINE (Ryzen 9 5950X, RTX 5080)                   │
├─────────────────────────────────────────────────────────────┤
│  Docker Compose Stack:                                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  PostgreSQL  │  │  FastAPI     │  │  Worker      │     │
│  │  Port: 5432  │  │  Port: 8000  │  │  Background  │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  Next.js     │  │  Langfuse    │  │  Mailhog     │     │
│  │  Port: 3000  │  │  Port: 3001  │  │  Port: 8025  │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│                                                              │
│  External Services (connect via localhost):                 │
│  - Ollama (port 11434) - if running locally                │
│  - Audio API (port 5055) - if running locally              │
│  - Trafilatura (port 3002) - if running locally            │
└─────────────────────────────────────────────────────────────┘
```

### Production Environment (Cloud VPS + Home Server)

```
┌─────────────────────────────────────────────────────────────┐
│  CLOUD VPS (4 vCPU, 8GB RAM, 80GB SSD)                     │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Nginx (Reverse Proxy + SSL)                         │  │
│  │  - Port 80 (HTTP → HTTPS redirect)                   │  │
│  │  - Port 443 (HTTPS)                                  │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  PostgreSQL  │  │  FastAPI     │  │  Worker x3   │     │
│  │  Port: 5432  │  │  Port: 8000  │  │  Background  │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│  ┌──────────────┐                                          │
│  │  Next.js     │                                          │
│  │  Port: 3000  │                                          │
│  └──────────────┘                                          │
└─────────────────────────────────────────────────────────────┘
                         │
                         │ Tailscale VPN (100.x.x.x)
                         │ or Cloudflare Tunnel
                         │
┌─────────────────────────────────────────────────────────────┐
│  HOME SERVER (Ryzen 9 9950X, RTX 5090, 128GB RAM)         │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  Ollama      │  │  Audio API   │  │  Trafilatura │     │
│  │  Port: 11434 │  │  Port: 5055  │  │  Port: 3002  │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│  ┌──────────────┐  ┌──────────────┐                        │
│  │  Langfuse    │  │  Gitea       │                        │
│  │  Port: 3001  │  │  Port: 3000  │                        │
│  └──────────────┘  └──────────────┘                        │
└─────────────────────────────────────────────────────────────┘
```

---

## Development Environment

### Docker Compose Configuration

**File**: `docker-compose.dev.yml`

```yaml
version: '3.8'

services:
  # PostgreSQL Database
  postgres:
    image: postgres:15-alpine
    container_name: podforger-postgres-dev
    restart: unless-stopped
    environment:
      POSTGRES_DB: podforger_dev
      POSTGRES_USER: podforger
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./database/init:/docker-entrypoint-initdb.d
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U podforger"]
      interval: 10s
      timeout: 5s
      retries: 5

  # FastAPI Backend
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile.dev
    container_name: podforger-backend-dev
    restart: unless-stopped
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      - DATABASE_URL=postgresql+asyncpg://podforger:${POSTGRES_PASSWORD}@postgres:5432/podforger_dev
      - REDIS_URL=redis://redis:6379/0
      - ENVIRONMENT=development
      - DEBUG=true
      - SECRET_KEY=${SECRET_KEY}
      - OLLAMA_URL=${OLLAMA_URL:-http://host.docker.internal:11434}
      - AUDIO_API_URL=${AUDIO_API_URL:-http://host.docker.internal:5055}
      - TRAFILATURA_API_URL=${TRAFILATURA_API_URL:-http://host.docker.internal:3002}
      - LANGFUSE_URL=http://langfuse:3001
      - LANGFUSE_SECRET_KEY=${LANGFUSE_SECRET_KEY}
      - LANGFUSE_PUBLIC_KEY=${LANGFUSE_PUBLIC_KEY}
    ports:
      - "8000:8000"
    volumes:
      - ./backend:/app
      - audio_files:/app/audio_files
    extra_hosts:
      - "host.docker.internal:host-gateway"

  # Background Worker
  worker:
    build:
      context: ./backend
      dockerfile: Dockerfile.dev
    container_name: podforger-worker-dev
    restart: unless-stopped
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      - DATABASE_URL=postgresql+asyncpg://podforger:${POSTGRES_PASSWORD}@postgres:5432/podforger_dev
      - ENVIRONMENT=development
      - SECRET_KEY=${SECRET_KEY}
      - OLLAMA_URL=${OLLAMA_URL:-http://host.docker.internal:11434}
      - AUDIO_API_URL=${AUDIO_API_URL:-http://host.docker.internal:5055}
      - TRAFILATURA_API_URL=${TRAFILATURA_API_URL:-http://host.docker.internal:3002}
      - LANGFUSE_URL=http://langfuse:3001
      - LANGFUSE_SECRET_KEY=${LANGFUSE_SECRET_KEY}
      - LANGFUSE_PUBLIC_KEY=${LANGFUSE_PUBLIC_KEY}
    volumes:
      - ./backend:/app
      - audio_files:/app/audio_files
    extra_hosts:
      - "host.docker.internal:host-gateway"
    command: python -m app.worker

  # Next.js Frontend
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile.dev
    container_name: podforger-frontend-dev
    restart: unless-stopped
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost:8000
      - NODE_ENV=development
    ports:
      - "3000:3000"
    volumes:
      - ./frontend:/app
      - /app/node_modules
      - /app/.next

  # Langfuse (LLM Observability)
  langfuse:
    image: langfuse/langfuse:latest
    container_name: podforger-langfuse-dev
    restart: unless-stopped
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      - DATABASE_URL=postgresql://podforger:${POSTGRES_PASSWORD}@postgres:5432/podforger_dev
      - NEXTAUTH_URL=http://localhost:3001
      - NEXTAUTH_SECRET=${LANGFUSE_NEXTAUTH_SECRET}
      - SALT=${LANGFUSE_SALT}
    ports:
      - "3001:3000"

  # Mailhog (Email Testing)
  mailhog:
    image: mailhog/mailhog:latest
    container_name: podforger-mailhog-dev
    restart: unless-stopped
    ports:
      - "1025:1025"  # SMTP
      - "8025:8025"  # Web UI

volumes:
  postgres_data:
  audio_files:

networks:
  default:
    name: podforger-dev
```

### Development Dockerfile (Backend)

**File**: `backend/Dockerfile.dev`

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install development dependencies
RUN pip install --no-cache-dir \
    pytest \
    pytest-asyncio \
    pytest-cov \
    black \
    ruff \
    mypy

# Copy application code
COPY . .

# Create audio files directory
RUN mkdir -p /app/audio_files

# Expose port
EXPOSE 8000

# Development command with auto-reload
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

### Development Dockerfile (Frontend)

**File**: `frontend/Dockerfile.dev`

```dockerfile
FROM node:20-alpine

WORKDIR /app

# Copy package files
COPY package.json package-lock.json ./

# Install dependencies
RUN npm ci

# Copy application code
COPY . .

# Expose port
EXPOSE 3000

# Development command with hot reload
CMD ["npm", "run", "dev"]
```

### Development Environment Setup

```bash
# 1. Clone repository
git clone https://github.com/yourusername/podforger.git
cd podforger

# 2. Copy environment template
cp .env.example .env.dev

# 3. Edit .env.dev with your settings
nano .env.dev

# 4. Start all services
docker-compose -f docker-compose.dev.yml up -d

# 5. Run database migrations
docker-compose -f docker-compose.dev.yml exec backend alembic upgrade head

# 6. Create admin user
docker-compose -f docker-compose.dev.yml exec backend python -m app.scripts.create_admin

# 7. Access services
# - Frontend: http://localhost:3000
# - Backend API: http://localhost:8000
# - API Docs: http://localhost:8000/docs
# - Langfuse: http://localhost:3001
# - Mailhog: http://localhost:8025
```

---

## Production Environment

### Docker Compose Configuration

**File**: `docker-compose.prod.yml`

```yaml
version: '3.8'

services:
  # Nginx Reverse Proxy
  nginx:
    image: nginx:alpine
    container_name: podforger-nginx
    restart: always
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/conf.d:/etc/nginx/conf.d:ro
      - ./certbot/conf:/etc/letsencrypt:ro
      - ./certbot/www:/var/www/certbot:ro
    depends_on:
      - backend
      - frontend
    networks:
      - podforger-net

  # Certbot for SSL
  certbot:
    image: certbot/certbot:latest
    container_name: podforger-certbot
    volumes:
      - ./certbot/conf:/etc/letsencrypt
      - ./certbot/www:/var/www/certbot
    entrypoint: "/bin/sh -c 'trap exit TERM; while :; do certbot renew; sleep 12h & wait $${!}; done;'"

  # PostgreSQL Database
  postgres:
    image: postgres:15-alpine
    container_name: podforger-postgres
    restart: always
    environment:
      POSTGRES_DB: ${POSTGRES_DB}
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./backups:/backups
    networks:
      - podforger-net
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER}"]
      interval: 30s
      timeout: 10s
      retries: 5
    # Not exposed externally - internal network only

  # FastAPI Backend
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile.prod
    container_name: podforger-backend
    restart: always
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      - DATABASE_URL=postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}
      - ENVIRONMENT=production
      - DEBUG=false
      - SECRET_KEY=${SECRET_KEY}
      - ALLOWED_HOSTS=${ALLOWED_HOSTS}
      - CORS_ORIGINS=${CORS_ORIGINS}
      # Home server services (via Tailscale)
      - OLLAMA_URL=${OLLAMA_URL}
      - AUDIO_API_URL=${AUDIO_API_URL}
      - TRAFILATURA_API_URL=${TRAFILATURA_API_URL}
      - LANGFUSE_URL=${LANGFUSE_URL}
      - LANGFUSE_SECRET_KEY=${LANGFUSE_SECRET_KEY}
      - LANGFUSE_PUBLIC_KEY=${LANGFUSE_PUBLIC_KEY}
      # Email configuration
      - SMTP_HOST=${SMTP_HOST}
      - SMTP_PORT=${SMTP_PORT}
      - SMTP_USER=${SMTP_USER}
      - SMTP_PASSWORD=${SMTP_PASSWORD}
      - SMTP_FROM=${SMTP_FROM}
      # Stripe
      - STRIPE_SECRET_KEY=${STRIPE_SECRET_KEY}
      - STRIPE_WEBHOOK_SECRET=${STRIPE_WEBHOOK_SECRET}
      # OpenAI/Anthropic (optional fallbacks)
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
    volumes:
      - audio_files:/app/audio_files
    networks:
      - podforger-net
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"

  # Background Workers (3 instances)
  worker-1:
    build:
      context: ./backend
      dockerfile: Dockerfile.prod
    container_name: podforger-worker-1
    restart: always
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      - DATABASE_URL=postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}
      - ENVIRONMENT=production
      - WORKER_ID=1
      - SECRET_KEY=${SECRET_KEY}
      - OLLAMA_URL=${OLLAMA_URL}
      - AUDIO_API_URL=${AUDIO_API_URL}
      - TRAFILATURA_API_URL=${TRAFILATURA_API_URL}
      - LANGFUSE_URL=${LANGFUSE_URL}
      - LANGFUSE_SECRET_KEY=${LANGFUSE_SECRET_KEY}
      - LANGFUSE_PUBLIC_KEY=${LANGFUSE_PUBLIC_KEY}
    volumes:
      - audio_files:/app/audio_files
    networks:
      - podforger-net
    command: python -m app.worker
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"

  worker-2:
    build:
      context: ./backend
      dockerfile: Dockerfile.prod
    container_name: podforger-worker-2
    restart: always
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      - DATABASE_URL=postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}
      - ENVIRONMENT=production
      - WORKER_ID=2
      - SECRET_KEY=${SECRET_KEY}
      - OLLAMA_URL=${OLLAMA_URL}
      - AUDIO_API_URL=${AUDIO_API_URL}
      - TRAFILATURA_API_URL=${TRAFILATURA_API_URL}
      - LANGFUSE_URL=${LANGFUSE_URL}
      - LANGFUSE_SECRET_KEY=${LANGFUSE_SECRET_KEY}
      - LANGFUSE_PUBLIC_KEY=${LANGFUSE_PUBLIC_KEY}
    volumes:
      - audio_files:/app/audio_files
    networks:
      - podforger-net
    command: python -m app.worker
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"

  worker-3:
    build:
      context: ./backend
      dockerfile: Dockerfile.prod
    container_name: podforger-worker-3
    restart: always
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      - DATABASE_URL=postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}
      - ENVIRONMENT=production
      - WORKER_ID=3
      - SECRET_KEY=${SECRET_KEY}
      - OLLAMA_URL=${OLLAMA_URL}
      - AUDIO_API_URL=${AUDIO_API_URL}
      - TRAFILATURA_API_URL=${TRAFILATURA_API_URL}
      - LANGFUSE_URL=${LANGFUSE_URL}
      - LANGFUSE_SECRET_KEY=${LANGFUSE_SECRET_KEY}
      - LANGFUSE_PUBLIC_KEY=${LANGFUSE_PUBLIC_KEY}
    volumes:
      - audio_files:/app/audio_files
    networks:
      - podforger-net
    command: python -m app.worker
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"

  # Next.js Frontend
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile.prod
    container_name: podforger-frontend
    restart: always
    environment:
      - NEXT_PUBLIC_API_URL=https://api.podforger.com
      - NODE_ENV=production
    networks:
      - podforger-net
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"

volumes:
  postgres_data:
  audio_files:

networks:
  podforger-net:
    driver: bridge
```

### Production Dockerfile (Backend)

**File**: `backend/Dockerfile.prod`

```dockerfile
FROM python:3.11-slim AS builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Production stage
FROM python:3.11-slim

WORKDIR /app

# Install runtime dependencies
RUN apt-get update && apt-get install -y \
    postgresql-client \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy Python packages from builder
COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m -u 1000 podforger && \
    chown -R podforger:podforger /app
USER podforger

# Create audio files directory
RUN mkdir -p /app/audio_files

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Production command
CMD ["gunicorn", "app.main:app", "--workers", "4", "--worker-class", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000"]
```

### Production Dockerfile (Frontend)

**File**: `frontend/Dockerfile.prod`

```dockerfile
FROM node:20-alpine AS builder

WORKDIR /app

# Copy package files
COPY package.json package-lock.json ./

# Install dependencies
RUN npm ci --only=production

# Copy application code
COPY . .

# Build application
RUN npm run build

# Production stage
FROM node:20-alpine

WORKDIR /app

# Copy built application
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/public ./public
COPY --from=builder /app/package.json ./package.json
COPY --from=builder /app/node_modules ./node_modules

# Create non-root user
RUN addgroup -g 1001 -S nodejs && \
    adduser -S nextjs -u 1001 && \
    chown -R nextjs:nodejs /app
USER nextjs

# Expose port
EXPOSE 3000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD wget --no-verbose --tries=1 --spider http://localhost:3000 || exit 1

# Production command
CMD ["npm", "start"]
```

---

## Home Server Services

### Existing Services (Already Running)

The following services are already running on the home server and **do not need Docker Compose changes**:

#### 1. Audio API (VibeVoice TTS)

**Location**: `poc_podforger_audio-api/`
**Port**: 5055
**GPU**: RTX 5090 (32GB VRAM)
**Status**: ✅ Already deployed

**Docker Compose Reference** (already running):
```yaml
services:
  vibevoice_api:
    image: ghcr.io/remsky/vibevoice-api:latest
    container_name: vibevoice_api
    ports:
      - "5055:5055"
    environment:
      - DEFAULT_MODEL=mls_voices_70K
      - GPU_DEVICE=0
    volumes:
      - ./voices:/app/voices
      - ./output:/app/output
      - ./models:/app/models
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

**API Endpoints**:
- `POST /generate` - Generate audio from script with 1-4 speakers
- `GET /health` - Health check
- `GET /voices` - List available voices

#### 2. Ollama (LLM Inference)

**Port**: 11434
**Models**: Llama 3.1, Mistral, others as needed
**Status**: ✅ Already deployed

**Usage from Cloud VPS**:
```python
# Connect via Tailscale IP
OLLAMA_URL = "http://100.x.x.x:11434"  # Tailscale IP

# Example request
response = requests.post(
    f"{OLLAMA_URL}/api/generate",
    json={
        "model": "llama3.1:8b",
        "prompt": "Generate podcast topics...",
        "stream": False
    }
)
```

#### 3. Trafilatura API

**Port**: 3002
**Purpose**: Full content extraction from RSS articles
**Status**: ✅ Already deployed

**Usage**:
```python
# Extract full article content
response = requests.post(
    f"{TRAFILATURA_URL}/extract",
    json={"url": "https://example.com/article"}
)
content = response.json()["content"]
```

#### 4. Langfuse (LLM Observability)

**Port**: 3001
**Purpose**: LLM prompt tracking, cost monitoring, performance analysis
**Status**: ✅ Already deployed

**Configuration**:
```bash
LANGFUSE_URL=http://100.x.x.x:3001
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_PUBLIC_KEY=pk-lf-...
```

#### 5. PostgreSQL

**Port**: 5432
**Purpose**: Primary database (will be migrated to cloud VPS for production)
**Status**: ✅ Already deployed (development only)

#### 6. Gitea

**Port**: 3000
**Purpose**: Private Git repository hosting
**Status**: ✅ Already deployed

---

## Networking & Integration

### Option 1: Tailscale VPN (Recommended)

**Pros**:
- ✅ Zero-config encrypted mesh network
- ✅ Automatic NAT traversal
- ✅ No firewall configuration needed
- ✅ Free for personal use (up to 100 devices)
- ✅ Better performance (direct peer-to-peer when possible)

**Setup**:

```bash
# 1. Install Tailscale on Cloud VPS
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up

# 2. Install Tailscale on Home Server (likely already done)
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up

# 3. Get Tailscale IP addresses
tailscale ip -4
# Cloud VPS: 100.x.x.x
# Home Server: 100.y.y.y

# 4. Test connectivity
ping 100.y.y.y  # From cloud VPS to home server
```

**Environment Variables** (Cloud VPS):
```bash
# Use Tailscale IPs for home server services
OLLAMA_URL=http://100.y.y.y:11434
AUDIO_API_URL=http://100.y.y.y:5055
TRAFILATURA_API_URL=http://100.y.y.y:3002
LANGFUSE_URL=http://100.y.y.y:3001
```

**Security**:
- All traffic encrypted via WireGuard
- No public ports exposed on home server
- ACL policies for access control

### Option 2: Cloudflare Tunnel

**Pros**:
- ✅ Free tier available
- ✅ Built-in DDoS protection
- ✅ Can expose services via custom subdomain

**Cons**:
- ❌ More complex setup
- ❌ Traffic goes through Cloudflare (latency)
- ❌ Subject to Cloudflare terms of service

**Setup**:

```bash
# 1. Install cloudflared on home server
wget https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
sudo dpkg -i cloudflared-linux-amd64.deb

# 2. Authenticate
cloudflared tunnel login

# 3. Create tunnel
cloudflared tunnel create podforger-home

# 4. Configure tunnel
# ~/.cloudflared/config.yml
tunnel: <TUNNEL_ID>
credentials-file: /home/user/.cloudflared/<TUNNEL_ID>.json

ingress:
  - hostname: ollama.internal.podforger.com
    service: http://localhost:11434
  - hostname: audio.internal.podforger.com
    service: http://localhost:5055
  - hostname: trafilatura.internal.podforger.com
    service: http://localhost:3002
  - service: http_status:404

# 5. Run tunnel
cloudflared tunnel run podforger-home
```

**Environment Variables** (Cloud VPS):
```bash
OLLAMA_URL=https://ollama.internal.podforger.com
AUDIO_API_URL=https://audio.internal.podforger.com
TRAFILATURA_API_URL=https://trafilatura.internal.podforger.com
```

**Recommendation**: **Use Tailscale** for simplicity, better performance, and no TOS restrictions.

---

## Environment Variables

### Development Environment (.env.dev)

```bash
# Database
POSTGRES_DB=podforger_dev
POSTGRES_USER=podforger
POSTGRES_PASSWORD=dev_password_change_me

# Backend
SECRET_KEY=dev_secret_key_min_32_chars_change_me
ENVIRONMENT=development
DEBUG=true
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# Home Server Services (use localhost if running locally, or Tailscale IP)
OLLAMA_URL=http://localhost:11434
AUDIO_API_URL=http://localhost:5055
TRAFILATURA_API_URL=http://localhost:3002

# Langfuse
LANGFUSE_URL=http://langfuse:3001
LANGFUSE_SECRET_KEY=sk-lf-dev-...
LANGFUSE_PUBLIC_KEY=pk-lf-dev-...
LANGFUSE_NEXTAUTH_SECRET=dev_nextauth_secret_min_32_chars
LANGFUSE_SALT=dev_salt_min_32_chars

# Email (Mailhog for development)
SMTP_HOST=mailhog
SMTP_PORT=1025
SMTP_USER=
SMTP_PASSWORD=
SMTP_FROM=noreply@podforger.local

# Optional LLM Providers (for fallback/testing)
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# Stripe (test keys)
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...
```

### Production Environment (.env.prod)

```bash
# Database
POSTGRES_DB=podforger_prod
POSTGRES_USER=podforger
POSTGRES_PASSWORD=<STRONG_RANDOM_PASSWORD>

# Backend
SECRET_KEY=<STRONG_RANDOM_KEY_MIN_32_CHARS>
ENVIRONMENT=production
DEBUG=false
ALLOWED_HOSTS=api.podforger.com,podforger.com
CORS_ORIGINS=https://podforger.com,https://www.podforger.com

# Home Server Services (via Tailscale)
OLLAMA_URL=http://100.y.y.y:11434
AUDIO_API_URL=http://100.y.y.y:5055
TRAFILATURA_API_URL=http://100.y.y.y:3002
LANGFUSE_URL=http://100.y.y.y:3001

# Langfuse
LANGFUSE_SECRET_KEY=<PRODUCTION_SECRET_KEY>
LANGFUSE_PUBLIC_KEY=<PRODUCTION_PUBLIC_KEY>

# Email (Production SMTP)
SMTP_HOST=smtp.sendgrid.net
SMTP_PORT=587
SMTP_USER=apikey
SMTP_PASSWORD=<SENDGRID_API_KEY>
SMTP_FROM=noreply@podforger.com

# Optional LLM Providers
OPENAI_API_KEY=<PRODUCTION_KEY>
ANTHROPIC_API_KEY=<PRODUCTION_KEY>

# Stripe (production keys)
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...

# Tavily Search (optional)
TAVILY_API_KEY=tvly-...
```

### Environment Variable Template

**File**: `.env.example`

```bash
# Copy this file to .env.dev or .env.prod and fill in the values

# ============================================
# DATABASE CONFIGURATION
# ============================================
POSTGRES_DB=podforger_dev
POSTGRES_USER=podforger
POSTGRES_PASSWORD=CHANGE_ME

# ============================================
# BACKEND CONFIGURATION
# ============================================
SECRET_KEY=CHANGE_ME_MIN_32_CHARS
ENVIRONMENT=development
DEBUG=true
ALLOWED_HOSTS=localhost
CORS_ORIGINS=http://localhost:3000

# ============================================
# HOME SERVER SERVICES
# ============================================
# Use localhost for local dev, or Tailscale IP (100.x.x.x) for production
OLLAMA_URL=http://localhost:11434
AUDIO_API_URL=http://localhost:5055
TRAFILATURA_API_URL=http://localhost:3002
LANGFUSE_URL=http://langfuse:3001

# ============================================
# LANGFUSE (LLM OBSERVABILITY)
# ============================================
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_NEXTAUTH_SECRET=CHANGE_ME_MIN_32_CHARS
LANGFUSE_SALT=CHANGE_ME_MIN_32_CHARS

# ============================================
# EMAIL CONFIGURATION
# ============================================
SMTP_HOST=mailhog
SMTP_PORT=1025
SMTP_USER=
SMTP_PASSWORD=
SMTP_FROM=noreply@podforger.local

# ============================================
# OPTIONAL LLM PROVIDERS
# ============================================
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# ============================================
# STRIPE PAYMENTS
# ============================================
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...

# ============================================
# OPTIONAL SERVICES
# ============================================
TAVILY_API_KEY=tvly-...
```

---

## Secrets Management

### Development

- **Storage**: `.env.dev` file (gitignored)
- **Access**: Direct environment variables in Docker Compose

### Production

**Option 1: Docker Secrets (Recommended)**

```bash
# Create secrets
echo "strong_postgres_password" | docker secret create postgres_password -
echo "strong_secret_key" | docker secret create secret_key -

# Update docker-compose.prod.yml
services:
  backend:
    secrets:
      - postgres_password
      - secret_key
    environment:
      - POSTGRES_PASSWORD_FILE=/run/secrets/postgres_password
      - SECRET_KEY_FILE=/run/secrets/secret_key

secrets:
  postgres_password:
    external: true
  secret_key:
    external: true
```

**Option 2: Encrypted .env.prod**

```bash
# Encrypt production environment file
gpg --symmetric --cipher-algo AES256 .env.prod

# Decrypt on server
gpg --decrypt .env.prod.gpg > .env.prod

# Never commit .env.prod to git
echo ".env.prod" >> .gitignore
```

**Best Practices**:
- ✅ Use strong random passwords (min 32 characters)
- ✅ Rotate secrets regularly (every 90 days)
- ✅ Never commit secrets to git
- ✅ Use different secrets for dev/prod
- ✅ Restrict secret file permissions: `chmod 600 .env.prod`

---

## Volume Management

### Audio Files Storage

```yaml
volumes:
  audio_files:
    driver: local
    driver_opts:
      type: none
      o: bind
      device: /mnt/audio_storage  # External SSD/HDD mount
```

**Cleanup Strategy**:

```bash
#!/bin/bash
# File: scripts/cleanup_audio.sh

# Delete audio files older than 30 days
find /mnt/audio_storage -type f -name "*.mp3" -mtime +30 -delete

# Log cleanup
echo "$(date): Cleaned up audio files older than 30 days" >> /var/log/podforger/cleanup.log
```

**Cron Job**:
```cron
# Run cleanup daily at 3 AM
0 3 * * * /path/to/scripts/cleanup_audio.sh
```

### PostgreSQL Backups

```yaml
volumes:
  postgres_data:
    driver: local
  postgres_backups:
    driver: local
    driver_opts:
      type: none
      o: bind
      device: /mnt/backups/postgres  # Backup storage location
```

---

## SSL/TLS Configuration

### Nginx Configuration

**File**: `nginx/conf.d/podforger.conf`

```nginx
# HTTP - Redirect to HTTPS
server {
    listen 80;
    listen [::]:80;
    server_name podforger.com www.podforger.com api.podforger.com;

    location /.well-known/acme-challenge/ {
        root /var/www/certbot;
    }

    location / {
        return 301 https://$host$request_uri;
    }
}

# HTTPS - Frontend
server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name podforger.com www.podforger.com;

    ssl_certificate /etc/letsencrypt/live/podforger.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/podforger.com/privkey.pem;
    include /etc/letsencrypt/options-ssl-nginx.conf;
    ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;

    location / {
        proxy_pass http://frontend:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

# HTTPS - Backend API
server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name api.podforger.com;

    ssl_certificate /etc/letsencrypt/live/api.podforger.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.podforger.com/privkey.pem;
    include /etc/letsencrypt/options-ssl-nginx.conf;
    ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;

    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;
    limit_req zone=api_limit burst=20 nodelay;

    location / {
        proxy_pass http://backend:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # CORS headers (if needed)
        add_header 'Access-Control-Allow-Origin' 'https://podforger.com' always;
        add_header 'Access-Control-Allow-Methods' 'GET, POST, PUT, DELETE, OPTIONS' always;
        add_header 'Access-Control-Allow-Headers' 'Authorization, Content-Type' always;
    }

    # Websocket support (if needed in future)
    location /ws {
        proxy_pass http://backend:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

### SSL Certificate Setup

**Initial Setup**:

```bash
# 1. Start Nginx with HTTP only first (for ACME challenge)
docker-compose -f docker-compose.prod.yml up -d nginx

# 2. Obtain SSL certificates
docker-compose -f docker-compose.prod.yml run --rm certbot certonly \
    --webroot \
    --webroot-path=/var/www/certbot \
    --email admin@podforger.com \
    --agree-tos \
    --no-eff-email \
    -d podforger.com \
    -d www.podforger.com \
    -d api.podforger.com

# 3. Restart Nginx with HTTPS configuration
docker-compose -f docker-compose.prod.yml restart nginx
```

**Auto-Renewal**:

Certbot container automatically renews certificates every 12 hours. Nginx will automatically pick up renewed certificates.

---

## Backup & Disaster Recovery

### Automated PostgreSQL Backups

**Backup Script**:

**File**: `scripts/backup_postgres.sh`

```bash
#!/bin/bash

# Configuration
BACKUP_DIR="/mnt/backups/postgres"
CONTAINER_NAME="podforger-postgres"
RETENTION_DAYS=30
DATE=$(date +%Y%m%d_%H%M%S)

# Create backup directory if not exists
mkdir -p "$BACKUP_DIR"

# Perform backup
docker exec -t "$CONTAINER_NAME" pg_dumpall -c -U podforger > "$BACKUP_DIR/podforger_backup_$DATE.sql"

# Compress backup
gzip "$BACKUP_DIR/podforger_backup_$DATE.sql"

# Delete old backups
find "$BACKUP_DIR" -name "podforger_backup_*.sql.gz" -mtime +$RETENTION_DAYS -delete

# Log backup
echo "$(date): Backup completed - podforger_backup_$DATE.sql.gz" >> /var/log/podforger/backup.log

# Optional: Upload to cloud storage
# aws s3 cp "$BACKUP_DIR/podforger_backup_$DATE.sql.gz" s3://podforger-backups/postgres/
```

**Cron Job**:

```cron
# Backup database daily at 2 AM
0 2 * * * /path/to/scripts/backup_postgres.sh

# Backup database hourly (for high-value data)
0 * * * * /path/to/scripts/backup_postgres.sh
```

### Database Restore Procedure

```bash
# 1. Stop all services except PostgreSQL
docker-compose -f docker-compose.prod.yml stop backend worker-1 worker-2 worker-3 frontend

# 2. Find backup file
ls -lh /mnt/backups/postgres/

# 3. Decompress backup
gunzip /mnt/backups/postgres/podforger_backup_YYYYMMDD_HHMMSS.sql.gz

# 4. Restore database
docker exec -i podforger-postgres psql -U podforger < /mnt/backups/postgres/podforger_backup_YYYYMMDD_HHMMSS.sql

# 5. Verify restoration
docker exec -it podforger-postgres psql -U podforger -d podforger_prod -c "SELECT COUNT(*) FROM podcasts;"

# 6. Restart all services
docker-compose -f docker-compose.prod.yml start backend worker-1 worker-2 worker-3 frontend
```

### Disaster Recovery Plan

**Full System Recovery**:

1. **Provision new VPS** (same specs as original)
2. **Install Docker and Docker Compose**
3. **Clone repository**: `git clone https://github.com/yourusername/podforger.git`
4. **Restore environment variables**: Copy `.env.prod` from secure backup
5. **Restore PostgreSQL backup**: Follow restore procedure above
6. **Restore audio files**: `rsync -avz /mnt/backups/audio/ /mnt/audio_storage/`
7. **Start services**: `docker-compose -f docker-compose.prod.yml up -d`
8. **Verify health**: Check all health endpoints and test functionality
9. **Update DNS** (if IP changed)

**Recovery Time Objective (RTO)**: < 2 hours
**Recovery Point Objective (RPO)**: < 24 hours (daily backups)

---

## Monitoring & Health Checks

### Health Check Endpoints

**Backend Health Check**:

```python
# app/api/health.py
from fastapi import APIRouter, status
from sqlalchemy import text
from app.core.database import get_db

router = APIRouter()

@router.get("/health", status_code=status.HTTP_200_OK)
async def health_check():
    """Basic health check"""
    return {
        "status": "healthy",
        "service": "podforger-backend"
    }

@router.get("/health/db", status_code=status.HTTP_200_OK)
async def database_health():
    """Database connectivity check"""
    async with get_db() as db:
        result = await db.execute(text("SELECT 1"))
        if result.scalar() == 1:
            return {"status": "healthy", "database": "connected"}
        else:
            return {"status": "unhealthy", "database": "error"}

@router.get("/health/services", status_code=status.HTTP_200_OK)
async def services_health():
    """Check external service connectivity"""
    import httpx

    services = {
        "ollama": OLLAMA_URL,
        "audio_api": AUDIO_API_URL,
        "trafilatura": TRAFILATURA_API_URL,
        "langfuse": LANGFUSE_URL
    }

    results = {}
    async with httpx.AsyncClient(timeout=5.0) as client:
        for name, url in services.items():
            try:
                response = await client.get(f"{url}/health")
                results[name] = "healthy" if response.status_code == 200 else "unhealthy"
            except Exception as e:
                results[name] = f"error: {str(e)}"

    return {"status": "partial" if any(v != "healthy" for v in results.values()) else "healthy", "services": results}
```

### Docker Health Checks

Configured in docker-compose files:

```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 40s
```

### Monitoring Script

**File**: `scripts/monitor.sh`

```bash
#!/bin/bash

# Check all health endpoints
SERVICES=(
    "http://localhost:8000/health|Backend API"
    "http://localhost:3000|Frontend"
    "http://localhost:5432|PostgreSQL"
)

for service in "${SERVICES[@]}"; do
    IFS='|' read -r url name <<< "$service"

    if curl -sf "$url" > /dev/null; then
        echo "✅ $name is healthy"
    else
        echo "❌ $name is down"
        # Send alert (email, Slack, etc.)
    fi
done
```

**Cron Job**:

```cron
# Monitor services every 5 minutes
*/5 * * * * /path/to/scripts/monitor.sh
```

---

## Deployment Procedures

### Initial Production Deployment

```bash
# 1. Provision VPS (e.g., DigitalOcean, Hetzner, Linode)
#    - 4 vCPU, 8GB RAM, 80GB SSD
#    - Ubuntu 22.04 LTS

# 2. Install Docker and Docker Compose
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# 3. Install Tailscale
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up

# 4. Clone repository
git clone https://github.com/yourusername/podforger.git
cd podforger

# 5. Create production environment file
cp .env.example .env.prod
nano .env.prod  # Fill in production values

# 6. Set proper permissions
chmod 600 .env.prod

# 7. Obtain SSL certificates (HTTP only first)
docker-compose -f docker-compose.prod.yml up -d nginx
docker-compose -f docker-compose.prod.yml run --rm certbot certonly \
    --webroot --webroot-path=/var/www/certbot \
    --email admin@podforger.com --agree-tos --no-eff-email \
    -d podforger.com -d www.podforger.com -d api.podforger.com

# 8. Start all services
docker-compose -f docker-compose.prod.yml up -d

# 9. Run database migrations
docker-compose -f docker-compose.prod.yml exec backend alembic upgrade head

# 10. Create admin user
docker-compose -f docker-compose.prod.yml exec backend python -m app.scripts.create_admin

# 11. Verify deployment
curl https://api.podforger.com/health
curl https://podforger.com

# 12. Set up monitoring and backups
crontab -e
# Add backup and monitoring cron jobs
```

### Update Deployment (Zero-Downtime)

```bash
# 1. Pull latest code
git pull origin main

# 2. Rebuild images
docker-compose -f docker-compose.prod.yml build

# 3. Run database migrations (before deploying new code)
docker-compose -f docker-compose.prod.yml exec backend alembic upgrade head

# 4. Rolling update of backend
docker-compose -f docker-compose.prod.yml up -d --no-deps --build backend

# 5. Rolling update of workers (one at a time)
docker-compose -f docker-compose.prod.yml up -d --no-deps --build worker-1
sleep 10
docker-compose -f docker-compose.prod.yml up -d --no-deps --build worker-2
sleep 10
docker-compose -f docker-compose.prod.yml up -d --no-deps --build worker-3

# 6. Update frontend
docker-compose -f docker-compose.prod.yml up -d --no-deps --build frontend

# 7. Verify health
curl https://api.podforger.com/health
```

### Rollback Procedure

```bash
# 1. Find previous working commit
git log --oneline -10

# 2. Checkout previous commit
git checkout <commit-hash>

# 3. Rebuild and deploy
docker-compose -f docker-compose.prod.yml build
docker-compose -f docker-compose.prod.yml up -d

# 4. Rollback database migrations if needed
docker-compose -f docker-compose.prod.yml exec backend alembic downgrade -1

# 5. Verify rollback
curl https://api.podforger.com/health
```

---

## Summary

This infrastructure design provides:

- ✅ **Simple Development Environment**: Single `docker-compose.dev.yml` for local development
- ✅ **Production-Ready Deployment**: Scalable production setup with 3 workers
- ✅ **Hybrid Architecture**: Cost optimization using home server for GPU workloads
- ✅ **Security**: SSL/TLS, encrypted tunneling, secrets management
- ✅ **Reliability**: Health checks, automated backups, disaster recovery procedures
- ✅ **Monitoring**: Health endpoints, automated monitoring scripts
- ✅ **Maintainability**: Clear deployment procedures, rollback strategies

### Next Steps

1. ✅ **Phase 0 Task 4 Complete**: Infrastructure documentation created
2. ⏸️ **Phase 0 Task 5**: Create `docs/observability-guide.md` (logging, Langfuse integration)
3. ⏸️ **Phase 0 Task 6**: Update `CLAUDE.md` with TDD enforcement
4. ⏸️ **Phase 0 Task 7**: Create `CONTRIBUTING.md` (development workflow)
5. ⏸️ **Phase 0 Task 8**: Create `docs/api-design.md` (REST API specifications)
