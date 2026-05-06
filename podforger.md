# PodForger

**AI-Powered Podcast Generation Platform**

PodForger automatically creates multi-speaker news podcasts from RSS feeds using LLMs and text-to-speech. Transform any content source into professional, engaging audio content with customizable AI hosts.

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Key Features](#key-features)
3. [Architecture Overview](#architecture-overview)
4. [Technology Stack](#technology-stack)
5. [Quick Start](#quick-start)
6. [Project Status](#project-status)
7. [Development Guide](#development-guide)
8. [Documentation Map](#documentation-map)
9. [Key Design Decisions](#key-design-decisions)
10. [Quality Standards](#quality-standards)
11. [Troubleshooting](#troubleshooting)
12. [Contributing](#contributing)

---

## Executive Summary

### What is PodForger?

PodForger is an AI-powered platform that automates podcast production by:

1. **Curating content** from RSS feeds using intelligent article classification
2. **Generating scripts** with dynamic multi-speaker dialogue via LLMs
3. **Producing audio** using GPU-accelerated text-to-speech (VibeVoice)
4. **Publishing podcasts** with RSS feeds compatible with Apple Podcasts, Spotify, etc.

### Target Audience

- **Content Creators**: Automate podcast production from existing content
- **News Organizations**: Convert articles into audio content at scale
- **Businesses**: Create internal communications or branded podcasts
- **Individual Users**: Generate personalized news podcasts

### Revenue Model

| Tier | Price | Features |
|------|-------|----------|
| Free | $0/month | 30 min/month, 3 podcast, basic casters |
| Pro | $29/month | 240 min/month, unlimited podcasts, custom casters |
| Enterprise | $99/month | Unlimited, white-label, priority support, NOT YET OFFERED just teased |

### Key Differentiators

- **Self-hosted TTS**: RTX 5090 GPU for ~$300-500/month savings vs cloud APIs
- **Multi-LLM Strategy**: Cost-optimized (Ollama for dev, OpenAI/Anthropic for prod)
- **Customizable Casters**: Define unique host personalities and voices
- **Full Article Extraction**: 1500+ word articles, not just RSS summaries
- **Hybrid Cloud**: Cost-efficient architecture splitting compute workloads

---

## Key Features

### Podcast Generation Pipeline

| Feature | Description | Status |
|---------|-------------|--------|
| RSS Feed Ingestion | Subscribe to any RSS feed, automatic content polling | Complete |
| Article Extraction | Full content extraction (1500+ words) with metadata | Complete |
| LLM Classification | Intelligent article categorization and scoring | Complete |
| Topic Generation | Dynamic topic creation with internet research (Tavily) | Complete |
| Script Generation | Multi-speaker dialogue with customizable structure | Complete |
| TTS Synthesis | GPU-accelerated audio generation (VibeVoice) | Complete |
| Audio Assembly | Segment stitching with transitions | Complete |
| RSS Publishing | iTunes/Spotify-compatible feed generation | Complete |

### Platform Capabilities

| Feature | Description | Status |
|---------|-------------|--------|
| User Authentication | NextAuth.js with httpOnly cookies + email verification | Complete |
| RBAC | 5 roles (admin, creator, listener, guest, tts_user) | Complete |
| Subscription Management | Stripe integration with usage quotas | Complete |
| Admin Dashboard | Analytics, user management, system monitoring | Complete |
| Public Library | Podcast discovery and public sharing | Complete |
| Caster Management | Custom AI host personalities and voices | Complete |
| Episode Scheduling | Automated generation workflows | Complete |
| Audit Logging | Security incident tracking and compliance | Complete |
| System Monitoring | Uptime Kuma status page with health checks | Complete |
| Database Backups | Automated daily backups to Cloudflare R2 with 30-day retention | Complete |

### Episode Structure

PodForger supports 6 segment types for flexible episode composition:

```
intro → news → main_transition → topic → quick_transition → outro
```

Each podcast can configure:
- Number and order of segments
- Caster assignments per segment
- Transition styles and lengths
- News item count and sources

---

## Architecture Overview

### System Diagram

```
                    ┌─────────────────────────────────────────────────────┐
                    │                   CLOUD VPS                          │
                    │  ┌─────────────┐    ┌─────────────┐    ┌──────────┐ │
    Users ─────────────►│  Nginx     │────►│  Next.js   │    │PostgreSQL│ │
                    │  │  (Proxy)   │    │  Frontend  │    │  15+     │ │
                    │  └─────────────┘    └─────────────┘    └────┬─────┘ │
                    │         │                  │                 │      │
                    │         ▼                  ▼                 │      │
                    │  ┌─────────────────────────────────────────────┐    │
                    │  │           FastAPI Backend                   │    │
                    │  │  ┌─────────┐ ┌─────────┐ ┌───────────────┐ │    │
                    │  │  │ API     │ │ Services│ │ Task Queue    │ │    │
                    │  │  │ Routes  │ │ Layer   │ │ (DB-based)    │ │    │
                    │  │  └─────────┘ └─────────┘ └───────────────┘ │    │
                    │  └─────────────────────────────────────────────┘    │
                    │         ▲                                           │
                    │         │                                           │
                    │  ┌──────────────┐    ┌──────────────────────────┐  │
                    │  │ Uptime Kuma  │    │ Langfuse (Internal)       │  │
                    │  │ Monitoring   │    │ LLM Observability         │  │
                    │  └──────────────┘    │ + Dedicated PostgreSQL    │  │
                    │  (status.podforger   └──────────────────────────┘  │
                    │   .com)                                            │
                    │                         │                          │
                    └─────────────────────────┼──────────────────────────┘
                                              │
                              Tailscale VPN   │
                                              ▼
                    ┌─────────────────────────────────────────────────────┐
                    │                HOME GPU SERVER                       │
                    │  ┌─────────────────────────────────────────────────┐│
                    │  │           TTS Service (Docker)                  ││
                    │  │  ┌─────────────┐    ┌─────────────────────────┐ ││
                    │  │  │ Job Worker  │────►│ VibeVoice TTS Engine   │ ││
                    │  │  │ (polls DB)  │    │ (RTX 5090 GPU)         │ ││
                    │  │  └─────────────┘    └─────────────────────────┘ ││
                    │  └─────────────────────────────────────────────────┘│
                    │  ┌─────────────────────────────────────────────────┐│
                    │  │ Langfuse (Dev) - LLM Observability              ││
                    │  └─────────────────────────────────────────────────┘│
                    └─────────────────────────────────────────────────────┘
```

### Component Responsibilities

| Component | Technology | Responsibility |
|-----------|------------|----------------|
| Frontend | Next.js 16, React 19 | User interface, SSR, authentication UI |
| Backend | FastAPI 0.115+ | REST API, business logic, task orchestration |
| Database | PostgreSQL 15+ | Data persistence, job queue, audit logs |
| TTS Service | VibeVoice, Docker | Audio synthesis, GPU acceleration |
| Proxy | Nginx | SSL termination, load balancing, static files |
| Monitoring | Uptime Kuma | System health monitoring, status page, alerting |
| Observability | Langfuse | LLM tracing, cost tracking (prod: VPS, dev: home server) |

### System Monitoring

PodForger includes comprehensive health monitoring via Uptime Kuma:

| Monitor | Endpoint | Check Interval | Purpose |
|---------|----------|----------------|---------|
| Backend API Health | `/health` | 60 seconds | PostgreSQL, Ollama, TTS availability |
| Frontend Website | `/` | 60 seconds | Next.js application availability |
| Ollama LLM Service | `http://ollama:11434` | 60 seconds | LLM service availability |
| TTS Chatterbox Turbo | `http://tts_chatterbox_turbo:8002/health` | 60 seconds | TTS service availability |

**Health Endpoint (`/health`) Status Levels:**
- **Healthy**: All critical services operational (PostgreSQL connected)
- **Degraded**: Critical services OK, optional services down (Ollama/TTS unavailable)
- **Unhealthy**: Critical services failing (PostgreSQL connection failed)

**Public Status Page**: [https://status.podforger.com](https://status.podforger.com)

### Data Flow

1. **Content Ingestion**: RSS feeds → Article extraction → Database storage
2. **Content Processing**: Classification → Topic generation → Script generation
3. **Audio Production**: Script → TTS job queue → GPU synthesis → Audio assembly
4. **Publishing**: Episode finalization → RSS feed update → CDN distribution

---

## Technology Stack

### Backend

| Technology | Version | Purpose |
|------------|---------|---------|
| Python | 3.11+ | Runtime |
| FastAPI | 0.115+ | Web framework, auto OpenAPI |
| SQLAlchemy | 2.0 | Async ORM |
| Pydantic | V2 | Data validation |
| Alembic | Latest | Database migrations |
| asyncpg | Latest | PostgreSQL driver |

### Frontend

| Technology | Version | Purpose |
|------------|---------|---------|
| TypeScript | 5.6+ | Type safety |
| Next.js | 16 | React framework (App Router) |
| React | 19 | UI library |
| Tailwind CSS | 4 | Styling |
| TanStack Query | v5 | Server state management |
| shadcn/ui | Latest | Component library |

### Infrastructure

| Technology | Purpose |
|------------|---------|
| PostgreSQL 15+ | Primary database and Langfuse database |
| Docker | Containerization |
| Nginx | Reverse proxy |
| Tailscale | VPN for TTS communication |
| Uptime Kuma | System monitoring and status page |
| Langfuse | LLM observability (production: VPS, development: home server) |
| Cloudflare R2 | Database backups (automated daily, 30-day retention) |
| Cloudflare | CDN, DNS, SSL (planned) |

### AI/ML

| Technology | Usage Context |
|------------|---------------|
| Ollama | Development, article classification |
| OpenAI GPT-4 | Production script generation |
| Anthropic Claude | Production topic generation |
| VibeVoice TTS | Audio synthesis (self-hosted) |
| Langfuse | LLM observability and cost tracking (production: VPS with dedicated PostgreSQL, development: home server) |
| Tavily | Internet research for topics |

---

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Git
- 8GB+ RAM (16GB recommended)
- GPU with CUDA support (for TTS, optional in dev)

### Installation

```bash
# Clone repository
git clone https://github.com/innovation-ways/podforger.git
cd podforger

# Copy environment files
cp .env.example .env
cp frontend/.env.example frontend/.env.local

# Start services
docker compose up -d

# Run database migrations
docker compose exec backend alembic upgrade head

# Seed initial data
docker compose exec backend python -m app.seeds.run_seeds
```

### Access Points

| Service | URL | Description |
|---------|-----|-------------|
| Frontend | http://localhost:3000 | User interface |
| Backend API | http://localhost:8000 | REST API |
| API Docs | http://localhost:8000/docs | OpenAPI documentation |
| Langfuse (dev) | http://localhost:3001 | LLM observability (development) |
| Langfuse (prod) | Internal-only | LLM observability (production VPS, no public domain) |
| Status Page | https://status.podforger.com | Public system status and uptime monitoring |

### Create Your First Podcast

```bash
# Using the CLI
python podforger_cli.py validate  # Validate environment
python podforger_cli.py deploy    # Deploy services
python podforger_cli.py ingest    # Ingest RSS feeds
python podforger_cli.py classify  # Classify articles
python podforger_cli.py generate  # Generate episode
python podforger_cli.py status    # Check status
```

### Default Credentials

| User | Email | Password | Role |
|------|-------|----------|------|
| Admin | admin@podforger.com | admin123 | admin |
| Demo | demo@podforger.com | demo123 | creator |

---

## Project Status

### Current Phase: Pre-Launch (~85% Complete)

The project is in active development with core features functional, preparing for production.

### Phase Overview (as of 2026-01-15)

| Phase    | Focus                 | Status         | Progress           |
|---------|------------------------|----------------|--------------------|
| Phase 1 | Backend Core           | ✅ Complete    | 40/40 tasks (100%) |
| Phase 2 | Frontend & Integration | ✅ Near Complete | 28/30 tasks (93%)  |
| Phase 3 | Distribution           | 🔄 In Progress | 12/15 tasks (80%)  |
| Phase 4 | Payments (Stripe)      | ✅ Complete    | 16/16 tasks (100%) |
| Phase 5 | Polish & Launch        | 🔄 In Progress | 8/10 tasks (80%)   |

### Go-Live Blockers (Immediate Priorities)

1. ✅ ~~**Tavily Search API**~~ - Complete
2. ✅ ~~**Stripe Payments API**~~ - Complete
3. ✅ ~~**System Monitoring**~~ - Complete (Uptime Kuma at status.podforger.com)
4. ✅ ~~**Backup/Recovery**~~ - Complete (Daily automated backups to Cloudflare R2, 30-day retention, recovery tested)
5. ✅ **Security Audit** - Comprehensive review done
6. ✅ **Production Environment** - Setup and configuration


### Codebase Statistics

| Component | Count | Details |
|-----------|-------|---------|
| API Endpoints | 51 files | backend/app/api/v1/ |
| Services | 94 files | Business logic in backend/app/services/ |
| Database Tables | 59 | Across 8 categories |
| Alembic Migrations | 77 | Full schema history |
| Backend Tests | 442 files | pytest with 80%+ coverage target |
| Frontend Tests | 220 files | Playwright E2E + unit tests |
| UI Components | 214 | shadcn/ui + custom components |
| Page Files | 64 | Next.js App Router pages |
| Custom Hooks | 34 | TanStack Query hooks + utilities |
| TTS Services | 4 dirs | tts_common, tts_vibevoice, tts_chatterbox, tts_service |

---

## Development Guide

### Directory Structure

```
podforger/
├── backend/                  # FastAPI application
│   ├── app/
│   │   ├── api/v1/          # REST API endpoints
│   │   ├── models/          # SQLAlchemy models
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── services/        # Business logic
│   │   ├── auth/            # Authentication
│   │   ├── core/            # Configuration
│   │   ├── tasks/           # Background tasks
│   │   └── seeds/           # Seed data
│   ├── alembic/             # Migrations
│   └── tests/               # Backend tests
│
├── frontend/                 # Next.js application
│   ├── app/                 # App Router pages
│   │   ├── (auth)/          # Login, register
│   │   ├── (dashboard)/     # Protected pages
│   │   ├── admin/           # Admin interface
│   │   └── library/         # Public library
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── lib/             # Utilities, API client
│   │   └── types/           # TypeScript types
│   └── tests/               # E2E tests
│
├── tts_common/              # Shared TTS infrastructure
│   └── src/tts_common/      # Common models, worker base, DB
│
├── tts_vibevoice/           # VibeVoice TTS service
│   ├── src/vibevoice_service/  # API, worker, config
│   └── vibevoice_src/       # VibeVoice model code
│
├── tts_chatterbox/          # Chatterbox TTS service
│   └── src/chatterbox_service/  # API, worker, config
│
├── tts_service/             # Legacy TTS service (deprecated)
│
├── docs/                    # Documentation
├── scripts/                 # Automation scripts
└── docker-compose.*.yml     # Docker configurations
```

### Backend Development

```bash
# Create virtual environment
cd backend
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run tests with coverage
pytest --cov=app --cov-report=term-missing

# Create migration
alembic revision -m "description"

# Apply migrations
alembic upgrade head

# Lint and type check
ruff check . && mypy .
```

### Frontend Development

```bash
# Install dependencies
cd frontend
npm install

# Development server
npm run dev

# Run E2E tests
npm run test

# Production build
npm run build

# Type check
npm run type-check
```

### Database Operations

```bash
# Access PostgreSQL
docker compose exec postgres psql -U podforger

# Manual backup (automated backups run daily)
docker compose exec postgres pg_dump -U podforger > backup.sql

# Restore database
docker compose exec postgres psql -U podforger < backup.sql

# Automated backups via Dokploy
# - Schedule: Daily at 00:00
# - Retention: 30 days
# - Storage: Cloudflare R2 bucket "podforger-backups"
# - Recovery tested and verified
```

---

## Documentation Map

### Where to Find Information

| Need | Document | Path |
|------|----------|------|
| Project overview | This document | `podforger.md` |
| AI dev guidelines | CLAUDE.md | `CLAUDE.md` |
| Installation | INSTALL.md | `INSTALL.md` |
| Contributing | CONTRIBUTING.md | `CONTRIBUTING.md` |
| Database schema | db_datamodel.md | `docs/db_datamodel.md` |
| API reference | api-design.md | `docs/api-design.md` |
| Architecture | architecture.md | `docs/architecture.md` |
| Frontend structure | frontend-architecture.md | `docs/frontend-architecture.md` |
| Infrastructure | infrastructure.md | `docs/infrastructure.md` |
| Project roadmap | project_roadmap.md | `docs/project_roadmap.md` |
| Feature roadmap | FEATURES_ROADMAP.md | `docs/FEATURES_ROADMAP.md` |
| Launch checklist | LAUNCH_CRITICAL_PATH.md | `docs/LAUNCH_CRITICAL_PATH.md` |
| AI workflows | AI_DEVELOPMENT_STRATEGY.md | `docs/AI_DEVELOPMENT_STRATEGY.md` |
| TDD guidelines | AI_DEVELOPMENT_GUIDELINE.md | `docs/AI_DEVELOPMENT_GUIDELINE.md` |
| Observability | observability-guide.md | `docs/observability-guide.md` |
| Workflow A | WORKFLOW_A_FULL_PIPELINE.md | `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md` |
| Workflow B | WORKFLOW_B_FAST_TRACK.md | `docs/workflows/WORKFLOW_B_FAST_TRACK.md` |

### Decision Tree: Which Workflow?

```
START: What type of change?
    │
    ├─► API or Schema Change?
    │       │
    │       YES → Use Workflow A (Full Pipeline)
    │               • 9 phases, 2-4 hours
    │               • 3-4 human checkpoints
    │               • Contract validation required
    │
    └─► Bug Fix or Single-Component?
            │
            YES → Use Workflow B (Fast Track)
                    • 6 phases, 45-90 min
                    • 1 human checkpoint
                    • No contract changes
```

### Design Documents

Design documents (DD-*) are stored in `docs/design/` and provide detailed specifications:

---

## Key Design Decisions

### Why FastAPI over Django?

- **Async Native**: Better performance for I/O-bound operations (10K+ concurrent TTS jobs)
- **Auto OpenAPI**: Built-in API documentation generation
- **Modern Python**: Type hints, async/await throughout
- **Smaller Footprint**: Less opinionated, more flexibility

### Why PostgreSQL over MongoDB?

- **ACID Transactions**: Critical for billing and subscriptions
- **Complex Queries**: JOIN operations for analytics
- **JSONB Support**: Flexible schema where needed
- **Array Types**: Simple many-to-many without junction tables

### Why Database Queue over Redis?

- **Simpler Deployment**: One less service to manage
- **Sufficient Scale**: Good for <1000 tasks/min (our target)
- **ACID Properties**: Consistent job state tracking
- **Migration Path**: Can upgrade to Redis if needed

### Why Hybrid Cloud Architecture?

- **Cost Optimization**: Self-hosted GPU for TTS (~$0/month vs $300-500/month cloud)
- **Performance**: Low-latency GPU access for audio synthesis
- **Flexibility**: Scale cloud components independently
- **Control**: Full ownership of audio processing pipeline

### Why Database-Driven Prompts?

- **Runtime Configurability**: Change prompts without deployment
- **A/B Testing**: Compare prompt variations easily
- **Version Tracking**: History of all prompt changes
- **Multi-Tenant Ready**: Per-podcast prompt customization

### Why Async TTS Jobs?

- **Non-Blocking**: API responds in <1s vs 30-90s blocking
- **Retry Logic**: Automatic failure recovery
- **Progress Tracking**: Real-time synthesis status
- **Scalability**: Queue-based processing for burst handling

---

## Quality Standards

### Test-Driven Development (TDD)

TDD is **mandatory** for all code changes:

```
1. RED    → Write failing test first
2. GREEN  → Minimal implementation to pass
3. REFACTOR → Clean up code, maintain tests
```

### Coverage Requirements

| Component | Minimum Coverage |
|-----------|------------------|
| Backend | 80% |
| Frontend | E2E coverage for critical paths |

### Code Style

**Python (Backend)**:
- snake_case for variables and functions
- Type hints required on all functions
- Async/await for all I/O operations
- Docstrings for public functions

**TypeScript (Frontend)**:
- Strict mode enabled
- Server components by default
- Client components only when necessary
- TanStack Query for server state

### Linting and Type Checking

```bash
# Backend
ruff check backend/
mypy backend/

# Frontend
npm run lint
npm run type-check
```

### Pre-Commit Checks

All commits must pass:
- Linting (ruff, ESLint)
- Type checking (mypy, TypeScript)
- Tests (pytest, Playwright)
- Coverage thresholds

---

## Troubleshooting

### Common Issues

#### Database Connection Failed

```bash
# Check PostgreSQL is running
docker compose ps

# Check connection string
echo $DATABASE_URL

# Restart database
docker compose restart postgres
```

#### Migrations Out of Sync

```bash
# Check current migration
alembic current

# View migration history
alembic history

# Upgrade to latest
alembic upgrade head

# Downgrade if needed
alembic downgrade -1
```

#### TTS Jobs Not Processing

```bash
# Check TTS service status
docker compose logs tts_service

# Verify Tailscale connection
tailscale status

# Check job queue
docker compose exec postgres psql -U podforger -c "SELECT * FROM tts_jobs WHERE status='pending'"
```

#### Frontend Build Errors

```bash
# Clear Next.js cache
rm -rf frontend/.next

# Reinstall dependencies
cd frontend && rm -rf node_modules && npm install

# Check TypeScript errors
npm run type-check
```

#### LLM API Errors

```bash
# Check Ollama is running (dev)
curl http://localhost:11434/api/tags

# Verify API keys in .env
cat .env | grep -E "(OPENAI|ANTHROPIC)"

# Check Langfuse for traces (dev)
open http://localhost:3001

# Check Langfuse in production (internal-only access via VPS)
# Access via Dokploy dashboard or internal network
```

#### System Health Monitoring Issues

```bash
# Check health endpoint directly
curl http://localhost:8000/health

# View monitoring status
open https://status.podforger.com

# Check Uptime Kuma logs
docker compose logs uptime-kuma

# Verify all services are accessible
curl http://localhost:8000/health        # Backend health
curl http://localhost:3000/              # Frontend
curl http://localhost:11434/api/tags     # Ollama
curl http://localhost:8002/health        # TTS service
```

### Getting Help

1. Check existing documentation (see [Documentation Map](#documentation-map))
2. Search existing issues on GitHub
3. Create a new issue with reproduction steps
4. Include relevant logs and environment details

---

## Contributing

### Development Workflow

1. **Fork** the repository
2. **Create** a feature branch (`feature/your-feature`)
3. **Follow TDD** - write tests first
4. **Ensure** all tests pass and coverage meets thresholds
5. **Submit** a pull request with clear description

### Commit Message Format

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

### Pull Request Checklist

- [ ] Tests written and passing
- [ ] Coverage thresholds met (80%+)
- [ ] Linting and type checking pass
- [ ] Documentation updated (if applicable)
- [ ] db_datamodel.md updated (if schema changed)
- [ ] OpenAPI types regenerated (if API changed)

### Code Review Focus Areas

- Security vulnerabilities (OWASP Top 10)
- Performance implications
- Test coverage
- Documentation completeness
- Architectural consistency

See `CONTRIBUTING.md` for detailed guidelines.

---

## Resources

### External Documentation

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Next.js Documentation](https://nextjs.org/docs)
- [SQLAlchemy 2.0 Documentation](https://docs.sqlalchemy.org/)
- [TanStack Query Documentation](https://tanstack.com/query/latest)
- [Tailwind CSS Documentation](https://tailwindcss.com/docs)

### Project Links

- GitHub Repository: `https://github.com/innovation-ways/podforger`
- API Documentation: `http://localhost:8000/docs` (when running)
- Langfuse Dashboard (dev): `http://localhost:3001` (when running)
- Langfuse Dashboard (prod): Internal-only on VPS (langfuse/langfuse:2.95.1)

### Contact

For questions, feature requests, or bug reports:
- Create an issue on GitHub
- Email: support@podforger.io (planned)

---

## License

Copyright (c) 2024 Innovation Ways. All rights reserved.

---

**Document Version**: 2.5
**Last Updated**: 2026-02-01
**Maintainer**: PodForger Team
