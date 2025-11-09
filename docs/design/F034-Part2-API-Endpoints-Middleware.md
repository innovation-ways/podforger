# F034-Part2: Backend API Endpoints & Middleware

**Feature ID**: F034-Part2
**Version**: 1.0
**Last Updated**: 2025-11-09
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Pending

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

Implement REST API endpoints for search functionality, exposing the SearchService (from Part 1) via HTTP. Includes rate limiting, caching, result highlighting, and autocomplete suggestions to provide a production-ready search API.

**Key Components**:
- `GET /api/v1/search` - Main search endpoint with pagination and filters
- `GET /api/v1/search/suggestions` - Autocomplete suggestions
- `GET /api/v1/search/history` - User search history (authenticated)
- Rate limiting (60/min unauthenticated, 300/min authenticated)
- Redis caching for popular searches (5-minute TTL)
- Result highlighting using PostgreSQL `ts_headline`
- Comprehensive API tests with 85%+ coverage

### Feature ID
- **ID**: F034-Part2
- **Parent Feature**: F034 - Search Functionality
- **Phase**: Phase 2 Completion
- **Priority**: MEDIUM
- **Effort Estimate**: Medium (2-3 days)

### Dependencies
- **Depends On**: F034-Part1 (Database Schema & Backend Search Service) - REQUIRED
- **Blocks**: F034-Part3 (Frontend Search UI & E2E Tests)

### Affected Modules
- [x] Backend (Python/FastAPI)
- [x] Database (PostgreSQL - minor changes for search history)
- [ ] Frontend (Next.js/React)
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Part 1 Design**: `docs/design/F034-Part1-Database-Search-Service.md` (SearchService dependency)
- **API Design**: `docs/api-design.md` (sections to update)
- **Database Schema**: `docs/db_datamodel.md` (search_history table)
- **Architecture**: `docs/architecture.md` (API layer reference)

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified (search history table)

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2025_11_09_1600_f034_part2_add_search_history.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
Add `search_history` table to track user searches for analytics and personalized autocomplete suggestions.

#### Migration SQL (upgrade)
```sql
-- ============================================================================
-- F034-Part2: Search History Table
-- ============================================================================

CREATE TABLE search_history (
    search_history_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
    query TEXT NOT NULL,
    result_count INTEGER NOT NULL DEFAULT 0,
    search_type VARCHAR(20) NOT NULL,  -- 'all', 'podcasts', 'episodes', 'topics'
    filters JSONB,  -- Store filter parameters (podcast_id, date_range, etc.)
    created_at TIMESTAMP DEFAULT NOW()
);

-- Index for user queries
CREATE INDEX idx_search_history_user_id_created_at
ON search_history(user_id, created_at DESC);

-- Index for query popularity (for autocomplete suggestions)
CREATE INDEX idx_search_history_query
ON search_history(query);

-- Index for search type filtering
CREATE INDEX idx_search_history_search_type
ON search_history(search_type);

-- Partial index for recent searches (last 30 days)
CREATE INDEX idx_search_history_recent
ON search_history(created_at DESC)
WHERE created_at > NOW() - INTERVAL '30 days';

-- Comment on table
COMMENT ON TABLE search_history IS 'Tracks user search queries for analytics and autocomplete suggestions (F034-Part2)';
```

#### Migration SQL (downgrade)
```sql
-- ============================================================================
-- Rollback F034-Part2: Remove search history table
-- ============================================================================

DROP INDEX IF EXISTS idx_search_history_recent;
DROP INDEX IF EXISTS idx_search_history_search_type;
DROP INDEX IF EXISTS idx_search_history_query;
DROP INDEX IF EXISTS idx_search_history_user_id_created_at;
DROP TABLE IF EXISTS search_history;
```

#### Migration Testing Checklist
- [ ] Migration created in correct directory
- [ ] `upgrade()` function complete and tested
- [ ] `downgrade()` function complete and tested
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)
- [ ] Database state verified after migration

---

### 2.2 Schema Documentation

#### Tables Created

**Table Name**: `search_history`

**Action**: [x] New Table

**Schema Definition**:
```sql
CREATE TABLE search_history (
    search_history_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
    query TEXT NOT NULL,
    result_count INTEGER NOT NULL DEFAULT 0,
    search_type VARCHAR(20) NOT NULL,
    filters JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);
```

**Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| search_history_id | SERIAL | NO | AUTO | Primary key |
| user_id | INTEGER | YES | NULL | User who performed search (NULL for anonymous) |
| query | TEXT | NO | - | Search query string |
| result_count | INTEGER | NO | 0 | Number of results returned |
| search_type | VARCHAR(20) | NO | - | Type of search: 'all', 'podcasts', 'episodes', 'topics' |
| filters | JSONB | YES | NULL | Additional filter parameters (podcast_id, date_range, etc.) |
| created_at | TIMESTAMP | NO | NOW() | Search timestamp |

**Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_search_history_user_id_created_at | user_id, created_at DESC | BTREE | User search history retrieval |
| idx_search_history_query | query | BTREE | Query popularity for autocomplete |
| idx_search_history_search_type | search_type | BTREE | Filter by search type |
| idx_search_history_recent | created_at DESC | BTREE (partial) | Recent searches (last 30 days) |

**Foreign Keys**:
| Column | References | On Delete | On Update |
|--------|------------|-----------|-----------|
| user_id | users(user_id) | CASCADE | CASCADE |

**Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| chk_search_type | CHECK | search_type IN ('all', 'podcasts', 'episodes', 'topics') |

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [x] Table count in header (increment by 1)
- [x] New table section for `search_history`
- [x] Foreign keys section
- [x] Indexes section

**Documentation Snippet** (copy this into db_datamodel.md):

```markdown
### X.X search_history

Tracks user search queries for analytics and personalized autocomplete suggestions (F034-Part2).

**Fields:**
- search_history_id (SERIAL, PRIMARY KEY)
- user_id (INTEGER, NULLABLE, FK → users.user_id) - User who performed search (NULL for anonymous)
- query (TEXT, NOT NULL) - Search query string
- result_count (INTEGER, NOT NULL, DEFAULT 0) - Number of results returned
- search_type (VARCHAR(20), NOT NULL) - Type: 'all', 'podcasts', 'episodes', 'topics'
- filters (JSONB, NULLABLE) - Additional filter parameters
- created_at (TIMESTAMP, DEFAULT NOW()) - Search timestamp

**Indexes:**
- idx_search_history_user_id_created_at (user_id, created_at DESC) - User history retrieval
- idx_search_history_query (query) - Query popularity for autocomplete
- idx_search_history_search_type (search_type) - Filter by type
- idx_search_history_recent (created_at DESC) - Partial index for recent searches (last 30 days)

**Foreign Keys:**
- user_id → users.user_id (ON DELETE CASCADE)

**Constraints:**
- CHECK: search_type IN ('all', 'podcasts', 'episodes', 'topics')

**Usage:**
- Tracks all search queries for analytics
- Powers autocomplete suggestions based on popular queries
- Enables user search history retrieval
- Anonymous searches tracked with user_id = NULL
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [ ] Test fixtures updated for search_history table
- [ ] Factory functions to create test search history entries

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API endpoints will be added (complete sections below)

---

### 3.1 Endpoints Added

#### Endpoint 1: Main Search Endpoint

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/search` |
| **Frontend URL** | `/api/v1/search` |
| **Authentication** | Optional |
| **Authorization** | Public (unauthenticated) / Authenticated User |

**Query Parameters**:
```
?q=<query>                  # Required: Search query string
&type=<type>                # Optional: 'all', 'podcasts', 'episodes', 'topics' (default: 'all')
&podcast_id=<id>            # Optional: Filter episodes by podcast
&limit=<limit>              # Optional: Results per page (1-100, default: 20)
&offset=<offset>            # Optional: Pagination offset (default: 0)
&sort=<sort>                # Optional: 'relevance', 'date' (default: 'relevance')
```

**Request Example**:
```http
GET /api/v1/search?q=artificial%20intelligence&type=podcasts&limit=10&offset=0
Authorization: Bearer <jwt_token>  (optional)
```

