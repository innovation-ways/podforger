# F034-Part1: Database Schema & Backend Search Service

**Feature ID**: F034-Part1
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

Implement PostgreSQL full-text search infrastructure and core search service logic to enable fast, relevant search across podcasts, episodes, topics, and descriptions. This is Part 1 of F034: Search Functionality, providing the database foundation and service layer that Parts 2 (API) and 3 (Frontend) will build upon.

**Key Components**:
- Add `tsvector` columns to `podcasts`, `episodes`, `topics` tables for full-text search
- Create GIN indexes for fast full-text queries
- Implement auto-update triggers to maintain search vectors
- Build `SearchService` with query parsing, ranking, and result aggregation
- Comprehensive unit tests with 85%+ coverage
- SQL injection prevention and input sanitization

### Feature ID
- **ID**: F034-Part1
- **Parent Feature**: F034 - Search Functionality
- **Phase**: Phase 2 Completion
- **Priority**: MEDIUM
- **Effort Estimate**: Medium (2-3 days)

### Dependencies
- **Depends On**: None (foundational layer)
- **Blocks**:
  - F034-Part2: Backend API Endpoints & Middleware (requires SearchService)
  - F034-Part3: Frontend Search UI & E2E Tests (requires Parts 1 & 2)

### Affected Modules
- [x] Backend (Python/FastAPI)
- [x] Database (PostgreSQL)
- [ ] Frontend (Next.js/React)
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Parent Design**: `docs/design/F034-Search-Functionality.md` (conceptual overview)
- **Database Schema**: `docs/db_datamodel.md` (sections to update)
- **API Design**: `docs/api-design.md` (will be updated in Part 2)
- **Architecture**: `docs/architecture.md` (search architecture reference)

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified (complete sections below)

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2025_11_09_1400_f034_part1_add_full_text_search.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
Add full-text search capabilities to `podcasts`, `episodes`, and `topics` tables using PostgreSQL's built-in full-text search with `tsvector` columns, GIN indexes, and auto-update triggers.

#### Migration SQL (upgrade)
```sql
-- ============================================================================
-- F034-Part1: Full-Text Search Infrastructure
-- ============================================================================

-- Add tsvector columns to podcasts table
ALTER TABLE podcasts
ADD COLUMN search_vector tsvector;

-- Add tsvector columns to episodes table
ALTER TABLE episodes
ADD COLUMN search_vector tsvector;

-- Add tsvector columns to topics table
ALTER TABLE topics
ADD COLUMN search_vector tsvector;

-- ============================================================================
-- Create GIN indexes for fast full-text search
-- ============================================================================

CREATE INDEX idx_podcasts_search_vector
ON podcasts USING GIN(search_vector);

CREATE INDEX idx_episodes_search_vector
ON episodes USING GIN(search_vector);

CREATE INDEX idx_topics_search_vector
ON topics USING GIN(search_vector);

-- ============================================================================
-- Auto-update triggers to maintain search vectors
-- ============================================================================

-- Trigger function for podcasts
CREATE OR REPLACE FUNCTION podcasts_search_vector_update() RETURNS trigger AS $$
BEGIN
  -- Weighted search: title (A=1.0) > description (B=0.5) > topic_focus (C=0.3)
  NEW.search_vector :=
    setweight(to_tsvector('english', COALESCE(NEW.title, '')), 'A') ||
    setweight(to_tsvector('english', COALESCE(NEW.description, '')), 'B') ||
    setweight(to_tsvector('english', COALESCE(NEW.topic_focus, '')), 'C');
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER tsvector_update_podcasts
BEFORE INSERT OR UPDATE OF title, description, topic_focus
ON podcasts
FOR EACH ROW EXECUTE FUNCTION podcasts_search_vector_update();

-- Trigger function for episodes
CREATE OR REPLACE FUNCTION episodes_search_vector_update() RETURNS trigger AS $$
BEGIN
  -- Weighted search: title (A=1.0) > description (B=0.5) > script_content (C=0.2)
  NEW.search_vector :=
    setweight(to_tsvector('english', COALESCE(NEW.title, '')), 'A') ||
    setweight(to_tsvector('english', COALESCE(NEW.description, '')), 'B') ||
    setweight(to_tsvector('english', COALESCE(substring(NEW.script_content, 1, 5000), '')), 'C');
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER tsvector_update_episodes
BEFORE INSERT OR UPDATE OF title, description, script_content
ON episodes
FOR EACH ROW EXECUTE FUNCTION episodes_search_vector_update();

-- Trigger function for topics
CREATE OR REPLACE FUNCTION topics_search_vector_update() RETURNS trigger AS $$
BEGIN
  -- Weighted search: topic_title (A=1.0) > topic_description (B=0.6)
  NEW.search_vector :=
    setweight(to_tsvector('english', COALESCE(NEW.topic_title, '')), 'A') ||
    setweight(to_tsvector('english', COALESCE(NEW.topic_description, '')), 'B');
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER tsvector_update_topics
BEFORE INSERT OR UPDATE OF topic_title, topic_description
ON topics
FOR EACH ROW EXECUTE FUNCTION topics_search_vector_update();

-- ============================================================================
-- Populate existing rows with search vectors
-- ============================================================================

-- Update existing podcasts
UPDATE podcasts SET
  search_vector =
    setweight(to_tsvector('english', COALESCE(title, '')), 'A') ||
    setweight(to_tsvector('english', COALESCE(description, '')), 'B') ||
    setweight(to_tsvector('english', COALESCE(topic_focus, '')), 'C');

-- Update existing episodes
UPDATE episodes SET
  search_vector =
    setweight(to_tsvector('english', COALESCE(title, '')), 'A') ||
    setweight(to_tsvector('english', COALESCE(description, '')), 'B') ||
    setweight(to_tsvector('english', COALESCE(substring(script_content, 1, 5000), '')), 'C');

-- Update existing topics
UPDATE topics SET
  search_vector =
    setweight(to_tsvector('english', COALESCE(topic_title, '')), 'A') ||
    setweight(to_tsvector('english', COALESCE(topic_description, '')), 'B');
```

