# F026-Part1 - Public Library Browsing Page (Backend API)

**Feature ID**: F026-Part1
**Version**: 1.0
**Last Updated**: 2025-11-10
**Status**: Design
**Author**: AI Technical Writer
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

This is Part 1 of F026 (Public Library Browsing Page), focused on **backend API endpoints** that enable browsing and filtering of publicly published podcast episodes. This part creates the API foundation that Part 2 (Frontend UI) will consume.

The backend provides RESTful API endpoints for:
- Listing public episodes with pagination
- Filtering episodes by topic/category, date range, duration
- Sorting episodes by recent, popular (play count), trending, top-rated
- Retrieving individual episode details
- Public access (no authentication required for browsing)

This enables the core discovery mechanism for PodForger's public library, where users can find AI-generated podcast content across all topics.

### Feature ID
- **ID**: F026-Part1
- **Parent Feature**: F026 (Public Library Browsing Page)
- **Phase**: Phase 2 - Public Library Core
- **Priority**: CRITICAL
- **Effort Estimate**: Medium (2-3 days)

### Dependencies
- **Depends On**:
  - F025: Public/Private Episode Publishing Control - The `episodes.is_public` column must exist for this feature to work
  - Phase 1 Backend Complete - Core API infrastructure, authentication, database models
- **Blocks**:
  - F026-Part2: Frontend Library Page - Frontend needs these APIs to display the public library

### Affected Modules
- [x] Backend (Python/FastAPI)
- [ ] Frontend (Next.js/React) - Part 2
- [ ] Database (PostgreSQL) - No new migrations, uses existing schema
- [ ] TTS Service - Not affected
- [ ] Task Queue / Worker - Not affected
- [ ] Documentation Only

### Related Documents
- **Functional Requirements**: `docs/design/Future_Enhancements_Phase2_overview.md` (F026 section)
- **API Design**: `docs/api-design.md` (will be updated with new endpoints)
- **Database Schema**: `docs/db_datamodel.md` (episodes table with is_public flag)
- **Part 2**: `docs/design/F026-Part2-Frontend-UI.md` (frontend implementation)

---

## 2. Database Changes

### Schema Changes Required
- [ ] **YES** - Database schema will be modified (complete sections below)
- [x] **NO** - No database changes (skip to Section 3)

**Rationale**: This feature uses the existing `episodes` table with the `is_public` boolean column added by F025. No new tables or columns are needed.

**Existing Schema Used**:
- `episodes` table with `is_public` column (from F025)
- `podcasts` table for podcast metadata
- `users` table for creator information
- `episode_topics` and `topics` tables for topic filtering
- `content_areas` table for category filtering

**Recommended Index** (if not already exists from F025):
```sql
-- Improves performance for public episode queries
CREATE INDEX IF NOT EXISTS idx_episodes_public_published
ON episodes(is_public, published_date DESC)
WHERE is_public = TRUE AND status = 'completed';
```

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API endpoints will be added/modified (complete sections below)
- [ ] **NO** - No API changes (skip to Section 4)

---

### 3.1 Endpoints Added/Modified

#### Endpoint 1: List Public Episodes

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/public/episodes` |
| **Frontend URL** | `/api/v1/public/episodes` |
| **Authentication** | Optional (public endpoint, but returns more data if authenticated) |
| **Authorization** | Public (anyone can access) |

**Query Parameters**:
```typescript
{
  // Pagination
  limit?: number;        // Default: 20, Max: 100
  offset?: number;       // Default: 0
  cursor?: string;       // Alternative to offset-based pagination

  // Filtering
  topic_ids?: number[];       // Filter by topic IDs (comma-separated)
  content_area_slug?: string; // Filter by content area
  min_duration?: number;      // Minimum duration in minutes
  max_duration?: number;      // Maximum duration in minutes
  published_after?: string;   // ISO 8601 date
  published_before?: string;  // ISO 8601 date

  // Sorting
  sort?: 'recent' | 'popular' | 'trending' | 'top_rated';  // Default: 'recent'

  // Search (future enhancement)
  q?: string;  // Search query (optional, not in MVP)
}
```

**Request Example**:
```
GET /api/v1/public/episodes?limit=20&sort=popular&topic_ids=1,5&min_duration=10
```

**Response Schema (Success - 200 OK)**:
```json
{
  "data": [
    {
      "episode_id": 123,
      "title": "The Future of AI in 2025",
      "description": "A deep dive into emerging AI trends...",
      "audio_url": "https://cdn.podforger.com/audio/episode_123.mp3",
      "duration_seconds": 1800,
      "duration_formatted": "30:00",
      "file_size_bytes": 14500000,
      "file_size_formatted": "14.5 MB",
      "thumbnail_url": "https://cdn.podforger.com/thumbnails/episode_123.jpg",
      "published_date": "2025-11-09T10:00:00Z",
      "play_count": 1523,
      "rating": 4.7,
      "rating_count": 89,
      "podcast": {
        "podcast_id": 45,
        "title": "Tech News Daily",
        "description": "Daily technology news podcast",
        "cover_image_url": "https://cdn.podforger.com/covers/podcast_45.jpg"
      },
      "creator": {
        "user_id": 67,
        "username": "techfan_2025",
        "display_name": "Tech Fan",
        "avatar_url": "https://cdn.podforger.com/avatars/user_67.jpg"
      },
      "topics": [
        {
          "topic_id": 1,
          "title": "Artificial Intelligence",
          "slug": "artificial-intelligence"
        },
        {
          "topic_id": 5,
          "title": "Technology Trends",
          "slug": "technology-trends"
        }
      ],
      "content_area": {
        "slug": "technology",
        "name": "Technology"
      }
    }
  ],
  "pagination": {
    "total_count": 342,
    "limit": 20,
    "offset": 0,
    "has_more": true,
    "next_cursor": "eyJpZCI6MTIzLCJzb3J0IjoicmVjZW50In0="
  },
  "filters_applied": {
    "topic_ids": [1, 5],
    "min_duration": 10,
    "sort": "popular"
  }
}
```

**Response Schema (Error - 400 Bad Request)**:
```json
{
  "detail": "Invalid query parameters",
  "errors": [
    {
      "field": "min_duration",
      "message": "min_duration must be a positive integer"
    }
  ]
}
```

**Status Codes**:
- `200 OK` - Success, episodes returned (may be empty array)
- `400 Bad Request` - Invalid query parameters
- `422 Unprocessable Entity` - Validation error in query params
- `500 Internal Server Error` - Server error

**Business Logic**:
1. Parse and validate query parameters
2. Build SQL query with filters:
   - Always filter: `is_public = TRUE AND status = 'completed'`
   - Apply topic filter if `topic_ids` provided
   - Apply content area filter if `content_area_slug` provided
   - Apply duration filters if provided
   - Apply date range filters if provided
3. Apply sorting:
   - `recent`: ORDER BY published_date DESC
   - `popular`: ORDER BY play_count DESC, published_date DESC
   - `trending`: ORDER BY (play_count in last 7 days) DESC
   - `top_rated`: ORDER BY rating DESC, rating_count DESC
4. Apply pagination (limit/offset or cursor)
5. Join with related tables for podcast, creator, topics
6. Return formatted response with pagination metadata

**Performance Considerations**:
- Use database indexes on `is_public`, `published_date`, `play_count`, `rating`
- Limit max page size to 100 to prevent abuse
- Consider caching popular queries (recent episodes, trending)
- Use SELECT with specific columns (avoid SELECT *)

---

#### Endpoint 2: Get Public Episode Details

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/public/episodes/{episode_id}` |
| **Frontend URL** | `/api/v1/public/episodes/{episode_id}` |
| **Authentication** | Optional (public endpoint) |
| **Authorization** | Public (anyone can access public episodes) |

