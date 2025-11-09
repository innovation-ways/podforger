# Design Document: F037-Part1 - Episode Likes/Reactions (Backend + API)

**Feature ID**: F037-Part1
**Feature Name**: Episode Likes/Reactions - Backend Implementation
**Priority**: MEDIUM
**Effort Estimate**: Medium (1.5-2 days)
**Dependencies**: None (foundational)
**Phase**: 2 Completion
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Implement backend infrastructure for episode likes/reactions, allowing users to express appreciation for episodes and enabling the platform to surface popular content based on user engagement.

### 1.2 Problem Statement

**Current State**:
- No mechanism for users to express appreciation for episodes
- No data on which episodes resonate with users
- No way to surface popular/trending content
- Missing key engagement metric for podcast creators
- No feedback loop for content quality

**Consequences Without Episode Likes**:
1. **Poor User Engagement**: Users can't interact with content beyond listening
2. **No Content Discovery**: Can't surface popular episodes to new users
3. **Missing Analytics**: Podcast creators lack engagement metrics
4. **No Social Proof**: New listeners can't see which episodes are popular
5. **Reduced Retention**: Less reason for users to return to platform

### 1.3 Goals

**Primary Goals**:
- Allow authenticated users to like/unlike episodes
- Track like counts per episode accurately
- Prevent duplicate likes (one like per user per episode)
- Provide fast like count retrieval (<50ms p95)
- Enable querying of user's liked episodes
- Support sorting episodes by popularity

**Secondary Goals**:
- Real-time like count updates
- Optimistic concurrency handling
- Like action idempotency
- Performance at scale (10K+ likes per episode)
- Analytics on like patterns

### 1.4 Non-Goals

- **Multiple reaction types** (heart, fire, etc.) - keep it simple with single "like"
- **Like notifications** (F048 - separate notification feature)
- **Like feed/timeline** (F049 - separate activity feed feature)
- **Public like counts on private episodes** (respects privacy settings)
- **Dislike/downvote** (negative feedback not needed for MVP)

### 1.5 Success Criteria

✅ Database schema created with proper indexes
✅ All API endpoints return correct responses (200, 201, 204, 400, 401, 403, 404, 409)
✅ User can like an episode (idempotent - multiple POST requests = 1 like)
✅ User can unlike an episode
✅ Like counts are accurate and consistent
✅ Authorization enforced (only authenticated users can like)
✅ Performance: Like count queries <50ms p95
✅ Performance: Like action <100ms p95
✅ Rate limiting prevents abuse (F022 integration)
✅ Test coverage ≥ 85%
✅ Alembic migration runs cleanly (upgrade + downgrade)
✅ `docs/db_datamodel.md` updated
✅ `docs/api-design.md` updated

---

## 2. Database Changes

### 2.1 New Tables

#### Table: `episode_likes`

Junction table tracking user likes on episodes.

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| like_id | INTEGER (PK) | NO | auto | Primary key |
| episode_id | INTEGER (FK) | NO | - | Foreign key to episodes |
| user_id | INTEGER (FK) | NO | - | Foreign key to users |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | When like was created |

**Indexes**:
- PRIMARY KEY: `pk_episode_likes` on (like_id)
- UNIQUE CONSTRAINT: `uq_episode_likes_episode_user` on (episode_id, user_id) - Prevents duplicate likes
- INDEX: `idx_episode_likes_episode_id` on (episode_id) - Fast like count queries
- INDEX: `idx_episode_likes_user_id` on (user_id) - Fast user's liked episodes queries
- INDEX: `idx_episode_likes_created_at` on (created_at) - Trending/recent likes queries

**Foreign Keys**:
- episode_id → episodes(episode_id) ON DELETE CASCADE - Deleting episode removes likes
- user_id → users(user_id) ON DELETE CASCADE - Deleting user removes their likes

**Referenced By**:
- None (this is a leaf table)

**Notes**:
- ⚠️ **Idempotency**: Unique constraint on (episode_id, user_id) ensures one like per user per episode
- ⚠️ **Cascade Delete**: Likes removed when episode or user deleted (maintains referential integrity)
- ⚠️ **No soft delete**: Likes are hard-deleted (unlike episodes which are soft-deleted)
- ⚠️ **Timestamp precision**: created_at uses TIMESTAMP WITH TIME ZONE for global compatibility

### 2.2 Modified Tables

#### Table: `episodes` (Optional Denormalization)

**Option A: No Denormalization (Recommended for MVP)**
- Like counts calculated via `SELECT COUNT(*) FROM episode_likes WHERE episode_id = X`
- Pros: Simple, no synchronization issues, accurate counts
- Cons: Slightly slower queries (but acceptable with proper indexes)

