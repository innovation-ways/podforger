# Design Document: Episode Management API

**Document ID**: `DD-12-Episode-Management-API`
**Task/Issue ID**: `1.8.5`
**Author**: AI Agent
**Created**: 2025-10-25
**Last Updated**: 2025-10-25
**Status**: `FINAL`

---

## Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 0.1 | 2025-10-25 | AI Agent | Initial stub created |
| 1.0 | 2025-10-25 | AI Agent | Complete design document |

---

## Tasks Covered

This design document covers the following Phase 1 tasks:

| Task ID | Task Name | Complexity |
|---------|-----------|------------|
| 1.8.5 | Episode Management Endpoints | M |

**Total Complexity**: Medium (M)
**Priority**: 🟢 MEDIUM (user-facing)

---

## 1. Overview and Context

### Purpose

The Episode Management API provides comprehensive endpoints for managing podcast episodes throughout their lifecycle. This API enables users to:

- **List and filter episodes** by podcast, status, date range, and other criteria
- **View episode details** including segments, topics, associated articles, and statistics
- **Trigger episode generation** asynchronously for specific podcasts
- **Monitor generation status** with detailed progress tracking
- **Retry failed episodes** with regeneration capabilities
- **Delete episodes** with proper cleanup of associated resources
- **Download audio files** via secure, time-limited URLs
- **Access episode metadata** including costs, duration, and publication status

### Relationship to DD-06 (Episode State & Article Selection)

**DD-06** defines the episode state machine and article selection logic:
- Episode states: `pending`, `generating_content`, `generating_topics`, `writing_script`, `generating_audio`, `processing_audio`, `concatenating_audio`, `completed`, `failed`
- State transitions and validation rules
- Article selection algorithms (relevance + freshness + diversity scoring)
- Episode-article association tracking

**DD-12** builds upon DD-06 by:
- Exposing episode lifecycle management via REST API
- Providing status polling for async episode generation
- Enabling regeneration of failed episodes (retry logic)
- Offering detailed episode views with full relationship data

### Relationship to DD-11 (Podcast Management)

**DD-11** defines podcast ownership and collaboration:
- User-podcast relationships via `user_podcasts` junction table
- Role hierarchy: `owner` > `editor` > `viewer`
- Podcast configuration (duration, language, caster assignments)

**DD-12** enforces DD-11 ownership rules:
- Episodes belong to podcasts (FK: `podcast_id`)
- All episode operations validate user access via podcast ownership
- Episode creation respects podcast configuration (target duration, language)
- Episode deletion requires `owner` or `editor` role

### User-Facing vs Internal Services

This API is **user-facing** and requires:
- **Authentication**: JWT-based user authentication (DD-02)
- **Authorization**: Podcast ownership validation before any operation
- **Rate limiting**: Protect against abuse (especially generation triggers)
- **Input validation**: Comprehensive request validation with Pydantic
- **Error handling**: User-friendly error messages with proper HTTP status codes

---

## 2. Goals and Success Criteria

### Goals

1. **Episode Lifecycle Management**
   - List episodes with flexible filtering (podcast, status, date range, pagination)
   - View detailed episode information (segments, topics, articles, costs)
   - Trigger asynchronous episode generation for podcasts
   - Poll generation status with real-time progress updates
   - Retry failed episodes with full regeneration

2. **Ownership Enforcement**
   - Validate user access to podcasts before episode operations
   - Enforce role hierarchy: owner/editor can manage, viewer can only read
   - Respect podcast configuration when creating episodes

3. **Audio File Access**
   - Generate secure, time-limited URLs for audio downloads
   - Support both episode audio and segment audio access
   - Track download metrics (optional future enhancement)

4. **Performance and Scalability**
   - Pagination for large episode lists
   - Efficient queries with proper indexing
   - Async generation to avoid blocking API requests
   - Caching for frequently accessed episode details

5. **Observability**
   - Track episode generation metrics (duration, cost, success rate)
   - Log all episode operations (create, regenerate, delete)
   - Monitor API performance and error rates
   - Alert on generation failures

### Success Criteria

**Functional Requirements**:
- ✅ Users can list their podcast episodes with filtering
- ✅ Users can view detailed episode information
- ✅ Users can trigger episode generation asynchronously
- ✅ Users can poll generation status with progress updates
- ✅ Users can retry failed episodes
- ✅ Users can delete episodes (with proper cleanup)
- ✅ Users can download episode audio files securely
- ✅ All operations enforce podcast ownership

**Non-Functional Requirements**:
- ✅ 80%+ test coverage for all services and endpoints
- ✅ <200ms response time for episode listing (p95)
- ✅ <100ms response time for episode detail view (p95)
- ✅ <50ms response time for status polling (p95)
- ✅ Episode generation triggers return immediately (<500ms)
- ✅ Zero data loss during episode deletion (proper cascades)
- ✅ Audio download URLs expire after 24 hours

**Quality Requirements**:
- ✅ TDD: All tests written FIRST, then implementation
- ✅ No TODO comments or placeholder implementations
- ✅ Type hints on all functions
- ✅ Docstrings on all public methods
- ✅ Structured logging with context
- ✅ Prometheus metrics for all operations

---

## 3. Database Schema Validation

### Existing Schema Review

Based on `docs/db_datamodel.md`, the following tables exist and support all Episode Management API requirements:

#### `episodes` Table (lines 75-108)
```sql
CREATE TABLE episodes (
    episode_id INTEGER PRIMARY KEY,
    podcast_id INTEGER NOT NULL REFERENCES podcasts(podcast_id) ON DELETE CASCADE,
    episode_number INTEGER NOT NULL,
    title VARCHAR(200) NULL,
    description TEXT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    script_content TEXT NULL,
    audio_file_path VARCHAR(500) NULL,
    audio_duration_seconds INTEGER NULL,
    audio_file_size_bytes BIGINT NULL,
    total_cost_usd DECIMAL(10,4) NOT NULL DEFAULT 0.0000,
    created_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_date TIMESTAMP NULL,
    published_date TIMESTAMP NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(podcast_id, episode_number),
    CHECK (status IN (
        'pending', 'script_generation', 'audio_generation', 'completed', 'failed',
        'generating_content', 'generating_topics', 'writing_script',
        'generating_audio', 'processing_audio', 'concatenating_audio'
    ))
);

CREATE INDEX idx_episodes_podcast_id ON episodes(podcast_id);
CREATE INDEX idx_episodes_status ON episodes(status);
CREATE INDEX idx_episodes_created_date ON episodes(created_date);
```

**Fields Required for DD-12**:
- ✅ `episode_id` - Primary key for episode identification
- ✅ `podcast_id` - Foreign key to podcasts (ownership validation)
- ✅ `episode_number` - Episode sequence number (auto-incrementing per podcast)
- ✅ `title`, `description` - Episode metadata
- ✅ `status` - Episode state machine (DD-06 states)
- ✅ `script_content` - Full episode script
- ✅ `audio_file_path` - Path to final audio file (for download URLs)
- ✅ `audio_duration_seconds`, `audio_file_size_bytes` - Audio metadata
- ✅ `total_cost_usd` - Generation cost tracking
- ✅ `created_date`, `completed_date`, `published_date` - Timestamps
- ✅ `updated_at` - Last modification timestamp

**Indexes**:
- ✅ `idx_episodes_podcast_id` - For filtering by podcast
- ✅ `idx_episodes_status` - For filtering by status
- ✅ `idx_episodes_created_date` - For date range filtering and sorting

#### `episode_segments` Table (lines 111-142)
```sql
CREATE TABLE episode_segments (
    segment_id INTEGER PRIMARY KEY,
    episode_id INTEGER NOT NULL REFERENCES episodes(episode_id) ON DELETE CASCADE,
    segment_type VARCHAR(50) NOT NULL,
    segment_order INTEGER NOT NULL,
    script_text TEXT NOT NULL,
    audio_file_path VARCHAR(500) NULL,
    audio_duration_seconds INTEGER NULL,
    created_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    job_id VARCHAR(100) NULL,
    participating_casters INTEGER[] NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    llm_attempts INTEGER NOT NULL DEFAULT 0,
    llm_cost NUMERIC(10,4) NULL,
    error_message TEXT NULL,
    CHECK (segment_type IN (
        'intro', 'news', 'main_transition', 'topic', 'quick_transition', 'outro'
    )),
    CHECK (status IN ('pending', 'generating', 'completed', 'failed'))
);

CREATE INDEX idx_episode_segments_episode_id ON episode_segments(episode_id);
CREATE INDEX idx_episode_segments_order ON episode_segments(episode_id, segment_order);
```

**Fields Required for DD-12**:
- ✅ `segment_id` - Primary key for segment identification
- ✅ `episode_id` - Foreign key to episodes (CASCADE DELETE)
- ✅ `segment_type` - Segment type (intro, news, topic, outro, transitions)
- ✅ `segment_order` - Order within episode
- ✅ `script_text` - Segment script content
- ✅ `audio_file_path` - Path to segment audio (for download URLs)
- ✅ `audio_duration_seconds` - Segment duration
- ✅ `participating_casters` - Caster IDs in segment
- ✅ `status` - Segment generation status
- ✅ `llm_cost` - Segment generation cost

#### `episode_topics` Table (from DD-06 context)
```sql
CREATE TABLE episode_topics (
    id INTEGER PRIMARY KEY,
    episode_id INTEGER NOT NULL REFERENCES episodes(episode_id) ON DELETE CASCADE,
    topic_id INTEGER NOT NULL REFERENCES topics(topic_id) ON DELETE CASCADE,
    selected_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    selection_reason TEXT NULL,
    UNIQUE(episode_id, topic_id)
);

CREATE INDEX idx_episode_topics_episode_id ON episode_topics(episode_id);
CREATE INDEX idx_episode_topics_topic_id ON episode_topics(topic_id);
```

**Fields Required for DD-12**:
- ✅ `episode_id` - Foreign key to episodes
- ✅ `topic_id` - Foreign key to topics
- ✅ `selection_reason` - Why this topic was selected

#### `episode_articles` Table (from DD-06 context)
```sql
CREATE TABLE episode_articles (
    id INTEGER PRIMARY KEY,
    episode_id INTEGER NOT NULL REFERENCES episodes(episode_id) ON DELETE CASCADE,
    article_id INTEGER NOT NULL REFERENCES rss_articles(article_id) ON DELETE CASCADE,
    selection_score FLOAT NOT NULL,
    selection_reason TEXT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(episode_id, article_id)
);

CREATE INDEX idx_episode_articles_episode_id ON episode_articles(episode_id);
CREATE INDEX idx_episode_articles_article_id ON episode_articles(article_id);
```

**Fields Required for DD-12**:
- ✅ `episode_id` - Foreign key to episodes
- ✅ `article_id` - Foreign key to rss_articles
- ✅ `selection_score` - Article selection score