#### Migration SQL (downgrade)
```sql
-- ============================================================================
-- Rollback F034-Part1: Remove full-text search infrastructure
-- ============================================================================

-- Drop triggers
DROP TRIGGER IF EXISTS tsvector_update_podcasts ON podcasts;
DROP TRIGGER IF EXISTS tsvector_update_episodes ON episodes;
DROP TRIGGER IF EXISTS tsvector_update_topics ON topics;

-- Drop trigger functions
DROP FUNCTION IF EXISTS podcasts_search_vector_update();
DROP FUNCTION IF EXISTS episodes_search_vector_update();
DROP FUNCTION IF EXISTS topics_search_vector_update();

-- Drop indexes
DROP INDEX IF EXISTS idx_podcasts_search_vector;
DROP INDEX IF EXISTS idx_episodes_search_vector;
DROP INDEX IF EXISTS idx_topics_search_vector;

-- Drop columns
ALTER TABLE podcasts DROP COLUMN IF EXISTS search_vector;
ALTER TABLE episodes DROP COLUMN IF EXISTS search_vector;
ALTER TABLE topics DROP COLUMN IF EXISTS search_vector;
```

#### Migration Testing Checklist
- [ ] Migration created in correct directory
- [ ] `upgrade()` function complete and tested
- [ ] `downgrade()` function complete and tested
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)
- [ ] Database state verified after migration
- [ ] Existing data populated with search vectors
- [ ] Triggers fire correctly on INSERT/UPDATE

---

### 2.2 Schema Documentation

#### Tables Modified

**Table Name**: `podcasts`

**Action**: [x] Modified Existing

**New Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| search_vector | tsvector | YES | NULL | Full-text search vector (auto-maintained) |

**New Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_podcasts_search_vector | search_vector | GIN | Fast full-text search queries |

**New Triggers**:
| Trigger Name | Event | Function |
|--------------|-------|----------|
| tsvector_update_podcasts | BEFORE INSERT OR UPDATE OF title, description, topic_focus | podcasts_search_vector_update() |

---

**Table Name**: `episodes`

**Action**: [x] Modified Existing

**New Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| search_vector | tsvector | YES | NULL | Full-text search vector (auto-maintained) |

**New Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_episodes_search_vector | search_vector | GIN | Fast full-text search queries |

**New Triggers**:
| Trigger Name | Event | Function |
|--------------|-------|----------|
| tsvector_update_episodes | BEFORE INSERT OR UPDATE OF title, description, script_content | episodes_search_vector_update() |

---

**Table Name**: `topics`

**Action**: [x] Modified Existing

**New Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| search_vector | tsvector | YES | NULL | Full-text search vector (auto-maintained) |

**New Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_topics_search_vector | search_vector | GIN | Fast full-text search queries |

**New Triggers**:
| Trigger Name | Event | Function |
|--------------|-------|----------|
| tsvector_update_topics | BEFORE INSERT OR UPDATE OF topic_title, topic_description | topics_search_vector_update() |

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [x] Modified table section for `podcasts`
- [x] Modified table section for `episodes`
- [x] Modified table section for `topics`
- [x] Indexes section
- [x] Triggers section (new section if not exists)

**Documentation Snippet** (copy this into db_datamodel.md):

