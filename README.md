# PodForger

**AI-powered news podcast generation platform** that automatically creates multi-speaker podcast episodes from RSS news feeds.

---
## 🎯 What is PodForger?

PodForger is an **AI-powered podcast generation system** that automatically transforms daily news from RSS feeds into engaging, conversational audio podcasts. Think of it as your personal AI podcast production team that:

- Aggregates news from multiple sources
- Analyses and filters content based on your interests
- Generates podcast scripts with AI "casters" (hosts and guests)
- Creates discussion segments with multiple perspectives
- Produces high-quality audio episodes

**Tagline:** *"Forging Tomorrow's Conversations, Today"*

---

## 🤔 Why Does PodForger Exist?

### The Problem
- **Information overload**: Too many news sources to follow
- **Time constraints**: Reading takes time you don't have
- **Context switching**: Hard to stay informed while multitasking
- **Generic content**: Most podcasts aren't tailored to your specific interests

### The Solution
PodForger solves this by:
1. **Automating curation**: Intelligently filtering news based on your preferences
2. **Converting format**: Transforming written content into audio you can consume while commuting, exercising, or working
3. **Adding value**: Going beyond simple news reading with AI-generated discussion and analysis
4. **Personalizing**: Creating podcasts tailored to your specific interests and expertise level

---

## Vision

PodForger transforms written content into engaging audio podcasts using AI-driven content curation, script generation, and text-to-speech synthesis. Our mission is to make podcast creation accessible, automated, and scalable.

**Key Differentiators:**
- 🤖 **AI-First Development**: Majority of code written and validated by AI agents with comprehensive quality gates
- 🎙️ **Multi-Speaker Synthesis**: Natural-sounding conversations between AI-generated podcast hosts
- 📰 **Intelligent Curation**: LLM-powered article classification and topic discovery
- 📄 **Full Article Extraction**: Upgrade from 200-word RSS summaries to 1500+ word full articles using intelligent web scraping
- 🔄 **Fully Automated**: From RSS feed to published podcast episode without manual intervention
- 🎯 **Highly Customizable**: Configure topics, caster personalities, episode structure, and more


---

## 🎭 The AI Caster System

One of PodForger's unique features is the **AI Caster system** - virtual podcast hosts and guests with distinct personalities.

### Caster Profiles Include:
- **Name and bio**: Character background and expertise
- **Expertise areas**: Topics they specialize in (e.g., AI, cybersecurity, policy)
- **Personality traits**: Communication style (analytical, curious, practical)
- **Voice profile**: Audio characteristics for text-to-speech
- **Language**: Native language for the caster

### How Casters Are Used:
- **Hosts**: Default casters that appear in every episode
- **Guests**: Specialists selected based on episode topics
- **Smart matching**: AI selects guests whose expertise matches the content
- **Consistent personality**: Each caster maintains their character across episodes

### Example Casters:
```
Alex Thompson
├─ Role: Tech journalist and host
├─ Expertise: AI, emerging tech, industry trends
├─ Personality: Analytical, curious, storytelling-focused
└─ Voice: Professional male voice

Dr. Sarah Chen
├─ Role: AI policy expert (guest)
├─ Expertise: AI regulation, ethics, policy
├─ Personality: Scholarly, measured, authoritative
└─ Voice: Professional female voice
```

---

## AI-First Development Approach

PodForger pioneers an **AI-agent-driven development workflow** where the vast majority of code is written by AI agents with comprehensive quality assurance.

### AI Development Pipeline

```
┌──────────────────────┐
│ Human writes Task    │ (Requirements + Acceptance Criteria)
│ Specification (YAML) │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ AI Agent writes      │ (TDD: Tests First → Implementation)
│ Tests + Code         │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ Automated Quality    │ (Linting, Tests, Coverage, Security)
│ Gates (Stage 1-2)    │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ AI Code Reviewer     │ (Architecture, Security, Performance)
│ Analysis (Stage 3)   │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ Risk-Based Human     │ (Low: Auto-approve, Medium: Review,
│ Approval (Stage 4)   │  High: Full code review)
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ Canary Deployment    │ (5% → 25% → 50% → 100%)
│ to Production        │
└──────────────────────┘
```

**Quality Assurance:**
- ✅ 4-stage validation pipeline
- ✅ Risk scoring (0-40 scale, 4 factors)
- ✅ 80%+ code coverage requirement
- ✅ Contract testing between services
- ✅ Automated security scanning

---

## Technology Stack