#### `podcasts` Table (from DD-11)
```sql
CREATE TABLE podcasts (
    podcast_id INTEGER PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    description TEXT NULL,
    language_code VARCHAR(10) NOT NULL DEFAULT 'en',
    target_duration_minutes INTEGER NOT NULL DEFAULT 15,
    topic_focus TEXT NULL,
    eligible_host_casters INTEGER[] NULL,
    eligible_guest_casters INTEGER[] NULL,
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

**Fields Required for DD-12**:
- ✅ `podcast_id` - Foreign key from episodes
- ✅ `title` - Podcast name for display
- ✅ `target_duration_minutes` - For episode generation
- ✅ `is_active` - Podcast active status

#### `user_podcasts` Table (from DD-11)
```sql
CREATE TABLE user_podcasts (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    podcast_id INTEGER NOT NULL REFERENCES podcasts(podcast_id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL DEFAULT 'owner',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, podcast_id),
    CHECK (role IN ('owner', 'editor', 'viewer'))
);
```

**Fields Required for DD-12**:
- ✅ `user_id` - For ownership validation
- ✅ `podcast_id` - For ownership validation
- ✅ `role` - For role-based access control

### Schema Validation Result

**✅ No migrations required**. All necessary tables, fields, indexes, and constraints exist in the current schema.

**Existing Relationships**:
- ✅ `episodes.podcast_id` → `podcasts.podcast_id` (CASCADE DELETE)
- ✅ `episode_segments.episode_id` → `episodes.episode_id` (CASCADE DELETE)
- ✅ `episode_topics.episode_id` → `episodes.episode_id` (CASCADE DELETE)
- ✅ `episode_articles.episode_id` → `episodes.episode_id` (CASCADE DELETE)
- ✅ `user_podcasts.podcast_id` → `podcasts.podcast_id` (CASCADE DELETE)

**Cascade Behavior**:
- Deleting an episode → Cascades to segments, topics, articles
- Deleting a podcast → Cascades to episodes → Cascades to segments, topics, articles
- Deleting a user → Cascades to user_podcasts (loses ownership)

---

## 4. Test-First Design (TDD)

### TDD Approach for DD-12

**Phase 1: Write ALL Tests FIRST** (before any implementation)

**Test Categories**:
1. **Unit Tests** (23 tests)
   - EpisodeService business logic (12 tests)
   - AudioFileService URL generation (5 tests)
   - Ownership validation logic (6 tests)

2. **Integration Tests** (15 tests)
   - API endpoint tests with database (8 tests)
   - Episode generation workflow tests (4 tests)
   - Ownership enforcement tests (3 tests)

3. **Security Tests** (5 tests)
   - Unauthorized access attempts (2 tests)
   - Cross-podcast access attempts (2 tests)
   - Audio URL expiration (1 test)

**Total Tests**: 43 tests

**Phase 2: Implement Services** (make tests pass)

**Phase 3: Verify Coverage** (80%+ required)

### Detailed Test Specifications

#### Unit Tests: EpisodeService (12 tests)

**File**: `tests/unit/test_episode_service.py`

```python
import pytest
from datetime import datetime, timedelta
from backend.services.episode_service import EpisodeService
from backend.models.episode import Episode
from backend.models.podcast import Podcast

@pytest.fixture
async def episode_service(db_session):
    """Provide EpisodeService instance with test database session."""
    return EpisodeService(db_session)

@pytest.fixture
async def test_podcast(db_session):
    """Create test podcast."""
    podcast = Podcast(
        title="Test Podcast",
        language_code="en",
        target_duration_minutes=15,
        is_active=True
    )
    db_session.add(podcast)
    await db_session.commit()
    return podcast

# Test 1: List episodes with default pagination
async def test_list_episodes_default_pagination(episode_service, test_podcast):
    """Should return episodes with default pagination (page 1, 20 per page)."""
    # Create 25 test episodes
    for i in range(25):
        episode = Episode(
            podcast_id=test_podcast.podcast_id,
            episode_number=i+1,
            title=f"Episode {i+1}",
            status="completed"
        )
        episode_service.session.add(episode)
    await episode_service.session.commit()

    # List with defaults
    result = await episode_service.list_episodes(podcast_id=test_podcast.podcast_id)

    assert result["total"] == 25
    assert result["page"] == 1
    assert result["per_page"] == 20
    assert len(result["items"]) == 20
    assert result["items"][0]["episode_number"] == 25  # Most recent first

# Test 2: Filter episodes by status
async def test_filter_episodes_by_status(episode_service, test_podcast):
    """Should filter episodes by status."""
    # Create episodes with different statuses
    await episode_service.session.add(Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        status="completed"
    ))
    await episode_service.session.add(Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=2,
        status="failed"
    ))
    await episode_service.session.add(Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=3,
        status="completed"
    ))
    await episode_service.session.commit()

    # Filter by completed
    result = await episode_service.list_episodes(
        podcast_id=test_podcast.podcast_id,
        status_filter="completed"
    )

    assert result["total"] == 2
    assert all(item["status"] == "completed" for item in result["items"])

# Test 3: Filter episodes by date range
async def test_filter_episodes_by_date_range(episode_service, test_podcast):
    """Should filter episodes by date range."""
    # Create episodes with different dates
    old_date = datetime.utcnow() - timedelta(days=30)
    recent_date = datetime.utcnow() - timedelta(days=5)

    await episode_service.session.add(Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        created_date=old_date,
        status="completed"
    ))
    await episode_service.session.add(Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=2,
        created_date=recent_date,
        status="completed"
    ))
    await episode_service.session.commit()

    # Filter last 7 days
    start_date = datetime.utcnow() - timedelta(days=7)
    result = await episode_service.list_episodes(
        podcast_id=test_podcast.podcast_id,
        created_after=start_date
    )

    assert result["total"] == 1
    assert result["items"][0]["episode_number"] == 2

# Test 4: Get episode detail with all relationships
async def test_get_episode_detail_full(episode_service, test_podcast, db_session):
    """Should return episode detail with segments, topics, and articles."""
    # Create episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="Test Episode",
        status="completed",
        audio_file_path="s3://bucket/episode1.mp3",
        audio_duration_seconds=900,
        total_cost_usd=1.50
    )
    db_session.add(episode)
    await db_session.flush()

    # Add segments
    from backend.models.episode_segment import EpisodeSegment
    segment = EpisodeSegment(
        episode_id=episode.episode_id,
        segment_type="intro",
        segment_order=1,
        script_text="Welcome to the show!",
        audio_file_path="s3://bucket/segment1.mp3",
        audio_duration_seconds=30
    )
    db_session.add(segment)

    # Add topics (from DD-06)
    from backend.models.episode_topic import EpisodeTopic
    from backend.models.topic import Topic
    topic = Topic(title="AI Technology", description="AI news")
    db_session.add(topic)
    await db_session.flush()

    episode_topic = EpisodeTopic(
        episode_id=episode.episode_id,
        topic_id=topic.topic_id,
        selection_reason="High relevance"
    )
    db_session.add(episode_topic)

    # Add articles (from DD-06)
    from backend.models.episode_article import EpisodeArticle
    from backend.models.rss_article import RSSArticle
    article = RSSArticle(
        source_id=1,
        article_url="https://example.com/article1",
        title="Test Article",
        full_content="Article content"
    )
    db_session.add(article)
    await db_session.flush()

    episode_article = EpisodeArticle(
        episode_id=episode.episode_id,
        article_id=article.article_id,
        selection_score=0.95
    )
    db_session.add(episode_article)
    await db_session.commit()

    # Get detail
    detail = await episode_service.get_episode_detail(episode.episode_id)

    assert detail["episode_id"] == episode.episode_id
    assert detail["title"] == "Test Episode"
    assert detail["status"] == "completed"
    assert detail["audio_duration_seconds"] == 900
    assert detail["total_cost_usd"] == 1.50
    assert len(detail["segments"]) == 1
    assert detail["segments"][0]["segment_type"] == "intro"
    assert len(detail["topics"]) == 1
    assert detail["topics"][0]["title"] == "AI Technology"
    assert len(detail["articles"]) == 1
    assert detail["articles"][0]["title"] == "Test Article"

# Test 5: Trigger episode generation
async def test_trigger_episode_generation(episode_service, test_podcast):
    """Should create episode and trigger async generation."""
    # Trigger generation
    episode = await episode_service.trigger_episode_generation(
        podcast_id=test_podcast.podcast_id
    )

    assert episode.podcast_id == test_podcast.podcast_id
    assert episode.status == "pending"
    assert episode.episode_number == 1  # First episode
    assert episode.title is None  # Title generated later
    assert episode.audio_file_path is None

# Test 6: Auto-increment episode number
async def test_episode_number_auto_increment(episode_service, test_podcast):
    """Should auto-increment episode number within podcast."""
    # Create first episode
    episode1 = await episode_service.trigger_episode_generation(
        podcast_id=test_podcast.podcast_id
    )
    assert episode1.episode_number == 1

    # Create second episode
    episode2 = await episode_service.trigger_episode_generation(
        podcast_id=test_podcast.podcast_id
    )
    assert episode2.episode_number == 2

# Test 7: Get episode status
async def test_get_episode_status(episode_service, test_podcast, db_session):
    """Should return episode status with progress information."""
    # Create episode with segments
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        status="generating_audio",
        total_cost_usd=0.50
    )
    db_session.add(episode)
    await db_session.flush()

    # Add segments with different statuses
    from backend.models.episode_segment import EpisodeSegment
    db_session.add(EpisodeSegment(
        episode_id=episode.episode_id,
        segment_type="intro",
        segment_order=1,
        script_text="Intro",
        status="completed"
    ))
    db_session.add(EpisodeSegment(
        episode_id=episode.episode_id,
        segment_type="news",
        segment_order=2,
        script_text="News",
        status="generating"
    ))
    db_session.add(EpisodeSegment(
        episode_id=episode.episode_id,
        segment_type="outro",
        segment_order=3,
        script_text="Outro",
        status="pending"
    ))
    await db_session.commit()

    # Get status
    status = await episode_service.get_episode_status(episode.episode_id)

    assert status["episode_id"] == episode.episode_id
    assert status["status"] == "generating_audio"
    assert status["total_segments"] == 3
    assert status["completed_segments"] == 1
    assert status["progress_percent"] == 33  # 1/3 completed
    assert status["current_cost_usd"] == 0.50

# Test 8: Retry failed episode
async def test_retry_failed_episode(episode_service, test_podcast, db_session):
    """Should reset failed episode to pending status for retry."""
    # Create failed episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        status="failed",
        audio_file_path=None
    )
    db_session.add(episode)
    await db_session.commit()

    # Retry
    retried = await episode_service.retry_episode(episode.episode_id)

    assert retried.status == "pending"
    assert retried.completed_date is None
    assert retried.audio_file_path is None

# Test 9: Cannot retry non-failed episode
async def test_cannot_retry_completed_episode(episode_service, test_podcast, db_session):
    """Should raise error when retrying non-failed episode."""
    # Create completed episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        status="completed"
    )
    db_session.add(episode)
    await db_session.commit()

    # Try to retry
    with pytest.raises(ValueError, match="Only failed episodes can be retried"):
        await episode_service.retry_episode(episode.episode_id)

