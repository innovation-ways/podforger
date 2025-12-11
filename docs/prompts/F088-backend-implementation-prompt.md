# Implementation Prompt: F088 - Integrated Article Classification

**Feature ID**: F088
**Design Document**: `docs/design/DD-F088-Integrated-Classification.md`
**Target Agent**: AI Developer Agent (Backend)
**Created**: 2025-12-11
**Workflow**: Workflow B - Phase 2 (Implementation)

---

## Mission

You are an **AI Developer Agent** tasked with implementing **F088 - Integrated Article Classification in Episode Generation** for PodForger.

This feature integrates the article classification process directly into the episode generation workflow, allowing users to generate episodes immediately after creating a podcast without waiting for manual classification.

---

## Required Reading

**MANDATORY - Read these documents completely before starting:**

1. **Design Document**: `docs/design/DD-F088-Integrated-Classification.md` - Complete technical specification
2. **CLAUDE.md** - PodForger coding guidelines
3. **docs/AI_DEVELOPMENT_GUIDELINE.md** - Quality standards and TDD requirements

**Reference Files (for understanding existing code):**

4. `backend/app/services/classification_job_service.py` - Existing classification service
5. `backend/app/services/episode_service.py` - Existing episode service
6. `backend/app/tasks/episode_tasks.py` - Episode generation tasks
7. `backend/app/models/content_area.py` - Content area and junction table models
8. `backend/app/services/config_service.py` - Configuration service

---

## Implementation Scope

### Files to Create

| File | Purpose |
|------|---------|
| `database/seed/018_classification_config.sql` | Configuration values for classification |
| `backend/tests/unit/services/test_classification_job_service_f088.py` | Unit tests for new methods |
| `backend/tests/unit/tasks/test_episode_tasks_classification.py` | Unit tests for task modification |
| `backend/tests/integration/services/test_integrated_classification.py` | Integration tests |

### Files to Modify

| File | Changes |
|------|---------|
| `backend/app/services/classification_job_service.py` | Add `get_unclassified_articles_for_podcast()`, modify `get_unclassified_articles()` |
| `backend/app/services/episode_service.py` | Add `ensure_classified_articles()` and helper methods |
| `backend/app/tasks/episode_tasks.py` | Modify `generate_episode_content_task` to call classification |
| `backend/app/core/exceptions.py` | Add `InsufficientArticlesError` exception |

---

## TDD Implementation (MANDATORY)

You **MUST** follow the RED-GREEN-REFACTOR cycle. Write tests FIRST, then implementation.

### Phase 1: RED - Write Failing Tests

#### 1.1 Unit Tests for ClassificationJobService

**File**: `backend/tests/unit/services/test_classification_job_service_f088.py`

