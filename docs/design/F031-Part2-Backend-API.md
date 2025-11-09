# F031-Part2 - Playback History and Resume: Backend API Endpoints

**Feature ID**: F031-Part2
**Version**: 1.0
**Last Updated**: 2025-11-09
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: TBD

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

This is **Part 2 of 3** for F031: Playback History and Resume. This part implements the REST API endpoints that expose the playback tracking functionality from Part 1 to the frontend.

**What Part 2 Delivers**:
- REST API endpoints for playback tracking (8 endpoints)
- Pydantic request/response schemas with validation
- Authentication and authorization (user-scoped data)
- API integration tests with test database
- Updated API documentation

**Prerequisites**: Part 1 must be complete (database schema + services).

**UX Goal**: Enable frontend to track playback progress and retrieve listening history via clean, secure REST API.

### Feature ID
- **ID**: F031-Part2
- **Phase**: Phase 2 - Frontend & Admin UI
- **Priority**: HIGH (user-facing feature, competitive parity)
- **Effort Estimate**: Medium (2-3 days)

### Dependencies
- **Depends On**:
  - F031-Part1: Database Schema & Backend Core Services (MUST be complete)
  - F020: API Integration (authentication system)
- **Blocks**:
  - F031-Part3: Frontend Integration (requires Part 2 API endpoints)

### Affected Modules
- [x] Backend (Python/FastAPI)
- [ ] Frontend (Next.js/React) - handled in Part 3
- [ ] Database (PostgreSQL) - handled in Part 1
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Parent Feature**: F031 - Playback History and Resume (all 3 parts)
- **Part 1 (Dependency)**: `docs/design/F031-Part1-Database-Services.md`
- **Part 3 (Blocked By Part 2)**: `docs/design/F031-Part3-Frontend-Integration.md`
- **API Design**: `docs/api-design.md` (will be updated)
- **Architecture**: `docs/architecture.md`

---

## 2. Database Changes

### Schema Changes Required
- [ ] **NO** - No database changes (handled in Part 1)

**Justification**: Part 2 uses the database schema created in Part 1 (`playback_history`, `playback_progress`). No schema modifications needed.

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API endpoints will be added (complete sections below)

---

### 3.1 Endpoints Added/Modified

**Router File**: `backend/app/api/v1/playback.py` (NEW)

---

#### Endpoint 1: Record Playback Progress

| Attribute | Value |
|-----------|-------|
| **Method** | POST |
| **Backend URL** | `/api/v1/playback/progress` |
| **Frontend URL** | `/api/v1/playback/progress` |
| **Authentication** | Required (JWT token) |
| **Authorization** | Any authenticated user (user can only update their own progress) |

**Request Schema**:
```json
{
  "episodeId": 123,
  "currentPositionSeconds": 180,
  "episodeDurationSeconds": 1200,
  "completionPercentage": 15,
  "listenTimeSeconds": 60,
  "device": "web"
}
```

**Response Schema (Success - 200 OK)**:
```json
{
  "progressId": 456,
  "userId": 1,
  "episodeId": 123,
  "currentPositionSeconds": 180,
  "episodeDurationSeconds": 1200,
  "lastUpdatedAt": "2025-11-09T14:30:00Z",
  "lastDevice": "web"
}
```

**Response Schema (Error - 400 Bad Request)**:
```json
{
  "detail": "currentPositionSeconds cannot be negative"
}
```

**Status Codes**:
- `200 OK` - Progress updated successfully
- `400 Bad Request` - Invalid input (negative position, completion > 100, etc.)
- `401 Unauthorized` - Not authenticated
- `404 Not Found` - Episode not found
- `422 Unprocessable Entity` - Validation error

**Business Logic**:
1. Extract user_id from JWT token (authentication)
2. Validate input (position >= 0, completion 0-100, episode exists)
3. Call `PlaybackProgressService.update_progress()` (upsert)
4. Call `PlaybackHistoryService.record_playback()` (update history)
5. Return updated progress record

**Debounce Consideration**: Frontend should debounce calls to this endpoint (send update every 30 seconds max, not on every position change).

---