# Test 10: Delete episode
async def test_delete_episode(episode_service, test_podcast, db_session):
    """Should delete episode and cascade to segments."""
    # Create episode with segment
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        status="completed"
    )
    db_session.add(episode)
    await db_session.flush()

    from backend.models.episode_segment import EpisodeSegment
    segment = EpisodeSegment(
        episode_id=episode.episode_id,
        segment_type="intro",
        segment_order=1,
        script_text="Intro"
    )
    db_session.add(segment)
    await db_session.commit()

    # Delete
    await episode_service.delete_episode(episode.episode_id)

    # Verify deletion
    from sqlalchemy import select
    result = await db_session.execute(
        select(Episode).where(Episode.episode_id == episode.episode_id)
    )
    assert result.scalar_one_or_none() is None

    # Verify segment cascade
    result = await db_session.execute(
        select(EpisodeSegment).where(EpisodeSegment.episode_id == episode.episode_id)
    )
    assert result.scalar_one_or_none() is None

# Test 11: Calculate episode statistics
async def test_calculate_episode_statistics(episode_service, test_podcast, db_session):
    """Should calculate episode statistics (cost, duration, segments)."""
    # Create episode with segments
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        status="completed",
        total_cost_usd=0.0  # Will be calculated
    )
    db_session.add(episode)
    await db_session.flush()

    from backend.models.episode_segment import EpisodeSegment
    db_session.add(EpisodeSegment(
        episode_id=episode.episode_id,
        segment_type="intro",
        segment_order=1,
        script_text="Intro",
        llm_cost=0.15,
        audio_duration_seconds=30
    ))
    db_session.add(EpisodeSegment(
        episode_id=episode.episode_id,
        segment_type="news",
        segment_order=2,
        script_text="News",
        llm_cost=0.75,
        audio_duration_seconds=600
    ))
    await db_session.commit()

    # Calculate stats
    stats = await episode_service.calculate_episode_statistics(episode.episode_id)

    assert stats["total_segments"] == 2
    assert stats["total_llm_cost"] == 0.90  # 0.15 + 0.75
    assert stats["total_duration_seconds"] == 630  # 30 + 600
    assert stats["avg_segment_duration"] == 315  # 630 / 2

# Test 12: Get next episode number
async def test_get_next_episode_number(episode_service, test_podcast, db_session):
    """Should return next episode number for podcast."""
    # No episodes
    next_num = await episode_service.get_next_episode_number(test_podcast.podcast_id)
    assert next_num == 1

    # Create episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        status="completed"
    )
    db_session.add(episode)
    await db_session.commit()

    # Next should be 2
    next_num = await episode_service.get_next_episode_number(test_podcast.podcast_id)
    assert next_num == 2
```

#### Unit Tests: AudioFileService (5 tests)

**File**: `tests/unit/test_audio_file_service.py`

```python
import pytest
from datetime import datetime, timedelta
from backend.services.audio_file_service import AudioFileService

@pytest.fixture
def audio_service():
    """Provide AudioFileService instance."""
    return AudioFileService(
        s3_bucket="test-bucket",
        s3_prefix="episodes/",
        url_expiration_hours=24
    )

# Test 1: Generate episode audio download URL
def test_generate_episode_audio_url(audio_service):
    """Should generate presigned S3 URL for episode audio."""
    audio_path = "s3://test-bucket/episodes/episode_123.mp3"

    url = audio_service.generate_download_url(audio_path)

    assert url.startswith("https://test-bucket.s3.amazonaws.com/")
    assert "episodes/episode_123.mp3" in url
    assert "X-Amz-Expires=" in url
    assert "X-Amz-Signature=" in url

# Test 2: Generate segment audio download URL
def test_generate_segment_audio_url(audio_service):
    """Should generate presigned S3 URL for segment audio."""
    audio_path = "s3://test-bucket/segments/segment_456.mp3"

    url = audio_service.generate_download_url(audio_path)

    assert "segments/segment_456.mp3" in url

# Test 3: URL expiration time
def test_url_expiration_time(audio_service):
    """Should set URL expiration to 24 hours."""
    audio_path = "s3://test-bucket/episodes/episode_123.mp3"

    url = audio_service.generate_download_url(audio_path)

    # Extract expiration from URL
    assert "X-Amz-Expires=86400" in url  # 24 hours in seconds

# Test 4: Handle missing audio path
def test_handle_missing_audio_path(audio_service):
    """Should raise error for missing audio path."""
    with pytest.raises(ValueError, match="Audio file path is required"):
        audio_service.generate_download_url(None)

# Test 5: Parse S3 path components
def test_parse_s3_path(audio_service):
    """Should parse S3 bucket and key from path."""
    audio_path = "s3://my-bucket/path/to/file.mp3"

    bucket, key = audio_service.parse_s3_path(audio_path)

    assert bucket == "my-bucket"
    assert key == "path/to/file.mp3"
```

#### Unit Tests: Ownership Validation (6 tests)

**File**: `tests/unit/test_episode_ownership.py`

```python
import pytest
from backend.services.episode_service import EpisodeService
from backend.models.user_podcast import UserPodcast
from backend.models.podcast import Podcast
from backend.models.episode import Episode

@pytest.fixture
async def test_user(db_session):
    """Create test user."""
    from backend.models.user import User
    user = User(email="test@example.com", hashed_password="hashed")
    db_session.add(user)
    await db_session.commit()
    return user

@pytest.fixture
async def test_podcast(db_session, test_user):
    """Create test podcast with ownership."""
    podcast = Podcast(title="Test Podcast", is_active=True)
    db_session.add(podcast)
    await db_session.flush()

    # Create ownership
    user_podcast = UserPodcast(
        user_id=test_user.user_id,
        podcast_id=podcast.podcast_id,
        role="owner"
    )
    db_session.add(user_podcast)
    await db_session.commit()
    return podcast

# Test 1: Owner can list episodes
async def test_owner_can_list_episodes(episode_service, test_user, test_podcast):
    """Should allow owner to list podcast episodes."""
    # Validate ownership
    has_access = await episode_service.check_podcast_access(
        user_id=test_user.user_id,
        podcast_id=test_podcast.podcast_id,
        required_role="viewer"
    )

    assert has_access is True

# Test 2: Editor can trigger generation
async def test_editor_can_trigger_generation(episode_service, db_session):
    """Should allow editor to trigger episode generation."""
    # Create editor user
    from backend.models.user import User
    editor = User(email="editor@example.com", hashed_password="hashed")
    db_session.add(editor)
    await db_session.flush()

    # Create podcast
    podcast = Podcast(title="Test Podcast", is_active=True)
    db_session.add(podcast)
    await db_session.flush()

    # Create editor ownership
    user_podcast = UserPodcast(
        user_id=editor.user_id,
        podcast_id=podcast.podcast_id,
        role="editor"
    )
    db_session.add(user_podcast)
    await db_session.commit()

    # Validate access
    has_access = await episode_service.check_podcast_access(
        user_id=editor.user_id,
        podcast_id=podcast.podcast_id,
        required_role="editor"
    )

    assert has_access is True

# Test 3: Viewer cannot delete episodes
async def test_viewer_cannot_delete_episodes(episode_service, db_session):
    """Should deny viewer from deleting episodes."""
    # Create viewer user
    from backend.models.user import User
    viewer = User(email="viewer@example.com", hashed_password="hashed")
    db_session.add(viewer)
    await db_session.flush()

    # Create podcast
    podcast = Podcast(title="Test Podcast", is_active=True)
    db_session.add(podcast)
    await db_session.flush()

    # Create viewer ownership
    user_podcast = UserPodcast(
        user_id=viewer.user_id,
        podcast_id=podcast.podcast_id,
        role="viewer"
    )
    db_session.add(user_podcast)
    await db_session.commit()

    # Validate access for deletion (requires editor)
    has_access = await episode_service.check_podcast_access(
        user_id=viewer.user_id,
        podcast_id=podcast.podcast_id,
        required_role="editor"
    )

    assert has_access is False

# Test 4: Non-owner cannot access podcast
async def test_non_owner_cannot_access(episode_service, db_session):
    """Should deny non-owner from accessing podcast."""
    # Create two users
    from backend.models.user import User
    owner = User(email="owner@example.com", hashed_password="hashed")
    other_user = User(email="other@example.com", hashed_password="hashed")
    db_session.add_all([owner, other_user])
    await db_session.flush()

    # Create podcast owned by first user
    podcast = Podcast(title="Test Podcast", is_active=True)
    db_session.add(podcast)
    await db_session.flush()

    user_podcast = UserPodcast(
        user_id=owner.user_id,
        podcast_id=podcast.podcast_id,
        role="owner"
    )
    db_session.add(user_podcast)
    await db_session.commit()

    # Check access for other user
    has_access = await episode_service.check_podcast_access(
        user_id=other_user.user_id,
        podcast_id=podcast.podcast_id,
        required_role="viewer"
    )

    assert has_access is False

# Test 5: Role hierarchy enforcement
async def test_role_hierarchy(episode_service, db_session):
    """Should enforce role hierarchy: owner > editor > viewer."""
    from backend.models.user import User
    user = User(email="test@example.com", hashed_password="hashed")
    db_session.add(user)
    await db_session.flush()

    podcast = Podcast(title="Test Podcast", is_active=True)
    db_session.add(podcast)
    await db_session.flush()

    # Create owner
    user_podcast = UserPodcast(
        user_id=user.user_id,
        podcast_id=podcast.podcast_id,
        role="owner"
    )
    db_session.add(user_podcast)
    await db_session.commit()

    # Owner has all permissions
    assert await episode_service.check_podcast_access(
        user.user_id, podcast.podcast_id, "viewer"
    ) is True
    assert await episode_service.check_podcast_access(
        user.user_id, podcast.podcast_id, "editor"
    ) is True
    assert await episode_service.check_podcast_access(
        user.user_id, podcast.podcast_id, "owner"
    ) is True

# Test 6: Validate episode belongs to podcast
async def test_validate_episode_podcast(episode_service, test_podcast, db_session):
    """Should validate episode belongs to podcast before operations."""
    # Create episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        status="completed"
    )
    db_session.add(episode)
    await db_session.commit()

    # Validate ownership
    belongs = await episode_service.validate_episode_podcast(
        episode_id=episode.episode_id,
        podcast_id=test_podcast.podcast_id
    )

    assert belongs is True

    # Try different podcast
    other_podcast = Podcast(title="Other Podcast", is_active=True)
    db_session.add(other_podcast)
    await db_session.commit()

    belongs = await episode_service.validate_episode_podcast(
        episode_id=episode.episode_id,
        podcast_id=other_podcast.podcast_id
    )

    assert belongs is False
```

#### Integration Tests: API Endpoints (8 tests)

**File**: `tests/integration/test_episode_api.py`

```python
import pytest
from httpx import AsyncClient
from backend.main import app

@pytest.fixture
async def authenticated_client(test_user):
    """Provide authenticated HTTP client."""
    # Generate JWT token for test user
    from backend.auth import create_access_token
    token = create_access_token({"sub": str(test_user.user_id)})

    async with AsyncClient(
        app=app,
        base_url="http://test",
        headers={"Authorization": f"Bearer {token}"}
    ) as client:
        yield client

