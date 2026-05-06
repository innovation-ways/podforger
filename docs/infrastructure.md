# PodForger Infrastructure Documentation

**Last Updated**: 2026-01-26
**Status**: 🎉 **LIVE IN PRODUCTION** at [podforger.com](https://podforger.com)
**Phase**: All phases complete - Production deployment active

## Current Infrastructure Status

| Component | Status | Notes |
|-----------|--------|-------|
| PostgreSQL 15+ | ✅ Operational | 59 tables, 77+ migrations |
| FastAPI Backend | ✅ Operational | 51 API files, 94 services |
| Next.js Frontend | ✅ Operational | 64 pages, 214 components |
| TTS Services | ✅ Operational | Multi-provider: VibeVoice + Chatterbox on RTX 5090 |
| Ollama LLM | ✅ Operational | Production models via home server |
| Langfuse | ✅ Operational | LLM observability on VPS (dev on home server) |
| Tailscale VPN | ✅ Operational | VPS ↔ Home server secure tunnel |
| Production VPS | ✅ **LIVE** | Dokploy deployment active |
| Audio Storage | ✅ **LIVE** | Cloudflare R2 (S3-compatible) |
| Domain | ✅ **LIVE** | podforger.com with SSL |
| Uptime Kuma | ✅ **LIVE** | Monitoring and alerting at status.podforger.com |
| Database Backups | ✅ Operational | Daily backups to Cloudflare R2, 30-day retention |

## Production Deployment Stack

| Layer | Technology | Cost/Month | Notes |
|-------|------------|------------|-------|
| VPS | Hetzner CX33 | ~€5.49 (~$6) | 4 vCPU, 8GB RAM, 80GB SSD |
| PaaS | Dokploy | $0 | Self-hosted, open-source |
| Reverse Proxy | Traefik | $0 | Built into Dokploy, auto-SSL |
| Audio Storage | Cloudflare R2 | ~$1-2 | Zero egress, S3-compatible |
| Monitoring | Uptime Kuma | $0 | Self-hosted on Dokploy |
| LLM Observability | Langfuse | $0 | Self-hosted on Dokploy |
| **Total** | | **~$7-8/month** | ~90% savings vs traditional cloud |

> **See Also**: [PRODUCTION_DEPLOYMENT_GUIDE.md](./PRODUCTION_DEPLOYMENT_GUIDE.md) for step-by-step setup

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

### Production Environment (Hetzner VPS + Home Server + R2)

```
┌─────────────────────────────────────────────────────────────────────┐
│  HETZNER CX33 VPS (4 vCPU, 8GB RAM, 80GB SSD) - ~$6/month          │
├─────────────────────────────────────────────────────────────────────┤
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │  Dokploy (Self-hosted PaaS)                                   │  │
│  │  ┌─────────────────────────────────────────────────────────┐  │  │
│  │  │  Traefik (Automatic SSL + Reverse Proxy)                │  │  │
│  │  │  - Port 80/443 (Auto Let's Encrypt)                     │  │  │
│  │  └─────────────────────────────────────────────────────────┘  │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │  │
│  │  │  PostgreSQL  │  │  FastAPI     │  │  Worker x3   │        │  │
│  │  │  Port: 5432  │  │  Port: 8000  │  │  Background  │        │  │
│  │  └──────────────┘  └──────────────┘  └──────────────┘        │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │  │
│  │  │  Next.js     │  │ Uptime Kuma  │  │  Langfuse    │        │  │
│  │  │  Port: 3000  │  │ Port: 3001   │  │  Port: 3100  │        │  │
│  │  └──────────────┘  └──────────────┘  └──────────────┘        │  │
│  │  ┌──────────────┐                                             │  │
│  │  │ Langfuse DB  │                                             │  │
│  │  │ PostgreSQL   │                                             │  │
│  │  └──────────────┘                                             │  │
│  └───────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
           │                                        │
           │ Tailscale VPN (100.x.x.x)             │ HTTPS
           │ Encrypted mesh network                │
           ▼                                        ▼
┌──────────────────────────────┐     ┌──────────────────────────────┐
│  HOME SERVER                 │     │  CLOUDFLARE R2               │
│  (Ryzen 9 9950X, RTX 5090)  │     │  Audio File Storage          │
├──────────────────────────────┤     ├──────────────────────────────┤
│  ┌─────────┐ ┌─────────┐    │     │  - S3-compatible API         │
│  │ Ollama  │ │Audio API│    │     │  - Zero egress fees          │
│  │ :11434  │ │  :5055  │    │     │  - ~$1-2/month               │
│  └─────────┘ └─────────┘    │     │  - podforger-audio bucket    │
│  ┌─────────┐ ┌─────────┐    │     └──────────────────────────────┘
│  │Trafilat.│ │Langfuse │    │
│  │  :3002  │ │  :3001  │    │
│  └─────────┘ └─────────┘    │     (Development use only)
└──────────────────────────────┘
```

**Why Dokploy + Hetzner?**
- 🔄 **Dokploy**: Open-source PaaS with Docker Compose support, built-in backups, Traefik for SSL
- 💰 **Hetzner**: European provider with excellent price/performance (~90% cheaper than DigitalOcean)
- ☁️ **Cloudflare R2**: S3-compatible with zero egress fees (critical for audio streaming)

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

> **Full Setup Guide**: See [PRODUCTION_DEPLOYMENT_GUIDE.md](./PRODUCTION_DEPLOYMENT_GUIDE.md) for step-by-step instructions.

### Platform Overview

PodForger uses **Dokploy** as a self-hosted PaaS on **Hetzner VPS**:

- **Dokploy Dashboard**: `https://YOUR_SERVER_IP:3000` (initial setup)
- **Traefik**: Automatically manages SSL via Let's Encrypt
- **Docker Compose**: Native support - deploy directly from GitHub repo

### Docker Compose Configuration (Dokploy)

**File**: `docker-compose.dokploy.yml`

```yaml
version: '3.8'

services:
  # PostgreSQL Database (managed by Dokploy)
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
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER}"]
      interval: 30s
      timeout: 10s
      retries: 5
    networks:
      - podforger-net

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
      # Langfuse (VPS internal service)
      - LANGFUSE_URL=${LANGFUSE_URL}
      - LANGFUSE_SECRET_KEY=${LANGFUSE_SECRET_KEY}
      - LANGFUSE_PUBLIC_KEY=${LANGFUSE_PUBLIC_KEY}
      # Cloudflare R2 Storage
      - STORAGE_MODE=s3
      - S3_EPISODE_BUCKET=${R2_BUCKET_NAME}
      - AWS_ACCESS_KEY_ID=${R2_ACCESS_KEY_ID}
      - AWS_SECRET_ACCESS_KEY=${R2_SECRET_ACCESS_KEY}
      - S3_ENDPOINT_URL=${R2_ENDPOINT_URL}
      - AWS_REGION=auto
      # Email, Stripe, etc.
      - SMTP_HOST=${SMTP_HOST}
      - SMTP_PORT=${SMTP_PORT}
      - SMTP_USER=${SMTP_USER}
      - SMTP_PASSWORD=${SMTP_PASSWORD}
      - STRIPE_SECRET_KEY=${STRIPE_SECRET_KEY}
      - STRIPE_WEBHOOK_SECRET=${STRIPE_WEBHOOK_SECRET}
    networks:
      - podforger-net
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.backend.rule=Host(`api.podforger.com`)"
      - "traefik.http.routers.backend.entrypoints=websecure"
      - "traefik.http.routers.backend.tls.certresolver=letsencrypt"
      - "traefik.http.services.backend.loadbalancer.server.port=8000"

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
      - STORAGE_MODE=s3
      - S3_EPISODE_BUCKET=${R2_BUCKET_NAME}
      - AWS_ACCESS_KEY_ID=${R2_ACCESS_KEY_ID}
      - AWS_SECRET_ACCESS_KEY=${R2_SECRET_ACCESS_KEY}
      - S3_ENDPOINT_URL=${R2_ENDPOINT_URL}
    networks:
      - podforger-net
    command: python -m app.worker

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
      - STORAGE_MODE=s3
      - S3_EPISODE_BUCKET=${R2_BUCKET_NAME}
      - AWS_ACCESS_KEY_ID=${R2_ACCESS_KEY_ID}
      - AWS_SECRET_ACCESS_KEY=${R2_SECRET_ACCESS_KEY}
      - S3_ENDPOINT_URL=${R2_ENDPOINT_URL}
    networks:
      - podforger-net
    command: python -m app.worker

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
      - STORAGE_MODE=s3
      - S3_EPISODE_BUCKET=${R2_BUCKET_NAME}
      - AWS_ACCESS_KEY_ID=${R2_ACCESS_KEY_ID}
      - AWS_SECRET_ACCESS_KEY=${R2_SECRET_ACCESS_KEY}
      - S3_ENDPOINT_URL=${R2_ENDPOINT_URL}
    networks:
      - podforger-net
    command: python -m app.worker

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
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.frontend.rule=Host(`podforger.com`) || Host(`www.podforger.com`)"
      - "traefik.http.routers.frontend.entrypoints=websecure"
      - "traefik.http.routers.frontend.tls.certresolver=letsencrypt"
      - "traefik.http.services.frontend.loadbalancer.server.port=3000"

volumes:
  postgres_data:

networks:
  podforger-net:
    driver: bridge
```

**Key Differences from Traditional Approach**:
- ❌ No Nginx container - Traefik handles reverse proxy (built into Dokploy)
- ❌ No Certbot container - Traefik auto-manages SSL certificates
- ❌ No `audio_files` volume - Files stored in Cloudflare R2
- ✅ Traefik labels for automatic routing and SSL
- ✅ R2 environment variables for S3-compatible storage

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
**Status**: ✅ Deployed on VPS for production, home server for development

**Deployment**:
- **Production**: Dokploy compose service on VPS (langfuse/langfuse:2.95.1)
  - Dedicated PostgreSQL database managed by Dokploy
  - Internal-only access via dokploy-network (port 3100)
  - Access via SSH tunnel for dashboard
  - Connected to backend via internal Docker hostname
- **Development**: Home server (localhost:3001)
  - Used for local development and testing
  - Shared database with development backend

**Production Configuration**:
```bash
# Backend connects via Docker network
LANGFUSE_URL=http://langfuse:3100
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_PUBLIC_KEY=pk-lf-...
```

**Development Configuration**:
```bash
# Connect to containerized Langfuse
LANGFUSE_URL=http://langfuse:3001
LANGFUSE_SECRET_KEY=sk-lf-dev-...
LANGFUSE_PUBLIC_KEY=pk-lf-dev-...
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

# Langfuse runs on VPS - use Docker internal hostname
LANGFUSE_URL=http://langfuse:3100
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

# Langfuse (VPS internal service)
LANGFUSE_URL=http://langfuse:3100

# ============================================
# CLOUDFLARE R2 STORAGE (Audio Files)
# ============================================
STORAGE_MODE=s3
R2_BUCKET_NAME=podforger-audio
R2_ACCESS_KEY_ID=<FROM_R2_API_TOKEN>
R2_SECRET_ACCESS_KEY=<FROM_R2_API_TOKEN>
R2_ENDPOINT_URL=https://<ACCOUNT_ID>.r2.cloudflarestorage.com
R2_PUBLIC_URL=https://audio.podforger.com

# S3-compatible aliases (used by boto3)
S3_EPISODE_BUCKET=podforger-audio
AWS_ACCESS_KEY_ID=${R2_ACCESS_KEY_ID}
AWS_SECRET_ACCESS_KEY=${R2_SECRET_ACCESS_KEY}
S3_ENDPOINT_URL=${R2_ENDPOINT_URL}
AWS_REGION=auto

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

# ============================================
# LANGFUSE (LLM OBSERVABILITY)
# ============================================
# Development: Container service
# Production: VPS internal service (http://langfuse:3100)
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

### Automatic SSL via Traefik (Dokploy)

With Dokploy, SSL certificates are **automatically managed** by Traefik:

1. **No manual certificate setup required**
2. **Automatic Let's Encrypt integration**
3. **Auto-renewal before expiration**
4. **HTTP to HTTPS redirect handled automatically**

### How It Works

Traefik labels in `docker-compose.dokploy.yml` configure routing:

```yaml
labels:
  - "traefik.enable=true"
  - "traefik.http.routers.backend.rule=Host(`api.podforger.com`)"
  - "traefik.http.routers.backend.entrypoints=websecure"
  - "traefik.http.routers.backend.tls.certresolver=letsencrypt"
  - "traefik.http.services.backend.loadbalancer.server.port=8000"
```

**Key Labels**:
- `entrypoints=websecure`: Use HTTPS (port 443)
- `tls.certresolver=letsencrypt`: Auto-obtain SSL from Let's Encrypt
- `Host()`: Domain routing rule

### DNS Configuration

Before deploying, configure DNS A records pointing to Hetzner VPS IP:

| Type | Name | Value | TTL |
|------|------|-------|-----|
| A | @ | YOUR_HETZNER_IP | 3600 |
| A | www | YOUR_HETZNER_IP | 3600 |
| A | api | YOUR_HETZNER_IP | 3600 |
| A | status | YOUR_HETZNER_IP | 3600 |
| A | audio | (Cloudflare R2 custom domain) | Auto |

### Legacy Nginx Configuration (Reference Only)

> **Note**: The following Nginx configuration is kept for reference only. With Dokploy, Traefik handles all reverse proxy and SSL duties automatically.

<details>
<summary>Click to expand legacy Nginx config</summary>

```nginx
# HTTP - Redirect to HTTPS
server {
    listen 80;
    server_name podforger.com www.podforger.com api.podforger.com;
    location / {
        return 301 https://$host$request_uri;
    }
}

# HTTPS - Frontend
server {
    listen 443 ssl http2;
    server_name podforger.com www.podforger.com;
    ssl_certificate /etc/letsencrypt/live/podforger.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/podforger.com/privkey.pem;
    location / {
        proxy_pass http://frontend:3000;
    }
}

# HTTPS - Backend API
server {
    listen 443 ssl http2;
    server_name api.podforger.com;
    ssl_certificate /etc/letsencrypt/live/api.podforger.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.podforger.com/privkey.pem;
    location / {
        proxy_pass http://backend:8000;
    }
}
```

</details>

---

## Backup & Disaster Recovery

### Dokploy Built-in Backups (Active)

Dokploy provides **native database backup** functionality with S3-compatible storage destinations (including Cloudflare R2).

**Status**: ✅ **Operational** - Backups configured and tested

#### Current Configuration

**S3 Destination** (Settings → S3 Destinations):
- **Name**: `r2-backups`
- **Endpoint**: `https://<ACCOUNT_ID>.r2.cloudflarestorage.com`
- **Bucket**: `podforger-backups`
- **Region**: `auto`
- **Access Keys**: Configured from R2 API token
- **Status**: Active and verified

**Backup Schedule**:
- **Frequency**: Daily at 00:00 (midnight)
- **Retention Period**: 30 days
- **Storage Destination**: Cloudflare R2 (`podforger-backups`)
- **Last Successful Backup**: Verified operational
- **Recovery**: Tested and confirmed working

#### Key Benefits
- ✅ **Zero egress fees** with R2
- ✅ **Automatic scheduling** through UI
- ✅ **One-click restore** from Dokploy dashboard
- ✅ **No custom scripts** required
- ✅ **Encrypted at rest** in R2
- ✅ **Recovery tested** and validated

### Manual Backup Script (Alternative)

For cases where you need manual backup control:

**File**: `scripts/backup_postgres.sh`

```bash
#!/bin/bash

# Configuration
BACKUP_DIR="/tmp/backups"
CONTAINER_NAME="podforger-postgres"
DATE=$(date +%Y%m%d_%H%M%S)
R2_BUCKET="podforger-backups"

# Create backup
docker exec -t "$CONTAINER_NAME" pg_dumpall -c -U podforger | gzip > "$BACKUP_DIR/podforger_backup_$DATE.sql.gz"

# Upload to R2 (using AWS CLI with R2 endpoint)
aws s3 cp "$BACKUP_DIR/podforger_backup_$DATE.sql.gz" \
    "s3://$R2_BUCKET/postgres/podforger_backup_$DATE.sql.gz" \
    --endpoint-url "$R2_ENDPOINT_URL"

# Cleanup local backup
rm "$BACKUP_DIR/podforger_backup_$DATE.sql.gz"

echo "$(date): Backup uploaded to R2" >> /var/log/podforger/backup.log
```

### Database Restore Procedure

#### Via Dokploy Dashboard (Recommended)

1. Navigate to **Databases → PostgreSQL → Backups**
2. Select the backup to restore from the list
3. Click **Restore** button
4. Confirm the restoration
5. Dokploy handles the entire restore process automatically

**Note**: This method has been tested and verified working.

#### Manual Restore (Alternative)

```bash
# 1. Stop all services except PostgreSQL
docker-compose -f docker-compose.prod.yml stop backend worker-1 worker-2 worker-3 frontend

# 2. Download backup from R2
aws s3 cp s3://podforger-backups/postgres/podforger_backup_YYYYMMDD_HHMMSS.sql.gz /tmp/ \
    --endpoint-url "$R2_ENDPOINT_URL"

# 3. Decompress backup
gunzip /tmp/podforger_backup_YYYYMMDD_HHMMSS.sql.gz

# 4. Restore database
docker exec -i podforger-postgres psql -U podforger < /tmp/podforger_backup_YYYYMMDD_HHMMSS.sql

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
**Recovery Point Objective (RPO)**: < 24 hours (automated daily backups at 00:00)

---

## Monitoring & Health Checks

### Uptime Kuma (Production Monitoring)

PodForger uses **Uptime Kuma** for comprehensive service monitoring and alerting.

**Deployment**:
- **Platform**: Dokploy (Docker container)
- **Image**: `louislam/uptime-kuma:1`
- **Access**: https://status.podforger.com
- **Status**: ✅ Operational
- **Credentials**: Managed securely (not documented in public files)

**SSL Configuration**:
- Let's Encrypt certificate provisioned via Traefik
- Note: Initial deployment may require Traefik restart to trigger ACME challenge

#### Configured Monitors

| Monitor | Type | Target | Interval | What it checks |
|---------|------|--------|----------|----------------|
| Backend API Health | HTTP(s) | https://api.podforger.com/health | 60s | Backend API reachable, returns 200 |
| Frontend Website | HTTP(s) | https://podforger.com | 60s | Next.js frontend reachable, returns 200 |
| Ollama LLM Service | HTTP(s) | http://100.109.170.23:11434/api/tags | 60s | Ollama on home server via Tailscale |
| TTS Chatterbox Turbo | HTTP(s) | http://100.109.170.23:8000/api/health | 60s | TTS worker on home server via Tailscale |

**Monitor Features**:
- ✅ **HTTP Status Checks**: Verify service responds with 200 OK
- ✅ **Response Time Tracking**: Monitor latency trends
- ✅ **Uptime Statistics**: 24h/7d/30d availability metrics
- ✅ **Historical Data**: Incident timeline and recovery tracking

**Pending Configuration**:
- ⏸️ **Notification Channels**: Email, Discord, Slack alerts (not yet configured)
- ⏸️ **Public Status Page**: User-facing status dashboard (not yet enabled)

### Health Check Endpoints

**Backend Comprehensive Health Check**:

The backend provides a comprehensive `/health` endpoint that checks all critical and optional dependencies.

**Implementation**: `backend/app/main.py`

```python
@app.get("/health", tags=["health"])
async def health_check():
    """
    Comprehensive health check endpoint

    Returns:
        - status: "healthy" | "degraded" | "unhealthy"
        - checks: Individual service statuses
        - response_time_ms: Total check duration

    Status Levels:
        - healthy: All services operational
        - degraded: Optional services down (Ollama, TTS)
        - unhealthy: Critical services down (PostgreSQL)
    """
    start_time = time.time()
    checks = {}

    # PostgreSQL (critical)
    try:
        async with get_db() as db:
            await db.execute(text("SELECT 1"))
            checks["database"] = "up"
    except Exception as e:
        checks["database"] = "down"
        logger.error(f"Database health check failed: {e}")

    # Ollama (optional)
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{OLLAMA_URL}/api/tags")
            checks["ollama"] = "up" if response.status_code == 200 else "down"
    except Exception:
        checks["ollama"] = "down"

    # TTS (optional)
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{AUDIO_API_URL}/health")
            checks["tts"] = "up" if response.status_code == 200 else "down"
    except Exception:
        checks["tts"] = "down"

    # Determine overall status
    if checks["database"] == "down":
        status = "unhealthy"
    elif checks["ollama"] == "down" or checks["tts"] == "down":
        status = "degraded"
    else:
        status = "healthy"

    response_time = (time.time() - start_time) * 1000

    return {
        "status": status,
        "checks": checks,
        "response_time_ms": round(response_time, 2)
    }
```

**Health Status Levels**:
- `healthy`: All services operational (database + Ollama + TTS)
- `degraded`: Critical services up, optional services down (e.g., TTS unavailable)
- `unhealthy`: Critical services down (e.g., database connection failed)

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

### Legacy Monitoring Script (Reference)

**File**: `scripts/monitor.sh`

> **Note**: This script is superseded by Uptime Kuma but kept for reference.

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

### Known Issues

#### TTS Service Port Mismatch

**Issue**: Backend environment variable `AUDIO_API_URL` is set to port 5055, but the `chatterbox-turbo` TTS service listens on port 8000.

**Impact**: The `/health` endpoint reports TTS as "down" and returns "degraded" status even when TTS is operational.

**Current Workaround**: Uptime Kuma monitors TTS directly on port 8000.

**Resolution**: Update backend environment variable to use correct port:
```bash
# Update in production .env
AUDIO_API_URL=http://100.109.170.23:8000  # Corrected port
```

---

## Deployment Procedures

> **Full Step-by-Step Guide**: See [PRODUCTION_DEPLOYMENT_GUIDE.md](./PRODUCTION_DEPLOYMENT_GUIDE.md)

### Initial Production Deployment (Dokploy)

```bash
# 1. Provision Hetzner CX33 VPS
#    - 4 vCPU, 8GB RAM, 80GB SSD (~€5.49/month)
#    - Ubuntu 22.04 LTS

# 2. Install Tailscale (for home server connectivity)
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up

# 3. Install Dokploy
curl -sSL https://dokploy.com/install.sh | sh

# 4. Access Dokploy Dashboard
#    Open: https://YOUR_SERVER_IP:3000
#    Create admin account

# 5. Configure S3 Destination (Cloudflare R2)
#    Settings → S3 Destinations → Add R2 bucket

# 6. Create Compose Project in Dokploy
#    - Connect GitHub repository
#    - Select docker-compose.dokploy.yml
#    - Add environment variables

# 7. Configure DNS
#    Add A records for podforger.com, api.podforger.com, www.podforger.com

# 8. Deploy via Dokploy UI
#    Click "Deploy" - Dokploy handles the rest

# 9. Run database migrations
docker exec -it podforger-backend alembic upgrade head

# 10. Create admin user
docker exec -it podforger-backend python -m app.scripts.create_admin

# 11. Verify backup configuration
#    Databases → PostgreSQL → Backups (should show active schedule)

# 12. Verify deployment
curl https://api.podforger.com/health
curl https://podforger.com
```

### Update Deployment (Via Dokploy)

**Option 1: GitHub Auto-Deploy (Recommended)**
- Push to main branch → Dokploy auto-deploys via webhook
- Zero-downtime rolling updates

**Option 2: Manual Deploy**
```bash
# In Dokploy Dashboard:
# 1. Navigate to your Compose project
# 2. Click "Deploy" button
# 3. Monitor logs for any issues
```

**Database Migrations**:
```bash
# After deploy, run migrations if needed
docker exec -it podforger-backend alembic upgrade head
```

### Rollback Procedure

**Via Dokploy Dashboard**:
1. Navigate to **Compose Project → Deployments**
2. Select previous successful deployment
3. Click **Rollback**

**Via Git (Manual)**:
```bash
# 1. SSH into server
ssh root@YOUR_HETZNER_IP

# 2. Find previous commit
git -C /app/podforger log --oneline -10

# 3. Checkout previous commit
git -C /app/podforger checkout <commit-hash>

# 4. Redeploy via Dokploy or:
cd /app/podforger && docker compose -f docker-compose.dokploy.yml up -d --build

# 5. Rollback migrations if needed
docker exec -it podforger-backend alembic downgrade -1
```

### Emergency Procedures

**Service Down**:
```bash
# Check Dokploy status
dokploy status

# Restart all services
docker compose -f docker-compose.dokploy.yml restart

# Check logs
docker logs podforger-backend --tail 100
```

**Database Recovery**:
```bash
# Via Dokploy Dashboard:
# Databases → PostgreSQL → Backups → Select backup → Restore

# Manual restore from R2:
aws s3 cp s3://podforger-backups/postgres/latest.sql.gz /tmp/ \
    --endpoint-url "$R2_ENDPOINT_URL"
gunzip /tmp/latest.sql.gz
docker exec -i podforger-postgres psql -U podforger < /tmp/latest.sql
```

---

## Summary

This infrastructure design provides:

- ✅ **Simple Development Environment**: Single `docker-compose.dev.yml` for local development
- ✅ **Cost-Optimized Production**: Dokploy on Hetzner (~$6/month) + R2 (~$1-2/month) = ~$8/month total
- ✅ **Hybrid Architecture**: Home server for GPU workloads, cloud VPS for web services
- ✅ **Zero-Config SSL**: Traefik auto-manages Let's Encrypt certificates
- ✅ **Built-in Backups**: Dokploy native backup to S3-compatible R2
- ✅ **Simple Deployments**: GitHub push → auto-deploy via Dokploy webhook
- ✅ **Production Monitoring**: Uptime Kuma tracks all services (frontend, backend, LLM, TTS)
- ✅ **Comprehensive Health Checks**: Three-tier status system (healthy/degraded/unhealthy)
- ✅ **Reliability**: Automated monitoring, backup procedures, disaster recovery
- ✅ **Scalability**: Easy to upgrade VPS tier or add workers

### Cost Comparison

| Approach | Monthly Cost | Notes |
|----------|--------------|-------|
| **Dokploy + VPS + R2** | ~$8 | ✅ Current production setup |
| DigitalOcean + Spaces | ~$60-100 | Similar specs |
| Vercel + Supabase | ~$45-80 | Serverless limits |
| AWS/GCP | ~$100-200 | Enterprise features |

### Key Documentation

| Document | Purpose |
|----------|---------|
| [PRODUCTION_DEPLOYMENT_GUIDE.md](./PRODUCTION_DEPLOYMENT_GUIDE.md) | Step-by-step deployment |
| This file | Architecture reference |
| [CLAUDE.md](../CLAUDE.md) | Development guidelines |

### Completed Milestones

1. ✅ **Infrastructure Documentation**: Complete
2. ✅ **VPS Setup**: Dokploy deployment active
3. ✅ **Cloudflare R2 Setup**: Audio storage operational
4. ✅ **Dokploy Installation**: Running on production VPS
5. ✅ **Production Deployment**: PodForger live at podforger.com (2026-01-26)
6. ✅ **Monitoring & Alerting**: Uptime Kuma deployed at status.podforger.com (2026-02-01)
7. ✅ **Database Backup Automation**: Daily backups to R2 operational (2026-02-01)
8. ✅ **LLM Observability**: Langfuse deployed on VPS (2026-02-02)

### Remaining Tasks

1. ⏸️ **Alerting Configuration**: Set up notification channels in Uptime Kuma (email, Discord, Slack)
2. ⏸️ **Public Status Page**: Enable user-facing status dashboard
3. ⏸️ **TTS Port Configuration Fix**: Update AUDIO_API_URL to use correct port 8000
