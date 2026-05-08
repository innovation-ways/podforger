# PodForger

> **Your personal AI podcast studio — forging tomorrow's conversations, today.**

PodForger turns RSS news feeds into fully produced, multi-speaker podcast episodes — automatically, without any manual editing or recording.

**Try it now at [podforger.com](https://www.podforger.com)**

---

## What does it look like?

### Home dashboard — your podcast library
![PodForger Home](docs/img/Podforger_home.png)

### Podcast page — manage episodes and settings
![PodForger Podcasts](docs/img/Podforger_podcast.png)

### Episode page — listen, read the script, and share
![PodForger Episode](docs/img/Podforger_episode.png)

---

## What is PodForger?

Think of PodForger as a robot podcast producer that works around the clock. You point it at news sources you care about — technology, finance, sports, whatever you like — and it:

1. **Reads the news** for you, pulling full articles from your chosen RSS feeds
2. **Picks the best stories** using AI to filter out noise and focus on what matters to you
3. **Writes a podcast script** with multiple AI hosts (called *casters*) having a real conversation about the news
4. **Records the episode** using AI voices that sound natural and distinct
5. **Publishes it** so you can listen on any device, wherever you are

The result is a personalised audio podcast ready to play — every single day, with zero effort on your part.

---

## Why would I want this?

Most of us want to stay informed but don't have time to read dozens of articles. PodForger solves that by:

- **Saving time** — listen during your commute, workout, or while cooking instead of reading
- **Staying current** — fresh episodes generated daily from real news
- **Personalised content** — you choose the topics and sources, so every episode is relevant to you
- **No more noise** — AI curates and filters so only the most relevant stories make the cut
- **Conversational format** — instead of a robot reading headlines, you get a natural back-and-forth between AI hosts

---

## Key Features

| Feature | What it means for you |
|---|---|
| **AI Casters** | Virtual podcast hosts with distinct personalities, voices, and areas of expertise — not just text-to-speech robots |
| **Multi-speaker conversations** | Episodes feel like real discussions, not monologues |
| **Full article extraction** | Goes beyond short RSS summaries to read the whole article |
| **Topic filtering** | AI classifies articles so your podcast stays on-topic |
| **Multiple TTS engines** | Supports several open-source voice engines for natural-sounding audio (local deployment only)|
| **RSS feed management** | Add any RSS feed as a content source (local deployment only)|
| **Custom podcast settings** | Control episode length, number of hosts, content focus, and more |
| **Subscription tiers** | Free and paid plans with different episode limits |

---

## The AI Caster System

One of PodForger's most distinctive features is the **Caster** — a virtual podcast host with their own name, personality, expertise, and voice.

```
Alex Thompson
├─ Role:        Tech journalist and host
├─ Expertise:   AI, emerging tech, industry trends
├─ Personality: Analytical, curious, storytelling-focused
└─ Voice:       Professional male voice

Dr. Sarah Chen
├─ Role:        AI policy expert (guest)
├─ Expertise:   AI regulation, ethics, policy
├─ Personality: Scholarly, measured, authoritative
└─ Voice:       Professional female voice
```

Hosts appear in every episode. Guests are matched by AI to the episode's topics — so if an episode is about cybersecurity, a cybersecurity specialist guest is selected automatically.

---

## Try it Live

The easiest way to experience PodForger is at **[podforger.com](https://www.podforger.com)** — no installation required.

Create a free account, setup a new podcast, and trigger your first episode generation.

---

## Run it Locally

If you want to host your own instance or contribute to development, here is a minimal setup:

### What you need first

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (or Docker Engine 24+ on Linux)
- [Node.js 18+](https://nodejs.org/)
- [Ollama](https://ollama.ai/) — for running an AI model locally (or an OpenAI / Anthropic API key)

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/innovation-ways/podforger.git
cd podforger

# 2. Create the shared Docker network
docker network create podforger-network

# 3. Copy and configure environment files
cp backend/.env.template backend/.env.dev
cp frontend/.env.template frontend/.env.local
# Open both files and set NEXTAUTH_SECRET to the same random string in both
```

```bash
# 4. Start the backend services (database, API, worker, scheduler)
docker compose -f docker-compose.dev.yml up -d postgres minio api worker scheduler

# 5. Check the API is running
curl http://localhost:8000/health
```

```bash
# 6. Start the frontend
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000** for the app and **http://localhost:8000/docs** for the interactive API explorer.

For a complete walkthrough including TTS configuration, environment variables, and troubleshooting, see [docs/DEVELOPMENT_SETUP.md](docs/DEVELOPMENT_SETUP.md).

---

## Technical Overview

> This section is for developers and contributors.

### Architecture

| Layer | Technology |
|---|---|
| **Backend API** | Python 3.12 + FastAPI (async) |
| **Database** | PostgreSQL 15 + SQLAlchemy 2.0 + Alembic |
| **Frontend** | Next.js 16 (App Router) + React 19 + Tailwind CSS 4 |
| **UI Components** | shadcn/ui |
| **State management** | TanStack Query v5 |
| **Authentication** | NextAuth.js with httpOnly cookies |
| **LLM inference** | Ollama (self-hosted), OpenAI, Anthropic |
| **TTS engines** | Chatterbox, Fish Speech, F5-TTS, Dia (self-hosted GPU) |
| **Object storage** | S3-compatible (Cloudflare R2 in production, MinIO locally) |
| **Task queue** | Async worker + scheduler (TTS is fully non-blocking) |
| **LLM observability** | Langfuse (traces, costs, prompt management) |
| **Monitoring** | Uptime Kuma + Prometheus-compatible endpoints |

### Testing

- **442 backend tests** (unit + integration with real PostgreSQL via Testcontainers)
- **220 Playwright E2E tests** covering the full frontend
- **80%+ coverage enforced** in CI
- **Test-Driven Development** — tests are written before implementation

### Production Infrastructure

- Hosted on a VPS via [Dokploy](https://dokploy.com/)
- TTS runs on a home GPU server connected via Tailscale VPN
- Storage: Cloudflare R2
- Domain: [podforger.com](https://www.podforger.com) with SSL
- Status page: [status.podforger.com](https://status.podforger.com)

### AI-First Development

PodForger was built using an AI-agent-driven development workflow — the majority of code was written by AI agents (Claude Code) following a strict TDD discipline with automated quality gates at every stage.

```
Human writes task spec  →  AI writes tests + code  →  Automated QA gates
→  AI code review  →  Risk-based human approval  →  Canary deployment
```

See [docs/AI_DEVELOPMENT_GUIDELINE.md](docs/AI_DEVELOPMENT_GUIDELINE.md) for the full methodology.

---

## Documentation

| Document | Purpose |
|---|---|
| [docs/DEVELOPMENT_SETUP.md](docs/DEVELOPMENT_SETUP.md) | Full local setup walkthrough and troubleshooting |
| [docs/architecture.md](docs/architecture.md) | System architecture deep-dive |
| [docs/api-design.md](docs/api-design.md) | API design (217 endpoints) |
| [docs/database/schema.md](docs/database/schema.md) | Auto-generated database ERD |
| [docs/TESTING_STRATEGY.md](docs/TESTING_STRATEGY.md) | Testing strategy and coverage targets |
| [docs/infrastructure.md](docs/infrastructure.md) | Infrastructure and deployment guide |
| [docs/PRODUCTION_DEPLOYMENT_GUIDE.md](docs/PRODUCTION_DEPLOYMENT_GUIDE.md) | Production deployment procedures |
| [docs/observability-guide.md](docs/observability-guide.md) | Langfuse, logging, and monitoring |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to contribute |
| [CLAUDE.md](CLAUDE.md) | Guidelines for AI-agent development |

---

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

---

## Acknowledgments

**Backend**: [FastAPI](https://fastapi.tiangolo.com/), [SQLAlchemy](https://www.sqlalchemy.org/), [Alembic](https://alembic.sqlalchemy.org/), [Pydantic](https://docs.pydantic.dev/)

**Frontend**: [Next.js](https://nextjs.org/), [shadcn/ui](https://ui.shadcn.com/), [TanStack Query](https://tanstack.com/query), [NextAuth.js](https://next-auth.js.org/)

**AI & LLM**: [Ollama](https://ollama.ai/), [Langfuse](https://langfuse.com/), [Claude](https://claude.ai/)

**TTS Engines**: [Chatterbox](https://github.com/resemble-ai/chatterbox), [Fish Speech](https://github.com/fishaudio/fish-speech), [F5-TTS](https://github.com/SWivid/F5-TTS), [Dia](https://github.com/nari-labs/dia)

**Testing**: [pytest](https://pytest.org/), [Playwright](https://playwright.dev/), [Vitest](https://vitest.dev/), [Testcontainers](https://testcontainers.com/)

---

## Trademark

"Innovation Ways" and associated logos are trademarks of Innovation Ways - Unipessoal LDA.
The Apache-2.0 license grants rights to the code; it does not grant rights to use the trademarks.
See [TRADEMARK.md](TRADEMARK.md) for permitted and prohibited uses.