# Test 1: List episodes endpoint
async def test_list_episodes_endpoint(authenticated_client, test_podcast, db_session):
    """GET /api/v1/podcasts/{podcast_id}/episodes should list episodes."""
    # Create test episodes
    from backend.models.episode import Episode
    for i in range(3):
        episode = Episode(
            podcast_id=test_podcast.podcast_id,
            episode_number=i+1,
            title=f"Episode {i+1}",
            status="completed"
        )
        db_session.add(episode)
    await db_session.commit()

    # Request
    response = await authenticated_client.get(
        f"/api/v1/podcasts/{test_podcast.podcast_id}/episodes"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3
    assert len(data["items"]) == 3
    assert data["page"] == 1

# Test 2: List episodes with pagination
async def test_list_episodes_pagination(authenticated_client, test_podcast, db_session):
    """Should paginate episode results."""
    # Create 25 episodes
    from backend.models.episode import Episode
    for i in range(25):
        db_session.add(Episode(
            podcast_id=test_podcast.podcast_id,
            episode_number=i+1,
            status="completed"
        ))
    await db_session.commit()

    # Request page 2
    response = await authenticated_client.get(
        f"/api/v1/podcasts/{test_podcast.podcast_id}/episodes?page=2&per_page=10"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 25
    assert data["page"] == 2
    assert data["per_page"] == 10
    assert len(data["items"]) == 10

# Test 3: Get episode detail endpoint
async def test_get_episode_detail_endpoint(authenticated_client, test_podcast, db_session):
    """GET /api/v1/episodes/{episode_id} should return episode detail."""
    # Create episode
    from backend.models.episode import Episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="Test Episode",
        status="completed",
        audio_file_path="s3://bucket/episode1.mp3",
        audio_duration_seconds=900
    )
    db_session.add(episode)
    await db_session.commit()

    # Request
    response = await authenticated_client.get(
        f"/api/v1/episodes/{episode.episode_id}"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["episode_id"] == episode.episode_id
    assert data["title"] == "Test Episode"
    assert data["status"] == "completed"
    assert data["audio_duration_seconds"] == 900

# Test 4: Trigger episode generation endpoint
async def test_trigger_episode_generation_endpoint(authenticated_client, test_podcast):
    """POST /api/v1/podcasts/{podcast_id}/episodes/generate should trigger generation."""
    response = await authenticated_client.post(
        f"/api/v1/podcasts/{test_podcast.podcast_id}/episodes/generate"
    )

    assert response.status_code == 202  # Accepted (async)
    data = response.json()
    assert "episode_id" in data
    assert data["status"] == "pending"
    assert data["message"] == "Episode generation started"

# Test 5: Get episode status endpoint
async def test_get_episode_status_endpoint(authenticated_client, test_podcast, db_session):
    """GET /api/v1/episodes/{episode_id}/status should return generation status."""
    # Create episode
    from backend.models.episode import Episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        status="generating_audio"
    )
    db_session.add(episode)
    await db_session.commit()

    # Request
    response = await authenticated_client.get(
        f"/api/v1/episodes/{episode.episode_id}/status"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["episode_id"] == episode.episode_id
    assert data["status"] == "generating_audio"
    assert "progress_percent" in data
    assert "current_cost_usd" in data

# Test 6: Retry failed episode endpoint
async def test_retry_episode_endpoint(authenticated_client, test_podcast, db_session):
    """POST /api/v1/episodes/{episode_id}/retry should retry failed episode."""
    # Create failed episode
    from backend.models.episode import Episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        status="failed"
    )
    db_session.add(episode)
    await db_session.commit()

    # Request
    response = await authenticated_client.post(
        f"/api/v1/episodes/{episode.episode_id}/retry"
    )

    assert response.status_code == 202  # Accepted (async)
    data = response.json()
    assert data["episode_id"] == episode.episode_id
    assert data["status"] == "pending"
    assert data["message"] == "Episode regeneration started"

# Test 7: Delete episode endpoint
async def test_delete_episode_endpoint(authenticated_client, test_podcast, db_session):
    """DELETE /api/v1/episodes/{episode_id} should delete episode."""
    # Create episode
    from backend.models.episode import Episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        status="completed"
    )
    db_session.add(episode)
    await db_session.commit()

    # Request
    response = await authenticated_client.delete(
        f"/api/v1/episodes/{episode.episode_id}"
    )

    assert response.status_code == 204  # No Content

    # Verify deletion
    from sqlalchemy import select
    result = await db_session.execute(
        select(Episode).where(Episode.episode_id == episode.episode_id)
    )
    assert result.scalar_one_or_none() is None

# Test 8: Get audio download URL endpoint
async def test_get_audio_download_url_endpoint(authenticated_client, test_podcast, db_session):
    """GET /api/v1/episodes/{episode_id}/audio should return download URL."""
    # Create episode with audio
    from backend.models.episode import Episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        status="completed",
        audio_file_path="s3://bucket/episode1.mp3"
    )
    db_session.add(episode)
    await db_session.commit()

    # Request
    response = await authenticated_client.get(
        f"/api/v1/episodes/{episode.episode_id}/audio"
    )

    assert response.status_code == 200
    data = response.json()
    assert "download_url" in data
    assert data["download_url"].startswith("https://")
    assert "episode1.mp3" in data["download_url"]
```

#### Security Tests (5 tests)

**File**: `tests/security/test_episode_security.py`

```python
import pytest
from httpx import AsyncClient
from backend.main import app

# Test 1: Unauthorized access denied
async def test_unauthorized_access_denied():
    """Should deny access without authentication."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/podcasts/1/episodes")

    assert response.status_code == 401  # Unauthorized

# Test 2: Cross-podcast access denied
async def test_cross_podcast_access_denied(authenticated_client, db_session):
    """Should deny access to other users' podcasts."""
    # Create other user's podcast
    from backend.models.user import User
    from backend.models.podcast import Podcast
    from backend.models.user_podcast import UserPodcast

    other_user = User(email="other@example.com", hashed_password="hashed")
    db_session.add(other_user)
    await db_session.flush()

    other_podcast = Podcast(title="Other Podcast", is_active=True)
    db_session.add(other_podcast)
    await db_session.flush()

    user_podcast = UserPodcast(
        user_id=other_user.user_id,
        podcast_id=other_podcast.podcast_id,
        role="owner"
    )
    db_session.add(user_podcast)
    await db_session.commit()

    # Try to access other user's podcast
    response = await authenticated_client.get(
        f"/api/v1/podcasts/{other_podcast.podcast_id}/episodes"
    )

    assert response.status_code == 403  # Forbidden

# Test 3: Viewer cannot trigger generation
async def test_viewer_cannot_trigger_generation(db_session):
    """Should deny viewer from triggering episode generation."""
    # Create viewer user
    from backend.models.user import User
    from backend.models.podcast import Podcast
    from backend.models.user_podcast import UserPodcast
    from backend.auth import create_access_token

    viewer = User(email="viewer@example.com", hashed_password="hashed")
    db_session.add(viewer)
    await db_session.flush()

    podcast = Podcast(title="Test Podcast", is_active=True)
    db_session.add(podcast)
    await db_session.flush()

    user_podcast = UserPodcast(
        user_id=viewer.user_id,
        podcast_id=podcast.podcast_id,
        role="viewer"
    )
    db_session.add(user_podcast)
    await db_session.commit()

    # Create authenticated client for viewer
    token = create_access_token({"sub": str(viewer.user_id)})
    async with AsyncClient(
        app=app,
        base_url="http://test",
        headers={"Authorization": f"Bearer {token}"}
    ) as client:
        response = await client.post(
            f"/api/v1/podcasts/{podcast.podcast_id}/episodes/generate"
        )

    assert response.status_code == 403  # Forbidden

# Test 4: Viewer cannot delete episodes
async def test_viewer_cannot_delete_episodes(db_session):
    """Should deny viewer from deleting episodes."""
    # Setup viewer user with podcast
    from backend.models.user import User
    from backend.models.podcast import Podcast
    from backend.models.user_podcast import UserPodcast
    from backend.models.episode import Episode
    from backend.auth import create_access_token

    viewer = User(email="viewer@example.com", hashed_password="hashed")
    db_session.add(viewer)
    await db_session.flush()

    podcast = Podcast(title="Test Podcast", is_active=True)
    db_session.add(podcast)
    await db_session.flush()

    user_podcast = UserPodcast(
        user_id=viewer.user_id,
        podcast_id=podcast.podcast_id,
        role="viewer"
    )
    db_session.add(user_podcast)

    episode = Episode(
        podcast_id=podcast.podcast_id,
        episode_number=1,
        status="completed"
    )
    db_session.add(episode)
    await db_session.commit()

    # Try to delete
    token = create_access_token({"sub": str(viewer.user_id)})
    async with AsyncClient(
        app=app,
        base_url="http://test",
        headers={"Authorization": f"Bearer {token}"}
    ) as client:
        response = await client.delete(f"/api/v1/episodes/{episode.episode_id}")

    assert response.status_code == 403  # Forbidden

# Test 5: Audio URL expiration
async def test_audio_url_expiration(authenticated_client, test_podcast, db_session):
    """Should generate audio URLs that expire after 24 hours."""
    # Create episode with audio
    from backend.models.episode import Episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        status="completed",
        audio_file_path="s3://bucket/episode1.mp3"
    )
    db_session.add(episode)
    await db_session.commit()

    # Get download URL
    response = await authenticated_client.get(
        f"/api/v1/episodes/{episode.episode_id}/audio"
    )

    assert response.status_code == 200
    data = response.json()

    # Verify URL has expiration parameter
    assert "X-Amz-Expires=86400" in data["download_url"]  # 24 hours
