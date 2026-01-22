# Building PodForger: Architecture Decisions for a Solo Developer

**Status**: DRAFT - Review and personalize before publishing
**Target Platform**: Dev.to (cross-post to personal blog)
**Estimated Reading Time**: 8-10 minutes

---

## The Hook (Personalize This)

[YOUR PERSONAL STORY HERE - Something like:]

I have 47 RSS feeds in my reader. Technical blogs, industry news, research papers. I genuinely want to read them all, but between work and life, most sit unread for weeks.

Then I realized: I don't need to *read* them. I need to *hear* them.

That's how PodForger started - an AI-powered platform that turns any RSS feed into a podcast with natural-sounding hosts. Six months later, I'm preparing to launch it publicly. Here's what I learned building it as a solo developer.

---

## The Problem

**Content overload is real.** We subscribe to feeds with good intentions, but reading takes focus. Audio lets us consume while commuting, exercising, or doing chores.

Existing solutions didn't work for me:
- **Podcast apps** require finding podcasts that cover my specific interests
- **TTS browser extensions** sound robotic and tiresome
- **AI summarizers** still require reading

I wanted something that would take my RSS feeds and produce actual podcasts - with hosts, conversation flow, and natural voices.

---

## My Solution: PodForger

PodForger is a full-stack SaaS that:

1. **Fetches** articles from your RSS feeds
2. **Classifies** content using LLMs (relevance, topic, sentiment)
3. **Generates** podcast scripts with configurable "casters" (hosts)
4. **Synthesizes** natural speech using local GPU-accelerated TTS
5. **Delivers** episodes via standard podcast RSS feeds

The interesting technical challenge? Making this economically viable and performant as a solo developer.

---

## Architecture: The Hybrid Cloud Approach

Here's where I made my biggest architectural decision: **hybrid cloud with home GPU**.

```
┌─────────────────────────────────────────────────────────┐
│  CLOUD VPS (Hetzner ~$6/month)                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │   Next.js    │  │   FastAPI    │  │  PostgreSQL  │  │
│  │   Frontend   │──│   Backend    │──│   Database   │  │
│  │              │  │              │  │              │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
                         │
                         │ Tailscale VPN
                         ▼
┌─────────────────────────────────────────────────────────┐
│  HOME SERVER (RTX 5090 32GB)                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │  TTS Worker  │──│  VibeVoice   │──│ Audio Proc   │  │
│  │  (Poll DB)   │  │  (1.5B-7B)   │  │  (FFmpeg)    │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
```

### Why Hybrid?

**Cost comparison for TTS:**

| Provider | Per Episode (10 min) | Monthly (50 episodes) |
|----------|---------------------|----------------------|
| ElevenLabs | ~$3-5 | $150-250 |
| Google Cloud TTS | ~$2-3 | $100-150 |
| Home GPU (electricity) | ~$0.05 | ~$2.50 |

Self-hosted TTS gives me **95% cost reduction** at the expense of infrastructure complexity. For a side project where margins matter, this was worth it.

---

## The Async TTS Challenge

Here's where it got interesting. TTS generation takes **30-90 seconds per segment**. I couldn't:

- Block HTTP requests (timeout issues)
- Use synchronous processing (terrible UX)
- Rely on external webhooks (my home server isn't publicly accessible)

### Solution: Database-Backed Job Queue

Instead of Redis or RabbitMQ (more infrastructure to maintain), I used PostgreSQL as a job queue:

```python
# Backend creates a job
class TTSJobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

async def submit_tts_job(self, episode_id: int, segment_id: int) -> dict:
    """Submit TTS job by creating database record"""
    async with self._get_db_session() as session:
        segment = EpisodeSegment(
            episode_id=episode_id,
            segment_index=segment_id,
            tts_status=TTSJobStatus.PENDING,
            # ... other fields
        )
        session.add(segment)
        await session.commit()
```

The TTS worker on my home server polls for pending jobs:

```python
class TTSJobWorker:
    """Worker that polls database for TTS jobs and processes them."""

    async def run(self):
        while True:
            jobs = await self.get_pending_jobs()
            for job in jobs:
                await self.mark_processing(job)
                try:
                    audio = await self.generate_audio(job)
                    await self.upload_and_complete(job, audio)
                except Exception as e:
                    await self.mark_failed(job, str(e))

            await asyncio.sleep(self.poll_interval)
```

### Why PostgreSQL Over Redis?

1. **One fewer service** to deploy and monitor
2. **Transactional safety** - job state is always consistent
3. **Easy debugging** - just query the database
4. **Good enough performance** - polling every 5 seconds is fine for my scale

Trade-off: Not suitable for high-throughput systems. But for a side project doing 50-100 episodes/month? Perfect.

---

## Tech Stack Decisions

Every choice was made with "solo developer maintainability" in mind:

### Backend: FastAPI + SQLAlchemy 2.0

```python
# Async all the way down
async def get_episode(episode_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Episode)
        .options(selectinload(Episode.segments))
        .where(Episode.id == episode_id)
    )
    return result.scalar_one_or_none()
```

**Why FastAPI?**
- Async by default (critical for I/O-heavy operations)
- Automatic OpenAPI docs (less documentation work)
- Pydantic validation (catch errors at the boundary)
- Great typing support (IDE autocompletion saves time)

### Frontend: Next.js 16 + React 19

**Why Next.js?**
- Server components reduce client bundle size
- Built-in API routes for simple proxying
- File-based routing is intuitive
- Vercel deployment is trivial (though I'm using Dokploy)

### Auth: NextAuth.js with httpOnly Cookies

```typescript
// Session available server-side without extra requests
export default async function DashboardPage() {
  const session = await getServerSession(authOptions);
  if (!session) redirect('/login');

  return <Dashboard user={session.user} />;
}
```

**Why not JWT in localStorage?**
- XSS vulnerabilities
- Manual token refresh logic
- Security best practices favor httpOnly cookies

### Database: PostgreSQL (Just PostgreSQL)

No Redis. No MongoDB. No ElasticSearch. Just PostgreSQL with:
- JSONB columns for flexible data
- Full-text search for content discovery
- Advisory locks for job coordination
- pg_cron for scheduled tasks

**Fewer databases = fewer things to break at 2am.**

---

## What I Would Do Differently

### 1. Start with TDD Earlier

I retrofitted tests after building core features. This led to some architectural decisions that are harder to test. Starting with tests would have forced better design.

### 2. Use a Job Queue Library

Writing my own polling-based queue was educational but time-consuming. Libraries like `arq` or `dramatiq` would have saved weeks.

### 3. Define API Contracts First

I built the backend and frontend somewhat in parallel. An OpenAPI-first approach would have prevented several integration headaches.

---

## Results

Six months in:
- **442 backend tests**, 220 frontend tests
- **94 services**, 34 database models
- **214 React components** across user and admin interfaces
- **3 TTS providers** (VibeVoice, Chatterbox, Fish Speech)
- **Multi-LLM support** (Ollama, OpenAI, Anthropic)

The system generates a 10-minute podcast episode in about 5 minutes of processing time, at roughly $0.05 in electricity costs.

---

## Try PodForger

[PodForger is now live at podforger.ai](https://podforger.ai)

Turn your RSS feeds into podcasts. Natural voices. No per-episode fees.

---

## What's Next

I'm documenting more of this journey:
- **Next post**: The 95% TTS cost reduction deep-dive
- **Future**: FastAPI + Next.js integration patterns

Follow me on [Twitter/X](https://twitter.com/YOUR_HANDLE) for updates.

---

*About: I'm [Your Name], a software engineer building PodForger as a side project. This post is part of a series documenting the technical decisions behind shipping a production SaaS as a solo developer.*

---

## Publishing Notes (DELETE BEFORE PUBLISHING)

### Personalization Required:
- [ ] Add your personal story in the hook section
- [ ] Replace [Your Name] and [YOUR_HANDLE] with actual values
- [ ] Adjust the "Results" numbers if they've changed
- [ ] Update the podforger.ai link when live
- [ ] Add actual code snippets from your codebase if desired

### Where to Publish:
1. **Dev.to** - Primary (good SEO, developer audience)
2. **Hacker News** - After Dev.to gets some traction
3. **Reddit r/SideProject** - Cross-post with discussion prompt
4. **LinkedIn** - Shortened version for professional network

### Tags for Dev.to:
`#python` `#fastapi` `#nextjs` `#architecture` `#sideproject`

### Engagement Tips:
- Respond to every comment within 24 hours
- Ask a question at the end: "What's your approach to background job processing?"
- Share code links to GitHub if open source, or specific snippets if not