#### Endpoint 2: Get Resume Position

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/playback/progress/{episode_id}` |
| **Frontend URL** | `/api/v1/playback/progress/{episode_id}` |
| **Authentication** | Required (JWT token) |
| **Authorization** | Any authenticated user (user can only get their own progress) |

**Request Parameters**:
- Path: `episode_id` (integer)

**Response Schema (Success - 200 OK)**:
```json
{
  "progressId": 456,
  "userId": 1,
  "episodeId": 123,
  "currentPositionSeconds": 180,
  "episodeDurationSeconds": 1200,
  "lastUpdatedAt": "2025-11-09T14:30:00Z",
  "lastDevice": "web"
}
```

**Response Schema (No Progress - 404 Not Found)**:
```json
{
  "detail": "No playback progress found for this episode"
}
```

**Status Codes**:
- `200 OK` - Progress found
- `401 Unauthorized` - Not authenticated
- `404 Not Found` - No progress record exists (user never played this episode)

**Business Logic**:
1. Extract user_id from JWT token
2. Call `PlaybackProgressService.get_resume_position(user_id, episode_id)`
3. Return progress record or 404

---

#### Endpoint 3: Delete Progress (Restart Episode)

| Attribute | Value |
|-----------|-------|
| **Method** | DELETE |
| **Backend URL** | `/api/v1/playback/progress/{episode_id}` |
| **Frontend URL** | `/api/v1/playback/progress/{episode_id}` |
| **Authentication** | Required (JWT token) |
| **Authorization** | Any authenticated user (user can only delete their own progress) |

**Request Parameters**:
- Path: `episode_id` (integer)

**Response Schema (Success - 204 No Content)**:
```
(empty body)
```

**Response Schema (Not Found - 404 Not Found)**:
```json
{
  "detail": "No progress record found to delete"
}
```

**Status Codes**:
- `204 No Content` - Progress deleted successfully
- `401 Unauthorized` - Not authenticated
- `404 Not Found` - No progress record exists

**Business Logic**:
1. Extract user_id from JWT token
2. Call `PlaybackProgressService.delete_progress(user_id, episode_id)`
3. Return 204 (no content) or 404

**Use Case**: User wants to restart an episode from the beginning.

---

#### Endpoint 4: Get Listening History

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/playback/history` |
| **Frontend URL** | `/api/v1/playback/history` |
| **Authentication** | Required (JWT token) |
| **Authorization** | Any authenticated user (user can only see their own history) |

**Query Parameters**:
- `limit` (integer, optional, default: 20, max: 100)
- `offset` (integer, optional, default: 0)
- `includeCompleted` (boolean, optional, default: true)
- `podcastId` (integer, optional) - filter by podcast

**Response Schema (Success - 200 OK)**:
```json
{
  "total": 42,
  "limit": 20,
  "offset": 0,
  "history": [
    {
      "historyId": 789,
      "userId": 1,
      "episodeId": 123,
      "podcastId": 10,
      "episodeTitle": "Episode 5: AI Breakthrough",
      "podcastTitle": "Tech News Daily",
      "lastPlayedAt": "2025-11-09T14:30:00Z",
      "listenCount": 3,
      "totalListenTimeSeconds": 540,
      "completionPercentage": 45,
      "isCompleted": false,
      "isFavorite": false
    },
    {
      "historyId": 790,
      "episodeId": 122,
      "podcastId": 10,
      "episodeTitle": "Episode 4: Climate Tech",
      "podcastTitle": "Tech News Daily",
      "lastPlayedAt": "2025-11-08T10:15:00Z",
      "listenCount": 1,
      "totalListenTimeSeconds": 1200,
      "completionPercentage": 100,
      "isCompleted": true,
      "isFavorite": true
    }
  ]
}
```

**Status Codes**:
- `200 OK` - History retrieved successfully
- `401 Unauthorized` - Not authenticated
- `400 Bad Request` - Invalid query parameters (limit > 100, offset < 0)

**Business Logic**:
1. Extract user_id from JWT token
2. Validate query parameters
3. Call `PlaybackHistoryService.get_user_history(user_id, limit, offset, include_completed)`
4. Join with episodes and podcasts tables to get titles
5. Return paginated history with episode/podcast metadata

---

#### Endpoint 5: Mark Episode as Completed

| Attribute | Value |
|-----------|-------|
| **Method** | PATCH |
| **Backend URL** | `/api/v1/playback/history/{episode_id}/complete` |
| **Frontend URL** | `/api/v1/playback/history/{episode_id}/complete` |
| **Authentication** | Required (JWT token) |
| **Authorization** | Any authenticated user (user can only mark their own episodes) |

**Request Parameters**:
- Path: `episode_id` (integer)

**Response Schema (Success - 200 OK)**:
```json
{
  "historyId": 789,
  "userId": 1,
  "episodeId": 123,
  "isCompleted": true,
  "completionPercentage": 100
}
```

**Status Codes**:
- `200 OK` - Episode marked as completed
- `401 Unauthorized` - Not authenticated
- `404 Not Found` - No history record exists (user never played this episode)

