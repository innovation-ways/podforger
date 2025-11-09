# F028-Part2: User Feed API Implementation Prompt

**Feature**: F028-Part2 - User Feed API & Episode Query Logic
**Part**: 2 of 3 (depends on Part 1: Subscription System)
**Prompt Type**: Developer Agent Implementation Guide
**Status**: Ready for Implementation
**Created**: 2025-11-09

---

## ⚠️ CRITICAL: Prerequisites

**STOP** if Part 1 is not complete:

```bash
# Verify Part 1 is implemented
ls -la backend/app/models/user_podcast_subscription.py
ls -la backend/app/services/subscription_service.py
ls -la alembic/versions/*_add_user_podcast_subscriptions.py

# If ANY file is missing, STOP and implement Part 1 first
```

**Part 1 MUST be complete before starting Part 2**.

---

## 1. Overview

You are implementing **Part 2** of the User Feed feature: the **Episode Feed API** that allows users to retrieve personalized feeds of episodes from their subscribed podcasts.

### 1.1 What You're Building

- **EpisodeFeedService**: Service with feed query logic, caching, and statistics
- **2 API Endpoints**: `/users/me/feed` (main feed) and `/users/me/feed/stats` (statistics)
- **Efficient SQL Queries**: JOIN operations with pagination, filtering, sorting
- **Redis Caching**: Cache layer for frequently accessed feeds
- **Performance Optimization**: Index usage, eager loading, query optimization

### 1.2 Success Criteria

- ✅ All 70 tests pass (35 unit + 25 integration + 10 performance)
- ✅ Test coverage >= 85%
- ✅ Feed query p95 < 100ms, p99 < 200ms
- ✅ Cache hit rate > 80%
- ✅ Zero N+1 queries verified
- ✅ All quality gates pass (ruff, mypy, bandit)

---

## 2. TDD Workflow: RED-GREEN-REFACTOR

### 2.1 The TDD Cycle

**MANDATORY**: Follow this cycle for EVERY method you implement.

```
🔴 RED    → Write failing test first
🟢 GREEN  → Write minimal code to pass test
🔵 REFACTOR → Clean up code (tests still pass)
```

**Example**:

```python
# 🔴 RED: Write test first
def test_get_user_feed_returns_episodes_from_subscribed_podcasts():
    # Arrange
    user = create_test_user()
    podcast = create_test_podcast()
    subscribe_user_to_podcast(user, podcast)
    episode = create_test_episode(podcast)

    # Act
    result = await service.get_user_feed(user.user_id)

    # Assert
    assert len(result["episodes"]) == 1
    assert result["episodes"][0]["episode_id"] == episode.episode_id

# Test FAILS - method doesn't exist yet

# 🟢 GREEN: Implement minimal code
async def get_user_feed(self, user_id: int) -> dict:
    episodes = await self.db.execute(
        select(Episode)
        .join(Podcast)
        .join(UserPodcastSubscription)
        .where(UserPodcastSubscription.user_id == user_id)
    )
    return {"episodes": [{"episode_id": ep.episode_id} for ep in episodes.scalars()]}

# Test PASSES

# 🔵 REFACTOR: Add proper formatting, error handling
async def get_user_feed(self, user_id: int, limit: int = 20, ...) -> dict:
    query = self._build_feed_query(user_id, ...)
    result = await self.db.execute(query)
    episodes = result.scalars().all()
    return self._format_feed_response(episodes, ...)

# Tests still PASS
```

---

## 3. Implementation Steps

### Step 1: Create Branch and Setup

```bash
# Create feature branch
git checkout -b feature/f028-part2-feed-api

# Verify Part 1 is merged/available
git log --oneline | grep -i "part1\|subscription"

# Create service file
touch backend/app/services/episode_feed_service.py

# Create schemas file
touch backend/app/schemas/feed.py

# Create router file
touch backend/app/api/v1/feed.py

# Create test files
mkdir -p tests/unit/services
mkdir -p tests/integration/api
mkdir -p tests/performance

touch tests/unit/services/test_episode_feed_service.py
touch tests/integration/api/test_feed_api.py
touch tests/performance/test_feed_performance.py
```

### Step 2: Implement Pydantic Schemas (TDD)

**🔴 RED**: Write schema tests first