**Response Schema (Success - 200 OK)**:
```json
{
  "query": "artificial intelligence",
  "type": "podcasts",
  "total": 42,
  "limit": 10,
  "offset": 0,
  "results": [
    {
      "id": 123,
      "type": "podcast",
      "title": "AI Technology News",
      "description": "Discussions about <mark>artificial intelligence</mark> and machine learning",
      "highlightedTitle": "AI Technology News",
      "highlightedDescription": "Discussions about <mark>artificial intelligence</mark>...",
      "rank": 0.9876,
      "coverImage": "https://...",
      "isPublic": true,
      "createdAt": "2025-01-15T10:00:00Z"
    },
    {
      "id": 456,
      "type": "episode",
      "title": "Episode 5: AI Breakthroughs",
      "description": "Latest advances in <mark>artificial intelligence</mark>",
      "highlightedTitle": "Episode 5: AI Breakthroughs",
      "highlightedDescription": "Latest advances in <mark>artificial intelligence</mark>",
      "rank": 0.8765,
      "podcastId": 789,
      "podcastTitle": "Tech Weekly",
      "audioUrl": "https://...",
      "duration": 1800,
      "publishedAt": "2025-11-01T09:00:00Z"
    }
  ],
  "facets": {
    "types": {
      "podcasts": 15,
      "episodes": 23,
      "topics": 4
    }
  },
  "cached": false
}
```

**Response Schema (Error - 400 Bad Request)**:
```json
{
  "detail": "Query parameter 'q' is required"
}
```

**Response Schema (Error - 429 Too Many Requests)**:
```json
{
  "detail": "Rate limit exceeded: 60 requests per minute. Try again in 42 seconds.",
  "retryAfter": 42
}
```

**Status Codes**:
- `200 OK` - Search successful
- `400 Bad Request` - Invalid query parameters
- `429 Too Many Requests` - Rate limit exceeded
- `500 Internal Server Error` - Search service error

**Business Logic**:
1. Validate query parameters (q, type, limit, offset)
2. Check rate limit (60/min unauthenticated, 300/min authenticated)
3. Check cache for query+filters key (5-minute TTL)
4. If cache miss:
   - Call SearchService based on type
   - Apply highlighting using ts_headline
   - Cache results for 5 minutes
5. Log search to search_history table (async, non-blocking)
6. Return paginated results with metadata

---

#### Endpoint 2: Autocomplete Suggestions

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/search/suggestions` |
| **Frontend URL** | `/api/v1/search/suggestions` |
| **Authentication** | Optional |
| **Authorization** | Public |

**Query Parameters**:
```
?q=<query>                  # Required: Partial query string (min 2 chars)
&limit=<limit>              # Optional: Max suggestions (1-10, default: 5)
```

**Request Example**:
```http
GET /api/v1/search/suggestions?q=artif&limit=5
```

**Response Schema (Success - 200 OK)**:
```json
{
  "query": "artif",
  "suggestions": [
    {
      "text": "artificial intelligence",
      "count": 247,
      "type": "popular"
    },
    {
      "text": "artificial neural networks",
      "count": 89,
      "type": "popular"
    },
    {
      "text": "artificial general intelligence",
      "count": 34,
      "type": "popular"
    }
  ],
  "cached": true
}
```

**Status Codes**:
- `200 OK` - Suggestions returned
- `400 Bad Request` - Query too short (< 2 chars)
- `429 Too Many Requests` - Rate limit exceeded

**Business Logic**:
1. Validate query (min 2 chars, max 100 chars)
2. Check rate limit (60/min unauthenticated, 300/min authenticated)
3. Check cache (10-minute TTL)
4. If cache miss:
   - Query search_history for matching queries (ILIKE 'query%')
   - Aggregate by query, count occurrences
   - Order by count DESC
   - Return top N suggestions
   - Cache for 10 minutes
5. Return suggestions

---

#### Endpoint 3: Search History (Authenticated)

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/search/history` |
| **Frontend URL** | `/api/v1/search/history` |
| **Authentication** | Required |
| **Authorization** | Authenticated User |

**Query Parameters**:
```
?limit=<limit>              # Optional: Max history entries (1-100, default: 20)
&offset=<offset>            # Optional: Pagination offset (default: 0)
```

**Request Example**:
```http
GET /api/v1/search/history?limit=10&offset=0
Authorization: Bearer <jwt_token>
```

