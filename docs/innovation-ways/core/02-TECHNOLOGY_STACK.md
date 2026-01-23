# Technology Stack

**Version**: 1.0
**Last Updated**: 2025-01-23
**Audience**: Both Human Developers and AI Agents

---

## Overview

This document defines Innovation Ways' standard technology stack for full-stack web applications. Every technology choice includes rationale, alternatives considered, and guidance on when exceptions are appropriate.

**Key Constraint**: All technologies must be **open source** to ensure licensing flexibility for proprietary products, open source releases, and third-party licensing.

---

## Why This Matters

A standardized technology stack enables:
- **Reduced decision fatigue** - Teams don't reinvent the wheel for each project
- **Knowledge sharing** - Expertise transfers between projects
- **Hiring efficiency** - Clear skill requirements for candidates
- **Maintenance simplicity** - Common patterns across the organization

---

## Stack Overview

| Layer | Technology | License | Purpose |
|-------|------------|---------|---------|
| **Backend Framework** | FastAPI | MIT | API development |
| **Backend ORM** | SQLAlchemy 2.0 | MIT | Database access |
| **Backend Validation** | Pydantic V2 | MIT | Data validation |
| **Frontend Framework** | Next.js | MIT | React meta-framework |
| **Frontend UI** | React 19 | MIT | Component library |
| **Frontend State** | TanStack Query | MIT | Server state management |
| **Database** | PostgreSQL | PostgreSQL License | Primary data store |
| **Migrations** | Alembic | MIT | Schema versioning |
| **Unit Testing** | pytest | MIT | Python testing |
| **E2E Testing** | Playwright | Apache 2.0 | Browser automation |
| **CI/CD** | GitHub Actions | - | Automation pipeline |
| **Security (SAST)** | Bandit | Apache 2.0 | Static analysis |
| **Security (DAST)** | OWASP ZAP | Apache 2.0 | Dynamic analysis |
| **API Contracts** | OpenAPI 3.1 | Apache 2.0 | API specification |

---

## Backend Framework: FastAPI

### Why FastAPI

FastAPI is our standard backend framework for API development.