- **Language**: Python 3.12+ with FastAPI
- **Database**: PostgreSQL 15+ with Alembic migrations
- **LLM**: Ollama (self-hosted multiple models), OpenAI, Anthropic

### Frontend
- **Framework**: Next.js 16 (App Router)
- **UI**: React 19 + Tailwind CSS 4 + shadcn/ui
- **State**: TanStack Query v5
- **Forms**: React Hook Form + Zod

### Testing
- **Unit**: pytest (Python), Vitest (TypeScript)
- **Integration**: pytest with Testcontainers (real database)
- **E2E**: Playwright (220 frontend tests)
- **Backend**: 442 tests total (unit + integration)
- **Coverage**: 80%+ enforced

### Observability
- **LLM Tracking**: Langfuse (production deployed on Dokploy VPS, traces, costs, prompts)
- **Logging**: Structlog (structured JSON logs)
- **Monitoring**: Uptime Kuma (health checks, status page)
- **Metrics**: Prometheus-compatible endpoints

---

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose (Engine 24+)
- Node.js 18+
- [Ollama](https://ollama.ai) running locally with at least one LLM model

### Installation & Setup

```bash
# 1. Clone the repository
git clone https://github.com/innovation-ways/podforger.git
cd podforger

# 2. Create the Docker network (required before any compose commands)
docker network create podforger-network

# 3. Configure environment files
cp backend/.env.template backend/.env.dev
cp frontend/.env.template frontend/.env.local
# Edit both files — at minimum, set NEXTAUTH_SECRET to the same value in both
```

```bash
# 4. Start infrastructure and backend services
docker compose -f docker-compose.dev.yml up -d postgres minio api worker scheduler

# 5. Verify the API is healthy
curl http://localhost:8000/health
```

```bash
# 6. Start the frontend
cd frontend
npm install
npm run dev
```

Visit `http://localhost:3000` for the UI and `http://localhost:8000/docs` for the interactive API docs.

### Triggering Episode Generation

```bash
# Trigger episode generation for a specific podcast
cd scripts && ./trigger_episode_generation.sh --podcast-id <id>
```

See [`docs/DEVELOPMENT_SETUP.md`](docs/DEVELOPMENT_SETUP.md) for a full setup walkthrough, troubleshooting, and TTS service configuration.

---

## Development Workflow

### For Human Developers

1. **Create feature branch**: `git checkout -b feature/your-feature`
2. **Write task specification**: Create spec document
3. **Implement with TDD**: Tests first, then implementation
4. **Run quality checks**: `pytest && ruff check && mypy`
5. **Create PR**: Automated CI/CD runs all checks
6. **Deploy**: Merge to main triggers deployment

### For AI Agent Development

1. **Task Specification**: Human creates task spec document
2. **AI Implementation**: Agent writes tests + code (TDD)
3. **Automated Validation**: Quality gates (4 stages)
4. **Risk Assessment**: Automatic risk scoring
5. **Approval Routing**: Low (auto) / Medium (review) / High (full review)
6. **Deployment**: Canary rollout with monitoring

---

## Key Documentation

| Document                                                              | Purpose                               | Audience                         |
|-----------------------------------------------------------------------|---------------------------------------|----------------------------------|
| [docs/database/schema.md](docs/database/schema.md)                   | Auto-generated database ERD           | Backend Developers, DBAs         |
| [docs/architecture.md](docs/architecture.md)                         | Complete system architecture          | Architects, Senior Developers    |
| [docs/api-design.md](docs/api-design.md)                             | API design (217 endpoints)            | Backend Developers, Integrators  |
| [docs/DEVELOPMENT_SETUP.md](docs/DEVELOPMENT_SETUP.md)               | Dev environment setup & troubleshooting | All Contributors               |
| [docs/infrastructure.md](docs/infrastructure.md)                     | Infrastructure & deployment guide     | DevOps, Backend Developers       |
| [docs/PRODUCTION_DEPLOYMENT_GUIDE.md](docs/PRODUCTION_DEPLOYMENT_GUIDE.md) | Production deployment procedures | DevOps, System Administrators    |
| [docs/observability-guide.md](docs/observability-guide.md)           | Observability guide (Langfuse, logs)  | DevOps, Backend Developers, SREs |
| [docs/TESTING_STRATEGY.md](docs/TESTING_STRATEGY.md)                 | Testing strategy and coverage targets | QA, All Contributors             |
| [docs/FEATURES_ROADMAP.md](docs/FEATURES_ROADMAP.md)                 | Feature roadmap and planning          | Project Management, Contributors |
| [docs/admin-setup.md](docs/admin-setup.md)                           | Admin panel configuration             | Administrators                   |
| [CONTRIBUTING.md](CONTRIBUTING.md)                                    | Contribution guide                    | All Contributors                 |
| [CLAUDE.md](CLAUDE.md)                                                | AI agent development guidelines       | AI Agents, Claude Code users     |


### Development Principles

- **Test-Driven Development (TDD)**: Always write tests first
- **No Partial Features**: Complete implementations only, no TODOs
- **Contract Testing**: Define service contracts upfront
- **Feature Flags**: New features behind flags for safe rollouts
- **Observability**: Metrics, logs, traces from day one

---

## Roadmap

**Current Status**: 🎉 **LIVE IN PRODUCTION** at [podforger.com](https://podforger.com)

### Phase Overview

| Phase | Focus | Status | Progress |
|-------|-------|--------|----------|
| Phase 0 | Foundation & Documentation | ✅ Complete | 8/8 (100%) |
| Phase 1 | Core Backend Implementation | ✅ Complete | 40/40 (100%) |
| Phase 2 | Frontend & Admin UI | ✅ Complete | 30/30 (100%) |
| Phase 3 | Distribution & Advanced | ✅ Complete | 15/15 (100%) |
| Phase 4 | Payments & Monetization | ✅ Complete | 16/16 (100%) |
| Phase 5 | Polish & Launch | ✅ Complete | 10/10 (100%) |

### Production Infrastructure

- **Hosting**: VPS via Dokploy (backend, worker, frontend)
- **TTS**: Self-hosted on home GPU server (Tailscale VPN)
- **Storage**: Cloudflare R2 (S3-compatible)
- **Database**: PostgreSQL on VPS with automated daily backups (30-day retention)
- **Domain**: podforger.com with SSL
- **Monitoring**: Uptime Kuma at [status.podforger.com](https://status.podforger.com)
- **Observability**: Langfuse on Dokploy VPS with dedicated PostgreSQL database (internal-only, LLM cost tracking and tracing)

### Remaining Post-Launch Tasks

1. ✅ ~~Tavily Search API integration~~ (complete)
2. ✅ ~~Stripe Payment API integration~~ (complete)
3. ✅ ~~Security audit~~ (complete)
4. ✅ ~~Production monitoring setup~~ (complete)
5. ✅ ~~Database backup automation~~ (complete)
6. ✅ ~~Production environment setup~~ (complete)

See [FEATURES_ROADMAP.md](docs/FEATURES_ROADMAP.md) for detailed task breakdown.


## Acknowledgments

**Backend**
- [FastAPI](https://fastapi.tiangolo.com/) — async Python web framework
- [SQLAlchemy](https://www.sqlalchemy.org/) — async ORM
- [Alembic](https://alembic.sqlalchemy.org/) — database migrations
- [Pydantic](https://docs.pydantic.dev/) — data validation

**Frontend**
- [Next.js](https://nextjs.org/) — React framework
- [shadcn/ui](https://ui.shadcn.com/) — UI component library
- [TanStack Query](https://tanstack.com/query) — server state management
- [NextAuth.js](https://next-auth.js.org/) — authentication

**AI & LLM**
- [Ollama](https://ollama.ai/) — local LLM inference
- [Langfuse](https://langfuse.com/) — LLM observability and tracing
- [Claude](https://claude.ai/) — AI pair programming partner

**TTS Engines**
- [VibeVoice](https://github.com/resemble-ai/chatterbox) — primary production TTS
- [Chatterbox](https://github.com/resemble-ai/chatterbox) — Resemble AI open-source TTS
- [Fish Speech](https://github.com/fishaudio/fish-speech) — multilingual TTS
- [F5-TTS](https://github.com/SWivid/F5-TTS) — flow matching TTS
- [Dia](https://github.com/nari-labs/dia) — native multi-speaker dialogue TTS

**Testing & Quality**
- [pytest](https://pytest.org/) — Python testing framework
- [Playwright](https://playwright.dev/) — E2E testing
- [Vitest](https://vitest.dev/) — frontend unit testing
- [Testcontainers](https://testcontainers.com/) — integration testing with real databases


## Trademark

"Innovation Ways" and associated logos are trademarks of Innovation Ways - Unipessoal LDA.
The Apache-2.0 license grants rights to the code; it does not grant rights to use the trademarks.
See [TRADEMARK.md](TRADEMARK.md) for permitted and prohibited uses.
