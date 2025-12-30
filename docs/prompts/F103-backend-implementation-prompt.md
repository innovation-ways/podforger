# Implementation Prompt: F103 - LLM Interaction Enhancement

**Feature ID**: F103
**Design Document**: `docs/design/DD-F103-LLM-Interaction-Enhancement.md`
**Target Agent**: AI Developer Agent (Backend Only)
**Created**: 2025-12-30
**Workflow**: Workflow A - Full Pipeline (Phase 3: Implementation)

---

## AI Development Strategy Context

This implementation follows **Workflow A (Full Pipeline)** since:
- Database schema changes (new `article_summary` column)
- Multiple service changes (4 services modified)
- New task added to episode pipeline
- Prompt template updates

**Reference Agent Prompts**:
- Backend: `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`

---

## Mission

Implement the LLM Interaction Enhancement feature which:

1. **BUG FIX**: Fix article selection mismatch where scripts discuss different articles than what's linked
2. **BUG FIX**: Enable Tavily research for topic scripts (code exists but is never called)
3. **NEW**: Add article summarization step to episode generation pipeline
4. **ENHANCE**: Update prompt templates with podcast context and source attribution

---

## Pre-Implementation Checklist

Before starting, verify you have read:
- [ ] Design document: `docs/design/DD-F103-LLM-Interaction-Enhancement.md`
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] Episode workflow: `backend/app/services/episode_workflow_service.py`
- [ ] Script generation: `backend/app/services/script_generation_service.py`
- [ ] Topic research: `backend/app/services/topic_research_service.py`
- [ ] Episode tasks: `backend/app/tasks/episode_tasks.py`

---

## Implementation Tasks

### Phase 1: Database Migration

#### Task 1.1: Create Alembic Migration

**File**: `backend/alembic/versions/2025_12_30_1000_f103_article_summary.py`

**Migration must include:**

```python
"""F103: Add article_summary column to rss_article_classifications.

Revision ID: f103_article_summary
Revises: [previous_revision]
Create Date: 2025-12-30
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = "f103_article_summary"
down_revision = None  # Set to actual previous revision
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add article_summary column
    op.add_column(
        "rss_article_classifications",
        sa.Column("article_summary", sa.Text(), nullable=True),
    )

    # Add partial index for efficient lookup
    op.create_index(
        "idx_rss_article_classifications_has_summary",
        "rss_article_classifications",
        ["podcast_id", "article_id"],
        postgresql_where=sa.text("article_summary IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index(
        "idx_rss_article_classifications_has_summary",
        table_name="rss_article_classifications",
    )
    op.drop_column("rss_article_classifications", "article_summary")
```

**Verification**:
```bash
cd backend
alembic upgrade head
alembic downgrade -1
alembic upgrade head
```

#### Task 1.2: Update Classification Model

**File**: `backend/app/models/classification.py`

**Add field to RSSArticleClassification class:**
```python
article_summary: Mapped[str | None] = mapped_column(
    Text,
    nullable=True,
    doc="F103: LLM-generated summary tailored to podcast context"
)
```

---

### Phase 2: New Summarization Service

#### Task 2.1: Create ArticleSummarizationService (TDD First!)

**Test File**: `backend/tests/unit/services/test_article_summarization_service.py`