```python
"""
Unit tests for F088 - ClassificationJobService enhancements.

Tests content area filtering and config-based limits.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, UTC

from app.services.classification_job_service import ClassificationJobService


class TestGetUnclassifiedArticlesForPodcast:
    """Tests for get_unclassified_articles_for_podcast method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock async session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service with mock session."""
        return ClassificationJobService(mock_session)

    @pytest.mark.asyncio
    async def test_filters_by_podcast_content_areas(self, service, mock_session):
        """Test that articles are filtered by podcast's content areas."""
        # Arrange
        podcast_id = 1
        expected_article_ids = [10, 20, 30]

        # Mock the query result
        mock_result = MagicMock()
        mock_result.__iter__ = lambda self: iter([(10,), (20,), (30,)])
        mock_session.execute.return_value = mock_result

        # Mock config service
        with patch('app.services.classification_job_service.get_config_value') as mock_config:
            mock_config.return_value = 50

            # Act
            result = await service.get_unclassified_articles_for_podcast(podcast_id)

        # Assert
        assert result == expected_article_ids
        # Verify the query was executed (check SQL contains expected joins)
        call_args = mock_session.execute.call_args
        # The query should join through content_area_rss_sources and podcast_content_areas

    @pytest.mark.asyncio
    async def test_uses_config_limit_when_not_provided(self, service, mock_session):
        """Test that config limit is used when limit not provided."""
        # Arrange
        podcast_id = 1
        config_limit = 75

        mock_result = MagicMock()
        mock_result.__iter__ = lambda self: iter([])
        mock_session.execute.return_value = mock_result

        with patch('app.services.classification_job_service.get_config_value') as mock_config:
            mock_config.return_value = config_limit

            # Act
            await service.get_unclassified_articles_for_podcast(podcast_id)

        # Assert
        mock_config.assert_called_once_with(
            mock_session,
            'classification',
            'default_classification_limit',
            default=50
        )

    @pytest.mark.asyncio
    async def test_uses_provided_limit_over_config(self, service, mock_session):
        """Test that provided limit overrides config limit."""
        # Arrange
        podcast_id = 1
        provided_limit = 25

        mock_result = MagicMock()
        mock_result.__iter__ = lambda self: iter([])
        mock_session.execute.return_value = mock_result

        with patch('app.services.classification_job_service.get_config_value') as mock_config:
            # Act
            await service.get_unclassified_articles_for_podcast(podcast_id, limit=provided_limit)

        # Assert - config should not be called when limit is provided
        mock_config.assert_not_called()

    @pytest.mark.asyncio
    async def test_returns_empty_list_when_no_articles(self, service, mock_session):
        """Test that empty list is returned when no unclassified articles."""
        # Arrange
        mock_result = MagicMock()
        mock_result.__iter__ = lambda self: iter([])
        mock_session.execute.return_value = mock_result

        with patch('app.services.classification_job_service.get_config_value') as mock_config:
            mock_config.return_value = 50

            # Act
            result = await service.get_unclassified_articles_for_podcast(1)

        # Assert
        assert result == []

    @pytest.mark.asyncio
    async def test_excludes_already_classified_articles(self, service, mock_session):
        """Test that already classified articles are excluded."""
        # This test verifies the NOT EXISTS clause in the query
        # The actual SQL verification should happen in integration tests
        pass  # Implement with mock verification


class TestGetClassificationLimit:
    """Tests for _get_classification_limit helper method."""

    @pytest.fixture
    def mock_session(self):
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        return ClassificationJobService(mock_session)

    @pytest.mark.asyncio
    async def test_returns_config_value(self, service, mock_session):
        """Test that config value is returned."""
        with patch('app.services.classification_job_service.get_config_value') as mock_config:
            mock_config.return_value = 75

            result = await service._get_classification_limit()

        assert result == 75

    @pytest.mark.asyncio
    async def test_returns_default_when_config_missing(self, service, mock_session):
        """Test that default 50 is returned when config missing."""
        with patch('app.services.classification_job_service.get_config_value') as mock_config:
            mock_config.return_value = 50  # Default value

            result = await service._get_classification_limit()

        assert result == 50
```

#### 1.2 Unit Tests for EpisodeService

**File**: `backend/tests/unit/services/test_episode_service_f088.py`