**Business Logic**:
1. Extract user_id from JWT token
2. Call `PlaybackHistoryService.mark_as_completed(user_id, episode_id)`
3. Return updated history record

**Use Case**: User manually marks episode as completed.

---

#### Endpoint 6: Toggle Favorite

| Attribute | Value |
|-----------|-------|
| **Method** | PATCH |
| **Backend URL** | `/api/v1/playback/history/{episode_id}/favorite` |
| **Frontend URL** | `/api/v1/playback/history/{episode_id}/favorite` |
| **Authentication** | Required (JWT token) |
| **Authorization** | Any authenticated user (user can only favorite their own episodes) |

**Request Parameters**:
- Path: `episode_id` (integer)

**Response Schema (Success - 200 OK)**:
```json
{
  "historyId": 789,
  "userId": 1,
  "episodeId": 123,
  "isFavorite": true
}
```

**Status Codes**:
- `200 OK` - Favorite status toggled
- `401 Unauthorized` - Not authenticated
- `404 Not Found` - No history record exists (user never played this episode)

**Business Logic**:
1. Extract user_id from JWT token
2. Call `PlaybackHistoryService.toggle_favorite(user_id, episode_id)`
3. Return updated history record

**Use Case**: User marks/unmarks episode as favorite.

---

#### Endpoint 7: Get Recent In-Progress Episodes

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/playback/continue-listening` |
| **Frontend URL** | `/api/v1/playback/continue-listening` |
| **Authentication** | Required (JWT token) |
| **Authorization** | Any authenticated user |

**Query Parameters**:
- `limit` (integer, optional, default: 5, max: 10)

**Response Schema (Success - 200 OK)**:
```json
{
  "episodes": [
    {
      "historyId": 789,
      "episodeId": 123,
      "podcastId": 10,
      "episodeTitle": "Episode 5: AI Breakthrough",
      "podcastTitle": "Tech News Daily",
      "coverImage": "https://...",
      "lastPlayedAt": "2025-11-09T14:30:00Z",
      "completionPercentage": 45,
      "currentPositionSeconds": 540,
      "episodeDurationSeconds": 1200
    }
  ]
}
```

**Status Codes**:
- `200 OK` - Episodes retrieved successfully
- `401 Unauthorized` - Not authenticated

**Business Logic**:
1. Extract user_id from JWT token
2. Query playback_history WHERE is_completed = FALSE (use partial index)
3. JOIN with playback_progress to get current position
4. JOIN with episodes and podcasts for metadata
5. ORDER BY last_played_at DESC
6. LIMIT to requested count
7. Return episode list with resume metadata

**Use Case**: "Continue listening" widget on dashboard.

---

#### Endpoint 8: Get Playback Statistics

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/playback/stats` |
| **Frontend URL** | `/api/v1/playback/stats` |
| **Authentication** | Required (JWT token) |
| **Authorization** | Any authenticated user |

**Response Schema (Success - 200 OK)**:
```json
{
  "totalEpisodesPlayed": 42,
  "totalListenTimeHours": 12.5,
  "episodesCompleted": 30,
  "episodesInProgress": 12,
  "favoriteEpisodes": 5,
  "mostPlayedPodcast": {
    "podcastId": 10,
    "podcastTitle": "Tech News Daily",
    "episodeCount": 15
  }
}
```

**Status Codes**:
- `200 OK` - Statistics retrieved successfully
- `401 Unauthorized` - Not authenticated

**Business Logic**:
1. Extract user_id from JWT token
2. Aggregate queries on playback_history:
   - COUNT(*) for total episodes
   - SUM(total_listen_time_seconds) / 3600 for total hours
   - COUNT(*) WHERE is_completed = TRUE
   - COUNT(*) WHERE is_completed = FALSE
   - COUNT(*) WHERE is_favorite = TRUE
   - GROUP BY podcast_id ORDER BY COUNT DESC LIMIT 1 for most played
3. Return aggregated statistics

**Use Case**: User profile page, analytics dashboard.

---

### 3.2 Frontend/Backend URL Alignment Verification

**Verification Checklist**:
- [x] Backend URLs match frontend URLs exactly
- [x] Path parameters consistent (`{episode_id}`)
- [x] Query parameters documented
- [x] Request/response schemas match on both sides