**Write tests FIRST:**
```python
"""Unit tests for ArticleSummarizationService (F103)."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.article_summarization_service import ArticleSummarizationService


class TestArticleSummarizationService:
    """Test article summarization service."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        return session

    @pytest.fixture
    def mock_llm_client(self):
        """Create mock LLM client."""
        client = AsyncMock()
        client.chat_completion = AsyncMock(return_value={
            "content": "This is a test summary about the article.",
            "tokens_input": 100,
            "tokens_output": 50,
        })
        return client

    @pytest.fixture
    def mock_podcast(self):
        """Create mock podcast."""
        podcast = MagicMock()
        podcast.podcast_id = 1
        podcast.title = "Test Podcast"
        podcast.description = "A test podcast description"
        podcast.description_llm = "Focus on business impact and technology trends"
        return podcast

    @pytest.fixture
    def mock_article(self):
        """Create mock article."""
        article = MagicMock()
        article.article_id = 1
        article.title = "Test Article Title"
        article.content = "This is the full article content..."
        article.published_date = "2025-12-30"
        article.rss_source = MagicMock()
        article.rss_source.rss_name = "Test Source"
        return article

    @pytest.fixture
    def mock_classification(self):
        """Create mock classification without summary."""
        classification = MagicMock()
        classification.classification_id = 1
        classification.article_summary = None
        return classification

    async def test_summarize_article_success(
        self, mock_session, mock_llm_client, mock_podcast, mock_article, mock_classification
    ):
        """Test successful article summarization."""
        service = ArticleSummarizationService(mock_session, mock_llm_client)

        with patch.object(service, 'prompt_service') as mock_prompt_service:
            mock_prompt_service.get_prompt = AsyncMock(return_value="Test prompt")

            with patch.object(service, 'config_service') as mock_config:
                mock_config.get_config_value = AsyncMock(return_value=1000)

                summary = await service.summarize_article(
                    mock_classification, mock_article, mock_podcast
                )

        assert summary is not None
        assert len(summary) > 0
        mock_llm_client.chat_completion.assert_called_once()

    async def test_skip_already_summarized_articles(
        self, mock_session, mock_llm_client, mock_podcast, mock_article
    ):
        """Test that articles with existing summaries are skipped."""
        classification = MagicMock()
        classification.article_summary = "Existing summary"

        service = ArticleSummarizationService(mock_session, mock_llm_client)

        summary = await service.summarize_article(
            classification, mock_article, mock_podcast
        )

        assert summary == "Existing summary"
        mock_llm_client.chat_completion.assert_not_called()

    async def test_summarize_uses_podcast_context(
        self, mock_session, mock_llm_client, mock_podcast, mock_article, mock_classification
    ):
        """Test that summarization uses podcast description_llm."""
        service = ArticleSummarizationService(mock_session, mock_llm_client)

        with patch.object(service, 'prompt_service') as mock_prompt_service:
            mock_prompt_service.get_prompt = AsyncMock(return_value="Test prompt")

            with patch.object(service, 'config_service') as mock_config:
                mock_config.get_config_value = AsyncMock(return_value=1000)

                await service.summarize_article(
                    mock_classification, mock_article, mock_podcast
                )

        # Verify prompt service was called with podcast context
        mock_prompt_service.get_prompt.assert_called_once()
        call_kwargs = mock_prompt_service.get_prompt.call_args
        variables = call_kwargs.kwargs.get('variables', {})
        assert variables.get('description_llm') == mock_podcast.description_llm
```

**Service File**: `backend/app/services/article_summarization_service.py`