**Path Parameters**:
- `episode_id` (integer, required): The episode ID

**Request Example**:
```
GET /api/v1/public/episodes/123
```

**Response Schema (Success - 200 OK)**:
```json
{
  "episode_id": 123,
  "title": "The Future of AI in 2025",
  "description": "A deep dive into emerging AI trends including large language models, autonomous systems, and ethical considerations. We explore expert predictions and analyze current research directions.",
  "script_content": "Welcome to Tech News Daily! I'm Alex, and today we're diving into...",
  "audio_url": "https://cdn.podforger.com/audio/episode_123.mp3",
  "duration_seconds": 1800,
  "duration_formatted": "30:00",
  "file_size_bytes": 14500000,
  "file_size_formatted": "14.5 MB",
  "thumbnail_url": "https://cdn.podforger.com/thumbnails/episode_123.jpg",
  "published_date": "2025-11-09T10:00:00Z",
  "created_date": "2025-11-08T15:30:00Z",
  "play_count": 1523,
  "download_count": 342,
  "rating": 4.7,
  "rating_count": 89,
  "podcast": {
    "podcast_id": 45,
    "title": "Tech News Daily",
    "description": "Daily technology news podcast",
    "language": "en",
    "cover_image_url": "https://cdn.podforger.com/covers/podcast_45.jpg",
    "subscriber_count": 2340,
    "episode_count": 145
  },
  "creator": {
    "user_id": 67,
    "username": "techfan_2025",
    "display_name": "Tech Fan",
    "avatar_url": "https://cdn.podforger.com/avatars/user_67.jpg",
    "bio": "Technology enthusiast and podcast creator"
  },
  "casters": [
    {
      "caster_id": 89,
      "name": "Alex Thompson",
      "role": "host",
      "bio": "Tech enthusiast with 10 years in software development",
      "avatar_url": "https://cdn.podforger.com/caster_avatars/89.jpg"
    },
    {
      "caster_id": 90,
      "name": "Sam Rivera",
      "role": "guest",
      "bio": "AI researcher and tech commentator",
      "avatar_url": "https://cdn.podforger.com/caster_avatars/90.jpg"
    }
  ],
  "topics": [
    {
      "topic_id": 1,
      "title": "Artificial Intelligence",
      "slug": "artificial-intelligence",
      "description": "AI research, applications, and implications"
    },
    {
      "topic_id": 5,
      "title": "Technology Trends",
      "slug": "technology-trends",
      "description": "Emerging trends in technology"
    }
  ],
  "content_area": {
    "slug": "technology",
    "name": "Technology",
    "description": "Technology, software, and innovation"
  },
  "source_articles": [
    {
      "article_id": 456,
      "title": "OpenAI Announces GPT-5",
      "url": "https://techcrunch.com/2025/11/01/openai-gpt5",
      "source_name": "TechCrunch",
      "published_date": "2025-11-01T08:00:00Z"
    }
  ],
  "related_episodes": [
    {
      "episode_id": 120,
      "title": "AI Ethics in Practice",
      "thumbnail_url": "https://cdn.podforger.com/thumbnails/episode_120.jpg",
      "duration_formatted": "25:00",
      "rating": 4.5
    }
  ],
  "share_url": "https://podforger.com/e/123",
  "rss_feed_url": "https://podforger.com/feeds/podcast/45.xml"
}
```

**Response Schema (Error - 404 Not Found)**:
```json
{
  "detail": "Episode not found or not public"
}
```

**Status Codes**:
- `200 OK` - Success, episode details returned
- `404 Not Found` - Episode doesn't exist or is not public
- `500 Internal Server Error` - Server error

**Business Logic**:
1. Query episode by ID
2. Verify episode is public (`is_public = TRUE`) and completed (`status = 'completed'`)
3. If not public or not found, return 404
4. Join with related tables:
   - Podcast details
   - Creator/user details
   - Casters (hosts and guests)
   - Topics
   - Content area
   - Source articles (limited to 5 most recent)
   - Related episodes (same topics, limit 5)
5. Increment play_count (async, non-blocking)
6. Return complete episode details

**Performance Considerations**:
- Cache episode details (invalidate on update)
- Use single query with JOINs where possible
- Load related episodes asynchronously if needed
- Increment play_count in background task

---

#### Endpoint 3: Get Content Areas (for filtering)

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/public/content-areas` |
| **Frontend URL** | `/api/v1/public/content-areas` |
| **Authentication** | None (public endpoint) |
| **Authorization** | Public |

**Query Parameters**:
```typescript
{
  active_only?: boolean;  // Default: true, only return active content areas
}
```

**Request Example**:
```
GET /api/v1/public/content-areas?active_only=true
```

**Response Schema (Success - 200 OK)**:
```json
{
  "data": [
    {
      "slug": "technology",
      "name": "Technology",
      "description": "Technology, software, and innovation",
      "episode_count": 142,
      "icon": "🖥️"
    },
    {
      "slug": "business",
      "name": "Business",
      "description": "Business, entrepreneurship, and finance",
      "episode_count": 67,
      "icon": "💼"
    },
    {
      "slug": "science",
      "name": "Science",
      "description": "Scientific discoveries and research",
      "episode_count": 54,
      "icon": "🔬"
    }
  ]
}
```

**Status Codes**:
- `200 OK` - Success, content areas returned
- `500 Internal Server Error` - Server error

**Business Logic**:
1. Query all content areas (or only active if `active_only=true`)
2. Join with episodes to count public episodes per content area
3. Return sorted by episode_count DESC or alphabetically
4. Cache result (invalidate when new episode published)

---

### 3.2 Frontend/Backend URL Alignment Verification

**Verification Checklist**:
- [x] Backend URL matches frontend URL exactly
- [x] Path parameters consistent (e.g., `{episode_id}`)
- [x] Query parameters documented
- [x] Request/response schemas match on both sides

**URL Comparison Table**:
| Backend URL | Frontend URL | Match? |
|-------------|--------------|--------|
| /api/v1/public/episodes | /api/v1/public/episodes | ✅ |
| /api/v1/public/episodes/{episode_id} | /api/v1/public/episodes/{episode_id} | ✅ |
| /api/v1/public/content-areas | /api/v1/public/content-areas | ✅ |

---

### 3.3 docs/api-design.md Update

**Sections to Update**:
- [x] Endpoint list (add new endpoints)
- [x] Endpoint documentation (full details)
- [x] Request/response examples
- [x] Error response documentation
- [x] Authentication/authorization requirements

**Documentation Snippet** (copy this into api-design.md):
```markdown
### Public Library Endpoints

