# Design Document: F045-Part3 - Spotify Integration: Distribution & Webhooks

**Feature ID**: F045-Part3
**Feature Name**: Spotify Integration - Podcast & Episode Distribution
**Priority**: HIGH
**Effort Estimate**: Large (4-5 days)
**Dependencies**: F045-Part1 (OAuth), F045-Part2 (RSS)
**Phase**: 3 - Distribution & Advanced Features
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

###1.1 Purpose

Automate podcast metadata submission and episode distribution to Spotify for Podcasters using the Spotify API, with webhook handling for status updates.

### 1.2 Problem Statement

**Current State**:
- Part 1 complete: OAuth authentication working
- Part 2 complete: RSS feeds generated and hosted
- No automated distribution to Spotify
- Users must manually submit RSS URL to Spotify dashboard

**Consequences Without Automation**:
1. **Manual Work**: Users must log into Spotify dashboard to submit RSS
2. **Delayed Publishing**: Episodes not automatically distributed when ready
3. **Status Blind**: No feedback on Spotify ingestion status
4. **Error Handling**: Manual intervention required if Spotify rejects episodes

### 1.3 Goals

**Primary Goals**:
- Submit podcast RSS feed URL to Spotify API (automated)
- Publish episodes to Spotify automatically when completed
- Handle Spotify webhooks for episode status updates (published, failed)
- Track distribution status in database (`spotify_distribution_jobs`)
- Retry failed distributions with exponential backoff
- Support manual sync/republish for users

**Secondary Goals**:
- Email notifications for distribution failures
- Admin dashboard view of distribution status
- Distribution analytics (success rate, latency)

### 1.4 Non-Goals