```python
"""
Article Summarization Service (F103).

Creates podcast-tailored summaries of articles during episode generation.
"""

from typing import Any

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.classification import RSSArticleClassification
from app.models.episode import EpisodeArticle
from app.models.podcast import Podcast
from app.models.rss import RSSArticle
from app.services.config_service import ConfigService
from app.services.llm_clients.ollama_client import OllamaClient
from app.services.prompt_template_service import PromptTemplateService

logger = structlog.get_logger(__name__)


class ArticleSummarizationService:
    """
    Service for generating podcast-tailored article summaries.

    F103: Creates concise summaries during episode generation that the script
    LLM can use instead of truncated raw content.
    """

    def __init__(
        self,
        session: AsyncSession,
        llm_client: Any = None,
    ) -> None:
        self.session = session
        self.llm_client = llm_client
        self.prompt_service = PromptTemplateService(session)
        self.config_service = ConfigService(session)

    async def summarize_articles_for_episode(
        self,
        episode_id: int,
        podcast: Podcast,
    ) -> dict[str, Any]:
        """
        Summarize all articles linked to an episode.

        Args:
            episode_id: Episode ID
            podcast: Podcast with description_llm and content_areas

        Returns:
            Dict with summary_count, skipped_count (already summarized)
        """
        # Get articles linked to episode via episode_articles
        query = (
            select(EpisodeArticle)
            .where(EpisodeArticle.episode_id == episode_id)
            .options(joinedload(EpisodeArticle.article))
        )
        result = await self.session.execute(query)
        episode_articles = result.scalars().all()

        summary_count = 0
        skipped_count = 0

        for ea in episode_articles:
            article = ea.article
            if not article:
                continue

            # Get classification for this article/podcast
            classification = await self._get_classification(
                article.article_id, podcast.podcast_id
            )
            if not classification:
                logger.warning(
                    "classification_not_found",
                    article_id=article.article_id,
                    podcast_id=podcast.podcast_id,
                )
                continue

            # Skip if already summarized
            if classification.article_summary:
                skipped_count += 1
                continue

            try:
                summary = await self.summarize_article(
                    classification, article, podcast
                )
                classification.article_summary = summary
                summary_count += 1
            except Exception as e:
                logger.error(
                    "summarization_failed",
                    article_id=article.article_id,
                    error=str(e),
                )

        await self.session.commit()

        logger.info(
            "episode_articles_summarized",
            episode_id=episode_id,
            summary_count=summary_count,
            skipped_count=skipped_count,
        )

        return {
            "summary_count": summary_count,
            "skipped_count": skipped_count,
        }

    async def summarize_article(
        self,
        classification: RSSArticleClassification,
        article: RSSArticle,
        podcast: Podcast,
    ) -> str:
        """
        Generate podcast-tailored summary for a single article.

        Returns existing summary if already present.

        Args:
            classification: Article classification record
            article: RSS article to summarize
            podcast: Podcast for context

        Returns:
            Generated or existing summary string
        """
        # Skip if already summarized
        if classification.article_summary:
            return classification.article_summary

        # Get max words from config
        max_words = await self.config_service.get_config_value(
            "classification", "max_article_summary_size", default=1000
        )

        # Get RSS source name
        source_name = "Unknown Source"
        if hasattr(article, 'rss_source') and article.rss_source:
            source_name = article.rss_source.rss_name or source_name

        # Build prompt using template
        prompt = await self.prompt_service.get_prompt(
            template_name="article_summarize",
            variables={
                "podcast_title": podcast.title,
                "podcast_description": podcast.description or "",
                "content_areas": ", ".join(
                    [ca.name for ca in podcast.content_areas] if podcast.content_areas else []
                ),
                "description_llm": podcast.description_llm or "No specific guidelines",
                "article_title": article.title or "Untitled",
                "source_name": source_name,
                "published_date": str(article.published_date) if article.published_date else "Unknown",
                "article_content": article.content or article.summary or "",
                "max_words": str(max_words),
            },
        )

        # Initialize LLM client if not provided
        if not self.llm_client:
            self.llm_client = OllamaClient(
                model_name="gemma3:12b",
                api_endpoint="http://iw-dev-01:11434",
            )

        # Generate summary
        response = await self.llm_client.chat_completion(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=1500,
        )

        return response.get("content", "")

    async def _get_classification(
        self,
        article_id: int,
        podcast_id: int,
    ) -> RSSArticleClassification | None:
        """Get classification for article/podcast pair."""
        query = select(RSSArticleClassification).where(
            RSSArticleClassification.article_id == article_id,
            RSSArticleClassification.podcast_id == podcast_id,
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()
```

---

### Phase 3: New Episode Task

#### Task 3.1: Add Summarization Task

**File**: `backend/app/tasks/episode_tasks.py`

