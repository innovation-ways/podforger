# Development Process Documents

Practical workflows, testing strategies, and operational procedures.

## Documents

| File | Purpose |
|------|---------|
| `10-DEVELOPMENT_WORKFLOW.md` | Workflow A (full) and B (fast track) |
| `11-DATABASE_MANAGEMENT.md` | Alembic migrations, seeding, schema docs |
| `12-TESTING_STRATEGY.md` | Testing pyramid, TDD, coverage |
| `13-CICD_PIPELINE.md` | GitHub Actions, deployment automation |
| `14-CODE_REVIEW_PROCESS.md` | Review standards, severity levels |
| `15-TESTING_TOOLING_GUIDE.md` | Makefile, Allure, Testcontainers, Playwright |

## Workflow Decision

Use **Workflow A** (Full Pipeline) when:
- New features or complex changes
- Database schema modifications
- Security-sensitive code

Use **Workflow B** (Fast Track) when:
- Bug fixes with clear scope
- Documentation updates
- Configuration changes

## Testing Pyramid

- 70% Unit tests (fast, isolated)
- 20% Integration tests (real database)
- 10% E2E tests (browser automation)

## Critical Rules

- **MUST** create Alembic migration for ANY schema change
- **MUST** update `docs/db_datamodel.md` with migration
- **MUST** achieve 80%+ test coverage
- **NEVER** skip integration tests for database code
- **NEVER** merge without passing CI

## Key Commands

See `15-TESTING_TOOLING_GUIDE.md` for complete Makefile reference.
