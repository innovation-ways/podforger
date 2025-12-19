# Implementation Prompt: F093 - Episode Segment Enhancement (Backend)

**Feature ID**: F093
**Design Document**: `docs/design/DD-F093-Episode-Segment-Enhancement.md`
**Target Agent**: AI Backend Developer Agent
**Created**: 2025-12-19
**Workflow**: Workflow A - Phase 3 (Implementation)

---

## AI Development Strategy Context

This prompt follows the AI Development Strategy. For detailed agent behavior, reference:
- **Backend Implementation Agent**: `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`

**Key Requirements**:
- Contract-Driven TDD (Test strategy -> Scaffolding -> Implementation)
- Type safety enforcement (Pydantic models)
- Complete implementations only (no TODOs, no stubs)
- 85%+ code coverage

---

## Mission

You are an **AI Backend Developer Agent** implementing the backend portion of F093 - Episode Segment Enhancement.

**Scope**: Seed data + Schema updates + Service method extensions

**Read These Documents Completely**:
1. Design Document: `docs/design/DD-F093-Episode-Segment-Enhancement.md`
2. PodForger Guidelines: `CLAUDE.md`
3. AI Development Guideline: `docs/AI_DEVELOPMENT_GUIDELINE.md`
4. Database Schema: `docs/db_datamodel.md`
5. API Design: `docs/api-design.md`

---

## Implementation Tasks

### Task 1: Create Seed Data - Research Minimum Relevance Config

**File**: `database/seed/018_research_config.sql`

```sql
-- F093: Episode Segment Enhancement - Research Configuration
-- Description: Minimum relevance score for displaying topic search results
-- Idempotent: Can be run multiple times safely

INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES (
    'research',
    'research_min_relevance',
    '75',
    'integer',
    'Minimum relevance score (0-100) for topic search results to be displayed as references. Results below this threshold are filtered out.',
    true
)
ON CONFLICT (module, config_key) DO UPDATE
SET
    config_value = EXCLUDED.config_value,
    value_type = EXCLUDED.value_type,
    description = EXCLUDED.description,
    updated_date = CURRENT_TIMESTAMP;
```

### Task 2: Add Utility Function - Domain Extraction

**File**: `backend/app/core/utils.py` (create or extend)

```python
from urllib.parse import urlparse


def extract_domain_from_url(url: str) -> str:
    """
    Extract clean domain from URL.

    Removes www. prefix and subdomain prefixes (blog., m., etc.)
    to return the base domain with TLD.

    Examples:
        "https://www.mckinsey.com/path" -> "mckinsey.com"
        "https://blog.example.com/path" -> "example.com"
        "https://techcrunch.com/path" -> "techcrunch.com"
        "http://sub.domain.example.co.uk/" -> "example.co.uk"

    Args:
        url: The full URL to extract domain from

    Returns:
        Clean domain string (e.g., "example.com")
    """
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()

        # Remove www. prefix
        if domain.startswith('www.'):
            domain = domain[4:]

        # Handle subdomains - extract base domain
        # Special handling for two-part TLDs (.co.uk, .com.au, etc.)
        parts = domain.split('.')

        # Known two-part TLDs
        two_part_tlds = {'co.uk', 'com.au', 'co.nz', 'com.br', 'co.jp', 'co.kr'}

        if len(parts) >= 3:
            # Check if last two parts form a two-part TLD
            potential_tld = '.'.join(parts[-2:])
            if potential_tld in two_part_tlds:
                # Keep last 3 parts (domain + two-part TLD)
                domain = '.'.join(parts[-3:])
            else:
                # Keep last 2 parts (domain + TLD)
                domain = '.'.join(parts[-2:])

        return domain
    except Exception:
        return url  # Return original URL if parsing fails
```

### Task 3: Add New Pydantic Schemas

**File**: `backend/app/schemas/episode.py`

Add these new schemas (near existing segment schemas):