**Add new task:**
```python
from app.services.article_summarization_service import ArticleSummarizationService


@register_task("summarize_episode_articles")
async def summarize_episode_articles_task(payload: dict) -> dict[str, Any]:
    """
    Background task: Summarize articles for an episode.

    Called after article selection, before topic discovery.
    Creates podcast-tailored summaries for all linked articles.

    Payload:
        episode_id (int): Episode ID

    Returns:
        Dict with status, summary_count, skipped_count
    """
    episode_id = payload.get("episode_id")
    if not episode_id:
        return {"status": "error", "error": "Missing episode_id"}

    async with get_session() as session:
        # Get episode and podcast
        episode = await session.get(Episode, episode_id)
        if not episode:
            return {"status": "error", "error": f"Episode {episode_id} not found"}

        podcast = await session.get(Podcast, episode.podcast_id)
        if not podcast:
            return {"status": "error", "error": f"Podcast not found"}

        # Run summarization
        service = ArticleSummarizationService(session)
        result = await service.summarize_articles_for_episode(episode_id, podcast)

        logger.info(
            "summarize_episode_articles_complete",
            episode_id=episode_id,
            **result,
        )

        return {
            "status": "completed",
            **result,
        }
```

---

### Phase 4: Bug Fixes

#### Task 4.1: Fix Article Selection in Episode Workflow

**File**: `backend/app/services/episode_workflow_service.py`

**Replace `_select_articles_for_episode` calls with `_get_linked_articles_for_episode`:**

```python
async def _get_linked_articles_for_episode(
    self, episode_id: int
) -> list[tuple[RSSArticle, RSSArticleClassification]]:
    """
    Get articles already linked to episode via episode_articles table.

    F103 BUG FIX: Previously script generation re-selected articles,
    causing a mismatch between linked articles and script content.

    Now retrieves ONLY articles linked during episode_generation task.

    Args:
        episode_id: Episode ID

    Returns:
        List of (article, classification) tuples
    """
    # Query episode_articles with joins
    query = (
        select(EpisodeArticle)
        .where(EpisodeArticle.episode_id == episode_id)
        .options(
            joinedload(EpisodeArticle.article).joinedload(RSSArticle.rss_source)
        )
    )
    result = await self.session.execute(query)
    episode_articles = result.scalars().unique().all()

    articles_with_classifications = []
    for ea in episode_articles:
        article = ea.article
        if not article:
            continue

        # Get classification
        classification_query = select(RSSArticleClassification).where(
            RSSArticleClassification.article_id == article.article_id,
            RSSArticleClassification.podcast_id == ea.podcast_id,
        )
        classification_result = await self.session.execute(classification_query)
        classification = classification_result.scalar_one_or_none()

        if classification:
            articles_with_classifications.append((article, classification))

    return articles_with_classifications
```

**Update `generate_scripts_for_existing_episode` to use the new method:**
```python
# BEFORE (BUG):
# articles = await self._select_articles_for_episode(episode)

# AFTER (F103 FIX):
articles = await self._get_linked_articles_for_episode(episode.episode_id)
```

#### Task 4.2: Fix Script Generation Service

**File**: `backend/app/services/script_generation_service.py`

**Fix `_build_news_prompt`:**

```python
async def _build_news_prompt(
    self,
    episode: Episode,
    articles: list[tuple[RSSArticle, RSSArticleClassification]],
    casters: list[Caster],
    target_duration: int,
    podcast: Podcast,  # F103: Add podcast parameter
) -> str:
    """
    Build prompt for news segment from database template.

    F103 Enhancements:
    - Use article_summary when available, fallback to 500 char truncation
    - Include RSS source name for each article
    - Include podcast context (title, description, current_date, description_llm)
    - Include ALL articles (removed [:5] limit)
    """
    from datetime import date

    # F103: Build articles text with summaries and source attribution
    articles_text_parts = []
    for article, classification in articles:  # F103: Remove [:5] limit
        # Get source name
        source_name = "Unknown Source"
        if hasattr(article, 'rss_source') and article.rss_source:
            source_name = article.rss_source.rss_name or source_name

        # F103: Use summary if available, else fallback to 500 char truncation
        content = ""
        if classification and classification.article_summary:
            content = classification.article_summary
        else:
            raw_content = article.content or article.summary or ""
            content = raw_content[:500] + ("..." if len(raw_content) > 500 else "")

        articles_text_parts.append(
            f"**Article: {article.title}**\n"
            f"Source: {source_name}\n"
            f"Content: {content}"
        )

    articles_text = "\n\n---\n\n".join(articles_text_parts)

    # Build caster info
    caster_info = self._format_caster_info(casters)

    # Target word count
    target_words = target_duration * 150  # ~150 words per minute

    # F103: Use prompt template with full podcast context
    prompt = await self.prompt_service.get_prompt(
        template_name="script_news",
        variables={
            "podcast_title": podcast.title,
            "podcast_description": podcast.description or "",
            "current_date": str(date.today()),
            "description_llm": podcast.description_llm or "No specific guidelines",
            "target_duration": str(target_duration),
            "target_words": str(target_words),
            "caster_info": caster_info,
            "articles_text": articles_text,
        },
    )

    return prompt
```