#### GET /api/v1/public/episodes

**Description**: List all public podcast episodes with filtering, sorting, and pagination.

**Authentication**: Optional (public endpoint, additional data returned if authenticated)

**Authorization**: Public (anyone can access)

**Query Parameters**:
- `limit` (integer, optional): Results per page (default: 20, max: 100)
- `offset` (integer, optional): Pagination offset (default: 0)
- `cursor` (string, optional): Cursor-based pagination token
- `topic_ids` (array, optional): Filter by topic IDs (comma-separated)
- `content_area_slug` (string, optional): Filter by content area
- `min_duration` (integer, optional): Minimum duration in minutes
- `max_duration` (integer, optional): Maximum duration in minutes
- `published_after` (string, optional): ISO 8601 date
- `published_before` (string, optional): ISO 8601 date
- `sort` (string, optional): Sort order ('recent' | 'popular' | 'trending' | 'top_rated')

**Response (200 OK)**:
```json
{
  "data": [...],
  "pagination": {...},
  "filters_applied": {...}
}
```

**Errors**:
- 400: Invalid query parameters
- 422: Validation error
- 500: Internal server error

---

#### GET /api/v1/public/episodes/{episode_id}

**Description**: Get detailed information for a single public episode.

**Authentication**: Optional

**Authorization**: Public (episode must be public)

**Path Parameters**:
- `episode_id` (integer, required): The episode ID

**Response (200 OK)**:
```json
{
  "episode_id": 123,
  "title": "...",
  "podcast": {...},
  "creator": {...},
  ...
}
```

**Errors**:
- 404: Episode not found or not public
- 500: Internal server error

---

#### GET /api/v1/public/content-areas

**Description**: List all content areas for filtering purposes.

**Authentication**: None

**Authorization**: Public

**Query Parameters**:
- `active_only` (boolean, optional): Only return active content areas (default: true)

**Response (200 OK)**:
```json
{
  "data": [
    {
      "slug": "technology",
      "name": "Technology",
      "episode_count": 142
    }
  ]
}
```
```

---

## 4. Seed Data / Configuration

### Seed Data Required
- [ ] **YES** - Seed data or configuration needed (complete sections below)
- [x] **NO** - No seed data required (skip to Section 5)

**Rationale**: This feature uses existing data from the database. No seed data is needed. Content areas and topics should already be seeded from previous features.

**Existing Data Used**:
- Content areas from `content_areas` table
- Topics from `topics` table
- Episodes marked as `is_public = TRUE` by users

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/api/v1/test_public_episodes.py`

**Test Cases Required**:

#### Test Case 1: List Public Episodes - Happy Path
```python
@pytest.mark.asyncio
async def test_list_public_episodes_success(client, test_db):
    """Test listing public episodes returns correct data"""
    # Arrange
    # Create test data: 3 public episodes, 2 private episodes
    podcast = await create_test_podcast(test_db, title="Test Podcast")
    public_episodes = await create_test_episodes(test_db, podcast_id=podcast.id, count=3, is_public=True)
    private_episodes = await create_test_episodes(test_db, podcast_id=podcast.id, count=2, is_public=False)

    # Act
    response = await client.get("/api/v1/public/episodes")

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 3  # Only public episodes returned
    assert all(ep["podcast"]["podcast_id"] == podcast.id for ep in data["data"])
    assert data["pagination"]["total_count"] == 3
```

#### Test Case 2: Filter by Topic
```python
@pytest.mark.asyncio
async def test_list_public_episodes_filter_by_topic(client, test_db):
    """Test filtering episodes by topic IDs"""
    # Arrange
    topic1 = await create_test_topic(test_db, title="AI")
    topic2 = await create_test_topic(test_db, title="Science")
    episode1 = await create_test_episode(test_db, is_public=True, topics=[topic1])
    episode2 = await create_test_episode(test_db, is_public=True, topics=[topic2])
    episode3 = await create_test_episode(test_db, is_public=True, topics=[topic1, topic2])

    # Act
    response = await client.get(f"/api/v1/public/episodes?topic_ids={topic1.id}")

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 2  # episode1 and episode3
    episode_ids = [ep["episode_id"] for ep in data["data"]]
    assert episode1.id in episode_ids
    assert episode3.id in episode_ids
    assert episode2.id not in episode_ids
```

#### Test Case 3: Sort by Popular
```python
@pytest.mark.asyncio
async def test_list_public_episodes_sort_by_popular(client, test_db):
    """Test sorting episodes by popularity (play count)"""
    # Arrange
    episode1 = await create_test_episode(test_db, is_public=True, play_count=100)
    episode2 = await create_test_episode(test_db, is_public=True, play_count=500)
    episode3 = await create_test_episode(test_db, is_public=True, play_count=250)

    # Act
    response = await client.get("/api/v1/public/episodes?sort=popular")

    # Assert
    assert response.status_code == 200
    data = response.json()
    episode_ids = [ep["episode_id"] for ep in data["data"]]
    assert episode_ids == [episode2.id, episode3.id, episode1.id]  # Sorted by play_count DESC
```

#### Test Case 4: Pagination
```python
@pytest.mark.asyncio
async def test_list_public_episodes_pagination(client, test_db):
    """Test pagination works correctly"""
    # Arrange
    await create_test_episodes(test_db, count=50, is_public=True)

    # Act - Get first page
    response1 = await client.get("/api/v1/public/episodes?limit=20&offset=0")

    # Assert - First page
    assert response1.status_code == 200
    data1 = response1.json()
    assert len(data1["data"]) == 20
    assert data1["pagination"]["has_more"] == True
    assert data1["pagination"]["total_count"] == 50

    # Act - Get second page
    response2 = await client.get("/api/v1/public/episodes?limit=20&offset=20")

    # Assert - Second page
    assert response2.status_code == 200
    data2 = response2.json()
    assert len(data2["data"]) == 20
    assert data2["pagination"]["has_more"] == True

    # Assert - No overlap between pages
    page1_ids = [ep["episode_id"] for ep in data1["data"]]
    page2_ids = [ep["episode_id"] for ep in data2["data"]]
    assert len(set(page1_ids) & set(page2_ids)) == 0  # No duplicates
```