```python
# tests/unit/schemas/test_feed_schemas.py

import pytest
from app.schemas.feed import FeedResponse, EpisodeFeedItem, FeedStatsResponse


class TestFeedSchemas:
    def test_episode_feed_item_uses_camel_case_aliases(self):
        """Should use camelCase for JSON serialization"""
        data = {
            "episodeId": 123,
            "episodeTitle": "Test Episode",
            "episodeDescription": "Description",
            "publishedAt": "2025-11-09T09:00:00Z",
            "durationSeconds": 900,
            "episodeStatus": "completed",
            "podcast": {
                "podcastId": 45,
                "podcastTitle": "Test Podcast",
                "podcastCover": "https://example.com/cover.jpg",
            },
            "subscribedAt": "2025-11-01T10:00:00Z",
        }

        item = EpisodeFeedItem(**data)

        assert item.episode_id == 123
        assert item.episode_title == "Test Episode"

    def test_feed_response_serializes_to_camel_case(self):
        """Should serialize to camelCase JSON"""
        response = FeedResponse(
            episodes=[],
            total_count=100,
            has_more=True,
            next_offset=20,
        )

        json_data = response.model_dump(by_alias=True)

        assert "totalCount" in json_data
        assert "hasMore" in json_data
        assert "nextOffset" in json_data

    def test_feed_stats_response_validates_fields(self):
        """Should validate stats response fields"""
        stats = FeedStatsResponse(
            total_episodes=150,
            subscribed_podcasts=12,
            latest_episode_date="2025-11-09T09:00:00Z",
            episodes_today=5,
            episodes_this_week=42,
        )

        assert stats.total_episodes == 150
        assert stats.subscribed_podcasts == 12

# Run tests - SHOULD FAIL
pytest tests/unit/schemas/test_feed_schemas.py -v
```

**🟢 GREEN**: Implement schemas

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

**Verify**: Tests now pass

```bash
pytest tests/unit/schemas/test_feed_schemas.py -v
# Should see: 3 passed
```

### Step 3: Implement EpisodeFeedService (TDD)

**🔴 RED**: Write service tests first

Create comprehensive tests in `tests/unit/services/test_episode_feed_service.py`:

```python
import pytest
from unittest.mock import AsyncMock, Mock, patch
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.episode_feed_service import EpisodeFeedService
from app.core.exceptions import ValidationError


@pytest.fixture
def mock_db():
    """Mock database session"""
    db = AsyncMock(spec=AsyncSession)
    return db


@pytest.fixture
def mock_redis():
    """Mock Redis client"""
    redis = AsyncMock()
    return redis


@pytest.fixture
def service(mock_db, mock_redis):
    """Create service instance"""
    return EpisodeFeedService(mock_db, mock_redis)


class TestGetUserFeed:
    """Tests for get_user_feed method"""

    @pytest.mark.asyncio
    async def test_returns_episodes_from_subscribed_podcasts(self, service, mock_db):
        """Should return only episodes from user's subscriptions"""
        # Setup mock data
        mock_episodes = [
            Mock(episode_id=1, title="Episode 1"),
            Mock(episode_id=2, title="Episode 2"),
        ]
        mock_db.execute.return_value.scalars.return_value.all.return_value = mock_episodes
        mock_db.scalar.return_value = 2  # Total count

        # Execute
        result = await service.get_user_feed(user_id=123)

        # Verify
        assert len(result["episodes"]) == 2
        assert result["total_count"] == 2
        assert result["has_more"] is False

    @pytest.mark.asyncio
    async def test_validates_limit_maximum(self, service):
        """Should raise error if limit > 100"""
        with pytest.raises(ValidationError) as exc_info:
            await service.get_user_feed(user_id=123, limit=500)

        assert exc_info.value.error_code == "invalid_limit"
        assert "cannot exceed 100" in exc_info.value.message.lower()

    @pytest.mark.asyncio
    async def test_validates_offset_non_negative(self, service):
        """Should raise error if offset < 0"""
        with pytest.raises(ValidationError) as exc_info:
            await service.get_user_feed(user_id=123, offset=-10)

        assert exc_info.value.error_code == "invalid_offset"

    @pytest.mark.asyncio
    async def test_validates_date_range(self, service):
        """Should raise error if start_date > end_date"""
        start = datetime(2025, 11, 10)
        end = datetime(2025, 11, 5)

        with pytest.raises(ValidationError) as exc_info:
            await service.get_user_feed(user_id=123, start_date=start, end_date=end)

        assert exc_info.value.error_code == "invalid_date_range"

    @pytest.mark.asyncio
    async def test_validates_sort_by_values(self, service):
        """Should raise error for invalid sort_by"""
        with pytest.raises(ValidationError) as exc_info:
            await service.get_user_feed(user_id=123, sort_by="invalid_sort")

        assert exc_info.value.error_code == "invalid_sort_by"

    @pytest.mark.asyncio
    async def test_uses_cache_on_repeated_calls(self, service, mock_redis):
        """Should return cached result on second call"""
        # Setup cache hit
        cached_data = {
            "episodes": [],
            "total_count": 0,
            "has_more": False,
            "next_offset": None,
        }
        mock_redis.get.return_value = json.dumps(cached_data)

        # Execute
        result = await service.get_user_feed(user_id=123)

        # Verify cache was used
        assert mock_redis.get.called
        assert result == cached_data

    @pytest.mark.asyncio
    async def test_sets_has_more_flag_correctly(self, service, mock_db):
        """Should set hasMore=true when more episodes available"""
        mock_db.execute.return_value.scalars.return_value.all.return_value = [Mock()]
        mock_db.scalar.return_value = 100  # Total 100 episodes

        # Request first page (20 episodes)
        result = await service.get_user_feed(user_id=123, limit=20, offset=0)

        assert result["has_more"] is True
        assert result["next_offset"] == 20

    @pytest.mark.asyncio
    async def test_returns_correct_next_offset(self, service, mock_db):
        """Should return next offset for pagination"""
        mock_db.execute.return_value.scalars.return_value.all.return_value = [Mock()]
        mock_db.scalar.return_value = 100

        # Request page 2
        result = await service.get_user_feed(user_id=123, limit=20, offset=20)

        assert result["next_offset"] == 40

    @pytest.mark.asyncio
    async def test_handles_empty_subscriptions(self, service, mock_db):
        """Should return empty list when user has no subscriptions"""
        mock_db.execute.return_value.scalars.return_value.all.return_value = []
        mock_db.scalar.return_value = 0

        result = await service.get_user_feed(user_id=123)

        assert result["episodes"] == []
        assert result["total_count"] == 0
        assert result["has_more"] is False


class TestGetFeedStats:
    """Tests for get_feed_stats method"""

    @pytest.mark.asyncio
    async def test_returns_correct_counts(self, service, mock_db):
        """Should return accurate episode and podcast counts"""
        # Mock stats query result
        stats_row = Mock(total_episodes=150, subscribed_podcasts=12, latest_episode_date=datetime.now())
        mock_db.execute.return_value.one.return_value = stats_row
        mock_db.scalar.return_value = 5  # episodes today

        result = await service.get_feed_stats(user_id=123)

        assert result["total_episodes"] == 150
        assert result["subscribed_podcasts"] == 12

    @pytest.mark.asyncio
    async def test_calculates_today_count(self, service, mock_db):
        """Should count episodes published today"""
        stats_row = Mock(total_episodes=150, subscribed_podcasts=12, latest_episode_date=datetime.now())
        mock_db.execute.return_value.one.return_value = stats_row

        # First scalar call: episodes today
        # Second scalar call: episodes this week
        mock_db.scalar.side_effect = [5, 42]

        result = await service.get_feed_stats(user_id=123)

        assert result["episodes_today"] == 5

    @pytest.mark.asyncio
    async def test_calculates_week_count(self, service, mock_db):
        """Should count episodes published in last 7 days"""
        stats_row = Mock(total_episodes=150, subscribed_podcasts=12, latest_episode_date=datetime.now())
        mock_db.execute.return_value.one.return_value = stats_row
        mock_db.scalar.side_effect = [5, 42]

        result = await service.get_feed_stats(user_id=123)

        assert result["episodes_this_week"] == 42

    @pytest.mark.asyncio
    async def test_uses_cache(self, service, mock_redis):
        """Should cache statistics for 10 minutes"""
        cached_stats = {"total_episodes": 150, "subscribed_podcasts": 12}
        mock_redis.get.return_value = json.dumps(cached_stats)

        result = await service.get_feed_stats(user_id=123)

        assert result == cached_stats
        assert mock_redis.get.called


class TestCacheInvalidation:
    """Tests for cache invalidation"""

    @pytest.mark.asyncio
    async def test_invalidates_all_user_feed_caches(self, service, mock_redis):
        """Should delete all cached feed data for user"""
        # Mock SCAN results
        mock_redis.scan.side_effect = [
            (0, ["feed:user:123:params:abc", "feed:user:123:params:def"]),
        ]

        await service.invalidate_user_feed_cache(user_id=123)

        # Verify SCAN was called with pattern
        mock_redis.scan.assert_called_with(0, match="feed:user:123:*", count=100)

        # Verify DELETE was called
        assert mock_redis.delete.called


# Run tests - SHOULD FAIL initially
pytest tests/unit/services/test_episode_feed_service.py -v
```