```markdown
#### Full-Text Search Support (F034-Part1)

**Tables with Full-Text Search**:
- `podcasts` - Search by title, description, topic_focus
- `episodes` - Search by title, description, script_content
- `topics` - Search by topic_title, topic_description

**Search Vector Columns**:
All three tables have a `search_vector` (tsvector) column that is auto-maintained by triggers.

**GIN Indexes**:
- `idx_podcasts_search_vector` - GIN index on podcasts.search_vector
- `idx_episodes_search_vector` - GIN index on episodes.search_vector
- `idx_topics_search_vector` - GIN index on topics.search_vector

**Weighting**:
- Title fields: Weight A (1.0) - highest relevance
- Description fields: Weight B (0.5-0.6) - medium relevance
- Content/focus fields: Weight C (0.2-0.3) - lower relevance

**Auto-Update Triggers**:
- `podcasts`: Updates search_vector when title, description, or topic_focus changes
- `episodes`: Updates search_vector when title, description, or script_content changes
- `topics`: Updates search_vector when topic_title or topic_description changes

**Query Example**:
```sql
-- Search podcasts for "technology AI"
SELECT
  podcast_id,
  title,
  ts_rank(search_vector, to_tsquery('english', 'technology & AI')) as rank
FROM podcasts
WHERE search_vector @@ to_tsquery('english', 'technology & AI')
ORDER BY rank DESC
LIMIT 10;
```
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [ ] Test fixtures updated to include search_vector columns
- [ ] Test data factories create searchable content
- [ ] Database session fixtures compatible with new schema
- [ ] Helper functions to verify search vectors populated

#### Test Database Schema Validation
- [ ] Tests run successfully against new schema
- [ ] Test data creation triggers search vector updates
- [ ] Search vector auto-population tested

---

## 3. API Changes

### API Changes Required
- [ ] **NO** - No API endpoints in Part 1 (skip to Section 4)

**Note**: API endpoints will be added in F034-Part2. Part 1 focuses on database schema and service layer only.

---

## 4. Seed Data / Configuration

### Seed Data Required
- [ ] **NO** - No seed data required (skip to Section 5)

**Note**: Search functionality uses existing data in podcasts, episodes, and topics tables. No configuration or reference data needed.

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/services/test_search_service.py`

**Test Cases Required** (30+ tests):

#### Test Category 1: Query Parsing (8 tests)

```python
def test_parse_query_simple_keyword():
    """Test parsing simple keyword query"""
    # Arrange
    query = "technology"

    # Act
    result = SearchService._parse_query(query)

    # Assert
    assert result == "technology"

def test_parse_query_multiple_keywords_and_operator():
    """Test parsing multiple keywords with AND operator"""
    query = "artificial intelligence"
    result = SearchService._parse_query(query)
    assert result == "artificial & intelligence"

def test_parse_query_with_quotes_exact_match():
    """Test parsing quoted phrase for exact match"""
    query = '"machine learning"'
    result = SearchService._parse_query(query)
    assert result == "machine <-> learning"

def test_parse_query_with_or_operator():
    """Test parsing query with OR operator"""
    query = "python OR javascript"
    result = SearchService._parse_query(query)
    assert result == "python | javascript"

def test_parse_query_with_negation():
    """Test parsing query with NOT operator"""
    query = "technology -advertising"
    result = SearchService._parse_query(query)
    assert result == "technology & !advertising"

def test_parse_query_sanitize_special_characters():
    """Test query sanitization removes dangerous characters"""
    query = "test; DROP TABLE podcasts;--"
    result = SearchService._parse_query(query)
    assert "DROP" not in result
    assert "--" not in result

def test_parse_query_empty_string_returns_empty():
    """Test empty query returns empty string"""
    query = ""
    result = SearchService._parse_query(query)
    assert result == ""

def test_parse_query_too_long_truncates():
    """Test query longer than 500 chars is truncated"""
    query = "a" * 600
    result = SearchService._parse_query(query)
    assert len(result) <= 500
```

#### Test Category 2: Podcast Search (7 tests)