#### Test Case 5: Invalid Query Parameters
```python
@pytest.mark.asyncio
async def test_list_public_episodes_invalid_params(client, test_db):
    """Test validation of query parameters"""
    # Act & Assert - Invalid limit
    response = await client.get("/api/v1/public/episodes?limit=200")
    assert response.status_code == 422  # Limit exceeds maximum

    # Act & Assert - Invalid duration
    response = await client.get("/api/v1/public/episodes?min_duration=-5")
    assert response.status_code == 422  # Negative duration

    # Act & Assert - Invalid sort option
    response = await client.get("/api/v1/public/episodes?sort=invalid")
    assert response.status_code == 422
```

#### Test Case 6: Get Episode Details - Success
```python
@pytest.mark.asyncio
async def test_get_episode_details_success(client, test_db):
    """Test retrieving public episode details"""
    # Arrange
    episode = await create_test_episode(test_db, is_public=True, status="completed")

    # Act
    response = await client.get(f"/api/v1/public/episodes/{episode.id}")

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["episode_id"] == episode.id
    assert data["title"] == episode.title
    assert "podcast" in data
    assert "creator" in data
    assert "topics" in data
```

#### Test Case 7: Get Episode Details - Not Public
```python
@pytest.mark.asyncio
async def test_get_episode_details_not_public(client, test_db):
    """Test accessing private episode returns 404"""
    # Arrange
    episode = await create_test_episode(test_db, is_public=False)

    # Act
    response = await client.get(f"/api/v1/public/episodes/{episode.id}")

    # Assert
    assert response.status_code == 404
    assert "not found or not public" in response.json()["detail"].lower()
```

#### Test Case 8: Get Episode Details - Not Found
```python
@pytest.mark.asyncio
async def test_get_episode_details_not_found(client, test_db):
    """Test accessing non-existent episode returns 404"""
    # Act
    response = await client.get("/api/v1/public/episodes/99999")

    # Assert
    assert response.status_code == 404
```

**Additional Test Cases**:
- [x] Test with valid input (happy path) - 8 tests above
- [x] Test with invalid input (validation errors) - Test Case 5
- [x] Test with edge cases (boundary values) - Pagination, limits
- [x] Test error handling (exceptions) - 404 cases
- [x] Test database interactions - All tests use test_db
- [ ] Test external API calls - Not applicable for this feature

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/test_public_library_api.py`

**Test Cases Required**:

#### Integration Test 1: End-to-End Episode Listing
```python
@pytest.mark.asyncio
async def test_public_library_full_flow(client, test_db):
    """Test complete flow of browsing public library"""
    # Arrange - Create realistic test data
    user = await create_test_user(test_db)
    podcast = await create_test_podcast(test_db, user_id=user.id, title="Tech Daily")
    content_area = await create_test_content_area(test_db, slug="technology")
    topic = await create_test_topic(test_db, title="AI", content_area_slug="technology")

    episodes = []
    for i in range(5):
        episode = await create_test_episode(
            test_db,
            podcast_id=podcast.id,
            is_public=True,
            status="completed",
            topics=[topic]
        )
        episodes.append(episode)

    # Act - List episodes
    response = await client.get("/api/v1/public/episodes?content_area_slug=technology")

    # Assert - Correct data structure
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 5

    # Verify each episode has required fields
    for ep in data["data"]:
        assert "episode_id" in ep
        assert "title" in ep
        assert "audio_url" in ep
        assert "podcast" in ep
        assert "creator" in ep
        assert "topics" in ep
        assert ep["content_area"]["slug"] == "technology"

    # Act - Get details for first episode
    first_episode_id = data["data"][0]["episode_id"]
    detail_response = await client.get(f"/api/v1/public/episodes/{first_episode_id}")

    # Assert - Details include more information
    assert detail_response.status_code == 200
    detail_data = detail_response.json()
    assert "script_content" in detail_data
    assert "casters" in detail_data
    assert "source_articles" in detail_data
```

#### Integration Test 2: Multi-Filter Combination
```python
@pytest.mark.asyncio
async def test_complex_filtering(client, test_db):
    """Test combining multiple filters"""
    # Arrange - Create diverse episodes
    topic1 = await create_test_topic(test_db, title="AI")
    topic2 = await create_test_topic(test_db, title="ML")

    # Short AI episode
    ep1 = await create_test_episode(test_db, is_public=True, topics=[topic1], duration_seconds=600)
    # Long AI episode
    ep2 = await create_test_episode(test_db, is_public=True, topics=[topic1], duration_seconds=3600)
    # Short ML episode
    ep3 = await create_test_episode(test_db, is_public=True, topics=[topic2], duration_seconds=900)

    # Act - Filter by topic and min duration
    response = await client.get(
        f"/api/v1/public/episodes?topic_ids={topic1.id}&min_duration=30"
    )

    # Assert - Only long AI episode returned
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 1
    assert data["data"][0]["episode_id"] == ep2.id
```

**Additional Integration Test Cases**:
- [x] Test API endpoint end-to-end - Test 1
- [x] Test database persistence - All tests
- [x] Test with real database (not mocks) - Using test_db fixture
- [x] Test authentication/authorization - Public endpoints, no auth needed
- [x] Test error responses - Covered in unit tests

---

### 5.3 Frontend Tests (if applicable)

**Not applicable for Part 1** - Frontend tests will be in Part 2 (F026-Part2).

---

### 5.4 E2E Tests (if applicable)

**Not applicable for Part 1** - E2E tests will be in Part 2 after frontend is implemented.

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: No (public endpoints)
- [x] **Authorization Required**: Public access (anyone can view public episodes)
- [x] **Input Validation**: Yes (query parameters, path parameters)
- [x] **Output Sanitization**: Yes (prevent XSS in returned data)

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| limit | Integer, min: 1, max: 100 |
| offset | Integer, min: 0 |
| episode_id | Integer, positive |
| topic_ids | Array of integers, positive |
| content_area_slug | String, max 50 chars, alphanumeric + hyphen only |
| min_duration | Integer, min: 0, max: 999 |
| max_duration | Integer, min: 0, max: 999 |
| published_after | ISO 8601 date string, valid date |
| published_before | ISO 8601 date string, valid date |
| sort | Enum: 'recent', 'popular', 'trending', 'top_rated' |

**Validation Implementation**:
```python
from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum

class SortOption(str, Enum):
    RECENT = "recent"
    POPULAR = "popular"
    TRENDING = "trending"
    TOP_RATED = "top_rated"

class PublicEpisodesQueryParams(BaseModel):
    limit: Optional[int] = Field(20, ge=1, le=100, description="Results per page")
    offset: Optional[int] = Field(0, ge=0, description="Pagination offset")
    cursor: Optional[str] = Field(None, max_length=500)
    topic_ids: Optional[List[int]] = Field(None, description="Filter by topic IDs")
    content_area_slug: Optional[str] = Field(None, max_length=50, regex=r'^[a-z0-9-]+$')
    min_duration: Optional[int] = Field(None, ge=0, le=999, description="Min duration in minutes")
    max_duration: Optional[int] = Field(None, ge=0, le=999, description="Max duration in minutes")
    published_after: Optional[datetime] = None
    published_before: Optional[datetime] = None
    sort: Optional[SortOption] = Field(SortOption.RECENT)

    @validator('max_duration')
    def validate_duration_range(cls, v, values):
        if v is not None and 'min_duration' in values and values['min_duration'] is not None:
            if v < values['min_duration']:
                raise ValueError('max_duration must be >= min_duration')
        return v

    @validator('published_before')
    def validate_date_range(cls, v, values):
        if v is not None and 'published_after' in values and values['published_after'] is not None:
            if v < values['published_after']:
                raise ValueError('published_before must be >= published_after')
        return v

    @validator('topic_ids')
    def validate_topic_ids(cls, v):
        if v is not None:
            if len(v) > 20:
                raise ValueError('Maximum 20 topic IDs allowed')
            if any(tid <= 0 for tid in v):
                raise ValueError('Topic IDs must be positive integers')
        return v
```

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use parameterized statements (SQLAlchemy ORM)
- [x] **XSS Prevention**: All user input sanitized before storing, HTML escaped in responses
- [x] **CSRF Prevention**: Not applicable (GET requests, no state changes)
- [x] **Authentication**: Optional, public endpoints
- [x] **Authorization**: Public access only to `is_public=TRUE` episodes
- [x] **Secrets Management**: No secrets in this feature
- [x] **Rate Limiting**: Should be applied to prevent abuse (100 req/min recommended)
- [x] **HTTPS Only**: Enforced at infrastructure level

**Additional Security Measures**:
- Prevent enumeration attacks: Return same error for "not found" and "not public"
- Sanitize user-generated content (episode titles, descriptions) before returning
- Validate all enum values (sort options)
- Limit pagination to prevent resource exhaustion (max 100 per page)

---

### 6.3 Security Scanning

**Tools to Run**:
- [x] `bandit -r backend/` (Python security scanner)
- [ ] `npm audit` - Not applicable (no frontend in Part 1)
- [x] Manual review of authentication/authorization logic

**Expected Result**: No HIGH or CRITICAL severity issues

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| API Response Time (p95) | < 500ms | API monitoring, load testing |
| Database Query Time | < 100ms | Query EXPLAIN, slow query log |
| Throughput | > 100 req/s | Load testing with realistic data |
| Concurrent Users | > 1000 | Load testing |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] No N+1 queries (use joins or eager loading)
- [x] Appropriate indexes defined
- [x] Query EXPLAIN reviewed for complex queries
- [x] Pagination implemented for large result sets

**Required Indexes**:
```sql
-- Primary index for public episodes (from F025)
CREATE INDEX IF NOT EXISTS idx_episodes_public_published
ON episodes(is_public, published_date DESC)
WHERE is_public = TRUE AND status = 'completed';

-- Index for sorting by popularity
CREATE INDEX IF NOT EXISTS idx_episodes_public_popular
ON episodes(is_public, play_count DESC, published_date DESC)
WHERE is_public = TRUE AND status = 'completed';

-- Index for sorting by rating
CREATE INDEX IF NOT EXISTS idx_episodes_public_rating
ON episodes(is_public, rating DESC, rating_count DESC)
WHERE is_public = TRUE AND status = 'completed';

-- Index for topic filtering (many-to-many)
CREATE INDEX IF NOT EXISTS idx_episode_topics_topic_id
ON episode_topics(topic_id, episode_id);

-- Composite index for content area filtering
CREATE INDEX IF NOT EXISTS idx_episodes_content_area
ON episodes(content_area_slug, is_public, published_date DESC)
WHERE is_public = TRUE;
```

**Example Optimized Query**:
```sql
-- GOOD: Single query with joins
SELECT
    e.episode_id,
    e.title,
    e.description,
    e.audio_url,
    e.duration_seconds,
    e.published_date,
    e.play_count,
    e.rating,
    p.podcast_id,
    p.title as podcast_title,
    p.cover_image_url,
    u.user_id,
    u.username,
    u.display_name,
    u.avatar_url
FROM episodes e
INNER JOIN podcasts p ON p.podcast_id = e.podcast_id
INNER JOIN users u ON u.user_id = p.user_id
WHERE e.is_public = TRUE
  AND e.status = 'completed'
ORDER BY e.published_date DESC
LIMIT 20 OFFSET 0;

-- For topic filtering, use EXISTS subquery to avoid duplicate rows
SELECT e.*
FROM episodes e
WHERE e.is_public = TRUE
  AND e.status = 'completed'
  AND EXISTS (
    SELECT 1 FROM episode_topics et
    WHERE et.episode_id = e.episode_id
      AND et.topic_id IN (1, 5, 10)
  )
ORDER BY e.published_date DESC;
```

---

### 7.2 Caching Strategy

**Caching Needed**: [x] Yes [ ] No

**Cache Implementation**:
| Data | Cache Type | TTL | Invalidation Strategy |
|------|------------|-----|----------------------|
| Public episodes list (recent) | Redis | 5 min | On new episode published |
| Public episodes list (popular) | Redis | 15 min | On play_count update (hourly batch) |
| Episode details | Redis | 30 min | On episode update/unpublish |
| Content areas list | Redis | 1 hour | On content area update |
| Topic counts | Redis | 15 min | On new episode published |

**Cache Key Patterns**:
```python
# List endpoints
f"public:episodes:list:{sort}:{filters_hash}:page:{page}"

# Detail endpoint
f"public:episodes:detail:{episode_id}"

# Content areas
"public:content_areas:active"

# Cache invalidation on publish
async def on_episode_published(episode_id: int):
    # Invalidate list caches
    await redis.delete_pattern("public:episodes:list:*")
    # Invalidate detail cache
    await redis.delete(f"public:episodes:detail:{episode_id}")