**URL Comparison Table**:
| Backend URL | Frontend URL | Match? |
|-------------|--------------|--------|
| POST /api/v1/playback/progress | /api/v1/playback/progress | ✅ |
| GET /api/v1/playback/progress/{episode_id} | /api/v1/playback/progress/{episode_id} | ✅ |
| DELETE /api/v1/playback/progress/{episode_id} | /api/v1/playback/progress/{episode_id} | ✅ |
| GET /api/v1/playback/history | /api/v1/playback/history | ✅ |
| PATCH /api/v1/playback/history/{episode_id}/complete | /api/v1/playback/history/{episode_id}/complete | ✅ |
| PATCH /api/v1/playback/history/{episode_id}/favorite | /api/v1/playback/history/{episode_id}/favorite | ✅ |
| GET /api/v1/playback/continue-listening | /api/v1/playback/continue-listening | ✅ |
| GET /api/v1/playback/stats | /api/v1/playback/stats | ✅ |

---

### 3.3 docs/api-design.md Update

**Sections to Update**:
- [x] Endpoint list (add 8 new playback endpoints)
- [x] Endpoint documentation (full details for each endpoint)
- [x] Request/response examples
- [x] Error response documentation
- [x] Authentication/authorization requirements

**Documentation Snippet** (copy this into api-design.md):
```markdown
### Playback Tracking Endpoints

#### POST /api/v1/playback/progress

**Description**: Record playback progress (position + completion percentage). Call every 30 seconds during playback.

**Authentication**: Required (JWT token)

**Authorization**: User can only update their own progress

**Request Body**:
```json
{
  "episodeId": 123,
  "currentPositionSeconds": 180,
  "episodeDurationSeconds": 1200,
  "completionPercentage": 15,
  "listenTimeSeconds": 60,
  "device": "web"
}
```

**Response (200 OK)**:
```json
{
  "progressId": 456,
  "userId": 1,
  "episodeId": 123,
  "currentPositionSeconds": 180,
  "episodeDurationSeconds": 1200,
  "lastUpdatedAt": "2025-11-09T14:30:00Z",
  "lastDevice": "web"
}
```

**Errors**:
- 400: Invalid input (negative position, completion > 100)
- 401: Not authenticated
- 404: Episode not found

---

#### GET /api/v1/playback/progress/{episode_id}

**Description**: Get resume position for episode

**Authentication**: Required (JWT token)

**Authorization**: User can only get their own progress

**Response (200 OK)**:
```json
{
  "progressId": 456,
  "userId": 1,
  "episodeId": 123,
  "currentPositionSeconds": 180,
  "episodeDurationSeconds": 1200,
  "lastUpdatedAt": "2025-11-09T14:30:00Z",
  "lastDevice": "web"
}
```

**Errors**:
- 401: Not authenticated
- 404: No progress found

---

[... continue for all 8 endpoints ...]
```

---

## 4. Seed Data / Configuration

### Seed Data Required
- [ ] **NO** - No seed data required

**Justification**: Playback tracking data is user-generated. No seed data needed.

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Not Applicable** - API endpoints are integration-tested. Unit tests were completed in Part 1 (services).

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/test_playback_api.py`

**Test Cases Required** (40+ tests):

#### Record Progress Tests (8 tests)
```python
def test_record_progress_creates_new_progress()
def test_record_progress_updates_existing_progress()
def test_record_progress_requires_authentication()
def test_record_progress_validates_episode_id()
def test_record_progress_validates_position_not_negative()
def test_record_progress_validates_completion_percentage_range()
def test_record_progress_updates_history_entry()
def test_record_progress_returns_progress_record()
```

#### Get Resume Position Tests (5 tests)
```python
def test_get_resume_position_returns_saved_position()
def test_get_resume_position_requires_authentication()
def test_get_resume_position_returns_404_if_not_exists()
def test_get_resume_position_returns_only_user_own_progress()
def test_get_resume_position_valid_episode_id()
```

#### Delete Progress Tests (4 tests)
```python
def test_delete_progress_removes_record()
def test_delete_progress_requires_authentication()
def test_delete_progress_returns_404_if_not_exists()
def test_delete_progress_returns_204_on_success()
```

#### Get History Tests (10 tests)
```python
def test_get_history_returns_user_episodes()
def test_get_history_pagination_works()
def test_get_history_requires_authentication()
def test_get_history_includes_episode_metadata()
def test_get_history_includes_podcast_metadata()
def test_get_history_filter_by_completed()
def test_get_history_filter_by_podcast_id()
def test_get_history_ordered_by_last_played_desc()
def test_get_history_respects_limit()
def test_get_history_respects_offset()
```

#### Mark Completed Tests (4 tests)
```python
def test_mark_completed_sets_completion_to_100()
def test_mark_completed_requires_authentication()
def test_mark_completed_returns_404_if_no_history()
def test_mark_completed_returns_updated_record()
```

#### Toggle Favorite Tests (4 tests)
```python
def test_toggle_favorite_marks_as_favorite()
def test_toggle_favorite_unmarks_if_already_favorite()
def test_toggle_favorite_requires_authentication()
def test_toggle_favorite_returns_404_if_no_history()
```

#### Continue Listening Tests (5 tests)
```python
def test_continue_listening_returns_incomplete_episodes()
def test_continue_listening_includes_resume_position()
def test_continue_listening_requires_authentication()
def test_continue_listening_respects_limit()
def test_continue_listening_ordered_by_last_played()
```

#### Statistics Tests (5 tests)
```python
def test_stats_returns_total_episodes()
def test_stats_returns_total_listen_time()
def test_stats_returns_completed_count()
def test_stats_returns_most_played_podcast()
def test_stats_requires_authentication()
```

---

### 5.3 Frontend Tests (if applicable)
**Not applicable** - Part 2 has no frontend components (handled in Part 3).

---

### 5.4 E2E Tests (if applicable)
**Not applicable** - Part 2 has no user-facing features (handled in Part 3).

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: YES (all endpoints require JWT token)
- [x] **Authorization Required**: User can only access their own data
- [x] **Input Validation**: All inputs validated via Pydantic schemas
- [x] **Output Sanitization**: Not applicable (JSON responses, no HTML)

---

### 6.1 Input Validation

**Pydantic Schema Validation**:
| Field | Validation Rules |
|-------|------------------|
| episodeId | Must be positive integer, must exist in episodes table |
| currentPositionSeconds | Must be >= 0 |
| episodeDurationSeconds | Must be >= 0 (if provided) |
| completionPercentage | Must be 0-100 |
| listenTimeSeconds | Must be >= 0 |
| limit | Must be 1-100 |
| offset | Must be >= 0 |

**Validation Implementation**:
```python
from pydantic import BaseModel, Field, validator