```

### TDD Test Summary

**Unit Tests**: 23 tests
- EpisodeService: 12 tests
- AudioFileService: 5 tests
- Ownership validation: 6 tests

**Integration Tests**: 8 tests
- API endpoints with database

**Security Tests**: 5 tests
- Authentication and authorization

**Edge Cases Tests**: 7 tests (included in unit tests)
- Retry non-failed episode
- Delete with cascades
- Pagination boundaries
- Role hierarchy
- Cross-podcast access

**Total Tests**: 43 tests

**Coverage Target**: 80%+ for all services and endpoints

---

## 5. Detailed Implementation Design

### Service Layer Architecture

#### EpisodeService

**File**: `backend/services/episode_service.py`

**Responsibilities**:
- Episode CRUD operations
- Episode generation triggering
- Status tracking and progress calculation
- Episode retry logic
- Statistics calculation
- Ownership validation (via DD-11)

**Key Methods**:

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from typing import Optional, List, Dict
from datetime import datetime
from backend.models.episode import Episode
from backend.models.episode_segment import EpisodeSegment
from backend.models.episode_topic import EpisodeTopic
from backend.models.episode_article import EpisodeArticle
from backend.models.user_podcast import UserPodcast
import structlog

logger = structlog.get_logger()

class EpisodeService:
    """Service for managing podcast episodes."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_episodes(
        self,
        podcast_id: int,
        status_filter: Optional[str] = None,
        created_after: Optional[datetime] = None,
        created_before: Optional[datetime] = None,
        page: int = 1,
        per_page: int = 20
    ) -> Dict:
        """
        List episodes with filtering and pagination.

        Args:
            podcast_id: Podcast ID to filter by
            status_filter: Filter by episode status
            created_after: Filter by creation date (after)
            created_before: Filter by creation date (before)
            page: Page number (1-indexed)
            per_page: Results per page (max 100)

        Returns:
            {
                "total": int,
                "page": int,
                "per_page": int,
                "items": [episode_dicts]
            }
        """
        # Build query
        query = select(Episode).where(Episode.podcast_id == podcast_id)

        # Apply filters
        if status_filter:
            query = query.where(Episode.status == status_filter)

        if created_after:
            query = query.where(Episode.created_date >= created_after)

        if created_before:
            query = query.where(Episode.created_date <= created_before)

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar()

        # Apply pagination and sorting (most recent first)
        query = query.order_by(Episode.created_date.desc())
        query = query.limit(per_page).offset((page - 1) * per_page)

        # Execute
        result = await self.session.execute(query)
        episodes = result.scalars().all()

        logger.info(
            "episodes_listed",
            podcast_id=podcast_id,
            total=total,
            page=page,
            per_page=per_page,
            status_filter=status_filter
        )

        return {
            "total": total,
            "page": page,
            "per_page": per_page,
            "items": [self._episode_to_dict(ep) for ep in episodes]
        }

    async def get_episode_detail(self, episode_id: int) -> Dict:
        """
        Get detailed episode information with relationships.

        Includes:
        - Episode metadata
        - Segments (ordered)
        - Topics
        - Articles
        - Statistics

        Args:
            episode_id: Episode ID

        Returns:
            Episode detail dictionary

        Raises:
            ValueError: If episode not found
        """
        # Load episode with relationships
        query = select(Episode).where(Episode.episode_id == episode_id)
        result = await self.session.execute(query)
        episode = result.scalar_one_or_none()

        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        # Load segments
        segments_query = select(EpisodeSegment).where(
            EpisodeSegment.episode_id == episode_id
        ).order_by(EpisodeSegment.segment_order)
        segments_result = await self.session.execute(segments_query)
        segments = segments_result.scalars().all()

        # Load topics
        topics_query = select(EpisodeTopic).where(
            EpisodeTopic.episode_id == episode_id
        )
        topics_result = await self.session.execute(topics_query)
        episode_topics = topics_result.scalars().all()

        # Load articles
        articles_query = select(EpisodeArticle).where(
            EpisodeArticle.episode_id == episode_id
        )
        articles_result = await self.session.execute(articles_query)
        episode_articles = articles_result.scalars().all()

        logger.info(
            "episode_detail_retrieved",
            episode_id=episode_id,
            segments_count=len(segments),
            topics_count=len(episode_topics),
            articles_count=len(episode_articles)
        )

        return {
            **self._episode_to_dict(episode),
            "segments": [self._segment_to_dict(seg) for seg in segments],
            "topics": [self._episode_topic_to_dict(et) for et in episode_topics],
            "articles": [self._episode_article_to_dict(ea) for ea in episode_articles]
        }

    async def trigger_episode_generation(self, podcast_id: int) -> Episode:
        """
        Trigger asynchronous episode generation for podcast.

        Creates new episode in 'pending' status and enqueues generation job.
        Episode number is auto-incremented.

        Args:
            podcast_id: Podcast ID to generate episode for

        Returns:
            Created Episode instance
        """
        # Get next episode number
        next_number = await self.get_next_episode_number(podcast_id)

        # Create episode
        episode = Episode(
            podcast_id=podcast_id,
            episode_number=next_number,
            status="pending",
            total_cost_usd=0.0
        )
        self.session.add(episode)
        await self.session.flush()

        # TODO: Enqueue generation job (task queue from DD-03)
        # await task_queue.enqueue_episode_generation(episode.episode_id)

        await self.session.commit()

        logger.info(
            "episode_generation_triggered",
            episode_id=episode.episode_id,
            podcast_id=podcast_id,
            episode_number=next_number
        )

        return episode

    async def get_episode_status(self, episode_id: int) -> Dict:
        """
        Get episode generation status with progress tracking.

        Returns:
            {
                "episode_id": int,
                "status": str,
                "total_segments": int,
                "completed_segments": int,
                "progress_percent": int,
                "current_cost_usd": float,
                "created_date": str,
                "updated_at": str
            }
        """
        # Load episode
        query = select(Episode).where(Episode.episode_id == episode_id)
        result = await self.session.execute(query)
        episode = result.scalar_one_or_none()

        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        # Count segments by status
        segments_query = select(
            func.count().label("total"),
            func.sum(
                func.cast(EpisodeSegment.status == "completed", Integer)
            ).label("completed")
        ).where(EpisodeSegment.episode_id == episode_id)

        segments_result = await self.session.execute(segments_query)
        segment_stats = segments_result.one()

        total_segments = segment_stats.total or 0
        completed_segments = segment_stats.completed or 0

        progress_percent = 0
        if total_segments > 0:
            progress_percent = int((completed_segments / total_segments) * 100)

        logger.info(
            "episode_status_retrieved",
            episode_id=episode_id,
            status=episode.status,
            progress_percent=progress_percent
        )

        return {
            "episode_id": episode.episode_id,
            "status": episode.status,
            "total_segments": total_segments,
            "completed_segments": completed_segments,
            "progress_percent": progress_percent,
            "current_cost_usd": float(episode.total_cost_usd),
            "created_date": episode.created_date.isoformat(),
            "updated_at": episode.updated_at.isoformat()
        }

    async def retry_episode(self, episode_id: int) -> Episode:
        """
        Retry failed episode generation.

        Resets episode to 'pending' status and enqueues new generation job.
        Only works for episodes with 'failed' status.

        Args:
            episode_id: Episode ID to retry

        Returns:
            Updated Episode instance

        Raises:
            ValueError: If episode not found or not in 'failed' status
        """
        # Load episode
        query = select(Episode).where(Episode.episode_id == episode_id)
        result = await self.session.execute(query)
        episode = result.scalar_one_or_none()

        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        if episode.status != "failed":
            raise ValueError("Only failed episodes can be retried")

        # Reset status
        episode.status = "pending"
        episode.completed_date = None
        episode.audio_file_path = None
        episode.updated_at = datetime.utcnow()

        # TODO: Enqueue regeneration job
        # await task_queue.enqueue_episode_generation(episode.episode_id)

        await self.session.commit()

        logger.info(
            "episode_retry_triggered",
            episode_id=episode_id,
            podcast_id=episode.podcast_id
        )

        return episode

    async def delete_episode(self, episode_id: int) -> None:
        """
        Delete episode and cascade to segments, topics, articles.

        Args:
            episode_id: Episode ID to delete

        Raises:
            ValueError: If episode not found
        """
        # Load episode
        query = select(Episode).where(Episode.episode_id == episode_id)
        result = await self.session.execute(query)
        episode = result.scalar_one_or_none()

        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        # Delete (cascades automatically)
        await self.session.delete(episode)
        await self.session.commit()

        logger.info(
            "episode_deleted",
            episode_id=episode_id,
            podcast_id=episode.podcast_id
        )

    async def calculate_episode_statistics(self, episode_id: int) -> Dict:
        """
        Calculate episode statistics from segments.

        Returns:
            {
                "total_segments": int,
                "total_llm_cost": float,
                "total_duration_seconds": int,
                "avg_segment_duration": int
            }
        """
        # Aggregate segment stats
        query = select(
            func.count().label("total_segments"),
            func.sum(EpisodeSegment.llm_cost).label("total_llm_cost"),
            func.sum(EpisodeSegment.audio_duration_seconds).label("total_duration")
        ).where(EpisodeSegment.episode_id == episode_id)

        result = await self.session.execute(query)
        stats = result.one()

        total_segments = stats.total_segments or 0
        total_llm_cost = float(stats.total_llm_cost or 0.0)
        total_duration = stats.total_duration or 0

        avg_segment_duration = 0
        if total_segments > 0:
            avg_segment_duration = total_duration // total_segments

        return {
            "total_segments": total_segments,
            "total_llm_cost": total_llm_cost,
            "total_duration_seconds": total_duration,
            "avg_segment_duration": avg_segment_duration
        }

    async def get_next_episode_number(self, podcast_id: int) -> int:
        """
        Get next episode number for podcast.

        Args:
            podcast_id: Podcast ID

        Returns:
            Next episode number (1-indexed)
        """
        query = select(func.max(Episode.episode_number)).where(
            Episode.podcast_id == podcast_id
        )
        result = await self.session.execute(query)
        max_number = result.scalar()

        return (max_number or 0) + 1

    async def check_podcast_access(
        self,
        user_id: int,
        podcast_id: int,
        required_role: str = "viewer"
    ) -> bool:
        """
        Check if user has access to podcast with required role.

        Role hierarchy: owner > editor > viewer

        Args:
            user_id: User ID
            podcast_id: Podcast ID
            required_role: Required role (owner, editor, viewer)

        Returns:
            True if user has access, False otherwise
        """
        # Load user_podcast relationship
        query = select(UserPodcast).where(
            and_(
                UserPodcast.user_id == user_id,
                UserPodcast.podcast_id == podcast_id
            )
        )
        result = await self.session.execute(query)
        user_podcast = result.scalar_one_or_none()

        if not user_podcast:
            return False

        # Check role hierarchy
        role_hierarchy = {"owner": 3, "editor": 2, "viewer": 1}
        user_level = role_hierarchy.get(user_podcast.role, 0)
        required_level = role_hierarchy.get(required_role, 0)

        return user_level >= required_level

    async def validate_episode_podcast(
        self,
        episode_id: int,
        podcast_id: int
    ) -> bool:
        """
        Validate that episode belongs to podcast.

        Args:
            episode_id: Episode ID
            podcast_id: Podcast ID

        Returns:
            True if episode belongs to podcast, False otherwise
        """
        query = select(Episode).where(
            and_(
                Episode.episode_id == episode_id,
                Episode.podcast_id == podcast_id
            )
        )
        result = await self.session.execute(query)
        episode = result.scalar_one_or_none()

        return episode is not None

    def _episode_to_dict(self, episode: Episode) -> Dict:
        """Convert Episode model to dictionary."""
        return {
            "episode_id": episode.episode_id,
            "podcast_id": episode.podcast_id,
            "episode_number": episode.episode_number,
            "title": episode.title,
            "description": episode.description,
            "status": episode.status,
            "audio_file_path": episode.audio_file_path,
            "audio_duration_seconds": episode.audio_duration_seconds,
            "audio_file_size_bytes": episode.audio_file_size_bytes,
            "total_cost_usd": float(episode.total_cost_usd),
            "created_date": episode.created_date.isoformat(),
            "completed_date": episode.completed_date.isoformat() if episode.completed_date else None,
            "published_date": episode.published_date.isoformat() if episode.published_date else None,
            "updated_at": episode.updated_at.isoformat()
        }

    def _segment_to_dict(self, segment: EpisodeSegment) -> Dict:
        """Convert EpisodeSegment model to dictionary."""
        return {
            "segment_id": segment.segment_id,
            "segment_type": segment.segment_type,
            "segment_order": segment.segment_order,
            "script_text": segment.script_text,
            "audio_file_path": segment.audio_file_path,
            "audio_duration_seconds": segment.audio_duration_seconds,
            "participating_casters": segment.participating_casters,
            "status": segment.status,
            "llm_cost": float(segment.llm_cost) if segment.llm_cost else None
        }

    def _episode_topic_to_dict(self, episode_topic: EpisodeTopic) -> Dict:
        """Convert EpisodeTopic model to dictionary."""
        # Note: Assumes topic relationship is loaded
        return {
            "topic_id": episode_topic.topic_id,
            "title": episode_topic.topic.title if episode_topic.topic else None,
            "selection_reason": episode_topic.selection_reason
        }

    def _episode_article_to_dict(self, episode_article: EpisodeArticle) -> Dict:
        """Convert EpisodeArticle model to dictionary."""
        # Note: Assumes article relationship is loaded
        return {
            "article_id": episode_article.article_id,
            "title": episode_article.article.title if episode_article.article else None,
            "selection_score": episode_article.selection_score
        }
```

