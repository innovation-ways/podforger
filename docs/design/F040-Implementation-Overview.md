# F040: Automated Content Moderation - Implementation Overview

**Feature ID**: F040
**Feature Name**: Automated Content Moderation
**Priority**: HIGH
**Total Effort**: 6-9 days (across 3 parts)
**Created**: 2025-11-09
**Status**: Planning Complete

---

## Executive Summary

F040 implements LLM-based automated content moderation to prevent policy violations, spam, and harmful content from being published on the PodForger platform. The implementation is split into 3 sequential parts for manageable scope and clear dependencies.

### Moderation Scope

**Content Types Moderated**:
- ✅ Episodes (scripts) before public publication
- ✅ Podcast descriptions/titles at creation time
- ✅ User-uploaded content (cover images, avatars)

**Moderation Rules** (6 policies):
1. **Violence** (critical) - Graphic violence, gore, death threats → Auto-reject
2. **Hate Speech** (critical) - Discrimination, slurs, hate → Auto-reject
3. **Adult Content** (high) - Sexual content, nudity → Auto-reject
4. **Harassment** (high) - Bullying, doxxing, stalking → Auto-reject
5. **Spam** (medium) - Repetitive/promotional content → Requires admin review
6. **Misinformation** (medium) - Misleading/false claims → Requires admin review

**Admin Workflow**:
- Auto-moderation flags content → Block publication immediately
- Admin reviews flagged content in moderation queue
- Admin can approve (with override reason) or reject permanently
- All decisions logged for audit trail

**LLM Providers** (configuration-based):
- **OpenAI Moderation API** (free, fast, specialized) - DEFAULT
- **Anthropic Claude** (Haiku for cost, Constitutional AI)
- **Ollama** (self-hosted, free, fallback)

---

## 3-Part Implementation Plan

### Part 1: Database Schema & Core Service (2-3 days)

**Scope**: Foundation - database tables, models, core moderation service

**Deliverables**:
- 3 new tables: `content_moderation_jobs`, `content_moderation_results`, `content_policies`
- Updated tables: `episodes`, `podcasts` (add moderation fields)
- SQLAlchemy models for all tables
- `ContentModerationService` with 3 LLM provider integrations
- Pydantic schemas for requests/responses
- Alembic migration (idempotent, reversible)
- Seed data (6 default policies)
- Unit tests (85%+ coverage)
- Updated docs/db_datamodel.md

**Why First**: Foundation required before API endpoints can work

**Documentation Created**:
- ✅ `docs/design/F040-Part1-Content-Moderation-Database.md`
- ✅ `docs/prompts/F040-Part1-implementation-prompt.md`
- TODO: Code review prompt, agent launch prompts

---

### Part 2: Backend API Endpoints & Workflow (2-3 days)

**Scope**: REST API endpoints for moderation workflow, admin operations, integration with episode generation

**Deliverables**:
- API endpoints (6 endpoints):
  - POST `/api/v1/moderation/submit` - Submit content for moderation
  - GET `/api/v1/moderation/jobs` - List pending jobs (admin)
  - GET `/api/v1/moderation/jobs/{id}` - Get job details
  - POST `/api/v1/moderation/jobs/{id}/approve` - Manual approval (admin override)
  - POST `/api/v1/moderation/jobs/{id}/reject` - Manual rejection (admin)
  - PATCH `/api/v1/podcasts/{id}/moderation-settings` - Configure auto-moderation
- Integration with episode generation workflow (trigger moderation after audio generation)
- Error handling and retry logic
- Audit logging for all moderation decisions
- Integration tests
- API documentation update (docs/api-design.md)

**Dependencies**: Part 1 complete (database + core service)

**Why Second**: API layer enables frontend integration

**Documentation TODO**:
- Design document
- Implementation prompt
- Code review prompt
- Agent launch prompts

---

### Part 3: Frontend UI & User Experience (2-3 days)

**Scope**: Admin moderation queue UI, user-facing episode status, notifications

**Deliverables**:
- Admin pages:
  - `/admin/moderation` - Moderation queue (pending jobs, filters, bulk actions)
  - `/admin/moderation/{id}` - Detailed review page (content preview, policy violations, approve/reject actions)