class PlaybackProgressRequest(BaseModel):
    episode_id: int = Field(..., gt=0, alias="episodeId")
    current_position_seconds: int = Field(..., ge=0, alias="currentPositionSeconds")
    episode_duration_seconds: int | None = Field(None, ge=0, alias="episodeDurationSeconds")
    completion_percentage: int = Field(..., ge=0, le=100, alias="completionPercentage")
    listen_time_seconds: int = Field(..., ge=0, alias="listenTimeSeconds")
    device: str | None = Field(None, max_length=100)

    @validator('current_position_seconds')
    def position_not_exceed_duration(cls, v, values):
        if 'episode_duration_seconds' in values and values['episode_duration_seconds']:
            if v > values['episode_duration_seconds']:
                raise ValueError("Position cannot exceed duration")
        return v
```

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use SQLAlchemy ORM (service layer)
- [x] **XSS Prevention**: Not applicable (JSON API, no HTML output)
- [x] **CSRF Prevention**: Not applicable (stateless API with JWT)
- [x] **Authentication**: JWT tokens validated on all endpoints (FastAPI Depends)
- [x] **Authorization**: User ID from JWT used to filter data (user-scoped queries)
- [x] **Secrets Management**: No secrets required
- [x] **Rate Limiting**: F022 rate limiting applies (100 req/min for authenticated users)
- [x] **HTTPS Only**: Enforced at infrastructure level

**Authorization Pattern**:
```python
from fastapi import Depends
from app.auth.dependencies import get_current_user
from app.models.user import User

@router.post("/playback/progress")
async def record_progress(
    request: PlaybackProgressRequest,
    current_user: User = Depends(get_current_user),  # Authentication
    db: AsyncSession = Depends(get_db)
):
    # Authorization: user_id from JWT token
    user_id = current_user.user_id

    # User can only update their own progress
    service = PlaybackProgressService(db)
    progress = await service.update_progress(
        user_id=user_id,  # From JWT, not from request body
        episode_id=request.episode_id,
        current_position_seconds=request.current_position_seconds,
        # ...
    )
    return progress
```

---

### 6.3 Security Scanning

**Tools to Run**:
- [x] `bandit -r backend/` (Python security scanner)
- [ ] `npm audit` (Not applicable - no frontend code in Part 2)
- [x] Manual review of authentication/authorization logic

**Expected Result**: No HIGH or CRITICAL severity issues

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| API Response Time (p95) | < 200ms | API monitoring |
| GET /playback/history (p95) | < 300ms | API monitoring |
| Database Query Time | < 50ms | Query EXPLAIN |
| Throughput | > 100 req/s | Load testing |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] Use indexes from Part 1 (user_id, episode_id, last_played_at)
- [x] Pagination implemented for history endpoint
- [x] JOIN with episodes and podcasts for metadata (single query, no N+1)
- [x] Partial index used for "continue listening" query (incomplete episodes)

**Example Optimized Query** (GET /playback/history):
```sql
-- Single query with joins for history retrieval
SELECT
    ph.history_id,
    ph.user_id,
    ph.episode_id,
    ph.podcast_id,
    ph.last_played_at,
    ph.listen_count,
    ph.total_listen_time_seconds,
    ph.completion_percentage,
    ph.is_completed,
    ph.is_favorite,
    e.title as episode_title,
    e.audio_duration_seconds,
    p.title as podcast_title,
    p.cover_image