```python
from datetime import datetime
from typing import Optional, List


class TopicInfoResponse(BaseModel):
    """Topic information for topic segments."""
    topic_id: int
    topic_title: str
    topic_description: Optional[str] = None

    class Config:
        from_attributes = True


class TopicReferenceResponse(BaseModel):
    """Research reference from topic_search_results."""
    result_id: int
    title: str
    source: str  # Extracted domain (e.g., "mckinsey.com")
    url: str
    summary: Optional[str] = None  # Extracted from JSON result_summary
    fetched_date: datetime
    relevance_score: Optional[int] = None

    class Config:
        from_attributes = True


class NewsArticleResponse(BaseModel):
    """RSS article used in news segment."""
    article_id: int
    title: str
    source: str  # Extracted domain (e.g., "techcrunch.com")
    url: str
    author: Optional[str] = None
    published_date: Optional[datetime] = None
    summary: Optional[str] = None  # From rss_articles.summary or description
    article_order: int  # Order in which article appears in news segment

    class Config:
        from_attributes = True


class EpisodeSegmentEnhancedResponse(BaseModel):
    """Enhanced segment response with topic/news details."""
    segment_id: int
    episode_id: int
    topic_id: Optional[int] = None
    segment_type: str
    segment_order: int
    script_text: str
    participating_casters: Optional[List[int]] = None
    audio_file_path: Optional[str] = None
    audio_stream_url: Optional[str] = None
    duration_seconds: Optional[int] = None
    status: str
    llm_config_id: Optional[int] = None
    llm_cost: Optional[float] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    # Enhanced fields (F093)
    topic_info: Optional[TopicInfoResponse] = None
    references: Optional[List[TopicReferenceResponse]] = None
    news_articles: Optional[List[NewsArticleResponse]] = None

    class Config:
        from_attributes = True
```

### Task 4: Add Config Service Method

**File**: `backend/app/services/config_service.py`

Add or verify this method exists:

```python
async def get_int(
    self,
    module: str,
    key: str,
    default: int = 0
) -> int:
    """
    Get integer config value from podforger_config.

    Args:
        module: Config module name
        key: Config key name
        default: Default value if not found

    Returns:
        Integer config value or default
    """
    config = await self.get_config(module, key)
    if config and config.config_value:
        try:
            return int(config.config_value)
        except (ValueError, TypeError):
            return default
    return default
```

### Task 5: Extend Episode Service - Add Helper Methods

**File**: `backend/app/services/episode_service.py`

Add these private helper methods:

```python
import json
from typing import Optional, List
from app.core.utils import extract_domain_from_url
from app.schemas.episode import (
    TopicInfoResponse,
    TopicReferenceResponse,
    NewsArticleResponse
)


async def _get_topic_info(
    self,
    db: AsyncSession,
    topic_id: int
) -> Optional[TopicInfoResponse]:
    """
    Get topic information for a segment.

    Args:
        db: Database session
        topic_id: Topic ID to fetch

    Returns:
        TopicInfoResponse with title and description, or None
    """
    from app.models.topic import Topic

    result = await db.execute(
        select(Topic.topic_id, Topic.topic_title, Topic.topic_description)
        .where(Topic.topic_id == topic_id)
    )
    row = result.first()

    if row:
        return TopicInfoResponse(
            topic_id=row.topic_id,
            topic_title=row.topic_title,
            topic_description=row.topic_description
        )
    return None


async def _get_topic_references(
    self,
    db: AsyncSession,
    topic_id: int,
    min_relevance: int = 75
) -> List[TopicReferenceResponse]:
    """
    Get topic search results filtered by minimum relevance.

    Args:
        db: Database session
        topic_id: Topic ID to get references for
        min_relevance: Minimum relevance score (0-100)

    Returns:
        List of TopicReferenceResponse sorted by relevance DESC
    """
    from app.models.topic import TopicSearchResult

    result = await db.execute(
        select(TopicSearchResult)
        .where(TopicSearchResult.topic_id == topic_id)
        .where(TopicSearchResult.relevance_score >= min_relevance)
        .order_by(TopicSearchResult.relevance_score.desc())
    )
    rows = result.scalars().all()

    references = []
    for row in rows:
        # Extract summary from JSON field
        summary = None
        if row.result_summary:
            try:
                if isinstance(row.result_summary, str):
                    summary_data = json.loads(row.result_summary)
                else:
                    summary_data = row.result_summary
                summary = summary_data.get('summary', '')
            except (json.JSONDecodeError, TypeError):
                summary = None

        references.append(TopicReferenceResponse(
            result_id=row.result_id,
            title=row.result_title,
            source=extract_domain_from_url(row.result_url),
            url=row.result_url,
            summary=summary,
            fetched_date=row.fetched_date,
            relevance_score=row.relevance_score
        ))

    return references


async def _get_news_articles(
    self,
    db: AsyncSession,
    episode_id: int
) -> List[NewsArticleResponse]:
    """
    Get RSS articles used in news segment for an episode.

    Articles are joined through episode_articles table and ordered by
    their usage order in the script.

    Args:
        db: Database session
        episode_id: Episode ID to get articles for

    Returns:
        List of NewsArticleResponse in script order
    """
    from app.models.episode_article import EpisodeArticle
    from app.models.rss_article import RSSArticle

    # Query episode_articles joined with rss_articles
    result = await db.execute(
        select(
            RSSArticle.article_id,
            RSSArticle.title,
            RSSArticle.url,
            RSSArticle.author,
            RSSArticle.published_date,
            RSSArticle.summary,
            RSSArticle.description,
            EpisodeArticle.article_order
        )
        .join(EpisodeArticle, EpisodeArticle.article_id == RSSArticle.article_id)
        .where(EpisodeArticle.episode_id == episode_id)
        .order_by(EpisodeArticle.article_order)
    )
    rows = result.all()

    articles = []
    for row in rows:
        # Use summary if available, fall back to description
        article_summary = row.summary or row.description

        articles.append(NewsArticleResponse(
            article_id=row.article_id,
            title=row.title,
            source=extract_domain_from_url(row.url),
            url=row.url,
            author=row.author,
            published_date=row.published_date,
            summary=article_summary,
            article_order=row.article_order
        ))

    return articles
```

### Task 6: Extend Episode Detail Response

**File**: `backend/app/services/episode_service.py`

Modify the `get_episode_detail()` method (or equivalent) to include enhanced segment data:

```python
async def get_episode_detail(
    self,
    db: AsyncSession,
    episode_id: int
) -> Optional[EpisodeDetailResponse]:
    """
    Get episode detail with enhanced segment information.

    Enhanced for F093: Includes topic info, references, and news articles
    for each segment where applicable.
    """
    # ... existing episode fetch logic ...

    # Get min relevance config
    from app.services.config_service import ConfigService
    config_service = ConfigService(db)
    min_relevance = await config_service.get_int('research', 'research_min_relevance', 75)

    # Enhance segments with topic/news data
    enhanced_segments = []
    for segment in segments:
        segment_data = EpisodeSegmentEnhancedResponse.model_validate(segment)

        # Topic segments: add topic info and references
        if segment.segment_type == 'topic' and segment.topic_id:
            segment_data.topic_info = await self._get_topic_info(db, segment.topic_id)
            segment_data.references = await self._get_topic_references(
                db, segment.topic_id, min_relevance
            )

        # News segments: add article list
        elif segment.segment_type == 'news':
            segment_data.news_articles = await self._get_news_articles(db, episode_id)

        enhanced_segments.append(segment_data)

    # Return enhanced response
    # ... rest of response building ...
```

### Task 7: Update Public Episode Service (if different)

**File**: `backend/app/services/public_podcast_service.py`

Ensure the public episode detail method also includes the enhanced segment data following the same pattern as Task 6.

---

## Test Requirements