```

**Implementation Note**: Caching is optional for MVP but recommended for production scale.

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:
- `backend/app/api/v1/public_library.py` - API endpoints (NEW)
- `backend/app/services/public_library_service.py` - Business logic (NEW)
- `backend/app/schemas/public_library.py` - Pydantic schemas (NEW)
- `backend/app/models/` - No new models needed (uses existing)
- `backend/app/core/dependencies.py` - Add pagination dependencies (MODIFY)

**Key Functions/Classes**:

#### PublicLibraryService
```python
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, desc, asc, func
from sqlalchemy.orm import selectinload, joinedload
from datetime import datetime, timedelta

from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user import User
from app.models.topic import Topic
from app.models.content_area import ContentArea
from app.models.episode_topic import EpisodeTopic
from app.schemas.public_library import (
    PublicEpisodesQueryParams,
    PublicEpisodeListResponse,
    PublicEpisodeDetailResponse,
    ContentAreaListResponse
)

class PublicLibraryService:
    """Service for handling public library browsing and discovery"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_public_episodes(
        self,
        params: PublicEpisodesQueryParams
    ) -> PublicEpisodeListResponse:
        """
        List public episodes with filtering, sorting, and pagination

        Args:
            params: Query parameters (filters, sort, pagination)

        Returns:
            PublicEpisodeListResponse with episodes and pagination metadata

        Raises:
            ValidationError: If query parameters are invalid
        """
        # Build base query
        query = select(Episode).where(
            and_(
                Episode.is_public == True,
                Episode.status == 'completed'
            )
        )

        # Apply filters
        query = self._apply_filters(query, params)

        # Apply sorting
        query = self._apply_sorting(query, params)

        # Get total count (before pagination)
        count_query = select(func.count()).select_from(query.subquery())
        total_count = await self.db.scalar(count_query)

        # Apply pagination
        query = query.limit(params.limit).offset(params.offset)

        # Eager load relationships
        query = query.options(
            joinedload(Episode.podcast).joinedload(Podcast.user),
            selectinload(Episode.topics),
            selectinload(Episode.content_area)
        )

        # Execute query
        result = await self.db.execute(query)
        episodes = result.unique().scalars().all()

        # Build response
        return PublicEpisodeListResponse(
            data=[self._episode_to_list_item(ep) for ep in episodes],
            pagination={
                'total_count': total_count,
                'limit': params.limit,
                'offset': params.offset,
                'has_more': (params.offset + params.limit) < total_count
            },
            filters_applied=params.dict(exclude_none=True)
        )

    def _apply_filters(self, query, params: PublicEpisodesQueryParams):
        """Apply filters to query based on parameters"""
        # Topic filter
        if params.topic_ids:
            query = query.where(
                Episode.episode_id.in_(
                    select(EpisodeTopic.episode_id).where(
                        EpisodeTopic.topic_id.in_(params.topic_ids)
                    )
                )
            )

        # Content area filter
        if params.content_area_slug:
            query = query.where(Episode.content_area_slug == params.content_area_slug)

        # Duration filters
        if params.min_duration:
            query = query.where(Episode.duration_seconds >= params.min_duration * 60)
        if params.max_duration:
            query = query.where(Episode.duration_seconds <= params.max_duration * 60)

        # Date range filters
        if params.published_after:
            query = query.where(Episode.published_date >= params.published_after)
        if params.published_before:
            query = query.where(Episode.published_date <= params.published_before)

        return query

    def _apply_sorting(self, query, params: PublicEpisodesQueryParams):
        """Apply sorting to query based on sort parameter"""
        if params.sort == 'recent':
            query = query.order_by(desc(Episode.published_date))
        elif params.sort == 'popular':
            query = query.order_by(
                desc(Episode.play_count),
                desc(Episode.published_date)
            )
        elif params.sort == 'trending':
            # Trending: High play count in last 7 days
            # Simplified: Use play_count with recent weight
            # TODO: Implement proper trending calculation with play_count_7d column
            query = query.order_by(
                desc(Episode.play_count),
                desc(Episode.published_date)
            )
        elif params.sort == 'top_rated':
            query = query.order_by(
                desc(Episode.rating),
                desc(Episode.rating_count),
                desc(Episode.published_date)
            )

        return query

    def _episode_to_list_item(self, episode: Episode) -> Dict[str, Any]:
        """Convert Episode model to list item response format"""
        return {
            'episode_id': episode.episode_id,
            'title': episode.title,
            'description': episode.description,
            'audio_url': episode.audio_url,
            'duration_seconds': episode.duration_seconds,
            'duration_formatted': self._format_duration(episode.duration_seconds),
            'file_size_bytes': episode.file_size_bytes,
            'file_size_formatted': self._format_file_size(episode.file_size_bytes),
            'thumbnail_url': episode.thumbnail_url,
            'published_date': episode.published_date.isoformat(),
            'play_count': episode.play_count or 0,
            'rating': episode.rating or 0.0,
            'rating_count': episode.rating_count or 0,
            'podcast': {
                'podcast_id': episode.podcast.podcast_id,
                'title': episode.podcast.title,
                'description': episode.podcast.description,
                'cover_image_url': episode.podcast.cover_image_url
            },
            'creator': {
                'user_id': episode.podcast.user.user_id,
                'username': episode.podcast.user.username,
                'display_name': episode.podcast.user.display_name,
                'avatar_url': episode.podcast.user.avatar_url
            },
            'topics': [
                {
                    'topic_id': topic.topic_id,
                    'title': topic.title,
                    'slug': topic.slug
                }
                for topic in episode.topics
            ],
            'content_area': {
                'slug': episode.content_area.slug,
                'name': episode.content_area.name
            } if episode.content_area else None
        }

    async def get_episode_details(self, episode_id: int) -> Optional[PublicEpisodeDetailResponse]:
        """
        Get detailed information for a single public episode

        Args:
            episode_id: The episode ID

        Returns:
            PublicEpisodeDetailResponse or None if not found/not public

        Raises:
            HTTPException: 404 if episode not found or not public
        """
        # Query episode with all relationships
        query = select(Episode).where(
            and_(
                Episode.episode_id == episode_id,
                Episode.is_public == True,
                Episode.status == 'completed'
            )
        ).options(
            joinedload(Episode.podcast).joinedload(Podcast.user),
            selectinload(Episode.topics),
            selectinload(Episode.content_area),
            selectinload(Episode.casters),
            selectinload(Episode.source_articles).limit(5)
        )

        result = await self.db.execute(query)
        episode = result.unique().scalar_one_or_none()

        if not episode:
            return None

        # Increment play count (async, non-blocking)
        await self._increment_play_count(episode_id)

        # Get related episodes (same topics, limit 5)
        related_episodes = await self._get_related_episodes(episode, limit=5)

        # Build detailed response
        return self._episode_to_detail_response(episode, related_episodes)

    async def _increment_play_count(self, episode_id: int):
        """Increment play count for episode (non-blocking)"""
        # TODO: Implement as background task or batch update
        await self.db.execute(
            update(Episode)
            .where(Episode.episode_id == episode_id)
            .values(play_count=Episode.play_count + 1)
        )
        await self.db.commit()

    async def _get_related_episodes(self, episode: Episode, limit: int = 5) -> List[Episode]:
        """Get related episodes based on shared topics"""
        if not episode.topics:
            return []

        topic_ids = [t.topic_id for t in episode.topics]

        query = select(Episode).where(
            and_(
                Episode.is_public == True,
                Episode.status == 'completed',
                Episode.episode_id != episode.episode_id,
                Episode.episode_id.in_(
                    select(EpisodeTopic.episode_id).where(
                        EpisodeTopic.topic_id.in_(topic_ids)
                    )
                )
            )
        ).order_by(desc(Episode.play_count)).limit(limit)

        result = await self.db.execute(query)
        return result.scalars().all()

    def _episode_to_detail_response(self, episode: Episode, related: List[Episode]) -> Dict[str, Any]:
        """Convert Episode model to detail response format"""
        # Start with list item format
        detail = self._episode_to_list_item(episode)

        # Add additional detail fields
        detail.update({
            'script_content': episode.script_content,
            'created_date': episode.created_date.isoformat(),
            'download_count': episode.download_count or 0,
            'podcast': {
                **detail['podcast'],
                'language': episode.podcast.language,
                'subscriber_count': episode.podcast.subscriber_count or 0,
                'episode_count': episode.podcast.episode_count or 0
            },
            'creator': {
                **detail['creator'],
                'bio': episode.podcast.user.bio
            },
            'casters': [
                {
                    'caster_id': caster.caster_id,
                    'name': caster.name,
                    'role': caster.role,
                    'bio': caster.bio,
                    'avatar_url': caster.avatar_url
                }
                for caster in episode.casters
            ],
            'source_articles': [
                {
                    'article_id': article.article_id,
                    'title': article.title,
                    'url': article.url,
                    'source_name': article.source_name,
                    'published_date': article.published_date.isoformat()
                }
                for article in episode.source_articles
            ],
            'related_episodes': [
                {
                    'episode_id': ep.episode_id,
                    'title': ep.title,
                    'thumbnail_url': ep.thumbnail_url,
                    'duration_formatted': self._format_duration(ep.duration_seconds),
                    'rating': ep.rating or 0.0
                }
                for ep in related
            ],
            'share_url': f"https://podforger.com/e/{episode.episode_id}",
            'rss_feed_url': f"https://podforger.com/feeds/podcast/{episode.podcast.podcast_id}.xml"
        })

        return detail

    async def list_content_areas(self, active_only: bool = True) -> ContentAreaListResponse:
        """
        List all content areas with episode counts

        Args:
            active_only: Only return active content areas

        Returns:
            ContentAreaListResponse with content areas and episode counts
        """
        query = select(ContentArea)

        if active_only:
            query = query.where(ContentArea.is_active == True)

        # Get episode counts per content area
        # TODO: Optimize with subquery or join

        result = await self.db.execute(query)
        content_areas = result.scalars().all()

        # Get episode counts
        data = []
        for ca in content_areas:
            count_query = select(func.count()).select_from(Episode).where(
                and_(
                    Episode.content_area_slug == ca.slug,
                    Episode.is_public == True,
                    Episode.status == 'completed'
                )
            )
            count = await self.db.scalar(count_query)

            data.append({
                'slug': ca.slug,
                'name': ca.name,
                'description': ca.description,
                'episode_count': count,
                'icon': ca.icon
            })

        # Sort by episode count DESC
        data.sort(key=lambda x: x['episode_count'], reverse=True)

        return {'data': data}

    @staticmethod
    def _format_duration(seconds: int) -> str:
        """Format duration from seconds to HH:MM:SS or MM:SS"""
        if not seconds:
            return "0:00"

        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60

        if hours > 0:
            return f"{hours}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes}:{secs:02d}"

    @staticmethod
    def _format_file_size(bytes: int) -> str:
        """Format file size from bytes to human-readable format"""
        if not bytes:
            return "0 B"

        for unit in ['B', 'KB', 'MB', 'GB']:
            if bytes < 1024.0:
                return f"{bytes:.1f} {unit}"
            bytes /= 1024.0

        return f"{bytes:.1f} TB"
```

#### API Router
```python
# backend/app/api/v1/public_library.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List

from app.core.database import get_db
from app.services.public_library_service import PublicLibraryService
from app.schemas.public_library import (
    PublicEpisodesQueryParams,
    PublicEpisodeListResponse,
    PublicEpisodeDetailResponse,
    ContentAreaListResponse
)

router = APIRouter(prefix="/public", tags=["Public Library"])

@router.get("/episodes", response_model=PublicEpisodeListResponse)
async def list_public_episodes(
    limit: int = Query(20, ge=1, le=100, description="Results per page"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    topic_ids: Optional[str] = Query(None, description="Comma-separated topic IDs"),
    content_area_slug: Optional[str] = Query(None, max_length=50),
    min_duration: Optional[int] = Query(None, ge=0, le=999),
    max_duration: Optional[int] = Query(None, ge=0, le=999),
    published_after: Optional[str] = Query(None),
    published_before: Optional[str] = Query(None),
    sort: str = Query('recent', regex='^(recent|popular|trending|top_rated)$'),
    db: AsyncSession = Depends(get_db)
):
    """
    List all public podcast episodes with filtering, sorting, and pagination.

    This endpoint is public and does not require authentication.
    """
    # Parse topic_ids from comma-separated string
    topic_ids_list = None
    if topic_ids:
        try:
            topic_ids_list = [int(tid) for tid in topic_ids.split(',')]
        except ValueError:
            raise HTTPException(status_code=422, detail="Invalid topic_ids format")

    # Build query params
    params = PublicEpisodesQueryParams(
        limit=limit,
        offset=offset,
        topic_ids=topic_ids_list,
        content_area_slug=content_area_slug,
        min_duration=min_duration,
        max_duration=max_duration,
        published_after=published_after,
        published_before=published_before,
        sort=sort
    )

    # Execute query
    service = PublicLibraryService(db)
    return await service.list_public_episodes(params)

@router.get("/episodes/{episode_id}", response_model=PublicEpisodeDetailResponse)
async def get_public_episode_details(
    episode_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Get detailed information for a single public episode.

    Returns 404 if episode is not found or not public.
    """
    service = PublicLibraryService(db)
    episode = await service.get_episode_details(episode_id)

    if not episode:
        raise HTTPException(
            status_code=404,
            detail="Episode not found or not public"
        )

    return episode

