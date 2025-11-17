# CLAUDE.md

This file provides essential context and guidance for Claude Code when working with PodForger.

## Project Context

**PodForger** is an AI-powered podcast generation platform that automatically creates multi-speaker news podcasts from RSS feeds using LLMs and TTS. Built with **FastAPI** (backend), **Next.js 16** (frontend), **PostgreSQL 15+**, and **VibeVoice TTS** (RTX 5090 GPU).

**Current Stage**: Phase 2 (80% complete) - Frontend connected to backend, core features functional
**Architecture**: Hybrid cloud (Cloud VPS for API/Frontend, Home GPU server for TTS via Tailscale VPN)
**Key Constraint**: Cost optimization through self-hosted GPU workloads (~$300-500/month savings)

---

## ⚠️ Critical Context & Gotchas

### Database-First Design
- **`docs/db_datamodel.md`** is the SINGLE SOURCE OF TRUTH (18 tables)
- NEVER modify schema without Alembic migration first
- ALWAYS update `db_datamodel.md` in the SAME commit as migration
- Update table count in header when adding/removing tables
- Migrations: `backend/alembic/versions/`

### Contract-First API Development
- ALL APIs require OpenAPI contracts BEFORE implementation
- Backend: FastAPI decorators auto-generate OpenAPI at `/docs`
- Frontend: TypeScript types in `frontend/src/types/`
- Backend: Pydantic models in `backend/app/schemas/`
- Contract changes = Workflow A (9-phase validation pipeline)

### TTS Architecture (DD-16 Async Pattern)
- **Standalone Docker service** on home server (NOT in backend monolith)
- Async job queue via `tts_jobs` table
- Backend submits jobs → TTS worker processes → polls for completion
- ❌ NEVER use blocking TTS calls (legacy methods DEPRECATED)
- Communication: Tailscale VPN (prod), localhost (dev)
- DB user: `tts_user` with limited permissions (read podcasts/episodes/casters, read/write tts_jobs)

### Prompt Management (DD-18)
- ALL LLM prompts in `prompt_templates` table (NOT hardcoded)
- 8 templates seeded via migration: `article_classification`, `topic_generation`, `script_*`
- Service: `backend/app/services/prompt_template_service.py`
- ❌ NEVER hardcode prompt strings in code

### Multi-LLM Strategy
- **Dev**: Ollama (self-hosted, free) - qwen2.5, llama3, mistral
- **Prod**: OpenAI (script gen), Anthropic (topics), Ollama (classification)
- Config: `llm_configurations` table with `usage_context` + `priority` fields
- Track costs: `cost_per_1k_input_tokens` and `cost_per_1k_output_tokens`

### Frontend Status (Phase 2)
- **80% complete** - Core UI and backend integration working
- Next.js 16 App Router + React 19 + TanStack Query
- Authentication: NextAuth.js with JWT (httpOnly cookies)
- API client: `frontend/lib/api/client.ts`
- **Remaining 20%**: Settings page, advanced features, polish

### Prompt Injection Detection
- REQUIRED for all user-facing text inputs
- Function: `backend/app/core/security.py::detect_prompt_injection()`
- Logs incidents to `security_incidents` table
- Apply to: podcast descriptions, topic focus, caster personalities

---

## Conventions

### Python (Backend)
- Style: snake_case, type hints REQUIRED, async/await ONLY
- Framework: FastAPI 0.115+, SQLAlchemy 2.0 (async), Pydantic V2
- Error handling: Raise `HTTPException` with specific status codes
- Tests: pytest with asyncio, 80%+ coverage ENFORCED
- Linting: `ruff check backend/` + `mypy backend/`

### TypeScript (Frontend)
- Style: Strict mode enabled, TanStack Query for server state
- Framework: Next.js 16 (App Router), React 19, Tailwind CSS 4
- Components: shadcn/ui (`components/ui/`), app-specific (`components/podcasts/`)
- API: `lib/api/client.ts` wrapper, httpOnly cookies for auth
- Linting: `npm run lint` + `npm run type-check`

### File Structure
- Backend services: `backend/app/services/`
- API routes: `backend/app/api/v1/`
- Database models: `backend/app/models/`
- Frontend pages: `frontend/app/(dashboard)/`, `frontend/app/(auth)/`
- Tests: `backend/tests/unit/`, `backend/tests/integration/`, `frontend/tests/e2e/`

---

## Workflow Selection

**Use Workflow A (Full Pipeline)** when:
- Adding/changing API endpoints or database schema
- Multi-component changes (backend + frontend)
- Security-sensitive code (auth, payments)
- 9 phases, 2-4 hours, 3-4 human checkpoints
- **Doc**: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`

**Use Workflow B (Fast Track)** when:
- Bug fixes, single-component changes
- NO schema or contract changes
- Refactoring without API changes
- 6 phases, 45-90 min, 1 checkpoint
- **Doc**: `docs/workflows/WORKFLOW_B_FAST_TRACK.md`

**TDD MANDATORY** (both workflows):
1. 🔴 RED: Write failing test first
2. 🟢 GREEN: Minimal implementation to pass
3. 🔵 REFACTOR: Clean up code
4. Coverage: 80%+ or CI fails

**Workflow details**: See `docs/AI_DEVELOPMENT_STRATEGY.md` for decision tree

---

## ❌ NEVER Do This

### Database
- ❌ Modify schema without Alembic migration
- ❌ Forget to update `docs/db_datamodel.md` (same commit!)
- ❌ Use blocking DB calls (use async/await)
- ❌ Hardcode database URLs (use `settings.DATABASE_URL`)

### Development
- ❌ Skip TDD (tests BEFORE code, always)
- ❌ Commit TODO comments (create GitHub issues instead)
- ❌ Create stub functions (`raise NotImplementedError()`)
- ❌ Partial implementations (complete features or don't commit)
- ❌ Skip test coverage checks (<80% = fail)

### API & Integration
- ❌ Hardcode LLM prompts (use `prompt_templates` table)
- ❌ Use blocking TTS calls (use async job queue pattern)
- ❌ Skip prompt injection detection on user inputs
- ❌ Modify OpenAPI without regenerating types
- ❌ Change DB schema without updating `db_datamodel.md`

### Frontend
- ❌ Bypass authentication (use `getServerSession`)
- ❌ Put secrets in client code (use server env vars)
- ❌ Skip accessibility checks (WCAG 2.1 AA required)
- ❌ Use client components unnecessarily (prefer server components)

---

## Quick Commands

### Testing (New Infrastructure)
```bash
# Setup
make install                  # Install all dependencies