### Unit Tests

**File**: `backend/tests/unit/services/test_episode_service_f093.py`

Write tests FIRST (RED phase), then implement (GREEN phase):

```python
import pytest
from datetime import datetime
from app.core.utils import extract_domain_from_url
from app.schemas.episode import TopicInfoResponse, TopicReferenceResponse, NewsArticleResponse


class TestDomainExtraction:
    """Tests for extract_domain_from_url utility."""

    def test_extracts_simple_domain(self):
        """Simple domain extraction works."""
        assert extract_domain_from_url("https://techcrunch.com/article") == "techcrunch.com"

    def test_removes_www_prefix(self):
        """WWW prefix is stripped."""
        assert extract_domain_from_url("https://www.mckinsey.com/insights") == "mckinsey.com"

    def test_removes_subdomain(self):
        """Subdomains like blog. are stripped."""
        assert extract_domain_from_url("https://blog.example.com/post") == "example.com"

    def test_handles_two_part_tld(self):
        """Two-part TLDs like .co.uk are preserved."""
        assert extract_domain_from_url("https://www.bbc.co.uk/news") == "bbc.co.uk"

    def test_handles_subdomain_with_two_part_tld(self):
        """Subdomain + two-part TLD handled correctly."""
        assert extract_domain_from_url("https://blog.example.co.uk/post") == "example.co.uk"

    def test_handles_invalid_url(self):
        """Invalid URLs return original input."""
        assert extract_domain_from_url("not-a-url") == "not-a-url"


class TestTopicInfoRetrieval:
    """Tests for _get_topic_info helper."""

    @pytest.mark.asyncio
    async def test_returns_topic_info_when_exists(self, db_session, test_topic):
        """Topic info is returned when topic exists."""
        service = EpisodeService()
        result = await service._get_topic_info(db_session, test_topic.topic_id)

        assert result is not None
        assert result.topic_id == test_topic.topic_id
        assert result.topic_title == test_topic.topic_title
        assert result.topic_description == test_topic.topic_description

    @pytest.mark.asyncio
    async def test_returns_none_when_topic_not_found(self, db_session):
        """Returns None when topic doesn't exist."""
        service = EpisodeService()
        result = await service._get_topic_info(db_session, 99999)
        assert result is None


class TestTopicReferencesRetrieval:
    """Tests for _get_topic_references helper."""

    @pytest.mark.asyncio
    async def test_returns_references_above_threshold(
        self, db_session, test_topic_with_search_results
    ):
        """Returns only references meeting relevance threshold."""
        # Arrange: topic has results with relevance 50, 80, 90
        service = EpisodeService()

        # Act
        result = await service._get_topic_references(
            db_session, test_topic_with_search_results.topic_id, min_relevance=75
        )

        # Assert: only 80 and 90 returned
        assert len(result) == 2
        assert all(r.relevance_score >= 75 for r in result)

    @pytest.mark.asyncio
    async def test_returns_empty_when_none_meet_threshold(
        self, db_session, test_topic_with_low_relevance_results
    ):
        """Returns empty list when no results meet threshold."""
        service = EpisodeService()
        result = await service._get_topic_references(
            db_session, test_topic_with_low_relevance_results.topic_id, min_relevance=75
        )
        assert result == []

    @pytest.mark.asyncio
    async def test_references_ordered_by_relevance_desc(
        self, db_session, test_topic_with_search_results
    ):
        """References are sorted by relevance descending."""
        service = EpisodeService()
        result = await service._get_topic_references(
            db_session, test_topic_with_search_results.topic_id, min_relevance=0
        )

        relevance_scores = [r.relevance_score for r in result]
        assert relevance_scores == sorted(relevance_scores, reverse=True)

    @pytest.mark.asyncio
    async def test_extracts_summary_from_json(
        self, db_session, test_topic_with_json_summary
    ):
        """Summary is correctly extracted from JSON result_summary."""
        service = EpisodeService()
        result = await service._get_topic_references(
            db_session, test_topic_with_json_summary.topic_id, min_relevance=0
        )

        assert len(result) > 0
        assert result[0].summary == "Expected summary text"

    @pytest.mark.asyncio
    async def test_domain_extracted_from_url(
        self, db_session, test_topic_with_search_results
    ):
        """Source field contains extracted domain."""
        service = EpisodeService()
        result = await service._get_topic_references(
            db_session, test_topic_with_search_results.topic_id, min_relevance=0
        )

        for ref in result:
            assert '/' not in ref.source  # No path components
            assert ref.source.count('.') >= 1  # Has at least one dot


class TestNewsArticlesRetrieval:
    """Tests for _get_news_articles helper."""

    @pytest.mark.asyncio
    async def test_returns_articles_for_episode(
        self, db_session, test_episode_with_articles
    ):
        """Returns articles linked to episode."""
        service = EpisodeService()
        result = await service._get_news_articles(
            db_session, test_episode_with_articles.episode_id
        )

        assert len(result) > 0
        assert all(isinstance(a, NewsArticleResponse) for a in result)

    @pytest.mark.asyncio
    async def test_articles_ordered_by_article_order(
        self, db_session, test_episode_with_articles
    ):
        """Articles are returned in article_order sequence."""
        service = EpisodeService()
        result = await service._get_news_articles(
            db_session, test_episode_with_articles.episode_id
        )

        orders = [a.article_order for a in result]
        assert orders == sorted(orders)

    @pytest.mark.asyncio
    async def test_returns_empty_for_episode_without_articles(
        self, db_session, test_episode_no_articles
    ):
        """Returns empty list when episode has no articles."""
        service = EpisodeService()
        result = await service._get_news_articles(
            db_session, test_episode_no_articles.episode_id
        )
        assert result == []


class TestEnhancedEpisodeDetail:
    """Tests for enhanced get_episode_detail."""

    @pytest.mark.asyncio
    async def test_topic_segment_includes_topic_info(
        self, db_session, test_episode_with_topic_segment
    ):
        """Topic segments include topic_info field."""
        service = EpisodeService()
        result = await service.get_episode_detail(
            db_session, test_episode_with_topic_segment.episode_id
        )

        topic_segment = next(s for s in result.segments if s.segment_type == 'topic')
        assert topic_segment.topic_info is not None
        assert topic_segment.topic_info.topic_title is not None

    @pytest.mark.asyncio
    async def test_topic_segment_includes_references(
        self, db_session, test_episode_with_topic_segment
    ):
        """Topic segments include references field."""
        service = EpisodeService()
        result = await service.get_episode_detail(
            db_session, test_episode_with_topic_segment.episode_id
        )

        topic_segment = next(s for s in result.segments if s.segment_type == 'topic')
        assert topic_segment.references is not None

    @pytest.mark.asyncio
    async def test_news_segment_includes_articles(
        self, db_session, test_episode_with_news_segment
    ):
        """News segments include news_articles field."""
        service = EpisodeService()
        result = await service.get_episode_detail(
            db_session, test_episode_with_news_segment.episode_id
        )

        news_segment = next(s for s in result.segments if s.segment_type == 'news')
        assert news_segment.news_articles is not None

    @pytest.mark.asyncio
    async def test_intro_segment_no_topic_info(
        self, db_session, test_episode_with_intro
    ):
        """Non-topic segments have null topic_info."""
        service = EpisodeService()
        result = await service.get_episode_detail(
            db_session, test_episode_with_intro.episode_id
        )

        intro_segment = next(s for s in result.segments if s.segment_type == 'intro')
        assert intro_segment.topic_info is None
        assert intro_segment.references is None

    @pytest.mark.asyncio
    async def test_respects_min_relevance_config(
        self, db_session, test_episode_with_topic_segment, mock_config_service
    ):
        """References are filtered by config value."""
        # Mock config to return 80
        mock_config_service.get_int.return_value = 80

        service = EpisodeService()
        result = await service.get_episode_detail(
            db_session, test_episode_with_topic_segment.episode_id
        )

        topic_segment = next(s for s in result.segments if s.segment_type == 'topic')
        # All returned references should have relevance >= 80
        for ref in topic_segment.references:
            assert ref.relevance_score >= 80
```

