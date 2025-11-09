# F029-Part2 - Direct Share Links (Public Episode API & Player Metadata)

**Feature ID**: F029-Part2
**Version**: 1.0
**Last Updated**: 2025-11-09
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Development Team

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Seed Data / Configuration](#4-seed-data--configuration)
5. [Test Requirements](#5-test-requirements)
6. [Security Considerations](#6-security-considerations)
7. [Performance Requirements](#7-performance-requirements)
8. [Implementation Details](#8-implementation-details)
9. [Rollback Plan](#9-rollback-plan)
10. [Acceptance Criteria](#10-acceptance-criteria)
11. [Definition of Done](#11-definition-of-done)

---

## 1. Overview

### Feature Summary

Part 2 implements public-facing API endpoints for unauthenticated access to shared episodes with metadata generation for social media rich previews. This includes GET endpoints for retrieving episode data by share token, Open Graph and Twitter Card metadata generation, CORS configuration for iframe embedding, and rate limiting for public endpoints.

This builds on **Part 1** (Database Schema & Backend Core) and provides the public APIs that **Part 3** (Frontend Share UI) will consume.

### Feature ID
- **ID**: F029-Part2
- **Phase**: Phase 2 - Frontend & Admin UI
- **Priority**: HIGH
- **Effort Estimate**: Medium (2-3 days)

### Dependencies
- **Depends On**:
  - F029-Part1: Direct Share Links (Database Schema & Backend Core) - REQUIRED
    - Needs share_token field in episodes table
    - Needs ShareLinkService.get_episode_by_share_token() method
    - Needs ShareLinkService.track_share_view() method
- **Blocks**:
  - F029-Part3: Frontend Share UI & Embedded Player (requires public APIs)

### Affected Modules
Check all that apply:
- [x] Backend (Python/FastAPI)
- [ ] Frontend (Next.js/React)
- [ ] Database (PostgreSQL)
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Functional Requirements**: `docs/design/Future_Enhancements_Phase2_overview.md`
- **API Design**: `docs/api-design.md` (Section: Public Episode Sharing)
- **Database Schema**: `docs/db_datamodel.md` (episodes table - from Part 1)
- **Part 1 Design**: `docs/design/F029-Part1-Share-Links-Database.md`

---

## 2. Database Changes

### Schema Changes Required
- [ ] **NO** - No database changes (uses schema from Part 1)

Part 2 uses the existing `episodes` table with share link fields added in Part 1.

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API endpoints will be added (complete sections below)

---

### 3.1 Endpoints Added/Modified

#### **Endpoint 1**: Get Shared Episode by Token

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/public/episodes/share/{share_token}` |
| **Frontend URL** | `/api/v1/public/episodes/share/{share_token}` |
| **Authentication** | None (public endpoint) |
| **Authorization** | None (public access) |

**Request Schema**: N/A (GET request, no body)

**Path Parameters**:
- `share_token` (string): The unique share token (UUID4 format)

**Response Schema (Success - 200 OK)**:
```json
{
  "episode_id": 123,
  "title": "Episode 15: AI Breakthroughs",
  "description": "In this episode, we discuss recent AI breakthroughs...",
  "podcast": {
    "podcast_id": 45,
    "title": "Tech News Daily",
    "description": "Daily technology news podcast",
    "cover_image_url": "https://podforger.com/api/v1/podcasts/45/cover"
  },
  "audio_file_url": "https://podforger.com/api/v1/public/episodes/share/a1b2c3d4.../audio",
  "duration_seconds": 1800,
  "published_at": "2025-11-08T10:00:00Z",
  "casters": [
    {
      "caster_id": 10,
      "name": "Alex Chen",
      "role": "host",
      "avatar_url": "https://podforger.com/api/v1/casters/10/avatar"
    },
    {
      "caster_id": 11,
      "name": "Sarah Johnson",
      "role": "guest",
      "avatar_url": "https://podforger.com/api/v1/casters/11/avatar"
    }
  ],
  "share_view_count": 142,
  "share_created_at": "2025-11-08T10:00:00Z"
}
```

**Response Schema (Error - 404 Not Found)**:
```json
{
  "detail": "Shared episode not found or sharing has been disabled"
}
```

**Status Codes**:
- `200 OK` - Shared episode found and active
- `404 Not Found` - Token invalid, episode not found, or sharing disabled
- `429 Too Many Requests` - Rate limit exceeded (100 requests/minute per IP)

**Business Logic**:
1. Validate share_token is valid UUID4 format
2. Call ShareLinkService.get_episode_by_share_token(share_token)
3. If episode not found or share_enabled=FALSE → 404 Not Found
4. If episode found and share_enabled=TRUE:
   - Increment share_view_count atomically (ShareLinkService.track_share_view)
   - Eager load podcast, casters (avoid N+1 queries)
   - Return episode data with podcast and casters info
5. **Note**: This is a public endpoint, no authentication required

---

#### **Endpoint 2**: Get Share Metadata (Open Graph & Twitter Card)

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/public/episodes/share/{share_token}/metadata` |
| **Frontend URL** | `/api/v1/public/episodes/share/{share_token}/metadata` |
| **Authentication** | None (public endpoint) |
| **Authorization** | None (public access) |

**Request Schema**: N/A (GET request, no body)

**Path Parameters**:
- `share_token` (string): The unique share token (UUID4 format)

**Response Schema (Success - 200 OK)**:
```json
{
  "open_graph": {
    "og:type": "music.song",
    "og:title": "Episode 15: AI Breakthroughs",
    "og:description": "In this episode, we discuss recent AI breakthroughs...",
    "og:url": "https://podforger.com/share/a1b2c3d4-e5f6-4789-a012-3456789abcde",
    "og:image": "https://podforger.com/api/v1/podcasts/45/cover",
    "og:image:width": "1200",
    "og:image:height": "630",
    "og:site_name": "PodForger",
    "og:audio": "https://podforger.com/api/v1/public/episodes/share/a1b2c3d4.../audio",
    "og:audio:type": "audio/mpeg"
  },
  "twitter_card": {
    "twitter:card": "player",
    "twitter:site": "@podforger",
    "twitter:title": "Episode 15: AI Breakthroughs",
    "twitter:description": "In this episode, we discuss recent AI breakthroughs...",
    "twitter:image": "https://podforger.com/api/v1/podcasts/45/cover",
    "twitter:player": "https://podforger.com/share/a1b2c3d4-e5f6-4789-a012-3456789abcde/embed",
    "twitter:player:width": "480",
    "twitter:player:height": "320"
  },
  "canonical_url": "https://podforger.com/share/a1b2c3d4-e5f6-4789-a012-3456789abcde"
}
```

**Response Schema (Error - 404 Not Found)**:
```json
{
  "detail": "Shared episode not found or sharing has been disabled"
}
```

**Status Codes**:
- `200 OK` - Metadata generated successfully
- `404 Not Found` - Token invalid, episode not found, or sharing disabled
- `429 Too Many Requests` - Rate limit exceeded

**Business Logic**:
1. Validate share_token is valid UUID4 format
2. Call ShareLinkService.get_episode_by_share_token(share_token)
3. If episode not found or share_enabled=FALSE → 404 Not Found
4. If episode found and share_enabled=TRUE:
   - Generate Open Graph meta tags using OpenGraphService
   - Generate Twitter Card meta tags using OpenGraphService
   - Construct canonical URL
   - Return metadata object
5. **Note**: Does NOT increment view count (metadata requests are not "views")

---

#### **Endpoint 3**: Stream Shared Episode Audio

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/public/episodes/share/{share_token}/audio` |
| **Frontend URL** | `/api/v1/public/episodes/share/{share_token}/audio` |
| **Authentication** | None (public endpoint) |
| **Authorization** | None (public access) |

**Request Schema**: N/A (GET request, no body)

**Path Parameters**:
- `share_token` (string): The unique share token (UUID4 format)

**Response**: Binary audio file (audio/mpeg)

**Response Headers**:
```http
Content-Type: audio/mpeg
Content-Length: <file size>
Accept-Ranges: bytes
Cache-Control: public, max-age=3600
```

**Response Schema (Error - 404 Not Found)**:
```json
{
  "detail": "Shared episode audio not found or sharing has been disabled"
}
```

**Status Codes**:
- `200 OK` - Audio file streamed successfully
- `206 Partial Content` - Range request for seeking support
- `404 Not Found` - Token invalid, episode not found, sharing disabled, or audio file missing
- `429 Too Many Requests` - Rate limit exceeded

**Business Logic**:
1. Validate share_token is valid UUID4 format
2. Call ShareLinkService.get_episode_by_share_token(share_token)
3. If episode not found or share_enabled=FALSE → 404 Not Found
4. Check if episode.audio_file_path exists on disk
5. If audio file missing → 404 Not Found
6. Stream audio file using FastAPI FileResponse
7. Support range requests for seeking (HTTP 206 Partial Content)
8. Set appropriate headers (Content-Type, Cache-Control)

---

### 3.2 Frontend/Backend URL Alignment Verification

**Verification Checklist**:
- [x] Backend URL matches frontend URL exactly
- [x] Path parameters consistent (`{share_token}`)
- [x] Query parameters documented (none)
- [x] Request/response schemas documented

**URL Comparison Table**:
| Backend URL | Frontend URL | Match? |
|-------------|--------------|--------|
| GET /api/v1/public/episodes/share/{share_token} | GET /api/v1/public/episodes/share/{share_token} | ✅ |
| GET /api/v1/public/episodes/share/{share_token}/metadata | GET /api/v1/public/episodes/share/{share_token}/metadata | ✅ |
| GET /api/v1/public/episodes/share/{share_token}/audio | GET /api/v1/public/episodes/share/{share_token}/audio | ✅ |

---

### 3.3 docs/api-design.md Update

**Sections to Update**:
- [x] Endpoint list (add public episode sharing endpoints)
- [x] Endpoint documentation (full details)
- [x] Request/response examples
- [x] Error response documentation
- [x] Public access (no authentication required)

**Documentation Snippet** (copy this into api-design.md):
```markdown
### Public Episode Sharing (F029-Part2)

#### GET /api/v1/public/episodes/share/{share_token}

**Description**: Get shared episode details by share token (public access, no authentication required)

**Authentication**: None (public endpoint)

**Path Parameters**:
- `share_token` (string): Unique share token (UUID4 format)

**Request Body**: None

**Response (200 OK)**:
```json
{
  "episode_id": 123,
  "title": "Episode 15: AI Breakthroughs",
  "description": "In this episode...",
  "podcast": {
    "podcast_id": 45,
    "title": "Tech News Daily",
    "description": "Daily technology news podcast",
    "cover_image_url": "https://podforger.com/api/v1/podcasts/45/cover"
  },
  "audio_file_url": "https://podforger.com/api/v1/public/episodes/share/a1b2c3d4.../audio",
  "duration_seconds": 1800,
  "published_at": "2025-11-08T10:00:00Z",
  "casters": [...],
  "share_view_count": 142
}
```

**Errors**:
- 404: Shared episode not found or sharing disabled
- 429: Rate limit exceeded (100 requests/minute per IP)

---

#### GET /api/v1/public/episodes/share/{share_token}/metadata

**Description**: Get Open Graph and Twitter Card metadata for shared episode

**Authentication**: None (public endpoint)

**Path Parameters**:
- `share_token` (string): Unique share token

**Response (200 OK)**:
```json
{
  "open_graph": {
    "og:type": "music.song",
    "og:title": "Episode 15: AI Breakthroughs",
    "og:url": "https://podforger.com/share/a1b2c3d4...",
    "og:image": "https://podforger.com/api/v1/podcasts/45/cover",
    "og:audio": "https://podforger.com/api/v1/public/episodes/share/a1b2c3d4.../audio"
  },
  "twitter_card": {
    "twitter:card": "player",
    "twitter:title": "Episode 15: AI Breakthroughs",
    "twitter:player": "https://podforger.com/share/a1b2c3d4.../embed"
  }
}
```

**Errors**:
- 404: Shared episode not found or sharing disabled
- 429: Rate limit exceeded

---

#### GET /api/v1/public/episodes/share/{share_token}/audio

**Description**: Stream shared episode audio file (public access)

**Authentication**: None (public endpoint)

**Path Parameters**:
- `share_token` (string): Unique share token

**Response (200 OK)**: Binary audio file (audio/mpeg)

**Response Headers**:
```http
Content-Type: audio/mpeg
Accept-Ranges: bytes
Cache-Control: public, max-age=3600
```

**Errors**:
- 404: Shared episode audio not found or sharing disabled
- 429: Rate limit exceeded
```

---

## 4. Seed Data / Configuration

### Seed Data Required
- [ ] **NO** - No seed data required

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/services/test_opengraph_service.py`

**Test Cases Required** (8+ tests):

1. **test_generate_og_tags_success**
   - Create episode with podcast and cover image
   - Call generate_og_tags(episode, share_url)
   - Verify og:type = "music.song"
   - Verify og:title matches episode title
   - Verify og:url matches share URL
   - Verify og:image uses podcast cover image

2. **test_generate_og_tags_includes_audio**
   - Episode has audio_file_url
   - Call generate_og_tags(episode, share_url)
   - Verify og:audio present
   - Verify og:audio:type = "audio/mpeg"

3. **test_generate_twitter_card_tags_success**
   - Create episode
   - Call generate_twitter_card_tags(episode, share_url)
   - Verify twitter:card = "player"
   - Verify twitter:title matches episode title
   - Verify twitter:player uses embed URL

4. **test_generate_twitter_card_includes_image**
   - Podcast has cover image
   - Call generate_twitter_card_tags(episode, share_url)
   - Verify twitter:image present

5. **test_og_tags_truncate_long_description**
   - Episode description > 300 characters
   - Call generate_og_tags(episode, share_url)
   - Verify og:description truncated to 300 chars

6. **test_twitter_card_truncate_long_description**
   - Episode description > 200 characters
   - Call generate_twitter_card_tags(episode, share_url)
   - Verify twitter:description truncated to 200 chars

7. **test_og_tags_escape_html_entities**
   - Episode title contains HTML entities (&, <, >)
   - Call generate_og_tags(episode, share_url)
   - Verify HTML entities escaped in og:title

8. **test_twitter_card_uses_site_twitter_handle**
   - Config has TWITTER_SITE_HANDLE = "@podforger"
   - Call generate_twitter_card_tags(episode, share_url)
   - Verify twitter:site = "@podforger"

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/api/test_public_episode_sharing_api.py`

**Test Cases Required** (15+ tests):

1. **test_get_shared_episode_success**
   - Create episode with active share link
   - GET /api/v1/public/episodes/share/{token}
   - Verify 200 OK
   - Verify response contains episode, podcast, casters
   - Verify share_view_count incremented

2. **test_get_shared_episode_not_found_invalid_token**
   - GET /api/v1/public/episodes/share/invalid-token
   - Verify 404 Not Found

3. **test_get_shared_episode_not_found_disabled_share**
   - Create episode with share_enabled=FALSE
   - GET /api/v1/public/episodes/share/{token}
   - Verify 404 Not Found
   - Verify share_view_count NOT incremented

4. **test_get_shared_episode_no_authentication_required**
   - GET /api/v1/public/episodes/share/{token} without JWT token
   - Verify 200 OK (public access)

5. **test_get_shared_episode_increments_view_count_atomically**
   - Create episode with share_view_count=10
   - Concurrent: 5 GET requests to same share token
   - Verify share_view_count=15 (not 11, proves atomic increment)

6. **test_get_shared_episode_updates_last_accessed**
   - Episode has share_last_accessed_at=None
   - GET /api/v1/public/episodes/share/{token}
   - Verify share_last_accessed_at is set to current time

7. **test_get_share_metadata_success**
   - Create episode with active share link
   - GET /api/v1/public/episodes/share/{token}/metadata
   - Verify 200 OK
   - Verify response contains open_graph and twitter_card objects

8. **test_get_share_metadata_includes_og_tags**
   - GET /api/v1/public/episodes/share/{token}/metadata
   - Verify open_graph.og:type = "music.song"
   - Verify open_graph.og:title present
   - Verify open_graph.og:url present

9. **test_get_share_metadata_includes_twitter_card**
   - GET /api/v1/public/episodes/share/{token}/metadata
   - Verify twitter_card.twitter:card = "player"
   - Verify twitter_card.twitter:title present

10. **test_get_share_metadata_not_found_invalid_token**
    - GET /api/v1/public/episodes/share/invalid/metadata
    - Verify 404 Not Found

11. **test_get_share_metadata_does_not_increment_view_count**
    - Create episode with share_view_count=10
    - GET /api/v1/public/episodes/share/{token}/metadata
    - Verify share_view_count still 10 (not incremented)

12. **test_stream_shared_episode_audio_success**
    - Create episode with audio file
    - GET /api/v1/public/episodes/share/{token}/audio
    - Verify 200 OK
    - Verify Content-Type: audio/mpeg

13. **test_stream_shared_episode_audio_not_found_invalid_token**
    - GET /api/v1/public/episodes/share/invalid/audio
    - Verify 404 Not Found

14. **test_stream_shared_episode_audio_supports_range_requests**
    - GET /api/v1/public/episodes/share/{token}/audio with Range header
    - Verify 206 Partial Content
    - Verify Accept-Ranges: bytes header

15. **test_public_endpoints_respect_rate_limiting**
    - Make 101 requests to /api/v1/public/episodes/share/{token} in 1 minute
    - Verify first 100 succeed, 101st returns 429 Too Many Requests
    - (Note: This test depends on F022 Rate Limiting being implemented)

---

### 5.3 Frontend Tests (if applicable)

**N/A** - Part 2 is backend-only. Frontend tests will be in Part 3.

---

### 5.4 E2E Tests (if applicable)

**N/A** - Part 2 is backend-only. E2E tests will be in Part 3.

---

## 6. Security Considerations

### Security Requirements
- [ ] **Authentication Required**: No (public endpoints)
- [x] **Authorization Required**: Share must be enabled (share_enabled=TRUE)
- [x] **Input Validation**: Share token format validation
- [x] **Output Sanitization**: HTML entity escaping in metadata

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| share_token (path param) | Must be valid UUID4 format (36 chars, pattern: xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx) |

**Validation Implementation**:
```python
import re
from fastapi import HTTPException

UUID4_PATTERN = re.compile(
    r'^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$',
    re.IGNORECASE
)

def validate_share_token(share_token: str) -> str:
    """Validate share token is valid UUID4 format"""
    if not UUID4_PATTERN.match(share_token):
        raise HTTPException(404, "Invalid share token format")
    return share_token
```

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use SQLAlchemy ORM
- [x] **XSS Prevention**: HTML entities escaped in metadata (og:title, twitter:title)
- [ ] **CSRF Prevention**: N/A (public GET endpoints, no state-changing operations)
- [ ] **Authentication**: N/A (public endpoints)
- [x] **Authorization**: share_enabled=TRUE required for access
- [ ] **Secrets Management**: N/A (no secrets in this feature)
- [x] **Rate Limiting**: 100 requests/minute per IP (will be enforced by F022)
- [x] **HTTPS Only**: Enforced in production (nginx configuration)

**Additional Security Measures**:
- Disabled shares (share_enabled=FALSE) return 404 (not 403) to avoid leaking information
- Invalid tokens return 404 (not detailed error message)
- Metadata requests do NOT increment view count (prevents abuse)
- Share token format validated (UUID4 only)
- Audio file path validated (no directory traversal)

---

### 6.3 Security Scanning

**Tools to Run**:
- [ ] `bandit -r backend/app/services/opengraph_service.py`
- [ ] `bandit -r backend/app/api/v1/public/episodes.py`
- [ ] Manual review of token validation logic

**Expected Result**: No HIGH or CRITICAL severity issues

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| API Response Time (p95) | < 300ms | API monitoring |
| Database Query Time | < 50ms | Query EXPLAIN |
| Audio streaming start time | < 500ms | Client-side measurement |
| Metadata generation | < 50ms | Service benchmarking |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] Use index on share_token for fast lookups (idx_episodes_share_token from Part 1)
- [x] Eager load podcast and casters (avoid N+1 queries)
- [x] Atomic increment for share_view_count (prevents race conditions)
- [x] No unnecessary database hits (metadata does not increment view count)

**Optimized Query Example**:
```python
# GOOD: Single query with eager loading
episode = await session.execute(
    select(Episode)
    .options(selectinload(Episode.podcast))
    .options(selectinload(Episode.casters))
    .where(Episode.share_token == share_token, Episode.share_enabled == True)
)

# BAD: N+1 query
episode = await session.get(Episode, {"share_token": share_token})
podcast = await session.get(Podcast, episode.podcast_id)  # N+1!
for caster_id in episode.caster_ids:
    caster = await session.get(Caster, caster_id)  # N+1!
```

---

### 7.2 Caching Strategy

**Caching Needed**: [x] Yes

**Cache Implementation**:
| Data | Cache Type | TTL | Invalidation Strategy |
|------|------------|-----|----------------------|
| Episode metadata (og tags) | Redis | 1 hour | On episode update or share revocation |
| Audio file (CDN) | CloudFront/nginx | 1 day | On audio file update |

**Cache Key Strategy**:
```python
# Metadata cache key
cache_key = f"share:metadata:{share_token}"

# Cache check before generating metadata
cached_metadata = await redis.get(cache_key)
if cached_metadata:
    return json.loads(cached_metadata)

# Generate metadata
metadata = generate_metadata(episode)

# Cache for 1 hour
await redis.setex(cache_key, 3600, json.dumps(metadata))
return metadata
```

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:
- `backend/app/services/opengraph_service.py` - NEW (Generate OG & Twitter Card tags)
- `backend/app/schemas/public_episode_sharing.py` - NEW (Pydantic schemas for public API)
- `backend/app/api/v1/public/episodes.py` - NEW (Public episode sharing endpoints)
- `backend/app/core/config.py` - MODIFIED (Add TWITTER_SITE_HANDLE config)
- `backend/app/core/cors.py` - MODIFIED (Update CORS for iframe embedding)

**Key Functions/Classes**:

#### OpenGraphService
```python
class OpenGraphService:
    """Service for generating Open Graph and Twitter Card metadata"""

    def generate_og_tags(
        self,
        episode: Episode,
        share_url: str
    ) -> dict[str, str]:
        """
        Generate Open Graph meta tags for episode.

        Args:
            episode: Episode object with podcast and casters
            share_url: Full share URL (https://podforger.com/share/{token})

        Returns:
            Dict of Open Graph meta tags (og:type, og:title, etc.)
        """
        # Implementation

    def generate_twitter_card_tags(
        self,
        episode: Episode,
        share_url: str
    ) -> dict[str, str]:
        """
        Generate Twitter Card meta tags for episode.

        Args:
            episode: Episode object with podcast
            share_url: Full share URL

        Returns:
            Dict of Twitter Card meta tags (twitter:card, twitter:title, etc.)
        """
        # Implementation

    def _escape_html_entities(self, text: str) -> str:
        """Escape HTML entities in text for safe meta tag rendering"""
        # Implementation

    def _truncate_description(self, description: str, max_length: int) -> str:
        """Truncate description to max length with ellipsis"""
        # Implementation
```

---

### 8.2 Frontend Implementation

**N/A** - Part 2 is backend-only. Frontend implementation in Part 3.

---

### 8.3 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle:

**Step 1: RED (Write Failing Test)**
```python
async def test_get_shared_episode_success(test_client, sample_episode_with_share):
    """Test getting shared episode by token"""
    # Arrange
    share_token = sample_episode_with_share.share_token

    # Act
    response = await test_client.get(f"/api/v1/public/episodes/share/{share_token}")

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["episode_id"] == sample_episode_with_share.episode_id
    assert data["title"] == sample_episode_with_share.title
    assert "podcast" in data
    assert "casters" in data
```

**Step 2: GREEN (Minimal Code to Pass)**
```python
@router.get("/public/episodes/share/{share_token}")
async def get_shared_episode(share_token: str, db: AsyncSession = Depends(get_db)):
    service = ShareLinkService(db)
    episode = await service.get_episode_by_share_token(share_token)

    if not episode:
        raise HTTPException(404, "Shared episode not found")

    await service.track_share_view(share_token)

    return {
        "episode_id": episode.episode_id,
        "title": episode.title,
        "podcast": {...},
        "casters": [...]
    }
```

**Step 3: REFACTOR (Improve Code)**
- Add response schema (PublicEpisodeResponse)
- Add token validation
- Add eager loading for podcast and casters
- Add logging
- Add error handling
- Tests still pass

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [ ] Deployment causes production errors
- [ ] Performance degrades significantly
- [ ] Security vulnerability discovered
- [ ] Public endpoints cause unexpected load

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin claude/f029-share-links-documentation-*
```

**Step 2: Verify Application**
```bash
# Check application health
curl http://localhost:8000/health

# Run smoke tests
pytest tests/smoke/ -v
```

**Step 3: Clear Cache (if applicable)**
```bash
# Clear Redis metadata cache
redis-cli DEL "share:metadata:*"
```

**No database migration to rollback** (Part 2 doesn't modify database schema).

---

### 9.2 Rollback Testing

- [ ] Rollback procedure documented above
- [ ] Rollback tested in staging environment
- [ ] Team notified of rollback procedure

---

## 10. Acceptance Criteria

All criteria must be met for feature to be considered complete:

### Functional Criteria
- [ ] Public can access shared episodes via share token (no authentication)
- [ ] Share view count increments on each episode access
- [ ] Metadata endpoint returns Open Graph and Twitter Card tags
- [ ] Audio streaming endpoint streams episode audio file
- [ ] Disabled shares return 404 (not accessible)
- [ ] Invalid tokens return 404
- [ ] Metadata requests do NOT increment view count
- [ ] Audio streaming supports range requests (seeking)

### Technical Criteria
- [ ] All API endpoints return correct status codes
- [ ] No console errors or warnings
- [ ] No security vulnerabilities
- [ ] Performance targets met (<300ms API response time)
- [ ] CORS configured for iframe embedding

### Testing Criteria
- [ ] All unit tests pass (8+ tests)
- [ ] All integration tests pass (15+ tests)
- [ ] Test coverage ≥ 85%
- [ ] Manual testing completed

---

## 11. Definition of Done

All items must be checked before feature is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85% (verified with coverage report)
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation ✅
- [ ] This design document complete
- [ ] API changes documented in `docs/api-design.md`
- [ ] Code comments added for complex logic
- [ ] Docstrings added for all public functions

### API Alignment (if applicable) ✅
- [ ] Backend endpoints documented in `docs/api-design.md`
- [ ] Request/response schemas documented
- [ ] OpenAPI schema validated

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met
- [ ] Security requirements met

---

## Cross-References

### Related Documents
- **Part 1 Design**: `docs/design/F029-Part1-Share-Links-Database.md`
- **Implementation Prompt**: `docs/prompts/F029-Part2-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F029-Part2-review-prompt.md`
- **Agent Launch**: `docs/prompts/F029-Part2-agent-launch.md`
- **Implementation Report**: `docs/reports/F029-Part2-implementation-report.md` (generated)
- **Code Review Report**: `docs/reports/F029-Part2-code-review-report.md` (generated)

### Related Features
- **Depends On**: F029-Part1 (REQUIRED)
- **Blocks**: F029-Part3
- **Related**: F022 (Rate Limiting - will protect public endpoints)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F029-Part2-public-api-metadata`
- **Git Commits**: TBD

---

**Document End**