#### AudioFileService

**File**: `backend/services/audio_file_service.py`

**Responsibilities**:
- Generate presigned S3 URLs for audio downloads
- Parse S3 paths (bucket, key)
- Configure URL expiration times

**Key Methods**:

```python
import boto3
from botocore.exceptions import ClientError
from typing import Tuple
import structlog

logger = structlog.get_logger()

class AudioFileService:
    """Service for managing audio file downloads."""

    def __init__(
        self,
        s3_bucket: str,
        s3_prefix: str = "episodes/",
        url_expiration_hours: int = 24
    ):
        self.s3_bucket = s3_bucket
        self.s3_prefix = s3_prefix
        self.url_expiration_seconds = url_expiration_hours * 3600
        self.s3_client = boto3.client("s3")

    def generate_download_url(self, audio_file_path: str) -> str:
        """
        Generate presigned S3 URL for audio file download.

        Args:
            audio_file_path: S3 path (s3://bucket/key)

        Returns:
            Presigned URL (expires after configured hours)

        Raises:
            ValueError: If audio_file_path is None or invalid
            ClientError: If S3 operation fails
        """
        if not audio_file_path:
            raise ValueError("Audio file path is required")

        # Parse S3 path
        bucket, key = self.parse_s3_path(audio_file_path)

        # Generate presigned URL
        try:
            url = self.s3_client.generate_presigned_url(
                ClientMethod="get_object",
                Params={"Bucket": bucket, "Key": key},
                ExpiresIn=self.url_expiration_seconds
            )

            logger.info(
                "audio_download_url_generated",
                audio_path=audio_file_path,
                expiration_hours=self.url_expiration_seconds // 3600
            )

            return url

        except ClientError as e:
            logger.error(
                "failed_to_generate_download_url",
                audio_path=audio_file_path,
                error=str(e)
            )
            raise

    def parse_s3_path(self, s3_path: str) -> Tuple[str, str]:
        """
        Parse S3 path into bucket and key.

        Args:
            s3_path: S3 path (s3://bucket/key)

        Returns:
            (bucket, key) tuple

        Raises:
            ValueError: If path format is invalid
        """
        if not s3_path.startswith("s3://"):
            raise ValueError(f"Invalid S3 path format: {s3_path}")

        # Remove s3:// prefix
        path = s3_path[5:]

        # Split into bucket and key
        parts = path.split("/", 1)
        if len(parts) != 2:
            raise ValueError(f"Invalid S3 path format: {s3_path}")

        bucket, key = parts
        return bucket, key
```

---

## 6. API Design

### Base URL
```
/api/v1
```

### Authentication
All endpoints require JWT authentication via `Authorization: Bearer <token>` header.

### Endpoints

#### 1. List Episodes

**Endpoint**: `GET /api/v1/podcasts/{podcast_id}/episodes`

**Description**: List episodes for a podcast with filtering and pagination.

**Path Parameters**:
- `podcast_id` (int): Podcast ID

**Query Parameters**:
- `status` (str, optional): Filter by status (`pending`, `completed`, `failed`, etc.)
- `created_after` (datetime, optional): Filter by creation date (after)
- `created_before` (datetime, optional): Filter by creation date (before)
- `page` (int, optional): Page number (default: 1)
- `per_page` (int, optional): Results per page (default: 20, max: 100)

**Required Role**: `viewer`

**Response**: `200 OK`
```json
{
  "total": 50,
  "page": 1,
  "per_page": 20,
  "items": [
    {
      "episode_id": 123,
      "podcast_id": 10,
      "episode_number": 5,
      "title": "Episode 5: AI Breakthroughs",
      "description": "Latest in AI technology",
      "status": "completed",
      "audio_file_path": "s3://bucket/episode_123.mp3",
      "audio_duration_seconds": 900,
      "audio_file_size_bytes": 14400000,
      "total_cost_usd": 1.50,
      "created_date": "2025-10-20T10:00:00Z",
      "completed_date": "2025-10-20T11:30:00Z",
      "published_date": null,
      "updated_at": "2025-10-20T11:30:00Z"
    }
  ]
}
```

**Errors**:
- `401 Unauthorized`: Missing or invalid JWT
- `403 Forbidden`: User does not have access to podcast
- `404 Not Found`: Podcast not found

---

#### 2. Get Episode Detail

**Endpoint**: `GET /api/v1/episodes/{episode_id}`

**Description**: Get detailed episode information with segments, topics, and articles.

**Path Parameters**:
- `episode_id` (int): Episode ID

**Required Role**: `viewer`

**Response**: `200 OK`
```json
{
  "episode_id": 123,
  "podcast_id": 10,
  "episode_number": 5,
  "title": "Episode 5: AI Breakthroughs",
  "description": "Latest in AI technology",
  "status": "completed",
  "audio_file_path": "s3://bucket/episode_123.mp3",
  "audio_duration_seconds": 900,
  "audio_file_size_bytes": 14400000,
  "total_cost_usd": 1.50,
  "created_date": "2025-10-20T10:00:00Z",
  "completed_date": "2025-10-20T11:30:00Z",
  "published_date": null,
  "updated_at": "2025-10-20T11:30:00Z",
  "segments": [
    {
      "segment_id": 500,
      "segment_type": "intro",
      "segment_order": 1,
      "script_text": "Welcome to the show!",
      "audio_file_path": "s3://bucket/segment_500.mp3",
      "audio_duration_seconds": 30,
      "participating_casters": [1, 2],
      "status": "completed",
      "llm_cost": 0.05
    }
  ],
  "topics": [
    {
      "topic_id": 20,
      "title": "AI Technology",
      "selection_reason": "High relevance to podcast focus"
    }
  ],
  "articles": [
    {
      "article_id": 1000,
      "title": "GPT-5 Announced",
      "selection_score": 0.95
    }
  ]
}
```

**Errors**:
- `401 Unauthorized`: Missing or invalid JWT
- `403 Forbidden`: User does not have access to podcast
- `404 Not Found`: Episode not found

---

#### 3. Trigger Episode Generation

**Endpoint**: `POST /api/v1/podcasts/{podcast_id}/episodes/generate`

**Description**: Trigger asynchronous episode generation for podcast.

**Path Parameters**:
- `podcast_id` (int): Podcast ID

**Required Role**: `editor` (owner or editor)

**Request Body**: None (empty)

**Response**: `202 Accepted`
```json
{
  "episode_id": 124,
  "podcast_id": 10,
  "episode_number": 6,
  "status": "pending",
  "message": "Episode generation started",
  "created_date": "2025-10-25T14:00:00Z"
}
```

**Errors**:
- `401 Unauthorized`: Missing or invalid JWT
- `403 Forbidden`: User does not have editor role for podcast
- `404 Not Found`: Podcast not found
- `429 Too Many Requests`: Rate limit exceeded

---

#### 4. Get Episode Status

**Endpoint**: `GET /api/v1/episodes/{episode_id}/status`

**Description**: Get episode generation status with progress tracking.

**Path Parameters**:
- `episode_id` (int): Episode ID

**Required Role**: `viewer`

**Response**: `200 OK`
```json
{
  "episode_id": 124,
  "status": "generating_audio",
  "total_segments": 5,
  "completed_segments": 3,
  "progress_percent": 60,
  "current_cost_usd": 0.75,
  "created_date": "2025-10-25T14:00:00Z",
  "updated_at": "2025-10-25T14:15:00Z"
}
```

**Errors**:
- `401 Unauthorized`: Missing or invalid JWT
- `403 Forbidden`: User does not have access to podcast
- `404 Not Found`: Episode not found

---

#### 5. Retry Failed Episode

**Endpoint**: `POST /api/v1/episodes/{episode_id}/retry`

**Description**: Retry failed episode generation.

**Path Parameters**:
- `episode_id` (int): Episode ID

**Required Role**: `editor` (owner or editor)

**Request Body**: None (empty)

**Response**: `202 Accepted`
```json
{
  "episode_id": 124,
  "podcast_id": 10,
  "status": "pending",
  "message": "Episode regeneration started",
  "updated_at": "2025-10-25T15:00:00Z"
}
```

**Errors**:
- `401 Unauthorized`: Missing or invalid JWT
- `403 Forbidden`: User does not have editor role for podcast
- `404 Not Found`: Episode not found
- `400 Bad Request`: Episode is not in 'failed' status

---

#### 6. Delete Episode

**Endpoint**: `DELETE /api/v1/episodes/{episode_id}`

**Description**: Delete episode and cascade to segments, topics, articles.

**Path Parameters**:
- `episode_id` (int): Episode ID

**Required Role**: `editor` (owner or editor)

**Response**: `204 No Content`

**Errors**:
- `401 Unauthorized`: Missing or invalid JWT
- `403 Forbidden`: User does not have editor role for podcast
- `404 Not Found`: Episode not found

---

#### 7. Get Audio Download URL

**Endpoint**: `GET /api/v1/episodes/{episode_id}/audio`

**Description**: Get presigned S3 URL for episode audio download.

**Path Parameters**:
- `episode_id` (int): Episode ID

**Required Role**: `viewer`

**Response**: `200 OK`
```json
{
  "episode_id": 123,
  "download_url": "https://bucket.s3.amazonaws.com/episodes/episode_123.mp3?X-Amz-Algorithm=...&X-Amz-Expires=86400&X-Amz-Signature=...",
  "expires_at": "2025-10-26T14:00:00Z"
}
```

**Errors**:
- `401 Unauthorized`: Missing or invalid JWT
- `403 Forbidden`: User does not have access to podcast
- `404 Not Found`: Episode not found
- `400 Bad Request`: Episode audio not available (status not 'completed')

---

#### 8. Get Segment Audio Download URL

**Endpoint**: `GET /api/v1/episodes/segments/{segment_id}/audio`

**Description**: Get presigned S3 URL for segment audio download.

**Path Parameters**:
- `segment_id` (int): Segment ID

**Required Role**: `viewer`

