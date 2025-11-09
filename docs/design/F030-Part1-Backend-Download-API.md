# Design Document: F030-Part1 - Backend Download API

**Feature ID**: F030-Part1
**Feature Name**: Backend Download API - Episode Offline Download
**Priority**: HIGH
**Effort Estimate**: Small (1-2 days)
**Dependencies**: None (audio files already exist from TTS generation)
**Phase**: 2 Completion
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Implement secure backend API endpoints to serve episode audio files for offline downloading, enabling users to save podcasts for listening during commutes, flights, or areas with poor connectivity.

### 1.2 Problem Statement

**Current State**:
- Backend stores episode audio files in `/output` directory or S3
- Episode records have `audio_file_path` field (populated after generation)
- No API endpoint to serve/download audio files
- Audio files not accessible to authenticated users
- No authorization checks for audio file access
- No download tracking or analytics

**Consequences Without Download API**:
1. **Poor User Experience**: Users must stream only, no offline listening
2. **Wasted Storage**: Audio files exist but not accessible to users
3. **Missed Use Cases**: Commuters, travelers, rural users can't use app effectively
4. **Competitive Gap**: All major podcast platforms offer downloads
5. **Resource Waste**: Repeated streaming of same episode uses more bandwidth

### 1.3 Goals

**Primary Goals**:
- Serve episode audio files securely via API endpoint
- Implement authorization (authenticated users + public podcast access)
- Support both streaming and direct download
- Proper HTTP headers (Content-Disposition, Content-Type, Cache-Control)
- Rate limiting to prevent abuse
- Track download counts for analytics

**Secondary Goals**:
- Resume support (Range requests, HTTP 206)
- CDN integration (CloudFront, CloudFlare)
- Hotlink prevention (referer checking)
- Download speed throttling for free tier
- Signed URLs for temporary access (future)

### 1.4 Non-Goals

- **Video support** (audio only for MVP)
- **Batch downloads** (one episode at a time)
- **Custom audio formats** (MP3 only, transcoding not in scope)
- **Playlist downloads** (single episode downloads only)
- **Torrent/P2P distribution** (not applicable)

### 1.5 Success Criteria

✅ API endpoint serves audio files with proper headers
✅ Authorization checks enforce access control (owner, public podcasts)
✅ Rate limiting prevents abuse (50 downloads/day per user)
✅ Download counts tracked in database
✅ Supports HTTP Range requests for resume
✅ Works with CDN (X-Accel-Redirect for nginx, X-Sendfile)
✅ 404 for missing files, 403 for unauthorized access
✅ Logs all download attempts for security monitoring
✅ 85%+ test coverage
✅ Performance: < 500ms initial response time (headers + first bytes)

---

## 2. Database Changes

### 2.1 New Tables

**No new tables required.**

### 2.2 Modified Tables

#### Table: `episodes`

**Optional Enhancement** (minimal DB change):

Add `download_count` column to track download analytics.

```sql
-- Alembic migration: add_download_count_to_episodes.py
ALTER TABLE episodes
ADD COLUMN download_count INTEGER NOT NULL DEFAULT 0;
```

**Justification**: Provides download analytics without additional table. Incrementing this counter is low-cost.

**Alternative**: Track downloads in separate `episode_downloads` table for detailed analytics (user_id, timestamp, IP, user_agent). **Recommended for future**, but not required for MVP.

### 2.3 Seed Data

**No seed data required.**

### 2.4 Migration Required

**Optional**: Alembic migration to add `download_count` column.

**File**: `backend/alembic/versions/2025_11_09_add_download_count_to_episodes.py`

**Content**:
```python
"""add download_count to episodes

Revision ID: f030_download_count
Revises: ddf007_phase3_provider_config
Create Date: 2025-11-09 14:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = 'f030_download_count'
down_revision = 'ddf007_phase3_provider_config'
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.add_column('episodes', sa.Column('download_count', sa.Integer(), nullable=False, server_default='0'))

def downgrade() -> None:
    op.drop_column('episodes', 'download_count')
```

---

## 3. API Changes

### 3.1 New Endpoints

#### GET /api/v1/episodes/{episode_id}/download