#### Task 4.3: Fix Topic Script with Tavily Integration

**File**: `backend/app/services/script_generation_service.py`

**Fix `_build_topic_prompt`:**

```python
async def _build_topic_prompt(
    self,
    topic: Topic,
    casters: list[Caster],
    target_duration: int,
    podcast: Podcast,  # F103: Add podcast parameter
) -> str:
    """
    Build prompt for topic deep-dive from database template.

    F103 Enhancements:
    - Call Tavily research service for topic
    - Use research results instead of RSS articles
    - Include source URLs for attribution
    - Include podcast context
    """
    from datetime import date
    from app.services.topic_research_service import TopicResearchService

    # F103: Get Tavily research for topic
    research_service = TopicResearchService(self.session)

    # First try to get existing research, or trigger new research
    await research_service.research_topic(topic.topic_id)
    research_results = await research_service.get_research_for_script(topic.topic_id)

    # Format research for prompt
    if research_results:
        research_text_parts = []
        for result in research_results:
            research_text_parts.append(
                f"**Source: {result.get('title', 'Untitled')}**\n"
                f"URL: {result.get('url', 'N/A')}\n"
                f"Summary: {result.get('summary', 'No summary available')}"
            )
        research_text = "\n\n---\n\n".join(research_text_parts)
    else:
        # Fallback to topic description if no research
        research_text = f"Topic description: {topic.topic_description or topic.topic_title}"

    # Build caster info
    caster_info = self._format_caster_info(casters)

    # Target word count
    target_words = target_duration * 150

    # F103: Use prompt template with Tavily research and podcast context
    prompt = await self.prompt_service.get_prompt(
        template_name="script_topic",
        variables={
            "podcast_title": podcast.title,
            "podcast_description": podcast.description or "",
            "current_date": str(date.today()),
            "description_llm": podcast.description_llm or "No specific guidelines",
            "topic_title": topic.topic_title,
            "topic_description": topic.topic_description or "",
            "target_words": str(target_words),
            "caster_info": caster_info,
            "research_text": research_text,
        },
    )

    return prompt
```

---

### Phase 5: Seed Data and Prompt Templates

#### Task 5.1: Create Configuration Seed

**File**: `database/seed/021_f103_llm_enhancement_config.sql`

```sql
-- F103: LLM Interaction Enhancement Configuration
-- Description: Configuration for article summarization and prompt enhancements
-- Idempotent: Can be run multiple times safely

-- Max article summary size (in words)
INSERT INTO podforger_config (module, config_key, config_value, value_type, description)
VALUES (
    'classification',
    'max_article_summary_size',
    '1000',
    'integer',
    'F103: Maximum word count for article summaries generated during episode creation'
)
ON CONFLICT (module, config_key) DO UPDATE
SET config_value = EXCLUDED.config_value,
    description = EXCLUDED.description;

-- Feature flag for summarization (can be disabled for rollback)
INSERT INTO podforger_config (module, config_key, config_value, value_type, description)
VALUES (
    'classification',
    'enable_article_summarization',
    'true',
    'boolean',
    'F103: Enable/disable article summarization during episode generation'
)
ON CONFLICT (module, config_key) DO UPDATE
SET config_value = EXCLUDED.config_value,
    description = EXCLUDED.description;
```

#### Task 5.2: Update Prompt Templates

**File**: `database/seed/004_prompt_templates.sql`

Add/update the prompt templates as specified in the design document (Section 4.2).