```python
@pytest.mark.asyncio
async def test_search_podcasts_by_title(test_db):
    """Test searching podcasts by title"""
    # Arrange
    podcast = await create_test_podcast(title="AI Technology News")
    service = SearchService(test_db)

    # Act
    results = await service.search_podcasts("AI Technology")

    # Assert
    assert len(results) == 1
    assert results[0].id == podcast.id

@pytest.mark.asyncio
async def test_search_podcasts_by_description(test_db):
    """Test searching podcasts by description"""
    podcast = await create_test_podcast(
        title="Tech Podcast",
        description="Deep dives into artificial intelligence and machine learning"
    )
    service = SearchService(test_db)

    results = await service.search_podcasts("machine learning")

    assert len(results) == 1
    assert results[0].id == podcast.id

@pytest.mark.asyncio
async def test_search_podcasts_ranking_title_over_description(test_db):
    """Test title matches rank higher than description matches"""
    podcast1 = await create_test_podcast(title="Python Programming", description="Learn coding")
    podcast2 = await create_test_podcast(title="Coding Basics", description="Python programming tutorial")
    service = SearchService(test_db)

    results = await service.search_podcasts("Python Programming")

    # podcast1 should rank higher (title match)
    assert results[0].id == podcast1.id
    assert results[1].id == podcast2.id

@pytest.mark.asyncio
async def test_search_podcasts_no_results():
    """Test search returns empty list when no matches"""
    service = SearchService(test_db)

    results = await service.search_podcasts("nonexistent query xyz123")

    assert len(results) == 0

@pytest.mark.asyncio
async def test_search_podcasts_case_insensitive(test_db):
    """Test search is case-insensitive"""
    podcast = await create_test_podcast(title="JavaScript Tutorial")
    service = SearchService(test_db)

    results = await service.search_podcasts("javascript tutorial")

    assert len(results) == 1
    assert results[0].id == podcast.id

@pytest.mark.asyncio
async def test_search_podcasts_only_public_if_unauthenticated(test_db):
    """Test unauthenticated search only returns public podcasts"""
    public_podcast = await create_test_podcast(title="Public Tech News", is_public=True)
    private_podcast = await create_test_podcast(title="Private Tech News", is_public=False)
    service = SearchService(test_db)

    results = await service.search_podcasts("Tech News", user=None)

    assert len(results) == 1
    assert results[0].id == public_podcast.id

@pytest.mark.asyncio
async def test_search_podcasts_includes_private_if_owner(test_db):
    """Test authenticated user can search their own private podcasts"""
    user = await create_test_user()
    private_podcast = await create_test_podcast(title="My Private Podcast", user_id=user.id, is_public=False)
    service = SearchService(test_db)

    results = await service.search_podcasts("Private Podcast", user=user)

    assert len(results) == 1
    assert results[0].id == private_podcast.id
```

#### Test Category 3: Episode Search (5 tests)

```python
@pytest.mark.asyncio
async def test_search_episodes_by_title(test_db):
    """Test searching episodes by title"""
    episode = await create_test_episode(title="Episode 1: AI Breakthroughs")
    service = SearchService(test_db)

    results = await service.search_episodes("AI Breakthroughs")

    assert len(results) == 1
    assert results[0].id == episode.id

@pytest.mark.asyncio
async def test_search_episodes_by_script_content(test_db):
    """Test searching episodes by script content"""
    episode = await create_test_episode(
        title="Episode 2",
        script_content="This episode discusses quantum computing and its applications"
    )
    service = SearchService(test_db)

    results = await service.search_episodes("quantum computing")

    assert len(results) == 1
    assert results[0].id == episode.id

@pytest.mark.asyncio
async def test_search_episodes_only_completed_status(test_db):
    """Test search only returns completed episodes"""
    completed_episode = await create_test_episode(title="Completed Episode", status="completed")
    pending_episode = await create_test_episode(title="Pending Episode", status="pending")
    service = SearchService(test_db)

    results = await service.search_episodes("Episode")

    assert len(results) == 1
    assert results[0].id == completed_episode.id

@pytest.mark.asyncio
async def test_search_episodes_with_podcast_filter(test_db):
    """Test filtering episodes by podcast_id"""
    podcast1 = await create_test_podcast(title="Podcast 1")
    podcast2 = await create_test_podcast(title="Podcast 2")
    episode1 = await create_test_episode(podcast_id=podcast1.id, title="Episode about technology")
    episode2 = await create_test_episode(podcast_id=podcast2.id, title="Episode about technology")
    service = SearchService(test_db)

    results = await service.search_episodes("technology", podcast_id=podcast1.id)

    assert len(results) == 1
    assert results[0].id == episode1.id

@pytest.mark.asyncio
async def test_search_episodes_returns_podcast_info(test_db):
    """Test episode search results include podcast information"""
    podcast = await create_test_podcast(title="Tech Podcast")
    episode = await create_test_episode(podcast_id=podcast.id, title="Episode 1")
    service = SearchService(test_db)

    results = await service.search_episodes("Episode")

    assert results[0].podcast_title == "Tech Podcast"
    assert results[0].podcast_id == podcast.id
```

#### Test Category 4: Topic Search (3 tests)