@router.get("/content-areas", response_model=ContentAreaListResponse)
async def list_content_areas(
    active_only: bool = Query(True, description="Only return active content areas"),
    db: AsyncSession = Depends(get_db)
):
    """
    List all content areas for filtering purposes.

    This endpoint is public and does not require authentication.
    """
    service = PublicLibraryService(db)
    return await service.list_content_areas(active_only=active_only)
```

---

### 8.2 Frontend Implementation

**Not applicable for Part 1** - Frontend implementation is in Part 2 (F026-Part2).

---

### 8.3 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle:

**Step 1: RED (Write Failing Test)**
```python
@pytest.mark.asyncio
async def test_list_public_episodes_returns_only_public(client, test_db):
    """Test that only public episodes are returned"""
    # Arrange
    public_ep = await create_test_episode(test_db, is_public=True)
    private_ep = await create_test_episode(test_db, is_public=False)

    # Act
    response = await client.get("/api/v1/public/episodes")

    # Assert
    assert response.status_code == 200
    data = response.json()
    episode_ids = [ep["episode_id"] for ep in data["data"]]
    assert public_ep.id in episode_ids
    assert private_ep.id not in episode_ids
```

**Step 2: GREEN (Minimal Code to Pass)**
```python
@router.get("/episodes")
async def list_public_episodes(db: AsyncSession = Depends(get_db)):
    query = select(Episode).where(Episode.is_public == True)
    result = await db.execute(query)
    episodes = result.scalars().all()
    return {"data": [{"episode_id": ep.episode_id} for ep in episodes]}