```python
"""
Unit tests for F088 - EpisodeService classification integration.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import asyncio

from app.services.episode_service import EpisodeService
from app.core.exceptions import InsufficientArticlesError


class TestEnsureClassifiedArticles:
    """Tests for ensure_classified_articles method."""

    @pytest.fixture
    def mock_session(self):
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        return EpisodeService(mock_session)

    @pytest.mark.asyncio
    async def test_triggers_classification_for_unclassified_articles(self, service, mock_session):
        """Test that classification is triggered for unclassified articles."""
        # Arrange
        podcast_id = 1
        unclassified_ids = [10, 20, 30, 40, 50]

        mock_job = MagicMock()
        mock_job.articles_processed = 5
        mock_job.articles_failed = 0

        with patch.object(service, '_get_classification_llm_config') as mock_llm_config, \
             patch('app.services.episode_service.ClassificationJobService') as MockJobService, \
             patch('app.services.episode_service.get_config_value') as mock_config, \
             patch.object(service, '_count_relevant_classified_articles') as mock_count:

            mock_llm_config.return_value = MagicMock(llm_config_id=1)
            mock_job_service = AsyncMock()
            mock_job_service.get_unclassified_articles_for_podcast.return_value = unclassified_ids
            mock_job_service.create_and_run_job.return_value = mock_job
            MockJobService.return_value = mock_job_service
            mock_config.side_effect = [120, 50, 3]  # timeout, limit, min_relevant
            mock_count.return_value = 5

            # Act
            result = await service.ensure_classified_articles(podcast_id)

        # Assert
        assert result["articles_classified"] == 5
        mock_job_service.create_and_run_job.assert_called_once()

    @pytest.mark.asyncio
    async def test_raises_error_when_insufficient_articles(self, service, mock_session):
        """Test that InsufficientArticlesError is raised when not enough articles."""
        # Arrange
        podcast_id = 1

        with patch.object(service, '_get_classification_llm_config') as mock_llm_config, \
             patch('app.services.episode_service.ClassificationJobService') as MockJobService, \
             patch('app.services.episode_service.get_config_value') as mock_config, \
             patch.object(service, '_count_relevant_classified_articles') as mock_count:

            mock_llm_config.return_value = MagicMock(llm_config_id=1)
            mock_job_service = AsyncMock()
            mock_job_service.get_unclassified_articles_for_podcast.return_value = [10, 20]
            mock_job_service.create_and_run_job.return_value = MagicMock(
                articles_processed=2,
                articles_failed=0
            )
            MockJobService.return_value = mock_job_service
            mock_config.side_effect = [120, 50, 3]  # min_relevant = 3
            mock_count.return_value = 2  # Only 2 relevant articles

            # Act & Assert
            with pytest.raises(InsufficientArticlesError):
                await service.ensure_classified_articles(podcast_id)

    @pytest.mark.asyncio
    async def test_succeeds_when_no_unclassified_but_enough_existing(self, service, mock_session):
        """Test success when no new articles but enough existing classified articles."""
        # Arrange
        podcast_id = 1

        with patch('app.services.episode_service.ClassificationJobService') as MockJobService, \
             patch('app.services.episode_service.get_config_value') as mock_config, \
             patch.object(service, '_count_relevant_classified_articles') as mock_count:

            mock_job_service = AsyncMock()
            mock_job_service.get_unclassified_articles_for_podcast.return_value = []  # No unclassified
            MockJobService.return_value = mock_job_service
            mock_config.side_effect = [120, 50, 3]
            mock_count.return_value = 10  # Plenty of existing articles

            # Act
            result = await service.ensure_classified_articles(podcast_id)

        # Assert
        assert result["articles_classified"] == 0
        assert result["articles_relevant"] == 10

    @pytest.mark.asyncio
    async def test_handles_classification_timeout(self, service, mock_session):
        """Test that timeout is handled gracefully."""
        # Arrange
        podcast_id = 1

        async def slow_classification(*args, **kwargs):
            await asyncio.sleep(5)  # Simulate slow classification
            return MagicMock(articles_processed=50)

        with patch.object(service, '_get_classification_llm_config') as mock_llm_config, \
             patch('app.services.episode_service.ClassificationJobService') as MockJobService, \
             patch('app.services.episode_service.get_config_value') as mock_config, \
             patch.object(service, '_count_relevant_classified_articles') as mock_count:

            mock_llm_config.return_value = MagicMock(llm_config_id=1)
            mock_job_service = AsyncMock()
            mock_job_service.get_unclassified_articles_for_podcast.return_value = [1, 2, 3]
            mock_job_service.create_and_run_job = slow_classification
            MockJobService.return_value = mock_job_service
            mock_config.side_effect = [1, 50, 3]  # 1 second timeout
            mock_count.return_value = 5

            # Act
            result = await service.ensure_classified_articles(podcast_id)

        # Assert
        assert result["timeout_reached"] == True
        assert result["articles_relevant"] == 5  # Falls back to count


class TestCountRelevantClassifiedArticles:
    """Tests for _count_relevant_classified_articles helper."""

    @pytest.fixture
    def mock_session(self):
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        return EpisodeService(mock_session)

    @pytest.mark.asyncio
    async def test_counts_relevant_articles(self, service, mock_session):
        """Test that relevant articles are counted correctly."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar.return_value = 15
        mock_session.execute.return_value = mock_result

        # Act
        count = await service._count_relevant_classified_articles(podcast_id=1)

        # Assert
        assert count == 15

    @pytest.mark.asyncio
    async def test_returns_zero_when_no_articles(self, service, mock_session):
        """Test that zero is returned when no relevant articles."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar.return_value = None
        mock_session.execute.return_value = mock_result

        # Act
        count = await service._count_relevant_classified_articles(podcast_id=1)

        # Assert
        assert count == 0
```