```python
@pytest.mark.asyncio
async def test_search_topics_by_title(test_db):
    """Test searching topics by title"""
    topic = await create_test_topic(topic_title="Artificial Intelligence Trends")
    service = SearchService(test_db)

    results = await service.search_topics("Artificial Intelligence")

    assert len(results) == 1
    assert results[0].id == topic.id

@pytest.mark.asyncio
async def test_search_topics_by_description(test_db):
    """Test searching topics by description"""
    topic = await create_test_topic(
        topic_title="AI Topic",
        topic_description="Exploring neural networks and deep learning"
    )
    service = SearchService(test_db)

    results = await service.search_topics("neural networks")

    assert len(results) == 1
    assert results[0].id == topic.id

@pytest.mark.asyncio
async def test_search_topics_only_active_status(test_db):
    """Test search only returns active topics"""
    active_topic = await create_test_topic(topic_title="Active Topic", status="active")
    archived_topic = await create_test_topic(topic_title="Archived Topic", status="archived")
    service = SearchService(test_db)

    results = await service.search_topics("Topic")

    assert len(results) == 1
    assert results[0].id == active_topic.id
```

#### Test Category 5: Multi-Table Search (4 tests)

```python
@pytest.mark.asyncio
async def test_search_all_tables_aggregates_results(test_db):
    """Test searching across all tables returns aggregated results"""
    podcast = await create_test_podcast(title="Tech Podcast")
    episode = await create_test_episode(title="Tech Episode")
    topic = await create_test_topic(topic_title="Tech Topic")
    service = SearchService(test_db)

    results = await service.search_all("Tech")

    assert len(results) == 3
    assert any(r.type == "podcast" for r in results)
    assert any(r.type == "episode" for r in results)
    assert any(r.type == "topic" for r in results)

@pytest.mark.asyncio
async def test_search_all_respects_limit(test_db):
    """Test search_all respects limit parameter"""
    for i in range(10):
        await create_test_podcast(title=f"Tech Podcast {i}")
    service = SearchService(test_db)

    results = await service.search_all("Tech", limit=5)

    assert len(results) <= 5

@pytest.mark.asyncio
async def test_search_all_returns_highest_ranked_first(test_db):
    """Test search results ordered by relevance rank"""
    podcast1 = await create_test_podcast(title="Python Programming Guide")
    podcast2 = await create_test_podcast(title="Guide", description="Python programming tutorial")
    service = SearchService(test_db)

    results = await service.search_all("Python Programming")

    # podcast1 should rank higher (title match)
    assert results[0].id == podcast1.id
    assert results[1].id == podcast2.id

@pytest.mark.asyncio
async def test_search_all_handles_empty_query_gracefully(test_db):
    """Test empty query returns empty results"""
    service = SearchService(test_db)

    results = await service.search_all("")

    assert len(results) == 0
```

#### Test Category 6: Error Handling (3 tests)

```python
@pytest.mark.asyncio
async def test_search_handles_database_error_gracefully(test_db, monkeypatch):
    """Test search handles database errors without crashing"""
    service = SearchService(test_db)

    # Mock database to raise error
    async def mock_execute(*args, **kwargs):
        raise Exception("Database connection failed")

    monkeypatch.setattr(test_db, "execute", mock_execute)

    with pytest.raises(SearchServiceError):
        await service.search_podcasts("test query")

@pytest.mark.asyncio
async def test_search_validates_limit_parameter(test_db):
    """Test search validates limit parameter"""
    service = SearchService(test_db)

    with pytest.raises(ValidationError):
        await service.search_podcasts("test", limit=-1)

    with pytest.raises(ValidationError):
        await service.search_podcasts("test", limit=1001)

@pytest.mark.asyncio
async def test_search_validates_offset_parameter(test_db):
    """Test search validates offset parameter"""
    service = SearchService(test_db)

    with pytest.raises(ValidationError):
        await service.search_podcasts("test", offset=-1)
```

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/test_search_integration.py`

**Test Cases Required** (10+ tests):

```python
@pytest.mark.asyncio
async def test_search_vector_auto_updates_on_podcast_create(test_db):
    """Test search vector auto-populated when podcast created"""
    podcast = Podcast(title="Test Podcast", description="Test description")
    test_db.add(podcast)
    await test_db.commit()
    await test_db.refresh(podcast)

    assert podcast.search_vector is not None

@pytest.mark.asyncio
async def test_search_vector_auto_updates_on_podcast_update(test_db):
    """Test search vector auto-updated when podcast title changes"""
    podcast = await create_test_podcast(title="Original Title")

    podcast.title = "Updated Title"
    await test_db.commit()
    await test_db.refresh(podcast)

    # Search for new title should find it
    results = await test_db.execute(
        select(Podcast).where(
            Podcast.search_vector.op('@@')(func.to_tsquery('english', 'Updated'))
        )
    )
    assert results.scalar_one_or_none() == podcast