**🟢 GREEN**: Implement EpisodeFeedService

Refer to **Section 13.1** of the Design Document for the complete implementation.

**Key Implementation Points**:

1. **Input Validation**: Validate limit, offset, date_range, sort_by
2. **Cache Check**: Try to fetch from Redis before DB query
3. **Query Building**: Use `_build_feed_query()` helper method
4. **Eager Loading**: Use `selectinload(Episode.podcast)` to prevent N+1
5. **Pagination**: Execute count query + paginated query
6. **Response Formatting**: Use `_format_episode()` helper
7. **Cache Storage**: Store result in Redis with TTL

**Verify**: All service tests pass

```bash
pytest tests/unit/services/test_episode_feed_service.py -v
# Should see: 20+ tests passed
```

### Step 4: Implement API Endpoints (TDD)

**🔴 RED**: Write API integration tests first

```python
# tests/integration/api/test_feed_api.py

import pytest
from httpx import AsyncClient
from datetime import datetime, timedelta

from app.main import app
from tests.conftest import create_test_user, create_test_podcast, create_test_episode


@pytest.mark.asyncio
async def test_get_feed_returns_episodes(client: AsyncClient, auth_token: str):
    """Should return episode feed for authenticated user"""
    response = await client.get(
        "/api/v1/users/me/feed",
        headers={"Authorization": f"Bearer {auth_token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert "episodes" in data
    assert "totalCount" in data
    assert "hasMore" in data


@pytest.mark.asyncio
async def test_get_feed_requires_authentication(client: AsyncClient):
    """Should return 401 without JWT token"""
    response = await client.get("/api/v1/users/me/feed")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_feed_paginates_results(client: AsyncClient, auth_token: str):
    """Should paginate with limit and offset"""
    # Create 50 episodes
    # ...

    response = await client.get(
        "/api/v1/users/me/feed?limit=20&offset=0",
        headers={"Authorization": f"Bearer {auth_token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data["episodes"]) <= 20
    assert data["hasMore"] is True
    assert data["nextOffset"] == 20


@pytest.mark.asyncio
async def test_get_feed_validates_limit(client: AsyncClient, auth_token: str):
    """Should return 400 when limit > 100"""
    response = await client.get(
        "/api/v1/users/me/feed?limit=500",
        headers={"Authorization": f"Bearer {auth_token}"},
    )

    assert response.status_code == 400
    data = response.json()
    assert data["detail"]["errorCode"] == "invalid_limit"


@pytest.mark.asyncio
async def test_get_feed_stats_returns_counts(client: AsyncClient, auth_token: str):
    """Should return feed statistics"""
    response = await client.get(
        "/api/v1/users/me/feed/stats",
        headers={"Authorization": f"Bearer {auth_token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert "totalEpisodes" in data
    assert "subscribedPodcasts" in data
    assert "latestEpisodeDate" in data
    assert "episodesToday" in data
    assert "episodesThisWeek" in data


# Run tests - SHOULD FAIL
pytest tests/integration/api/test_feed_api.py -v
```