```

**Step 3: REFACTOR (Improve Code)**
```python
# Extract to service layer
# Add full response schema
# Add pagination
# Add filters and sorting
# Final implementation as shown in section 8.1
```

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [x] Deployment causes production errors (500 errors spike)
- [ ] Database migration fails - N/A (no migration)
- [x] Performance degrades significantly (response time > 2s)
- [x] Security vulnerability discovered (data leak)

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
# Identify the commit to revert
git log --oneline -10

# Revert the feature commit
git revert <commit-sha>

# Push revert
git push origin main
```

**Step 2: Rollback Database Migration**
```bash
# NOT APPLICABLE - No database migration in this feature
# Feature uses existing schema from F025
```

**Step 3: Clear Cache (if implemented)**
```bash
# Clear Redis cache for public library
redis-cli KEYS "public:*" | xargs redis-cli DEL

# Or flush specific database
redis-cli -n 0 FLUSHDB
```

**Step 4: Verify Application**
```bash
# Check application health
curl https://api.podforger.com/health

# Test public library endpoint
curl https://api.podforger.com/api/v1/public/episodes

# Run smoke tests
pytest tests/smoke/test_public_library.py
```

---

### 9.2 Rollback Testing

- [x] Rollback procedure documented above
- [x] Rollback tested in staging environment (recommended before production)
- [x] Team notified of rollback procedure
- [x] Monitoring alerts configured to detect issues

---

## 10. Acceptance Criteria

All criteria must be met for feature to be considered complete:

### Functional Criteria
- [ ] Users can browse public episodes without authentication
- [ ] Filtering by topic returns only episodes with selected topics
- [ ] Filtering by content area returns correct episodes
- [ ] Filtering by duration range works correctly
- [ ] Sorting by recent shows newest episodes first
- [ ] Sorting by popular shows most-played episodes first
- [ ] Sorting by top-rated shows highest-rated episodes first
- [ ] Pagination works correctly (no duplicates, correct counts)
- [ ] Episode details page returns full information
- [ ] Private episodes are not accessible via public endpoints
- [ ] Non-existent episodes return 404
- [ ] Invalid query parameters return 422 with helpful error messages

### Technical Criteria
- [ ] All API endpoints return correct status codes
- [ ] Response schemas match API documentation
- [ ] Database queries use indexes (verified with EXPLAIN)
- [ ] No N+1 queries (verified with query logging)
- [ ] Response times meet performance targets (< 500ms p95)
- [ ] No console errors or warnings in logs
- [ ] No security vulnerabilities (bandit scan clean)
- [ ] API documentation auto-generated (Swagger UI)

### Testing Criteria
- [ ] All unit tests pass (100% pass rate)
- [ ] All integration tests pass
- [ ] Test coverage ≥ 85% for new code
- [ ] Manual API testing completed (Postman/curl)
- [ ] Edge cases tested (empty results, max pagination, etc.)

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
- [ ] No DB changes - `docs/db_datamodel.md` unchanged
- [ ] `CLAUDE.md` updated if new patterns introduced
- [ ] Code comments added for complex logic
- [ ] Docstrings added for all public functions

### Database (if applicable) ✅
- [ ] N/A - No Alembic migration needed
- [ ] N/A - No migration rollback needed
- [ ] N/A - `docs/db_datamodel.md` unchanged
- [ ] Test database schema compatible (uses existing schema)
- [ ] N/A - No seed data needed

### API Alignment (if applicable) ✅
- [ ] Backend endpoints implemented as documented
- [ ] `docs/api-design.md` documents all endpoints
- [ ] Request/response schemas validated
- [ ] OpenAPI schema auto-generated and correct
- [ ] Part 2 (Frontend) can proceed with these APIs

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Feature works in test environment
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met
- [ ] Security requirements met
- [ ] Rate limiting configured (100 req/min recommended)

---

## Cross-References

### Related Documents
- **Part 2**: `docs/design/F026-Part2-Frontend-UI.md` (Frontend implementation)
- **Implementation Prompt**: `docs/prompts/F026-Part1-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F026-Part1-review-prompt.md`
- **Agent Launch**: `docs/prompts/F026-Part1-agent-launch.md`
- **Implementation Report**: `docs/reports/F026-Part1-implementation-report.md` (generated by developer agent)
- **Code Review Report**: `docs/reports/F026-Part1-code-review-report.md` (generated by reviewer agent)

### Related Features
- **Depends On**:
  - F025: Public/Private Episode Publishing Control
  - Phase 1: Backend Core Implementation (complete)
- **Blocks**:
  - F026-Part2: Frontend Library Page
  - F027: Podcast Subscription System
  - F034: Search Functionality
- **Related**:
  - F028: User Feed of Subscribed Podcasts
  - F036: RSS Feed Generation per Podcast

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F026-part1-public-library-api`
- **Git Commits**: TBD

---

**Document End**
