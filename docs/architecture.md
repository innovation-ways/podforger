# PodForger System Architecture

**Purpose**: Complete system architecture documentation including components, data flows, and technology decisions

**Last Updated**: 2026-02-01
**Status**: 🎉 **LIVE IN PRODUCTION** at [podforger.com](https://podforger.com)
**Version**: 2.1
**Recent Changes**:
- ✅ **LANGFUSE PRODUCTION DEPLOYMENT** (2026-02-02): Langfuse LLM observability deployed to Dokploy VPS with dedicated PostgreSQL
- ✅ **MONITORING & ALERTING** (2026-02-01): Uptime Kuma deployed at status.podforger.com
- ✅ **PRODUCTION LAUNCH** (2026-01-26): Successfully deployed to production
- ✅ Phase 1 Complete: 51 API files, 94 services, 34 models
- ✅ Phase 2 Complete: 214 UI components, 64 pages (100%)
- ✅ Phase 3 Complete: Distribution & Advanced features (100%)
- ✅ Phase 4 Complete: Payments & Monetization (100%)
- ✅ Phase 5 Complete: Polish & Launch (100%)
- ✅ DD-16: Async TTS Job Architecture (production-ready)
- ✅ DD-F004: Podcast Creation Wizard (fully integrated)
- ✅ DD-F005: Advanced Admin Dashboard (React Admin, fully integrated)
- ✅ F085/F090: Multi-provider TTS architecture (tts_common, tts_vibevoice, tts_chatterbox)
- ✅ F070: NextAuth.js authentication with httpOnly cookies (secure)
- ✅ F098: Tests Enhancement (442 backend tests, 220 frontend tests)
- ✅ F103-F114: Article summary, news segment refactor, caster profile pics, scheduled visibility, TTS updates, Fish Speech, Dia TTS, OpenAI-compatible providers, parallel TTS, content area covers, Qwen3 TTS

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Architecture Principles](#architecture-principles)
3. [Technology Stack](#technology-stack)
4. [System Components](#system-components)
5. [Data Flow Diagrams](#data-flow-diagrams)
6. [Integration Architecture](#integration-architecture)
7. [Security Architecture](#security-architecture)
8. [Scalability & Performance](#scalability--performance)
9. [Monitoring & Observability](#monitoring--observability)
10. [Development Architecture](#development-architecture)

---

## System Overview

### High-Level Architecture

```
┌────────────────────────────────────────────────────────────────────┐
│                         PODFORGER SYSTEM                           │
├────────────────────────────────────────────────────────────────────┤
│                                                                    │
│  ┌──────────────────┐         ┌──────────────────┐                 │
│  │   FRONTEND       │◄────────┤   BACKEND API    │                 │
│  │   (Next.js 16)   │  HTTPS  │   (FastAPI)      │                 │
│  │   (React 19)     │         │                  │                 │
│  │  - User UI ✅    │         │  - 51 API files  │                 │
│  │  - Admin UI ✅   │         │  - 94 Services   │                 │
│  │  - Audio Player  │         │  - Auth/RBAC     │                 │
│  │  - 214 components│         │  - Multi-LLM     │                 │
│  └──────────────────┘         └────────┬─────────┘                 │
│                                        │                           │
│                                        │                           │
│  ┌──────────────────┐         ┌────────▼─────────┐                 │
│  │   WORKER         │◄────────┤   POSTGRESQL     │                 │
│  │   (Background)   │         │   (Database)     │                 │
│  │                  │         │                  │                 │
│  │  - RSS Fetch     │         │  - 34 Models     │◄────────────┐   │
│  │  - Classification│         │  - Task Queue    │             │   │
│  │  - Episode Gen   │         │  - 77 Migrations │             │   │
│  └──────────────────┘         └──────────────────┘             │   │
│                                                                │   │
│                                                                │   │ 
│  ┌──────────────────────────────────────────────────┐          │   │
│  │         STANDALONE TTS SERVICE                   │          │   │
│  │         (Docker Container - Home GPU Server)     │          │   │
│  ├──────────────────────────────────────────────────┤          │   │
│  │  ┌──────────────┐  ┌──────────────┐              │          │   │
│  │  │  TTS WORKER  │  │  VIBEVOICE   │              │          │   │
│  │  │              │  │   ENGINE     │              │          │   │
│  │  │  - Poll DB   │─>│  - Audio Gen │              │          │   │
│  │  │  - Process   │  │  - GPU Accel │              │          │   │
│  │  │  - Concat    │  │  - Multi-Spk │              │          │   │
│  │  └──────┬───────┘  └──────────────┘              │          │   │
│  │         │                                        │          │   │
│  │         │         VPN (Tailscale)                │          │   │
│  │         └───────────────────────────────────────────────────┘   │
│  │                                                  │              │
│  │  [Home Server - RTX 5090 32GB]                   │              │
│  └──────────────────────────────────────────────────┘              │
│                                                                    │
│  ┌───────────────────────────────────────────────────┐             │
│  │         OTHER EXTERNAL SERVICES                   │             │
│  ├───────────────────────────────────────────────────┤             │
│  │  Ollama/LLM │ Trafilatura API │ OpenAI/Anthropic  │             │
│  │  [Cloud]    │ [Home Server]   │ [Cloud]           │             │
│  └───────────────────────────────────────────────────┘             │
│                                                                    │
└────────────────────────────────────────────────────────────────────┘
```

### Deployment Architecture (Hybrid Cloud)

```
┌─────────────────────────────────────────────────────────────────────┐
│  HOME SERVER (24/7 - AMD Ryzen 9950X, RTX 5090 32GB)                │
├─────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  ┌────────────────────────────────────────────────────────┐         │
│  │  PODFORGER-TTS (Standalone Docker Service)            │         │
│  │  ────────────────────────────────────────────────────  │         │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐│         │
│  │  │  TTS WORKER  │  │  VIBEVOICE   │  │ AUDIO PROC   ││         │
│  │  │              │  │   ENGINE     │  │  (FFmpeg)    ││         │
│  │  │ - Poll DB    │─>│ - 1.5B/7B   │─>│ - Normalize  ││         │
│  │  │ - Segment    │  │ - Multi-Spk  │  │ - Crossfade  ││         │
│  │  │ - Concat     │  │ - GPU Accel  │  │ - MP3 Conv   ││         │
│  │  └──────────────┘  └──────────────┘  └──────────────┘│         │
│  │                                                        │         │
│  │  Storage: /app/storage/ → Cloudflare R2 ✅             │         │
│  └────────────────────────────────────────────────────────┘         │
│                                                                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │
│  │   OLLAMA     │  │ TRAFILATURA  │  │   LANGFUSE   │              │
│  │   (LLM)      │  │    API       │  │  (Dev Only)  │              │
│  │              │  │              │  │              │              │
│  │ - qwen2.5    │  │ - Content    │  │ - Dev/Debug  │              │
│  │ - llama3     │  │   Extraction │  │ - Testing    │              │
│  │ - mistral    │  │              │  │              │              │
│  └──────────────┘  └──────────────┘  └──────────────┘              │
│                                                                       │
│  ┌──────────────┐  ┌──────────────┐                                 │
│  │  POSTGRESQL  │  │    GITEA     │                                 │
│  │  (Dev/Prod)  │  │   (Git)      │                                 │
│  │              │  │              │                                 │
│  │ - PodForger  │◄─┼─ TTS Access │  (VPN Secured)                  │
│  │   Database   │  │ - Private    │                                 │
│  │              │  │   Repos      │                                 │
│  └──────────────┘  └──────────────┘                                 │
│                                                                       │
│  Network: Tailscale VPN (TTS → DB) / Cloudflare Tunnel              │
│  Cost: $0/month (electricity only)                                   │
└─────────────────────────────────────────────────────────────────────┘
                              ▲
                              │ Tailscale VPN
                              │ (Encrypted Tunnel)
                              │
                              │ ┌─────────────────────────┐
                              │ │  TTS → DB Connection    │
                              │ │  - Read: podcasts,      │
                              │ │    episodes, casters    │
                              │ │  - R/W: episode_segments│
                              │ │  - Restricted user      │
                              │ └─────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────┐
│  CLOUD VPS (Hetzner/DigitalOcean - 4 vCPU, 8GB RAM)                 │
├─────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │
│  │   NGINX      │  │   FASTAPI    │  │    NEXT.JS   │              │
│  │  (Reverse    │  │   (Backend)  │  │  (Frontend)  │              │
│  │   Proxy)     │  │              │  │              │              │
│  │              │  │ - API Server │  │ - User UI    │              │
│  │ - SSL/TLS    │  │ - Auth       │  │ - Admin UI   │              │
│  │ - Load Bal   │  │ - REST       │  │ - SSR        │              │
│  └──────────────┘  └──────────────┘  └──────────────┘              │
│                                                                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │
│  │   WORKER     │  │ UPTIME KUMA  │  │   LANGFUSE   │              │
│  │  (Tasks)     │  │ (Monitoring) │  │ (Production) │              │
│  │              │  │              │  │              │              │
│  │ - RSS Fetch  │  │ - Health     │  │ - LLM Trace  │              │
│  │ - Classify   │  │   Checks     │  │ - Costs      │              │
│  │ - Episode Gen│  │ - Alerts     │  │ - Internal   │              │
│  └──────────────┘  │ - Dashboard  │  │   Access     │              │
│                     └──────────────┘  └──────────────┘              │
│                                                                       │
│  (NO LONGER: TTS generation - now handled by standalone service)     │
│  TTS now handled by standalone service on home server ──┐            │
│  Segments created → TTS polls DB                        │            │
│                                                          │            │
│  Cost: $50-150/month                                     │            │
└──────────────────────────────────────────────────────────┼────────────┘
                                                           │
                                DB-Driven Task Queue ──────┘
                                (episode_segments table)
```

---

## Architecture Principles

### Design Philosophy

1. **Simplicity First**
   - Monolithic application over microservices
   - Database-based queue over message brokers
   - Fewer moving parts, easier maintenance
   - Can extract services later if needed

2. **Cost Optimization**
   - Leverage home server for GPU-intensive tasks (TTS, LLM)
   - Cloud only for user-facing services
   - Zero-cost infrastructure for development
   - Scale cloud resources as user count demands

3. **Quality Over Speed**
   - TDD mandatory (80%+ coverage)
   - AI-driven development with quality gates
   - Comprehensive documentation
   - Security by design

4. **Developer Experience**
   - Clear separation of concerns
   - Type safety (TypeScript, Python type hints)
   - Auto-generated API documentation
   - Hot reloading in development

5. **Production Ready**
   - Observability from day one
   - Security hardening
   - Graceful degradation
   - Comprehensive error handling

---

## Technology Stack

### Backend Core

```yaml
Language: Python 3.11+
Framework: FastAPI 0.115+
ORM: SQLAlchemy 2.0 (async)
Database: PostgreSQL 15+
Migrations: Alembic
Validation: Pydantic V2

Key Libraries:
  - fastapi-users: Complete auth solution
  - asyncpg: Async PostgreSQL driver
  - structlog: Structured logging
  - langfuse: LLM observability
  - httpx: Async HTTP client
  - apscheduler: Task scheduling
```

**Rationale**:
- **FastAPI**: Modern, async-first, auto-docs, excellent performance
- **SQLAlchemy 2.0**: Mature ORM with async support, type safety
- **PostgreSQL**: Robust, supports JSONB, arrays, full-text search
- **Pydantic**: Runtime validation, auto-documentation

### Frontend

```yaml
Language: TypeScript 5+
Framework: Next.js 16 (App Router) ✅ IMPLEMENTED
UI Library: React 19 ✅ IMPLEMENTED
Styling: Tailwind CSS 4 ✅ IMPLEMENTED
Components: shadcn/ui (Radix UI) ✅ IMPLEMENTED
State: TanStack Query v5 ✅ IMPLEMENTED
Forms: React Hook Form + Zod ✅ IMPLEMENTED
Admin: React Admin v5.12.3 ✅ IMPLEMENTED

Key Libraries:
  - lucide-react: Icons
  - recharts: Charts/graphs
  - date-fns: Date manipulation
  - class-variance-authority: Component variants
  - playwright: E2E testing

Implementation Status:
  - 214 UI components implemented
  - 64 page files created
  - 34 custom hooks for API integration
  - 220 frontend test files
  - ✅ ~95% connected to backend APIs (F070 auth migration complete)
```

**Rationale**:
- **Next.js 16**: Server components, excellent DX, production-ready
- **React 19**: Latest features, improved performance
- **Tailwind CSS 4**: Rapid development, consistent design
- **shadcn/ui**: Beautiful, accessible, customizable components
- **React Admin**: Rapid admin dashboard development
- **TanStack Query**: Best-in-class API state management

### Infrastructure

```yaml
Containerization: Docker + Docker Compose
Orchestration: Dokploy (VPS deployment)
Reverse Proxy: Nginx / Traefik (via Dokploy)
Networking: Tailscale (VPN for TTS ↔ VPS), dokploy-network (Docker swarm overlay)
SSL: Let's Encrypt (automatic via Dokploy)
Monitoring: Uptime Kuma (VPS) + Langfuse (VPS production, home dev) + Structlog
Health Checks: /health endpoint (comprehensive service status)
Uptime Monitoring: status.podforger.com
Storage: Cloudflare R2 (S3-compatible)
Domains: podforger.com, api.podforger.com, status.podforger.com
```

### External Services

```yaml
TTS: VibeVoice (Self-hosted on RTX 5090)
LLM:
  - Ollama (self-hosted)
  - OpenAI GPT-4 (cloud)
  - Anthropic Claude (cloud)
Content Extraction: Trafilatura (self-hosted API)
Search: Tavily API (cloud)
Payments: Stripe
Email: SMTP (Postmark/Mailgun)
Social: Twitter, YouTube, Spotify APIs
```

### Development Tools

```yaml
Testing: pytest (backend), vitest (frontend)
Linting: ruff (Python), ESLint (TypeScript)
Formatting: ruff (Python), Prettier (TypeScript)
Type Checking: mypy (Python), built-in (TypeScript)
Pre-commit: Git hooks for quality gates
CI/CD: GitHub Actions (TBD)
```

---

## System Components

### Component Breakdown

#### 1. API Server (FastAPI)

**Responsibilities**:
- RESTful API endpoints
- JWT authentication
- Request validation (Pydantic)
- Business logic orchestration
- WebSocket support (future)

**Key Modules**:
```
backend/app/
├── api/
│   ├── auth.py          # Auth endpoints
│   ├── podcasts.py      # Podcast CRUD
│   ├── episodes.py      # Episode management
│   ├── admin/
│   │   ├── rss.py       # RSS source management
│   │   ├── casters.py   # Caster management
│   │   └── llm.py       # LLM config management
├── core/
│   ├── config.py        # Settings
│   ├── security.py      # Auth utilities
│   └── dependencies.py  # DI
├── models/              # SQLAlchemy models
├── schemas/             # Pydantic schemas
├── services/            # Business logic
└── main.py             # Application entry
```

**Performance Targets**:
- API response time: <500ms p95
- Throughput: 100+ req/s
- Database query time: <100ms p95

#### 2. Worker Process

**Responsibilities**:
- Poll task queue (PostgreSQL)
- Execute background tasks
- Retry failed tasks with exponential backoff
- Update task status

**Task Types**:
```python
RSS_FETCH = "rss_fetch"              # Fetch RSS feeds
CLASSIFY_ARTICLES = "classify"        # LLM classification
GENERATE_EPISODE = "generate_episode" # Full episode generation
GENERATE_SCRIPT = "generate_script"   # Segment script
GENERATE_AUDIO = "generate_audio"     # TTS generation
PROCESS_AUDIO = "process_audio"       # Normalize/concat
SEND_EMAIL = "send_email"            # Email notification
PUBLISH_SOCIAL = "publish_social"     # Social media post
```

**Worker Architecture**:
```
┌────────────────────────────────────┐
│         WORKER PROCESS             │
├────────────────────────────────────┤
│                                    │
│  1. Poll Queue (every 1 second)   │
│     SELECT * FROM task_queue      │
│     WHERE status = 'pending'      │
│     AND scheduled_at <= NOW()     │
│     ORDER BY priority, created    │
│     LIMIT 1 FOR UPDATE SKIP LOCKED│
│                                    │
│  2. Update Status to 'running'    │
│                                    │
│  3. Execute Task Handler          │
│     ├─ RSS Fetch Handler          │
│     ├─ Classification Handler     │
│     ├─ Episode Gen Handler        │
│     └─ ... (task registry)        │
│                                    │
│  4. Update Status                 │
│     ├─ Success: 'completed'       │
│     └─ Failure: retry or 'failed' │
│                                    │
│  5. Loop (goto step 1)            │
│                                    │
└────────────────────────────────────┘
```

**Retry Strategy**:
```python
retry_delays = [
    60,      # 1 minute
    300,     # 5 minutes
    900,     # 15 minutes
    3600,    # 1 hour
]
```

#### 3. Database (PostgreSQL)

**Schema Categories**:
- **Core Platform**: podcasts, episodes, segments, casters
- **Authentication**: users, subscriptions, permissions
- **Content**: rss_sources, rss_articles, article_content
- **Processing**: task_queue, classification_jobs
- **Audit**: audit_log, security_incidents
- **Analytics**: usage tracking, quality metrics

**Performance Optimizations**:
- Indexes on all foreign keys
- Composite indexes for query patterns
- JSONB for flexible metadata
- Arrays for simple many-to-many (caster IDs)
- Connection pooling (asyncpg)

**Backup Strategy**:
- ✅ Automated daily backups (operational via Dokploy)
  - Schedule: Daily at 00:00 (midnight)
  - Retention: 30 days
  - Storage: Cloudflare R2 bucket (podforger-backups)
- ✅ Point-in-time recovery enabled
- ✅ Offsite backup storage (Cloudflare R2)
- ✅ Restore testing completed and verified

#### 4. Frontend (Next.js)

**Route Structure**:
```
frontend/app/
├── (auth)/
│   ├── login/
│   ├── register/
│   └── reset-password/
├── dashboard/
│   ├── page.tsx                    # Podcast list
│   ├── podcasts/
│   │   ├── [id]/
│   │   │   ├── episodes/           # Episode list
│   │   │   ├── settings/           # Podcast config
│   │   │   └── publishing/         # Social integrations
│   └── billing/                    # Subscription management
├── admin/
│   ├── rss-sources/
│   ├── casters/
│   ├── llm-configs/
│   └── users/
└── api/                            # API routes (optional)
```

**State Management**:
- **Server State**: TanStack Query (API data)
- **Client State**: React hooks (UI state)
- **Form State**: React Hook Form
- **Auth State**: Context + cookies (httpOnly)

**Performance Optimizations**:
- Server components by default
- Client components only when needed
- Image optimization (next/image)
- Code splitting (automatic)
- Static generation where possible

#### 5. TTS Service (VibeVoice) - Standalone Docker Service with Async Job Architecture

**Deployment Model**: Extracted from backend monolith into standalone `podforger-tts` Docker service with async job pattern (DD-16)

**Architecture** (See DD-14-TTS-Service-Extraction.md and DD-16-Async-TTS-Job-Architecture.md for complete specifications):
```
┌─────────────────────────────────────────────────────────────┐
│                    DEPLOYMENT TOPOLOGY                       │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  CLOUD VPS                         HOME GPU SERVER           │
│  ┌──────────────┐                 ┌──────────────┐          │
│  │   BACKEND    │                 │  TTS SERVICE │          │
│  │   (FastAPI)  │                 │  (DD-16 Async)│         │
│  │              │                 │              │          │
│  │  - API       │◄────VPN────────►│  - TTS API   │          │
│  │  - Worker    │   (Tailscale)   │  - Job Worker│          │
│  │  - DB Access │                 │  - VibeVoice │          │
│  └──────┬───────┘                 └──────┬───────┘          │
│         │                                │                   │
│         │                                │                   │
│  ┌──────▼───────┐                ┌──────▼───────┐          │
│  │  POSTGRESQL  │◄───VPN─────────┤  DB ACCESS   │          │
│  │              │   (Read/Write) │  (Restricted)│          │
│  │  - tts_jobs  │                │  tts_jobs    │          │
│  └──────────────┘                └──────────────┘          │
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

**Communication Pattern (DD-16 Async Job Architecture)**:
- **Two-service architecture**: TTS API service + TTS Job Worker service
- **Database-backed job queue**: `tts_jobs` table for async job management
- **Non-blocking submission**: Backend submits jobs via HTTP, receives job_id immediately (<1s)
- **Polling pattern**: Backend polls job status without blocking
- **Worker processing**: TTS Job Worker polls `tts_jobs` table with `FOR UPDATE SKIP LOCKED`
- **Shared storage**: `/output` directory shared between API and worker containers
- **VPN (Tailscale)**: Secure database access in production
- **Localhost**: Database access for development

**Async Job Workflow (DD-16)**:
```python
# Backend Worker: Submit job and poll for completion
async def generate_segment_audio_async(segment_id: int):
    # 1. Submit TTS job (non-blocking, returns immediately)
    job_id = await tts_client.submit_tts_job(
        segment_id=segment_id,
        script_text=segment.script_text,
        voice_files=voice_files,
        num_speakers=len(voice_files),
        language=language,
    )  # Returns in <1s

    # 2. Wait for completion by polling
    audio_file_path = await tts_client.wait_for_tts_job_completion(
        job_id=job_id,
        poll_interval=5,  # Poll every 5 seconds
    )

    # 3. Audio file ready in shared storage
    return audio_file_path

# TTS Job Worker: Process jobs from queue
async def worker_loop():
    while True:
        # 1. Poll for pending job with row-level locking
        job = await poll_for_job()  # SELECT ... FOR UPDATE SKIP LOCKED

        if job:
            # 2. Mark as processing
            await mark_as_processing(job.id)

            # 3. Generate audio with VibeVoice (5-15 min)
            audio_path = await generate_audio(job)

            # 4. Write to shared storage
            output_path = f"/output/segment_{job.segment_id}.wav"
            await write_audio(audio_path, output_path)

            # 5. Mark job as completed with audio path
            await mark_as_completed(job.id, output_path)
        else:
            await asyncio.sleep(5)  # Wait before next poll
```

**Job State Machine (DD-16)**:
- States: `pending` → `processing` → `completed` or `failed`
- Status transitions tracked in `tts_jobs` table
- Row-level locking with `FOR UPDATE SKIP LOCKED` prevents race conditions
- Backend polls job status without blocking

**Retry Strategy (DD-16)**:
- Configurable max retries (default: 3) via environment variable
- Automatic retry counter increment on failure
- Error messages stored in `error_message` column
- Failed jobs beyond max_retries stay in `failed` state for manual review

**File Storage**:
- Shared `/output` directory between TTS API and worker containers
- Path structure: `/output/segment_{segment_id}.wav`
- Backend retrieves audio from shared storage or S3 (if configured)
- Local filesystem (development): `/output` volume mount
- S3 (production): Optional upload from shared storage to S3

**Performance**:
- RTX 5090: ~2-5 seconds per minute of audio
- Memory: ~8-12GB VRAM
- Non-blocking architecture: Multiple jobs can be queued
- Worker processes one job at a time (status-based locking)
- Backend continues processing other segments while waiting

**Benefits of Async Architecture (DD-16)**:
- ✅ **Non-blocking**: Backend receives job_id <1s (vs 30-90s blocking)
- ✅ **Resource efficiency**: Backend can process other segments concurrently
- ✅ **Error recovery**: Network interruptions don't cause work loss
- ✅ **Retry logic**: Failed jobs automatically retry up to max_retries
- ✅ **Progress tracking**: Real-time job status monitoring
- ✅ **Scalability**: Foundation for horizontal scaling with multiple workers

**Security**:
- Restricted PostgreSQL user with limited permissions:
  - READ: `podcasts`, `episodes`, `casters`
  - READ/WRITE: `tts_jobs` (job management)
- VPN (Tailscale) encrypted tunnel for production
- No write access to sensitive tables (users, api_keys, etc.)

**Docker Configuration (DD-16)**:
```yaml
services:
  tts-service:
    build: ./tts_service
    container_name: podforger-tts-api
    runtime: nvidia  # GPU acceleration
    command: python -m tts_service.api_server
    environment:
      - DATABASE_URL=postgresql://tts_user:***@db:5432/podforger
      - STORAGE_BACKEND=local  # or 's3'
      - NVIDIA_VISIBLE_DEVICES=all
    volumes:
      - ./models:/models:ro
      - ./voices:/voices:ro
      - ./output:/output  # Shared with worker
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

  tts-job-worker:
    build: ./tts_service
    container_name: podforger-tts-worker
    runtime: nvidia
    command: python -m tts_service.worker.tts_job_worker
    environment:
      - DATABASE_URL=postgresql://tts_user:***@db:5432/podforger
      - POLL_INTERVAL_SECONDS=5
      - MAX_RETRIES=3
    volumes:
      - ./models:/models:ro
      - ./voices:/voices:ro
      - ./output:/output  # Shared with API
    depends_on:
      - tts-service
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

**Backend Integration (DD-16)**:
- Updated `backend/app/services/vibevoice_client.py` with async job methods
- New `backend/app/services/audio_generation_service.py::generate_segment_audio_async()`
- Legacy synchronous methods marked as DEPRECATED
- Gradual migration path from blocking to async pattern

**Reference Documentation**:
- TTS Service Extraction: `docs/design/DD-14-TTS-Service-Extraction.md`
- Async Job Architecture: `docs/design/DD-16-Async-TTS-Job-Architecture.md`
- Implementation Summary: `docs/DD-16-IMPLEMENTATION-SUMMARY.md`
- Database schema: `docs/database/schema.md` (auto-generated ERD)
- API documentation: `docs/api-design.md` (TTS Job Management section)

#### 6. LLM Service (Multi-Provider)

**Provider Strategy**:
```yaml
Development:
  Primary: Ollama (self-hosted, free)
  Models: qwen2.5, llama3, mistral

Production:
  Classification: Ollama (cost optimization)
  Script Generation: OpenAI GPT-4 (quality)
  Topic Generation: Anthropic Claude (creativity)
```

**Configuration Selection**:
```python
# Select LLM config by usage_context
config = select_llm_config(
    usage_context="script_generation",
    priority_order=True,  # Highest priority first
    active_only=True
)

# Execute with Langfuse tracking
with langfuse.trace(name="script_gen") as trace:
    response = call_llm(config, prompt)
    trace.log_cost(response.usage)
```

---

## Data Flow Diagrams

### 1. User Registration Flow

```
┌──────┐                  ┌─────────┐                  ┌──────────┐
│ User │                  │ FastAPI │                  │ Database │
└──┬───┘                  └────┬────┘                  └────┬─────┘
   │                           │                            │
   │ POST /auth/register       │                            │
   ├──────────────────────────>│                            │
   │                           │                            │
   │                           │ INSERT user                │
   │                           ├───────────────────────────>│
   │                           │                            │
   │                           │ Generate verification token│
   │                           │                            │
   │                           │ INSERT audit_log           │
   │                           ├───────────────────────────>│
   │                           │                            │
   │                           │ Enqueue email task         │
   │                           ├───────────────────────────>│
   │                           │                            │
   │ 201 Created               │                            │
   │<──────────────────────────┤                            │
   │                           │                            │
   │ (Email sent by worker)    │                            │
   │                           │                            │
   │ Click verification link   │                            │
   ├──────────────────────────>│                            │
   │                           │                            │
   │                           │ UPDATE user.is_verified    │
   │                           ├───────────────────────────>│
   │                           │                            │
   │ 200 OK                    │                            │
   │<──────────────────────────┤                            │
   │                           │                            │
```

### 2. Episode Generation Flow

```
┌──────┐      ┌─────────┐      ┌────────┐      ┌─────────┐      ┌──────┐
│ User │      │ FastAPI │      │ Worker │      │   LLM   │      │ TTS  │
└──┬───┘      └────┬────┘      └────┬───┘      └────┬────┘      └───┬──┘
   │               │                │               │               │
   │ POST /episodes│                │               │               │
   │ /generate     │                │               │               │
   ├──────────────>│                │               │               │
   │               │                │               │               │
   │               │ INSERT episode │               │               │
   │               │ status=pending │               │               │
   │               │                │               │               │
   │               │ Enqueue task   │               │               │
   │               │ (generate_ep)  │               │               │
   │               │                │               │               │
   │ 202 Accepted  │                │               │               │
   │<──────────────┤                │               │               │
   │               │                │               │               │
   │               │                │ Poll queue    │               │
   │               │                │<──────────────┤               │
   │               │                │               │               │
   │               │                │ 1. Select     │               │
   │               │                │    articles   │               │
   │               │                │               │               │
   │               │                │ 2. Generate   │               │
   │               │                │    topics     │               │
   │               │                ├──────────────>│               │
   │               │                │               │               │
   │               │                │ Topics        │               │
   │               │                │<──────────────┤               │
   │               │                │               │               │
   │               │                │ 3. Generate   │               │
   │               │                │    scripts    │               │
   │               │                ├──────────────>│               │
   │               │                │               │               │
   │               │                │ Scripts       │               │
   │               │                │<──────────────┤               │
   │               │                │               │               │
   │               │                │ 4. Generate   │               │
   │               │                │    audio      │               │
   │               │                ├──────────────────────────────>│
   │               │                │               │               │
   │               │                │ Audio files   │               │
   │               │                │<──────────────────────────────┤
   │               │                │               │               │
   │               │                │ 5. Concatenate│               │
   │               │                │    & normalize│               │
   │               │                │               │               │
   │               │                │ UPDATE episode│               │
   │               │                │ status=       │               │
   │               │                │ completed     │               │
   │               │                │               │               │
   │               │                │ Enqueue email │               │
   │               │                │ notification  │               │
   │               │                │               │               │
```

### 3. RSS Classification Flow

```
┌──────────┐      ┌────────┐      ┌─────────┐      ┌──────────┐
│Scheduler │      │ Worker │      │   LLM   │      │ Database │
└────┬─────┘      └────┬───┘      └────┬────┘      └────┬─────┘
     │                 │               │                │
     │ Trigger RSS     │               │                │
     │ classification  │               │                │
     │ (cron: 0 */6 *) │               │                │
     ├────────────────>│               │                │
     │                 │               │                │
     │                 │ Fetch eligible│                │
     │                 │ articles      │                │
     │                 ├──────────────────────────────>│
     │                 │               │                │
     │                 │ Articles      │                │
     │                 │<──────────────────────────────┤
     │                 │               │                │
     │                 │ For each article:              │
     │                 │               │                │
     │                 │ Classify      │                │
     │                 ├──────────────>│                │
     │                 │               │                │
     │                 │ Score +       │                │
     │                 │ reasoning     │                │
     │                 │<──────────────┤                │
     │                 │               │                │
     │                 │ INSERT classification          │
     │                 ├──────────────────────────────>│
     │                 │               │                │
     │                 │ UPDATE job    │                │
     │                 │ progress      │                │
     │                 ├──────────────────────────────>│
     │                 │               │                │
```

---

## Integration Architecture

### Home Server ↔ Cloud VPN

**Networking Options**:

#### Option 1: Tailscale (Recommended)
```yaml
Pros:
  - Zero-config mesh VPN
  - NAT traversal (no port forwarding)
  - End-to-end encryption
  - Free for personal use

Setup:
  1. Install Tailscale on both servers
  2. Join same tailnet
  3. Use Tailscale IPs for communication

Example:
  Cloud → Home TTS: https://100.x.x.x:5055/api/v1/tts/generate
```

#### Option 2: Cloudflare Tunnel
```yaml
Pros:
  - No VPN needed
  - Built-in DDoS protection
  - SSL termination

Setup:
  1. Install cloudflared on home server
  2. Create tunnel
  3. Route subdomain to home services

Example:
  Cloud → Home TTS: https://tts.podforger.internal/api/v1/tts/generate
```

### Service Communication Patterns

#### 1. Synchronous HTTP Calls

**Use Cases**:
- TTS generation (immediate response needed)
- LLM inference (interactive)
- Content extraction (real-time)

**Pattern**:
```python
async with httpx.AsyncClient(timeout=30.0) as client:
    response = await client.post(
        f"{TTS_API_URL}/api/v1/tts/generate",
        json={
            "script": script_text,
            "voice_files": voice_files,
            "num_speakers": num_speakers
        }
    )
    result = response.json()
    return result["audio_url"]
```

**Error Handling**:
- Timeout: 30 seconds for TTS, 60 seconds for LLM
- Retry: 3 attempts with exponential backoff
- Fallback: Cloud TTS if home server unavailable

#### 2. Asynchronous Task Queue

**Use Cases**:
- RSS fetching (can be delayed)
- Email sending (not time-critical)
- Social media posting (eventual)

**Pattern**:
```python
await enqueue_task(
    task_type="send_email",
    payload={
        "to": user.email,
        "template": "episode_complete",
        "data": {"episode_id": episode.id}
    },
    priority=5,
    scheduled_at=datetime.utcnow()
)
```

### External API Integration

#### Stripe (Payments)

**Webhook Handling**:
```python
@app.post("/webhooks/stripe")
async def stripe_webhook(request: Request):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    event = stripe.Webhook.construct_event(
        payload, sig_header, STRIPE_WEBHOOK_SECRET
    )

    if event.type == "customer.subscription.created":
        await handle_subscription_created(event.data.object)
    elif event.type == "customer.subscription.deleted":
        await handle_subscription_cancelled(event.data.object)

    return {"status": "ok"}
```

#### Tavily (Search)

**Search Pattern**:
```python
async def search_topic(query: str, max_results: int = 5):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.tavily.com/search",
            json={
                "api_key": TAVILY_API_KEY,
                "query": query,
                "max_results": max_results,
                "search_depth": "advanced"
            }
        )
        return response.json()["results"]
```

---

## Security Architecture

### Authentication & Authorization

#### JWT Token Flow

```
1. User Login
   ├─ Verify credentials (bcrypt)
   ├─ Generate access token (15 min expiry)
   ├─ Generate refresh token (7 day expiry)
   └─ Store in httpOnly cookies

2. API Request
   ├─ Extract token from cookie/header
   ├─ Validate signature
   ├─ Check expiration
   └─ Extract user_id + role

3. Token Refresh
   ├─ Validate refresh token
   ├─ Issue new access token
   └─ Optionally rotate refresh token
```

**Token Structure**:
```json
{
  "sub": "user_123",
  "email": "user@example.com",
  "role": "user",
  "exp": 1698765432,
  "iat": 1698764532
}
```

#### Role-Based Access Control (RBAC)

```python
class UserRole(str, Enum):
    USER = "user"
    ADMIN = "admin"

# Dependency for protected routes
async def require_role(required_role: UserRole):
    def role_checker(user: User = Depends(get_current_user)):
        if user.role != required_role and user.role != UserRole.ADMIN:
            raise HTTPException(403, "Insufficient permissions")
        return user
    return role_checker

# Usage
@app.delete("/admin/users/{user_id}")
async def delete_user(
    user_id: int,
    admin: User = Depends(require_role(UserRole.ADMIN))
):
    # Only admins can delete users
    pass
```

### Input Validation & Sanitization

#### Pydantic Schemas

```python
class PodcastCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: Optional[str] = Field(None, max_length=5000)
    target_duration_minutes: int = Field(..., ge=5, le=180)
    topic_focus: Optional[str] = Field(None, max_length=1000)

    @validator('title')
    def sanitize_title(cls, v):
        # Remove HTML tags, scripts
        return bleach.clean(v, tags=[], strip=True)

    @validator('topic_focus')
    def check_prompt_injection(cls, v):
        if v and detect_prompt_injection(v):
            raise ValueError("Potential prompt injection detected")
        return v
```

#### Prompt Injection Detection

```python
def detect_prompt_injection(text: str) -> bool:
    """
    Detect potential prompt injection attempts
    """
    suspicious_patterns = [
        r"ignore (previous|above) instructions",
        r"system:",
        r"<\|im_start\|>",
        r"\\n\\nHuman:",
        r"\\n\\nAssistant:",
        # Add more patterns
    ]

    for pattern in suspicious_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            # Log incident
            log_security_incident(
                incident_type="prompt_injection",
                input_text=text,
                detection_method="regex_pattern"
            )
            return True

    return False
```

### Data Protection

#### Sensitive Data Storage

```python
# API Keys - encrypted at rest
from cryptography.fernet import Fernet

class APIKeyManager:
    def __init__(self, encryption_key: bytes):
        self.cipher = Fernet(encryption_key)

    def store_key(self, service_name: str, api_key: str):
        encrypted = self.cipher.encrypt(api_key.encode())
        # Store encrypted key in database
        await db.execute(
            "INSERT INTO api_keys (service_name, key_hash) VALUES ($1, $2)",
            service_name, encrypted
        )

    def retrieve_key(self, service_name: str) -> str:
        encrypted = await db.fetchval(
            "SELECT key_hash FROM api_keys WHERE service_name = $1",
            service_name
        )
        return self.cipher.decrypt(encrypted).decode()
```

#### Password Hashing

```python
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)
```

### Rate Limiting

```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

# Apply rate limits
@app.post("/api/episodes/generate")
@limiter.limit("5/hour")  # Max 5 episode generations per hour
async def generate_episode(request: Request, ...):
    pass

@app.post("/auth/login")
@limiter.limit("10/minute")  # Max 10 login attempts per minute
async def login(request: Request, ...):
    pass
```

### Audit Logging

```python
async def log_audit_event(
    user_id: Optional[int],
    action: str,
    resource_type: Optional[str],
    resource_id: Optional[int],
    ip_address: str,
    metadata: dict
):
    await db.execute(
        """
        INSERT INTO audit_log
        (user_id, action, resource_type, resource_id, ip_address, metadata)
        VALUES ($1, $2, $3, $4, $5, $6)
        """,
        user_id, action, resource_type, resource_id, ip_address, metadata
    )

# Usage
await log_audit_event(
    user_id=user.id,
    action="delete_podcast",
    resource_type="podcast",
    resource_id=podcast_id,
    ip_address=request.client.host,
    metadata={"podcast_title": podcast.title}
)
```

---

## Scalability & Performance

### Horizontal Scaling Strategy

**Phase 1 (0-500 users)**:
```
Single VPS:
├─ FastAPI (1 instance)
├─ Worker (1 instance)
├─ Next.js (1 instance)
└─ Nginx (1 instance)

Home Server:
├─ TTS API (1 instance)
├─ Ollama (1 instance)
└─ PostgreSQL (1 instance)
```

**Phase 2 (500-2000 users)**:
```
Cloud VPS:
├─ FastAPI (3 instances) ← Load balanced
├─ Worker (2 instances) ← Multiple workers
├─ Next.js (2 instances) ← Load balanced
└─ Nginx (1 instance)

Home Server:
├─ TTS API (1 instance, can handle load)
├─ Ollama (1 instance)
└─ PostgreSQL (1 instance)

Optional Cloud:
└─ RDS PostgreSQL (for primary DB)
```

**Phase 3 (2000-10000 users)**:
```
Cloud (Kubernetes):
├─ FastAPI (10+ pods, auto-scale)
├─ Worker (5+ pods, auto-scale)
├─ Next.js (5+ pods, auto-scale)
└─ Managed PostgreSQL (RDS/Cloud SQL)

Home Server:
├─ TTS API (primary)
└─ Cloud TTS (overflow)

CDN: CloudFlare for static assets
Cache: Redis for session/API caching
```

### Database Performance

**Query Optimization**:
```sql
-- Composite index for queue polling
CREATE INDEX idx_queue_poll
ON task_queue(status, priority, scheduled_at)
WHERE status = 'pending';

-- Partial index for active users
CREATE INDEX idx_users_active
ON users(email)
WHERE is_active = true AND is_verified = true;

-- GIN index for JSONB searches
CREATE INDEX idx_metadata_gin
ON episode_segments USING GIN(script_metadata);
```

**Connection Pooling**:
```python
from sqlalchemy.ext.asyncio import create_async_engine

engine = create_async_engine(
    DATABASE_URL,
    pool_size=20,        # Max connections
    max_overflow=10,     # Extra connections under load
    pool_pre_ping=True,  # Validate connections
    echo=False
)
```

### Caching Strategy

```python
# Redis cache (future)
from redis.asyncio import Redis
from functools import wraps

async def cached(key_prefix: str, ttl: int = 300):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            cache_key = f"{key_prefix}:{args}:{kwargs}"

            # Try cache first
            cached_value = await redis.get(cache_key)
            if cached_value:
                return json.loads(cached_value)

            # Compute value
            result = await func(*args, **kwargs)

            # Store in cache
            await redis.setex(
                cache_key,
                ttl,
                json.dumps(result)
            )

            return result
        return wrapper
    return decorator

# Usage
@cached(key_prefix="podcast", ttl=600)
async def get_podcast(podcast_id: int):
    return await db.fetch_one(
        "SELECT * FROM podcasts WHERE podcast_id = $1",
        podcast_id
    )
```

### CDN Integration

```
Static Assets Flow:
┌──────┐     ┌──────────┐     ┌─────────┐     ┌──────────┐
│ User │────>│CloudFlare│────>│ Next.js │────>│ Storage  │
│      │     │   CDN    │     │  (SSG)  │     │ (Audio)  │
└──────┘     └──────────┘     └─────────┘     └──────────┘
             Cache: 1 hour    Build: Static    S3/Spaces
```

---

## Monitoring & Observability

### Overview

PodForger implements a comprehensive monitoring and observability strategy across three layers:

1. **Application Monitoring**: Langfuse (production on VPS) for LLM tracing and cost tracking
2. **Infrastructure Monitoring**: Uptime Kuma (VPS) for service availability
3. **Application Logging**: Structlog for structured logging

### Uptime Kuma Deployment

**Deployment Details**:
```yaml
Service: Uptime Kuma
Version: louislam/uptime-kuma:1
Platform: Dokploy (Cloud VPS)
URL: https://status.podforger.com
SSL: Let's Encrypt (automatic)
Purpose: Real-time monitoring of all production services
```

**Monitoring Dashboard**:
- Private dashboard for operations team
- Public status page (planned for future release)
- Real-time service status visualization
- Historical uptime statistics
- Incident tracking and reporting

### Health Check Architecture

#### Backend Health Endpoint

**Endpoint**: `GET /health`

**Implementation**: Three-tier health status system

```python
# backend/app/main.py
@app.get("/health")
async def health_check():
    """
    Comprehensive health check with three-tier status:
    - healthy: All critical services operational
    - degraded: Optional services unavailable
    - unhealthy: Critical services down
    """
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "checks": {
            "database": "unknown",
            "ollama": "unknown",
            "tts": "unknown"
        },
        "response_time_ms": 0
    }

    start_time = time.time()

    # Critical: PostgreSQL database
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        health_status["checks"]["database"] = "up"
    except Exception as e:
        health_status["checks"]["database"] = "down"
        health_status["status"] = "unhealthy"

    # Optional: Ollama LLM service
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{OLLAMA_URL}/api/tags")
            if response.status_code == 200:
                health_status["checks"]["ollama"] = "up"
            else:
                health_status["checks"]["ollama"] = "down"
    except Exception:
        health_status["checks"]["ollama"] = "down"
        if health_status["status"] == "healthy":
            health_status["status"] = "degraded"

    # Optional: TTS service
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{AUDIO_API_URL}/health")
            if response.status_code == 200:
                health_status["checks"]["tts"] = "up"
            else:
                health_status["checks"]["tts"] = "down"
    except Exception:
        health_status["checks"]["tts"] = "down"
        if health_status["status"] == "healthy":
            health_status["status"] = "degraded"

    health_status["response_time_ms"] = int((time.time() - start_time) * 1000)

    # Return appropriate HTTP status code
    status_code = {
        "healthy": 200,
        "degraded": 200,  # Still functional
        "unhealthy": 503   # Service unavailable
    }[health_status["status"]]

    return JSONResponse(content=health_status, status_code=status_code)
```

**Health Check Tiers**:

| Status | Condition | HTTP Code | Description |
|--------|-----------|-----------|-------------|
| `healthy` | All services operational | 200 | System fully operational |
| `degraded` | Optional services down | 200 | Core features work, some features unavailable |
| `unhealthy` | Critical services down | 503 | System not operational |

**Service Categories**:

| Service | Type | Impact if Down |
|---------|------|----------------|
| PostgreSQL | Critical | Complete system failure |
| Ollama | Optional | Fallback to cloud LLM providers |
| TTS | Optional | Episode generation queued until TTS recovers |

### Monitoring Configuration

#### Active Monitors

| Monitor Name | Type | Target | Check Interval | What It Validates |
|--------------|------|--------|----------------|-------------------|
| Backend API Health | HTTP(s) | `https://api.podforger.com/health` | 60 seconds | Backend service availability, database connectivity, dependent service status |
| Frontend Website | HTTP(s) | `https://podforger.com` | 60 seconds | Next.js frontend reachability, page rendering |
| Ollama LLM Service | HTTP(s) | `http://100.109.170.23:11434/api/tags` | 60 seconds | Ollama service on home server (via Tailscale VPN) |
| TTS Chatterbox Turbo | HTTP(s) | `http://100.109.170.23:8000/api/health` | 60 seconds | TTS worker service on home server (via Tailscale VPN) |

**Network Architecture**:
```
┌─────────────────────────────────────────────────────────────┐
│  CLOUD VPS (Uptime Kuma)                                    │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  UPTIME KUMA                                          │   │
│  │  ────────────────────────────────────────────────────│   │
│  │                                                        │   │
│  │  Public Endpoints (HTTPS):                            │   │
│  │  ├─ https://podforger.com           ───────┐         │   │
│  │  └─ https://api.podforger.com/health ──────┼────┐    │   │
│  │                                              │    │    │   │
│  │  Tailscale VPN Endpoints:                   │    │    │   │
│  │  ├─ 100.109.170.23:11434 (Ollama) ──┐      │    │    │   │
│  │  └─ 100.109.170.23:8000 (TTS) ──────┼──┐   │    │    │   │
│  │                                       │  │   │    │    │   │
│  └───────────────────────────────────────┼──┼───┼────┼────┘   │
└─────────────────────────────────────────┼──┼───┼────┼────────┘
                                          │  │   │    │
                  Tailscale VPN ──────────┘  │   │    │
                  (Encrypted Tunnel)         │   │    │
                                             │   │    │
                                             ▼   ▼   ▼    ▼
┌─────────────────────────────────────────────────────────────┐
│  HOME SERVER (100.109.170.23 via Tailscale)                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │   OLLAMA     │  │  TTS WORKER  │  │  POSTGRESQL  │      │
│  │   :11434     │  │  :8000       │  │  :5432       │      │
│  │              │  │              │  │              │      │
│  │  /api/tags   │  │  /api/health │  │ Backend only │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

#### Monitor Response Validation

**Success Criteria**:
- HTTP status code: 200-299
- Response time: <5000ms (warning threshold)
- Content validation: Optional regex matching for specific endpoints

**Failure Detection**:
- Connection timeout: 30 seconds
- Consecutive failures before alert: 1 (immediate notification)
- Retry interval: 60 seconds

### Known Issues & Resolutions

#### Issue: TTS Port Mismatch

**Problem**:
- Backend environment variable `AUDIO_API_URL` configured with port 5055
- Actual TTS service (chatterbox-turbo) listens on port 8000
- `/health` endpoint reports TTS as "down" → status returns "degraded"

**Impact**:
- Health check incorrectly reports TTS service as unavailable
- Uptime Kuma may show false negatives for TTS availability
- Backend may attempt to connect to wrong port during episode generation

**Resolution** (Pending):
```bash
# Update backend environment variable
AUDIO_API_URL=http://100.109.170.23:8000

# Or update TTS service to listen on port 5055
# Restart affected services
```

**Workaround**:
- Monitor configured to check correct port (8000) directly
- Backend health check will show degraded status until fix applied

### Notification Channels (Planned)

**Future Implementation**:
```yaml
Notification Channels:
  - Email: Operations team notifications
  - Discord: Real-time alerts to dev channel
  - Slack: Integration with team workspace
  - PagerDuty: Critical incident escalation (if team grows)

Alert Rules:
  - Down for >5 minutes: Email + Discord
  - Down for >15 minutes: Email + Discord + SMS
  - Degraded for >1 hour: Email notification
  - Certificate expiring in <7 days: Email alert
```

**Alert Escalation**:
```
Incident Severity Levels:
├─ Critical (Backend/DB down)
│  └─ Immediate: Email + Discord + SMS
├─ High (Frontend down)
│  └─ 5 min: Email + Discord
├─ Medium (Optional service down)
│  └─ 15 min: Email notification
└─ Low (Degraded performance)
   └─ 1 hour: Email digest
```

### Public Status Page (Planned)

**Future Feature**:
```yaml
URL: https://status.podforger.com/status (public)
Purpose: Transparent service status for end users
Features:
  - Real-time service status indicators
  - Historical uptime percentages (7/30/90 days)
  - Incident timeline and postmortems
  - Scheduled maintenance notifications
  - RSS feed for status updates
  - Email subscriptions for outage notifications
```

### Logging & Tracing

#### Structured Logging (Structlog)

**Log Levels**:
- `DEBUG`: Development-only detailed information
- `INFO`: General operational events
- `WARNING`: Potentially harmful situations
- `ERROR`: Error events that might allow system to continue
- `CRITICAL`: Severe errors causing system instability

**Log Format**:
```json
{
  "timestamp": "2026-02-01T10:30:45.123Z",
  "level": "INFO",
  "logger": "backend.api.episodes",
  "event": "episode_generation_started",
  "user_id": 123,
  "podcast_id": 456,
  "episode_id": 789,
  "duration_minutes": 15,
  "correlation_id": "req-abc123"
}
```

**Log Aggregation** (Future):
- Current: Docker container logs (`docker logs`)
- Planned: Centralized logging with Loki or ELK stack

#### LLM Tracing (Langfuse)

**Purpose**: Track LLM usage, costs, and performance

**Deployment**:
- **Production**: Deployed on Dokploy VPS with dedicated PostgreSQL database
- **Development**: Self-hosted on home server for local testing
- **Access**: Internal-only (no public domain), connected via dokploy-network
- **Database**: Dedicated PostgreSQL instance on VPS for production data isolation

**Tracked Metrics**:
- Prompt tokens and completion tokens
- Cost per request (by provider)
- Latency per LLM call
- Error rates by model
- User-level usage attribution

**Integration**:
```python
from langfuse import Langfuse

langfuse = Langfuse()

with langfuse.trace(name="episode_script_generation") as trace:
    trace.update(
        user_id=user.id,
        metadata={
            "podcast_id": podcast.id,
            "episode_id": episode.id
        }
    )

    response = await llm_client.generate(prompt)

    trace.log_generation(
        model=config.model_name,
        input=prompt,
        output=response.text,
        usage={
            "prompt_tokens": response.usage.prompt_tokens,
            "completion_tokens": response.usage.completion_tokens,
            "total_tokens": response.usage.total_tokens
        }
    )
```

**Langfuse Dashboard**:
- **Production**: Deployed on Dokploy VPS (internal access only)
- **Development**: Self-hosted on home server for local development
- **Access**: Development team only (both environments)
- **Network**: Connected via dokploy-network (Docker swarm overlay) in production
- **Features**: Cost tracking, prompt versioning, A/B testing, production observability

### Observability Best Practices

**Implemented**:
- ✅ Health check endpoint with dependency validation
- ✅ Uptime monitoring for all public-facing services
- ✅ Structured logging with correlation IDs
- ✅ LLM cost and usage tracking
- ✅ Tailscale VPN for secure home server monitoring

**Planned Improvements**:
- ⏸️ Distributed tracing with OpenTelemetry
- ⏸️ Application Performance Monitoring (APM)
- ⏸️ Custom business metrics dashboard
- ⏸️ Automated incident response playbooks
- ⏸️ Public status page for transparency
- ⏸️ Multi-channel alerting (email, Discord, SMS)

### Metrics & SLOs (Future)

**Service Level Objectives** (Target for Q2 2026):

| Service | Metric | Target | Measurement |
|---------|--------|--------|-------------|
| Backend API | Availability | 99.5% | Uptime Kuma |
| Backend API | Response Time (p95) | <500ms | Application metrics |
| Frontend | Availability | 99.9% | Uptime Kuma |
| Frontend | Page Load (p95) | <2s | Real User Monitoring |
| Episode Generation | Success Rate | >95% | Application logs |
| TTS Generation | Success Rate | >98% | TTS job completion rate |

**Current Status** (as of 2026-02-01):
- Backend API: Monitored, no SLO tracking yet
- Frontend: Monitored, no SLO tracking yet
- Home services: Monitored via Tailscale VPN
- Alerting: Infrastructure in place, notification channels pending

---

## Development Architecture

### Local Development Setup

```yaml
Docker Compose (dev):
  services:
    - postgres (local)
    - fastapi (hot reload)
    - worker (hot reload)
    - next (dev server)
    - langfuse (local)

  volumes:
    - ./backend:/app  (mounted for hot reload)
    - ./frontend:/app (mounted for hot reload)

External (home server):
  - TTS API (http://<HOME_SERVER_IP>:5055)
  - Ollama (http://<HOME_SERVER_IP>:11434)
  - Trafilatura (http://<HOME_SERVER_IP>:8080)
```

### Testing Architecture

```
Testing Pyramid:

         /\
        /E2\      E2E Tests (Playwright)
       /____\     - Critical user flows
      /      \    - Payment flows
     / Integ  \   Integration Tests (pytest)
    /__________\  - API endpoints
   /            \ - Database operations
  /     Unit     \
 /________________\ Unit Tests (pytest/vitest)
                    - Business logic
                    - Utilities
                    - Components
```

**Test Database**:
```python
# pytest fixture
@pytest.fixture
async def test_db():
    # Create test database
    await create_test_database()

    # Run migrations
    await run_alembic_migrations()

    yield db

    # Cleanup
    await drop_test_database()
```

### CI/CD Pipeline

```yaml
Current Deployment (via Dokploy):

  on_git_push:
    - Dokploy detects changes
    - Build Docker images
    - Deploy to production (VPS)
    - Automatic SSL renewal

Manual Process:
  - Run local tests before push
  - Lint: ruff check (Python), ESLint (TypeScript)
  - Type check: mypy (Python), TypeScript built-in
  - Unit tests: pytest, vitest
  - Integration tests: pytest with async support
  - E2E tests: Playwright

Future Enhancement (GitHub Actions):
  - Automated PR checks
  - Coverage enforcement (>80%)
  - Staging environment
  - Canary deployments
```

---

## Technology Decision Log

### Why FastAPI over Django?

**Pros**:
- ✅ Modern async/await support
- ✅ Automatic OpenAPI documentation
- ✅ Type hints + Pydantic validation
- ✅ Better performance for API-heavy workloads
- ✅ Smaller, more focused framework

**Cons**:
- ❌ No built-in admin (need SQLAdmin)
- ❌ Less batteries-included than Django
- ❌ Smaller ecosystem

**Decision**: FastAPI chosen for API performance and modern Python features. Admin UI gap filled with SQLAdmin.

### Why PostgreSQL over MongoDB?

**Pros**:
- ✅ ACID transactions
- ✅ Complex queries with joins
- ✅ JSONB for flexible fields
- ✅ Array types for simple many-to-many
- ✅ Mature, battle-tested

**Cons**:
- ❌ Requires schema migrations

**Decision**: PostgreSQL chosen for data integrity and rich query capabilities. JSONB provides flexibility where needed.

### Why Database Queue over Redis/RabbitMQ?

**Pros**:
- ✅ One less service to manage
- ✅ ACID transactions with database
- ✅ Simpler deployment
- ✅ Query task history with SQL
- ✅ Good enough for expected load

**Cons**:
- ❌ Lower throughput than dedicated queues
- ❌ Polling overhead

**Decision**: Database queue chosen for simplicity. Can migrate to Redis/RabbitMQ if throughput becomes an issue.

### Why Next.js over Vite + React?

**Pros**:
- ✅ Server-side rendering out of box
- ✅ Built-in routing
- ✅ Image optimization
- ✅ Production-ready defaults
- ✅ Great DX with App Router

**Cons**:
- ❌ More opinionated
- ❌ Larger bundle

**Decision**: Next.js chosen for production readiness and excellent developer experience.

---

## Future Considerations

### Potential Optimizations

1. **Database Read Replicas**
   - When: >5000 users
   - Why: Separate read/write workloads
   - How: PostgreSQL streaming replication

2. **Message Queue Migration**
   - When: Task throughput >1000/minute
   - Why: Better performance, pub/sub patterns
   - How: Redis Bull or RabbitMQ

3. **Microservices Extraction**
   - When: Team grows, specific services need independent scaling
   - Candidates: TTS service, Classification service
   - How: Gradual extraction, API contracts first

4. **Edge Computing**
   - When: Global user base
   - Why: Reduce latency
   - How: CloudFlare Workers for static content

5. **Real-time Features**
   - When: User demand for live generation status
   - Why: Better UX
   - How: WebSockets or Server-Sent Events

---

## Appendix: Component Versions

```yaml
Backend:
  python: "3.11+"
  fastapi: "0.115+"
  sqlalchemy: "2.0+"
  alembic: "1.13+"
  pydantic: "2.9+"
  asyncpg: "0.29+"

Frontend:
  node: "20+"
  next: "16.0+" ✅ IMPLEMENTED
  react: "19.0+" ✅ IMPLEMENTED
  typescript: "5.6+"
  tailwindcss: "4.0+" ✅ IMPLEMENTED
  react-admin: "5.12.3" ✅ IMPLEMENTED

Infrastructure:
  postgresql: "15+"
  docker: "24+"
  nginx: "1.26+"

External:
  vibevoice: "1.5B" or "7B"
  ollama: "latest"
```

---

**Document Control**:
- Version: 2.2
- Last Updated: 2026-02-02
- Previous Review: Langfuse production deployment ✅
- Production URLs:
  - Application: https://podforger.com
  - API: https://api.podforger.com
  - Status/Monitoring: https://status.podforger.com
- Next Review: Q2 2026 (post-launch optimization + SLO implementation)
- Owner: Development Team
- Recent Updates:
  - Deployed Langfuse to production VPS with dedicated PostgreSQL
  - Added comprehensive monitoring with Uptime Kuma
  - Implemented /health endpoint with three-tier status system
  - Configured 4 active monitors (Backend, Frontend, Ollama, TTS)
  - Documented known issues (TTS port mismatch)
  - Planned notification channels and public status page