- User-facing components:
  - Episode status indicators (badges: pending moderation, approved, rejected)
  - Notification when episode rejected (email + in-app alert with explanation)
  - Podcast settings page (toggle auto-moderation on/off)
- React components with shadcn/ui
- TanStack Query for API integration
- E2E tests (Playwright)
- User documentation

**Dependencies**: Part 2 complete (API endpoints)

**Why Third**: Frontend provides user-facing interface

**Documentation TODO**:
- Design document
- Implementation prompt
- Code review prompt
- Agent launch prompts

---

## Integration Flow

```
Part 1 (Database + Core Service)
   ↓ Provides: Database schema, ContentModerationService
   ↓
Part 2 (Backend API Endpoints)
   ↓ Provides: REST API, workflow integration
   ↓
Part 3 (Frontend UI)
   ↓ Provides: Admin queue, user notifications
   ↓
Complete Feature
```

---

## Database Schema Overview

### New Tables

#### content_moderation_jobs
- Tracks moderation requests (episodes, podcasts, user uploads)
- Supports priority queue (high-priority jobs first)
- Job status: pending → processing → completed/failed
- Retry logic (max 3 retries)

#### content_moderation_results
- Stores LLM moderation decisions
- Violation details per category (JSON)
- Admin override capability (with reason + user_id)
- Cost tracking (input/output tokens, USD)

#### content_policies
- Configurable moderation rules (6 seeded policies)
- Severity levels: low, medium, high, critical
- Auto-reject flag (critical policies skip admin review)

### Modified Tables

#### episodes
- `moderation_status`: pending, approved, rejected, exempt
- `moderation_required`: bool (default true)
- `moderation_job_id`: FK to content_moderation_jobs
- `moderation_completed_at`: timestamp

#### podcasts
- `auto_moderation_enabled`: bool (default true)
- `moderation_exempt`: bool (default false, trusted creators only)
- `moderation_job_id`: FK to content_moderation_jobs (for podcast metadata moderation)

---

## API Endpoints Summary (Part 2)

### Moderation Endpoints

```
POST   /api/v1/moderation/submit
GET    /api/v1/moderation/jobs
GET    /api/v1/moderation/jobs/{id}
POST   /api/v1/moderation/jobs/{id}/approve
POST   /api/v1/moderation/jobs/{id}/reject
PATCH  /api/v1/podcasts/{id}/moderation-settings
```

### Integration Points

**Episode Generation Workflow**:
1. Episode audio generated
2. Auto-submit moderation job (if auto_moderation_enabled)
3. Episode status = pending moderation
4. LLM moderates content
5. If approved: Episode status = approved (can publish)
6. If rejected: Episode status = rejected (notify user)

**Admin Override Workflow**:
1. Admin views flagged content in queue
2. Admin reviews violation details
3. Admin approves with override reason (logged)
4. Episode status = approved (can publish)

---

## Frontend UI Summary (Part 3)

### Admin Moderation Queue

**Features**:
- Table view of pending moderation jobs
- Filters: content type, flagged categories, date range
- Bulk actions: approve all, reject all
- Priority sorting
- Real-time updates (polling every 30s)

**Columns**:
- Content Type (episode, podcast, avatar)
- Content Preview (truncated text)
- Flagged Categories (badges)
- Confidence Score (progress bar)
- Submitted At
- Actions (View Details, Quick Approve, Quick Reject)

### Moderation Review Page

**Layout**:
- **Left Panel**: Content preview (full text, metadata)
- **Right Panel**: Violation details (category, explanation, confidence)
- **Actions**: Approve (with override reason textarea), Reject (with reason)

### User-Facing Components

**Episode Card**:
```
┌─────────────────────────────────┐
│ Episode Title                   │
│ [Pending Moderation Badge]      │
│ "Your episode is under review"  │
└─────────────────────────────────┘
```

**Notification Email** (if rejected):
```
Subject: Episode "Title" Rejected - Policy Violation

Your episode could not be published due to policy violations:

- Violence: [explanation]
- Hate Speech: [explanation]

Please review our content policy and create a new episode.
```