**Option B: Denormalized like_count Column**
- Add `like_count INTEGER NOT NULL DEFAULT 0` column to episodes table
- Update via database trigger or application logic
- Pros: Faster like count retrieval
- Cons: Synchronization complexity, potential for drift

**Decision**: Start with **Option A** (no denormalization). If performance becomes an issue (>50ms p95), migrate to Option B in a future iteration.

### 2.3 Seed Data

**No seed data required.** Episode likes are user-generated data.

### 2.4 Migration Required

**Yes - Alembic migration required.**

**Migration file**: `backend/alembic/versions/YYYY_MM_DD_HHMM_f037_part1_episode_likes.py`

**Migration steps**:
1. Create `episode_likes` table
2. Create primary key
3. Create unique constraint on (episode_id, user_id)
4. Create foreign keys with CASCADE deletes
5. Create indexes for performance

**Rollback steps**:
1. Drop indexes
2. Drop foreign keys
3. Drop unique constraint
4. Drop table

**Testing**:
- Test upgrade: `alembic upgrade head` (no errors)
- Test downgrade: `alembic downgrade -1` (successful rollback)
- Verify foreign key constraints work (test CASCADE delete)

---

## 3. API Changes

### 3.1 New Endpoints

#### 3.1.1 Like an Episode

**POST** `/api/v1/episodes/{episode_id}/like`

Like an episode (idempotent - multiple POSTs = 1 like).

**Authentication**: Required (JWT Bearer token)

**Path Parameters**:
- `episode_id` (integer, required): Episode ID

**Request Body**: None

**Response** (201 Created - first like):
```json
{
  "episode_id": 123,
  "user_id": 456,
  "liked": true,
  "like_count": 42,
  "created_at": "2025-11-09T10:30:00Z"
}
```

**Response** (200 OK - already liked):
```json
{
  "episode_id": 123,
  "user_id": 456,
  "liked": true,
  "like_count": 42,
  "message": "Episode already liked"
}
```

**Error Responses**:
- `401 Unauthorized` - Missing/invalid JWT token
- `404 Not Found` - Episode does not exist
- `403 Forbidden` - Episode is private and user doesn't have access
- `429 Too Many Requests` - Rate limit exceeded (F022)

**Idempotency**: Multiple POST requests create only 1 like (unique constraint enforces this).

**Rate Limit**: 60 likes per minute per user (F022 integration)

---

#### 3.1.2 Unlike an Episode

**DELETE** `/api/v1/episodes/{episode_id}/like`

Remove user's like from an episode (idempotent - multiple DELETEs don't error).

**Authentication**: Required (JWT Bearer token)

**Path Parameters**:
- `episode_id` (integer, required): Episode ID

**Request Body**: None

**Response** (204 No Content):
No response body (successful deletion).

**Error Responses**:
- `401 Unauthorized` - Missing/invalid JWT token
- `404 Not Found` - Episode does not exist OR user has not liked this episode
- `429 Too Many Requests` - Rate limit exceeded

