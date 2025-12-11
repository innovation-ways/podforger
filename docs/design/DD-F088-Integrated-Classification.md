# F088 - Integrated Article Classification in Episode Generation

**Feature ID**: F088
**Version**: 1.0
**Last Updated**: 2025-12-11
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Human
**Workflow**: Workflow B - Fast Track (no contract/schema changes, internal service enhancement)

---

## AI Development Strategy References

This document follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow B - Fast Track (internal service changes, no API/schema modifications)
- **Agent Responsible**: Task Analyzer Agent (Workflow B Phase 0)
- **Contract-First Development**: N/A - No new API endpoints, internal service enhancement only
- **Expected Outputs**:
  - This design document
  - New config value in `podforger_config` table
  - Enhanced `ClassificationJobService` with content area filtering
  - Integration of classification into episode generation workflow
  - Comprehensive unit and integration tests

**Reference Documents**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow B Specification: `docs/workflows/WORKFLOW_B_FAST_TRACK.md`
- Agent Prompts: `docs/prompts/agents/`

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

F088 integrates the article classification process directly into the episode generation workflow. Currently, article classification and episode generation are independent processes that must be executed separately, which is inefficient and creates friction for users who want to generate an episode immediately after creating a podcast.

This enhancement modifies the episode generation process to automatically classify the most recent articles relevant to the podcast's content areas before selecting articles for the news segment. This ensures that:

1. Users can generate episodes immediately after podcast creation without manual classification
2. The classification process considers only articles from RSS sources linked to the podcast's content areas (currently it classifies from ALL RSS sources)
3. A configurable limit (`default_classification_limit`) controls how many articles are classified per batch
4. The independent classification job also respects this new configuration value

### Feature ID
- **ID**: F088
- **Phase**: Phase 5 (Polish)
- **Priority**: HIGH
- **Effort Estimate**: Medium (2-4 days)

### Dependencies
- **Depends On**:
  - Existing `ClassificationJobService` and `ArticleClassificationService`
  - Existing `EpisodeService` and episode generation tasks
  - `podcast_content_areas` junction table (DD-F004)
  - `content_area_rss_sources` junction table (DD-F004)
  - `podforger_config` table for configuration storage
- **Blocks**: None

### Affected Modules
- [x] Backend (Python/FastAPI)
- [ ] Frontend (Next.js/React)
- [ ] Database (PostgreSQL) - No schema changes, only seed data
- [ ] TTS Service
- [x] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Functional Requirements**: `docs/design/Future_Enhancements_Phase5_overview.md`
- **Database Schema**: `docs/db_datamodel.md` (reference only, no changes)

---

## 2. Database Changes

### Schema Changes Required
- [ ] **YES** - Database schema will be modified
- [x] **NO** - No database changes (skip to Section 3)

No schema changes required. This feature uses existing tables:
- `podforger_config` - For new configuration value (seed data only)
- `podcast_content_areas` - Junction table linking podcasts to content areas
- `content_area_rss_sources` - Junction table linking content areas to RSS sources
- `rss_articles` - Articles to be classified
- `rss_article_classifications` - Classification results

---

## 3. API Changes

### API Changes Required
- [ ] **YES** - API endpoints will be added/modified
- [x] **NO** - No API changes (skip to Section 4)

No API changes required. This feature modifies internal services only. The existing admin endpoint `POST /api/v1/admin/launch-processes/classify` will continue to work but will use the new configuration value for its default limit.

---

## 4. Seed Data / Configuration

### Seed Data Required
- [x] **YES** - Seed data or configuration needed
- [ ] **NO** - No seed data required

---

### 4.1 Seed SQL File

#### File Details
- **File Name**: `018_classification_config.sql`
- **Location**: `database/seed/`