**Response Schema (Success - 200 OK)**:
```json
{
  "total": 156,
  "limit": 10,
  "offset": 0,
  "history": [
    {
      "id": 9876,
      "query": "machine learning",
      "searchType": "all",
      "resultCount": 34,
      "createdAt": "2025-11-09T14:30:00Z"
    },
    {
      "id": 9875,
      "query": "neural networks",
      "searchType": "podcasts",
      "resultCount": 12,
      "createdAt": "2025-11-09T14:25:00Z"
    }
  ]
}
```

**Status Codes**:
- `200 OK` - History returned
- `401 Unauthorized` - Not authenticated
- `429 Too Many Requests` - Rate limit exceeded

**Business Logic**:
1. Verify authentication (JWT token)
2. Check rate limit (300/min authenticated)
3. Query search_history for user's searches
4. Order by created_at DESC
5. Apply pagination (limit, offset)
6. Return history entries

---

### 3.2 Frontend/Backend URL Alignment Verification

**Verification Checklist**:
- [x] Backend URL matches frontend URL exactly
- [x] Path parameters consistent
- [x] Query parameters documented
- [x] Request/response schemas match on both sides

**URL Comparison Table**:
| Backend URL | Frontend URL | Match? |
|-------------|--------------|--------|
| /api/v1/search | /api/v1/search | ✅ |
| /api/v1/search/suggestions | /api/v1/search/suggestions | ✅ |
| /api/v1/search/history | /api/v1/search/history | ✅ |

---

### 3.3 docs/api-design.md Update

**Sections to Update**:
- [x] Endpoint list (add 3 new endpoints)
- [x] Endpoint documentation (full details)
- [x] Request/response examples
- [x] Error response documentation
- [x] Rate limiting section

**Documentation Snippet** (copy this into api-design.md):

```markdown
### GET /api/v1/search

**Description**: Search across podcasts, episodes, and topics with full-text search.

**Authentication**: Optional (JWT token for private podcast access)

**Authorization**: Public (unauthenticated can search public content)

**Query Parameters**:
- `q` (required): Search query string
- `type` (optional): 'all', 'podcasts', 'episodes', 'topics' (default: 'all')
- `podcast_id` (optional): Filter episodes by podcast ID
- `limit` (optional): Results per page (1-100, default: 20)
- `offset` (optional): Pagination offset (default: 0)
- `sort` (optional): 'relevance', 'date' (default: 'relevance')

**Response (200 OK)**:
```json
{
  "query": "search query",
  "total": 42,
  "results": [...]
}
```

**Errors**:
- 400: Invalid query parameters
- 429: Rate limit exceeded (60/min unauthenticated, 300/min authenticated)
- 500: Search service error

**Rate Limiting**:
- Unauthenticated: 60 requests/minute per IP
- Authenticated: 300 requests/minute per user

**Caching**:
- Popular searches cached for 5 minutes
- Cache key: query + filters
```

---

## 4. Seed Data / Configuration

### Seed Data Required
- [ ] **NO** - No seed data required

**Note**: Search history is user-generated data, no seed data needed.

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/api/test_search_api.py`

**Test Cases Required** (25+ tests):

#### Test Category 1: Main Search Endpoint (10 tests)

```python
@pytest.mark.asyncio
async def test_search_endpoint_valid_query_returns_results(client, test_db):
    """Test search with valid query returns results"""
    # Arrange
    await create_test_podcast(title="AI Technology News")

    # Act
    response = await client.get("/api/v1/search?q=AI Technology")

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["total"] > 0
    assert len(data["results"]) > 0
    assert data["results"][0]["title"] == "AI Technology News"

@pytest.mark.asyncio
async def test_search_endpoint_missing_query_returns_400(client):
    """Test search without query parameter returns 400"""
    response = await client.get("/api/v1/search")
    assert response.status_code == 400
    assert "Query parameter 'q' is required" in response.json()["detail"]

@pytest.mark.asyncio
async def test_search_endpoint_filter_by_type_podcasts(client, test_db):
    """Test filtering search by type=podcasts"""
    podcast = await create_test_podcast(title="Test Podcast")
    episode = await create_test_episode(title="Test Episode")

    response = await client.get("/api/v1/search?q=Test&type=podcasts")

    assert response.status_code == 200
    data = response.json()
    assert all(r["type"] == "podcast" for r in data["results"])