#### 1.3 Unit Tests for Episode Tasks

**File**: `backend/tests/unit/tasks/test_episode_tasks_f088.py`

```python
"""
Unit tests for F088 - Episode task classification integration.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.tasks.episode_tasks import generate_episode_content_task
from app.core.exceptions import InsufficientArticlesError


class TestGenerateEpisodeContentTaskClassification:
    """Tests for classification integration in generate_episode_content_task."""

    @pytest.mark.asyncio
    async def test_triggers_classification_when_news_enabled(self):
        """Test that classification is triggered when include_news is True."""
        # Arrange
        payload = {"episode_id": 1}

        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.podcast_id = 1
        mock_episode.podcast = MagicMock()
        mock_episode.podcast.segment_mix = {"include_news": True}
        mock_episode.podcast.title = "Test Podcast"

        with patch('app.tasks.episode_tasks.async_session_maker') as mock_session_maker, \
             patch('app.tasks.episode_tasks.EpisodeService') as MockService, \
             patch('app.tasks.episode_tasks.episode_context') as mock_context, \
             patch('app.tasks.episode_tasks.track_stage') as mock_stage:

            mock_session = AsyncMock()
            mock_session_maker.return_value.__aenter__.return_value = mock_session

            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = mock_episode
            mock_session.execute.return_value = mock_result

            mock_service = AsyncMock()
            mock_service.ensure_classified_articles.return_value = {
                "articles_classified": 10,
                "articles_relevant": 15,
                "articles_failed": 0,
                "timeout_reached": False
            }
            mock_service.transition_state.return_value = mock_episode
            mock_service.select_and_associate_articles.return_value = {"selected_count": 5}
            MockService.return_value = mock_service

            mock_context.return_value.__aenter__.return_value = None
            mock_context.return_value.__aexit__.return_value = None
            mock_stage.return_value.__aenter__.return_value = None
            mock_stage.return_value.__aexit__.return_value = None

            # Act
            await generate_episode_content_task(payload)

        # Assert
        mock_service.ensure_classified_articles.assert_called_once_with(podcast_id=1)

    @pytest.mark.asyncio
    async def test_skips_classification_when_news_disabled(self):
        """Test that classification is skipped when include_news is False."""
        # Arrange
        payload = {"episode_id": 1}

        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.podcast_id = 1
        mock_episode.podcast = MagicMock()
        mock_episode.podcast.segment_mix = {"include_news": False}

        with patch('app.tasks.episode_tasks.async_session_maker') as mock_session_maker, \
             patch('app.tasks.episode_tasks.EpisodeService') as MockService, \
             patch('app.tasks.episode_tasks.episode_context') as mock_context, \
             patch('app.tasks.episode_tasks.track_stage') as mock_stage:

            mock_session = AsyncMock()
            mock_session_maker.return_value.__aenter__.return_value = mock_session

            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = mock_episode
            mock_session.execute.return_value = mock_result

            mock_service = AsyncMock()
            mock_service.transition_state.return_value = mock_episode
            mock_service.select_and_associate_articles.return_value = {"selected_count": 5}
            MockService.return_value = mock_service

            mock_context.return_value.__aenter__.return_value = None
            mock_context.return_value.__aexit__.return_value = None
            mock_stage.return_value.__aenter__.return_value = None
            mock_stage.return_value.__aexit__.return_value = None

            # Act
            await generate_episode_content_task(payload)

        # Assert
        mock_service.ensure_classified_articles.assert_not_called()

    @pytest.mark.asyncio
    async def test_handles_insufficient_articles_error(self):
        """Test that InsufficientArticlesError is handled correctly."""
        # Arrange
        payload = {"episode_id": 1}

        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.podcast_id = 1
        mock_episode.podcast = MagicMock()
        mock_episode.podcast.segment_mix = {"include_news": True}
        mock_episode.podcast.title = "Test Podcast"

        with patch('app.tasks.episode_tasks.async_session_maker') as mock_session_maker, \
             patch('app.tasks.episode_tasks.EpisodeService') as MockService, \
             patch('app.tasks.episode_tasks.episode_context') as mock_context, \
             patch('app.tasks.episode_tasks.track_stage') as mock_stage, \
             patch('app.tasks.episode_tasks.email_alerting') as mock_alerting:

            mock_session = AsyncMock()
            mock_session_maker.return_value.__aenter__.return_value = mock_session

            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = mock_episode
            mock_session.execute.return_value = mock_result

            mock_service = AsyncMock()
            mock_service.ensure_classified_articles.side_effect = InsufficientArticlesError(
                "Only 2 articles available, need 3"
            )
            mock_service.transition_state.return_value = mock_episode
            MockService.return_value = mock_service

            mock_context.return_value.__aenter__.return_value = None
            mock_context.return_value.__aexit__.return_value = None
            mock_stage.return_value.__aenter__.return_value = None
            mock_stage.return_value.__aexit__.return_value = None

            # Act
            result = await generate_episode_content_task(payload)

        # Assert
        assert result["status"] == "error"
        mock_alerting.send_alert.assert_called_once()

    @pytest.mark.asyncio
    async def test_defaults_to_news_enabled_when_segment_mix_none(self):
        """Test that news is enabled by default when segment_mix is None."""
        # Arrange
        payload = {"episode_id": 1}

        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.podcast_id = 1
        mock_episode.podcast = MagicMock()
        mock_episode.podcast.segment_mix = None  # No segment_mix configured

        with patch('app.tasks.episode_tasks.async_session_maker') as mock_session_maker, \
             patch('app.tasks.episode_tasks.EpisodeService') as MockService, \
             patch('app.tasks.episode_tasks.episode_context') as mock_context, \
             patch('app.tasks.episode_tasks.track_stage') as mock_stage:

            mock_session = AsyncMock()
            mock_session_maker.return_value.__aenter__.return_value = mock_session

            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = mock_episode
            mock_session.execute.return_value = mock_result

            mock_service = AsyncMock()
            mock_service.ensure_classified_articles.return_value = {
                "articles_classified": 10,
                "articles_relevant": 15,
                "articles_failed": 0,
                "timeout_reached": False
            }
            mock_service.transition_state.return_value = mock_episode
            mock_service.select_and_associate_articles.return_value = {"selected_count": 5}
            MockService.return_value = mock_service

            mock_context.return_value.__aenter__.return_value = None
            mock_context.return_value.__aexit__.return_value = None
            mock_stage.return_value.__aenter__.return_value = None
            mock_stage.return_value.__aexit__.return_value = None

            # Act
            await generate_episode_content_task(payload)

        # Assert - Classification should be called (default to news enabled)
        mock_service.ensure_classified_articles.assert_called_once()
```