FROM playback_history ph
JOIN episodes e ON e.episode_id = ph.episode_id
JOIN podcasts p ON p.podcast_id = ph.podcast_id
WHERE ph.user_id = :user_id
  AND (:include_completed = TRUE OR ph.is_completed = FALSE)
  AND (:podcast_id IS NULL OR ph.podcast_id = :podcast_id)
ORDER BY ph.last_played_at DESC
LIMIT :limit OFFSET :offset;

-- Uses index: idx_playback_history_last_played (user_id, last_played_at DESC)
```

---

### 7.2 Caching Strategy

**Caching Needed**: [x] Yes [ ] No

**Cache Implementation**:
| Data | Cache Type | TTL | Invalidation Strategy |
|------|------------|-----|----------------------|
| Recent history (GET /history) | Redis | 1 min | On progress update (POST /progress) |
| Resume position (GET /progress/{id}) | In-memory (app) | 30 sec | On progress update |
| Statistics (GET /stats) | Redis | 5 min | On progress update |
| Continue listening (GET /continue-listening) | Redis | 1 min | On progress update |

**Cache Key Pattern**:
```python
cache_key_history = f"playback:history:{user_id}:{include_completed}:{podcast_id}:{limit}:{offset}"
cache_key_progress = f"playback:progress:{user_id}:{episode_id}"
cache_key_stats = f"playback:stats:{user_id}"
```

**Cache Invalidation**:
```python
async def record_progress(...):
    # Update database
    progress = await service.update_progress(...)

    # Invalidate caches
    await cache.delete(f"playback:history:{user_id}:*")
    await cache.delete(f"playback:progress:{user_id}:{episode_id}")
    await cache.delete(f"playback:stats:{user_id}")
    await cache.delete(f"playback:continue-listening:{user_id}")

    return progress
```

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:
- `backend/app/api/v1/playback.py` - API endpoints (NEW)
- `backend/app/schemas/playback.py` - Pydantic schemas (NEW)
- `backend/tests/integration/test_playback_api.py` - Integration tests (NEW)

**Key Classes/Services**:

#### Pydantic Schemas
```python
# backend/app/schemas/playback.py
from pydantic import BaseModel, Field, validator
from datetime import datetime

class PlaybackProgressRequest(BaseModel):
    """Request schema for recording playback progress"""
    episode_id: int = Field(..., gt=0, alias="episodeId")
    current_position_seconds: int = Field(..., ge=0, alias="currentPositionSeconds")
    episode_duration_seconds: int | None = Field(None, ge=0, alias="episodeDurationSeconds")
    completion_percentage: int = Field(..., ge=0, le=100, alias="completionPercentage")
    listen_time_seconds: int = Field(..., ge=0, alias="listenTimeSeconds")
    device: str | None = Field(None, max_length=100)

    class Config:
        populate_by_name = True  # Allow both alias and field name

class PlaybackProgressResponse(BaseModel):
    """Response schema for playback progress"""
    progress_id: int = Field(..., alias="progressId")
    user_id: int = Field(..., alias="userId")
    episode_id: int = Field(..., alias="episodeId")
    current_position_seconds: int = Field(..., alias="currentPositionSeconds")
    episode_duration_seconds: int | None = Field(None, alias="episodeDurationSeconds")
    last_updated_at: datetime = Field(..., alias="lastUpdatedAt")
    last_device: str | None = Field(None, alias="lastDevice")

    class Config:
        from_attributes = True
        populate_by_name = True

class PlaybackHistoryResponse(BaseModel):
    """Response schema for playback history entry"""
    history_id: int = Field(..., alias="historyId")
    user_id: int = Field(..., alias="userId")
    episode_id: int = Field(..., alias="episodeId")
    podcast_id: int = Field(..., alias="podcastId")
    episode_title: str = Field(..., alias="episodeTitle")
    podcast_title: str = Field(..., alias="podcastTitle")
    last_played_at: datetime = Field(..., alias="lastPlayedAt")
    listen_count: int = Field(..., alias="listenCount")
    total_listen_time_seconds: int = Field(..., alias="totalListenTimeSeconds")
    completion_percentage: int = Field(..., alias="completionPercentage")
    is_completed: bool = Field(..., alias="isCompleted")
    is_favorite: bool = Field(..., alias="isFavorite")

    class Config:
        populate_by_name = True