**Key Benefits:**
- **Performance**: Handles 20,000+ requests/second (4x Flask's throughput)
- **Async-native**: Built on Starlette with full async/await support
- **Type Safety**: Pydantic integration provides automatic validation
- **Auto-documentation**: OpenAPI and JSON Schema generated automatically
- **Modern Python**: Leverages Python 3.8+ features (type hints, async)

**Performance Benchmarks (2025):**
| Framework | Requests/Second | Memory Usage |
|-----------|-----------------|--------------|
| FastAPI | 20,000+ | 156 MB |
| Flask | 4,000-5,000 | 203 MB |
| Django REST | 2,000-3,000 | 287 MB |

### Alternatives Considered

#### Django + Django REST Framework

| Aspect | Django | FastAPI |
|--------|--------|---------|
| **Admin Interface** | Built-in, excellent | None (build yourself) |
| **ORM** | Included, mature | Use SQLAlchemy |
| **Async Support** | Limited (Django 5.2 improved) | Native |
| **Learning Curve** | Steeper | Gentler |
| **Batteries Included** | Many | Minimal |

**When to Use Django Instead:**
- Projects requiring extensive admin interfaces
- CMS or content-heavy applications
- Teams with strong Django expertise
- Projects where synchronous ORM is acceptable

#### Flask

| Aspect | Flask | FastAPI |
|--------|-------|---------|
| **Async Support** | None (use Quart) | Native |
| **Validation** | Manual | Automatic via Pydantic |
| **Documentation** | Manual | Auto-generated |
| **Learning Curve** | Very gentle | Gentle |

**When to Use Flask Instead:**
- Very simple APIs (< 10 endpoints)
- Prototypes that will be rewritten
- Teams unfamiliar with async Python

### FastAPI Best Practices

```python
# Standard project structure
backend/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── users.py
│   │       └── podcasts.py
│   ├── core/
│   │   ├── config.py
│   │   └── database.py
│   ├── models/
│   ├── schemas/
│   ├── services/
│   └── main.py
├── tests/
├── alembic/
└── pyproject.toml
```

**Key Patterns:**
- Use dependency injection for services
- Separate routes (API) from business logic (services)
- Use Pydantic schemas for request/response validation
- Always use async database operations

---

## Frontend Framework: Next.js

### Why Next.js

Next.js is our standard frontend framework for React applications.

**Key Benefits:**
- **Market Dominance**: Used by Netflix, TikTok, Notion, Nike
- **Rendering Flexibility**: SSR, SSG, ISR, and client-side rendering
- **Developer Experience**: Fast refresh, built-in routing, API routes
- **Performance**: Automatic code splitting, image optimization
- **Ecosystem**: Largest React ecosystem and community

**Adoption (2025):**
Next.js remains the most popular React meta-framework according to State of JS 2024.

### Alternatives Considered

#### Remix

| Aspect | Remix | Next.js |
|--------|-------|---------|
| **Philosophy** | Web fundamentals | Full-stack React |
| **Data Loading** | Nested routes, loaders | getServerSideProps, etc. |
| **Deployment** | Anywhere | Optimal on Vercel |
| **Community Size** | Growing | Largest |
| **Backing** | Shopify | Vercel |

**When to Use Remix Instead:**
- Heavy form-based applications (progressive enhancement)
- Projects prioritizing web standards over React conventions
- E-commerce (Shopify Hydrogen is built on Remix)

#### SvelteKit

| Aspect | SvelteKit | Next.js |
|--------|-----------|---------|
| **Bundle Size** | Smallest (compiler) | Larger (runtime) |
| **Learning Curve** | New paradigm | React knowledge transfers |
| **Hiring Pool** | Smaller | Largest |
| **Ecosystem** | Growing | Mature |

**When to Use SvelteKit Instead:**
- Performance-critical applications where bundle size matters
- Small teams willing to invest in Svelte expertise
- Projects where React's virtual DOM overhead is problematic

### Next.js Best Practices

```
frontend/
├── app/                    # App Router (Next.js 13+)
│   ├── (auth)/            # Route groups
│   │   └── login/
│   ├── (dashboard)/
│   │   └── podcasts/
│   ├── api/               # API routes (proxy to backend)
│   ├── layout.tsx
│   └── page.tsx
├── components/
│   ├── ui/                # Reusable UI components
│   └── features/          # Feature-specific components
├── lib/
│   ├── api/               # API client
│   └── hooks/             # Custom hooks
├── public/
└── package.json
```

**Key Patterns:**
- Use App Router (not Pages Router) for new projects
- Implement API proxy to backend (never expose backend directly)
- Use TanStack Query for server state management
- Co-locate components with their features

---

## Database: PostgreSQL

### Why PostgreSQL

PostgreSQL is our standard database for all production applications.

**Key Benefits:**
- **Enterprise-Grade**: ACID compliant, battle-tested at scale
- **Extensibility**: PostGIS, pg_vector, JSONB, custom types
- **Performance**: MVCC, sophisticated query planner, parallel queries
- **Standards Compliance**: Most SQL-compliant open source database
- **Ecosystem**: Excellent tooling, cloud support, community

**When PostgreSQL Excels:**
- Complex queries and joins
- Data analytics (window functions, CTEs)
- Geospatial applications (PostGIS)
- Applications requiring strong data integrity

### Alternatives Considered

#### MySQL/MariaDB

| Aspect | PostgreSQL | MySQL |
|--------|------------|-------|
| **JSON Support** | Excellent (JSONB) | Good (JSON) |
| **Geospatial** | PostGIS (superior) | GIS (basic) |
| **Complex Queries** | Excellent | Good |
| **Replication** | Flexible | Easier setup |
| **Cloud Support** | All major clouds | All major clouds |

**When to Use MySQL Instead:**
- Simple read-heavy web applications
- WordPress or other MySQL-native CMS
- Teams with strong MySQL expertise

#### SQLite

| Aspect | PostgreSQL | SQLite |
|--------|------------|--------|
| **Concurrency** | High | Limited (DB-level locking) |
| **Scalability** | Excellent | Single machine |
| **Setup** | Server required | Embedded |
| **Use Case** | Production | Development/testing/embedded |

**When to Use SQLite Instead:**
- Development and testing environments
- Mobile applications (embedded)
- Single-user desktop applications
- Prototypes

### PostgreSQL Best Practices

- Always use UUID primary keys for distributed systems
- Use JSONB for flexible schema data, not as a replacement for proper modeling
- Create indexes for frequently queried columns
- Use connection pooling in production (PgBouncer or built-in)
- Enable `log_statement = 'all'` in development to catch N+1 queries

---

## Database Migrations: Alembic

### Why Alembic

Alembic is our standard database migration tool for Python projects.

**Key Benefits:**
- **SQLAlchemy Integration**: Native support for SQLAlchemy models
- **Version Control**: Migrations are tracked in git
- **Rollback Support**: Every migration has upgrade() and downgrade()
- **Auto-generation**: Can detect model changes automatically
- **Flexibility**: Works with any Python project, not just web frameworks

### How Alembic Works

```
alembic/
├── versions/                    # Migration files
│   ├── 2025_01_01_0001_initial_schema.py
│   ├── 2025_01_15_0002_add_users_table.py
│   └── 2025_01_20_0003_add_email_column.py
├── env.py                       # Migration environment
└── script.py.mako               # Template for new migrations
```

**Migration Lifecycle:**
```bash
# Create new migration
alembic revision -m "add users table"

# Auto-generate from model changes
alembic revision --autogenerate -m "add email column"

# Apply migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# Check current version
alembic current
```

### Alternatives Considered

#### Django Migrations

| Aspect | Alembic | Django Migrations |
|--------|---------|-------------------|
| **Framework** | Any Python | Django only |
| **Auto-detect** | Optional | Automatic |
| **Flexibility** | High | Medium |
| **Learning Curve** | Steeper | Gentler |

**When to Use Django Migrations:** When using Django framework.

#### Prisma Migrate

| Aspect | Alembic | Prisma Migrate |
|--------|---------|----------------|
| **Language** | Python | TypeScript/Node |
| **Rollback** | Built-in | No native rollback |
| **Schema** | Python models | Prisma schema file |

**When to Use Prisma:** When using Node.js/TypeScript backend.

### Alembic Best Practices

**Migration File Naming:**
```
YYYY_MM_DD_HHMM_description.py
2025_01_20_1400_add_podcast_episodes_table.py
```

**Always Include Downgrade:**
```python
def upgrade():
    op.add_column('users', sa.Column('email', sa.String(255)))

def downgrade():
    op.drop_column('users', 'email')
```

**Test Migrations Both Ways:**
```bash
alembic upgrade head
alembic downgrade -1
alembic upgrade head
```

---

## Testing: pytest + Playwright

### Unit/Integration Testing: pytest

**Why pytest:**
- **Simplicity**: Plain assert statements, no boilerplate
- **Fixtures**: Powerful, reusable test setup
- **Plugins**: Rich ecosystem (coverage, async, mocking)
- **Adoption**: 52%+ of Python developers use pytest

**pytest vs unittest:**
| Aspect | pytest | unittest |
|--------|--------|----------|
| **Syntax** | Simple asserts | Assertion methods |
| **Fixtures** | Powerful, flexible | setUp/tearDown only |
| **Discovery** | Automatic | Manual or naming convention |
| **Output** | Rich, detailed | Basic |
| **Plugins** | Extensive ecosystem | Limited |

### E2E Testing: Playwright

**Why Playwright:**
- **Cross-browser**: Chromium, Firefox, WebKit
- **Speed**: Fastest E2E framework (4.5s avg vs Cypress 9.4s)
- **Modern**: Built for modern web (auto-wait, test isolation)
- **CI/CD Native**: Designed for automation

**Playwright vs Cypress vs Selenium:**
| Aspect | Playwright | Cypress | Selenium |
|--------|------------|---------|----------|
| **Speed** | Fastest | Slowest | Medium |
| **Browsers** | All major | Chromium + Firefox | All |
| **Languages** | Multiple | JavaScript only | All |
| **Parallel** | Built-in | Paid feature | Grid required |
| **Mobile** | Emulation | No | Appium integration |

**When to Use Cypress:** JavaScript-only teams wanting simpler setup.
**When to Use Selenium:** Legacy systems or mobile testing needs.

### Testing Structure

```
tests/
├── unit/                   # Isolated unit tests
│   ├── services/
│   └── models/
├── integration/            # Component interaction tests
│   ├── api/
│   └── services/
└── e2e/                    # End-to-end browser tests
    ├── specs/
    └── fixtures/
```

---

## CI/CD: GitHub Actions

### Why GitHub Actions

**Key Benefits:**
- **Integration**: Native GitHub integration
- **Cloud-Native**: No infrastructure to manage
- **Marketplace**: Thousands of reusable actions
- **Matrix Builds**: Test across multiple versions/OS
- **Cost**: Free for public repos, reasonable for private

### Alternatives Considered

#### GitLab CI

| Aspect | GitHub Actions | GitLab CI |
|--------|----------------|-----------|
| **Integration** | GitHub native | GitLab native |
| **Security** | Good | Best (built-in scanning) |
| **Self-hosting** | GitHub Enterprise | GitLab CE/EE |
| **All-in-one** | No (GitHub is SCM) | Yes (full DevOps) |

**When to Use GitLab CI:** Self-hosted GitLab or need integrated DevOps platform.

#### Jenkins

| Aspect | GitHub Actions | Jenkins |
|--------|----------------|---------|
| **Infrastructure** | Managed | Self-hosted |
| **Customization** | Good | Unlimited |
| **Learning Curve** | Low | High |
| **Plugins** | Marketplace | 2000+ plugins |

**When to Use Jenkins:** Enterprise environments requiring full control.

### Standard Pipeline

```yaml
# .github/workflows/ci.yml
name: CI Pipeline

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - name: Install dependencies
        run: pip install -r requirements.txt
      - name: Lint
        run: ruff check .
      - name: Type check
        run: mypy .
      - name: Security scan
        run: bandit -r app/
      - name: Test
        run: pytest --cov=app --cov-fail-under=80
```

---

## Security Tools

### SAST: Bandit

**Purpose:** Static Application Security Testing for Python code.

**What Bandit Detects:**
- SQL injection patterns
- Hardcoded passwords/secrets
- Insecure use of eval/exec
- Weak cryptographic functions
- Command injection risks

**Integration:**
```bash
# In CI/CD
bandit -r app/ -f json -o bandit-report.json

# Pre-commit hook
repos:
  - repo: https://github.com/PyCQA/bandit
    hooks:
      - id: bandit
```

### DAST: OWASP ZAP

**Purpose:** Dynamic Application Security Testing against running applications.

**What ZAP Tests:**
- SQL injection
- Cross-site scripting (XSS)
- Authentication bypass
- Session management issues
- OWASP Top 10 vulnerabilities

**When to Run:** Integration/staging environments, not production.

---

## API Contracts: OpenAPI

### Contract-First Development

OpenAPI specifications serve as the **single source of truth** for API design.

**Benefits:**
- **No Drift**: Generated types ensure frontend/backend alignment
- **Parallel Development**: Teams work from shared contract
- **Auto-Documentation**: API docs generated automatically
- **Type Generation**: TypeScript and Pydantic models from spec

**Workflow:**
1. Design API contract in OpenAPI YAML
2. Generate TypeScript types for frontend
3. Generate Pydantic models for backend
4. Implement against generated types
5. Validate implementation matches contract

**Type Generation Tools:**
- Frontend: `openapi-typescript`
- Backend: `datamodel-codegen`
- Validation: `schemathesis`

---

## State of the Art (2025-2026)

### Current Trends

1. **FastAPI Adoption**: Grew from 29% to 38% among Python developers (40% YoY increase)
2. **Async-First**: Synchronous frameworks losing ground
3. **Type Safety**: TypeScript and Python type hints are non-negotiable
4. **AI Integration**: 85% of developers use AI coding assistants
5. **Contract-First**: OpenAPI/GraphQL contracts prevent integration issues

### Emerging Technologies (Watch List)

| Technology | Status | Consideration |
|------------|--------|---------------|
| **TypeSpec** | Maturing | OpenAPI alternative from Microsoft |
| **Bun** | Stable | Faster Node.js alternative |
| **Deno** | Stable | Secure TypeScript runtime |
| **htmx** | Growing | Hypermedia-driven approach |
| **Svelte 5** | Released | Compiler improvements |

---

## Decision Summary

| Decision | Choice | Primary Reason |
|----------|--------|----------------|
| Backend Framework | FastAPI | Performance + async + type safety |
| Frontend Framework | Next.js | Ecosystem + flexibility + adoption |
| Database | PostgreSQL | Reliability + extensibility + standards |
| Migrations | Alembic | SQLAlchemy integration + flexibility |
| Unit Testing | pytest | Simplicity + power + ecosystem |
| E2E Testing | Playwright | Speed + cross-browser + modern |
| CI/CD | GitHub Actions | Integration + simplicity + cost |

---

## References

### Official Documentation
- [FastAPI](https://fastapi.tiangolo.com/)
- [Next.js](https://nextjs.org/docs)
- [PostgreSQL](https://www.postgresql.org/docs/)
- [Alembic](https://alembic.sqlalchemy.org/)
- [pytest](https://docs.pytest.org/)
- [Playwright](https://playwright.dev/)

### Comparison Sources
- [FastAPI vs Django vs Flask 2025](https://ingeniousmindslab.com/blogs/fastapi-django-flask-comparison-2025/)
- [Next.js vs Remix vs SvelteKit 2026](https://www.nxcode.io/resources/news/nextjs-vs-remix-vs-sveltekit-2025-comparison)
- [PostgreSQL vs MySQL vs SQLite](https://runcloud.io/blog/sqlite-vs-mysql-vs-postgresql)
- [Alembic vs Django Migrations](https://atlasgo.io/blog/2025/02/10/the-hidden-bias-alembic-django-migrations)
- [pytest vs unittest](https://www.browserstack.com/guide/pytest-vs-unittest)
- [Playwright vs Cypress vs Selenium 2025](https://thinksys.com/qa-testing/playwright-vs-selenium-vs-cypress/)
- [GitHub Actions vs GitLab CI vs Jenkins](https://sanj.dev/post/github-actions-gitlab-ci-jenkins-comparison-2025)

---

**Document End**
