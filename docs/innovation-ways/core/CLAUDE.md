# Core Foundation Documents

Foundational principles and technology decisions that govern all development.

## Documents

| File | Purpose |
|------|---------|
| `01-PHILOSOPHY_PRINCIPLES.md` | SOLID, DRY, KISS, YAGNI principles |
| `02-TECHNOLOGY_STACK.md` | Technology choices with rationale |
| `03-ARCHITECTURE_PATTERNS.md` | Layered architecture, repository/service patterns |
| `04-QUALITY_STANDARDS.md` | Definition of Done, quality gates, metrics |

## Key Principles

- **Evidence over assumptions** - All claims must be verifiable
- **Quality over speed** - Technical debt compounds
- **Simplicity over cleverness** - Maintainable beats impressive

## Technology Stack Summary

- **Backend**: FastAPI + SQLAlchemy 2.0 (async) + Pydantic V2
- **Frontend**: Next.js + React + TanStack Query
- **Database**: PostgreSQL + Alembic migrations
- **Testing**: pytest + Testcontainers + Playwright + Allure

## Critical Rules

- **MUST** follow layered architecture (Presentation -> Application -> Domain -> Infrastructure)
- **MUST** use dependency injection for testability
- **NEVER** bypass service layer from API endpoints
- **NEVER** use ORMs in presentation layer

## Related

- Implementation details: `../process/`
- AI agent usage: `../ai-development/`