# Database Management
make test-db-status           # Check database health
make test-db-migrate          # Apply migrations
make test-db-rebuild          # Rebuild from scratch (nuclear)

# Run Tests
make test-integration         # Run integration tests
make test-unit                # Fast unit tests
make test-coverage            # Full coverage report

# View Results
make test-report              # Show latest test results
make help                     # See all commands
```

### Backend
```bash
# Development
docker compose up backend                     # Run backend
alembic revision -m "description"             # Create migration
alembic upgrade head                          # Apply migration
ruff check backend/ && mypy backend/          # Lint + type check

# API docs
open http://localhost:8000/docs               # OpenAPI docs
```

### Frontend
```bash
# Development
cd frontend && npm run dev                    # Dev server
npm run test                                  # Playwright E2E tests
npm run build                                 # Production build
npm run type-check                            # TypeScript check
npm run lint                                  # ESLint

# Open app
open http://localhost:3000
```

### Database
```bash
docker compose exec postgres psql -U podforger            # Access DB
docker compose exec postgres pg_dump -U podforger > backup.sql  # Backup
```

---

## Key Technical Decisions

**FastAPI over Django**
Modern async/await, auto OpenAPI docs, better API performance (10K+ concurrent TTS jobs)

**PostgreSQL over MongoDB**
ACID transactions for billing, complex queries, JSONB for flexibility, arrays for simple many-to-many

**Database Queue over Redis**
Simpler deployment (one less service), good for <1000 tasks/min, can migrate to Redis if needed

**Hybrid Cloud Architecture**
Home RTX 5090 for TTS (~$0/month), Cloud VPS for API/Frontend/DB (~$50-150/month) = ~$300-500/month savings vs all-cloud

**Database-Driven Prompts (DD-18)**
Runtime configurability without deployments, A/B testing, version tracking in `prompt_templates` table

**Async TTS Jobs (DD-16)**
Non-blocking backend (job submission <1s vs 30-90s blocking), retry logic, progress tracking

---

## Documentation Map

| Document | Purpose |
|----------|---------|
| `docs/AI_DEVELOPMENT_STRATEGY.md` | Workflow A/B overview, decision trees |
| `docs/AI_DEVELOPMENT_GUIDELINE.md` | TDD details, agent prompts, quality gates |
| **`docs/db_datamodel.md`** | **DATABASE MASTER** (18 tables) |
| `docs/architecture.md` | System architecture, deployment, tech stack |
| `docs/frontend-architecture.md` | Next.js structure, component patterns |
| `docs/api-design.md` | REST API standards, endpoint docs |
| `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md` | 9-phase complex feature workflow |
| `docs/workflows/WORKFLOW_B_FAST_TRACK.md` | 6-phase bug fix workflow |
| `docs/design/DD-*.md` | Design documents for features |
| `docs/project_roadmap.md` | Feature phases, task tracking |

**Need workflow help?** → `AI_DEVELOPMENT_STRATEGY.md` Section 2 (Decision Tree)
**Need TDD examples?** → `AI_DEVELOPMENT_GUIDELINE.md` Section 5 (Red-Green-Refactor)
**Need API specs?** → `http://localhost:8000/docs` (auto-generated OpenAPI)

---

## Tech Stack

- **Backend**: Python 3.11+, FastAPI 0.115+, SQLAlchemy 2.0 (async), Pydantic V2
- **Frontend**: TypeScript 5.6+, Next.js 16, React 19, Tailwind CSS 4, TanStack Query v5
- **Database**: PostgreSQL 15+, Alembic migrations, asyncpg driver
- **TTS**: VibeVoice on RTX 5090 (standalone Docker service)
- **LLM**: Ollama (dev/classification), OpenAI GPT-4 (prod scripts), Anthropic Claude (prod topics)
- **Infrastructure**: Docker Compose, Nginx, Tailscale VPN, Cloudflare (future)
- **Testing**: pytest (backend 80%+ coverage), Playwright (frontend E2E)

---

## Important Project-Specific Notes

- **Episode state machine**: 8 states from `pending` → `completed` (see `docs/db_datamodel.md`)
- **User model split**: `full_name` split into `first_name` + `last_name` (migration 0208a9ac0c9a)
- **User preferences**: Use `user_preferences` table for theme/notifications (NOT user table)
- **Article content**: Full extraction required (1500+ words, not 200-word summaries)
- **Segment types**: 6 types (intro, news, main_transition, topic, quick_transition, outro)
- **Quality over speed**: Follow TDD and quality gates rigorously
- **Complete features only**: No partial implementations, TODOs, or placeholders

---

**Version**: 2.0
**Last Updated**: 2025-11-16
**Lines**: ~195
**For AI Development Strategy Details**: See `docs/AI_DEVELOPMENT_STRATEGY.md`