- **Frontend UI** (Part 4)
- **Other platforms** (Apple Podcasts, Google Podcasts - different features)
- **Content moderation** (Spotify's responsibility)

### 1.5 Success Criteria

✅ Podcast RSS URL automatically submitted to Spotify after OAuth connection
✅ Episodes automatically published to Spotify when `status = completed`
✅ Webhooks received and processed securely (HMAC verification)
✅ Distribution status tracked in database
✅ Failed distributions retry up to 3 times with backoff
✅ Manual sync endpoint works
✅ Webhook events stored for auditing
✅ 85%+ test coverage

---

## 2. Database Changes

### 2.1 Existing Tables Used

**Tables created in Part 1**:
- `spotify_connections` - OAuth credentials
- `spotify_distribution_jobs` - Episode distribution tracking
- `spotify_webhook_events` - Webhook payload storage

**No new tables required.** Part 1 database schema already includes distribution tables.

### 2.2 Modified Tables

**Table: `episodes`** (optional enhancement):

```sql
-- Add column for Spotify episode ID (after publishing)
ALTER TABLE episodes
ADD COLUMN spotify_episode_id VARCHAR(255);
```

**Migration**: Optional (can use `spotify_distribution_jobs.spotify_episode_id` instead)

---

## 3. API Changes

### 3.1 New Endpoints

#### 3.1.1 Sync Podcast with Spotify (Manual)

**Endpoint**: `POST /api/v1/integrations/spotify/{podcast_id}/sync`

**Authentication**: Required (JWT, podcast owner)

**Behavior**:
1. Verify podcast has active Spotify connection
2. Get RSS feed URL
3. Submit RSS feed to Spotify API
4. Return sync status

**Response** (202 Accepted):
```json
{
  "success": true,
  "message": "Podcast sync initiated with Spotify",
  "rss_feed_url": "https://podforger.example.com/api/v1/rss/spotify/123.xml",
  "status": "syncing"
}
```

---

#### 3.1.2 Publish Episode to Spotify (Manual)

**Endpoint**: `POST /api/v1/integrations/spotify/{podcast_id}/episodes/{episode_id}/publish`

**Authentication**: Required (JWT, podcast owner)

**Behavior**:
1. Verify episode is completed
2. Create distribution job
3. Trigger background task to publish
4. Return job ID

**Response** (202 Accepted):
```json
{
  "success": true,
  "message": "Episode publishing initiated",
  "job_id": 456,
  "status": "pending"
}
```

---

#### 3.1.3 Get Distribution Status

**Endpoint**: `GET /api/v1/integrations/spotify/{podcast_id}/distribution-status`

**Authentication**: Required (JWT, podcast owner)

**Query Parameters**:
- `status` (optional): Filter by status (pending, processing, published, failed)
- `limit` (optional): Limit results (default: 50)

**Response** (200 OK):
```json
{
  "total": 42,
  "jobs": [
    {
      "job_id": 456,
      "episode_id": 789,
      "episode_title": "Episode 42: AI Breakthroughs",
      "status": "published",
      "attempt_count": 1,
      "scheduled_at": "2025-11-09T09:00:00Z",
      "completed_at": "2025-11-09T09:05:00Z",
      "spotify_episode_id": "1hPX5WJY6E0RZ0JNqtq2xq"
    },
    {
      "job_id": 457,
      "episode_id": 790,
      "episode_title": "Episode 43: Quantum Computing",
      "status": "failed",
      "attempt_count": 3,
      "error_message": "Audio file inaccessible",
      "error_code": "ENCLOSURE_UNREACHABLE",
      "failed_at": "2025-11-09T10:15:00Z"
    }
  ]
}
```

---

#### 3.1.4 Webhook Handler (Spotify → PodForger)

**Endpoint**: `POST /api/v1/webhooks/spotify`

**Authentication**: NOT required (public webhook endpoint, secured via HMAC signature)

**Headers**:
```http
X-Spotify-Signature: sha256=abc123def456...
Content-Type: application/json
```

**Request Body**:
```json
{
  "event_id": "evt_12345abcdef",
  "event_type": "episode.published",
  "timestamp": "2025-11-09T09:05:00Z",
  "data": {
    "episode_id": "1hPX5WJY6E0RZ0JNqtq2xq",
    "show_id": "1234567890",
    "rss_episode_guid": "podforger-episode-789",
    "status": "published"
  }
}
```

**Behavior**:
1. Verify HMAC signature (using Spotify webhook secret)
2. Check event not already processed (idempotency via `event_id`)
3. Store webhook payload in `spotify_webhook_events`
4. Process event (update distribution job status)
5. Return 200 OK immediately (async processing)

**Response** (200 OK):
```json
{
  "success": true,
  "event_id": "evt_12345abcdef"
}
```

**Response** (401 Unauthorized - Invalid Signature):
```json
{
  "error": "Invalid webhook signature"
}
```

---

## 4. Test Requirements

### 4.1 Test Coverage Target

**Target**: 85%+ test coverage

### 4.2 Unit Tests (35+ tests)

**File**: `backend/tests/unit/services/test_spotify_distribution_service.py`

**Test Cases**:
1. **Episode Publishing**:
   - `test_publish_episode_creates_distribution_job`
   - `test_publish_episode_requires_spotify_connection`
   - `test_publish_episode_requires_completed_status`
   - `test_publish_episode_idempotent` (no duplicate jobs)

2. **Podcast Sync**:
   - `test_sync_podcast_submits_rss_to_spotify_api`
   - `test_sync_podcast_uses_authenticated_client`
   - `test_sync_podcast_handles_api_errors`

3. **Retry Logic**:
   - `test_failed_job_retries_up_to_3_times`
   - `test_exponential_backoff_between_retries`
   - `test_job_marked_failed_after_max_attempts`

4. **Status Updates**:
   - `test_update_job_status_from_webhook_event`
   - `test_update_job_sets_spotify_episode_id`
   - `test_update_job_handles_error_events`

---

**File**: `backend/tests/unit/services/test_spotify_webhook_service.py`

**Test Cases** (20+ tests):
1. **HMAC Verification**:
   - `test_verify_webhook_signature_valid`
   - `test_verify_webhook_signature_invalid_rejects`
   - `test_webhook_secret_from_environment`

2. **Idempotency**:
   - `test_duplicate_event_id_skipped`
   - `test_event_stored_in_database`

3. **Event Processing**:
   - `test_process_episode_published_event`
   - `test_process_episode_failed_event`
   - `test_process_unknown_event_type_logged`

---

### 4.3 Integration Tests (20+ tests)

**File**: `backend/tests/integration/test_spotify_distribution_flow.py`

**Test Cases**:
1. **End-to-End Distribution**:
   - `test_episode_completion_triggers_distribution`
   - `test_distribution_job_created_and_processed`
   - `test_webhook_updates_distribution_status`

2. **API Endpoints**:
   - `test_manual_sync_endpoint`
   - `test_manual_publish_endpoint`
   - `test_get_distribution_status_endpoint`

3. **Error Scenarios**:
   - `test_spotify_api_timeout_retries`
   - `test_invalid_rss_feed_fails_distribution`
   - `test_disconnected_spotify_blocks_distribution`

---

## 5. Security Considerations

### 5.1 Webhook Security

**HMAC Signature Verification**:
```python
import hmac
import hashlib

def verify_webhook_signature(payload: bytes, signature: str, secret: str) -> bool:
    """Verify Spotify webhook HMAC signature"""
    expected_signature = hmac.new(
        secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(f"sha256={expected_signature}", signature)
```

**Security Measures**:
- Webhook endpoint public (required for Spotify)
- HMAC signature verification MANDATORY (prevent spoofing)
- Webhook secret stored in environment variable
- Invalid signatures rejected with 401
- Replay attacks prevented (event_id uniqueness)

### 5.2 Distribution Authorization

**Subscription Enforcement**:
- Only paid users can distribute (enforced in Part 1 OAuth)
- Distribution jobs check active Spotify connection
- Disconnected connections block new distributions

**Podcast Ownership**:
- Manual sync/publish requires JWT authentication
- User must own podcast to trigger distribution

---

## 6. Performance Considerations

### 6.1 Performance Requirements

| Metric | Target | Measurement |
|--------|--------|-------------|
| **Distribution job creation** | < 100ms | Database insert |
| **Webhook processing** | < 200ms | Signature verification + DB insert |
| **Background publish task** | < 5 seconds | Spotify API call + retries |
| **Webhook endpoint response** | < 100ms | Must return 200 OK quickly |

### 6.2 Optimization Strategies

**1. Async Webhook Processing**:
```python
# Immediately return 200, process async
@router.post("/webhooks/spotify")
async def spotify_webhook(request: Request, background_tasks: BackgroundTasks):
    payload = await request.body()
    signature = request.headers.get("X-Spotify-Signature")

    # Verify signature (fast)
    if not verify_signature(payload, signature):
        raise HTTPException(401)

    # Store event (fast)
    event_id = json.loads(payload)["event_id"]
    await store_webhook_event(event_id, payload)

    # Process async (slow)
    background_tasks.add_task(process_webhook_event, event_id)

    return {"success": True, "event_id": event_id}
```

**2. Batch Distribution**:
- Background task processes distribution queue every 1 minute
- Batches multiple episodes per podcast (single API call)

**3. Retry with Exponential Backoff**:
- Retry 1: Immediate
- Retry 2: +2 minutes
- Retry 3: +10 minutes
- Then marked as failed

---

## 7. Implementation Plan

### 7.1 Phase 1: Distribution Service (Day 1-2, 10-12 hours)

**Tasks**:
1. Create `SpotifyDistributionService`
2. Implement podcast RSS sync (submit to Spotify API)
3. Implement episode publishing
4. Implement retry logic with exponential backoff
5. Write unit tests (85%+ coverage)

**Deliverables**:
- `backend/app/services/spotify_distribution_service.py`
- `backend/tests/unit/services/test_spotify_distribution_service.py`

---

### 7.2 Phase 2: Webhook Handler (Day 3, 6-8 hours)

**Tasks**:
1. Create `SpotifyWebhookService`
2. Implement HMAC signature verification
3. Implement event storage and deduplication
4. Implement event processing (update distribution jobs)
5. Write unit tests

**Deliverables**:
- `backend/app/services/spotify_webhook_service.py`
- `backend/tests/unit/services/test_spotify_webhook_service.py`

---

### 7.3 Phase 3: API Endpoints & Background Tasks (Day 4, 8-10 hours)

**Tasks**:
1. Create manual sync endpoint
2. Create manual publish endpoint
3. Create distribution status endpoint
4. Create webhook endpoint
5. Implement background distribution task
6. Write integration tests

**Deliverables**:
- `backend/app/api/v1/integrations/spotify.py` (updated)
- `backend/app/api/v1/webhooks/spotify.py` (new)
- `backend/app/tasks/spotify_distribution.py`
- `backend/tests/integration/test_spotify_distribution_flow.py`

---

### 7.4 Phase 4: Auto-Distribution Hook & Testing (Day 5, 4-5 hours)

**Tasks**:
1. Hook episode completion event → trigger distribution
2. Performance testing
3. Security testing (webhook signature)
4. Update documentation
5. Implementation report

**Deliverables**:
- Auto-distribution working
- All tests passing
- Documentation updated

---

## 8. Dependencies

### 8.1 Configuration Requirements

**Environment Variables**:
```bash
# Spotify Webhook Configuration
SPOTIFY_WEBHOOK_SECRET=<secret_from_spotify_dashboard>

# Distribution Settings
SPOTIFY_AUTO_PUBLISH=true
SPOTIFY_DISTRIBUTION_RETRY_ATTEMPTS=3
SPOTIFY_DISTRIBUTION_RETRY_BACKOFF_MINUTES=2,10
```

### 8.2 Code Dependencies

**Depends On**:
- Part 1: OAuth & Database (authenticated API client)
- Part 2: RSS Feed (RSS feed URL for submission)
- Episode generation workflow (trigger distribution)

**Blocks**:
- Part 4: Frontend UI (needs distribution API endpoints)

---

## 9. Rollback Plan

### 9.1 Rollback Procedure

**Quick Rollback** (Disable Auto-Distribution):
```bash
SPOTIFY_AUTO_PUBLISH=false
```

**Full Rollback**:
- Remove webhook endpoint
- Remove auto-distribution hook
- Keep database tables (preserve distribution history)

---

## 10. Acceptance Criteria

### 10.1 Functional Acceptance

- [ ] Podcast RSS URL submitted to Spotify after OAuth connection
- [ ] Episodes automatically distributed when completed
- [ ] Webhooks received and verified (HMAC)
- [ ] Distribution status tracked in database
- [ ] Failed jobs retry up to 3 times
- [ ] Manual sync/publish endpoints work
- [ ] Webhook events stored for auditing

### 10.2 Technical Acceptance

- [ ] Test coverage ≥ 85%
- [ ] All tests passing
- [ ] No linting errors
- [ ] Webhook response < 200ms
- [ ] docs/api-design.md updated

### 10.3 Security Acceptance

- [ ] Webhook signatures verified
- [ ] Invalid signatures rejected
- [ ] Replay attacks prevented (event_id uniqueness)
- [ ] Subscription tier enforced

---

## 11. Definition of Done

✅ **Implementation Complete**:
- Distribution service working
- Webhook handler working
- 4 API endpoints functional
- Background tasks running
- Auto-distribution on episode completion

✅ **Tests Passing**:
- Unit tests (85%+ coverage)
- Integration tests passing
- Security tests passing

✅ **Documentation Updated**:
- docs/api-design.md updated
- .env.example updated
- Implementation report written

✅ **Production Ready**:
- Spotify webhook registered
- Auto-distribution working
- Retry logic tested

---

## 12. References

- **Spotify for Podcasters API**: https://developer.spotify.com/documentation/web-api/reference/
- **Webhook Security**: https://webhooks.fyi/best-practices/security
- **HMAC Signatures**: https://en.wikipedia.org/wiki/HMAC
- **F045-Part1**: OAuth & Database (dependency)
- **F045-Part2**: RSS Feed Generation (dependency)
- **F045-Part4**: Frontend UI (blocked by this)

---

**Document End**
