# Design Document: F033-Part1 - Listen Later Queue (Backend)

**Feature ID**: F033-Part1
**Feature Name**: Listen Later Queue - Backend Implementation
**Priority**: HIGH
**Effort Estimate**: Medium (3-4 days)
**Dependencies**: None (can start immediately)
**Phase**: 2+ (Enhancement)
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Implement backend database schema, API endpoints, and business logic for a "Listen Later" queue feature, allowing users to save episodes they want to listen to soon (similar to YouTube's Watch Later playlist).

### 1.2 Problem Statement

**Current State**:
- Users can browse and play episodes immediately
- No way to bookmark episodes for later listening
- No queue management functionality
- Users must remember or search for episodes they want to hear

**Consequences Without Listen Later Queue**:
1. **Poor User Retention**: Users forget about interesting episodes
2. **Fragmented Experience**: No centralized place for curated content
3. **Missed Engagement**: Users don't return to episodes they discovered
4. **Manual Tracking**: Users resort to external tools (notes, bookmarks)

### 1.3 Goals

**Primary Goals**:
- Create database schema for listen later queue
- Implement API endpoints for queue management (add, remove, list, reorder)
- Enforce user authorization (users can only manage their own queue)
- Prevent duplicate entries (one episode per user in queue)
- Support queue ordering (users can reorder episodes)
- Track listened status (mark episodes as listened/unlistened)
- Achieve 85%+ test coverage
- Complete TDD implementation (tests first)

**Secondary Goals**:
- Pagination support for large queues (100+ episodes)
- Timestamp tracking (when added, when listened)
- Queue statistics (total count, unlistened count)
- Soft delete support (archive instead of hard delete)

### 1.4 Non-Goals

- **Frontend UI** (covered in Part 2)
- **Audio playback integration** (handled by existing player, Part 2)
- **Sharing queues** between users (future enhancement)
- **Queue templates** or presets (future enhancement)
- **Playlist vs Queue distinction** (single queue per user for MVP)

### 1.5 Success Criteria

✅ `listen_later_queue` table created with proper indexes
✅ 5 API endpoints implemented and documented
✅ User can add episode to queue (no duplicates)
✅ User can remove episode from queue
✅ User can list their queue with pagination
✅ User can reorder episodes in queue
✅ User can mark episodes as listened
✅ Authorization enforced (users only see their own queue)
✅ 85%+ test coverage (unit + integration tests)
✅ All tests pass (pytest)
✅ API documented in `docs/api-design.md`
✅ Database documented in `docs/db_datamodel.md`
✅ Alembic migration created and tested (upgrade + downgrade)

---

## 2. Database Changes

### 2.1 New Tables

#### Table: `listen_later_queue`

**Purpose**: Store user's listen later queue with ordering and listened status

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| queue_id | INTEGER (PK) | NO | auto | Primary key |
| user_id | INTEGER (FK) | NO | - | Foreign key to users (owner) |
| episode_id | INTEGER (FK) | NO | - | Foreign key to episodes |
| position | INTEGER | NO | - | Order position in queue (0-based) |
| is_listened | BOOLEAN | NO | false | Whether episode has been listened to |
| added_date | TIMESTAMP WITH TIME ZONE | NO | now() | When added to queue |
| listened_date | TIMESTAMP WITH TIME ZONE | YES | NULL | When marked as listened |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Record creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- PRIMARY KEY: `pk_listen_later_queue` on (queue_id)
- INDEX: `idx_listen_later_user_id` on (user_id)
- INDEX: `idx_listen_later_user_position` on (user_id, position)
- INDEX: `idx_listen_later_episode_id` on (episode_id)
- UNIQUE: `uq_listen_later_user_episode` on (user_id, episode_id)

**Constraints**:
- CHECK: `ck_listen_later_position` - position >= 0
- TRIGGER: `update_listen_later_updated_at` - Auto-update updated_at on UPDATE

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE
- episode_id → episodes(episode_id) ON DELETE CASCADE

**Notes**:
- Position is 0-based (first item = 0, second = 1, etc.)
- When user reorders queue, positions are updated atomically
- When episode is deleted, queue entry is automatically removed (CASCADE)
- When user is deleted, all their queue entries are removed (CASCADE)

### 2.2 Modified Tables

**No existing table modifications required.**

### 2.3 Seed Data

**No seed data required.**

This is a user-generated data table (populated by user actions).

### 2.4 Migration Required

**Yes** - Alembic migration required.

**Migration File**: `backend/alembic/versions/2025_11_09_HHMM_f033_part1_listen_later_queue.py`

**Migration Tasks**:
1. Create `listen_later_queue` table with all fields
2. Create all indexes (pk, foreign keys, unique constraint)
3. Create `update_listen_later_updated_at` trigger
4. Test upgrade (apply migration)
5. Test downgrade (rollback migration)

**Downgrade Strategy**:
```sql
-- Drop trigger first
DROP TRIGGER IF EXISTS update_listen_later_updated_at ON listen_later_queue;

-- Drop table (CASCADE will drop dependent objects)
DROP TABLE IF EXISTS listen_later_queue CASCADE;
```

---

## 3. API Changes

### 3.1 New Endpoints

#### 3.1.1 Add Episode to Listen Later Queue

**POST** `/api/v1/listen-later`

Add an episode to the authenticated user's listen later queue.

**Authentication**: Required (JWT Bearer token)

**Request Body**:
```json
{
  "episode_id": 101
}
```

**Request Schema**: `ListenLaterAddRequest`
```python
class ListenLaterAddRequest(BaseModel):
    episode_id: int = Field(..., gt=0, description="Episode ID to add")
```

**Response** (201 Created):
```json
{
  "queue_id": 1,
  "user_id": 123,
  "episode_id": 101,
  "position": 0,
  "is_listened": false,
  "added_date": "2025-11-09T10:00:00Z",
  "episode": {
    "episode_id": 101,
    "title": "Tech News - November 9, 2025",
    "podcast_id": 1,
    "podcast_title": "Tech Daily",
    "duration_seconds": 1800,
    "audio_url": "https://cdn.podforger.com/episodes/101.mp3"
  }
}
```

**Error Responses**:
- `400 Bad Request` - Invalid episode_id format
- `401 Unauthorized` - Missing or invalid JWT token
- `404 Not Found` - Episode does not exist
- `409 Conflict` - Episode already in queue
- `422 Unprocessable Entity` - Validation error

**Business Logic**:
1. Verify episode exists and is accessible
2. Check if episode already in user's queue (reject with 409 if duplicate)
3. Calculate position (max(position) + 1 or 0 if queue empty)
4. Insert into `listen_later_queue`
5. Return queue entry with episode details

---

#### 3.1.2 Remove Episode from Listen Later Queue

**DELETE** `/api/v1/listen-later/{episode_id}`

Remove an episode from the authenticated user's listen later queue.

**Authentication**: Required (JWT Bearer token)

**Path Parameters**:
- `episode_id` (integer, required): Episode ID to remove

**Response** (204 No Content):
(Empty body)

**Error Responses**:
- `401 Unauthorized` - Missing or invalid JWT token
- `404 Not Found` - Episode not in user's queue

**Business Logic**:
1. Find queue entry for (user_id, episode_id)
2. Delete entry
3. Reorder remaining items (shift positions down to fill gap)
4. Return 204 No Content

**Position Reordering Example**:
```
Before delete (episode_id=102):
  position 0: episode_id=101
  position 1: episode_id=102  <- DELETE THIS
  position 2: episode_id=103

After delete:
  position 0: episode_id=101
  position 1: episode_id=103  <- position shifted from 2 to 1
```

---

#### 3.1.3 List Listen Later Queue

**GET** `/api/v1/listen-later`

Retrieve the authenticated user's listen later queue with pagination.

**Authentication**: Required (JWT Bearer token)

**Query Parameters**:
- `limit` (integer, optional): Items per page (default: 20, max: 100)
- `offset` (integer, optional): Pagination offset (default: 0)
- `show_listened` (boolean, optional): Include listened episodes (default: false)

**Response** (200 OK):
```json
{
  "items": [
    {
      "queue_id": 1,
      "user_id": 123,
      "episode_id": 101,
      "position": 0,
      "is_listened": false,
      "added_date": "2025-11-09T10:00:00Z",
      "listened_date": null,
      "episode": {
        "episode_id": 101,
        "title": "Tech News - November 9, 2025",
        "podcast_id": 1,
        "podcast_title": "Tech Daily",
        "duration_seconds": 1800,
        "audio_url": "https://cdn.podforger.com/episodes/101.mp3",
        "status": "completed"
      }
    }
  ],
  "total": 5,
  "unlistened_count": 3,
  "limit": 20,
  "offset": 0
}
```

**Response Schema**: `ListenLaterListResponse`

**Error Responses**:
- `401 Unauthorized` - Missing or invalid JWT token
- `422 Unprocessable Entity` - Invalid query parameters

**Business Logic**:
1. Query `listen_later_queue` for user_id
2. Filter by `is_listened` if `show_listened=false`
3. Order by `position ASC`
4. Apply pagination (limit, offset)
5. Join with `episodes` and `podcasts` tables for metadata
6. Calculate `total` and `unlistened_count`

---

#### 3.1.4 Reorder Listen Later Queue

**PATCH** `/api/v1/listen-later/reorder`

Reorder episodes in the authenticated user's listen later queue.

**Authentication**: Required (JWT Bearer token)

**Request Body**:
```json
{
  "episode_order": [103, 101, 102]
}
```

**Request Schema**: `ListenLaterReorderRequest`
```python
class ListenLaterReorderRequest(BaseModel):
    episode_order: List[int] = Field(
        ...,
        min_items=1,
        description="Ordered list of episode IDs (first = position 0)"
    )
```

**Response** (200 OK):
```json
{
  "message": "Queue reordered successfully",
  "updated_count": 3
}
```

**Error Responses**:
- `400 Bad Request` - Episode IDs don't match user's queue
- `401 Unauthorized` - Missing or invalid JWT token
- `422 Unprocessable Entity` - Validation error

**Business Logic**:
1. Fetch all user's queue entries
2. Validate that `episode_order` matches exactly (same episode IDs, no duplicates)
3. Update positions based on order (first = 0, second = 1, etc.)
4. Use database transaction for atomicity
5. Return success message

**Validation Rules**:
- All episode IDs in request must exist in user's queue
- No duplicate episode IDs in request
- No missing episodes (all queue episodes must be in request)

---

#### 3.1.5 Mark Episode as Listened

**PATCH** `/api/v1/listen-later/{episode_id}/mark-listened`

Mark an episode in the listen later queue as listened or unlistened.

**Authentication**: Required (JWT Bearer token)

**Path Parameters**:
- `episode_id` (integer, required): Episode ID to mark

**Request Body**:
```json
{
  "is_listened": true
}
```

**Request Schema**: `ListenLaterMarkListenedRequest`
```python
class ListenLaterMarkListenedRequest(BaseModel):
    is_listened: bool = Field(..., description="Listened status")
```

**Response** (200 OK):
```json
{
  "queue_id": 1,
  "episode_id": 101,
  "is_listened": true,
  "listened_date": "2025-11-09T11:30:00Z"
}
```

**Error Responses**:
- `401 Unauthorized` - Missing or invalid JWT token
- `404 Not Found` - Episode not in user's queue
- `422 Unprocessable Entity` - Validation error

**Business Logic**:
1. Find queue entry for (user_id, episode_id)
2. Update `is_listened` field
3. If `is_listened=true`, set `listened_date=now()`
4. If `is_listened=false`, set `listened_date=NULL`
5. Return updated queue entry

---

### 3.2 Modified Endpoints

**No existing endpoint modifications required.**

All listen later functionality is accessed via new dedicated endpoints.

---

## 4. Service Layer

### 4.1 New Service: `ListenLaterService`

**Location**: `backend/app/services/listen_later_service.py`

**Dependencies**:
- SQLAlchemy AsyncSession
- `listen_later_queue` model
- `episodes` model
- `podcasts` model

**Methods**:

#### 4.1.1 `add_to_queue(user_id, episode_id) -> ListenLaterQueue`

Add episode to user's queue.

**Logic**:
```python
async def add_to_queue(
    self,
    user_id: int,
    episode_id: int
) -> ListenLaterQueue:
    """Add episode to user's listen later queue."""
    # 1. Verify episode exists
    episode = await self.db.get(Episode, episode_id)
    if not episode:
        raise HTTPException(404, "Episode not found")

    # 2. Check if already in queue
    existing = await self.db.execute(
        select(ListenLaterQueue)
        .where(
            ListenLaterQueue.user_id == user_id,
            ListenLaterQueue.episode_id == episode_id
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(409, "Episode already in queue")

    # 3. Calculate next position
    max_position = await self.db.execute(
        select(func.max(ListenLaterQueue.position))
        .where(ListenLaterQueue.user_id == user_id)
    )
    next_position = (max_position.scalar() or -1) + 1

    # 4. Create queue entry
    queue_entry = ListenLaterQueue(
        user_id=user_id,
        episode_id=episode_id,
        position=next_position,
        is_listened=False
    )
    self.db.add(queue_entry)
    await self.db.commit()
    await self.db.refresh(queue_entry)

    return queue_entry
```

**Tests**:
- Add episode successfully
- Reject duplicate episode (409)
- Reject non-existent episode (404)
- Verify position calculation (first=0, second=1, etc.)
- Verify database state after add

---

#### 4.1.2 `remove_from_queue(user_id, episode_id) -> None`

Remove episode from user's queue and reorder positions.

**Logic**:
```python
async def remove_from_queue(
    self,
    user_id: int,
    episode_id: int
) -> None:
    """Remove episode from queue and reorder."""
    # 1. Find and delete entry
    result = await self.db.execute(
        delete(ListenLaterQueue)
        .where(
            ListenLaterQueue.user_id == user_id,
            ListenLaterQueue.episode_id == episode_id
        )
        .returning(ListenLaterQueue.position)
    )
    deleted_position = result.scalar_one_or_none()

    if deleted_position is None:
        raise HTTPException(404, "Episode not in queue")

    # 2. Shift positions down to fill gap
    await self.db.execute(
        update(ListenLaterQueue)
        .where(
            ListenLaterQueue.user_id == user_id,
            ListenLaterQueue.position > deleted_position
        )
        .values(position=ListenLaterQueue.position - 1)
    )

    await self.db.commit()
```

**Tests**:
- Remove episode successfully
- Reject non-existent episode (404)
- Verify positions shift correctly after removal
- Remove from middle of queue (positions reorder)
- Remove from end of queue (no reordering needed)

---

#### 4.1.3 `get_queue(user_id, limit, offset, show_listened) -> (List[dict], int, int)`

Get user's queue with pagination and metadata.

**Returns**: `(items, total, unlistened_count)`

**Logic**:
```python
async def get_queue(
    self,
    user_id: int,
    limit: int = 20,
    offset: int = 0,
    show_listened: bool = False
) -> Tuple[List[dict], int, int]:
    """Get user's listen later queue."""
    # 1. Build base query
    query = (
        select(ListenLaterQueue, Episode, Podcast)
        .join(Episode, ListenLaterQueue.episode_id == Episode.episode_id)
        .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
        .where(ListenLaterQueue.user_id == user_id)
        .order_by(ListenLaterQueue.position.asc())
    )

    # 2. Filter by listened status
    if not show_listened:
        query = query.where(ListenLaterQueue.is_listened == False)

    # 3. Get total count
    total_query = select(func.count()).select_from(query.subquery())
    total = await self.db.scalar(total_query)

    # 4. Get unlistened count
    unlistened = await self.db.scalar(
        select(func.count())
        .select_from(ListenLaterQueue)
        .where(
            ListenLaterQueue.user_id == user_id,
            ListenLaterQueue.is_listened == False
        )
    )

    # 5. Apply pagination and fetch
    query = query.limit(limit).offset(offset)
    result = await self.db.execute(query)

    # 6. Format response
    items = []
    for queue_entry, episode, podcast in result:
        items.append({
            "queue_id": queue_entry.queue_id,
            "user_id": queue_entry.user_id,
            "episode_id": queue_entry.episode_id,
            "position": queue_entry.position,
            "is_listened": queue_entry.is_listened,
            "added_date": queue_entry.added_date,
            "listened_date": queue_entry.listened_date,
            "episode": {
                "episode_id": episode.episode_id,
                "title": episode.title,
                "podcast_id": episode.podcast_id,
                "podcast_title": podcast.title,
                "duration_seconds": episode.audio_duration_seconds,
                "audio_url": episode.audio_file_path,
                "status": episode.status
            }
        })

    return items, total, unlistened
```

**Tests**:
- Get queue with items
- Get empty queue
- Pagination works correctly (limit, offset)
- Filter by listened status (show_listened=false excludes listened)
- Verify total and unlistened counts
- Verify sorting by position (ascending)

---

#### 4.1.4 `reorder_queue(user_id, episode_order) -> int`

Reorder episodes in user's queue.

**Returns**: Number of updated entries

**Logic**:
```python
async def reorder_queue(
    self,
    user_id: int,
    episode_order: List[int]
) -> int:
    """Reorder user's queue."""
    # 1. Fetch all user's queue entries
    result = await self.db.execute(
        select(ListenLaterQueue)
        .where(ListenLaterQueue.user_id == user_id)
    )
    queue_entries = {e.episode_id: e for e in result.scalars()}

    # 2. Validate episode_order matches queue
    queue_episode_ids = set(queue_entries.keys())
    order_episode_ids = set(episode_order)

    if queue_episode_ids != order_episode_ids:
        raise HTTPException(
            400,
            "Episode order does not match queue entries"
        )

    # 3. Update positions
    updated_count = 0
    for new_position, episode_id in enumerate(episode_order):
        queue_entry = queue_entries[episode_id]
        if queue_entry.position != new_position:
            queue_entry.position = new_position
            updated_count += 1

    await self.db.commit()
    return updated_count
```

**Tests**:
- Reorder queue successfully
- Reject mismatched episode IDs (400)
- Reject duplicate episode IDs (400)
- Reject missing episodes (400)
- Verify positions updated correctly
- No-op if order unchanged

---

#### 4.1.5 `mark_listened(user_id, episode_id, is_listened) -> ListenLaterQueue`

Mark episode as listened/unlistened.

**Logic**:
```python
async def mark_listened(
    self,
    user_id: int,
    episode_id: int,
    is_listened: bool
) -> ListenLaterQueue:
    """Mark episode as listened or unlistened."""
    # 1. Find queue entry
    result = await self.db.execute(
        select(ListenLaterQueue)
        .where(
            ListenLaterQueue.user_id == user_id,
            ListenLaterQueue.episode_id == episode_id
        )
    )
    queue_entry = result.scalar_one_or_none()

    if not queue_entry:
        raise HTTPException(404, "Episode not in queue")

    # 2. Update listened status
    queue_entry.is_listened = is_listened
    queue_entry.listened_date = (
        datetime.utcnow() if is_listened else None
    )

    await self.db.commit()
    await self.db.refresh(queue_entry)

    return queue_entry
```

**Tests**:
- Mark as listened (sets listened_date)
- Mark as unlistened (clears listened_date)
- Toggle status multiple times
- Reject non-existent episode (404)
- Verify timestamps

---

## 5. Security Considerations

### 5.1 Authentication

**Requirement**: All endpoints require JWT Bearer token authentication.

**Implementation**:
```python
from app.core.dependencies import get_current_user

@router.post("/listen-later")
async def add_to_listen_later(
    request: ListenLaterAddRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # current_user is authenticated user
    service = ListenLaterService(db)
    return await service.add_to_queue(current_user.user_id, request.episode_id)
```

### 5.2 Authorization

**Requirement**: Users can ONLY access their own listen later queue.

**Enforcement**:
- All service methods accept `user_id` from authenticated user (not from request body)
- All database queries filter by `user_id`
- No endpoint allows accessing another user's queue

**Violation Prevention**:
```python
# ❌ BAD - user_id from request (allows spoofing)
async def add_to_queue(user_id: int, episode_id: int):
    pass

# ✅ GOOD - user_id from authenticated context
async def add_to_queue(
    current_user: User = Depends(get_current_user)
):
    user_id = current_user.user_id  # Safe, from JWT
```

### 5.3 Input Validation

**Pydantic Schemas** enforce:
- `episode_id` must be positive integer
- `episode_order` must be non-empty list of integers
- `is_listened` must be boolean
- `limit` must be 1-100
- `offset` must be >= 0

**Database Constraints** enforce:
- `position` must be >= 0
- No duplicate (user_id, episode_id) pairs
- Foreign key integrity (episode must exist)

### 5.4 SQL Injection Prevention

**SQLAlchemy ORM** with parameterized queries prevents SQL injection.

**Example** (safe):
```python
# SQLAlchemy automatically parameterizes
query = select(ListenLaterQueue).where(
    ListenLaterQueue.user_id == user_id  # Parameterized
)
```

### 5.5 Rate Limiting

**Recommended Limits**:
- Add to queue: 30 requests/minute (prevent spam)
- List queue: 60 requests/minute (standard API limit)
- Reorder: 10 requests/minute (expensive operation)

**Implementation**: Use existing rate limiting middleware (if available) or add to endpoints:
```python
from slowapi import Limiter

limiter = Limiter(key_func=get_remote_address)

@app.post("/listen-later")
@limiter.limit("30/minute")
async def add_to_listen_later(...):
    pass
```

---

## 6. Test Requirements

### 6.1 Test Coverage Target

**Target**: 85%+ code coverage for all new code.

### 6.2 Unit Tests

**File**: `backend/tests/unit/services/test_listen_later_service.py`

**Test Cases** (20+ tests):

#### 6.2.1 `add_to_queue` Tests (5 tests)
- ✅ `test_add_to_queue_success` - First episode added at position 0
- ✅ `test_add_to_queue_second_episode` - Second episode at position 1
- ✅ `test_add_duplicate_episode_raises_conflict` - 409 error
- ✅ `test_add_nonexistent_episode_raises_not_found` - 404 error
- ✅ `test_add_to_queue_sets_timestamps` - added_date populated

#### 6.2.2 `remove_from_queue` Tests (5 tests)
- ✅ `test_remove_from_queue_success` - Episode removed
- ✅ `test_remove_reorders_positions` - Positions shift down
- ✅ `test_remove_nonexistent_episode_raises_not_found` - 404 error
- ✅ `test_remove_from_middle_reorders_correctly` - Gap filled
- ✅ `test_remove_from_end_no_reorder` - Last item removed cleanly

#### 6.2.3 `get_queue` Tests (5 tests)
- ✅ `test_get_queue_empty` - Returns empty list
- ✅ `test_get_queue_with_items` - Returns items in position order
- ✅ `test_get_queue_pagination` - Limit and offset work
- ✅ `test_get_queue_filter_listened` - show_listened=false filters
- ✅ `test_get_queue_counts` - total and unlistened_count correct

#### 6.2.4 `reorder_queue` Tests (3 tests)
- ✅ `test_reorder_queue_success` - Positions updated
- ✅ `test_reorder_mismatched_episodes_raises_error` - 400 error
- ✅ `test_reorder_duplicate_episodes_raises_error` - 400 error

#### 6.2.5 `mark_listened` Tests (2 tests)
- ✅ `test_mark_listened_sets_timestamp` - listened_date set
- ✅ `test_mark_unlistened_clears_timestamp` - listened_date cleared

### 6.3 Integration Tests

**File**: `backend/tests/integration/api/test_listen_later_api.py`

**Test Cases** (15+ tests):

#### 6.3.1 POST `/api/v1/listen-later` Tests (4 tests)
- ✅ `test_add_to_queue_authenticated` - 201 response with queue entry
- ✅ `test_add_to_queue_unauthenticated` - 401 error
- ✅ `test_add_duplicate_episode` - 409 error
- ✅ `test_add_invalid_episode_id` - 422 validation error

#### 6.3.2 DELETE `/api/v1/listen-later/{episode_id}` Tests (3 tests)
- ✅ `test_remove_from_queue_authenticated` - 204 response
- ✅ `test_remove_from_queue_unauthenticated` - 401 error
- ✅ `test_remove_nonexistent_episode` - 404 error

#### 6.3.3 GET `/api/v1/listen-later` Tests (4 tests)
- ✅ `test_list_queue_authenticated` - 200 response with items
- ✅ `test_list_queue_unauthenticated` - 401 error
- ✅ `test_list_queue_pagination` - limit/offset work
- ✅ `test_list_queue_filter_listened` - show_listened parameter works

#### 6.3.4 PATCH `/api/v1/listen-later/reorder` Tests (2 tests)
- ✅ `test_reorder_queue_authenticated` - 200 response
- ✅ `test_reorder_queue_invalid_order` - 400 error

#### 6.3.5 PATCH `/api/v1/listen-later/{episode_id}/mark-listened` Tests (2 tests)
- ✅ `test_mark_listened_authenticated` - 200 response
- ✅ `test_mark_listened_nonexistent_episode` - 404 error

### 6.4 Edge Case Tests

**Additional Scenarios**:
- ✅ Large queue (100+ episodes) - pagination works
- ✅ Concurrent reorder operations - database transaction safety
- ✅ Episode deleted while in queue - CASCADE removes queue entry
- ✅ User deleted - CASCADE removes all queue entries
- ✅ Reorder to same order (no-op)
- ✅ Add episode to queue after marking listened

### 6.5 Test Data Fixtures

**Pytest Fixtures** (`conftest.py`):
```python
@pytest.fixture
async def test_user(db: AsyncSession) -> User:
    """Create test user."""
    user = User(
        email="test@example.com",
        hashed_password="hashed",
        first_name="Test",
        last_name="User"
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user

@pytest.fixture
async def test_episodes(db: AsyncSession, test_podcast) -> List[Episode]:
    """Create test episodes."""
    episodes = []
    for i in range(5):
        episode = Episode(
            podcast_id=test_podcast.podcast_id,
            episode_number=i+1,
            title=f"Episode {i+1}",
            status="completed",
            audio_file_path=f"/audio/ep{i+1}.mp3"
        )
        db.add(episode)
        episodes.append(episode)
    await db.commit()
    return episodes

@pytest.fixture
async def populated_queue(
    db: AsyncSession,
    test_user: User,
    test_episodes: List[Episode]
) -> List[ListenLaterQueue]:
    """Create queue with 3 episodes."""
    queue = []
    for i, episode in enumerate(test_episodes[:3]):
        entry = ListenLaterQueue(
            user_id=test_user.user_id,
            episode_id=episode.episode_id,
            position=i,
            is_listened=False
        )
        db.add(entry)
        queue.append(entry)
    await db.commit()
    return queue
```

---

## 7. Implementation Plan

### 7.1 Phase 1: Database Schema (Day 1)

**Tasks**:
1. Create Alembic migration file
2. Define `listen_later_queue` table schema
3. Create indexes and constraints
4. Create update trigger for `updated_at`
5. Test migration upgrade
6. Test migration downgrade
7. Update `docs/db_datamodel.md`

**Deliverables**:
- ✅ Migration file created
- ✅ Migration tested (up and down)
- ✅ Documentation updated

---

### 7.2 Phase 2: Models and Schemas (Day 1)

**Tasks**:
1. Create `ListenLaterQueue` SQLAlchemy model
2. Add relationships to `User` and `Episode` models
3. Create Pydantic request schemas
4. Create Pydantic response schemas
5. Write model unit tests

**Deliverables**:
- ✅ `backend/app/models/listen_later_queue.py` created
- ✅ Request/response schemas defined
- ✅ Model tests pass

---

### 7.3 Phase 3: Service Layer (Day 2)

**Tasks**:
1. Create `ListenLaterService` class
2. Implement `add_to_queue` method + tests
3. Implement `remove_from_queue` method + tests
4. Implement `get_queue` method + tests
5. Implement `reorder_queue` method + tests
6. Implement `mark_listened` method + tests
7. Run pytest with coverage report

**Deliverables**:
- ✅ `backend/app/services/listen_later_service.py` created
- ✅ All service methods implemented
- ✅ 20+ unit tests pass
- ✅ Coverage ≥ 85%

---

### 7.4 Phase 4: API Endpoints (Day 3)

**Tasks**:
1. Create API router (`listen_later.py`)
2. Implement POST `/listen-later` endpoint
3. Implement DELETE `/listen-later/{episode_id}` endpoint
4. Implement GET `/listen-later` endpoint
5. Implement PATCH `/listen-later/reorder` endpoint
6. Implement PATCH `/listen-later/{episode_id}/mark-listened` endpoint
7. Add authentication dependencies
8. Write integration tests

**Deliverables**:
- ✅ `backend/app/api/v1/listen_later.py` created
- ✅ 5 endpoints implemented
- ✅ 15+ integration tests pass
- ✅ API documented in OpenAPI (Swagger UI)

---

### 7.5 Phase 5: Documentation and Review (Day 4)

**Tasks**:
1. Update `docs/api-design.md` with new endpoints
2. Update `docs/db_datamodel.md` with new table
3. Generate OpenAPI spec
4. Run full test suite
5. Generate coverage report
6. Code review (self or peer)
7. Fix any issues from review

**Deliverables**:
- ✅ Documentation updated
- ✅ All tests pass (pytest)
- ✅ Coverage ≥ 85%
- ✅ Code review complete
- ✅ Ready for Part 2 (Frontend)

---

## 8. Rollback Plan

### 8.1 Rollback Triggers

Rollback if:
- Migration fails in production
- Critical bug discovered post-deployment
- Performance issues (slow queries)
- Data corruption detected

### 8.2 Rollback Steps

**Step 1**: Database Rollback
```bash
cd backend
alembic downgrade -1  # Rollback to previous revision
```

**Step 2**: Code Rollback (Git)
```bash
git revert <commit_hash>  # Revert API/service changes
git push origin main
```

**Step 3**: Verify
```bash
# Check database state
psql -d podforger -c "SELECT * FROM listen_later_queue LIMIT 1;"
# Should return: ERROR: relation "listen_later_queue" does not exist

# Check API
curl -X GET http://localhost:8000/api/v1/listen-later
# Should return: 404 Not Found
```

**Step 4**: User Communication
- Notify users of rollback (if public-facing)
- Disable feature flag (if using feature flags)
- Schedule fix and redeployment

---

## 9. Performance Considerations

### 9.1 Database Indexes

**Critical Indexes**:
- `idx_listen_later_user_id` - Fast lookup of user's queue
- `idx_listen_later_user_position` - Fast ordering by position
- `uq_listen_later_user_episode` - Fast duplicate check

**Query Performance Targets**:
- Add to queue: < 50ms
- List queue (20 items): < 100ms
- Reorder queue (10 items): < 150ms

### 9.2 N+1 Query Prevention

**Use JOIN queries** to fetch queue + episode + podcast in one query:
```python
query = (
    select(ListenLaterQueue, Episode, Podcast)
    .join(Episode, ...)
    .join(Podcast, ...)
)
# ONE query instead of N queries
```

### 9.3 Pagination

**Large queue handling**:
- Default limit: 20 items
- Max limit: 100 items
- Use offset-based pagination (simple, sufficient for queue use case)
- Consider cursor-based pagination if queues exceed 1000 items

### 9.4 Reordering Performance

**Batch update** for reordering (avoid N UPDATE queries):
```python
# Update all positions in single transaction
async with db.begin():
    for position, episode_id in enumerate(episode_order):
        await db.execute(
            update(ListenLaterQueue)
            .where(...)
            .values(position=position)
        )
```

---

## 10. Monitoring and Observability

### 10.1 Metrics to Track

**Prometheus Metrics**:
- `listen_later_queue_size_total{user_id}` - Queue size per user
- `listen_later_add_requests_total` - Add endpoint requests
- `listen_later_remove_requests_total` - Remove endpoint requests
- `listen_later_reorder_duration_seconds` - Reorder operation latency
- `listen_later_errors_total{endpoint, error_type}` - Error counts

### 10.2 Logging

**Structured Logging** (structlog):
```python
logger.info(
    "episode_added_to_queue",
    user_id=user_id,
    episode_id=episode_id,
    position=position
)

logger.warning(
    "duplicate_episode_rejected",
    user_id=user_id,
    episode_id=episode_id
)
```

### 10.3 Alerts

**Alert Conditions**:
- Error rate > 5% on any endpoint (1 minute window)
- Reorder operation > 1 second (p95)
- Database connection errors
- High queue size (> 500 items per user, possible abuse)

---

## 11. Future Enhancements

**Not in scope for Part 1, consider for future**:

### 11.1 Queue Sharing
- Share queue with other users
- Collaborative queues (family accounts)

### 11.2 Smart Ordering
- Auto-reorder by priority (AI-suggested order)
- Group by podcast or topic

### 11.3 Offline Sync
- Download queue for offline playback
- Sync listened status across devices

### 11.4 Queue Analytics
- Track completion rate (% of queue listened)
- Recommend similar episodes based on queue

### 11.5 Multiple Queues
- Create named queues (e.g., "Morning Commute", "Workout")
- Queue templates/presets

---

## 12. Acceptance Criteria Checklist

Before marking Part 1 as complete, verify:

### 12.1 Database
- ✅ `listen_later_queue` table exists in database
- ✅ All indexes created
- ✅ Unique constraint enforced (user_id, episode_id)
- ✅ Foreign keys enforced (CASCADE on delete)
- ✅ Migration upgrade tested
- ✅ Migration downgrade tested
- ✅ `docs/db_datamodel.md` updated

### 12.2 API
- ✅ 5 endpoints implemented and working
- ✅ All endpoints authenticated (JWT required)
- ✅ Authorization enforced (users only see their own queue)
- ✅ Request/response schemas validated
- ✅ Error responses correct (400, 401, 404, 409, 422)
- ✅ OpenAPI documentation generated
- ✅ `docs/api-design.md` updated

### 12.3 Tests
- ✅ All unit tests pass (20+ tests)
- ✅ All integration tests pass (15+ tests)
- ✅ Test coverage ≥ 85%
- ✅ Edge cases tested
- ✅ pytest runs without errors

### 12.4 Code Quality
- ✅ No linting errors (ruff)
- ✅ No type errors (mypy)
- ✅ Code follows PodForger conventions
- ✅ Docstrings for all public methods
- ✅ No TODO comments or placeholders

### 12.5 Documentation
- ✅ Database schema documented
- ✅ API endpoints documented
- ✅ Service methods documented
- ✅ README updated (if needed)
- ✅ Implementation report created

---

## 13. Dependencies

### 13.1 Required Before Starting
- ✅ Phase 1 backend complete (API infrastructure exists)
- ✅ Authentication system working (JWT tokens)
- ✅ Database migrations setup (Alembic)
- ✅ Test infrastructure ready (pytest, fixtures)

### 13.2 No External Dependencies
- No new external services required
- No new Python packages required
- Uses existing FastAPI, SQLAlchemy, Pydantic

---

## 14. Risk Assessment

### 14.1 Technical Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Database migration fails | LOW | HIGH | Test thoroughly in dev, have rollback plan |
| Position reordering bugs | MEDIUM | MEDIUM | Comprehensive unit tests, edge case coverage |
| Concurrent access issues | LOW | MEDIUM | Use database transactions, test concurrency |
| Performance degradation | LOW | LOW | Indexes on all lookup columns, pagination |

### 14.2 Timeline Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Implementation takes > 4 days | LOW | LOW | Well-scoped, clear requirements, TDD reduces rework |
| Test coverage < 85% | LOW | MEDIUM | TDD enforced, coverage tracked continuously |

---

**Document End** - Ready for Implementation