@pytest.mark.asyncio
async def test_search_endpoint_pagination_limit_offset(client, test_db):
    """Test pagination with limit and offset"""
    for i in range(30):
        await create_test_podcast(title=f"Tech Podcast {i}")

    response = await client.get("/api/v1/search?q=Tech&limit=10&offset=10")

    assert response.status_code == 200
    data = response.json()
    assert data["limit"] == 10
    assert data["offset"] == 10
    assert len(data["results"]) <= 10

@pytest.mark.asyncio
async def test_search_endpoint_highlighting_marks_matches(client, test_db):
    """Test result highlighting wraps matches in <mark> tags"""
    await create_test_podcast(title="Artificial Intelligence", description="AI technology")

    response = await client.get("/api/v1/search?q=Artificial Intelligence")

    assert response.status_code == 200
    data = response.json()
    assert "<mark>" in data["results"][0]["highlightedTitle"]
    assert "</mark>" in data["results"][0]["highlightedTitle"]

@pytest.mark.asyncio
async def test_search_endpoint_caching_returns_cached_flag(client, test_db):
    """Test cached results return cached=true"""
    await create_test_podcast(title="Test Podcast")

    # First request (cache miss)
    response1 = await client.get("/api/v1/search?q=Test")
    assert response1.json()["cached"] == False

    # Second request (cache hit)
    response2 = await client.get("/api/v1/search?q=Test")
    assert response2.json()["cached"] == True

@pytest.mark.asyncio
async def test_search_endpoint_logs_to_search_history(client, test_db):
    """Test search is logged to search_history table"""
    await create_test_podcast(title="Test Podcast")

    response = await client.get("/api/v1/search?q=Test")

    assert response.status_code == 200

    # Verify search logged
    history = await test_db.execute(select(SearchHistory).where(SearchHistory.query == "Test"))
    assert history.scalar_one_or_none() is not None

@pytest.mark.asyncio
async def test_search_endpoint_authenticated_user_sees_private_podcasts(client, test_db, auth_headers):
    """Test authenticated user can search their private podcasts"""
    user = await create_test_user()
    private_podcast = await create_test_podcast(title="Private Podcast", user_id=user.user_id, is_public=False)

    response = await client.get("/api/v1/search?q=Private", headers=auth_headers(user))

    assert response.status_code == 200
    data = response.json()
    assert any(r["id"] == private_podcast.podcast_id for r in data["results"])

# ... 2 more tests for error cases, rate limiting
```

#### Test Category 2: Autocomplete Suggestions (8 tests)

```python
@pytest.mark.asyncio
async def test_suggestions_endpoint_returns_popular_queries(client, test_db):
    """Test suggestions returns popular queries"""
    # Create search history
    for i in range(10):
        await create_search_history(query="artificial intelligence")
    for i in range(5):
        await create_search_history(query="artificial neural networks")

    response = await client.get("/api/v1/search/suggestions?q=artif")

    assert response.status_code == 200
    data = response.json()
    assert len(data["suggestions"]) > 0
    assert data["suggestions"][0]["text"] == "artificial intelligence"
    assert data["suggestions"][0]["count"] == 10

@pytest.mark.asyncio
async def test_suggestions_endpoint_query_too_short_returns_400(client):
    """Test suggestions with query < 2 chars returns 400"""
    response = await client.get("/api/v1/search/suggestions?q=a")
    assert response.status_code == 400

@pytest.mark.asyncio
async def test_suggestions_endpoint_caching_works(client, test_db):
    """Test suggestions are cached"""
    await create_search_history(query="test query")

    # First request (cache miss)
    response1 = await client.get("/api/v1/search/suggestions?q=test")
    assert response1.json()["cached"] == False

    # Second request (cache hit)
    response2 = await client.get("/api/v1/search/suggestions?q=test")
    assert response2.json()["cached"] == True

# ... 5 more tests for limit, empty results, etc.
```

#### Test Category 3: Search History (7 tests)

```python
@pytest.mark.asyncio
async def test_history_endpoint_returns_user_searches(client, test_db, auth_headers):
    """Test history endpoint returns user's searches"""
    user = await create_test_user()
    await create_search_history(user_id=user.user_id, query="test query 1")
    await create_search_history(user_id=user.user_id, query="test query 2")

    response = await client.get("/api/v1/search/history", headers=auth_headers(user))

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2
    assert len(data["history"]) == 2