#### Seed SQL Content
```sql
-- F088: Integrated Classification Configuration
-- Description: Configuration for article classification limits
-- Idempotent: Can be run multiple times safely

INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES
    ('classification', 'default_classification_limit', '50', 'integer',
     'Default number of articles to classify per batch. Used by both episode generation and independent classification jobs.', true),
    ('classification', 'min_relevant_articles_for_news', '3', 'integer',
     'Minimum number of relevant classified articles required to generate a news segment. If fewer articles are available after classification, episode generation fails.', true),
    ('classification', 'classification_timeout_seconds', '120', 'integer',
     'Maximum time in seconds to wait for classification batch to complete before proceeding with available articles.', true)
ON CONFLICT (module, config_key) DO UPDATE SET
    config_value = EXCLUDED.config_value,
    description = EXCLUDED.description,
    value_type = EXCLUDED.value_type;
```

#### Seed Data Testing
- [ ] Seed file is idempotent (uses ON CONFLICT)
- [ ] Seed file tested manually: `psql < database/seed/018_classification_config.sql`
- [ ] Seed file can be run multiple times without errors
- [ ] Seed data appears correctly in database

---

### 4.2 Configuration Values

| Module | Key | Value | Type | Description |
|--------|-----|-------|------|-------------|
| `classification` | `default_classification_limit` | `50` | integer | Default articles to classify per batch |
| `classification` | `min_relevant_articles_for_news` | `3` | integer | Minimum relevant articles for news segment |
| `classification` | `classification_timeout_seconds` | `120` | integer | Max wait time for classification batch |

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/services/test_classification_job_service.py`

**Test Cases Required**:

#### Test Case 1: Get Unclassified Articles With Content Area Filtering
```python
async def test_get_unclassified_articles_filters_by_podcast_content_areas():
    """Test that unclassified articles are filtered by podcast's content areas"""
    # Arrange
    # Create podcast with specific content areas
    # Create RSS sources, some linked to those content areas, some not
    # Create articles from various RSS sources

    # Act
    result = await service.get_unclassified_articles_for_podcast(podcast_id, limit=50)

    # Assert
    # Only articles from RSS sources linked to podcast's content areas are returned
    assert all(article.source_id in expected_source_ids for article in result)
```

#### Test Case 2: Classification Limit From Config
```python
async def test_get_classification_limit_from_config():
    """Test that classification limit is read from podforger_config"""
    # Arrange
    await set_config_value(db, 'classification', 'default_classification_limit', '75', 'integer')

    # Act
    limit = await service.get_classification_limit()

    # Assert
    assert limit == 75
```

#### Test Case 3: Classification Limit Default
```python
async def test_get_classification_limit_uses_default_when_not_configured():
    """Test that default limit is used when config not present"""
    # Act
    limit = await service.get_classification_limit()

    # Assert
    assert limit == 50  # Default value
```

**Test File**: `backend/tests/unit/tasks/test_episode_tasks_classification.py`

#### Test Case 4: Episode Generation Triggers Classification
```python
async def test_episode_generation_triggers_classification_when_news_enabled():
    """Test that episode generation triggers classification for news segment"""
    # Arrange
    podcast = create_podcast_with_news_segment_enabled()
    episode = create_episode(podcast_id=podcast.podcast_id)

    # Act
    await generate_episode_content_task({"episode_id": episode.episode_id})

    # Assert
    # Verify classification was called before article selection
    assert mock_classification_service.classify_batch.called
```

#### Test Case 5: Episode Generation Skips Classification When News Disabled
```python
async def test_episode_generation_skips_classification_when_news_disabled():
    """Test that episode generation skips classification when include_news=false"""
    # Arrange
    podcast = create_podcast_with_segment_mix(include_news=False)
    episode = create_episode(podcast_id=podcast.podcast_id)

    # Act
    await generate_episode_content_task({"episode_id": episode.episode_id})

    # Assert
    assert not mock_classification_service.classify_batch.called
```

#### Test Case 6: Episode Generation Fails When Insufficient Articles
```python
async def test_episode_generation_fails_when_insufficient_relevant_articles():
    """Test that episode generation fails when < min_relevant_articles available"""
    # Arrange
    # Configure min_relevant_articles_for_news = 3
    # Ensure only 2 relevant articles exist after classification

    # Act & Assert
    with pytest.raises(InsufficientArticlesError):
        await generate_episode_content_task({"episode_id": episode.episode_id})