**Run Tests First (RED Phase)**:
```bash
# All tests should FAIL initially
pytest backend/tests/unit/services/test_classification_job_service_f088.py -v
pytest backend/tests/unit/services/test_episode_service_f088.py -v
pytest backend/tests/unit/tasks/test_episode_tasks_f088.py -v
```

---

### Phase 2: GREEN - Minimal Implementation

#### 2.1 Create Seed Data File

**File**: `database/seed/018_classification_config.sql`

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

#### 2.2 Add Exception Class

**File**: `backend/app/core/exceptions.py` (add to existing file)

```python
class InsufficientArticlesError(Exception):
    """Raised when there are not enough relevant articles for episode generation."""
    pass
```

#### 2.3 Modify ClassificationJobService

**File**: `backend/app/services/classification_job_service.py`

Add the following methods:

```python
# Add imports at top of file
from app.models.content_area import ContentAreaRSSSource, PodcastContentArea
from app.services.config_service import get_config_value

# Add new methods to ClassificationJobService class

async def get_unclassified_articles_for_podcast(
    self,
    podcast_id: int,
    limit: int | None = None
) -> list[int]:
    """
    Get article IDs that haven't been classified for this podcast,
    filtered by the podcast's content areas.

    F088: This method ensures classification only considers articles
    from RSS sources linked to the podcast's content areas.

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
    # Join chain: RSSArticle -> RSSSource -> ContentAreaRSSSource -> PodcastContentArea
    from sqlalchemy import and_, exists, not_, select
    from app.models.rss import RSSArticle, RSSSource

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
                RSSArticle.content != None,  # noqa: E711
                not_(
                    exists(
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
        )
        .order_by(RSSArticle.published_date.desc())
        .limit(limit)
    )

    result = await self.session.execute(query)
    article_ids = [row[0] for row in result]

    logger.info(
        "unclassified_articles_for_podcast_retrieved",
        podcast_id=podcast_id,
        article_count=len(article_ids),
        limit=limit
    )

    return article_ids

async def _get_classification_limit(self) -> int:
    """
    Get classification limit from config, with default fallback.

    F088: Reads from podforger_config table.

    Returns:
        Classification limit as integer (default: 50)
    """
    return await get_config_value(
        self.session,
        'classification',
        'default_classification_limit',
        default=50
    )
```