class PlaybackHistoryListResponse(BaseModel):
    """Response schema for paginated history list"""
    total: int
    limit: int
    offset: int
    history: list[PlaybackHistoryResponse]

class ContinueListeningResponse(BaseModel):
    """Response schema for continue listening widget"""
    episodes: list[PlaybackHistoryResponse]

class PlaybackStatsResponse(BaseModel):
    """Response schema for playback statistics"""
    total_episodes_played: int = Field(..., alias="totalEpisodesPlayed")
    total_listen_time_hours: float = Field(..., alias="totalListenTimeHours")
    episodes_completed: int = Field(..., alias="episodesCompleted")
    episodes_in_progress: int = Field(..., alias="episodesInProgress")
    favorite_episodes: int = Field(..., alias="favoriteEpisodes")
    most_played_podcast: dict | None = Field(None, alias="mostPlayedPodcast")

    class Config:
        populate_by_name = True
```

#### API Router
```python
# backend/app/api/v1/playback.py
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.services.playback_history_service import PlaybackHistoryService
from app.services.playback_progress_service import PlaybackProgressService
from app.schemas.playback import (
    PlaybackProgressRequest,
    PlaybackProgressResponse,
    PlaybackHistoryListResponse,
    ContinueListeningResponse,
    PlaybackStatsResponse
)

router = APIRouter(tags=["playback"], prefix="/playback")

@router.post("/progress", response_model=PlaybackProgressResponse, status_code=status.HTTP_200_OK)
async def record_progress(
    request: PlaybackProgressRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Record playback progress (position + completion percentage)

    Call this endpoint every 30 seconds during playback to save user's position.
    This endpoint is idempotent - sending the same position multiple times is safe.
    """
    user_id = current_user.user_id
    podcast_id = request.podcast_id  # TODO: get from episode

    # Update progress
    progress_service = PlaybackProgressService(db)
    progress = await progress_service.update_progress(
        user_id=user_id,
        episode_id=request.episode_id,
        current_position_seconds=request.current_position_seconds,
        episode_duration_seconds=request.episode_duration_seconds,
        device=request.device
    )

    # Update history
    history_service = PlaybackHistoryService(db)
    await history_service.record_playback(
        user_id=user_id,
        episode_id=request.episode_id,
        podcast_id=podcast_id,
        listen_time_seconds=request.listen_time_seconds,
        completion_percentage=request.completion_percentage
    )

    return progress

@router.get("/progress/{episode_id}", response_model=PlaybackProgressResponse)
async def get_resume_position(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get resume position for episode"""
    user_id = current_user.user_id

    service = PlaybackProgressService(db)
    progress = await service.get_resume_position(user_id, episode_id)

    if not progress:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No playback progress found for this episode"
        )

    return progress