```

#### Test Case 7: Episode Generation Proceeds With Minimum Articles
```python
async def test_episode_generation_proceeds_with_minimum_articles():
    """Test that episode generation proceeds when exactly min articles available"""
    # Arrange
    # Configure min_relevant_articles_for_news = 3
    # Ensure exactly 3 relevant articles exist

    # Act
    result = await generate_episode_content_task({"episode_id": episode.episode_id})

    # Assert
    assert result["status"] == "success"
    assert result["article_count"] >= 3
```

**Additional Unit Test Cases**:
- [ ] Test classification timeout handling
- [ ] Test error handling when LLM service fails
- [ ] Test partial classification results (some articles classified, some failed)
- [ ] Test that already-classified articles are skipped
- [ ] Test content area → RSS source → article relationship query

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/services/test_integrated_classification.py`

**Test Cases Required**:

#### Integration Test 1: Full Classification to Article Selection Flow
```python
async def test_full_classification_to_article_selection_flow():
    """Integration test: classification → article selection → episode association"""
    # Arrange
    # Create real podcast with content areas
    # Create real RSS sources linked to content areas
    # Create real articles

    # Act
    # Trigger classification
    # Then trigger article selection

    # Assert
    # Verify articles are classified and selected correctly
```

#### Integration Test 2: Episode Generation With Classification
```python
async def test_episode_generation_includes_classification_step():
    """Integration test: full episode generation including classification"""
    # This tests the complete flow in a real database environment
```

**Additional Integration Test Cases**:
- [ ] Test classification with real LLM client (mock in unit, real in integration)
- [ ] Test config service integration
- [ ] Test database transactions and rollback on failure

---

### 5.3 Frontend Tests
Not applicable - no frontend changes.

---

### 5.4 E2E Tests
Not applicable - internal service changes only.

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes (existing episode generation requires auth)
- [x] **Authorization Required**: Editor role on podcast (existing requirement)
- [x] **Input Validation**: Config values validated via ConfigService
- [ ] **Output Sanitization**: N/A (internal services only)

---

### 6.1 Input Validation

No new user inputs. Configuration values are validated by `ConfigService`:
- `default_classification_limit`: Integer, must be > 0
- `min_relevant_articles_for_news`: Integer, must be >= 1
- `classification_timeout_seconds`: Integer, must be > 0

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use SQLAlchemy ORM with parameterized statements
- [x] **Authentication**: Existing authentication maintained
- [x] **Authorization**: Existing authorization maintained
- [x] **Secrets Management**: No new secrets required

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Classification per article | < 2 seconds (LLM dependent) | Task timing |
| Article selection query | < 100ms | Query EXPLAIN |
| Full classification batch (50 articles) | < 120 seconds | Task monitoring |

---

### 7.1 Database Performance

**New Query for Content Area Filtering**:
```sql
-- Get unclassified articles for podcast's content areas
SELECT DISTINCT a.article_id
FROM rss_articles a
JOIN rss_sources rs ON a.source_id = rs.rss_id
JOIN content_area_rss_sources cars ON rs.rss_id = cars.rss_source_id
JOIN podcast_content_areas pca ON cars.content_area_id = pca.content_area_id
WHERE pca.podcast_id = :podcast_id
  AND a.content IS NOT NULL
  AND NOT EXISTS (
    SELECT 1 FROM rss_article_classifications rac
    WHERE rac.article_id = a.article_id
      AND rac.podcast_id = :podcast_id
  )
ORDER BY a.published_date DESC
LIMIT :limit;
```

**Index Usage**: This query uses existing indexes on:
- `podcast_content_areas(podcast_id)`
- `content_area_rss_sources(content_area_id)`
- `rss_articles(source_id, published_date)`
- `rss_article_classifications(article_id, podcast_id)`