Also modify the existing `get_unclassified_articles` method to use config:

```python
async def get_unclassified_articles(
    self, podcast_id: int, limit: int | None = None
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
    # F088: Get limit from config if not provided
    if limit is None:
        limit = await self._get_classification_limit()

    # Get all article IDs with content
    all_articles = await self.session.execute(
        select(RSSArticle.article_id)
        .where(RSSArticle.content != None)  # noqa: E711
        .order_by(RSSArticle.published_date.desc())
        .limit(limit * 2)  # Fetch extra to account for already classified
    )
    all_article_ids = [row[0] for row in all_articles]

    # Get already classified article IDs
    classified = await self.session.execute(
        select(RSSArticleClassification.article_id).where(
            RSSArticleClassification.podcast_id == podcast_id
        )
    )
    classified_ids = {row[0] for row in classified}

    # Return unclassified
    unclassified = [aid for aid in all_article_ids if aid not in classified_ids]
    return unclassified[:limit]
```

#### 2.4 Modify EpisodeService

**File**: `backend/app/services/episode_service.py`

Add the following imports and methods:

```python
# Add imports at top
import asyncio
from datetime import timedelta
from sqlalchemy import func
from app.core.exceptions import InsufficientArticlesError
from app.services.config_service import get_config_value
from app.models.llm import LLMConfiguration

# Add methods to EpisodeService class

async def ensure_classified_articles(
    self,
    podcast_id: int,
    timeout_seconds: int | None = None
) -> dict:
    """
    Ensure articles are classified for the podcast before episode generation.

    F088: This method integrates classification into the episode generation workflow.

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
    from app.services.classification_job_service import ClassificationJobService

    # Get configuration values
    if timeout_seconds is None:
        timeout_seconds = await get_config_value(
            self.session,
            'classification',
            'classification_timeout_seconds',
            default=120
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
        podcast_id=podcast_id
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
    job = None
    timeout_reached = False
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
    except asyncio.TimeoutError:
        logger.warning(
            "classification_timeout_reached",
            podcast_id=podcast_id,
            timeout_seconds=timeout_seconds,
            articles_attempted=len(article_ids)
        )
        timeout_reached = True

    # Count total relevant articles (newly classified + existing)
    total_relevant = await self._count_relevant_classified_articles(podcast_id)

    if total_relevant < min_relevant:
        raise InsufficientArticlesError(
            f"Only {total_relevant} relevant articles available after classification, need {min_relevant}"
        )

    logger.info(
        "classification_completed_for_episode_generation",
        podcast_id=podcast_id,
        articles_classified=job.articles_processed if job else 0,
        articles_relevant=total_relevant,
        articles_failed=job.articles_failed if job else 0,
        timeout_reached=timeout_reached
    )

    return {
        "articles_classified": job.articles_processed if job else 0,
        "articles_relevant": total_relevant,
        "articles_failed": job.articles_failed if job else 0,
        "timeout_reached": timeout_reached
    }

async def _count_relevant_classified_articles(self, podcast_id: int) -> int:
    """
    Count relevant classified articles for podcast within max_age_days.

    Args:
        podcast_id: Podcast ID

    Returns:
        Count of relevant classified articles
    """
    from datetime import datetime, UTC
    from app.models.classification import RSSArticleClassification
    from app.models.rss import RSSArticle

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
    """
    Get LLM configuration for classification usage context.

    Returns:
        LLMConfiguration for classification

    Raises:
        ValueError: If no active classification LLM config found
    """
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

#### 2.5 Modify Episode Tasks

**File**: `backend/app/tasks/episode_tasks.py`

Modify the `generate_episode_content_task` function. Add the classification step after getting the episode:

```python
# Add import at top
from app.core.exceptions import InsufficientArticlesError

