# Implementation Prompt: F045-Part3 - Distribution & Webhooks

**Feature ID**: F045-Part3
**Type**: Implementation
**Prerequisites**: Parts 1 & 2 complete

---

## Task Overview

Implement automated podcast/episode distribution to Spotify with webhook handling for status updates.

**What you're building**:
- Distribution service (submit RSS, publish episodes)
- Webhook handler (receive Spotify status updates with HMAC verification)
- 4 API endpoints (sync, publish, status, webhook)
- Background tasks (auto-distribution, retries)
- Retry logic with exponential backoff

---

## TDD Requirements

**Coverage**: 85%+

**Example**:
```python
# 🔴 RED
def test_publish_episode_creates_distribution_job():
    service = SpotifyDistributionService(db_session)
    episode = create_test_episode(status="completed")

    job = await service.publish_episode(episode.id)

    assert job.status == "pending"
    assert job.episode_id == episode.id
    # FAILS - service doesn't exist

# 🟢 GREEN
class SpotifyDistributionService:
    async def publish_episode(self, episode_id: int):
        job = SpotifyDistributionJob(
            episode_id=episode_id,
            status="pending"
        )
        self.db.add(job)
        await self.db.commit()
        return job
```

---

## Implementation Steps

### Step 1: Distribution Service (TDD)

Create `backend/app/services/spotify_distribution_service.py`:

**Methods to implement**:
1. `sync_podcast(podcast_id)` - Submit RSS to Spotify API
2. `publish_episode(episode_id)` - Create distribution job
3. `process_distribution_job(job_id)` - Execute distribution (background task)
4. `retry_failed_job(job_id)` - Retry with backoff
5. `get_distribution_status(podcast_id)` - Query jobs

**Spotify API Calls**:
```python
# Use authenticated client from Part 1
async def _submit_rss_to_spotify(self, podcast_id: int, rss_url: str):
    """Submit RSS feed URL to Spotify API"""
    client = await self.oauth_service.get_authenticated_client(podcast_id)

    response = await client.post(
        f"{SPOTIFY_API_BASE_URL}/shows",
        json={"rss_url": rss_url},
        timeout=10.0
    )

    return response.json()
```

**Unit Tests** (35+ tests):
- Episode publishing logic
- Job status transitions
- Retry logic with exponential backoff
- Error handling

---

### Step 2: Webhook Service (TDD)

Create `backend/app/services/spotify_webhook_service.py`:

**Methods to implement**:
1. `verify_signature(payload, signature)` - HMAC verification
2. `store_event(event_data)` - Save to database
3. `process_event(event_id)` - Update distribution job
4. `is_duplicate_event(event_id)` - Idempotency check

**HMAC Verification** (CRITICAL):
```python
import hmac
import hashlib

def verify_signature(self, payload: bytes, signature: str) -> bool:
    """Verify Spotify webhook HMAC signature"""
    secret = settings.SPOTIFY_WEBHOOK_SECRET
    expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(f"sha256={expected}", signature)
```

**Unit Tests** (20+ tests):
- HMAC verification (valid/invalid)
- Event storage and deduplication
- Event processing (published, failed)

---

### Step 3: API Endpoints (TDD)

Create `backend/app/api/v1/webhooks/spotify.py`:

```python
@router.post("/webhooks/spotify")
async def spotify_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Handle Spotify webhook events"""
    payload = await request.body()
    signature = request.headers.get("X-Spotify-Signature")

    # Verify signature
    webhook_service = SpotifyWebhookService(db)
    if not webhook_service.verify_signature(payload, signature):
        raise HTTPException(status_code=401, detail="Invalid signature")

    # Store event
    event_data = json.loads(payload)
    event = await webhook_service.store_event(event_data)

    # Process async
    background_tasks.add_task(webhook_service.process_event, event.id)

    return {"success": True, "event_id": event.event_id}
```

Update `backend/app/api/v1/integrations/spotify.py`:

**Add endpoints**:
- `POST /{podcast_id}/sync` - Manual podcast sync
- `POST /{podcast_id}/episodes/{episode_id}/publish` - Manual publish
- `GET /{podcast_id}/distribution-status` - Query status

**Integration Tests** (20+ tests):
- End-to-end distribution flow
- Webhook processing
- API endpoint functionality

---

### Step 4: Background Tasks & Auto-Distribution

Create `backend/app/tasks/spotify_distribution.py`:

**Tasks**:
1. Distribution queue processor (runs every 1 minute)
2. Auto-distribution hook (episode completion → create job)

**Hook Episode Completion**:
```python
# In episode service
async def complete_episode(self, episode_id: int):
    episode.status = "completed"
    await self.db.commit()

    # Trigger Spotify distribution if connected
    if episode.podcast.spotify_connection:
        distribution_service = SpotifyDistributionService(self.db)
        await distribution_service.publish_episode(episode_id)
```

---

## Security Checklist

- [ ] Webhook HMAC signature verified (MANDATORY)
- [ ] Invalid signatures rejected with 401
- [ ] Webhook secret from environment (never hardcoded)
- [ ] Event deduplication (prevent replay attacks)
- [ ] Subscription tier enforced
- [ ] Podcast ownership verified (manual endpoints)

---

## Definition of Done

- [ ] Distribution service implemented
- [ ] Webhook handler with HMAC verification
- [ ] 4 API endpoints functional
- [ ] Background tasks working
- [ ] Auto-distribution on episode completion
- [ ] 85%+ test coverage
- [ ] All tests passing
- [ ] Security tests passing
- [ ] docs/api-design.md updated

---

**Start with Step 1: Distribution Service. Follow TDD. Good luck!**