**Purpose**: Serve episode audio file for download with proper headers.

**Authentication**: Optional (public podcasts accessible, private podcasts require authentication)

**Authorization**:
- Public podcasts: Anyone can download
- Private podcasts: Only podcast owner can download
- Verified via `podcasts.is_public` field and `user_id` match

**Request**:
```http
GET /api/v1/episodes/{episode_id}/download HTTP/1.1
Authorization: Bearer <access_token>  # Optional for public podcasts
Range: bytes=0-1048575  # Optional for resume support
```

**Path Parameters**:
- `episode_id` (integer, required): Episode ID

**Query Parameters** (optional):
- `inline` (boolean, default: false): If true, serve with `Content-Disposition: inline` for browser playback. If false, `Content-Disposition: attachment` for download.

**Response Headers**:
```http
HTTP/1.1 200 OK
Content-Type: audio/mpeg
Content-Length: 12500000
Content-Disposition: attachment; filename="tech-news-2025-11-09.mp3"
Accept-Ranges: bytes
Cache-Control: public, max-age=31536000
ETag: "abc123"
Last-Modified: Fri, 09 Nov 2025 10:00:00 GMT
X-Download-Count: 42
```

**Response** (200 OK):
- Binary audio data (MP3 file stream)

**Error Responses**:

**401 Unauthorized** (private podcast, no auth):
```json
{
  "detail": "Authentication required to download this episode",
  "type": "authentication_required"
}
```

**403 Forbidden** (private podcast, not owner):
```json
{
  "detail": "You do not have permission to download this episode",
  "type": "permission_denied"
}
```

