# Contributing to PodForger

PodForger is an AI-powered podcast generation platform built with FastAPI, Next.js 16, PostgreSQL, and self-hosted TTS. This guide covers everything you need to contribute effectively.

---

## Table of Contents

1. [Setting Up Your Dev Environment](#1-setting-up-your-dev-environment)
2. [Development Workflow](#2-development-workflow)
3. [Code Standards](#3-code-standards)
4. [Testing Requirements](#4-testing-requirements)
5. [Database Changes](#5-database-changes)
6. [Submitting Issues](#6-submitting-issues)
7. [Developer Certificate of Origin (DCO)](#7-developer-certificate-of-origin-dco)
8. [Submitting Pull Requests](#8-submitting-pull-requests)
9. [Rules That Will Get Your PR Rejected](#9-rules-that-will-get-your-pr-rejected)

---

## 1. Setting Up Your Dev Environment

### Prerequisites

- Docker and Docker Compose (Docker Engine 24+)
- Node.js 20+ and npm
- Python 3.12+
- Git

### Step 1: Clone and configure environment files

```bash
git clone <repository-url>
cd podforger

# Backend environment
cp backend/.env.template backend/.env.dev

# Frontend environment
cp frontend/.env.template frontend/.env.local
```

Edit both files and fill in the required values before proceeding.

### Step 2: Create the Docker network

This step is required before any `docker compose` commands will work.

```bash
docker network create podforger-network
```

### Step 3: Start infrastructure services

```bash
docker compose -f docker-compose.dev.yml up -d postgres minio api worker scheduler
```

Verify the API is healthy:

```bash
curl http://localhost:8000/health
```

### Step 4: Apply database migrations

```bash
cd backend
alembic upgrade head
```

### Step 5: Install and start the frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend will be available at `http://localhost:3000`.

### Step 6: Install pre-commit hooks

```bash
pip install pre-commit
pre-commit install
```

Pre-commit hooks enforce linting and formatting checks on every commit. They are not optional.

---

## 2. Development Workflow

### Branch naming

Use the following prefixes:

| Type | Pattern | Example |
|------|---------|---------|
| Feature | `feature/<short-description>` | `feature/rss-source-pagination` |
| Bug fix | `fix/<short-description>` | `fix/episode-status-reset` |
| Database | `db/<short-description>` | `db/add-caster-language-column` |
| Docs | `docs/<short-description>` | `docs/update-api-endpoints` |

Branch from `main` and keep branches short-lived.

### TDD is mandatory

All code must follow the red-green-refactor cycle:

1. Write a failing test that describes the expected behavior
2. Write the minimal code needed to make it pass
3. Refactor while keeping tests green

Do not open a PR for implementation code that does not have tests written alongside it. This is enforced during review.

### Where things go

| What you are building | Location |
|-----------------------|----------|
| API endpoint | `backend/app/api/v1/` |
| Business logic | `backend/app/services/` |
| Database model | `backend/app/models/` |
| Pydantic schema | `backend/app/schemas/` |
| Background task | `backend/app/tasks/` |
| Frontend page | `frontend/app/(dashboard)/` |
| React component | `frontend/components/<feature>/` |
| API hook | `frontend/lib/hooks/` |
| Unit test (backend) | `backend/tests/unit/<domain>/` |
| Integration test (backend) | `backend/tests/integration/<domain>/` |
| Unit test (frontend) | `frontend/tests/unit/` |
| E2E test | `frontend/tests/e2e/specs/` |

---

## 3. Code Standards

### Backend (Python)

Run all of the following before pushing:

```bash
cd backend

# Format
ruff format app/

# Lint
ruff check app/

# Type check
mypy app/
```

All three must pass with no errors. The pre-commit hooks run these automatically, but CI will also block merges if any check fails.

Additional requirements:
- Use `async/await` for every database operation without exception
- Put business logic in `app/services/`, not in route handlers
- Use `PromptTemplateService` for any LLM prompt — never write prompt strings inline in code
- Apply prompt injection detection on all user-supplied text that reaches an LLM

### Frontend (TypeScript)

```bash
cd frontend

# Lint
npm run lint

# Type check
npm run type-check

# Production build (catches additional errors)
npm run build
```

Additional requirements:
- Mark components that use hooks or browser APIs with `'use client'`
- Fetch server data via TanStack Query hooks, not direct `fetch` calls
- Use `shadcn/ui` primitives from `components/ui/` for UI elements
- Use the NextAuth.js session for auth state — never access JWT tokens directly
- Never put secrets, API keys, or environment credentials in client-side code

---

## 4. Testing Requirements

### Coverage gate

The project enforces **80% minimum overall test coverage**. PRs that drop coverage below this threshold will not be merged.

Target coverage by area:

| Area | Minimum |
|------|---------|
| API endpoints | 85% |
| Business logic (services) | 90% |
| Database models | 80% |
| Utilities | 85% |
| UI components | 75% |
| Overall | 80% |

### Running backend tests

```bash
cd backend

# Unit tests only
make allure-unit

# Integration tests only (requires running postgres)
make allure-integration

# All backend tests
make allure-all
```

### Running frontend tests

```bash
cd frontend

# Unit tests
npm run test

# E2E tests (requires running backend and frontend)
npm run test:e2e
```

### Test types and where they live

**Unit tests** test a single function or class in isolation using mocks. They must be fast (under one second each) and require no database or network access.

**Integration tests** use a real test database via Testcontainers and test service boundaries and data persistence. Each test runs in a transaction that is rolled back automatically — no cleanup code is needed.

**E2E tests** use Playwright against a running stack. Only cover critical user journeys. Do not write E2E tests for things that can be covered by unit or integration tests.

### Writing tests

Name tests descriptively so failures are self-explanatory:

```python
# Good
async def test_generate_topics_returns_empty_list_when_no_articles_provided():

# Bad
async def test_generate_topics():
```

Test edge cases and error conditions, not just the happy path.

---

## 5. Database Changes

Any change to a SQLAlchemy model requires a migration. This is not optional.

### Creating a migration

```bash
cd backend

# Create the migration file
alembic revision --autogenerate -m "add language column to casters"

# Review the generated file in alembic/versions/ before applying
alembic upgrade head
```

Always review the auto-generated migration file before applying it. Auto-generation is not always correct for complex schema changes.

### Update schema documentation

After applying any migration, regenerate the schema docs:

```bash
cd backend
make schema-docs
```

Commit the updated `docs/database/schema.md` alongside your migration file. PRs with schema changes that are missing the updated docs will be sent back.

### Migration checklist

- [ ] Migration file created with a clear, descriptive name
- [ ] Migration applied locally with `alembic upgrade head`
- [ ] `make schema-docs` run and output committed
- [ ] Existing tests pass against the updated schema
- [ ] New tests cover the model change

---

## 6. Submitting Issues

Use GitHub Issues for bug reports and feature requests.

### Bug reports should include

- Steps to reproduce the problem
- What you expected to happen
- What actually happened (include error messages or logs)
- Environment details (OS, Python version, Node version, Docker version)

### Feature requests should include

- The problem you are trying to solve
- Your proposed solution or approach
- Any alternatives you considered

Do not open issues for questions. Use the project's discussion forum or community channel instead.

**Important**: If you find a TODO comment in the code that needs tracking, open a GitHub issue for it rather than leaving the comment in place. TODO comments in code are not permitted (see [section 9](#9-rules-that-will-get-your-pr-rejected)).

---

## 7. Developer Certificate of Origin (DCO)

**All commits must be signed off** per the [Developer Certificate of Origin](https://developercertificate.org/).

Add a `Signed-off-by` trailer to each commit automatically by using `-s` on `git commit`:

```bash
git commit -s -m "feat: add new capability"
```

This produces:

```
feat: add new capability

Signed-off-by: Your Name <your.email@example.com>
```

By signing off, you certify that you wrote the code (or have the right to submit it) under this project's [Apache-2.0](LICENSE) license. See the [DCO text](https://developercertificate.org/) for the full certification.

If you forget to sign off a commit, you can amend:

```bash
git commit --amend -s --no-edit
```

PRs with unsigned commits will fail the DCO status check and cannot be merged.

---

## 8. Submitting Pull Requests

### Before opening a PR

Run this checklist locally:

```bash
# Backend
cd backend
ruff format app/ && ruff check app/ && mypy app/
make allure-all

# Frontend
cd frontend
npm run lint && npm run type-check
npm run test
npm run build
```

Everything must pass before the PR is opened.

### PR requirements

- Title is concise and describes what the PR does, not how
- Description explains the problem being solved and the approach taken
- Links to the related GitHub issue (use `Closes #<number>` to auto-close)
- All commits are focused — one logical change per commit is preferred
- No unrelated changes bundled in

### PR checklist

- [ ] Tests written before implementation (TDD)
- [ ] All tests passing
- [ ] Coverage at or above 80%
- [ ] Linting and type checks pass
- [ ] No TODO comments — GitHub issues created instead
- [ ] Database migration included if schema changed
- [ ] `docs/database/schema.md` regenerated if schema changed
- [ ] No hardcoded LLM prompts — added to `prompt_templates` table
- [ ] TTS calls use the async job pattern (submit job, poll for completion)

### Review process

- PRs require at least one approving review before merge
- Address all reviewer comments — either make the change or explain why not
- Keep the PR updated with `main` if it falls behind

---

## 9. Rules That Will Get Your PR Rejected

These are hard rejections. Address them before requesting re-review.

**No TODO comments in code.** Open a GitHub issue instead and reference the issue number in a comment if needed. Example: `# See issue #42` is acceptable where context is needed; `# TODO: fix this` is not.

**No partial implementations or stub functions.** Every function must be complete and tested. Do not merge `pass`, `raise NotImplementedError`, or placeholder return values.

**No hardcoded LLM prompts.** All prompts must live in the `prompt_templates` database table and be accessed via `PromptTemplateService`. Prompt strings written directly in Python or TypeScript files will be rejected.

**No blocking TTS calls.** TTS generation is handled asynchronously. Submit a job and poll for completion. Direct blocking calls to the TTS service will be rejected.

**No direct token access in the frontend.** Authentication state must come from the NextAuth.js session. Any code that reads JWT tokens from cookies, headers, or local storage directly in client code will be rejected.

**No secrets in client code.** API keys, tokens, or credentials must never appear in frontend source files. Use server-side API routes or environment variables that are never exposed to the browser.

**No schema changes without a migration.** If a SQLAlchemy model changes and there is no corresponding Alembic migration in the PR, the PR will be sent back.

**Coverage below 80%.** If the PR causes overall test coverage to drop below 80%, it will not be merged until coverage is restored.