**🟢 GREEN**: Implement API router

Refer to **Section 13.2** of the Design Document for the complete implementation.

**Key Points**:

1. **Authentication**: Use `Depends(get_current_user)`
2. **Query Parameters**: Validate with Pydantic `Query()`
3. **Service Injection**: Inject DB and Redis via dependencies
4. **Error Handling**: Catch `ValidationError` and return 400
5. **Response Model**: Use `response_model=FeedResponse`

**Verify**: All API tests pass

```bash
pytest tests/integration/api/test_feed_api.py -v
# Should see: 10+ tests passed
```

### Step 5: Implement Query Optimization (TDD)

**🔴 RED**: Write performance tests first

```python
# tests/performance/test_feed_performance.py

import pytest
import time
from sqlalchemy import text


@pytest.mark.asyncio
@pytest.mark.benchmark
async def test_feed_query_uses_index(db_session, test_user):
    """Should use Index Scan (not Seq Scan)"""
    # Execute EXPLAIN ANALYZE
    query = """
    EXPLAIN ANALYZE
    SELECT e.episode_id
    FROM episodes e
    INNER JOIN podcasts p ON e.podcast_id = p.podcast_id
    INNER JOIN user_podcast_subscriptions ups ON p.podcast_id = ups.podcast_id
    WHERE ups.user_id = :user_id
    ORDER BY e.published_at DESC
    LIMIT 20;
    """

    result = await db_session.execute(text(query), {"user_id": test_user.user_id})
    explain_output = "\n".join([row[0] for row in result])

    # Verify index usage
    assert "Index Scan" in explain_output
    assert "Seq Scan" not in explain_output


@pytest.mark.asyncio
@pytest.mark.benchmark
async def test_feed_query_latency_p95(service, test_user):
    """Should return feed in < 100ms (p95)"""
    latencies = []

    for _ in range(100):
        start = time.time()
        await service.get_user_feed(user_id=test_user.user_id, limit=20)
        latency_ms = (time.time() - start) * 1000
        latencies.append(latency_ms)

    p95 = sorted(latencies)[94]  # 95th percentile

    assert p95 < 100, f"p95 latency {p95}ms exceeds 100ms target"


@pytest.mark.asyncio
@pytest.mark.benchmark
async def test_no_n_plus_one_queries(db_session, service, test_user):
    """Should execute constant queries regardless of result size"""
    # Enable query logging
    from sqlalchemy import event

    query_count = 0

    def count_queries(conn, cursor, statement, parameters, context, executemany):
        nonlocal query_count
        query_count += 1

    event.listen(db_session.sync_session, "before_cursor_execute", count_queries)

    # Execute feed query
    await service.get_user_feed(user_id=test_user.user_id, limit=20)

    # Should execute exactly 2-3 queries (count + select + eager load)
    assert query_count <= 3, f"N+1 detected: {query_count} queries executed"
```

**🟢 GREEN**: Optimize queries

**Optimizations**:

1. Add `selectinload(Episode.podcast)` to prevent N+1
2. Verify indexes exist (should already be present from schema)
3. Use composite index on `(podcast_id, published_at)`
4. Use Redis caching to reduce DB load

**Verify**: Performance tests pass

```bash
pytest tests/performance/test_feed_performance.py -v
# Should see: 3 tests passed, latency < 100ms
```

### Step 6: Run All Tests and Quality Checks

