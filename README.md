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

- **Language**: Python 3.11+ with FastAPI
- **Database**: PostgreSQL 15+ with Alembic migrations
- **LLM**: Ollama (self-hosted multiple models), OpenAI, Anthropic

### Frontend
- **Framework**: Next.js 16 (App Router)
- **UI**: React 19 + Tailwind CSS 4 + shadcn/ui
- **State**: TanStack Query v5
- **Forms**: React Hook Form + Zod

### Testing
- **Unit**: pytest (Python), Jest/Vitest (TypeScript)
- **Integration**: pytest with async support
- **E2E**: Playwright (220 frontend tests, 442 backend tests)
- **Coverage**: 80%+ backend target

### Observability
- **LLM Tracking**: Langfuse (production deployed on Dokploy VPS, traces, costs, prompts)
- **Logging**: Structlog (structured JSON logs)
- **Monitoring**: Uptime Kuma (health checks, status page)
- **Metrics**: Prometheus-compatible endpoints (planned)

---

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+
- Ollama with LLM models (`qwen2.5`, `llama3`, `mistral`)

### Installation & Setup

```bash
# 1. Clone repository
git clone https://github.com/yourusername/podforger.git
cd podforger

# 2. Install CLI dependencies
pip install -r scripts/requirements.txt

# 3. Interactive setup wizard
./podforger_cli.py setup
# Prompts for: database config, Ollama URL, model names

# 4. Deploy containers and load seed data
./podforger_cli.py deploy
# Starts: PostgreSQL container
# Creates: Database schema via Alembic
# Loads: Seed data (1 podcast, 3 casters, 3 RSS sources)

# 5. Validate system readiness
./podforger_cli.py validate
```

**📖 Detailed Installation Guide**: See [`INSTALL.md`](INSTALL.md) for troubleshooting and configuration options.

### Generate Your First Episode

```bash
# 1. Fetch articles from RSS sources
./podforger_cli.py ingest-rss

# 2. Classify article relevance with LLM
./podforger_cli.py classify

# 3. Generate podcast episode (default: today's date)
./podforger_cli.py generate-episode

# 4. Check system status
./podforger_cli.py status
```

### Seed Data Included

After running `deploy`, you'll have:
- **Podcast**: "PodForger Tech Cast" (tech news)
- **Casters**: Alex (host), Jordan (co-host), Sam (analyst)
- **RSS Sources**: TechCrunch, Ars Technica, The Verge
- **LLM Configs**: 5 Ollama configurations for different tasks

### CLI Commands Reference

| Command            | Purpose                             |
|--------------------|-------------------------------------|
| `setup`            | Interactive configuration wizard    |
| `validate`         | Check system readiness              |
| `deploy`           | Start containers, load seed data    |
| `status`           | Show system dashboard               |
| `ingest-rss`       | Fetch articles from RSS feeds       |
| `classify`         | Classify article relevance with LLM |
| `generate-episode` | Create podcast episode              |

**Full CLI Guide**: See [`docs/cli-guide.md`](docs/cli-guide.md) for comprehensive documentation.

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

| Document                                                        | Purpose                               | Audience                         | Status  |
|-----------------------------------------------------------------|---------------------------------------|----------------------------------|---------|
| [database/schema.md](docs/database/schema.md)                   | Auto-generated database ERD           | Backend Developers, DBAs         | Auto    |
| [architecture.md](docs/architecture.md)                         | Complete system architecture          | Architects, Senior Developers    | TBD     |
| [project_roadmap.md](docs/project_roadmap.md)                   | Milestone tracking and task breakdown | Project Management, Contributors | TBD     |
| [infrastructure.md](docs/infrastructure.md)                     | Infrastructure & deployment guide     | DevOps, Backend Developers       | TBD     |
| [cli-guide.md](docs/cli-guide.md)                               | Complete CLI usage guide              | All Users, Developers            | ✅ Done |
| [docker_deployment.md](docs/docker_deployment.md)               | Docker deployment guide               | DevOps, System Administrators    | TBD     |
| [observability-guide.md](docs/observability-guide.md)           | Complete observability guide          | DevOps, Backend Developers, SREs | TBD     |
| [cli_testing_report.md](docs/cli_testing_report.md)             | CLI testing results & verification    | QA, Contributors                 | TBD     |
| [CLAUDE.md](CLAUDE.md)                                          | AI agent development guidelines       | AI Agents, Claude Code users     | Ongoing |
| [docs/database-management.md](docs/database-management.md)      | Database operations guide             | Backend Developers, DBAs         | TBD     |


### Development Principles

- **Test-Driven Development (TDD)**: Always write tests first
- **No Partial Features**: Complete implementations only, no TODOs
- **Contract Testing**: Define service contracts upfront
- **Feature Flags**: New features behind flags for safe rollouts
- **Observability**: Metrics, logs, traces from day one

---

## Roadmap

**Current Status**: 🎉 **LIVE IN PRODUCTION** at [podforger.com](https://podforger.com)

### Phase Overview (as of 2026-01-26)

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

See [project_roadmap.md](docs/project_roadmap.md) for detailed task breakdown.


## Acknowledgments

- **Ollama**: Local LLM inference
- **FastAPI**: Modern Python web framework
- **Claude**: AI pair programming partner