**Query Optimization**:
- [x] Uses joins instead of subqueries where possible
- [x] NOT EXISTS more efficient than NOT IN for exclusion
- [x] Limited result set (configurable limit)
- [x] Ordered by published_date DESC for freshness

---

### 7.2 Timeout Handling

Classification batch processing includes timeout handling:
- Default timeout: 120 seconds (configurable)
- If timeout exceeded, proceed with articles classified so far
- Log warning about partial classification
- Episode generation continues if minimum articles available

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:

| File | Action | Purpose |
|------|--------|---------|
| `backend/app/services/classification_job_service.py` | Modify | Add content area filtering, config-based limit |
| `backend/app/tasks/episode_tasks.py` | Modify | Integrate classification before article selection |
| `backend/app/services/episode_service.py` | Modify | Add classification integration method |
| `database/seed/018_classification_config.sql` | Create | New configuration values |

---

### 8.2 ClassificationJobService Enhancement

**New Method**: `get_unclassified_articles_for_podcast`

```python
async def get_unclassified_articles_for_podcast(
    self,
    podcast_id: int,
    limit: int | None = None
) -> list[int]:
    """
    Get article IDs that haven't been classified for this podcast,
    filtered by the podcast's content areas.

    Args:
        podcast_id: Podcast ID to get unclassified articles for
        limit: Maximum number of article IDs to return (uses config default if None)

    Returns:
        List of article IDs from RSS sources linked to podcast's content areas
    """
    # Get limit from config if not provided
    if limit is None:
        limit = await self._get_classification_limit()

    # Build query with content area filtering
    query = (
        select(RSSArticle.article_id)
        .distinct()
        .join(RSSSource, RSSArticle.source_id == RSSSource.rss_id)
        .join(
            ContentAreaRSSSource,
            RSSSource.rss_id == ContentAreaRSSSource.rss_source_id
        )
        .join(
            PodcastContentArea,
            ContentAreaRSSSource.content_area_id == PodcastContentArea.content_area_id
        )
        .where(
            and_(
                PodcastContentArea.podcast_id == podcast_id,
                RSSArticle.content != None,
                ~exists(
                    select(1)
                    .where(
                        and_(
                            RSSArticleClassification.article_id == RSSArticle.article_id,
                            RSSArticleClassification.podcast_id == podcast_id
                        )
                    )
                )
            )
        )
        .order_by(RSSArticle.published_date.desc())
        .limit(limit)
    )

    result = await self.session.execute(query)
    return [row[0] for row in result]

async def _get_classification_limit(self) -> int:
    """Get classification limit from config, with default fallback."""
    from app.services.config_service import get_config_value
    return await get_config_value(
        self.session,
        'classification',
        'default_classification_limit',
        default=50
    )
```

**Modified Method**: `get_unclassified_articles` (existing)

Update to use the new config-based limit as default:

```python
async def get_unclassified_articles(
    self,
    podcast_id: int,
    limit: int | None = None
) -> list[int]:
    """
    Get article IDs that haven't been classified for this podcast.

    NOTE: This method returns articles from ALL RSS sources.
    Use get_unclassified_articles_for_podcast() for content-area-filtered results.

    Args:
        podcast_id: Podcast ID to get unclassified articles for
        limit: Maximum number of article IDs to return (uses config default if None)

    Returns:
        List of article IDs
    """
    # Get limit from config if not provided
    if limit is None:
        limit = await self._get_classification_limit()

    # ... existing implementation with config-based limit
```

---

### 8.3 EpisodeService Enhancement

**New Method**: `ensure_classified_articles`

