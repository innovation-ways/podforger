# PodForger CLAUDE.md

AI-powered podcast generation platform using FastAPI, Next.js 16, PostgreSQL, and self-hosted TTS.

## Quick Navigation

| Task | Location |
|------|----------|
| Add API endpoint | `backend/app/api/v1/` |
| Add service logic | `backend/app/services/` |
| Add database model | `backend/app/models/` + Alembic migration |
| Add frontend page | `frontend/app/(dashboard)/` |
| Add React component | `frontend/components/<feature>/` |
| Add API hook | `frontend/lib/hooks/` |
| Run backend tests | `cd backend && make allure-integration` |
| Run frontend tests | `cd frontend && npm run test` |

---

## Critical Rules

### Database
- **MUST** create Alembic migration for ANY schema change
- **MUST** run `make schema-docs` to auto-update schema documentation after migrations
- **MUST** use async/await for all database operations

### Development
- **MUST** write tests BEFORE implementation (TDD)
- **MUST** maintain 80%+ test coverage
- **NEVER** commit TODO comments (create GitHub issues)
- **NEVER** create partial implementations or stub functions

### API & Integration
- **NEVER** hardcode LLM prompts (use `prompt_templates` table)
- **NEVER** use blocking TTS calls (use async job queue)
- **MUST** apply prompt injection detection on user inputs

### Frontend
- **MUST** use NextAuth.js session (not direct token access)
- **NEVER** put secrets in client code

---

## Commands

```bash
# Backend
docker compose up backend              # Run backend
alembic revision -m "description"      # Create migration
alembic upgrade head                   # Apply migrations
cd backend && make allure-integration  # Run tests

# Frontend
cd frontend && npm run dev             # Dev server
npm run test                           # Unit tests
npm run build                          # Production build

# Database
docker compose exec postgres psql -U podforger

# Podforger
cd scripts && trigger_episode_generation.sh --podcast-id 13     # Trigger episode generation for podcast_id = 13

# Tests
make allure-unit            # Run unit tests
make allure-integration     # Run Integration tests
make allure-all             # Run Unit and integration tests
make e2e                    # Run end to end tests
```

---

## Key Files

| File | Purpose |
|------|---------|
| `docs/database/schema.md` | **DATABASE SCHEMA** - Auto-generated ERD from SQLAlchemy |
| `backend/app/main.py` | FastAPI app entry (route order matters!) |
| `backend/app/core/config.py` | All backend settings |
| `frontend/lib/api/client.ts` | API client with auth |
| `frontend/lib/auth-config.ts` | NextAuth.js configuration |

---

## Architecture Quick Reference

- **Backend**: FastAPI + SQLAlchemy 2.0 (async) + Pydantic V2
- **Frontend**: Next.js 16 (App Router) + React 19 + TanStack Query
- **Auth**: NextAuth.js with httpOnly cookies (F070)
- **TTS**: Standalone Docker service on home GPU (async job queue)
- **LLM**: Ollama (dev), OpenAI/Anthropic (prod)

---

## Gotchas

- **Route order in main.py matters** - Static routes before dynamic
- **TTS is async** - Submit job → poll for completion (DD-16)
- **Prompts in database** - Use `PromptTemplateService` (DD-18)
- **API proxy required** - Frontend requests go through `/api/v1/` proxy

---

## Documentation

| Topic | Location |
|-------|----------|
| Database schema | `docs/database/schema.md` (auto-generated via `make schema-docs`) |
| Architecture | `docs/architecture.md` |
| API design | `docs/api-design.md` |
| Workflow A (full) | `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md` |
| Workflow B (fast) | `docs/workflows/WORKFLOW_B_FAST_TRACK.md` |
| Backend details | `backend/CLAUDE.md` |
| Frontend details | `frontend/CLAUDE.md` |