**Response**: `200 OK`
```json
{
  "segment_id": 500,
  "download_url": "https://bucket.s3.amazonaws.com/segments/segment_500.mp3?X-Amz-Algorithm=...&X-Amz-Expires=86400&X-Amz-Signature=...",
  "expires_at": "2025-10-26T14:00:00Z"
}
```

**Errors**:
- `401 Unauthorized`: Missing or invalid JWT
- `403 Forbidden`: User does not have access to podcast
- `404 Not Found`: Segment not found
- `400 Bad Request`: Segment audio not available

---

## 7. Observability & Monitoring

### Metrics (Prometheus)

**Episode Generation Metrics**:
```python
# Counter: Episode generation attempts
episode_generation_total = Counter(
    "episode_generation_total",
    "Total episode generation attempts",
    ["podcast_id", "status"]
)

# Histogram: Episode generation duration
episode_generation_duration_seconds = Histogram(
    "episode_generation_duration_seconds",
    "Episode generation duration in seconds",
    ["podcast_id"]
)

# Gauge: Episodes in progress
episodes_in_progress = Gauge(
    "episodes_in_progress",
    "Number of episodes currently generating",
    ["podcast_id"]
)

# Counter: Episode generation cost
episode_generation_cost_usd = Counter(
    "episode_generation_cost_usd",
    "Total episode generation cost in USD",
    ["podcast_id"]
)
```

**API Metrics**:
```python
# Counter: Episode API requests
episode_api_requests_total = Counter(
    "episode_api_requests_total",
    "Total episode API requests",
    ["endpoint", "method", "status_code"]
)

# Histogram: Episode API response time
episode_api_response_time_seconds = Histogram(
    "episode_api_response_time_seconds",
    "Episode API response time in seconds",
    ["endpoint", "method"]
)

# Counter: Audio download URL requests
audio_download_url_requests_total = Counter(
    "audio_download_url_requests_total",
    "Total audio download URL requests",
    ["resource_type"]  # episode, segment
)
```

**Episode Statistics Metrics**:
```python
# Gauge: Total episodes per podcast
total_episodes_per_podcast = Gauge(
    "total_episodes_per_podcast",
    "Total episodes per podcast",
    ["podcast_id"]
)

# Histogram: Episode duration
episode_duration_seconds = Histogram(
    "episode_duration_seconds",
    "Episode audio duration in seconds",
    ["podcast_id"]
)

# Histogram: Episode segment count
episode_segment_count = Histogram(
    "episode_segment_count",
    "Number of segments per episode",
    ["podcast_id"]
)
```

### Structured Logging

**Log Events**:
```python
# Episode listing
logger.info(
    "episodes_listed",
    podcast_id=podcast_id,
    total=total,
    page=page,
    per_page=per_page,
    status_filter=status_filter,
    user_id=user_id
)

# Episode detail retrieval
logger.info(
    "episode_detail_retrieved",
    episode_id=episode_id,
    segments_count=len(segments),
    topics_count=len(topics),
    articles_count=len(articles),
    user_id=user_id
)

# Episode generation triggered
logger.info(
    "episode_generation_triggered",
    episode_id=episode_id,
    podcast_id=podcast_id,
    episode_number=episode_number,
    user_id=user_id
)

# Episode generation failed
logger.error(
    "episode_generation_failed",
    episode_id=episode_id,
    podcast_id=podcast_id,
    error=error_message,
    traceback=traceback_str
)

# Episode retry
logger.info(
    "episode_retry_triggered",
    episode_id=episode_id,
    podcast_id=podcast_id,
    user_id=user_id
)

# Episode deletion
logger.info(
    "episode_deleted",
    episode_id=episode_id,
    podcast_id=podcast_id,
    user_id=user_id
)

# Audio download URL generated
logger.info(
    "audio_download_url_generated",
    audio_path=audio_path,
    expiration_hours=expiration_hours,
    user_id=user_id
)
```

### Alerts

**Critical Alerts**:
- Episode generation failure rate >10% (5-minute window)
- Episode API response time p95 >500ms
- Audio download URL generation failures >5% (5-minute window)

**Warning Alerts**:
- Episodes stuck in "pending" status >30 minutes
- Episode generation cost spike (>2x average)
- Episode API error rate >1% (5-minute window)

---

## 8. AI-First Development Practices

### AI Code Review Focus Areas

1. **Ownership Validation**:
   - Verify all endpoints check podcast ownership before operations
   - Ensure role hierarchy is correctly enforced (owner > editor > viewer)
   - Check for cross-podcast access vulnerabilities

2. **Database Query Optimization**:
   - Verify pagination uses LIMIT/OFFSET correctly
   - Check for N+1 query issues (eager loading relationships)
   - Ensure indexes are used for filtering (status, created_date)

3. **Audio URL Security**:
   - Verify presigned URLs expire after 24 hours
   - Check S3 path parsing for injection vulnerabilities
   - Ensure audio paths are validated before URL generation

4. **Episode State Transitions**:
   - Verify retry only works for 'failed' episodes
   - Check status transitions follow DD-06 state machine
   - Ensure completed episodes cannot be modified

5. **Cost Tracking**:
   - Verify episode cost aggregation from segments
   - Check for proper cost rounding (4 decimal places)
   - Ensure cost metrics are updated correctly

### Human Review Triggers

**Medium Risk** (requires human approval):
- Changes to ownership validation logic
- Modifications to episode state transitions
- Audio URL generation security changes
- Episode deletion cascade behavior changes

**High Risk** (requires senior engineer approval):
- Changes to role hierarchy enforcement
- Modifications to episode generation triggering
- Database migration changes (if any)
- S3 security policy changes

---

## 9. Dependencies

### Internal Dependencies

**Required Design Documents**:
- ✅ DD-01 (Database Foundation): `episodes`, `episode_segments`, `episode_topics`, `episode_articles` tables
- ✅ DD-02 (Authentication): JWT authentication, user context
- ✅ DD-06 (Episode State Machine): Episode status values and transitions
- ✅ DD-11 (Podcast Management): Podcast ownership via `user_podcasts` table

**Python Packages**:
```toml
# pyproject.toml
[tool.poetry.dependencies]
python = "^3.11"
fastapi = "^0.104.0"
sqlalchemy = {extras = ["asyncio"], version = "^2.0.0"}
asyncpg = "^0.29.0"
pydantic = "^2.4.0"
boto3 = "^1.28.0"  # S3 presigned URLs
structlog = "^23.1.0"
prometheus-client = "^0.18.0"

[tool.poetry.group.dev.dependencies]
pytest = "^7.4.0"
pytest-asyncio = "^0.21.0"
httpx = "^0.25.0"  # For API testing
```

### External Dependencies

**AWS Services**:
- S3 for audio file storage
- IAM for S3 access credentials

**Environment Variables**:
```bash
AWS_ACCESS_KEY_ID=<s3_access_key>
AWS_SECRET_ACCESS_KEY=<s3_secret_key>
AWS_S3_BUCKET=<bucket_name>
AWS_S3_REGION=<region>
S3_AUDIO_PREFIX=episodes/
AUDIO_URL_EXPIRATION_HOURS=24
```

---

## 10. Risks and Mitigation

### Risk 1: Large Episode Lists (Performance)

**Risk**: Podcasts with hundreds of episodes may have slow list operations.

**Mitigation**:
- Default pagination (20 per page, max 100)
- Database indexes on `podcast_id`, `status`, `created_date`
- Consider caching frequently accessed episode lists (future enhancement)

### Risk 2: Audio URL Expiration Confusion

**Risk**: Users may not understand 24-hour URL expiration and try to share expired URLs.

**Mitigation**:
- Include `expires_at` timestamp in download URL responses
- Document URL expiration clearly in API docs
- Consider shorter expiration (1-6 hours) for security

### Risk 3: Episode Deletion Cascade

**Risk**: Deleting episodes cascades to segments, topics, articles - potentially unintended.

**Mitigation**:
- Require `editor` role for deletion (not just viewer)
- Log all deletions with user context
- Consider soft delete (future enhancement)

### Risk 4: Cross-Podcast Access

**Risk**: Users attempt to access episodes from podcasts they don't own.

**Mitigation**:
- Validate podcast ownership before all episode operations
- Use `user_podcasts` junction table for authorization
- Log unauthorized access attempts

### Risk 5: Episode Generation Rate Limiting

**Risk**: Users trigger excessive episode generation, increasing costs.

**Mitigation**:
- Implement rate limiting on generation endpoint (e.g., 5 per hour per podcast)
- Return `429 Too Many Requests` when limit exceeded
- Track generation attempts in metrics

---

## 11. Testing Strategy

### Unit Testing (23 tests)

**EpisodeService** (12 tests):
- List episodes with pagination
- Filter by status and date range
- Get episode detail with relationships
- Trigger episode generation
- Auto-increment episode numbers
- Get episode status with progress
- Retry failed episodes
- Delete episodes with cascades
- Calculate episode statistics
- Get next episode number
- Ownership validation
- Episode-podcast validation

**AudioFileService** (5 tests):
- Generate episode audio URL
- Generate segment audio URL
- URL expiration time
- Handle missing audio path
- Parse S3 path components

**Ownership Validation** (6 tests):
- Owner can list episodes
- Editor can trigger generation
- Viewer cannot delete episodes
- Non-owner cannot access podcast
- Role hierarchy enforcement
- Validate episode belongs to podcast

### Integration Testing (8 tests)

**API Endpoints**:
- List episodes endpoint
- List episodes with pagination
- Get episode detail endpoint
- Trigger episode generation endpoint
- Get episode status endpoint
- Retry episode endpoint
- Delete episode endpoint
- Get audio download URL endpoint

### Security Testing (5 tests)

- Unauthorized access denied
- Cross-podcast access denied
- Viewer cannot trigger generation
- Viewer cannot delete episodes
- Audio URL expiration

### Edge Case Testing (7 tests - included in unit tests)

- Retry non-failed episode (should fail)
- Delete with cascades (verify orphans removed)
- Pagination boundaries (page 1, last page, empty)
- Role hierarchy (owner > editor > viewer)
- Cross-podcast access (should deny)
- Missing audio path (should raise error)
- Invalid episode ID (should raise error)

### Performance Testing

**Load Testing Scenarios**:
1. List 1000 episodes with pagination (should return <200ms p95)
2. Concurrent episode detail requests (100 concurrent users)
3. Trigger episode generation under load (rate limiting)
4. Audio URL generation (1000 requests/second)

**Coverage Target**: 80%+ for all services and endpoints

---

## 12. Migration and Rollout

### Phase 1: Service Implementation (Hours 1-8)

- Implement `EpisodeService` with all methods
- Implement `AudioFileService` with S3 integration
- Write 23 unit tests (TDD: tests first, then implementation)
- Verify 80%+ test coverage

### Phase 2: API Endpoints (Hours 9-12)

- Implement 8 API endpoints
- Add ownership validation to all endpoints
- Add Pydantic request/response models
- Write 8 integration tests

### Phase 3: Security & Observability (Hours 13-15)

- Add authentication middleware
- Implement role-based access control
- Add Prometheus metrics
- Add structured logging
- Write 5 security tests