# Modify the generate_episode_content_task function
# Insert the following block after getting the episode and before the existing workflow

# F088: Check if news segment is enabled and ensure articles are classified
has_news_segment = True  # Default to True
if podcast.segment_mix:
    has_news_segment = podcast.segment_mix.get("include_news", True)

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

# Add exception handler for InsufficientArticlesError
except InsufficientArticlesError as e:
    logger.error(
        "insufficient_articles_for_episode",
        episode_id=episode_id,
        podcast_id=podcast_id,
        error=str(e)
    )

    # Transition to failed state
    try:
        await service.transition_state(
            episode_id=episode_id,
            new_state=EpisodeStatus.FAILED.value
        )
    except Exception:
        pass

    # Send alert
    await email_alerting.send_alert(
        level=AlertLevel.WARNING,
        subject="Episode Generation Failed - Insufficient Articles",
        context=AlertContext(
            episode_id=episode_id,
            podcast_id=podcast_id,
            podcast_title=podcast_title,
            error_message=str(e),
            failed_stage="classification",
        ),
    )

    return {"status": "error", "message": str(e)}
```

**Run Tests (GREEN Phase)**:
```bash
# All tests should now PASS
pytest backend/tests/unit/services/test_classification_job_service_f088.py -v
pytest backend/tests/unit/services/test_episode_service_f088.py -v
pytest backend/tests/unit/tasks/test_episode_tasks_f088.py -v
```

---

### Phase 3: REFACTOR - Improve Code Quality

1. **Add comprehensive logging** at each step
2. **Add metrics tracking** for classification timing
3. **Add Langfuse tracing** for classification in episode generation
4. **Ensure proper error messages** are user-friendly
5. **Add type hints** to all new methods
6. **Add docstrings** following Google style

---

## Integration Tests

**File**: `backend/tests/integration/services/test_integrated_classification.py`

```python
"""
Integration tests for F088 - Integrated classification.

These tests use real database connections to verify the full workflow.
"""

import pytest
from datetime import datetime, UTC, timedelta

from app.services.classification_job_service import ClassificationJobService
from app.services.episode_service import EpisodeService
from app.models.rss import RSSArticle, RSSSource
from app.models.content_area import ContentArea, ContentAreaRSSSource, PodcastContentArea
from app.models.podcast import Podcast