---

### Phase 6: Update Documentation

#### Task 6.1: Update docs/db_datamodel.md

Add the `article_summary` field to the `rss_article_classifications` table section:

```markdown
### 4.3 rss_article_classifications

[Existing description...]

**Fields:**
- classification_id (SERIAL, PRIMARY KEY)
- article_id (INTEGER, NOT NULL, FK → rss_articles.article_id)
- podcast_id (INTEGER, NOT NULL, FK → podcasts.podcast_id)
- is_relevant (BOOLEAN, NOT NULL)
- confidence_score (INTEGER, NOT NULL) - 0-100
- reasoning_snippet (TEXT) - Brief LLM reasoning
- extracted_topics (TEXT[]) - Array of extracted topic keywords
- sentiment_score (INTEGER) - 0-100
- **article_summary (TEXT, NULL) - F103: LLM-generated summary tailored to podcast context**
- llm_config_id (INTEGER, FK → llm_configurations.llm_config_id)
- classification_job_id (INTEGER, FK → classification_jobs.job_id)
- created_date (TIMESTAMP)

**Indexes:**
- idx_rss_article_classifications_podcast_article (podcast_id, article_id)
- idx_rss_article_classifications_confidence (podcast_id, confidence_score DESC)
- **idx_rss_article_classifications_has_summary (podcast_id, article_id) WHERE article_summary IS NOT NULL - F103**
```

---

## TDD Implementation Order

**CRITICAL: Follow this order to ensure TDD compliance:**

### Step 1: Database Migration
1. Create migration file
2. Test: `alembic upgrade head` (verify no errors)
3. Test: `alembic downgrade -1` (verify rollback works)
4. Test: `alembic upgrade head` again

### Step 2: Summarization Service (RED-GREEN-REFACTOR)
1. **RED**: Write unit tests in `test_article_summarization_service.py`
2. Run: `pytest backend/tests/unit/services/test_article_summarization_service.py -v`
3. Verify tests FAIL
4. **GREEN**: Implement `ArticleSummarizationService`
5. Run tests again - should PASS
6. **REFACTOR**: Clean up code, add docstrings

### Step 3: Episode Task (RED-GREEN-REFACTOR)
1. **RED**: Write tests for `summarize_episode_articles_task`
2. Verify tests FAIL
3. **GREEN**: Implement task
4. Verify tests PASS

### Step 4: Bug Fixes (RED-GREEN-REFACTOR)
1. **RED**: Write regression tests for article selection
2. Verify tests FAIL (exposes current bug)
3. **GREEN**: Fix `_get_linked_articles_for_episode`
4. Verify tests PASS
5. Repeat for Tavily integration fix

### Step 5: Integration Tests
1. Write `test_episode_workflow_f103.py`
2. Run full integration tests

---

## Verification Checklist

Before submitting for code review:

- [ ] Migration tested: `alembic upgrade head` and `alembic downgrade -1`
- [ ] `docs/db_datamodel.md` updated with new field
- [ ] All unit tests pass: `pytest backend/tests/unit/services/test_article_summarization_service.py backend/tests/unit/services/test_script_generation_service.py -v`
- [ ] All integration tests pass: `pytest backend/tests/integration/services/test_episode_workflow_f103.py -v`
- [ ] Coverage >= 85%: `pytest --cov=backend/app/services --cov-report=term-missing`
- [ ] Lint passes: `ruff check backend/`
- [ ] Types pass: `mypy backend/`
- [ ] Seed SQL tested: `psql -d podforger < database/seed/021_f103_llm_enhancement_config.sql`
- [ ] Manual testing:
  - [ ] Create episode with linked articles
  - [ ] Summaries generated for all articles
  - [ ] News script discusses linked articles (not random ones)
  - [ ] Topic script includes Tavily research

---

## Output

Generate implementation report at: `docs/reports/F103-backend-implementation-report.md`

Include:
- Files created/modified
- Migration verification results
- Test coverage achieved
- Any deviations from design
- Known issues or limitations
- Performance observations

---

**Prompt End**