---

## Technical Implementation Details

### ContentModerationService

**Provider Selection Strategy**:
```python
1. Query llm_configurations WHERE usage_context='content_moderation'
2. Order by priority DESC
3. Select first active config
4. Fallback: OpenAI Moderation API (free, specialized)
```

**Moderation Flow**:
```python
async def moderate_content(job_id: int) -> ModerationResult:
    # 1. Load job from database
    job = await db.get(ContentModerationJob, job_id)

    # 2. Select LLM provider
    provider, model = await self._select_provider()

    # 3. Call provider-specific moderation
    if provider == 'openai':
        result = await self._call_openai_moderation(job.content_text)
    elif provider == 'anthropic':
        result = await self._call_anthropic_moderation(job.content_text, policies)
    elif provider == 'ollama':
        result = await self._call_ollama_moderation(job.content_text, policies)

    # 4. Store result
    moderation_result = ContentModerationResult(
        job_id=job.job_id,
        is_approved=not result['flagged'],
        confidence_score=result.get('confidence'),
        flagged_categories=result.get('violations'),
        violation_details=result.get('explanation'),
        input_tokens=result.get('input_tokens'),
        output_tokens=result.get('output_tokens'),
        cost_usd=self.calculate_cost(provider, tokens)
    )
    await db.add(moderation_result)

    # 5. Update job status
    job.status = 'completed'
    job.completed_at = datetime.utcnow()

    await db.commit()

    return moderation_result
```

### OpenAI Implementation

```python
import openai

async def _call_openai_moderation(self, content_text: str) -> dict:
    response = await openai.Moderation.acreate(
        input=content_text,
        model="text-moderation-latest"
    )

    result = response.results[0]

    return {
        "flagged": result.flagged,
        "violations": [
            cat for cat, flagged in {
                "violence": result.categories.violence,
                "hate_speech": result.categories.hate,
                "adult_content": result.categories.sexual,
                "harassment": result.categories.harassment,
            }.items() if flagged
        ],
        "scores": result.category_scores,
        "confidence": max(result.category_scores.__dict__.values()) if result.flagged else 0.0,
    }
```

**Cost**: $0.00 (free!)

### Anthropic Implementation

```python
async def _call_anthropic_moderation(
    self,
    content_text: str,
    policies: list[ContentPolicy]
) -> dict:
    prompt = f"""You are a content moderator. Review this content for policy violations.

POLICIES:
{self._format_policies(policies)}

CONTENT:
{content_text}

Respond in JSON:
{{"flagged": true/false, "violations": ["category"], "explanation": "...", "confidence": 0.0-1.0}}
"""

    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
    response = await client.messages.create(
        model="claude-3-haiku-20240307",  # Fast + cheap
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}]
    )

    result = json.loads(response.content[0].text)

    return {
        "flagged": result["flagged"],
        "violations": result["violations"],
        "explanation": result["explanation"],
        "confidence": result["confidence"],
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }
```

**Cost**: ~$0.001 per moderation (Claude Haiku)

---

## Test Coverage Requirements

### Part 1 Tests (Database + Service)

**Unit Tests** (30+ tests):
- Job submission and validation
- OpenAI moderation (clean content, flagged content, API errors)
- Anthropic moderation (same scenarios)
- Ollama moderation (same scenarios)
- Provider selection logic
- Cost calculation
- Retry logic
- Policy management

**Integration Tests** (10+ tests):
- End-to-end moderation workflow
- Multiple providers
- Database persistence
- Admin override

**Target**: 85%+ coverage

### Part 2 Tests (API Endpoints)

**Integration Tests** (15+ tests):
- Submit moderation job endpoint
- List jobs endpoint (admin, pagination, filters)
- Get job details endpoint
- Approve job endpoint (admin authorization)
- Reject job endpoint (admin authorization)
- Update podcast moderation settings

**Target**: 85%+ coverage

### Part 3 Tests (Frontend UI)