```python
async def ensure_classified_articles(
    self,
    podcast_id: int,
    timeout_seconds: int | None = None
) -> dict:
    """
    Ensure articles are classified for the podcast before episode generation.

    This method:
    1. Gets unclassified articles from podcast's content areas
    2. Classifies them using the classification job service
    3. Returns classification results

    Args:
        podcast_id: Podcast ID
        timeout_seconds: Max time to wait for classification (uses config default if None)

    Returns:
        Dict with classification results:
        {
            "articles_classified": int,
            "articles_relevant": int,
            "articles_failed": int,
            "timeout_reached": bool
        }

    Raises:
        InsufficientArticlesError: If classification produces fewer than minimum relevant articles
    """
    from app.services.config_service import get_config_value

    # Get configuration values
    if timeout_seconds is None:
        timeout_seconds = await get_config_value(
            self.session,
            'classification',
            'classification_timeout_seconds',
            default=120
        )

    classification_limit = await get_config_value(
        self.session,
        'classification',
        'default_classification_limit',
        default=50
    )

    min_relevant = await get_config_value(
        self.session,
        'classification',
        'min_relevant_articles_for_news',
        default=3
    )

    # Get unclassified articles for this podcast's content areas
    job_service = ClassificationJobService(self.session)
    article_ids = await job_service.get_unclassified_articles_for_podcast(
        podcast_id=podcast_id,
        limit=classification_limit
    )

    if not article_ids:
        logger.info(
            "no_unclassified_articles_found",
            podcast_id=podcast_id
        )
        # Check if we have enough already-classified articles
        existing_count = await self._count_relevant_classified_articles(podcast_id)
        if existing_count < min_relevant:
            raise InsufficientArticlesError(
                f"Only {existing_count} relevant articles available, need {min_relevant}"
            )
        return {
            "articles_classified": 0,
            "articles_relevant": existing_count,
            "articles_failed": 0,
            "timeout_reached": False
        }

    # Get LLM config for classification
    llm_config = await self._get_classification_llm_config()

    # Run classification with timeout
    import asyncio
    try:
        job = await asyncio.wait_for(
            job_service.create_and_run_job(
                podcast_id=podcast_id,
                article_ids=article_ids,
                llm_config_id=llm_config.llm_config_id,
                job_type="episode_generation"
            ),
            timeout=timeout_seconds
        )
        timeout_reached = False
    except asyncio.TimeoutError:
        logger.warning(
            "classification_timeout_reached",
            podcast_id=podcast_id,
            timeout_seconds=timeout_seconds
        )
        timeout_reached = True
        # Get partial results
        job = None

    # Count total relevant articles (newly classified + existing)
    total_relevant = await self._count_relevant_classified_articles(podcast_id)

    if total_relevant < min_relevant:
        raise InsufficientArticlesError(
            f"Only {total_relevant} relevant articles available after classification, need {min_relevant}"
        )

    return {
        "articles_classified": job.articles_processed if job else 0,
        "articles_relevant": total_relevant,
        "articles_failed": job.articles_failed if job else 0,
        "timeout_reached": timeout_reached
    }

async def _count_relevant_classified_articles(self, podcast_id: int) -> int:
    """Count relevant classified articles for podcast within max_age_days."""
    cutoff_date = datetime.now(UTC) - timedelta(days=7)

    result = await self.session.execute(
        select(func.count())
        .select_from(RSSArticleClassification)
        .join(RSSArticle, RSSArticleClassification.article_id == RSSArticle.article_id)
        .where(
            and_(
                RSSArticleClassification.podcast_id == podcast_id,
                RSSArticleClassification.is_relevant == True,
                RSSArticleClassification.status == "completed",
                RSSArticle.published_date >= cutoff_date
            )
        )
    )
    return result.scalar() or 0

async def _get_classification_llm_config(self) -> LLMConfiguration:
    """Get LLM configuration for classification usage context."""
    result = await self.session.execute(
        select(LLMConfiguration)
        .where(
            and_(
                LLMConfiguration.usage_context == "classification",
                LLMConfiguration.is_active == True
            )
        )
        .order_by(LLMConfiguration.priority.asc())
        .limit(1)
    )
    config = result.scalar_one_or_none()
    if not config:
        raise ValueError("No active LLM configuration for classification")
    return config
```

---

### 8.4 Episode Tasks Enhancement

**Modified Task**: `generate_episode_content_task`