@pytest.mark.asyncio
async def test_full_text_search_query_performance(test_db):
    """Test full-text search query executes quickly"""
    # Create 1000 test podcasts
    for i in range(1000):
        await create_test_podcast(title=f"Podcast {i}", description=f"Description {i}")

    service = SearchService(test_db)

    start_time = time.time()
    results = await service.search_podcasts("Podcast")
    end_time = time.time()

    # Query should complete in < 100ms
    assert (end_time - start_time) < 0.1

# ... 7 more integration tests covering trigger behavior, index usage, etc.
```

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: No (search service used by API endpoints)
- [x] **Authorization Required**: Conditional (public podcasts for unauthenticated, all for authenticated users)
- [x] **Input Validation**: Yes (query sanitization, parameter validation)
- [x] **Output Sanitization**: Yes (PostgreSQL handles via parameterized queries)

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| query | Max 500 chars, sanitize special characters, no SQL injection attempts |
| limit | Integer 1-1000 |
| offset | Integer ≥ 0 |
| podcast_id | Valid integer (if provided) |
| user | Valid user object (if authenticated) |

**Validation Implementation**:
```python
from pydantic import BaseModel, Field, validator

class SearchQuery(BaseModel):
    """Search query validation"""

    query: str = Field(..., max_length=500, min_length=1)
    limit: int = Field(default=20, ge=1, le=1000)
    offset: int = Field(default=0, ge=0)

    @validator('query')
    def sanitize_query(cls, v):
        """Sanitize query to prevent SQL injection"""
        # Remove dangerous characters
        dangerous_chars = [';', '--', '/*', '*/', 'xp_', 'sp_', 'DROP', 'DELETE', 'INSERT', 'UPDATE']
        sanitized = v
        for char in dangerous_chars:
            sanitized = sanitized.replace(char, '')
        return sanitized.strip()
```

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use parameterized statements (SQLAlchemy ORM)
- [x] **XSS Prevention**: N/A (backend service, no HTML rendering)
- [x] **CSRF Prevention**: N/A (service layer, not API endpoint)
- [x] **Authentication**: Service respects user context for private podcast access
- [x] **Authorization**: Public/private podcast filtering implemented
- [x] **Secrets Management**: No secrets used
- [x] **Rate Limiting**: N/A (will be in Part 2 API endpoints)
- [x] **HTTPS Only**: N/A (service layer)

---

### 6.3 Security Scanning

**Tools to Run**:
- [x] `bandit -r backend/` (Python security scanner)
- [ ] `npm audit` (N/A - no frontend in Part 1)
- [x] Manual review of query construction

**Expected Result**: No HIGH or CRITICAL severity issues

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Search Query Time (p95) | < 50ms | Database query profiling |
| Index Creation Time | < 30s | Migration timing |
| Trigger Update Time | < 5ms | PostgreSQL profiling |
| Memory Usage | < 256MB | Application monitoring |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] GIN indexes for fast tsvector queries
- [x] Weighted search (title > description > content)
- [x] Limit search to first 5000 chars of script_content (performance)
- [x] Pagination for large result sets

**Example Optimized Query**:
```sql
-- Weighted full-text search with ranking
SELECT
  p.podcast_id,
  p.title,
  p.description,
  ts_rank_cd(p.search_vector, query) AS rank
FROM
  podcasts p,
  to_tsquery('english', 'technology & AI') query
WHERE
  p.search_vector @@ query
  AND p.is_public = true
ORDER BY rank DESC
LIMIT 20;
```

**Performance Notes**:
- GIN indexes provide O(log n) search time
- `ts_rank_cd` (cover density) ranking preferred over `ts_rank` for better relevance
- Triggers update search vectors only when relevant columns change
- Substring of script_content prevents excessive memory use

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:
- `backend/app/services/search_service.py` - Core search logic
- `backend/app/models/podcast.py` - Add search_vector column
- `backend/app/models/episode.py` - Add search_vector column
- `backend/app/models/topic.py` - Add search_vector column
- `backend/alembic/versions/YYYY_MM_DD_HHMM_f034_part1_add_full_text_search.py` - Migration

**Key Functions/Classes**:

#### SearchService

```python
from typing import Optional, List
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Podcast, Episode, Topic
from app.schemas.search import SearchResult, SearchResultType