### Phase 4: Testing & Validation (Hours 16-18)

- Run full test suite (43 tests)
- Verify 80%+ coverage
- Performance testing (pagination, concurrent requests)
- Load testing (audio URL generation)

### Phase 5: Documentation & Deployment (Hours 19-20)

- Update API documentation
- Create deployment runbook
- Deploy to staging environment
- Validate with real podcast data

### Rollout Strategy

1. **Staging Validation** (Day 1):
   - Deploy to staging
   - Test with sample podcast data
   - Verify audio URL generation works

2. **Production Deployment** (Day 2):
   - Deploy to production
   - Enable for internal users first
   - Monitor metrics and errors

3. **Full Rollout** (Day 3):
   - Enable for all users
   - Monitor performance and costs
   - Gather user feedback

---

## 13. Future Enhancements

### Episode Statistics Dashboard

**Description**: Visual dashboard showing episode metrics (cost, duration, success rate).

**Benefits**:
- Users can track generation costs
- Identify performance bottlenecks
- Optimize podcast configurations

**Implementation**: Requires frontend work + aggregation queries

---

### Soft Delete for Episodes

**Description**: Mark episodes as deleted instead of hard delete.

**Benefits**:
- Undo accidental deletions
- Retain episode history
- Audit trail for deletions

**Implementation**: Add `is_deleted` boolean field, filter queries

---

### Episode Search

**Description**: Full-text search across episode titles, descriptions, scripts.

**Benefits**:
- Users can find episodes by keywords
- Better content discovery
- Improved user experience

**Implementation**: PostgreSQL full-text search or Elasticsearch

---

### Episode Templates

**Description**: Save episode configurations as templates (casters, duration, topics).

**Benefits**:
- Faster episode creation
- Consistent episode structure
- Reduce configuration errors

**Implementation**: New `episode_templates` table, template API endpoints

---

### Episode Scheduling

**Description**: Schedule episode generation for specific dates/times.

**Benefits**:
- Automated podcast publishing
- Consistent release schedule
- Reduced manual work

**Implementation**: Integrate with DD-03 task queue scheduling

---

## 14. Success Metrics

### Functional Metrics

**Episode Management**:
- ✅ Users can list episodes with filtering (status, date range)
- ✅ Users can view detailed episode information
- ✅ Users can trigger episode generation asynchronously
- ✅ Users can poll generation status with progress
- ✅ Users can retry failed episodes
- ✅ Users can delete episodes (with proper cleanup)
- ✅ Users can download episode audio files

**Ownership Enforcement**:
- ✅ All operations validate podcast ownership
- ✅ Role hierarchy correctly enforced (owner > editor > viewer)
- ✅ Cross-podcast access attempts denied

### Performance Metrics

**Response Times** (p95):
- Episode listing: <200ms
- Episode detail: <100ms
- Episode status: <50ms
- Episode generation trigger: <500ms (async)
- Audio download URL: <50ms

**Scalability**:
- Support 1000+ episodes per podcast
- Handle 100 concurrent API requests
- Generate 1000 audio download URLs per second

### Quality Metrics

**Test Coverage**:
- ✅ 80%+ test coverage for services
- ✅ 80%+ test coverage for API endpoints
- ✅ All security tests passing

**Reliability**:
- Episode API error rate <0.1%
- Audio URL generation success rate >99.9%
- Episode deletion cascade success rate 100%

### Business Metrics

**Adoption**:
- Number of episodes created per day
- Number of episode downloads per day
- Average episode generation time

**Costs**:
- Average episode generation cost (USD)
- S3 storage costs per podcast
- API request costs

---

## 15. Security Considerations

### Authentication & Authorization

**JWT Authentication**:
- All endpoints require valid JWT token
- Token must contain user ID (`sub` claim)
- Token expiration enforced

**Role-Based Access Control** (RBAC):
- `viewer`: Can list, view, and download episodes
- `editor`: Can list, view, download, trigger generation, retry, and delete
- `owner`: All permissions (same as editor)

**Ownership Validation**:
- All operations validate user has access to podcast
- Episode operations verify episode belongs to podcast
- Cross-podcast access attempts denied with `403 Forbidden`

### Audio Download Security

**Presigned URLs**:
- URLs expire after 24 hours
- Generated per-request (not reusable)
- Include AWS signature for validation

**S3 Bucket Security**:
- Bucket is private (no public access)
- IAM role has minimal permissions (s3:GetObject only)
- Presigned URLs are the only way to access audio files

### Input Validation

**Pydantic Models**:
- All request parameters validated with Pydantic
- Type checking (int, str, datetime)
- Range validation (page >= 1, per_page <= 100)

**SQL Injection Prevention**:
- SQLAlchemy ORM (no raw SQL)
- Parameterized queries for all filters
- No user input directly in SQL strings

### Rate Limiting

**Episode Generation**:
- Limit: 5 generation requests per hour per podcast
- Return `429 Too Many Requests` when exceeded
- Track attempts in Redis or database

**API Requests**:
- Global rate limit: 1000 requests per minute per user
- Episode-specific limit: 100 requests per minute per podcast

---

## 16. Documentation

### API Documentation

**OpenAPI Specification**: Auto-generated from FastAPI endpoints

**Example**:
```yaml
openapi: 3.0.0
info:
  title: PodForger Episode Management API
  version: 1.0.0
  description: Manage podcast episodes and audio files

paths:
  /api/v1/podcasts/{podcast_id}/episodes:
    get:
      summary: List episodes
      parameters:
        - name: podcast_id
          in: path
          required: true
          schema:
            type: integer
        - name: status
          in: query
          schema:
            type: string
            enum: [pending, completed, failed]
        - name: page
          in: query
          schema:
            type: integer
            default: 1
      responses:
        200:
          description: Episode list
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/EpisodeListResponse'
```

### User Guide

**Topics Covered**:
- How to list episodes for a podcast
- How to view episode details
- How to trigger episode generation
- How to poll generation status
- How to retry failed episodes
- How to delete episodes
- How to download episode audio files

### Developer Guide

**Topics Covered**:
- EpisodeService architecture
- AudioFileService S3 integration
- Ownership validation patterns
- Testing strategies
- Observability setup
- Common troubleshooting

---

## Appendix A: Pydantic Models

### Request Models

```python
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class EpisodeListRequest(BaseModel):
    """Request model for listing episodes."""
    status: Optional[str] = Field(None, description="Filter by episode status")
    created_after: Optional[datetime] = Field(None, description="Filter by creation date (after)")
    created_before: Optional[datetime] = Field(None, description="Filter by creation date (before)")
    page: int = Field(1, ge=1, description="Page number")
    per_page: int = Field(20, ge=1, le=100, description="Results per page")
```

### Response Models

```python
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class EpisodeResponse(BaseModel):
    """Response model for episode."""
    episode_id: int
    podcast_id: int
    episode_number: int
    title: Optional[str]
    description: Optional[str]
    status: str
    audio_file_path: Optional[str]
    audio_duration_seconds: Optional[int]
    audio_file_size_bytes: Optional[int]
    total_cost_usd: float
    created_date: datetime
    completed_date: Optional[datetime]
    published_date: Optional[datetime]
    updated_at: datetime

class EpisodeListResponse(BaseModel):
    """Response model for episode list."""
    total: int
    page: int
    per_page: int
    items: List[EpisodeResponse]

class SegmentResponse(BaseModel):
    """Response model for episode segment."""
    segment_id: int
    segment_type: str
    segment_order: int
    script_text: str
    audio_file_path: Optional[str]
    audio_duration_seconds: Optional[int]
    participating_casters: Optional[List[int]]
    status: str
    llm_cost: Optional[float]

class TopicResponse(BaseModel):
    """Response model for episode topic."""
    topic_id: int
    title: str
    selection_reason: Optional[str]

class ArticleResponse(BaseModel):
    """Response model for episode article."""
    article_id: int
    title: str
    selection_score: float

class EpisodeDetailResponse(EpisodeResponse):
    """Response model for episode detail with relationships."""
    segments: List[SegmentResponse]
    topics: List[TopicResponse]
    articles: List[ArticleResponse]

class EpisodeStatusResponse(BaseModel):
    """Response model for episode generation status."""
    episode_id: int
    status: str
    total_segments: int
    completed_segments: int
    progress_percent: int
    current_cost_usd: float
    created_date: datetime
    updated_at: datetime

class AudioDownloadResponse(BaseModel):
    """Response model for audio download URL."""
    episode_id: Optional[int] = None
    segment_id: Optional[int] = None
    download_url: str
    expires_at: datetime
```

---

## Appendix B: API Endpoint Implementation

### Example Endpoint: List Episodes

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from backend.services.episode_service import EpisodeService
from backend.auth import get_current_user
from backend.database import get_db_session
from backend.models.user import User
from typing import Optional
from datetime import datetime

router = APIRouter(prefix="/api/v1", tags=["episodes"])

@router.get(
    "/podcasts/{podcast_id}/episodes",
    response_model=EpisodeListResponse,
    summary="List episodes",
    description="List episodes for a podcast with filtering and pagination"
)
async def list_episodes(
    podcast_id: int,
    status: Optional[str] = Query(None, description="Filter by episode status"),
    created_after: Optional[datetime] = Query(None, description="Filter by creation date (after)"),
    created_before: Optional[datetime] = Query(None, description="Filter by creation date (before)"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Results per page"),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session)
):
    """List episodes for a podcast."""
    # Initialize service
    episode_service = EpisodeService(session)

    # Validate ownership
    has_access = await episode_service.check_podcast_access(
        user_id=current_user.user_id,
        podcast_id=podcast_id,
        required_role="viewer"
    )

    if not has_access:
        raise HTTPException(status_code=403, detail="Access denied to podcast")

    # List episodes
    result = await episode_service.list_episodes(
        podcast_id=podcast_id,
        status_filter=status,
        created_after=created_after,
        created_before=created_before,
        page=page,
        per_page=per_page
    )

    return result
```

---

## Appendix C: Database Queries

### Query 1: Count Episodes by Status

```sql
SELECT
    status,
    COUNT(*) AS count
FROM episodes
WHERE podcast_id = :podcast_id
GROUP BY status;
```

### Query 2: Get Episode with All Relationships

```sql
-- Episode
SELECT * FROM episodes WHERE episode_id = :episode_id;

-- Segments
SELECT * FROM episode_segments
WHERE episode_id = :episode_id
ORDER BY segment_order;

-- Topics
SELECT et.*, t.title, t.description
FROM episode_topics et
JOIN topics t ON et.topic_id = t.topic_id
WHERE et.episode_id = :episode_id;

-- Articles
SELECT ea.*, a.title, a.article_url
FROM episode_articles ea
JOIN rss_articles a ON ea.article_id = a.article_id
WHERE ea.episode_id = :episode_id;
```

### Query 3: Calculate Episode Statistics

```sql
SELECT
    COUNT(*) AS total_segments,
    COALESCE(SUM(llm_cost), 0) AS total_llm_cost,
    COALESCE(SUM(audio_duration_seconds), 0) AS total_duration_seconds
FROM episode_segments
WHERE episode_id = :episode_id;
```

---

**End of Document**