@pytest.mark.asyncio
async def test_history_endpoint_unauthenticated_returns_401(client):
    """Test history endpoint requires authentication"""
    response = await client.get("/api/v1/search/history")
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_history_endpoint_pagination_works(client, test_db, auth_headers):
    """Test history pagination with limit and offset"""
    user = await create_test_user()
    for i in range(30):
        await create_search_history(user_id=user.user_id, query=f"query {i}")

    response = await client.get("/api/v1/search/history?limit=10&offset=10", headers=auth_headers(user))

    assert response.status_code == 200
    data = response.json()
    assert data["limit"] == 10
    assert data["offset"] == 10
    assert len(data["history"]) <= 10

# ... 4 more tests for ordering, filtering, etc.
```

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/test_search_api_integration.py`

**Test Cases Required** (10+ tests):

```python
@pytest.mark.asyncio
async def test_search_end_to_end_with_highlighting(client, test_db):
    """Test complete search flow with result highlighting"""
    podcast = await create_test_podcast(
        title="Artificial Intelligence Podcast",
        description="Deep dives into AI and machine learning"
    )

    response = await client.get("/api/v1/search?q=artificial intelligence")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] > 0
    result = data["results"][0]
    assert result["id"] == podcast.podcast_id
    assert "<mark>" in result["highlightedTitle"]
    assert "<mark>" in result["highlightedDescription"]

# ... 9 more integration tests covering caching, rate limiting, search history logging
```

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Optional (public search available, private podcasts require auth)
- [x] **Authorization Required**: Conditional (private podcast access requires ownership)
- [x] **Input Validation**: Yes (query sanitization, parameter validation)
- [x] **Output Sanitization**: Yes (highlight HTML escaping)
- [x] **Rate Limiting**: Yes (60/min unauthenticated, 300/min authenticated)

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| q (query) | Max 500 chars, sanitized (no XSS), not empty |
| type | Enum: 'all', 'podcasts', 'episodes', 'topics' |
| limit | Integer 1-100 |
| offset | Integer ≥ 0 |
| podcast_id | Valid integer (if provided) |

**Validation Implementation**:
```python
from pydantic import BaseModel, Field, validator
from enum import Enum

class SearchType(str, Enum):
    ALL = "all"
    PODCASTS = "podcasts"
    EPISODES = "episodes"
    TOPICS = "topics"

class SearchRequest(BaseModel):
    """Search request validation"""

    q: str = Field(..., min_length=1, max_length=500, description="Search query")
    type: SearchType = Field(default=SearchType.ALL, description="Search type")
    podcast_id: Optional[int] = Field(default=None, ge=1, description="Filter by podcast")
    limit: int = Field(default=20, ge=1, le=100, description="Results per page")
    offset: int = Field(default=0, ge=0, description="Pagination offset")
    sort: str = Field(default="relevance", regex="^(relevance|date)$")

    @validator('q')
    def sanitize_query(cls, v):
        """Sanitize query to prevent XSS"""
        # Remove HTML tags
        import re
        v = re.sub(r'<[^>]+>', '', v)
        return v.strip()
```

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use parameterized statements (from SearchService)
- [x] **XSS Prevention**: Query sanitized, highlight output escaped
- [x] **CSRF Prevention**: N/A (GET requests)
- [x] **Authentication**: JWT tokens validated for private content
- [x] **Authorization**: Public/private filtering enforced
- [x] **Secrets Management**: No secrets in API layer
- [x] **Rate Limiting**: Implemented (60/min unauth, 300/min auth)
- [x] **HTTPS Only**: Enforced in production

---

### 6.3 Security Scanning

**Tools to Run**:
- [x] `bandit -r backend/app/api/` (Python security scanner)
- [x] Manual review of input validation

**Expected Result**: No HIGH or CRITICAL severity issues

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| API Response Time (p95) | < 200ms | API monitoring |
| Cache Hit Rate | > 50% | Redis metrics |
| Autocomplete Response Time | < 50ms | API monitoring |
| Database Query Time | < 100ms | Query profiling |

