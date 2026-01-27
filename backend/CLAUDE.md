# Backend CLAUDE.md

FastAPI backend for PodForger - async Python with SQLAlchemy 2.0.

## Quick Navigation

| Task | Location |
|------|----------|
| Add API endpoint | `app/api/v1/` |
| Add business logic | `app/services/` |
| Add database model | `app/models/` + Alembic migration |
| Add Pydantic schema | `app/schemas/` |
| Add background task | `app/tasks/` |
| Add unit test | `tests/unit/<domain>/` |
| Add integration test | `tests/integration/<domain>/` |

---

## Critical Rules

- **MUST** use `async/await` for ALL database operations
- **MUST** put business logic in services, NOT routes
- **MUST** run `make schema-docs` to update schema docs after migrations
- **NEVER** hardcode LLM prompts (use `prompt_templates` table)
- **NEVER** use blocking TTS calls (use async job queue)

---

## Directory Structure

```
backend/
├── app/
│   ├── main.py           # Entry point (route order matters!)
│   ├── api/v1/           # REST endpoints
│   │   └── admin/        # Admin panel endpoints
│   ├── services/         # Business logic
│   │   ├── tts_providers/    # Multi-TTS abstraction
│   │   └── llm_clients/      # Multi-LLM abstraction
│   ├── models/           # SQLAlchemy ORM
│   ├── schemas/          # Pydantic validation
│   ├── core/             # Config, database, security
│   ├── auth/             # JWT + NextAuth integration
│   └── tasks/            # Background tasks
├── alembic/              # Database migrations
└── tests/
    ├── unit/             # Fast tests (no DB)
    └── integration/      # Real DB tests
```

---

## Commands

```bash
docker compose up backend              # Run backend
alembic revision -m "description"      # Create migration
alembic upgrade head                   # Apply migrations
pytest tests/unit/ -v                  # Unit tests
make allure-integration                # Integration tests
ruff check app/ && mypy app/           # Lint + type check
```

---

## Key Files

| File | Purpose |
|------|---------|
| `app/main.py` | App entry, router registration (ORDER MATTERS) |
| `app/core/config.py` | All settings from env vars |
| `app/core/database.py` | Async SQLAlchemy setup |
| `app/api/dependencies.py` | Auth & RBAC dependencies |
| `app/models/__init__.py` | Model exports (import from here) |

---

## Patterns (References)

| Pattern | Reference |
|---------|-----------|
| Async DB operations | `app/services/episode_service.py` |
| Dependency injection | `app/api/dependencies.py` |
| Service layer | `app/services/podcast_service.py` |
| TTS provider factory | `app/services/tts_providers/factory.py` |
| LLM client selection | `app/services/llm_config_selector.py` |

---

## API Organization

| Prefix | Purpose |
|--------|---------|
| `/auth` | Authentication |
| `/api/v1/` | Main API |
| `/api/v1/admin/` | Admin panel (React-Admin) |
| `/api/v1/podcasts/public` | Public discovery (no auth) |
| `/audio` | Static audio files |

---

## Gotchas

- **Route order in main.py** - Static routes (`/public`) before dynamic (`/{id}`)
- **Two auth methods** - Bearer token OR NextAuth httpOnly cookie
- **TTS is async** - Submit job → poll for completion (DD-16)
- **Prompts in DB** - Use `PromptTemplateService`, never hardcode

---

## More Info

| Topic | Location |
|-------|----------|
| Database schema | `docs/database/schema.md` (auto-generated) |
| Episode generation | `docs/architecture.md#episode-generation` |
| TTS architecture | `docs/design/DD-16-Async-TTS-Job-Architecture.md` |
| Prompt management | `docs/design/DD-18-Prompt-Management.md` |