**Idempotency**: Multiple DELETE requests succeed (no error if like doesn't exist).

**Rate Limit**: 60 unlikes per minute per user

---

#### 3.1.3 Get Episode Like Status

**GET** `/api/v1/episodes/{episode_id}/likes`

Get like count and authenticated user's like status for an episode.

**Authentication**: Optional (returns `user_has_liked: null` if unauthenticated)

**Path Parameters**:
- `episode_id` (integer, required): Episode ID

**Response** (200 OK):
```json
{
  "episode_id": 123,
  "like_count": 42,
  "user_has_liked": true,
  "trending_rank": 5
}
```

**Response Fields**:
| Field | Type | Description |
|-------|------|-------------|
| `episode_id` | integer | Episode ID |
| `like_count` | integer | Total number of likes (0 if none) |
| `user_has_liked` | boolean\|null | True if authenticated user has liked, false if not, null if unauthenticated |
| `trending_rank` | integer\|null | Rank in trending episodes (null if not in top 100) |

**Error Responses**:
- `404 Not Found` - Episode does not exist
- `403 Forbidden` - Episode is private and user doesn't have access

**Rate Limit**: 300 requests per minute per user (high limit for reads)

---

#### 3.1.4 Get User's Liked Episodes

**GET** `/api/v1/users/me/liked-episodes`

Retrieve paginated list of episodes the authenticated user has liked.

**Authentication**: Required (JWT Bearer token)

**Query Parameters**:
- `limit` (integer, optional, 1-100, default: 20): Results per page
- `offset` (integer, optional, ≥0, default: 0): Pagination offset
- `order_by` (string, optional, default: "liked_at"): Sort field (`liked_at`, `episode_date`)
- `order_direction` (string, optional, default: "desc"): Sort direction (`asc`, `desc`)

**Response** (200 OK):
```json
{
  "items": [
    {
      "episode_id": 123,
      "podcast_id": 45,
      "title": "Tech News - Nov 9, 2025",
      "description": "Today's top technology stories",
      "audio_url": "https://cdn.podforger.com/audio/ep123.mp3",
      "duration_seconds": 1800,
      "published_date": "2025-11-09T06:00:00Z",
      "like_count": 42,
      "liked_at": "2025-11-09T10:30:00Z"
    }
  ],
  "total": 15,
  "limit": 20,
  "offset": 0
}
```

**Error Responses**:
- `401 Unauthorized` - Missing/invalid JWT token
- `400 Bad Request` - Invalid query parameters

**Rate Limit**: 300 requests per minute per user

---

#### 3.1.5 Get Popular Episodes

**GET** `/api/v1/episodes/popular`

Retrieve episodes sorted by like count (trending/popular episodes).

**Authentication**: Optional (shows only public episodes if unauthenticated)

**Query Parameters**:
- `limit` (integer, optional, 1-100, default: 20): Results per page
- `offset` (integer, optional, ≥0, default: 0): Pagination offset
- `time_window` (string, optional, default: "all"): Time filter (`24h`, `7d`, `30d`, `all`)
- `min_likes` (integer, optional, ≥1, default: 1): Minimum like count

**Response** (200 OK):
```json
{
  "items": [
    {
      "episode_id": 456,
      "podcast_id": 78,
      "title": "AI Breakthroughs 2025",
      "description": "Year in review of AI advances",
      "audio_url": "https://cdn.podforger.com/audio/ep456.mp3",
      "duration_seconds": 2400,
      "published_date": "2025-11-08T12:00:00Z",
      "like_count": 1523,
      "trending_rank": 1,
      "user_has_liked": false
    }
  ],
  "total": 150,
  "limit": 20,
  "offset": 0
}
```

**Error Responses**:
- `400 Bad Request` - Invalid query parameters

**Rate Limit**: 300 requests per minute per user (or per IP if unauthenticated)

**Cache Strategy**: Cache popular episodes for 5 minutes (reduce database load).

---

### 3.2 Modified Endpoints

#### 3.2.1 GET /api/v1/episodes

**Existing endpoint** - List episodes for a podcast.

**Changes**: Add like data to each episode in response.

**New Response Fields**:
```json
{
  "items": [
    {
      "episode_id": 123,
      "title": "Episode Title",
      "like_count": 42,
      "user_has_liked": true,
      // ... other existing fields
    }
  ]
}
```

---

#### 3.2.2 GET /api/v1/episodes/{episode_id}

**Existing endpoint** - Get episode details.

**Changes**: Add like data to response.

**New Response Fields**:
```json
{
  "episode_id": 123,
  "title": "Episode Title",
  "like_count": 42,
  "user_has_liked": true,
  "trending_rank": 5,
  // ... other existing fields
}
```

---

### 3.3 Request/Response Schemas

#### EpisodeLikeResponse (Pydantic)

```python
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class EpisodeLikeResponse(BaseModel):
    episode_id: int = Field(..., description="Episode ID")
    user_id: int = Field(..., description="User ID")
    liked: bool = Field(..., description="Like status")
    like_count: int = Field(..., ge=0, description="Total like count")
    created_at: datetime = Field(..., description="When like was created")
    message: Optional[str] = Field(None, description="Optional status message")

    model_config = {
        "json_schema_extra": {
            "example": {
                "episode_id": 123,
                "user_id": 456,
                "liked": True,
                "like_count": 42,
                "created_at": "2025-11-09T10:30:00Z"
            }
        }
    }
```

#### EpisodeLikeStatusResponse (Pydantic)

```python
class EpisodeLikeStatusResponse(BaseModel):
    episode_id: int = Field(..., description="Episode ID")
    like_count: int = Field(..., ge=0, description="Total like count")
    user_has_liked: Optional[bool] = Field(None, description="User's like status (null if unauthenticated)")
    trending_rank: Optional[int] = Field(None, ge=1, le=100, description="Rank in trending (null if not in top 100)")
```

#### LikedEpisodeResponse (Pydantic)

```python
class LikedEpisodeResponse(BaseModel):
    episode_id: int
    podcast_id: int
    title: str
    description: Optional[str]
    audio_url: Optional[str]
    duration_seconds: Optional[int]
    published_date: Optional[datetime]
    like_count: int
    liked_at: datetime = Field(..., description="When user liked this episode")
```

---

## 4. Seed Data Requirements

**Not applicable** - Episode likes are user-generated data. No seed data required.

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ test coverage for all new code (models, services, API endpoints).

### 5.2 Unit Tests

#### File: `backend/tests/unit/models/test_episode_like.py`

**Test Cases** (8 tests):

1. **Model Creation**:
   - `test_episode_like_model_creates_successfully`
   - `test_episode_like_model_has_correct_fields`
   - `test_episode_like_model_has_foreign_keys`

2. **Constraints**:
   - `test_episode_like_unique_constraint_prevents_duplicates`
   - `test_episode_like_cascade_delete_on_episode`
   - `test_episode_like_cascade_delete_on_user`

3. **Timestamps**:
   - `test_episode_like_created_at_auto_generated`
   - `test_episode_like_created_at_timezone_aware`

---

#### File: `backend/tests/unit/services/test_episode_like_service.py`

**Test Cases** (25+ tests):

1. **Like Episode**:
   - `test_like_episode_creates_new_like`
   - `test_like_episode_idempotent_returns_existing_like`
   - `test_like_episode_increments_like_count`
   - `test_like_episode_validates_episode_exists`
   - `test_like_episode_validates_user_authenticated`
   - `test_like_episode_respects_episode_privacy`

2. **Unlike Episode**:
   - `test_unlike_episode_removes_like`
   - `test_unlike_episode_decrements_like_count`
   - `test_unlike_episode_idempotent_no_error_if_not_liked`
   - `test_unlike_episode_validates_episode_exists`

3. **Get Like Status**:
   - `test_get_like_status_returns_count_and_user_status`
   - `test_get_like_status_user_has_liked_true`
   - `test_get_like_status_user_has_liked_false`
   - `test_get_like_status_unauthenticated_returns_null`
   - `test_get_like_status_includes_trending_rank_if_applicable`

4. **Get Liked Episodes**:
   - `test_get_liked_episodes_returns_users_likes`
   - `test_get_liked_episodes_pagination_works`
   - `test_get_liked_episodes_sorted_by_liked_at_desc`
   - `test_get_liked_episodes_sorted_by_episode_date`
   - `test_get_liked_episodes_empty_if_no_likes`

5. **Get Popular Episodes**:
   - `test_get_popular_episodes_sorted_by_like_count`
   - `test_get_popular_episodes_time_window_24h`
   - `test_get_popular_episodes_time_window_7d`
   - `test_get_popular_episodes_min_likes_filter`
   - `test_get_popular_episodes_excludes_private_episodes_for_unauthenticated`

---

### 5.3 Integration Tests

#### File: `backend/tests/integration/test_episode_likes_api.py`

**Test Cases** (30+ tests):

1. **POST /api/v1/episodes/{id}/like**:
   - `test_like_episode_success_201_created`
   - `test_like_episode_already_liked_200_ok`
   - `test_like_episode_unauthorized_401`
   - `test_like_episode_not_found_404`
   - `test_like_episode_private_forbidden_403`
   - `test_like_episode_rate_limit_exceeded_429`

2. **DELETE /api/v1/episodes/{id}/like**:
   - `test_unlike_episode_success_204_no_content`
   - `test_unlike_episode_not_liked_404`
   - `test_unlike_episode_unauthorized_401`
   - `test_unlike_episode_rate_limit_exceeded_429`

3. **GET /api/v1/episodes/{id}/likes**:
   - `test_get_like_status_authenticated_user`
   - `test_get_like_status_unauthenticated_user`
   - `test_get_like_status_not_found_404`
   - `test_get_like_status_includes_trending_rank`

4. **GET /api/v1/users/me/liked-episodes**:
   - `test_get_liked_episodes_authenticated`
   - `test_get_liked_episodes_pagination`
   - `test_get_liked_episodes_sorting`
   - `test_get_liked_episodes_unauthorized_401`

5. **GET /api/v1/episodes/popular**:
   - `test_get_popular_episodes_sorted_by_likes`
   - `test_get_popular_episodes_time_window_filters`
   - `test_get_popular_episodes_min_likes_filter`
   - `test_get_popular_episodes_pagination`

6. **Integration Scenarios**:
   - `test_like_unlike_like_sequence`
   - `test_multiple_users_like_same_episode`
   - `test_like_count_accuracy_under_concurrency`
   - `test_cascade_delete_episode_removes_likes`
   - `test_cascade_delete_user_removes_likes`

---

### 5.4 Security Tests

#### File: `backend/tests/security/test_episode_likes_security.py`

**Test Cases** (10+ tests):

1. **Authorization**:
   - `test_like_requires_authentication`
   - `test_unlike_requires_authentication`
   - `test_cannot_like_private_episode_without_access`
   - `test_can_like_own_private_episode`

2. **Input Validation**:
   - `test_invalid_episode_id_returns_404`
   - `test_negative_episode_id_returns_400`
   - `test_sql_injection_prevented`

3. **Rate Limiting**:
   - `test_like_rate_limit_enforced`
   - `test_unlike_rate_limit_enforced`
   - `test_rate_limit_per_user_not_global`

---

## 6. Security Considerations

### 6.1 Authentication & Authorization

**Authentication**:
- All write operations (like/unlike) require JWT authentication
- Read operations (get like status, popular episodes) optional authentication

**Authorization**:
- Users can only like episodes they have access to (public or their own private)
- Users cannot like episodes from private podcasts they don't own

**Validation**:
```python
async def validate_episode_access(episode: Episode, user: Optional[User]) -> None:
    """Validate user has access to episode."""
    if episode.podcast.is_public:
        return  # Public episodes accessible to all

    if user is None:
        raise HTTPException(403, "Episode is private")

    if episode.podcast.user_id != user.user_id:
        raise HTTPException(403, "Cannot access private episode")
```

### 6.2 Rate Limiting (F022 Integration)

**Like/Unlike Actions**:
- 60 requests per minute per authenticated user
- Prevents spam liking/unliking
- Prevents bot abuse

**Read Operations**:
- 300 requests per minute per user
- High limit for browsing

### 6.3 Input Validation

**Episode ID Validation**:
- Must be positive integer
- Must exist in database
- SQL injection prevented via parameterized queries (SQLAlchemy ORM)

**Pagination Validation**:
- `limit`: 1-100 (capped to prevent resource exhaustion)
- `offset`: ≥0
- `order_by`: Whitelist of allowed fields only

### 6.4 Database Security

**Foreign Key Constraints**:
- CASCADE DELETE ensures orphaned likes removed
- Prevents referential integrity violations

**Unique Constraint**:
- Prevents duplicate likes at database level
- Race condition protection

---

## 7. Implementation Details

### 7.1 Service Layer

#### File: `backend/app/services/episode_like_service.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, delete
from typing import Optional, List
from datetime import datetime, timedelta

class EpisodeLikeService:
    """Service for managing episode likes."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def like_episode(
        self,
        episode_id: int,
        user_id: int
    ) -> tuple[bool, int]:
        """
        Like an episode (idempotent).

        Returns:
            tuple[bool, int]: (is_new_like, total_like_count)
        """
        # Validate episode exists and user has access
        episode = await self._get_episode_with_access_check(episode_id, user_id)

        # Check if already liked
        existing_like = await self.db.execute(
            select(EpisodeLike).where(
                and_(
                    EpisodeLike.episode_id == episode_id,
                    EpisodeLike.user_id == user_id
                )
            )
        )
        existing = existing_like.scalar_one_or_none()

        if existing:
            # Already liked - return current count
            like_count = await self._get_like_count(episode_id)
            return (False, like_count)

        # Create new like
        new_like = EpisodeLike(
            episode_id=episode_id,
            user_id=user_id
        )
        self.db.add(new_like)
        await self.db.commit()

        # Get updated count
        like_count = await self._get_like_count(episode_id)
        return (True, like_count)

    async def unlike_episode(
        self,
        episode_id: int,
        user_id: int
    ) -> int:
        """
        Unlike an episode (idempotent).

        Returns:
            int: Updated like count
        """
        # Delete like if exists
        result = await self.db.execute(
            delete(EpisodeLike).where(
                and_(
                    EpisodeLike.episode_id == episode_id,
                    EpisodeLike.user_id == user_id
                )
            )
        )
        await self.db.commit()

        # Get updated count
        like_count = await self._get_like_count(episode_id)
        return like_count

    async def get_like_status(
        self,
        episode_id: int,
        user_id: Optional[int] = None
    ) -> dict:
        """Get like count and user's like status."""
        # Validate episode exists
        episode = await self._get_episode(episode_id)

        # Get like count
        like_count = await self._get_like_count(episode_id)

        # Check if user has liked (if authenticated)
        user_has_liked = None
        if user_id:
            result = await self.db.execute(
                select(EpisodeLike).where(
                    and_(
                        EpisodeLike.episode_id == episode_id,
                        EpisodeLike.user_id == user_id
                    )
                )
            )
            user_has_liked = result.scalar_one_or_none() is not None

        # Get trending rank (optional)
        trending_rank = await self._get_trending_rank(episode_id)

        return {
            "episode_id": episode_id,
            "like_count": like_count,
            "user_has_liked": user_has_liked,
            "trending_rank": trending_rank
        }

    async def get_liked_episodes(
        self,
        user_id: int,
        limit: int = 20,
        offset: int = 0,
        order_by: str = "liked_at",
        order_direction: str = "desc"
    ) -> dict:
        """Get episodes user has liked (paginated)."""
        # Build query
        query = (
            select(Episode, EpisodeLike.created_at.label("liked_at"))
            .join(EpisodeLike, Episode.episode_id == EpisodeLike.episode_id)
            .where(EpisodeLike.user_id == user_id)
        )

        # Apply sorting
        if order_by == "liked_at":
            order_col = EpisodeLike.created_at
        elif order_by == "episode_date":
            order_col = Episode.published_date
        else:
            order_col = EpisodeLike.created_at

        if order_direction == "desc":
            query = query.order_by(order_col.desc())
        else:
            query = query.order_by(order_col.asc())

        # Get total count
        count_query = select(func.count()).select_from(EpisodeLike).where(
            EpisodeLike.user_id == user_id
        )
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()

        # Apply pagination
        query = query.limit(limit).offset(offset)

        # Execute
        result = await self.db.execute(query)
        items = result.all()

        return {
            "items": items,
            "total": total,
            "limit": limit,
            "offset": offset
        }

    async def get_popular_episodes(
        self,
        limit: int = 20,
        offset: int = 0,
        time_window: str = "all",
        min_likes: int = 1,
        user_id: Optional[int] = None
    ) -> dict:
        """Get popular episodes sorted by like count."""
        # Build subquery for like counts
        like_counts = (
            select(
                EpisodeLike.episode_id,
                func.count().label("like_count")
            )
            .group_by(EpisodeLike.episode_id)
        )

        # Apply time window filter
        if time_window == "24h":
            cutoff = datetime.utcnow() - timedelta(hours=24)
            like_counts = like_counts.where(EpisodeLike.created_at >= cutoff)
        elif time_window == "7d":
            cutoff = datetime.utcnow() - timedelta(days=7)
            like_counts = like_counts.where(EpisodeLike.created_at >= cutoff)
        elif time_window == "30d":
            cutoff = datetime.utcnow() - timedelta(days=30)
            like_counts = like_counts.where(EpisodeLike.created_at >= cutoff)

        # Apply min likes filter
        like_counts = like_counts.having(func.count() >= min_likes)

        like_counts_subq = like_counts.subquery()

        # Join with episodes
        query = (
            select(Episode, like_counts_subq.c.like_count)
            .join(like_counts_subq, Episode.episode_id == like_counts_subq.c.episode_id)
            .order_by(like_counts_subq.c.like_count.desc())
        )

        # Filter out private episodes if unauthenticated
        if not user_id:
            query = query.join(Podcast).where(Podcast.is_public == True)

        # Get total count
        count_query = select(func.count()).select_from(like_counts_subq)
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()

        # Apply pagination
        query = query.limit(limit).offset(offset)

        # Execute
        result = await self.db.execute(query)
        items = result.all()

        return {
            "items": items,
            "total": total,
            "limit": limit,
            "offset": offset
        }

    async def _get_like_count(self, episode_id: int) -> int:
        """Get total like count for an episode."""
        result = await self.db.execute(
            select(func.count()).select_from(EpisodeLike).where(
                EpisodeLike.episode_id == episode_id
            )
        )
        return result.scalar() or 0

    async def _get_episode(self, episode_id: int) -> Episode:
        """Get episode by ID or raise 404."""
        result = await self.db.execute(
            select(Episode).where(Episode.episode_id == episode_id)
        )
        episode = result.scalar_one_or_none()
        if not episode:
            raise HTTPException(404, f"Episode {episode_id} not found")
        return episode

    async def _get_episode_with_access_check(
        self,
        episode_id: int,
        user_id: int
    ) -> Episode:
        """Get episode and validate user has access."""
        episode = await self._get_episode(episode_id)

        # Check if episode is private
        if not episode.podcast.is_public:
            if episode.podcast.user_id != user_id:
                raise HTTPException(403, "Cannot like private episode")

        return episode

    async def _get_trending_rank(self, episode_id: int) -> Optional[int]:
        """Get trending rank (1-100) or None if not in top 100."""
        # Query for top 100 episodes by likes in last 7 days
        cutoff = datetime.utcnow() - timedelta(days=7)

        # Subquery for like counts
        like_counts = (
            select(
                EpisodeLike.episode_id,
                func.count().label("like_count")
            )
            .where(EpisodeLike.created_at >= cutoff)
            .group_by(EpisodeLike.episode_id)
            .order_by(func.count().desc())
            .limit(100)
        ).subquery()

        # Find rank
        result = await self.db.execute(
            select(like_counts.c.episode_id).order_by(like_counts.c.like_count.desc())
        )
        top_episodes = [row[0] for row in result.all()]

        if episode_id in top_episodes:
            return top_episodes.index(episode_id) + 1
        return None
```

### 7.2 Models

#### File: `backend/app/models/episode_like.py`

```python
from sqlalchemy import Column, Integer, ForeignKey, TIMESTAMP, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class EpisodeLike(Base):
    __tablename__ = "episode_likes"

    like_id = Column(Integer, primary_key=True, autoincrement=True)
    episode_id = Column(Integer, ForeignKey("episodes.episode_id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    # Relationships
    episode = relationship("Episode", back_populates="likes")
    user = relationship("User", back_populates="liked_episodes")

    # Constraints
    __table_args__ = (
        UniqueConstraint("episode_id", "user_id", name="uq_episode_likes_episode_user"),
        Index("idx_episode_likes_episode_id", "episode_id"),
        Index("idx_episode_likes_user_id", "user_id"),
        Index("idx_episode_likes_created_at", "created_at"),
    )

    def __repr__(self):
        return f"<EpisodeLike(like_id={self.like_id}, episode_id={self.episode_id}, user_id={self.user_id})>"
```

### 7.3 API Router

#### File: `backend/app/api/v1/episode_likes.py`

```python
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from app.core.database import get_db
from app.core.security import get_current_user, get_optional_user
from app.models.user import User
from app.services.episode_like_service import EpisodeLikeService
from app.schemas.episode_like import (
    EpisodeLikeResponse,
    EpisodeLikeStatusResponse,
    LikedEpisodeResponse,
    PopularEpisodeResponse
)

router = APIRouter(prefix="/api/v1", tags=["Episode Likes"])

@router.post(
    "/episodes/{episode_id}/like",
    response_model=EpisodeLikeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Like an episode",
    description="Like an episode (idempotent - multiple requests create only 1 like)"
)
async def like_episode(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Like an episode."""
    service = EpisodeLikeService(db)
    is_new, like_count = await service.like_episode(episode_id, current_user.user_id)

    return EpisodeLikeResponse(
        episode_id=episode_id,
        user_id=current_user.user_id,
        liked=True,
        like_count=like_count,
        created_at=datetime.utcnow(),
        message="Episode already liked" if not is_new else None
    )

@router.delete(
    "/episodes/{episode_id}/like",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Unlike an episode",
    description="Remove like from an episode (idempotent - no error if not liked)"
)
async def unlike_episode(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Unlike an episode."""
    service = EpisodeLikeService(db)
    await service.unlike_episode(episode_id, current_user.user_id)
    return None

@router.get(
    "/episodes/{episode_id}/likes",
    response_model=EpisodeLikeStatusResponse,
    summary="Get episode like status",
    description="Get like count and authenticated user's like status"
)
async def get_episode_like_status(
    episode_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db)
):
    """Get like status for an episode."""
    service = EpisodeLikeService(db)
    user_id = current_user.user_id if current_user else None
    status_data = await service.get_like_status(episode_id, user_id)
    return EpisodeLikeStatusResponse(**status_data)

@router.get(
    "/users/me/liked-episodes",
    response_model=dict,
    summary="Get user's liked episodes",
    description="Retrieve paginated list of episodes user has liked"
)
async def get_liked_episodes(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    order_by: str = Query("liked_at", regex="^(liked_at|episode_date)$"),
    order_direction: str = Query("desc", regex="^(asc|desc)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get episodes user has liked."""
    service = EpisodeLikeService(db)
    return await service.get_liked_episodes(
        user_id=current_user.user_id,
        limit=limit,
        offset=offset,
        order_by=order_by,
        order_direction=order_direction
    )

@router.get(
    "/episodes/popular",
    response_model=dict,
    summary="Get popular episodes",
    description="Retrieve episodes sorted by like count (trending)"
)
async def get_popular_episodes(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    time_window: str = Query("all", regex="^(24h|7d|30d|all)$"),
    min_likes: int = Query(1, ge=1),
    current_user: Optional[User] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db)
):
    """Get popular episodes."""
    service = EpisodeLikeService(db)
    user_id = current_user.user_id if current_user else None
    return await service.get_popular_episodes(
        limit=limit,
        offset=offset,
        time_window=time_window,
        min_likes=min_likes,
        user_id=user_id
    )
```

---

## 8. Performance Considerations

### 8.1 Database Indexes

**Critical Indexes**:
1. `(episode_id, user_id)` UNIQUE - Fast like existence checks
2. `(episode_id)` - Fast like count queries
3. `(user_id)` - Fast user's liked episodes queries
4. `(created_at)` - Fast trending/recent likes queries

**Query Performance Targets**:
- Like count query: <50ms p95
- Like/unlike action: <100ms p95
- Popular episodes query: <200ms p95 (with caching)

### 8.2 Caching Strategy

**Cache Popular Episodes**:
- Cache key: `popular_episodes:{time_window}:{min_likes}`
- TTL: 5 minutes
- Reduces database load for high-traffic pages
- Invalidate on new likes (or accept 5-minute stale data)

**Cache Like Counts**:
- Cache key: `episode_like_count:{episode_id}`
- TTL: 1 minute
- Balance between freshness and performance

### 8.3 Optimization for Scale

**If like counts become denormalized** (Option B from section 2.2):
- Use database trigger to update `episodes.like_count` column
- Or use application-level async task
- Trade-off: Faster reads, more complex writes

**Database Trigger Example** (future optimization):
```sql
CREATE OR REPLACE FUNCTION update_episode_like_count()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        UPDATE episodes SET like_count = like_count + 1 WHERE episode_id = NEW.episode_id;
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE episodes SET like_count = like_count - 1 WHERE episode_id = OLD.episode_id;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_update_episode_like_count
AFTER INSERT OR DELETE ON episode_likes
FOR EACH ROW EXECUTE FUNCTION update_episode_like_count();
```

---

## 9. Rollback Procedures

### 9.1 Database Rollback

**If migration causes issues**:
```bash
# Rollback migration
alembic downgrade -1

# Verify rollback successful
alembic current
```

### 9.2 Application Rollback

**If API endpoints have bugs**:
1. Revert code changes via git
2. Redeploy previous version
3. Database migration remains (no data loss)
4. Re-apply migration in next release

### 9.3 Data Recovery

**If likes accidentally deleted**:
- Restore from database backup
- No automatic undo mechanism (likes are hard-deleted)
- Prevent accidental deletes via authorization checks

---

## 10. Documentation Updates

### 10.1 Required Documentation Updates

**File**: `docs/db_datamodel.md`

**Updates**:
1. Add `episode_likes` table to "Table Count" in header (43 tables total)
2. Add `episode_likes` table documentation in "Episodes & Audio Tables" section
3. Update `episodes` table "Referenced By" section (add episode_likes)
4. Update `users` table "Referenced By" section (add episode_likes)

**File**: `docs/api-design.md`

**Updates**:
1. Add 5 new endpoints to "Implemented Endpoint Summary" table
2. Add detailed endpoint specifications for each new endpoint
3. Update existing episode endpoint documentation (add like_count fields)
4. Add examples of like-related API calls

---

## 11. Monitoring & Observability

### 11.1 Metrics to Track

**Like Actions**:
- `episode_likes_created_total` (counter)
- `episode_likes_deleted_total` (counter)
- `episode_like_action_duration_seconds` (histogram)

**API Performance**:
- `episode_like_api_request_duration_seconds` (histogram)
- `episode_like_api_errors_total` (counter)

**Popularity Tracking**:
- `most_liked_episodes` (gauge, top 10 episode IDs by like count)
- `like_count_distribution` (histogram)

### 11.2 Logging

**Structured Logs** (structlog):
```python
logger.info(
    "episode_liked",
    episode_id=episode_id,
    user_id=user_id,
    like_count=like_count,
    is_new_like=is_new
)

logger.info(
    "episode_unliked",
    episode_id=episode_id,
    user_id=user_id,
    like_count=like_count
)
```

---

## 12. Future Enhancements

**Out of scope for Part 1, but documented for future**:

1. **Reaction Types** (F038):
   - Multiple reaction types (heart, fire, laugh, etc.)
   - Replace single like with reaction_type enum

2. **Like Notifications** (F048):
   - Notify podcast creators when episode reaches like milestones
   - Email/in-app notifications

3. **Like Activity Feed** (F049):
   - Timeline of user like activity
   - "Friends also liked" social features

4. **Trending Algorithm** (F050):
   - Weighted trending score (likes + recency + listen time)
   - Machine learning-based recommendations

5. **Like Analytics** (F051):
   - Dashboard for podcast creators
   - Like demographics, time patterns, etc.

---

## 13. Summary

**F037-Part1 delivers**:
- ✅ Complete backend infrastructure for episode likes
- ✅ 5 new REST API endpoints with full CRUD
- ✅ Database schema with proper indexes and constraints
- ✅ Service layer with business logic
- ✅ Comprehensive test coverage (85%+)
- ✅ Security: Authentication, authorization, rate limiting
- ✅ Performance: <100ms p95 for like actions
- ✅ Documentation: db_datamodel.md, api-design.md updated

**Ready for**:
- F037-Part2: Frontend Integration (React components, TanStack Query, UI/UX)

---

**Document End**