```python
@register_task("episode_generation")
async def generate_episode_content_task(payload: dict) -> None:
    """
    Background task: Generate episode content

    Enhanced Workflow (F088):
    1. Check if podcast has news segment enabled
    2. If yes, ensure articles are classified for podcast's content areas
    3. Transition to generating_content
    4. Select and associate articles
    5. Transition to generating_topics
    6. Queue topic generation task

    Payload:
        episode_id (int): Episode ID

    Raises:
        ValueError: If episode_id is missing
        InsufficientArticlesError: If not enough relevant articles
    """
    episode_id = payload.get("episode_id")
    if not episode_id:
        raise ValueError("episode_id is required in payload")

    async with async_session_maker() as session:
        service = EpisodeService(session)

        # Get episode with podcast
        result = await session.execute(
            select(Episode)
            .where(Episode.episode_id == episode_id)
            .options(selectinload(Episode.podcast))
        )
        episode = result.scalar_one_or_none()
        if not episode:
            logger.error("episode_not_found", episode_id=episode_id)
            return {"status": "error", "message": "Episode not found"}

        podcast = episode.podcast
        podcast_id = episode.podcast_id

        async with episode_context(episode_id=episode_id):
            try:
                # F088: Check if news segment is enabled
                has_news_segment = True  # Default
                if podcast.segment_mix:
                    has_news_segment = podcast.segment_mix.get("include_news", True)

                # F088: If news segment enabled, ensure articles are classified
                if has_news_segment:
                    async with track_stage(stage_name="ensure_classified_articles"):
                        classification_result = await service.ensure_classified_articles(
                            podcast_id=podcast_id
                        )

                        logger.info(
                            "classification_completed_for_episode",
                            episode_id=episode_id,
                            articles_classified=classification_result["articles_classified"],
                            articles_relevant=classification_result["articles_relevant"],
                            timeout_reached=classification_result["timeout_reached"]
                        )

                # Existing workflow continues...
                # Stage 1: Transition to generating_content
                async with track_stage(stage_name="transition_generating_content"):
                    episode = await service.transition_state(
                        episode_id=episode_id,
                        new_state=EpisodeStatus.GENERATING_CONTENT.value
                    )

                # Stage 2: Select and associate articles
                async with track_stage(stage_name="select_articles"):
                    result = await service.select_and_associate_articles(
                        episode_id=episode_id
                    )

                    logger.info(
                        "episode_articles_selected",
                        article_count=result["selected_count"]
                    )

                # ... rest of existing implementation

            except InsufficientArticlesError as e:
                logger.error(
                    "insufficient_articles_for_episode",
                    episode_id=episode_id,
                    error=str(e)
                )

                # Transition to failed state
                await service.transition_state(
                    episode_id=episode_id,
                    new_state=EpisodeStatus.FAILED.value
                )

                # Send alert
                await email_alerting.send_alert(
                    level=AlertLevel.WARNING,
                    subject="Episode Generation Failed - Insufficient Articles",
                    context=AlertContext(
                        episode_id=episode_id,
                        podcast_id=podcast_id,
                        error_message=str(e),
                        failed_stage="classification",
                    ),
                )

                return {"status": "error", "message": str(e)}

            except Exception as e:
                # ... existing error handling
```

---

### 8.5 New Exception Class

**File**: `backend/app/core/exceptions.py`

```python
class InsufficientArticlesError(Exception):
    """Raised when there are not enough relevant articles for episode generation."""
    pass
```

---

### 8.6 Sequence Diagram

```
User/Scheduler                Episode Task               EpisodeService          ClassificationJobService
     |                             |                           |                           |
     |---generate episode--------->|                           |                           |
     |                             |                           |                           |
     |                             |---has news segment?------>|                           |
     |                             |<--yes---------------------|                           |
     |                             |                           |                           |
     |                             |---ensure_classified------>|                           |
     |                             |                           |---get_unclassified_for--->|
     |                             |                           |   _podcast()              |
     |                             |                           |<--[article_ids]-----------|
     |                             |                           |                           |
     |                             |                           |---create_and_run_job----->|
     |                             |                           |   (with timeout)          |
     |                             |                           |<--classification results--|
     |                             |                           |                           |
     |                             |<--{articles_relevant: N}--|                           |
     |                             |                           |                           |
     |                             |   [if N >= min_relevant]  |                           |
     |                             |                           |                           |
     |                             |---select_articles-------->|                           |
     |                             |<--selected articles-------|                           |
     |                             |                           |                           |
     |                             |---continue workflow------>|                           |
```