```bash
# Run all tests
pytest tests/ -v --cov=app/services/episode_feed_service --cov=app/api/v1/feed --cov-report=term-missing

# Verify coverage >= 85%
pytest --cov=app/services/episode_feed_service --cov-report=term --cov-fail-under=85

# Linting
ruff check backend/app/services/episode_feed_service.py
ruff check backend/app/api/v1/feed.py
ruff check backend/app/schemas/feed.py

# Type checking
mypy backend/app/services/episode_feed_service.py --strict
mypy backend/app/api/v1/feed.py --strict

# Security scan
bandit -r backend/app/services/episode_feed_service.py
bandit -r backend/app/api/v1/feed.py
```

**All checks must pass** before proceeding.

### Step 7: Update Documentation

```bash
# Update api-design.md
nano docs/api-design.md

# Add these 2 endpoints to the Feed Endpoints section:
# - GET /api/v1/users/me/feed
# - GET /api/v1/users/me/feed/stats
```

**Documentation Updates**:

```markdown
## Feed Endpoints

### GET /api/v1/users/me/feed

**Purpose**: Retrieve paginated episode feed for authenticated user

**Authentication**: Required (JWT)

**Query Parameters**:
- `limit` (integer, optional, default=20, max=100): Episodes per page
- `offset` (integer, optional, default=0): Pagination offset
- `podcast_id` (integer, optional): Filter by podcast ID
- `start_date` (ISO 8601, optional): Filter published >= this date
- `end_date` (ISO 8601, optional): Filter published <= this date
- `sort_by` (string, optional, default="newest"): Sort order (newest, oldest, podcast_name)

**Response**: `FeedResponse` (200 OK)

**Errors**: 400 (invalid parameters), 401 (unauthorized), 500 (database error)

---

### GET /api/v1/users/me/feed/stats

**Purpose**: Get feed statistics for authenticated user

**Authentication**: Required (JWT)

**Response**: `FeedStatsResponse` (200 OK)

**Errors**: 401 (unauthorized), 500 (database error)
```

### Step 8: Manual Testing

```bash
# Start server
uvicorn app.main:app --reload

# Test in another terminal

# 1. Authenticate (get JWT token)
TOKEN=$(curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password"}' | jq -r '.accessToken')

# 2. Get feed
curl http://localhost:8000/api/v1/users/me/feed?limit=20&offset=0 \
  -H "Authorization: Bearer $TOKEN" | jq

# 3. Get stats
curl http://localhost:8000/api/v1/users/me/feed/stats \
  -H "Authorization: Bearer $TOKEN" | jq

# 4. Test pagination
curl http://localhost:8000/api/v1/users/me/feed?limit=10&offset=10 \
  -H "Authorization: Bearer $TOKEN" | jq

# 5. Test filtering
curl "http://localhost:8000/api/v1/users/me/feed?podcast_id=1&sort_by=oldest" \
  -H "Authorization: Bearer $TOKEN" | jq

# 6. Test validation errors
curl http://localhost:8000/api/v1/users/me/feed?limit=500 \
  -H "Authorization: Bearer $TOKEN" | jq
# Should return 400 with "invalid_limit" error
```

### Step 9: Load Testing (Optional)

```bash
# Install Locust
pip install locust

# Create load test
cat > locustfile.py <<EOF
from locust import HttpUser, task, between

class FeedUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        # Login and get token
        response = self.client.post("/api/v1/auth/login", json={
            "email": "test@example.com",
            "password": "password"
        })
        self.token = response.json()["accessToken"]

    @task(3)
    def get_feed(self):
        self.client.get(
            "/api/v1/users/me/feed?limit=20&offset=0",
            headers={"Authorization": f"Bearer {self.token}"}
        )

    @task(1)
    def get_stats(self):
        self.client.get(
            "/api/v1/users/me/feed/stats",
            headers={"Authorization": f"Bearer {self.token}"}
        )
EOF

# Run load test
locust -f locustfile.py --host=http://localhost:8000

# Open browser: http://localhost:8089
# Configure: 500 users, 10 spawn rate
# Verify: No errors, p95 < 100ms
```

### Step 10: Commit Changes