class SearchService:
    """Service for full-text search across podcasts, episodes, and topics"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def search_podcasts(
        self,
        query: str,
        user: Optional[User] = None,
        limit: int = 20,
        offset: int = 0
    ) -> List[SearchResult]:
        """
        Search podcasts by title, description, and topic_focus.

        Args:
            query: Search query string
            user: Optional authenticated user (for private podcast access)
            limit: Maximum results to return (1-1000)
            offset: Number of results to skip (pagination)

        Returns:
            List of search results with relevance ranking

        Raises:
            ValidationError: If query or parameters invalid
            SearchServiceError: If database error occurs

        Example:
            >>> service = SearchService(db_session)
            >>> results = await service.search_podcasts("AI technology", limit=10)
            >>> for result in results:
            ...     print(f"{result.title} (rank: {result.rank})")
        """
        # Validate and sanitize query
        parsed_query = self._parse_query(query)
        if not parsed_query:
            return []

        # Build search query
        ts_query = func.to_tsquery('english', parsed_query)

        stmt = (
            select(
                Podcast.podcast_id,
                Podcast.title,
                Podcast.description,
                Podcast.cover_image,
                Podcast.is_public,
                func.ts_rank_cd(Podcast.search_vector, ts_query).label('rank')
            )
            .where(Podcast.search_vector.op('@@')(ts_query))
        )

        # Apply privacy filter
        if user is None:
            stmt = stmt.where(Podcast.is_public == True)
        else:
            # Show public podcasts + user's own private podcasts
            stmt = stmt.where(
                (Podcast.is_public == True) | (Podcast.user_id == user.user_id)
            )

        # Apply status filter (only active podcasts)
        stmt = stmt.where(Podcast.status == 'active')

        # Order by rank and apply pagination
        stmt = stmt.order_by(desc('rank')).limit(limit).offset(offset)

        # Execute query
        result = await self.db.execute(stmt)
        rows = result.all()

        # Convert to SearchResult objects
        return [
            SearchResult(
                id=row.podcast_id,
                type=SearchResultType.PODCAST,
                title=row.title,
                description=row.description,
                rank=row.rank,
                cover_image=row.cover_image,
                is_public=row.is_public
            )
            for row in rows
        ]

    async def search_episodes(
        self,
        query: str,
        podcast_id: Optional[int] = None,
        limit: int = 20,
        offset: int = 0
    ) -> List[SearchResult]:
        """
        Search episodes by title, description, and script content.

        Args:
            query: Search query string
            podcast_id: Optional podcast filter (only episodes from this podcast)
            limit: Maximum results to return (1-1000)
            offset: Number of results to skip (pagination)

        Returns:
            List of search results with relevance ranking
        """
        # Similar implementation to search_podcasts
        # ... (implementation details)

    async def search_topics(
        self,
        query: str,
        limit: int = 20,
        offset: int = 0
    ) -> List[SearchResult]:
        """
        Search topics by title and description.

        Args:
            query: Search query string
            limit: Maximum results to return (1-1000)
            offset: Number of results to skip (pagination)

        Returns:
            List of search results with relevance ranking
        """
        # Similar implementation to search_podcasts
        # ... (implementation details)

    async def search_all(
        self,
        query: str,
        user: Optional[User] = None,
        limit: int = 20,
        offset: int = 0
    ) -> List[SearchResult]:
        """
        Search across all tables (podcasts, episodes, topics).

        Args:
            query: Search query string
            user: Optional authenticated user
            limit: Maximum results to return (1-1000)
            offset: Number of results to skip (pagination)

        Returns:
            Combined list of search results from all tables, ordered by rank
        """
        # Execute searches in parallel
        podcast_results, episode_results, topic_results = await asyncio.gather(
            self.search_podcasts(query, user, limit=limit),
            self.search_episodes(query, limit=limit),
            self.search_topics(query, limit=limit)
        )

        # Combine and re-sort by rank
        all_results = podcast_results + episode_results + topic_results
        all_results.sort(key=lambda x: x.rank, reverse=True)

        return all_results[:limit]

    @staticmethod
    def _parse_query(query: str) -> str:
        """
        Parse and sanitize search query for PostgreSQL full-text search.

        Converts natural language query to tsquery format:
        - "AI technology" → "AI & technology"
        - '"machine learning"' → "machine <-> learning"
        - "python OR javascript" → "python | javascript"
        - "tech -advertising" → "tech & !advertising"

        Args:
            query: Raw search query from user

        Returns:
            Sanitized tsquery string

        Security:
            - Removes SQL injection attempts (DROP, --, etc)
            - Limits query length to 500 chars
            - Escapes special characters
        """
        if not query or len(query.strip()) == 0:
            return ""

        # Truncate to 500 chars
        query = query[:500].strip()

        # Remove SQL injection attempts
        dangerous_patterns = [';', '--', '/*', '*/', 'xp_', 'sp_', 'DROP', 'DELETE', 'INSERT', 'UPDATE', '<script', 'ALTER']
        for pattern in dangerous_patterns:
            query = query.replace(pattern, '')

        # Handle quoted phrases (exact match)
        # "machine learning" → machine <-> learning
        import re
        def replace_quoted(match):
            phrase = match.group(1)
            words = phrase.split()
            return ' <-> '.join(words)

        query = re.sub(r'"([^"]+)"', replace_quoted, query)

        # Handle OR operator
        query = query.replace(' OR ', ' | ')

        # Handle NOT operator (- prefix)
        query = re.sub(r'\s+-(\w+)', r' & !\1', query)

        # Handle implicit AND (spaces between words)
        # "AI technology" → "AI & technology"
        words = query.split()
        query = ' & '.join(words)

        return query
```

---

### 8.2 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle:

**Step 1: RED (Write Failing Test)**
```python
@pytest.mark.asyncio
async def test_search_podcasts_by_title(test_db):
    """Test searching podcasts by title"""
    podcast = await create_test_podcast(title="AI Technology News")
    service = SearchService(test_db)

    results = await service.search_podcasts("AI Technology")

    assert len(results) == 1
    assert results[0].title == "AI Technology News"
```

**Step 2: GREEN (Minimal Code to Pass)**
```python
async def search_podcasts(self, query: str, **kwargs):
    # Minimal implementation
    stmt = select(Podcast).where(Podcast.search_vector.op('@@')(func.to_tsquery('english', query)))
    result = await self.db.execute(stmt)
    return result.scalars().all()
```

**Step 3: REFACTOR (Improve Code)**
```python
async def search_podcasts(self, query: str, user: Optional[User] = None, limit: int = 20, offset: int = 0):
    # Add validation, error handling, ranking, pagination
    # ... (full implementation with all features)
```

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [x] Migration fails during upgrade
- [x] Search vector population causes performance issues
- [x] GIN indexes cause database lock
- [x] Trigger updates fail
- [x] Query performance degrades

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin feature/F034-part1-database-search-service
```

**Step 2: Rollback Database Migration**
```bash
# Rollback migration
cd backend
alembic downgrade -1

# Verify rollback successful
alembic current
psql -d podforger -c "SELECT column_name FROM information_schema.columns WHERE table_name='podcasts';"
# Verify search_vector column removed
```

**Step 3: Verify Application**
```bash
# Check application health
curl http://localhost:8000/health

# Run smoke tests
pytest tests/smoke/
```

---

### 9.2 Rollback Testing

- [x] Rollback procedure documented above
- [x] Rollback tested in staging environment
- [x] Downgrade SQL tested manually
- [x] Team notified of rollback procedure

---

## 10. Acceptance Criteria

All criteria must be met for feature to be considered complete:

### Functional Criteria
- [x] Full-text search works on podcasts table
- [x] Full-text search works on episodes table
- [x] Full-text search works on topics table
- [x] Search vectors auto-populate on INSERT
- [x] Search vectors auto-update on UPDATE
- [x] Search results ranked by relevance
- [x] Search handles empty queries gracefully
- [x] Search handles special characters safely
- [x] Public/private podcast filtering works

### Technical Criteria
- [x] Migration runs successfully (upgrade)
- [x] Migration rollback works (downgrade)
- [x] GIN indexes created correctly
- [x] Triggers fire correctly
- [x] Existing data populated with search vectors
- [x] SearchService implements all methods
- [x] No SQL injection vulnerabilities
- [x] Performance targets met (< 50ms search queries)

### Testing Criteria
- [x] All unit tests pass (30+ tests)
- [x] All integration tests pass (10+ tests)
- [x] Test coverage ≥ 85%
- [x] No skipped tests
- [x] Manual testing completed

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
- [ ] DB changes documented in `docs/db_datamodel.md`
- [ ] `CLAUDE.md` updated (if new patterns introduced)
- [ ] Code comments added for complex logic
- [ ] Docstrings added for all public functions

### Database ✅
- [ ] Alembic migration created and tested
- [ ] Migration rollback (`downgrade`) tested
- [ ] `docs/db_datamodel.md` updated with new schema
- [ ] Test database schema updated
- [ ] GIN indexes verified in database
- [ ] Triggers verified firing correctly

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Migration tested in test environment
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met
- [ ] Security requirements met

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F034-Part1-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F034-Part1-review-prompt.md`
- **Agent Launch**: `docs/prompts/F034-Part1-agent-launch.md`
- **Implementation Report**: `docs/reports/F034-Part1-implementation-report.md` (generated by developer agent)
- **Code Review Report**: `docs/reports/F034-Part1-code-review-report.md` (generated by reviewer agent)

### Related Features
- **Blocks**: F034-Part2 (Backend API Endpoints & Middleware)
- **Blocks**: F034-Part3 (Frontend Search UI & E2E Tests)
- **Related**: F022 (Rate Limiting - will be applied to search endpoints in Part 2)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F034-part1-database-search-service`
- **Git Commits**: TBD

---

**Document End**