---

### 8.7 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle:

**Step 1: RED - Write Failing Tests**
1. Write unit tests for `get_unclassified_articles_for_podcast`
2. Write unit tests for `ensure_classified_articles`
3. Write unit tests for modified `generate_episode_content_task`
4. Run tests - all should FAIL

**Step 2: GREEN - Minimal Implementation**
1. Implement `get_unclassified_articles_for_podcast` in ClassificationJobService
2. Implement `ensure_classified_articles` in EpisodeService
3. Modify `generate_episode_content_task` to call classification
4. Run tests - all should PASS

**Step 3: REFACTOR - Improve Code**
1. Add proper logging
2. Add metrics tracking
3. Add Langfuse tracing
4. Ensure error handling is comprehensive
5. Run tests - still PASS

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [ ] Classification integration causes episode generation failures
- [ ] Performance degradation (classification adding >2 minutes to episode generation)
- [ ] LLM costs unexpectedly high

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin main
```

**Step 2: Remove Config Values (Optional)**
```sql
-- Only if config values cause issues
DELETE FROM podforger_config
WHERE module = 'classification'
  AND config_key IN (
    'default_classification_limit',
    'min_relevant_articles_for_news',
    'classification_timeout_seconds'
  );
```

**Step 3: Verify Application**
```bash
# Check application health
curl http://localhost:8000/health

# Test episode generation works without classification
pytest tests/integration/services/test_episode_service.py -v
```

---

### 9.2 Feature Flag (Optional)

If needed, add a feature flag to disable integrated classification:

```sql
INSERT INTO podforger_config (module, config_key, config_value, value_type, description)
VALUES ('classification', 'integrated_classification_enabled', 'true', 'boolean',
        'Enable/disable integrated classification in episode generation')
ON CONFLICT (module, config_key) DO UPDATE SET config_value = EXCLUDED.config_value;
```

---

## 10. Acceptance Criteria

### Functional Criteria
- [x] Episode generation automatically classifies articles when news segment is enabled
- [x] Classification only processes articles from podcast's content areas
- [x] Classification respects configurable limit (`default_classification_limit`)
- [x] Episode generation fails gracefully when insufficient relevant articles
- [x] Episode generation proceeds when minimum relevant articles available (≥3)
- [x] Independent classification job also uses config-based limit
- [x] Classification timeout prevents infinite waits

### Technical Criteria
- [x] No database schema changes required
- [x] Configuration values seeded in `podforger_config`
- [x] Query uses existing indexes efficiently
- [x] Proper error handling for all failure scenarios
- [x] Comprehensive logging for debugging

### Testing Criteria
- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] Test coverage ≥ 85%
- [ ] Manual testing completed (generate episode for new podcast)

---

## 11. Definition of Done

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85%
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation ✅
- [x] This design document complete
- [ ] Code comments added for complex logic
- [ ] Docstrings added for all new functions

### Database ✅
- [x] No schema changes (N/A)
- [ ] Seed data created and tested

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

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F088-backend-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F088-review-prompt.md`
- **Agent Launch**: `docs/prompts/F088-agent-launch.md`
- **Implementation Report**: `docs/reports/F088-implementation-report.md` (to be generated)
- **Code Review Report**: `docs/reports/F088-code-review-report.md` (to be generated)

### Related Features
- **Related**: F004 (Podcast Wizard - introduced content areas)
- **Related**: Existing classification system
- **Related**: Episode generation workflow

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F088-integrated-classification`
- **Git Commits**: TBD

---

**Document End**