### Integration Tests

**File**: `backend/tests/integration/api/test_episode_detail_f093.py`

```python
import pytest
from httpx import AsyncClient


class TestEpisodeDetailEnhancedAPI:
    """Integration tests for enhanced episode detail endpoint."""

    @pytest.mark.asyncio
    async def test_endpoint_returns_enhanced_segments(
        self, async_client: AsyncClient, test_episode_complete
    ):
        """API returns segments with enhanced data."""
        response = await async_client.get(
            f"/api/v1/episodes/{test_episode_complete.episode_id}"
        )

        assert response.status_code == 200
        data = response.json()

        # Verify segments exist
        assert "segments" in data
        assert len(data["segments"]) > 0

    @pytest.mark.asyncio
    async def test_topic_segment_has_topic_info(
        self, async_client: AsyncClient, test_episode_with_topic
    ):
        """Topic segment includes topicInfo in response."""
        response = await async_client.get(
            f"/api/v1/episodes/{test_episode_with_topic.episode_id}"
        )

        data = response.json()
        topic_segment = next(
            s for s in data["segments"] if s["segmentType"] == "topic"
        )

        assert "topicInfo" in topic_segment
        assert topic_segment["topicInfo"] is not None

    @pytest.mark.asyncio
    async def test_public_endpoint_returns_enhanced_segments(
        self, async_client: AsyncClient, test_public_episode
    ):
        """Public episode endpoint also returns enhanced data."""
        response = await async_client.get(
            f"/api/v1/public/podcasts/{test_public_episode.podcast_id}"
            f"/episodes/{test_public_episode.episode_id}"
        )

        assert response.status_code == 200
        data = response.json()
        assert "segments" in data
```