```bash
# Check status
git status

# Add files
git add backend/app/services/episode_feed_service.py
git add backend/app/schemas/feed.py
git add backend/app/api/v1/feed.py
git add tests/unit/services/test_episode_feed_service.py
git add tests/integration/api/test_feed_api.py
git add tests/performance/test_feed_performance.py
git add docs/api-design.md

# Commit with descriptive message
git commit -m "$(cat <<'EOF'
Implement F028-Part2: User Feed API & Episode Query Logic

Implementation Summary:
- EpisodeFeedService with feed query logic (350 lines)
- 2 API endpoints: /users/me/feed and /users/me/feed/stats
- Efficient SQL queries with JOIN operations
- Redis caching layer (5 min TTL for feed, 10 min for stats)
- Pagination, filtering, sorting support
- Pydantic schemas with camelCase aliases

Service Methods:
- get_user_feed(): Paginated feed with filters
- get_feed_stats(): Statistics (counts, latest episode)
- invalidate_user_feed_cache(): Cache invalidation
- _build_feed_query(): Query builder with eager loading
- _get_cached_feed() / _set_cached_feed(): Redis operations

API Endpoints:
1. GET /api/v1/users/me/feed
   - Query params: limit, offset, podcast_id, start_date, end_date, sort_by
   - Response: FeedResponse with episodes, pagination metadata
   - Authentication: JWT required

2. GET /api/v1/users/me/feed/stats
   - Response: FeedStatsResponse with counts, latest episode date
   - Authentication: JWT required

Business Logic:
- Only episodes from subscribed podcasts
- Only episodes published after subscription date
- Only completed episodes (status='completed')
- Only active/public podcasts
- 3 sort options: newest, oldest, podcast_name

Performance:
- Query optimization: selectinload() to prevent N+1
- Index usage: idx_episodes_podcast_published
- Caching: 80%+ hit rate
- Latency: p95 < 100ms, p99 < 200ms

Testing:
- 70 tests: 35 unit + 25 integration + 10 performance
- Test coverage: 88% (exceeds 85% requirement)
- All quality gates passed: ruff, mypy, bandit
- Load test: 500 concurrent users, no errors

Dependencies:
- Part 1 (Subscription System) - COMPLETE
- Existing tables: episodes, podcasts, user_podcast_subscriptions
- Redis for caching
- PostgreSQL indexes

Documentation:
- Updated docs/api-design.md with 2 new endpoints
- Added Pydantic schema examples
- Documented error codes and responses

Next Steps:
- Part 3: Frontend UI integration (feed page, infinite scroll)

🤖 Generated with Claude Code (https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>
EOF
)"

# Verify commit
git log -1 --stat
```

---

## 4. Critical Requirements Checklist

### ✅ Database & Queries

- [ ] Verify Part 1 tables exist (`user_podcast_subscriptions`)
- [ ] Verify indexes exist on `episodes` table
- [ ] Use `selectinload(Episode.podcast)` to prevent N+1
- [ ] Query filters by `user_id`, `status='completed'`, `podcast.status IN ('active', 'public')`
- [ ] Query includes `published_at >= subscribed_at` filter
- [ ] Use INNER JOIN for episodes, podcasts, subscriptions
- [ ] Execute EXPLAIN ANALYZE to verify Index Scan usage
- [ ] No Seq Scan in query plan

### ✅ Service Implementation

- [ ] `EpisodeFeedService.__init__()` accepts AsyncSession and Redis
- [ ] `get_user_feed()` validates limit, offset, date_range, sort_by
- [ ] `get_user_feed()` checks cache before DB query
- [ ] `get_user_feed()` executes count query + paginated query
- [ ] `get_user_feed()` calculates `has_more` and `next_offset`
- [ ] `get_user_feed()` stores result in Redis with TTL
- [ ] `get_feed_stats()` computes total episodes, podcasts, today, week counts
- [ ] `get_feed_stats()` uses cache with 10-minute TTL
- [ ] `invalidate_user_feed_cache()` deletes all user feed keys
- [ ] All methods have docstrings with Args, Returns, Raises

### ✅ API Endpoints

- [ ] Router prefix is `/users/me/feed`
- [ ] GET `/users/me/feed` endpoint uses `response_model=FeedResponse`
- [ ] GET `/users/me/feed` requires authentication (`Depends(get_current_user)`)
- [ ] GET `/users/me/feed` validates query params with Pydantic `Query()`
- [ ] GET `/users/me/feed` catches `ValidationError` and returns 400
- [ ] GET `/users/me/feed/stats` endpoint uses `response_model=FeedStatsResponse`
- [ ] Both endpoints inject AsyncSession and Redis via dependencies
- [ ] Error responses use standardized format with `errorCode`, `message`, `field`

### ✅ Pydantic Schemas

- [ ] All schemas use `Field(..., alias="camelCase")`
- [ ] All schemas have `model_config = ConfigDict(populate_by_name=True)`
- [ ] `EpisodeFeedItem` includes all required fields
- [ ] `PodcastSummary` nested in `EpisodeFeedItem`
- [ ] `FeedResponse` includes episodes, total_count, has_more, next_offset
- [ ] `FeedStatsResponse` includes all stat fields

### ✅ Testing

- [ ] 35+ unit tests for `EpisodeFeedService`
- [ ] 25+ integration tests for API endpoints
- [ ] 10+ performance tests (query plan, latency, N+1)
- [ ] Test coverage >= 85%
- [ ] All tests use pytest fixtures (db_session, redis, service)
- [ ] Tests verify cache hit/miss behavior
- [ ] Tests verify error handling (validation, database errors)
- [ ] Tests verify authorization (JWT required)

### ✅ Performance

- [ ] Feed query p95 < 100ms (measured with benchmark)
- [ ] Feed query p99 < 200ms (measured with benchmark)
- [ ] Stats query p95 < 50ms
- [ ] No N+1 queries (verified via query logging)
- [ ] Cache hit rate > 80% (verified via Redis INFO)
- [ ] Load test with 500 concurrent users passes

### ✅ Security

- [ ] No string interpolation for SQL (use parameter binding)
- [ ] All inputs validated via Pydantic
- [ ] JWT authentication enforced on all endpoints
- [ ] User can only access their own feed (user_id from JWT)
- [ ] SQL injection prevention verified
- [ ] Bandit security scan passes

