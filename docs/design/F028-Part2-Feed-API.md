# F028-Part2: User Feed API & Episode Query Logic

**Feature ID**: F028-Part2
**Feature Name**: User Feed API & Episode Query Logic
**Part**: 2 of 3 (depends on Part 1: Subscription System)
**Status**: Design Complete, Implementation Pending
**Created**: 2025-11-09
**Last Updated**: 2025-11-09
**Owner**: AI Development Team

---

## Table of Contents

1. [Overview](#1-overview)
2. [Dependencies](#2-dependencies)
3. [Database Changes](#3-database-changes)
4. [Service Layer](#4-service-layer)
5. [API Endpoints](#5-api-endpoints)
6. [Business Logic](#6-business-logic)
7. [Performance Optimization](#7-performance-optimization)
8. [Security Considerations](#8-security-considerations)
9. [Testing Requirements](#9-testing-requirements)
10. [Error Handling](#10-error-handling)
11. [Observability](#11-observability)
12. [Migration Strategy](#12-migration-strategy)
13. [Code Examples](#13-code-examples)
14. [Integration Points](#14-integration-points)
15. [Acceptance Criteria](#15-acceptance-criteria)

---

## 1. Overview

### 1.1 Purpose

Part 2 implements the **Episode Feed API** - the core functionality that allows users to retrieve a personalized feed of new episodes from their subscribed podcasts. This part builds on Part 1's subscription system to provide:

- Efficient episode feed queries with JOIN operations
- Pagination, filtering, and sorting capabilities
- Feed statistics and unread counts
- Performance-optimized SQL queries
- Caching layer for frequently accessed data

### 1.2 Scope

**In Scope**:
- `EpisodeFeedService` implementation with feed query logic
- 2 API endpoints: `/users/me/feed` and `/users/me/feed/stats`
- Efficient SQL queries using SQLAlchemy
- Pagination (limit/offset and cursor-based)
- Filtering (podcast, date range, status)
- Sorting (newest first, oldest first, podcast name)
- Redis caching for feed results
- Feed statistics computation
- Integration with Part 1's subscription system

**Out of Scope**:
- Frontend UI components (Part 3)
- Read/unread tracking (future feature)
- Feed personalization/recommendations (future feature)
- Push notifications (separate feature)

### 1.3 Success Metrics

- Feed query performance: p95 < 100ms, p99 < 200ms
- Cache hit rate: > 80% for feed queries
- Support pagination up to 10,000 episodes per user
- Zero N+1 query problems (verified via query logging)
- 85%+ test coverage
- All security checks pass (SQL injection, authorization)

---

## 2. Dependencies

### 2.1 Required Implementations

**CRITICAL**: Part 2 **depends on Part 1** being fully implemented first:

- ✅ `user_podcast_subscriptions` table exists
- ✅ `SubscriptionService.get_user_subscriptions()` method available
- ✅ Subscription API endpoints operational

### 2.2 Existing Database Tables

Part 2 queries these existing tables (no modifications needed):

| Table | Purpose | Key Columns |
|-------|---------|-------------|
| `user_podcast_subscriptions` | Subscription relationships | user_id, podcast_id, subscribed_at |
| `episodes` | Episode data | episode_id, podcast_id, title, status, published_at |
| `podcasts` | Podcast metadata | podcast_id, title, cover_image, status |
| `users` | User accounts | user_id, email, first_name |

### 2.3 External Dependencies

- **Redis**: For caching feed results and statistics
- **PostgreSQL**: For complex JOIN queries with indexing
- **FastAPI**: For async API endpoints
- **SQLAlchemy 2.0**: For async ORM queries
- **Pydantic V2**: For request/response validation

---

## 3. Database Changes

### 3.1 Schema Modifications

**No new tables or columns required**. Part 2 uses existing schema with optimized queries.

### 3.2 Index Optimization

**Verify these indexes exist** (should be present from initial schema):

```sql
-- episodes table indexes (critical for feed performance)
CREATE INDEX idx_episodes_podcast_id ON episodes(podcast_id);
CREATE INDEX idx_episodes_published_at ON episodes(published_at DESC);
CREATE INDEX idx_episodes_status ON episodes(status);
CREATE INDEX idx_episodes_podcast_published ON episodes(podcast_id, published_at DESC);

-- user_podcast_subscriptions indexes (from Part 1)
CREATE INDEX idx_subscriptions_user_id ON user_podcast_subscriptions(user_id);
CREATE INDEX idx_subscriptions_user_podcast ON user_podcast_subscriptions(user_id, subscribed_at);
```

**Performance Note**: The composite index `idx_episodes_podcast_published` is critical for efficient feed queries that filter by podcast and sort by publication date.

### 3.3 Query Patterns

**Primary Feed Query** (optimized with JOIN):

```sql
SELECT
    e.episode_id,
    e.title AS episode_title,
    e.description AS episode_description,
    e.published_at,
    e.duration_seconds,
    e.status AS episode_status,
    p.podcast_id,
    p.title AS podcast_title,
    p.cover_image AS podcast_cover,
    ups.subscribed_at
FROM episodes e
INNER JOIN podcasts p ON e.podcast_id = p.podcast_id
INNER JOIN user_podcast_subscriptions ups ON p.podcast_id = ups.podcast_id
WHERE
    ups.user_id = :user_id
    AND e.status = 'completed'
    AND p.status IN ('active', 'public')
    AND e.published_at >= ups.subscribed_at  -- Only episodes after subscription
ORDER BY e.published_at DESC
LIMIT :limit OFFSET :offset;
```

**Statistics Query**:

```sql
SELECT
    COUNT(DISTINCT e.episode_id) AS total_episodes,
    COUNT(DISTINCT p.podcast_id) AS subscribed_podcasts,
    MAX(e.published_at) AS latest_episode_date
FROM episodes e
INNER JOIN podcasts p ON e.podcast_id = p.podcast_id
INNER JOIN user_podcast_subscriptions ups ON p.podcast_id = ups.podcast_id
WHERE
    ups.user_id = :user_id
    AND e.status = 'completed'
    AND e.published_at >= ups.subscribed_at;
```

---

## 4. Service Layer

### 4.1 EpisodeFeedService

**File**: `backend/app/services/episode_feed_service.py`

**Purpose**: Handles all episode feed query logic, caching, and statistics computation.

**Methods**:

```python
class EpisodeFeedService:
    """Service for managing user episode feeds"""

    def __init__(self, db: AsyncSession, redis_client: Redis):
        self.db = db
        self.redis = redis_client
        self.cache_ttl = 300  # 5 minutes

    async def get_user_feed(
        self,
        user_id: int,
        limit: int = 20,
        offset: int = 0,
        podcast_id: Optional[int] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        sort_by: str = "newest",
    ) -> dict:
        """
        Get paginated episode feed for user's subscribed podcasts.

        Args:
            user_id: User ID
            limit: Number of episodes per page (max 100)
            offset: Offset for pagination
            podcast_id: Filter by specific podcast (optional)
            start_date: Filter episodes published after this date (optional)
            end_date: Filter episodes published before this date (optional)
            sort_by: Sort order - "newest", "oldest", "podcast_name"

        Returns:
            {
                "episodes": [EpisodeFeedItem],
                "total_count": int,
                "has_more": bool,
                "next_offset": int | None
            }

        Raises:
            ValueError: If invalid parameters
            DatabaseError: If query fails
        """

    async def get_feed_stats(self, user_id: int) -> dict:
        """
        Get feed statistics for user.

        Args:
            user_id: User ID

        Returns:
            {
                "total_episodes": int,
                "subscribed_podcasts": int,
                "latest_episode_date": datetime | None,
                "episodes_this_week": int,
                "episodes_today": int
            }
        """

    async def invalidate_user_feed_cache(self, user_id: int) -> None:
        """
        Invalidate cached feed data for user.
        Called when user subscribes/unsubscribes.
        """

    async def _build_feed_query(
        self,
        user_id: int,
        podcast_id: Optional[int],
        start_date: Optional[datetime],
        end_date: Optional[datetime],
        sort_by: str,
    ) -> Select:
        """Build SQLAlchemy query for feed retrieval"""

    async def _get_cached_feed(self, cache_key: str) -> Optional[dict]:
        """Retrieve cached feed from Redis"""

    async def _set_cached_feed(self, cache_key: str, data: dict) -> None:
        """Store feed in Redis cache"""

    def _generate_cache_key(self, user_id: int, params: dict) -> str:
        """Generate Redis cache key for feed query"""
```

### 4.2 Service Dependencies

**Injected Dependencies**:
- `AsyncSession`: Database session
- `Redis`: Redis client for caching
- `SubscriptionService` (from Part 1): For subscription validation

**Configuration**:
```python
# backend/app/core/config.py additions
class Settings(BaseSettings):
    FEED_DEFAULT_PAGE_SIZE: int = 20
    FEED_MAX_PAGE_SIZE: int = 100
    FEED_CACHE_TTL_SECONDS: int = 300
    FEED_STATS_CACHE_TTL_SECONDS: int = 600
```

---

## 5. API Endpoints

### 5.1 GET /api/v1/users/me/feed

**Purpose**: Retrieve paginated episode feed for authenticated user

**Authentication**: Required (JWT)

**Request Parameters** (Query Strings):

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `limit` | integer | No | 20 | Episodes per page (max 100) |
| `offset` | integer | No | 0 | Pagination offset |
| `podcast_id` | integer | No | null | Filter by podcast |
| `start_date` | ISO 8601 | No | null | Filter published >= this date |
| `end_date` | ISO 8601 | No | null | Filter published <= this date |
| `sort_by` | string | No | "newest" | Sort: "newest", "oldest", "podcast_name" |

**Request Example**:

```bash
GET /api/v1/users/me/feed?limit=20&offset=0&sort_by=newest
Authorization: Bearer <jwt_token>
```

**Response Schema** (200 OK):

```json
{
  "episodes": [
    {
      "episodeId": 123,
      "episodeTitle": "Daily Tech News - November 9, 2025",
      "episodeDescription": "Today's top technology stories...",
      "publishedAt": "2025-11-09T09:00:00Z",
      "durationSeconds": 900,
      "episodeStatus": "completed",
      "podcast": {
        "podcastId": 45,
        "podcastTitle": "Tech News Daily",
        "podcastCover": "https://cdn.podforger.com/covers/45.jpg"
      },
      "subscribedAt": "2025-11-01T10:30:00Z"
    }
  ],
  "totalCount": 150,
  "hasMore": true,
  "nextOffset": 20
}
```

**Response Fields**:

| Field | Type | Description |
|-------|------|-------------|
| `episodes` | array | Episode feed items (see below) |
| `totalCount` | integer | Total episodes matching filters |
| `hasMore` | boolean | Whether more episodes available |
| `nextOffset` | integer\|null | Next offset for pagination |

**Episode Feed Item Fields**:

| Field | Type | Description |
|-------|------|-------------|
| `episodeId` | integer | Episode ID |
| `episodeTitle` | string | Episode title |
| `episodeDescription` | string | Episode description |
| `publishedAt` | ISO 8601 | Publication timestamp |
| `durationSeconds` | integer | Episode duration in seconds |
| `episodeStatus` | string | Episode status ("completed") |
| `podcast` | object | Podcast metadata |
| `podcast.podcastId` | integer | Podcast ID |
| `podcast.podcastTitle` | string | Podcast title |
| `podcast.podcastCover` | string | Cover image URL |
| `subscribedAt` | ISO 8601 | When user subscribed to this podcast |

**Error Responses**:

| Status Code | Error Code | Description |
|-------------|------------|-------------|
| 401 | `unauthorized` | Missing or invalid JWT token |
| 400 | `invalid_limit` | Limit exceeds maximum (100) |
| 400 | `invalid_date_range` | start_date > end_date |
| 400 | `invalid_sort_by` | Invalid sort_by value |
| 404 | `podcast_not_found` | Podcast ID doesn't exist (when filtering) |
| 500 | `database_error` | Database query failed |

**Error Response Example** (400 Bad Request):

```json
{
  "detail": {
    "errorCode": "invalid_limit",
    "message": "Limit cannot exceed 100",
    "field": "limit",
    "providedValue": 500
  }
}
```

### 5.2 GET /api/v1/users/me/feed/stats

**Purpose**: Get feed statistics for authenticated user

**Authentication**: Required (JWT)

**Request Example**:

```bash
GET /api/v1/users/me/feed/stats
Authorization: Bearer <jwt_token>
```

**Response Schema** (200 OK):

```json
{
  "totalEpisodes": 150,
  "subscribedPodcasts": 12,
  "latestEpisodeDate": "2025-11-09T09:00:00Z",
  "episodesToday": 5,
  "episodesThisWeek": 42
}
```

**Response Fields**:

| Field | Type | Description |
|-------|------|-------------|
| `totalEpisodes` | integer | Total episodes in feed |
| `subscribedPodcasts` | integer | Number of subscribed podcasts |
| `latestEpisodeDate` | ISO 8601\|null | Most recent episode date |
| `episodesToday` | integer | Episodes published today |
| `episodesThisWeek` | integer | Episodes published this week |

**Error Responses**:

| Status Code | Error Code | Description |
|-------------|------------|-------------|
| 401 | `unauthorized` | Missing or invalid JWT token |
| 500 | `database_error` | Database query failed |

---

## 6. Business Logic

### 6.1 Feed Query Rules

**Episode Inclusion Criteria**:

1. **Subscription Filter**: Only episodes from podcasts the user is subscribed to
2. **Publication Date Filter**: Only episodes published **after** the subscription date
   - Rationale: Users shouldn't see backlog of old episodes on subscription
   - Exception: User can manually adjust `start_date` query param to see older episodes
3. **Status Filter**: Only episodes with `status = 'completed'`
   - Excludes: pending, generating, failed episodes
4. **Podcast Status Filter**: Only episodes from podcasts with `status IN ('active', 'public')`
   - Excludes: archived, private podcasts

**Pseudo-code**:

```python
def should_include_episode(episode, subscription):
    return (
        episode.status == "completed"
        and episode.podcast.status in ["active", "public"]
        and episode.published_at >= subscription.subscribed_at
    )
```

### 6.2 Pagination Strategy

**Offset-Based Pagination** (default):

- Simple implementation with `LIMIT` and `OFFSET`
- Suitable for small to medium feeds (< 10,000 episodes)
- Trade-off: Performance degrades with large offsets

**Query**:
```sql
SELECT ... LIMIT 20 OFFSET 60;  -- Page 4 (offset = limit * page_number)
```

**Cursor-Based Pagination** (future enhancement):

- Use `published_at` + `episode_id` as cursor
- Better performance for large feeds
- More complex implementation

### 6.3 Sorting Options

| Sort By | SQL ORDER BY | Use Case |
|---------|--------------|----------|
| `newest` | `published_at DESC, episode_id DESC` | Default, chronological feed |
| `oldest` | `published_at ASC, episode_id ASC` | Catch up on oldest episodes first |
| `podcast_name` | `podcast_title ASC, published_at DESC` | Group by podcast |

**Tie-Breaker**: Always include `episode_id` in sort to ensure deterministic ordering.

### 6.4 Caching Strategy

**Cache Key Format**:
```
feed:user:{user_id}:limit:{limit}:offset:{offset}:podcast:{podcast_id}:sort:{sort_by}:dates:{start_date}:{end_date}
```

**Cache Invalidation**:
- On user subscribe/unsubscribe → invalidate all feed caches for that user
- On new episode published → invalidate caches for podcast's subscribers
- TTL-based expiration: 5 minutes for feed, 10 minutes for stats

**Cache Hit/Miss Flow**:
```
1. Generate cache key from request params
2. Try to fetch from Redis
3. If HIT: Return cached data
4. If MISS:
   a. Execute database query
   b. Store result in Redis with TTL
   c. Return result
```

---

## 7. Performance Optimization

### 7.1 Query Optimization

**N+1 Query Prevention**:

Use `selectinload()` or `joinedload()` to eager-load relationships:

```python
from sqlalchemy.orm import selectinload

query = (
    select(Episode)
    .join(Podcast)
    .join(UserPodcastSubscription)
    .options(selectinload(Episode.podcast))  # Eager load podcast relationship
    .where(UserPodcastSubscription.user_id == user_id)
)
```

**Index Usage Verification**:

```sql
EXPLAIN ANALYZE
SELECT ... FROM episodes e
INNER JOIN podcasts p ON e.podcast_id = p.podcast_id
INNER JOIN user_podcast_subscriptions ups ON p.podcast_id = ups.podcast_id
WHERE ups.user_id = 123
ORDER BY e.published_at DESC
LIMIT 20;

-- Expected: Index Scan using idx_episodes_podcast_published
-- BAD: Seq Scan on episodes
```

### 7.2 Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Feed query (p95) | < 100ms | Prometheus histogram |
| Feed query (p99) | < 200ms | Prometheus histogram |
| Stats query (p95) | < 50ms | Prometheus histogram |
| Cache hit rate | > 80% | Redis INFO stats |
| Database connections | < 20 active | PostgreSQL pg_stat_activity |

### 7.3 Load Testing

**Scenarios**:

1. **Baseline**: 100 concurrent users, 20 episodes/page
2. **Heavy Load**: 500 concurrent users, mixed page sizes
3. **Large Feed**: Single user with 10,000 episodes

**Load Test Script** (using Locust):

```python
from locust import HttpUser, task, between

class FeedUser(HttpUser):
    wait_time = between(1, 3)

    @task(3)
    def get_feed(self):
        self.client.get("/api/v1/users/me/feed?limit=20&offset=0")

    @task(1)
    def get_stats(self):
        self.client.get("/api/v1/users/me/feed/stats")
```

**Acceptance Criteria**:
- No errors under 500 concurrent users
- p95 latency < 100ms
- No database connection exhaustion

---

## 8. Security Considerations

### 8.1 SQL Injection Prevention

**NEVER** use string interpolation for SQL:

```python
# ❌ WRONG - SQL injection vulnerability
query = f"SELECT * FROM episodes WHERE user_id = {user_id}"

# ✅ RIGHT - Use SQLAlchemy parameter binding
query = select(Episode).where(Episode.user_id == user_id)
```

**Validation**: All input parameters sanitized via Pydantic schemas.

### 8.2 Authorization

**Rule**: Users can **only** access their own feed.

**Enforcement**:

```python
@router.get("/users/me/feed")
async def get_feed(
    current_user: User = Depends(get_current_user),  # JWT auth
    limit: int = Query(20, le=100),
    db: AsyncSession = Depends(get_db),
):
    # current_user extracted from JWT - user cannot spoof user_id
    service = EpisodeFeedService(db)
    return await service.get_user_feed(user_id=current_user.user_id, limit=limit)
```

**Attack Prevention**:
- ❌ User cannot access other users' feeds via parameter tampering
- ❌ User cannot bypass pagination limits
- ❌ User cannot inject SQL via filter parameters

### 8.3 Rate Limiting

**Apply rate limits** (using existing rate limiting infrastructure):

| Endpoint | Limit | Window |
|----------|-------|--------|
| `/users/me/feed` | 100 requests | 1 minute |
| `/users/me/feed/stats` | 50 requests | 1 minute |

**Rationale**: Prevent abuse and cache exhaustion.

### 8.4 Data Exposure

**Only expose necessary fields**:

- ❌ Do NOT expose: Internal IDs, user emails, private podcast data
- ✅ DO expose: Public podcast metadata, episode details, publication dates

**Privacy Rule**: If a podcast becomes private after subscription, exclude its episodes from feed (implemented via `podcast.status` filter).

---

## 9. Testing Requirements

### 9.1 Unit Tests (35 tests)

**EpisodeFeedService Tests** (25 tests):

```python
# tests/unit/services/test_episode_feed_service.py

class TestEpisodeFeedService:
    @pytest.mark.asyncio
    async def test_get_user_feed_returns_episodes_from_subscribed_podcasts(self):
        """Should return only episodes from user's subscriptions"""

    @pytest.mark.asyncio
    async def test_get_user_feed_excludes_episodes_before_subscription_date(self):
        """Should exclude episodes published before subscription"""

    @pytest.mark.asyncio
    async def test_get_user_feed_filters_by_podcast_id(self):
        """Should filter episodes by podcast when podcast_id provided"""

    @pytest.mark.asyncio
    async def test_get_user_feed_filters_by_date_range(self):
        """Should filter episodes by start_date and end_date"""

    @pytest.mark.asyncio
    async def test_get_user_feed_sorts_by_newest_first(self):
        """Should sort episodes by published_at DESC when sort_by='newest'"""

    @pytest.mark.asyncio
    async def test_get_user_feed_sorts_by_oldest_first(self):
        """Should sort episodes by published_at ASC when sort_by='oldest'"""

    @pytest.mark.asyncio
    async def test_get_user_feed_paginates_correctly(self):
        """Should return correct episodes with limit and offset"""

    @pytest.mark.asyncio
    async def test_get_user_feed_returns_total_count(self):
        """Should return total count of episodes matching filters"""

    @pytest.mark.asyncio
    async def test_get_user_feed_sets_has_more_flag(self):
        """Should set hasMore=true when more episodes available"""

    @pytest.mark.asyncio
    async def test_get_user_feed_returns_next_offset(self):
        """Should return next offset for pagination"""

    @pytest.mark.asyncio
    async def test_get_user_feed_uses_cache_on_repeated_calls(self):
        """Should return cached result on second call with same params"""

    @pytest.mark.asyncio
    async def test_get_user_feed_excludes_incomplete_episodes(self):
        """Should exclude episodes with status != 'completed'"""

    @pytest.mark.asyncio
    async def test_get_user_feed_excludes_private_podcasts(self):
        """Should exclude episodes from archived/private podcasts"""

    @pytest.mark.asyncio
    async def test_get_user_feed_handles_empty_subscriptions(self):
        """Should return empty list when user has no subscriptions"""

    @pytest.mark.asyncio
    async def test_get_user_feed_validates_limit_max(self):
        """Should raise error if limit > 100"""

    @pytest.mark.asyncio
    async def test_get_user_feed_validates_date_range(self):
        """Should raise error if start_date > end_date"""

    @pytest.mark.asyncio
    async def test_get_feed_stats_returns_correct_counts(self):
        """Should return accurate episode and podcast counts"""

    @pytest.mark.asyncio
    async def test_get_feed_stats_calculates_today_count(self):
        """Should count episodes published today"""

    @pytest.mark.asyncio
    async def test_get_feed_stats_calculates_week_count(self):
        """Should count episodes published in last 7 days"""

    @pytest.mark.asyncio
    async def test_get_feed_stats_returns_latest_episode_date(self):
        """Should return most recent episode publication date"""

    @pytest.mark.asyncio
    async def test_invalidate_user_feed_cache_clears_cache(self):
        """Should remove cached feed data for user"""

    @pytest.mark.asyncio
    async def test_generate_cache_key_includes_all_params(self):
        """Should generate unique cache keys for different params"""

    @pytest.mark.asyncio
    async def test_feed_query_uses_eager_loading(self):
        """Should use selectinload to prevent N+1 queries"""

    @pytest.mark.asyncio
    async def test_feed_query_handles_database_error(self):
        """Should raise DatabaseError when query fails"""

    @pytest.mark.asyncio
    async def test_feed_stats_uses_cache(self):
        """Should cache statistics for 10 minutes"""
```

**Query Builder Tests** (10 tests):

```python
class TestFeedQueryBuilder:
    @pytest.mark.asyncio
    async def test_build_query_with_no_filters(self):
        """Should build query with only user_id filter"""

    @pytest.mark.asyncio
    async def test_build_query_with_podcast_filter(self):
        """Should add podcast_id WHERE clause"""

    @pytest.mark.asyncio
    async def test_build_query_with_date_filters(self):
        """Should add published_at range filters"""

    @pytest.mark.asyncio
    async def test_build_query_with_newest_sort(self):
        """Should order by published_at DESC"""

    @pytest.mark.asyncio
    async def test_build_query_with_oldest_sort(self):
        """Should order by published_at ASC"""

    @pytest.mark.asyncio
    async def test_build_query_with_podcast_name_sort(self):
        """Should order by podcast title then published_at"""

    @pytest.mark.asyncio
    async def test_query_includes_completed_status_filter(self):
        """Should filter episodes by status='completed'"""

    @pytest.mark.asyncio
    async def test_query_includes_podcast_status_filter(self):
        """Should filter podcasts by status IN ('active', 'public')"""

    @pytest.mark.asyncio
    async def test_query_joins_tables_correctly(self):
        """Should INNER JOIN episodes, podcasts, subscriptions"""

    @pytest.mark.asyncio
    async def test_query_includes_subscription_date_filter(self):
        """Should filter published_at >= subscribed_at"""
```

### 9.2 Integration Tests (25 tests)

**API Integration Tests** (20 tests):

```python
# tests/integration/api/test_feed_api.py

class TestFeedAPI:
    @pytest.mark.asyncio
    async def test_get_feed_returns_episodes(self, client, auth_token, test_user):
        """Should return episode feed for authenticated user"""

    @pytest.mark.asyncio
    async def test_get_feed_requires_authentication(self, client):
        """Should return 401 without valid JWT token"""

    @pytest.mark.asyncio
    async def test_get_feed_paginates_results(self, client, auth_token):
        """Should paginate with limit and offset"""

    @pytest.mark.asyncio
    async def test_get_feed_filters_by_podcast(self, client, auth_token, podcast):
        """Should filter episodes by podcast_id"""

    @pytest.mark.asyncio
    async def test_get_feed_filters_by_date_range(self, client, auth_token):
        """Should filter by start_date and end_date"""

    @pytest.mark.asyncio
    async def test_get_feed_sorts_by_newest(self, client, auth_token):
        """Should sort episodes newest first"""

    @pytest.mark.asyncio
    async def test_get_feed_sorts_by_oldest(self, client, auth_token):
        """Should sort episodes oldest first"""

    @pytest.mark.asyncio
    async def test_get_feed_validates_limit(self, client, auth_token):
        """Should return 400 when limit > 100"""

    @pytest.mark.asyncio
    async def test_get_feed_validates_date_range(self, client, auth_token):
        """Should return 400 when start_date > end_date"""

    @pytest.mark.asyncio
    async def test_get_feed_excludes_unsubscribed_podcasts(self, client, auth_token):
        """Should not return episodes from non-subscribed podcasts"""

    @pytest.mark.asyncio
    async def test_get_feed_excludes_episodes_before_subscription(self, client, auth_token):
        """Should exclude old episodes published before subscription"""

    @pytest.mark.asyncio
    async def test_get_feed_excludes_incomplete_episodes(self, client, auth_token):
        """Should exclude pending/failed episodes"""

    @pytest.mark.asyncio
    async def test_get_feed_excludes_private_podcasts(self, client, auth_token):
        """Should exclude episodes from private/archived podcasts"""

    @pytest.mark.asyncio
    async def test_get_feed_stats_returns_counts(self, client, auth_token):
        """Should return feed statistics"""

    @pytest.mark.asyncio
    async def test_get_feed_stats_requires_authentication(self, client):
        """Should return 401 without JWT"""

    @pytest.mark.asyncio
    async def test_feed_updates_when_new_episode_published(self, client, auth_token, podcast):
        """Should show new episode in feed after publication"""

    @pytest.mark.asyncio
    async def test_feed_updates_when_user_subscribes(self, client, auth_token, podcast):
        """Should include new podcast's episodes after subscription"""

    @pytest.mark.asyncio
    async def test_feed_updates_when_user_unsubscribes(self, client, auth_token, podcast):
        """Should exclude podcast's episodes after unsubscription"""

    @pytest.mark.asyncio
    async def test_feed_uses_cache(self, client, auth_token, redis_client):
        """Should cache feed results for 5 minutes"""

    @pytest.mark.asyncio
    async def test_feed_invalidates_cache_on_subscribe(self, client, auth_token, podcast):
        """Should clear cache when user subscribes to podcast"""
```

**Database Integration Tests** (5 tests):

```python
class TestFeedDatabase:
    @pytest.mark.asyncio
    async def test_feed_query_uses_indexes(self, db_session, test_user):
        """Should use correct indexes (verify with EXPLAIN)"""

    @pytest.mark.asyncio
    async def test_feed_query_no_n_plus_one(self, db_session, test_user):
        """Should execute constant queries regardless of result size"""

    @pytest.mark.asyncio
    async def test_feed_query_handles_large_feed(self, db_session, test_user):
        """Should handle 10,000+ episodes efficiently"""

    @pytest.mark.asyncio
    async def test_feed_query_handles_concurrent_requests(self, db_session):
        """Should handle multiple concurrent queries without deadlocks"""

    @pytest.mark.asyncio
    async def test_stats_query_performance(self, db_session, test_user):
        """Should compute stats in < 50ms"""
```

### 9.3 Performance Tests (10 tests)

**Load Tests** (5 tests):

```python
# tests/performance/test_feed_performance.py

class TestFeedPerformance:
    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_feed_query_latency_p95(self, benchmark):
        """Should return feed in < 100ms (p95)"""

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_feed_query_latency_p99(self, benchmark):
        """Should return feed in < 200ms (p99)"""

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_stats_query_latency(self, benchmark):
        """Should compute stats in < 50ms (p95)"""

    @pytest.mark.asyncio
    @pytest.mark.load
    async def test_concurrent_feed_requests(self, locust_runner):
        """Should handle 500 concurrent users without errors"""

    @pytest.mark.asyncio
    @pytest.mark.load
    async def test_cache_hit_rate(self, redis_client):
        """Should achieve > 80% cache hit rate"""
```

**Database Performance Tests** (5 tests):

```python
class TestDatabasePerformance:
    @pytest.mark.asyncio
    async def test_query_execution_plan(self, db_session):
        """Should use Index Scan (not Seq Scan)"""

    @pytest.mark.asyncio
    async def test_large_offset_performance(self, db_session):
        """Should handle offset=5000 within 200ms"""

    @pytest.mark.asyncio
    async def test_connection_pool_usage(self, db_engine):
        """Should not exceed 20 active connections"""

    @pytest.mark.asyncio
    async def test_transaction_rollback_performance(self, db_session):
        """Should rollback failed transactions quickly"""

    @pytest.mark.asyncio
    async def test_index_usage_verification(self, db_session):
        """Should verify all critical indexes are used"""
```

### 9.4 Test Coverage Requirements

**Minimum Coverage**: 85%

```bash
pytest --cov=app/services/episode_feed_service \
       --cov=app/api/v1/feed \
       --cov-report=html \
       --cov-report=term-missing \
       --cov-fail-under=85
```

**Critical Paths** (must be 100% covered):
- Authorization logic
- SQL query construction
- Cache invalidation
- Error handling
- Input validation

---

## 10. Error Handling

### 10.1 Error Response Format

**Standard Error Response**:

```json
{
  "detail": {
    "errorCode": "invalid_limit",
    "message": "Limit cannot exceed 100",
    "field": "limit",
    "providedValue": 500
  }
}
```

### 10.2 Error Codes

| Error Code | HTTP Status | Description | Recovery Action |
|------------|-------------|-------------|-----------------|
| `unauthorized` | 401 | Missing/invalid JWT | Re-authenticate |
| `invalid_limit` | 400 | Limit > 100 | Reduce limit |
| `invalid_offset` | 400 | Negative offset | Use offset >= 0 |
| `invalid_date_range` | 400 | start_date > end_date | Fix date range |
| `invalid_sort_by` | 400 | Unknown sort value | Use valid sort option |
| `podcast_not_found` | 404 | Podcast doesn't exist | Check podcast ID |
| `database_error` | 500 | Query failed | Retry with backoff |
| `redis_connection_error` | 500 | Cache unavailable | Fallback to DB query |

### 10.3 Exception Handling

```python
from app.core.exceptions import DatabaseError, ValidationError

class EpisodeFeedService:
    async def get_user_feed(self, user_id: int, limit: int, ...) -> dict:
        try:
            # Validate input
            if limit > 100:
                raise ValidationError("invalid_limit", "Limit cannot exceed 100", field="limit")

            # Execute query
            result = await self.db.execute(query)
            episodes = result.scalars().all()

        except SQLAlchemyError as e:
            logger.error(f"Database error in get_user_feed: {e}", extra={"user_id": user_id})
            raise DatabaseError("database_error", "Failed to retrieve feed") from e

        except RedisError as e:
            logger.warning(f"Redis error, falling back to DB: {e}")
            # Continue without cache

        except Exception as e:
            logger.exception(f"Unexpected error in get_user_feed: {e}")
            raise

        return {"episodes": episodes, ...}
```

---

## 11. Observability

### 11.1 Structured Logging

**Log Every Feed Request**:

```python
import structlog

logger = structlog.get_logger(__name__)

async def get_user_feed(self, user_id: int, limit: int, offset: int, ...) -> dict:
    logger.info(
        "feed_request_started",
        user_id=user_id,
        limit=limit,
        offset=offset,
        podcast_id=podcast_id,
        sort_by=sort_by,
    )

    start_time = time.time()
    result = await self._execute_query(...)
    duration_ms = (time.time() - start_time) * 1000

    logger.info(
        "feed_request_completed",
        user_id=user_id,
        duration_ms=duration_ms,
        episode_count=len(result["episodes"]),
        cache_hit=result.get("cache_hit", False),
    )

    return result
```

### 11.2 Metrics

**Prometheus Metrics**:

```python
from prometheus_client import Histogram, Counter

# Latency histogram
feed_request_duration = Histogram(
    "feed_request_duration_seconds",
    "Feed request latency",
    ["endpoint", "sort_by"],
)

# Cache hit/miss counter
feed_cache_hits = Counter(
    "feed_cache_hits_total",
    "Feed cache hits",
    ["cache_type"],  # feed, stats
)

feed_cache_misses = Counter(
    "feed_cache_misses_total",
    "Feed cache misses",
    ["cache_type"],
)

# Usage
with feed_request_duration.labels(endpoint="get_feed", sort_by=sort_by).time():
    result = await self._execute_query(...)

if cache_hit:
    feed_cache_hits.labels(cache_type="feed").inc()
else:
    feed_cache_misses.labels(cache_type="feed").inc()
```

**Grafana Dashboards**:
- Feed request latency (p50, p95, p99)
- Cache hit rate over time
- Requests per second
- Error rate by error code

### 11.3 Tracing

**Langfuse Tracing** (for future LLM integration):

Not applicable to Part 2 (no LLM usage). Will be relevant if adding feed personalization with LLMs in future.

---

## 12. Migration Strategy

### 12.1 Deployment Steps

**No Database Migrations Required** (using existing schema):

1. **Verify Indexes**:
   ```sql
   \d episodes;  -- Check indexes
   \d user_podcast_subscriptions;
   ```

2. **Deploy Service**:
   - Deploy `episode_feed_service.py`
   - Deploy API router `feed.py`

3. **Deploy API Endpoints**:
   - Enable `/users/me/feed` endpoint
   - Enable `/users/me/feed/stats` endpoint

4. **Monitor**:
   - Check Prometheus metrics for errors
   - Verify cache hit rate
   - Monitor query performance

### 12.2 Rollback Plan

**If Critical Issues Detected**:

1. Disable feed endpoints via feature flag
2. Investigate errors via structured logs
3. Fix and redeploy
4. Re-enable endpoints

**No data corruption risk** (read-only feature).

### 12.3 Feature Flags

```python
# backend/app/core/feature_flags.py
FEATURE_FLAGS = {
    "feed_api_enabled": True,  # Toggle feed endpoints
    "feed_caching_enabled": True,  # Toggle Redis caching
    "feed_stats_enabled": True,  # Toggle stats endpoint
}

# Usage in router
if not FEATURE_FLAGS["feed_api_enabled"]:
    raise HTTPException(503, "Feed API temporarily unavailable")
```

---

## 13. Code Examples

### 13.1 EpisodeFeedService Implementation

```python
# backend/app/services/episode_feed_service.py

from typing import Optional
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import selectinload
from redis.asyncio import Redis
import json
import hashlib

from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user_podcast_subscription import UserPodcastSubscription
from app.core.exceptions import ValidationError, DatabaseError
import structlog

logger = structlog.get_logger(__name__)


class EpisodeFeedService:
    """Service for managing user episode feeds"""

    def __init__(self, db: AsyncSession, redis_client: Optional[Redis] = None):
        self.db = db
        self.redis = redis_client
        self.cache_ttl = 300  # 5 minutes
        self.stats_cache_ttl = 600  # 10 minutes

    async def get_user_feed(
        self,
        user_id: int,
        limit: int = 20,
        offset: int = 0,
        podcast_id: Optional[int] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        sort_by: str = "newest",
    ) -> dict:
        """Get paginated episode feed for user's subscribed podcasts"""

        # Validate inputs
        if limit > 100:
            raise ValidationError("invalid_limit", "Limit cannot exceed 100", field="limit")
        if offset < 0:
            raise ValidationError("invalid_offset", "Offset cannot be negative", field="offset")
        if start_date and end_date and start_date > end_date:
            raise ValidationError("invalid_date_range", "start_date must be before end_date")
        if sort_by not in ["newest", "oldest", "podcast_name"]:
            raise ValidationError("invalid_sort_by", f"Invalid sort_by value: {sort_by}")

        logger.info(
            "feed_request_started",
            user_id=user_id,
            limit=limit,
            offset=offset,
            podcast_id=podcast_id,
            sort_by=sort_by,
        )

        # Try cache
        cache_key = self._generate_cache_key(user_id, {
            "limit": limit,
            "offset": offset,
            "podcast_id": podcast_id,
            "start_date": start_date,
            "end_date": end_date,
            "sort_by": sort_by,
        })

        cached_result = await self._get_cached_feed(cache_key)
        if cached_result:
            logger.info("feed_cache_hit", user_id=user_id, cache_key=cache_key)
            return cached_result

        # Build query
        query = await self._build_feed_query(
            user_id=user_id,
            podcast_id=podcast_id,
            start_date=start_date,
            end_date=end_date,
            sort_by=sort_by,
        )

        # Execute count query
        count_query = select(func.count()).select_from(query.alias())
        total_count = await self.db.scalar(count_query)

        # Execute paginated query
        paginated_query = query.limit(limit).offset(offset)
        result = await self.db.execute(paginated_query)
        episodes = result.scalars().all()

        # Format response
        response = {
            "episodes": [self._format_episode(ep) for ep in episodes],
            "total_count": total_count or 0,
            "has_more": (offset + limit) < (total_count or 0),
            "next_offset": offset + limit if (offset + limit) < (total_count or 0) else None,
        }

        # Cache result
        await self._set_cached_feed(cache_key, response)

        logger.info(
            "feed_request_completed",
            user_id=user_id,
            episode_count=len(episodes),
            total_count=total_count,
        )

        return response

    async def get_feed_stats(self, user_id: int) -> dict:
        """Get feed statistics for user"""

        cache_key = f"feed:stats:user:{user_id}"
        cached_stats = await self._get_cached_feed(cache_key)
        if cached_stats:
            return cached_stats

        # Query for stats
        today = datetime.utcnow().date()
        week_ago = datetime.utcnow() - timedelta(days=7)

        stats_query = (
            select(
                func.count(Episode.episode_id).label("total_episodes"),
                func.count(func.distinct(Podcast.podcast_id)).label("subscribed_podcasts"),
                func.max(Episode.published_at).label("latest_episode_date"),
            )
            .select_from(Episode)
            .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
            .join(UserPodcastSubscription, Podcast.podcast_id == UserPodcastSubscription.podcast_id)
            .where(
                and_(
                    UserPodcastSubscription.user_id == user_id,
                    Episode.status == "completed",
                    Podcast.status.in_(["active", "public"]),
                    Episode.published_at >= UserPodcastSubscription.subscribed_at,
                )
            )
        )

        result = await self.db.execute(stats_query)
        stats_row = result.one()

        # Count today's episodes
        today_query = select(func.count(Episode.episode_id)).where(
            and_(
                Episode.episode_id.in_(
                    select(Episode.episode_id)
                    .join(Podcast)
                    .join(UserPodcastSubscription)
                    .where(
                        and_(
                            UserPodcastSubscription.user_id == user_id,
                            Episode.status == "completed",
                            func.date(Episode.published_at) == today,
                        )
                    )
                )
            )
        )
        episodes_today = await self.db.scalar(today_query) or 0

        # Count this week's episodes
        week_query = select(func.count(Episode.episode_id)).where(
            and_(
                Episode.episode_id.in_(
                    select(Episode.episode_id)
                    .join(Podcast)
                    .join(UserPodcastSubscription)
                    .where(
                        and_(
                            UserPodcastSubscription.user_id == user_id,
                            Episode.status == "completed",
                            Episode.published_at >= week_ago,
                        )
                    )
                )
            )
        )
        episodes_this_week = await self.db.scalar(week_query) or 0

        stats = {
            "total_episodes": stats_row.total_episodes or 0,
            "subscribed_podcasts": stats_row.subscribed_podcasts or 0,
            "latest_episode_date": stats_row.latest_episode_date,
            "episodes_today": episodes_today,
            "episodes_this_week": episodes_this_week,
        }

        # Cache stats
        await self._set_cached_feed(cache_key, stats, ttl=self.stats_cache_ttl)

        return stats

    async def invalidate_user_feed_cache(self, user_id: int) -> None:
        """Invalidate all cached feed data for user"""
        if not self.redis:
            return

        # Delete all keys matching pattern
        pattern = f"feed:user:{user_id}:*"
        cursor = 0
        while True:
            cursor, keys = await self.redis.scan(cursor, match=pattern, count=100)
            if keys:
                await self.redis.delete(*keys)
            if cursor == 0:
                break

        # Also delete stats cache
        await self.redis.delete(f"feed:stats:user:{user_id}")

        logger.info("feed_cache_invalidated", user_id=user_id)

    async def _build_feed_query(
        self,
        user_id: int,
        podcast_id: Optional[int],
        start_date: Optional[datetime],
        end_date: Optional[datetime],
        sort_by: str,
    ):
        """Build SQLAlchemy query for feed retrieval"""

        # Base query with joins
        query = (
            select(Episode)
            .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
            .join(UserPodcastSubscription, Podcast.podcast_id == UserPodcastSubscription.podcast_id)
            .options(selectinload(Episode.podcast))  # Prevent N+1
            .where(
                and_(
                    UserPodcastSubscription.user_id == user_id,
                    Episode.status == "completed",
                    Podcast.status.in_(["active", "public"]),
                    Episode.published_at >= UserPodcastSubscription.subscribed_at,
                )
            )
        )

        # Add optional filters
        if podcast_id:
            query = query.where(Podcast.podcast_id == podcast_id)

        if start_date:
            query = query.where(Episode.published_at >= start_date)

        if end_date:
            query = query.where(Episode.published_at <= end_date)

        # Add sorting
        if sort_by == "newest":
            query = query.order_by(Episode.published_at.desc(), Episode.episode_id.desc())
        elif sort_by == "oldest":
            query = query.order_by(Episode.published_at.asc(), Episode.episode_id.asc())
        elif sort_by == "podcast_name":
            query = query.order_by(Podcast.title.asc(), Episode.published_at.desc())

        return query

    async def _get_cached_feed(self, cache_key: str) -> Optional[dict]:
        """Retrieve cached feed from Redis"""
        if not self.redis:
            return None

        try:
            cached_data = await self.redis.get(cache_key)
            if cached_data:
                return json.loads(cached_data)
        except Exception as e:
            logger.warning(f"Redis get error: {e}", cache_key=cache_key)

        return None

    async def _set_cached_feed(self, cache_key: str, data: dict, ttl: Optional[int] = None) -> None:
        """Store feed in Redis cache"""
        if not self.redis:
            return

        try:
            await self.redis.setex(
                cache_key,
                ttl or self.cache_ttl,
                json.dumps(data, default=str),  # default=str for datetime serialization
            )
        except Exception as e:
            logger.warning(f"Redis set error: {e}", cache_key=cache_key)

    def _generate_cache_key(self, user_id: int, params: dict) -> str:
        """Generate Redis cache key for feed query"""
        # Create deterministic hash of params
        param_str = json.dumps(params, sort_keys=True, default=str)
        param_hash = hashlib.md5(param_str.encode()).hexdigest()[:8]

        return f"feed:user:{user_id}:params:{param_hash}"

    def _format_episode(self, episode: Episode) -> dict:
        """Format episode for API response"""
        return {
            "episode_id": episode.episode_id,
            "episode_title": episode.title,
            "episode_description": episode.description,
            "published_at": episode.published_at.isoformat(),
            "duration_seconds": episode.duration_seconds,
            "episode_status": episode.status,
            "podcast": {
                "podcast_id": episode.podcast.podcast_id,
                "podcast_title": episode.podcast.title,
                "podcast_cover": episode.podcast.cover_image,
            },
            "subscribed_at": episode.published_at,  # Placeholder - would need subscription date
        }
```

### 13.2 API Router Implementation

```python
# backend/app/api/v1/feed.py

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis
from typing import Optional
from datetime import datetime

from app.api.deps import get_current_user, get_db, get_redis
from app.models.user import User
from app.services.episode_feed_service import EpisodeFeedService
from app.schemas.feed import FeedResponse, FeedStatsResponse
from app.core.exceptions import ValidationError

router = APIRouter(prefix="/users/me/feed", tags=["feed"])


@router.get("", response_model=FeedResponse)
async def get_user_feed(
    limit: int = Query(20, ge=1, le=100, description="Episodes per page"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    podcast_id: Optional[int] = Query(None, description="Filter by podcast ID"),
    start_date: Optional[datetime] = Query(None, description="Filter published >= this date"),
    end_date: Optional[datetime] = Query(None, description="Filter published <= this date"),
    sort_by: str = Query("newest", description="Sort order: newest, oldest, podcast_name"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    """
    Get paginated episode feed for authenticated user's subscribed podcasts.

    Returns episodes from podcasts the user has subscribed to, filtered and sorted
    according to the provided parameters.
    """

    service = EpisodeFeedService(db, redis)

    try:
        result = await service.get_user_feed(
            user_id=current_user.user_id,
            limit=limit,
            offset=offset,
            podcast_id=podcast_id,
            start_date=start_date,
            end_date=end_date,
            sort_by=sort_by,
        )
        return result

    except ValidationError as e:
        raise HTTPException(status_code=400, detail={
            "error_code": e.error_code,
            "message": e.message,
            "field": e.field,
        })

    except Exception as e:
        raise HTTPException(status_code=500, detail={
            "error_code": "database_error",
            "message": "Failed to retrieve feed",
        })


@router.get("/stats", response_model=FeedStatsResponse)
async def get_feed_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    """
    Get feed statistics for authenticated user.

    Returns counts of total episodes, subscribed podcasts, and recent activity.
    """

    service = EpisodeFeedService(db, redis)

    try:
        stats = await service.get_feed_stats(user_id=current_user.user_id)
        return stats

    except Exception as e:
        raise HTTPException(status_code=500, detail={
            "error_code": "database_error",
            "message": "Failed to retrieve feed statistics",
        })
```

### 13.3 Pydantic Schemas

```python
# backend/app/schemas/feed.py

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime


class PodcastSummary(BaseModel):
    """Podcast summary for feed items"""

    podcast_id: int = Field(..., alias="podcastId")
    podcast_title: str = Field(..., alias="podcastTitle")
    podcast_cover: Optional[str] = Field(None, alias="podcastCover")

    model_config = ConfigDict(populate_by_name=True)


class EpisodeFeedItem(BaseModel):
    """Episode feed item"""

    episode_id: int = Field(..., alias="episodeId")
    episode_title: str = Field(..., alias="episodeTitle")
    episode_description: str = Field(..., alias="episodeDescription")
    published_at: datetime = Field(..., alias="publishedAt")
    duration_seconds: int = Field(..., alias="durationSeconds")
    episode_status: str = Field(..., alias="episodeStatus")
    podcast: PodcastSummary
    subscribed_at: datetime = Field(..., alias="subscribedAt")

    model_config = ConfigDict(populate_by_name=True)


class FeedResponse(BaseModel):
    """Feed API response"""

    episodes: list[EpisodeFeedItem]
    total_count: int = Field(..., alias="totalCount")
    has_more: bool = Field(..., alias="hasMore")
    next_offset: Optional[int] = Field(None, alias="nextOffset")

    model_config = ConfigDict(populate_by_name=True)


class FeedStatsResponse(BaseModel):
    """Feed statistics response"""

    total_episodes: int = Field(..., alias="totalEpisodes")
    subscribed_podcasts: int = Field(..., alias="subscribedPodcasts")
    latest_episode_date: Optional[datetime] = Field(None, alias="latestEpisodeDate")
    episodes_today: int = Field(..., alias="episodesToday")
    episodes_this_week: int = Field(..., alias="episodesThisWeek")

    model_config = ConfigDict(populate_by_name=True)
```

---

## 14. Integration Points

### 14.1 Dependencies on Part 1

**Required**:
- `user_podcast_subscriptions` table must exist
- `SubscriptionService.get_user_subscriptions()` available
- Subscription API endpoints functional

**Integration**:
```python
# Part 2 depends on Part 1's table
from app.models.user_podcast_subscription import UserPodcastSubscription

# Query subscriptions to build feed
query = query.join(UserPodcastSubscription, ...)
```

### 14.2 Integration with Existing Systems

**Authentication**:
- Uses existing `get_current_user()` dependency
- JWT token validation
- User ID extraction from token

**Database**:
- Uses existing `get_db()` dependency
- Async SQLAlchemy session

**Caching**:
- Uses existing Redis client
- `get_redis()` dependency

**Observability**:
- Uses existing structlog setup
- Prometheus metrics integration

### 14.3 Future Integrations (Part 3)

**Frontend UI** will call these endpoints:
- Feed page component → `GET /users/me/feed`
- Stats widget → `GET /users/me/feed/stats`
- Infinite scroll → `GET /users/me/feed?offset={next_offset}`

---

## 15. Acceptance Criteria

### 15.1 Functional Requirements

- ✅ Users can retrieve paginated episode feed via API
- ✅ Feed shows only episodes from subscribed podcasts
- ✅ Feed excludes episodes published before subscription date
- ✅ Feed excludes incomplete episodes (status != 'completed')
- ✅ Feed excludes episodes from private/archived podcasts
- ✅ Users can filter feed by podcast, date range
- ✅ Users can sort feed by newest, oldest, podcast name
- ✅ Users can paginate through feed with limit/offset
- ✅ Users can retrieve feed statistics (counts, latest episode date)
- ✅ Feed updates immediately when user subscribes/unsubscribes

### 15.2 Non-Functional Requirements

- ✅ Feed query performance: p95 < 100ms, p99 < 200ms
- ✅ Stats query performance: p95 < 50ms
- ✅ Cache hit rate: > 80%
- ✅ Zero N+1 queries (verified via logging)
- ✅ Support 10,000+ episodes per user
- ✅ Handle 500 concurrent users without errors
- ✅ SQL injection prevention verified
- ✅ Authorization prevents cross-user access
- ✅ Rate limiting prevents abuse

### 15.3 Testing Requirements

- ✅ 85%+ code coverage
- ✅ 35 unit tests pass
- ✅ 25 integration tests pass
- ✅ 10 performance tests pass
- ✅ All security tests pass
- ✅ Load test with 500 concurrent users succeeds
- ✅ Query execution plan uses indexes (not Seq Scan)

### 15.4 Documentation Requirements

- ✅ API endpoints documented in `api-design.md`
- ✅ Pydantic schemas documented with examples
- ✅ Service methods have docstrings
- ✅ Error codes documented
- ✅ Performance targets documented

### 15.5 Quality Gates

- ✅ `ruff` linting passes with zero errors
- ✅ `mypy` type checking passes
- ✅ `bandit` security scan passes
- ✅ Test coverage >= 85%
- ✅ All tests pass (unit + integration + performance)
- ✅ Code review approval

### 15.6 Deployment Requirements

- ✅ No database migrations needed (uses existing schema)
- ✅ Redis cache operational
- ✅ Prometheus metrics configured
- ✅ Structured logging enabled
- ✅ Feature flags configured
- ✅ Rollback plan documented

---

## 16. Notes for Implementation

### 16.1 Development Order

1. **Phase 1**: Implement `EpisodeFeedService` (TDD)
   - Write tests first for each method
   - Implement methods to pass tests
   - Verify query performance with EXPLAIN ANALYZE

2. **Phase 2**: Implement API endpoints
   - Write integration tests first
   - Implement router with error handling
   - Test with curl/Postman

3. **Phase 3**: Add caching layer
   - Write cache tests
   - Implement Redis caching
   - Verify cache hit rate

4. **Phase 4**: Performance optimization
   - Run load tests
   - Optimize slow queries
   - Verify p95/p99 latencies

5. **Phase 5**: Documentation and review
   - Update `api-design.md`
   - Code review
   - Final quality checks

### 16.2 Critical Implementation Details

**Eager Loading**:
- MUST use `selectinload(Episode.podcast)` to prevent N+1 queries
- Verify with query logging: should see exactly 2 queries (episodes + podcasts)

**Cache Invalidation**:
- Invalidate on user subscribe/unsubscribe
- Invalidate on new episode published (optional - TTL handles this)
- Use cache key hashing to avoid collisions

**Query Performance**:
- Verify indexes with `EXPLAIN ANALYZE`
- Monitor slow query log
- Use connection pooling

**Error Handling**:
- Graceful degradation if Redis unavailable (fallback to DB)
- Structured error responses
- Retry logic for transient errors

### 16.3 Forbidden Practices

- ❌ NO string interpolation for SQL (use parameter binding)
- ❌ NO N+1 queries (use eager loading)
- ❌ NO hardcoded user IDs (extract from JWT)
- ❌ NO exposing private podcast data
- ❌ NO sequential pagination without limits (enforce max 100)
- ❌ NO skipping tests to make builds pass
- ❌ NO TODO comments in implementation code

---

**End of Design Document**

**Next Steps**: Use this document to guide implementation via the Implementation Prompt (F028-Part2-implementation-prompt.md).