@router.delete("/progress/{episode_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_progress(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete progress (restart episode from beginning)"""
    user_id = current_user.user_id

    service = PlaybackProgressService(db)
    deleted = await service.delete_progress(user_id, episode_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No progress record found to delete"
        )

@router.get("/history", response_model=PlaybackHistoryListResponse)
async def get_history(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    include_completed: bool = Query(True, alias="includeCompleted"),
    podcast_id: int | None = Query(None, alias="podcastId"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get listening history with pagination"""
    user_id = current_user.user_id

    service = PlaybackHistoryService(db)
    history = await service.get_user_history(
        user_id=user_id,
        limit=limit,
        offset=offset,
        include_completed=include_completed,
        podcast_id=podcast_id
    )

    total = await service.get_user_history_count(user_id, include_completed, podcast_id)

    return PlaybackHistoryListResponse(
        total=total,
        limit=limit,
        offset=offset,
        history=history
    )

@router.patch("/history/{episode_id}/complete")
async def mark_completed(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Mark episode as completed"""
    user_id = current_user.user_id

    service = PlaybackHistoryService(db)
    history = await service.mark_as_completed(user_id, episode_id)

    return history

@router.patch("/history/{episode_id}/favorite")
async def toggle_favorite(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Toggle favorite status"""
    user_id = current_user.user_id

    service = PlaybackHistoryService(db)
    history = await service.toggle_favorite(user_id, episode_id)

    return history

@router.get("/continue-listening", response_model=ContinueListeningResponse)
async def get_continue_listening(
    limit: int = Query(5, ge=1, le=10),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get recent in-progress episodes for 'continue listening' widget"""
    user_id = current_user.user_id

    service = PlaybackHistoryService(db)
    episodes = await service.get_in_progress_episodes(user_id, limit)

    return ContinueListeningResponse(episodes=episodes)

@router.get("/stats", response_model=PlaybackStatsResponse)
async def get_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get playback statistics"""
    user_id = current_user.user_id

    service = PlaybackHistoryService(db)
    stats = await service.get_user_stats(user_id)

    return stats
```

---

### 8.2 Frontend Implementation
**Not applicable** - Part 2 has no frontend code (handled in Part 3).

---

### 8.3 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle:

**Phase 1: Pydantic Schemas (RED → GREEN → REFACTOR)**
1. RED: Write test for schema validation
2. GREEN: Create minimal schema
3. REFACTOR: Add validators, aliases (camelCase)

**Phase 2: API Endpoints (RED → GREEN → REFACTOR)**
1. RED: Write integration test for endpoint (should fail - endpoint doesn't exist)
2. GREEN: Implement minimal endpoint
3. REFACTOR: Add error handling, validation, documentation

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [ ] API endpoints cause production errors
- [ ] Performance degrades significantly (p95 > 500ms)
- [ ] Security vulnerability discovered
- [ ] Tests fail after deployment

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
# Revert commit
git revert <commit-sha>
git push origin claude/f031-playback-history-docs-011CUxyzSMWPMHthdarXhryZ
```

**Step 2: Verify Application**
```bash
# Check application health
pytest backend/tests/integration/

# Verify no broken references
rg "playback" backend/app/api/
```

**Note**: No database rollback needed (Part 2 doesn't modify database schema).

---

### 9.2 Rollback Testing

- [ ] Rollback procedure documented above
- [ ] Rollback tested in staging environment
- [ ] Application functions normally after rollback

---

## 10. Acceptance Criteria

All criteria must be met for Part 2 to be considered complete:

### Functional Criteria
- [ ] POST /api/v1/playback/progress records progress
- [ ] GET /api/v1/playback/progress/{episode_id} retrieves resume position
- [ ] DELETE /api/v1/playback/progress/{episode_id} deletes progress
- [ ] GET /api/v1/playback/history returns paginated history
- [ ] PATCH /api/v1/playback/history/{episode_id}/complete marks completed
- [ ] PATCH /api/v1/playback/history/{episode_id}/favorite toggles favorite
- [ ] GET /api/v1/playback/continue-listening returns incomplete episodes
- [ ] GET /api/v1/playback/stats returns aggregated statistics
- [ ] All endpoints require authentication (JWT token)
- [ ] All endpoints enforce authorization (user-scoped data)
- [ ] Error responses are clear and actionable

### Technical Criteria
- [ ] All endpoints return correct status codes
- [ ] Pydantic schemas validate input correctly
- [ ] Request/response schemas use camelCase (frontend convention)
- [ ] Endpoints handle errors gracefully (404, 400, 401)
- [ ] No console errors or warnings

### Testing Criteria
- [ ] All integration tests pass (40+ tests)
- [ ] Test coverage ≥ 85%
- [ ] Tests cover authentication/authorization
- [ ] Tests cover error cases
- [ ] Tests cover pagination

### Documentation Criteria
- [ ] docs/api-design.md updated with all 8 endpoints
- [ ] Request/response examples provided
- [ ] Authentication requirements documented

---

## 11. Definition of Done

All items must be checked before Part 2 is considered DONE:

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
- [ ] All 8 endpoints documented with examples
- [ ] Code comments added for complex logic
- [ ] Docstrings added for all endpoint functions

### API Alignment ✅
- [ ] Backend endpoints match frontend calls (verified)
- [ ] `docs/api-design.md` documents all endpoints
- [ ] Request/response schemas match
- [ ] camelCase used in JSON (frontend convention)

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Feature works in test environment
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met (p95 < 200ms)

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F031-Part2-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F031-Part2-review-prompt.md`
- **Agent Launch**: `docs/prompts/F031-Part2-agent-launch.md`
- **Part 1 (Dependency)**: `docs/design/F031-Part1-Database-Services.md` (MUST be complete)
- **Part 3 (Blocked)**: `docs/design/F031-Part3-Frontend-Integration.md` (depends on Part 2)

### Related Features
- **Depends On**: F031-Part1, F020 (API Integration)
- **Blocks**: F031-Part3
- **Related**: F022 (Rate Limiting), F024 (Mobile Responsive)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `claude/f031-playback-history-docs-011CUxyzSMWPMHthdarXhryZ`
- **Git Commits**: TBD

---

**Document End**