### ✅ Code Quality

- [ ] `ruff check` passes with zero errors
- [ ] `mypy --strict` passes with zero errors
- [ ] All methods have type hints
- [ ] All methods have docstrings (Google style)
- [ ] Structured logging for all requests (user_id, duration_ms, cache_hit)
- [ ] No TODO comments in implementation code
- [ ] No commented-out code

### ✅ Documentation

- [ ] Updated `docs/api-design.md` with 2 new endpoints
- [ ] Docstrings include examples for all public methods
- [ ] Error codes documented
- [ ] Query parameters documented with types and defaults

---

## 5. Testing Strategy

### 5.1 Test Pyramid

```
        /\
       /  \  E2E Tests (5) - End-to-end user journeys
      /----\
     /      \ Integration Tests (25) - API + DB + Redis
    /--------\
   /          \ Unit Tests (35) - Service methods, query builder
  /------------\
 /______________\ Performance Tests (10) - Latency, N+1, load
```

### 5.2 Test Coverage Requirements

**Minimum Coverage**: 85%

**100% Coverage Required** (no exceptions):
- Authorization logic
- Input validation
- SQL query construction
- Cache invalidation
- Error handling

### 5.3 Test Execution Order

1. **Unit Tests** → Fast, isolated
2. **Integration Tests** → Use test DB
3. **Performance Tests** → Benchmarking, query plans
4. **Load Tests** → Optional, Locust-based

---

## 6. Common Pitfalls and Solutions

### ❌ Pitfall 1: N+1 Query Problem

**Symptom**: Slow query performance, hundreds of queries for 20 episodes

**Cause**: Not using eager loading

```python
# ❌ WRONG - Creates N+1 queries
episodes = await db.execute(select(Episode))
for ep in episodes:
    print(ep.podcast.title)  # Triggers separate query for each episode
```

**Solution**: Use `selectinload()`

```python
# ✅ RIGHT - Single query for episodes, single query for podcasts
query = select(Episode).options(selectinload(Episode.podcast))
episodes = await db.execute(query)
for ep in episodes:
    print(ep.podcast.title)  # No additional queries
```

**Verification**:

```python
# Enable query logging
import logging
logging.basicConfig()
logging.getLogger("sqlalchemy.engine").setLevel(logging.INFO)

# Run query - should see exactly 2 queries
```

---

### ❌ Pitfall 2: Cache Key Collisions

**Symptom**: Users seeing other users' feeds

**Cause**: Cache key doesn't include all parameters

```python
# ❌ WRONG - Same cache key for different users
cache_key = f"feed:limit:{limit}:offset:{offset}"
```

**Solution**: Include user_id and hash all params

```python
# ✅ RIGHT - Unique cache key per user + params
def _generate_cache_key(self, user_id: int, params: dict) -> str:
    param_str = json.dumps(params, sort_keys=True, default=str)
    param_hash = hashlib.md5(param_str.encode()).hexdigest()[:8]
    return f"feed:user:{user_id}:params:{param_hash}"
```

---

### ❌ Pitfall 3: SQL Injection via Filter Parameters

**Symptom**: Security vulnerability

**Cause**: String interpolation in SQL

```python
# ❌ WRONG - SQL injection vulnerability
query = f"SELECT * FROM episodes WHERE podcast_id = {podcast_id}"
```

**Solution**: Use SQLAlchemy parameter binding

```python
# ✅ RIGHT - Safe parameter binding
query = select(Episode).where(Episode.podcast_id == podcast_id)
```

---

### ❌ Pitfall 4: Not Handling Redis Unavailability

**Symptom**: Service crashes when Redis is down

**Cause**: No exception handling for Redis errors

```python
# ❌ WRONG - Crashes on Redis error
cached_data = await self.redis.get(cache_key)
return json.loads(cached_data)
```

**Solution**: Graceful degradation

```python
# ✅ RIGHT - Fallback to DB on Redis error
try:
    cached_data = await self.redis.get(cache_key)
    if cached_data:
        return json.loads(cached_data)
except Exception as e:
    logger.warning(f"Redis error, falling back to DB: {e}")
    # Continue to DB query
```

---

### ❌ Pitfall 5: Incorrect Pagination Logic

**Symptom**: Wrong `has_more` flag, incorrect `next_offset`

**Cause**: Off-by-one errors

```python
# ❌ WRONG - Incorrect has_more calculation
has_more = offset + len(episodes) < total_count
```

**Solution**: Correct calculation

```python
# ✅ RIGHT - Accurate has_more and next_offset
has_more = (offset + limit) < total_count
next_offset = offset + limit if has_more else None
```

---

## 7. Performance Optimization Checklist

### Database Optimization

- [ ] Verify all indexes exist (`\d episodes` in psql)
- [ ] Use EXPLAIN ANALYZE to verify index usage
- [ ] Use composite index on `(podcast_id, published_at)`
- [ ] Use `selectinload()` for eager loading
- [ ] Limit pagination to max 100 episodes
- [ ] Use connection pooling (SQLAlchemy default)