**404 Not Found** (episode doesn't exist):
```json
{
  "detail": "Episode not found",
  "type": "resource_not_found"
}
```

**404 Not Found** (audio file doesn't exist):
```json
{
  "detail": "Audio file not found for this episode. Episode may not have completed generation.",
  "type": "audio_file_not_found"
}
```

**429 Too Many Requests** (rate limit exceeded):
```json
{
  "detail": "Download rate limit exceeded. You can download 50 episodes per day.",
  "retry_after": 3600,
  "type": "rate_limit_exceeded"
}
```

**500 Internal Server Error** (file read error):
```json
{
  "detail": "Failed to serve audio file",
  "type": "internal_error"
}
```

#### GET /api/v1/episodes/{episode_id}/audio (Alternative)

**Alternative endpoint name** if "download" is ambiguous. Same functionality.

---

### 3.2 HTTP Range Request Support

**Purpose**: Enable resume capability for large downloads.

**Request**:
```http
GET /api/v1/episodes/{episode_id}/download HTTP/1.1
Range: bytes=5242880-10485759
```

**Response** (206 Partial Content):
```http
HTTP/1.1 206 Partial Content
Content-Type: audio/mpeg
Content-Length: 5242880
Content-Range: bytes 5242880-10485759/12500000
Accept-Ranges: bytes
```

**Body**: Partial audio data (bytes 5MB-10MB)

---

### 3.3 CDN Integration (nginx X-Accel-Redirect)

**Purpose**: Offload file serving to nginx for better performance.

**Implementation**:

Instead of streaming file through FastAPI, return `X-Accel-Redirect` header to nginx:

```python
# FastAPI endpoint
response = Response()
response.headers["X-Accel-Redirect"] = f"/internal/audio/{episode_id}.mp3"
response.headers["Content-Type"] = "audio/mpeg"
response.headers["Content-Disposition"] = f'attachment; filename="{filename}"'
return response
```

**nginx configuration**:
```nginx
location /internal/audio/ {
    internal;
    alias /var/podforger/output/;
}
```

**Benefits**:
- FastAPI handles auth/authorization only
- nginx streams file (faster, non-blocking)
- FastAPI resources freed immediately

---

### 3.4 Rate Limiting Strategy

**Per-User Limits**:
- Free tier: 50 downloads/day
- Pro tier: 200 downloads/day
- Admin: Unlimited

**Implementation**:
- Use Redis-backed rate limiter (from F022)
- Key: `download:user:{user_id}:{date}`
- TTL: 24 hours

**Rate Limit Headers**:
```http
X-RateLimit-Limit: 50
X-RateLimit-Remaining: 35
X-RateLimit-Reset: 1699564800
```

---

## 4. Security Considerations

### 4.1 Authorization Checks

**Required Checks**:
1. ✅ Episode exists in database
2. ✅ Episode has `status = 'completed'`
3. ✅ Episode has `audio_file_path` (not null)
4. ✅ Audio file exists on disk/S3
5. ✅ If podcast is private (`is_public = false`):
   - User is authenticated
   - User is podcast owner (`podcast.user_id = authenticated_user.user_id`)
6. ✅ If podcast is public (`is_public = true`):
   - No authentication required

### 4.2 Hotlink Prevention

**Purpose**: Prevent other websites from directly linking to audio files.

**Implementation**:
- Check `Referer` header
- Allow only requests from `podforger.com` domain or no referer (direct downloads)
- Return 403 Forbidden for external referers

**Optional**: Use signed URLs with expiration (future enhancement).

### 4.3 Path Traversal Prevention

**Risk**: Attacker provides `episode_id` to access arbitrary files.

**Mitigation**:
- Never construct file paths directly from `episode_id`
- Always query database for `audio_file_path`
- Validate `audio_file_path` is within allowed directory (`/output` or S3 bucket)
- Use `os.path.normpath()` and check prefix

**Example**:
```python
# ❌ VULNERABLE
file_path = f"/output/{episode_id}.mp3"

# ✅ SECURE
episode = db.query(Episode).filter(Episode.episode_id == episode_id).first()
if not episode or not episode.audio_file_path:
    raise HTTPException(404)

file_path = episode.audio_file_path
# Validate path is within allowed directory
if not file_path.startswith("/output/") and not file_path.startswith("s3://"):
    raise HTTPException(500, "Invalid file path")
```

### 4.4 Audit Logging

**Log Events**:
- Successful download (user_id, episode_id, IP, timestamp)
- Unauthorized download attempt (episode_id, IP, timestamp)
- Rate limit exceeded (user_id, IP, timestamp)

**Log Destination**:
- Structured logs (structlog) with `event_type="episode_download"`
- Optionally write to `audit_logs` table

---

## 5. File Storage Architecture

### 5.1 Local Filesystem

**Development/Testing**:
- Audio files stored in `/output/episodes/{episode_id}/final.mp3`
- FastAPI uses `FileResponse` or nginx `X-Accel-Redirect`

### 5.2 S3/MinIO (Production)

**Production**:
- Audio files stored in S3: `s3://podforger-audio/episodes/{episode_id}/final.mp3`
- Options:
  1. **Pre-signed URLs**: Generate temporary signed URL (valid 1 hour), redirect user
  2. **Proxy through backend**: Stream from S3 through FastAPI (slower, more control)
  3. **CloudFront**: CDN distribution with signed cookies

**Recommended**: Pre-signed URLs for authenticated downloads, CloudFront for public podcasts.

---

## 6. Test Requirements

### 6.1 Test Coverage Target

**Target**: 85%+ test coverage for download endpoint and authorization logic.

### 6.2 Unit Tests

**File**: `backend/tests/unit/api/test_episode_download.py`

**Test Cases** (20+ tests):

1. **Authorization Tests**:
   - `test_download_public_podcast_episode_without_auth_succeeds`
   - `test_download_private_podcast_episode_without_auth_returns_401`
   - `test_download_private_podcast_episode_as_owner_succeeds`
   - `test_download_private_podcast_episode_as_non_owner_returns_403`
   - `test_download_archived_podcast_episode_returns_404`

2. **File Existence Tests**:
   - `test_download_episode_without_audio_file_path_returns_404`
   - `test_download_episode_with_missing_file_returns_404`
   - `test_download_pending_episode_returns_400` (not completed)
   - `test_download_failed_episode_returns_404`

3. **Response Headers Tests**:
   - `test_download_response_has_content_type_audio_mpeg`
   - `test_download_response_has_content_disposition_attachment`
   - `test_download_inline_parameter_sets_disposition_inline`
   - `test_download_response_has_content_length`
   - `test_download_response_has_cache_control_headers`
   - `test_download_response_has_etag_header`

4. **Download Count Tests**:
   - `test_download_increments_download_count`
   - `test_download_count_not_incremented_on_failure`
   - `test_download_count_returned_in_response_header`

5. **Rate Limiting Tests**:
   - `test_download_rate_limit_enforced_for_free_tier` (50/day)
   - `test_download_rate_limit_headers_present`
   - `test_download_exceeding_rate_limit_returns_429`

6. **Range Request Tests**:
   - `test_download_supports_range_requests`
   - `test_download_returns_206_for_partial_content`
   - `test_download_returns_full_content_without_range`

7. **Security Tests**:
   - `test_download_validates_file_path_prefix` (path traversal prevention)
   - `test_download_logs_audit_event`
   - `test_download_checks_hotlink_referer` (if implemented)

### 6.3 Integration Tests

**File**: `backend/tests/integration/test_episode_download_flow.py`

**Test Cases** (10+ tests):

1. **End-to-End Download Flow**:
   - `test_complete_episode_download_flow_authenticated_user`
   - `test_complete_episode_download_flow_public_podcast`
   - `test_download_after_episode_generation_completes`

2. **File Serving Tests**:
   - `test_download_serves_actual_mp3_file`
   - `test_download_file_content_matches_original`
   - `test_download_file_size_matches_content_length`

3. **CDN Integration Tests** (if implemented):
   - `test_download_returns_x_accel_redirect_header`
   - `test_download_with_s3_generates_presigned_url`

4. **Performance Tests**:
   - `test_download_initial_response_time_under_500ms`
   - `test_concurrent_downloads_do_not_block`

### 6.4 Security Tests

**File**: `backend/tests/security/test_download_security.py`

**Test Cases** (8+ tests):

1. **Path Traversal Tests**:
   - `test_download_rejects_path_traversal_attempt`
   - `test_download_only_serves_files_in_output_directory`

2. **SQL Injection Tests**:
   - `test_download_endpoint_safe_from_sql_injection`

3. **Authorization Bypass Tests**:
   - `test_cannot_bypass_auth_with_malformed_token`
   - `test_cannot_access_other_users_private_episodes`

4. **Rate Limit Bypass Tests**:
   - `test_rate_limit_not_bypassable_with_multiple_ips`
   - `test_rate_limit_enforced_per_user_not_per_ip`

5. **Hotlink Tests**:
   - `test_hotlink_from_external_domain_rejected` (if implemented)

---

## 7. Implementation Details

### 7.1 FastAPI Endpoint Implementation

**File**: `backend/app/api/v1/episodes.py`

**Function Signature**:
```python
@router.get(
    "/episodes/{episode_id}/download",
    summary="Download episode audio file",
    description="Serve episode audio file for offline downloading",
    response_class=FileResponse,
    responses={
        200: {"description": "Audio file download started"},
        401: {"description": "Authentication required"},
        403: {"description": "Permission denied"},
        404: {"description": "Episode or audio file not found"},
        429: {"description": "Rate limit exceeded"},
    }
)
async def download_episode(
    episode_id: int,
    inline: bool = False,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
    rate_limiter: RateLimiter = Depends(download_rate_limiter),
):
    """
    Download episode audio file.

    Authorization:
    - Public podcasts: Anyone can download
    - Private podcasts: Only podcast owner can download

    Rate Limiting:
    - Free tier: 50 downloads/day
    - Pro tier: 200 downloads/day

    Args:
        episode_id: Episode ID
        inline: If true, serve inline (browser playback). If false, download.
        db: Database session
        current_user: Authenticated user (optional)
        rate_limiter: Rate limiter dependency

    Returns:
        FileResponse: Audio file with appropriate headers

    Raises:
        HTTPException 401: Authentication required for private podcast
        HTTPException 403: Permission denied
        HTTPException 404: Episode or audio file not found
        HTTPException 429: Rate limit exceeded
    """
    # Implementation here
```

### 7.2 Authorization Service

**File**: `backend/app/services/episode_authorization_service.py`

**Class**:
```python
class EpisodeAuthorizationService:
    """Service for episode download authorization."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def can_download_episode(
        self,
        episode_id: int,
        user: Optional[User],
    ) -> bool:
        """
        Check if user can download episode.

        Rules:
        - Public podcast: Anyone can download
        - Private podcast: Only owner can download

        Args:
            episode_id: Episode ID
            user: Authenticated user (None if unauthenticated)

        Returns:
            True if user can download, False otherwise
        """
        # Implementation here
```

### 7.3 File Service

**File**: `backend/app/services/audio_file_service.py`

**Class**:
```python
class AudioFileService:
    """Service for serving audio files."""

    def __init__(self, storage_backend: str = "local"):
        self.storage_backend = storage_backend

    async def get_audio_file_path(
        self,
        episode_id: int,
        db: AsyncSession,
    ) -> Optional[str]:
        """
        Get audio file path for episode.

        Args:
            episode_id: Episode ID
            db: Database session

        Returns:
            File path if exists, None otherwise
        """
        # Implementation here

    async def serve_audio_file(
        self,
        file_path: str,
        filename: str,
        inline: bool = False,
    ) -> FileResponse:
        """
        Serve audio file with appropriate headers.

        Args:
            file_path: Path to audio file
            filename: Filename for Content-Disposition
            inline: If true, serve inline. If false, attachment.

        Returns:
            FileResponse with proper headers
        """
        # Implementation here

    async def increment_download_count(
        self,
        episode_id: int,
        db: AsyncSession,
    ) -> None:
        """
        Increment download count for episode.

        Args:
            episode_id: Episode ID
            db: Database session
        """
        # Implementation here
```

### 7.4 Rate Limiter Dependency

**File**: `backend/app/core/rate_limiting.py`

**Function**:
```python
async def download_rate_limiter(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
    redis: Redis = Depends(get_redis),
) -> None:
    """
    Rate limiter for episode downloads.

    Limits:
    - Free tier: 50 downloads/day
    - Pro tier: 200 downloads/day
    - Admin: Unlimited

    Args:
        request: HTTP request
        current_user: Authenticated user
        redis: Redis connection

    Raises:
        HTTPException 429: Rate limit exceeded
    """
    if not current_user:
        # Public podcast downloads limited by IP
        limit = 50
        key = f"download:ip:{request.client.host}"
    elif current_user.role == "admin":
        # Admin unlimited
        return
    elif current_user.subscription_tier == "pro":
        limit = 200
        key = f"download:user:{current_user.user_id}"
    else:
        limit = 50
        key = f"download:user:{current_user.user_id}"

    # Check rate limit
    count = await redis.incr(key)
    if count == 1:
        await redis.expire(key, 86400)  # 24 hours

    if count > limit:
        raise HTTPException(
            status_code=429,
            detail=f"Download rate limit exceeded. You can download {limit} episodes per day.",
            headers={
                "Retry-After": "3600",
                "X-RateLimit-Limit": str(limit),
                "X-RateLimit-Remaining": "0",
            }
        )
```

---

## 8. Observability

### 8.1 Structured Logging

**Log Events**:
```python
log.info(
    "episode_download_success",
    episode_id=episode_id,
    user_id=user_id,
    podcast_id=podcast_id,
    file_size_bytes=file_size,
    download_count=download_count,
    ip_address=request.client.host,
)

log.warning(
    "episode_download_unauthorized",
    episode_id=episode_id,
    user_id=user_id,
    podcast_id=podcast_id,
    is_public=is_public,
    ip_address=request.client.host,
)

log.error(
    "episode_download_file_not_found",
    episode_id=episode_id,
    audio_file_path=audio_file_path,
)
```

### 8.2 Metrics

**Prometheus Metrics**:
- `episode_downloads_total` (counter) - Total downloads
- `episode_download_errors_total` (counter) - Failed downloads
- `episode_download_bytes_total` (counter) - Total bytes served
- `episode_download_duration_seconds` (histogram) - Download time

---

## 9. Rollout Plan

### 9.1 Phase 1: MVP Implementation (Part 1)

1. ✅ Add `download_count` column to episodes (optional migration)
2. ✅ Implement `GET /api/v1/episodes/{episode_id}/download` endpoint
3. ✅ Implement authorization checks (public vs private podcasts)
4. ✅ Implement file serving with proper headers
5. ✅ Implement rate limiting (50/day free tier)
6. ✅ Add audit logging
7. ✅ Write unit tests (85%+ coverage)
8. ✅ Write integration tests
9. ✅ Write security tests

### 9.2 Phase 2: Enhancements (Future)

- HTTP Range request support (resume downloads)
- CDN integration (nginx X-Accel-Redirect or S3 pre-signed URLs)
- Hotlink prevention
- Signed URLs with expiration
- Download speed throttling for free tier
- Download history tracking (separate table)

---

## 10. Rollback Plan

### 10.1 Rollback Triggers

- Download endpoint causing high server load (> 80% CPU)
- Database `download_count` causing lock contention
- Authorization bugs (users accessing wrong episodes)
- File serving errors (> 5% error rate)

### 10.2 Rollback Procedure

1. **Disable endpoint**: Return 503 Service Unavailable
2. **Database rollback**: Alembic downgrade if migration applied
3. **Monitoring**: Check error logs, rate limiter metrics
4. **Communication**: Notify users via status page

---

## 11. Success Metrics

### 11.1 Technical Metrics

- ✅ Endpoint response time: < 500ms (p95)
- ✅ Error rate: < 1%
- ✅ Test coverage: ≥ 85%
- ✅ Rate limit violations: < 5% of requests
- ✅ Authorization failures: < 1% of requests

### 11.2 User Metrics (Phase 2 - Frontend)

- Downloads per active user: Track adoption
- Download completion rate: Track resume functionality (future)
- Download errors reported: Track quality issues

---

## 12. Documentation Updates Required

### 12.1 API Documentation

**File**: `docs/api-design.md`

**Section**: Add "Episode Download" section with:
- Endpoint specification
- Request/response examples
- Authorization rules
- Rate limiting rules
- Error responses

### 12.2 Database Documentation

**File**: `docs/db_datamodel.md`

**Section**: Update `episodes` table documentation:
- Add `download_count` column (if migration applied)
- Update table count in header (42 → 42, no change if no new tables)

### 12.3 Architecture Documentation

**File**: `docs/architecture.md`

**Section**: Update "API Endpoints" section:
- Add download endpoint to endpoint list
- Document file serving architecture (local vs S3)
- Document CDN integration strategy

---

## 13. Alternatives Considered

### 13.1 Alternative: Direct S3 Links

**Approach**: Store audio files in S3 with public read access, return S3 URL to user.

**Pros**:
- Simplest implementation
- Offloads serving to S3/CDN
- No backend file serving overhead

**Cons**:
- ❌ No authorization control (anyone with URL can download)
- ❌ No rate limiting
- ❌ No download count tracking
- ❌ No audit logging
- ❌ URLs can be shared/leaked

**Decision**: Rejected due to security concerns.

### 13.2 Alternative: WebTorrent/P2P

**Approach**: Use WebTorrent for P2P podcast distribution.

**Pros**:
- Offloads bandwidth to peers
- Scalable for popular podcasts

**Cons**:
- ❌ Complex implementation
- ❌ Browser compatibility issues
- ❌ Requires tracker server
- ❌ Not suitable for private podcasts
- ❌ Overkill for MVP

**Decision**: Rejected as over-engineering.

### 13.3 Alternative: Separate Download Service

**Approach**: Create separate microservice for audio file downloads.

**Pros**:
- Isolates download traffic
- Easier to scale independently

**Cons**:
- ❌ More complex architecture
- ❌ Additional deployment overhead
- ❌ Service-to-service auth complexity
- ❌ Not justified for current scale

**Decision**: Rejected for MVP, reconsider at scale.

---

## 14. Related Features

- **F020**: Complete Phase 2 API Integration (dependency)
- **F022**: Rate Limiting Implementation (used by download endpoint)
- **F030-Part2**: Frontend Download UI (depends on this part)
- **F046**: Usage Quota Management (future: tie downloads to subscription tier)

---

**Document End**