@pytest.mark.integration
class TestContentAreaFilteredClassification:
    """Integration tests for content area filtering."""

    @pytest.mark.asyncio
    async def test_get_unclassified_articles_filters_by_content_area(
        self,
        db_session,
        test_user,
        test_content_area,
        test_rss_source,
        test_articles
    ):
        """
        Integration test: Verify articles are filtered by podcast's content areas.
        """
        # Arrange
        # Create podcast linked to content area
        podcast = Podcast(
            user_id=test_user.user_id,
            title="Test Podcast",
            language_code="en",
            target_duration_minutes=15
        )
        db_session.add(podcast)
        await db_session.commit()
        await db_session.refresh(podcast)

        # Link podcast to content area
        pca = PodcastContentArea(
            podcast_id=podcast.podcast_id,
            content_area_id=test_content_area.content_area_id
        )
        db_session.add(pca)

        # Link content area to RSS source
        cars = ContentAreaRSSSource(
            content_area_id=test_content_area.content_area_id,
            rss_source_id=test_rss_source.rss_id
        )
        db_session.add(cars)
        await db_session.commit()

        # Create service
        service = ClassificationJobService(db_session)

        # Act
        article_ids = await service.get_unclassified_articles_for_podcast(
            podcast_id=podcast.podcast_id,
            limit=50
        )

        # Assert
        # Only articles from test_rss_source should be returned
        for article_id in article_ids:
            article = await db_session.get(RSSArticle, article_id)
            assert article.source_id == test_rss_source.rss_id


@pytest.mark.integration
class TestEpisodeGenerationWithClassification:
    """Integration tests for full episode generation with classification."""

    @pytest.mark.asyncio
    async def test_ensure_classified_articles_success(
        self,
        db_session,
        test_podcast_with_content_areas,
        test_articles_for_podcast,
        mock_llm_client
    ):
        """
        Integration test: Full classification flow in episode generation.
        """
        # Arrange
        service = EpisodeService(db_session)
        podcast_id = test_podcast_with_content_areas.podcast_id

        # Act
        result = await service.ensure_classified_articles(podcast_id)

        # Assert
        assert result["articles_classified"] > 0
        assert result["articles_relevant"] >= 3
        assert result["timeout_reached"] == False
```

---

## Verification Commands

After implementation, run these commands:

```bash
# Run all F088 tests
pytest backend/tests/unit/services/test_classification_job_service_f088.py -v
pytest backend/tests/unit/services/test_episode_service_f088.py -v
pytest backend/tests/unit/tasks/test_episode_tasks_f088.py -v
pytest backend/tests/integration/services/test_integrated_classification.py -v

# Check coverage
pytest --cov=backend/app/services/classification_job_service \
       --cov=backend/app/services/episode_service \
       --cov=backend/app/tasks/episode_tasks \
       --cov-report=term-missing

# Linting
ruff check backend/app/services/classification_job_service.py
ruff check backend/app/services/episode_service.py
ruff check backend/app/tasks/episode_tasks.py

# Type checking
mypy backend/app/services/classification_job_service.py
mypy backend/app/services/episode_service.py
mypy backend/app/tasks/episode_tasks.py

# Security scan
bandit -r backend/app/services/classification_job_service.py
bandit -r backend/app/services/episode_service.py
bandit -r backend/app/tasks/episode_tasks.py

# Apply seed data
psql -d podforger < database/seed/018_classification_config.sql
```

---

## Success Criteria

Your implementation is successful if:

- [ ] All unit tests pass (100% pass rate)
- [ ] All integration tests pass
- [ ] Test coverage ≥ 85%
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security issues (`bandit` clean)
- [ ] Seed data applied successfully
- [ ] Episode generation triggers classification when news segment enabled
- [ ] Episode generation skips classification when news segment disabled
- [ ] Insufficient articles error handled gracefully

---

## Implementation Report

When complete, create an implementation report at:
`docs/reports/F088-implementation-report.md`

---

**Prompt End**