**E2E Tests** (10+ tests):
- Admin views moderation queue
- Admin reviews flagged content
- Admin approves content
- Admin rejects content
- User sees pending moderation badge
- User receives rejection notification

**Target**: All critical workflows tested

---

## Security Considerations

### Content Privacy

- **Risk**: Moderation jobs may contain private user content
- **Mitigation**:
  - Content not logged (only job_id, status, categories)
  - LLM API calls over HTTPS only
  - Retention policy: Delete moderation data after 30 days

### LLM API Keys

- **Risk**: API keys must be protected
- **Mitigation**:
  - Keys in environment variables (never committed)
  - Rotate keys quarterly
  - Monitor API usage for anomalies

### Admin Override Audit

- **Risk**: Admins could approve policy-violating content
- **Mitigation**:
  - All overrides logged with reason
  - Admin user_id recorded
  - Periodic audit review

---

## Performance Requirements

| Metric | Target | Provider |
|--------|--------|----------|
| **Moderation latency** | < 2s P95 | OpenAI |
| **Moderation latency** | < 5s P95 | Anthropic |
| **Moderation latency** | < 10s P95 | Ollama |
| **Throughput** | 100+ jobs/min | All providers |
| **Database query time** | < 100ms | Per query |

---

## Cost Estimates

### Monthly Costs (1000 episodes/month)

**OpenAI Moderation API**:
- Cost: $0.00 (free!)
- **RECOMMENDED** for MVP

**Anthropic Claude Haiku**:
- Cost per moderation: ~$0.001
- Monthly cost: $1.00
- Backup provider

**Ollama** (Self-Hosted):
- Cost: $0.00 (electricity only)
- Fallback provider

**Total Estimated Cost**: $0-1/month for 1000 episodes

---

## Deployment Checklist

### Prerequisites

- [ ] PostgreSQL database (already deployed)
- [ ] OpenAI API key (environment variable)
- [ ] Anthropic API key (environment variable)
- [ ] Ollama running (self-hosted)

### Part 1 Deployment

- [ ] Run Alembic migration
- [ ] Load seed data (6 policies)
- [ ] Verify tables created
- [ ] Test ContentModerationService

### Part 2 Deployment

- [ ] Deploy API endpoints
- [ ] Test moderation submission
- [ ] Test admin endpoints
- [ ] Verify episode workflow integration

### Part 3 Deployment

- [ ] Deploy frontend components
- [ ] Test admin queue
- [ ] Test user notifications
- [ ] End-to-end testing

---

## Success Metrics

### 30-Day Post-Launch Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| **Harmful content blocked** | > 95% | Manual review sample |
| **False positive rate** | < 5% | User appeals |
| **Admin review time** | < 2 min/job | Average time |
| **Moderation latency** | < 5s P95 | Prometheus |
| **LLM API uptime** | > 99.5% | Monitoring |

---

## Rollback Plan

### Part 1 Rollback

```bash
# Rollback database migration
cd backend
alembic downgrade -1
```

### Part 2 Rollback

```bash
# Disable moderation via environment variable
MODERATION_ENABLED=false

# Or revert code deployment
git revert <commit-hash>
```

### Part 3 Rollback

```bash
# Revert frontend deployment
git revert <commit-hash>
npm run build
npm run deploy
```

---

## Next Steps

1. **Approve Part 1 Documentation** ✅
2. **Create Part 2 Documentation** (Backend API) - TODO
3. **Create Part 3 Documentation** (Frontend UI) - TODO
4. **Launch Developer Agent for Part 1** - After all docs approved
5. **Code Review Part 1** - After implementation
6. **Repeat for Parts 2 & 3** - Sequential implementation

---

## References

- **Design Documents**: `docs/design/F040-Part1-Content-Moderation-Database.md`
- **Implementation Prompts**: `docs/prompts/F040-Part1-implementation-prompt.md`
- **CLAUDE.md**: Project coding guidelines
- **AI_DEVELOPMENT_GUIDELINE.md**: TDD workflow
- **docs/db_datamodel.md**: Database schema reference

---

**Document Status**: Part 1 documentation complete, Parts 2 & 3 TODO

**Last Updated**: 2025-11-09