---

### 7.1 Caching Strategy

**Caching Implementation**:
| Data | Cache Type | TTL | Invalidation Strategy |
|------|------------|-----|----------------------|
| Search results | Redis | 5 min | On podcast/episode update (not implemented in Part 2) |
| Autocomplete suggestions | Redis | 10 min | Time-based only |

**Cache Keys**:
```python
# Search results
cache_key = f"search:{type}:{query}:{podcast_id}:{limit}:{offset}:{sort}"

# Autocomplete suggestions
cache_key = f"suggestions:{query}:{limit}"
```

---

### 7.2 Rate Limiting Strategy

**Rate Limits**:
- **Unauthenticated**: 60 requests/minute per IP
- **Authenticated**: 300 requests/minute per user

**Implementation**: Use existing rate limiting middleware (from F022)

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:
- `backend/app/api/v1/search.py` - Search API router
- `backend/app/schemas/search.py` - Request/response schemas (update from Part 1)
- `backend/app/services/search_highlighting_service.py` - Result highlighting
- `backend/app/models/search_history.py` - SearchHistory model
- `backend/alembic/versions/*_f034_part2_add_search_history.py` - Migration

**Key Functions/Classes**:

#### SearchRouter

```python
from fastapi import APIRouter, Depends, Query, HTTPException
from app.services.search_service import SearchService
from app.services.search_highlighting_service import SearchHighlightingService
from app.core.cache import cache_get, cache_set
from app.core.rate_limit import rate_limit

router = APIRouter(prefix="/api/v1/search", tags=["search"])

@router.get("")
@rate_limit(limit=60, authenticated_limit=300)
async def search(
    q: str = Query(..., min_length=1, max_length=500, description="Search query"),
    type: SearchType = Query(default=SearchType.ALL),
    podcast_id: Optional[int] = Query(default=None, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    sort: str = Query(default="relevance", regex="^(relevance|date)$"),
    user: Optional[User] = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db)
):
    """
    Search across podcasts, episodes, and topics.

    - **q**: Search query string (required)
    - **type**: Filter by type (all, podcasts, episodes, topics)
    - **podcast_id**: Filter episodes by podcast
    - **limit**: Results per page (1-100)
    - **offset**: Pagination offset
    - **sort**: Sort order (relevance, date)
    """
    # Check cache
    cache_key = f"search:{type}:{q}:{podcast_id}:{limit}:{offset}:{sort}"
    cached_result = await cache_get(cache_key)
    if cached_result:
        return {**cached_result, "cached": True}

    # Perform search
    search_service = SearchService(db)
    highlighting_service = SearchHighlightingService()

    if type == SearchType.ALL:
        results = await search_service.search_all(q, user, limit, offset)
    elif type == SearchType.PODCASTS:
        results = await search_service.search_podcasts(q, user, limit, offset)
    elif type == SearchType.EPISODES:
        results = await search_service.search_episodes(q, podcast_id, limit, offset)
    elif type == SearchType.TOPICS:
        results = await search_service.search_topics(q, limit, offset)

    # Apply highlighting
    highlighted_results = [
        highlighting_service.highlight_result(result, q)
        for result in results
    ]

    # Build response
    response = {
        "query": q,
        "type": type,
        "total": len(results),
        "limit": limit,
        "offset": offset,
        "results": highlighted_results,
        "facets": await _build_facets(results),
        "cached": False
    }

    # Cache response (5 minutes)
    await cache_set(cache_key, response, ttl=300)

    # Log search history (async, non-blocking)
    asyncio.create_task(
        _log_search_history(db, user, q, type, len(results), {"podcast_id": podcast_id})
    )

    return response
```

---

#### SearchHighlightingService