---

## TDD Workflow

1. **RED Phase**: Write all tests above - they should FAIL initially
2. **GREEN Phase**: Implement minimal code to pass tests
3. **REFACTOR Phase**: Clean up code while tests still pass

---

## Critical Requirements

- [ ] TDD followed (tests written FIRST)
- [ ] Seed data created and tested (`database/seed/018_research_config.sql`)
- [ ] Domain extraction utility created with tests
- [ ] New Pydantic schemas created
- [ ] Episode service extended with helper methods
- [ ] Episode detail response includes enhanced segment data
- [ ] Public episode detail also enhanced
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage >= 85%
- [ ] No linting errors (`ruff check backend/`)
- [ ] No type errors (`mypy backend/`)

---

## Verification Commands

```bash
# Apply seed data
psql -d podforger -f database/seed/018_research_config.sql

# Verify seed data
psql -d podforger -c "SELECT * FROM podforger_config WHERE module='research';"

# Run unit tests
pytest backend/tests/unit/services/test_episode_service_f093.py -v

# Run integration tests
pytest backend/tests/integration/api/test_episode_detail_f093.py -v

# Check coverage
pytest --cov=backend --cov-report=term-missing

# Lint and type check
ruff check backend/
mypy backend/
```

---

## Deliverables

1. Seed file: `database/seed/018_research_config.sql`
2. Utility: `backend/app/core/utils.py` (extract_domain_from_url)
3. Schemas: Updated `backend/app/schemas/episode.py`
4. Service: Updated `backend/app/services/episode_service.py`
5. Public Service: Updated `backend/app/services/public_podcast_service.py`
6. Unit tests: `backend/tests/unit/services/test_episode_service_f093.py`
7. Integration tests: `backend/tests/integration/api/test_episode_detail_f093.py`
8. Implementation report: `docs/reports/F093-backend-implementation-report.md`

---

**Prompt End**