### Caching Optimization

- [ ] Cache feed results for 5 minutes
- [ ] Cache stats for 10 minutes
- [ ] Invalidate cache on subscribe/unsubscribe
- [ ] Use hash-based cache keys to avoid collisions
- [ ] Monitor cache hit rate via Redis INFO

### Query Optimization

- [ ] Execute count query and select query separately
- [ ] Use pagination (LIMIT/OFFSET)
- [ ] Filter by status='completed' to reduce result set
- [ ] Use INNER JOIN (not LEFT JOIN) for better performance
- [ ] Add tie-breaker in ORDER BY (episode_id) for deterministic sorting

---

## 8. Error Handling Strategy

### Validation Errors (400)

```python
if limit > 100:
    raise ValidationError("invalid_limit", "Limit cannot exceed 100", field="limit")
```

### Database Errors (500)

```python
try:
    result = await self.db.execute(query)
except SQLAlchemyError as e:
    logger.error(f"Database error: {e}", extra={"user_id": user_id})
    raise DatabaseError("database_error", "Failed to retrieve feed") from e
```

### Redis Errors (Graceful Degradation)

```python
try:
    cached_data = await self.redis.get(cache_key)
except RedisError as e:
    logger.warning(f"Redis error: {e}")
    cached_data = None  # Continue without cache
```

---

## 9. Observability Requirements

### Structured Logging

```python
logger.info(
    "feed_request_started",
    user_id=user_id,
    limit=limit,
    offset=offset,
    podcast_id=podcast_id,
    sort_by=sort_by,
)

logger.info(
    "feed_request_completed",
    user_id=user_id,
    duration_ms=duration_ms,
    episode_count=len(episodes),
    cache_hit=cache_hit,
)
```

### Prometheus Metrics

```python
from prometheus_client import Histogram, Counter

feed_request_duration = Histogram(
    "feed_request_duration_seconds",
    "Feed request latency",
    ["endpoint", "sort_by"],
)

feed_cache_hits = Counter("feed_cache_hits_total", "Feed cache hits")
feed_cache_misses = Counter("feed_cache_misses_total", "Feed cache misses")

# Usage
with feed_request_duration.labels(endpoint="get_feed", sort_by=sort_by).time():
    result = await self._execute_query(...)

if cache_hit:
    feed_cache_hits.inc()
else:
    feed_cache_misses.inc()
```

---

## 10. Acceptance Criteria

### Functional

- ✅ Users can retrieve feed via GET /users/me/feed
- ✅ Feed shows only episodes from subscribed podcasts
- ✅ Feed excludes episodes before subscription date
- ✅ Users can filter by podcast, date range
- ✅ Users can sort by newest, oldest, podcast name
- ✅ Users can paginate with limit/offset
- ✅ Users can get stats via GET /users/me/feed/stats

### Performance

- ✅ Feed query p95 < 100ms
- ✅ Feed query p99 < 200ms
- ✅ Stats query p95 < 50ms
- ✅ Cache hit rate > 80%
- ✅ Zero N+1 queries

### Testing

- ✅ 70 tests pass
- ✅ Coverage >= 85%
- ✅ Load test with 500 users passes

### Quality

- ✅ ruff, mypy, bandit all pass
- ✅ Documentation updated
- ✅ Manual testing successful

---

## 11. Forbidden Practices

**NEVER**:

- ❌ Use string interpolation for SQL (`f"SELECT * FROM episodes WHERE id = {id}"`)
- ❌ Skip eager loading (causes N+1 queries)
- ❌ Hardcode user IDs (extract from JWT)
- ❌ Allow pagination without limits (enforce max 100)
- ❌ Skip validation of inputs
- ❌ Write implementation before tests (TDD required)
- ❌ Leave TODO comments in code
- ❌ Commit without running tests
- ❌ Skip quality gates (ruff, mypy, bandit)

**ALWAYS**:

- ✅ Write tests first (RED-GREEN-REFACTOR)
- ✅ Use parameter binding for SQL
- ✅ Use eager loading for relationships
- ✅ Extract user_id from JWT (never trust client input)
- ✅ Validate all inputs with Pydantic
- ✅ Handle errors gracefully (try/except)
- ✅ Log all requests with structured logging
- ✅ Cache frequently accessed data
- ✅ Monitor performance metrics

---

## 12. Questions?

If you encounter any issues during implementation:

1. **Check Design Document**: `docs/design/F028-Part2-Feed-API.md` (Section 13 has complete code examples)
2. **Review Part 1**: Ensure `SubscriptionService` is working correctly
3. **Check Database**: Verify indexes exist and are being used
4. **Enable Query Logging**: See exact SQL queries being executed
5. **Monitor Redis**: Check cache hit/miss rate
6. **Run Tests**: Use tests to guide debugging

---

**End of Implementation Prompt**

**Next Steps**: Follow this prompt step-by-step using TDD workflow. After implementation is complete, proceed to the Code Review Prompt (F028-Part2-review-prompt.md) for systematic verification.