```python
from typing import Dict, Any
import re
from app.schemas.search import SearchResult

class SearchHighlightingService:
    """Service for highlighting search matches in results"""

    def highlight_result(self, result: SearchResult, query: str) -> Dict[str, Any]:
        """
        Highlight matching terms in search result.

        Args:
            result: Search result object
            query: Original search query

        Returns:
            Result dict with highlighted fields
        """
        # Extract keywords from query
        keywords = self._extract_keywords(query)

        # Highlight in title
        highlighted_title = self._highlight_text(result.title, keywords)

        # Highlight in description
        highlighted_description = self._highlight_text(result.description, keywords)

        # Build result dict
        return {
            "id": result.id,
            "type": result.type,
            "title": result.title,
            "description": result.description,
            "highlightedTitle": highlighted_title,
            "highlightedDescription": highlighted_description,
            "rank": result.rank,
            **result.dict(exclude={"id", "type", "title", "description", "rank"})
        }

    def _extract_keywords(self, query: str) -> List[str]:
        """Extract individual keywords from query"""
        # Remove operators (AND, OR, NOT)
        query = re.sub(r'\b(AND|OR|NOT)\b', ' ', query, flags=re.IGNORECASE)
        # Remove special characters
        query = re.sub(r'[^\w\s]', ' ', query)
        # Split into words
        keywords = query.split()
        # Remove short words (< 3 chars)
        keywords = [k for k in keywords if len(k) >= 3]
        return keywords

    def _highlight_text(self, text: str, keywords: List[str]) -> str:
        """Wrap keywords in <mark> tags"""
        if not text:
            return ""

        highlighted = text
        for keyword in keywords:
            # Case-insensitive replacement
            pattern = re.compile(re.escape(keyword), re.IGNORECASE)
            highlighted = pattern.sub(lambda m: f"<mark>{m.group(0)}</mark>", highlighted)

        return highlighted
```

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [x] API endpoints cause production errors
- [x] Rate limiting blocks legitimate users
- [x] Cache causes stale data issues
- [x] Search history logging fails

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin feature/F034-part2-api-endpoints-middleware
```

**Step 2: Rollback Database Migration**
```bash
cd backend
alembic downgrade -1
alembic current
```

**Step 3: Clear Cache**
```bash
redis-cli FLUSHDB
```

**Step 4: Verify Application**
```bash
curl http://localhost:8000/health
pytest tests/smoke/
```

---

## 10. Acceptance Criteria

All criteria must be met for feature to be considered complete:

### Functional Criteria
- [x] Search endpoint returns results for valid queries
- [x] Autocomplete suggestions work
- [x] Search history logged and retrievable
- [x] Result highlighting works
- [x] Pagination works (limit, offset)
- [x] Filtering works (type, podcast_id)
- [x] Caching works (cache hit/miss)
- [x] Rate limiting works (blocks excessive requests)

### Technical Criteria
- [x] All API endpoints documented in docs/api-design.md
- [x] Migration runs successfully (upgrade + downgrade)
- [x] search_history table created
- [x] No security vulnerabilities
- [x] Performance targets met (< 200ms API response)

### Testing Criteria
- [x] All unit tests pass (25+ tests)
- [x] All integration tests pass (10+ tests)
- [x] Test coverage ≥ 85%
- [x] Manual testing completed

---

## 11. Definition of Done

All items must be checked before feature is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85%
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation ✅
- [ ] This design document complete
- [ ] API changes documented in `docs/api-design.md`
- [ ] DB changes documented in `docs/db_datamodel.md`
- [ ] Code comments added for complex logic
- [ ] Docstrings added for all public functions

### Database ✅
- [ ] Alembic migration created and tested
- [ ] Migration rollback tested
- [ ] `docs/db_datamodel.md` updated with search_history table

### API Alignment ✅
- [ ] Backend endpoints match frontend calls (will verify in Part 3)
- [ ] `docs/api-design.md` documents all endpoints
- [ ] Request/response schemas match

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Feature works in test environment
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met
- [ ] Security requirements met

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F034-Part2-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F034-Part2-review-prompt.md`
- **Agent Launch**: `docs/prompts/F034-Part2-agent-launch.md`
- **Implementation Report**: `docs/reports/F034-Part2-implementation-report.md` (generated by developer agent)
- **Code Review Report**: `docs/reports/F034-Part2-code-review-report.md` (generated by reviewer agent)

### Related Features
- **Depends On**: F034-Part1 (Database Schema & Backend Search Service) - REQUIRED
- **Blocks**: F034-Part3 (Frontend Search UI & E2E Tests)
- **Related**: F022 (Rate Limiting - applied to search endpoints)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F034-part2-api-endpoints-middleware`
- **Git Commits**: TBD

---

**Document End**
