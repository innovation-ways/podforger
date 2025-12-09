# DD-F086: Tavily Web Search Integration

**Status**: Draft
**Author**: Claude Code
**Created**: 2025-12-09
**Last Updated**: 2025-12-09
**Estimated Effort**: 2-3 days
**Workflow**: Workflow A (Full Pipeline) - Minor schema change + new integration

---

## 1. Executive Summary

This design document specifies the integration of Tavily web search API into PodForger's topic research pipeline. Tavily will enrich podcast topics with real-time web research, providing additional context and sources for script generation.

### 1.1 Problem Statement

Currently, PodForger generates podcast topics from RSS feed articles only. This limits the depth and currency of topic coverage. Topics lack:
- Additional context from web sources beyond RSS feeds
- Real-time information on trending developments
- Multiple perspectives from diverse sources
- Source citations for listeners

### 1.2 Solution Overview

1. Integrate Tavily Search API for web research
2. Use existing `topic_search_results` and `topic_research_jobs` tables
3. Add `result_summary` column for LLM-generated summaries
4. Create `TavilyClient` service for API communication
5. Create `TopicResearchService` to orchestrate search → extract → summarize pipeline
6. Integrate into topic discovery workflow (after topic creation, before script generation)
7. Store URLs, titles, content, and summaries for script generation and user display

### 1.3 Key Benefits

- **Richer Content**: Topics enriched with web research produce better scripts
- **Source Attribution**: Users can see sources used in episode generation
- **Current Information**: Real-time search complements RSS feed data
- **Configurable**: Number of results configurable via `podforger_config`

---

## 2. Requirements

### 2.1 Functional Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-01 | Search Tavily API with topic title/description as query | P0 |
| FR-02 | Fetch top N results (configurable, default 5) | P0 |
| FR-03 | Extract full page content using existing ContentExtractor | P0 |
| FR-04 | Generate LLM summary of each page with topic context | P0 |
| FR-05 | Store URL, title, content, summary in topic_search_results | P0 |
| FR-06 | Track research job status in topic_research_jobs | P0 |
| FR-07 | Integrate with topic discovery (after topic creation) | P0 |
| FR-08 | Make search results available to script generation | P1 |
| FR-09 | Log usage to Langfuse for monitoring | P1 |
| FR-10 | Handle Tavily API errors gracefully (don't block episode) | P1 |

### 2.2 Non-Functional Requirements

| ID | Requirement |
|----|-------------|
| NFR-01 | 85%+ test coverage for new code |
| NFR-02 | Tavily API calls complete within 10 seconds |
| NFR-03 | Content extraction within 30 seconds per page |
| NFR-04 | LLM summarization within 15 seconds per page |
| NFR-05 | Total research time < 3 minutes per topic |
| NFR-06 | TDD mandatory (RED-GREEN-REFACTOR) |

### 2.3 Configuration Requirements

| Config Key | Module | Type | Default | Description |
|------------|--------|------|---------|-------------|
| `tavily_results_count` | `research` | integer | 5 | Number of search results to fetch per topic |
| `tavily_search_depth` | `research` | string | `advanced` | Tavily search depth (basic/advanced) |
| `research_enabled` | `research` | boolean | true | Enable/disable topic research |

### 2.4 Prompt Template Requirements (DD-18 Compliance)

**CRITICAL**: All LLM prompts MUST be stored in the `prompt_templates` table. NO hardcoded prompts allowed.

| Template Name | Type | Description |
|---------------|------|-------------|
| `topic_research_summary` | `research` | Summarizes web page content for topic research |

The prompt template must be:
1. Seeded via SQL file in `database/seed/`
2. Loaded via `PromptTemplateService.get_prompt()`
3. Include all required variables in the `variables` JSON column

---

## 3. Database Schema Changes

### 3.1 Existing Tables (No Changes)

#### Table: `topic_research_jobs`
Already exists with fields:
- `job_id` (PK)
- `topic_id` (FK)
- `llm_config_id` (FK)
- `status`
- `search_queries_generated`
- `search_results_fetched`
- `research_summary`
- `started_at`
- `completed_at`
- `error_message`

#### Table: `topic_search_results`
Already exists with fields:
- `result_id` (PK)
- `topic_id` (FK)
- `search_query`
- `result_title`
- `result_url`
- `result_snippet`
- `result_content`
- `relevance_score`
- `fetched_date`

### 3.2 Schema Enhancement: Add result_summary Column

```sql
-- Add LLM-generated summary column to topic_search_results
ALTER TABLE topic_search_results
ADD COLUMN result_summary TEXT NULL;

-- Add index for efficient lookups by topic
CREATE INDEX IF NOT EXISTS idx_topic_search_results_topic_id
ON topic_search_results(topic_id);

-- Add search provider column for future extensibility
ALTER TABLE topic_search_results
ADD COLUMN search_provider VARCHAR(50) NOT NULL DEFAULT 'tavily';

-- Add position/rank column
ALTER TABLE topic_search_results
ADD COLUMN position INTEGER NULL;
```

### 3.3 db_datamodel.md Update

Update `topic_search_results` table documentation:

```markdown
#### Table: `topic_search_results`
- **Type**: Table
- **Description**: Search results from topic research (Tavily integration F086)

**Fields**:
| Field           | Type                     | Nullable | Default  | Description                       |
|-----------------|--------------------------|----------|----------|-----------------------------------|
| result_id       | INTEGER (PK)             | NO       | auto     | Primary key                       |
| topic_id        | INTEGER (FK)             | NO       | -        | Foreign key to topics             |
| search_query    | VARCHAR(500)             | NO       | -        | Search query used                 |
| search_provider | VARCHAR(50)              | NO       | 'tavily' | Search provider (tavily, etc.)    |
| result_title    | VARCHAR(500)             | NO       | -        | Result title                      |
| result_url      | TEXT                     | NO       | -        | Result URL                        |
| result_snippet  | TEXT                     | YES      | NULL     | Result snippet from search API    |
| result_content  | TEXT                     | YES      | NULL     | Full extracted page content       |
| result_summary  | TEXT                     | YES      | NULL     | LLM-generated summary for scripts |
| relevance_score | INTEGER                  | YES      | NULL     | Relevance score (0-100)           |
| position        | INTEGER                  | YES      | NULL     | Position in search results        |
| fetched_date    | TIMESTAMP WITH TIME ZONE | NO       | now()    | Fetch timestamp                   |

**Indexes**:
- PRIMARY KEY: `pk_topic_search_results` on (result_id)
- INDEX: `idx_topic_search_results_topic_id` on (topic_id)

**Foreign Keys**:
- topic_id → topics(topic_id) ON DELETE CASCADE
```

---

## 4. Architecture

### 4.1 Component Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         TOPIC RESEARCH PIPELINE                          │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  TopicDiscoveryService                                                   │
│         │                                                                │
│         ▼                                                                │
│  ┌──────────────┐    ┌─────────────────┐    ┌──────────────────────┐   │
│  │    Topic     │───▶│ TopicResearch   │───▶│  topic_research_jobs │   │
│  │   Created    │    │    Service      │    │      (status)        │   │
│  └──────────────┘    └────────┬────────┘    └──────────────────────┘   │
│                               │                                          │
│                    ┌──────────┼──────────┐                              │
│                    ▼          ▼          ▼                              │
│             ┌───────────┐ ┌────────┐ ┌─────────────┐                    │
│             │  Tavily   │ │Content │ │    LLM      │                    │
│             │  Client   │ │Extract │ │ Summarizer  │                    │
│             └─────┬─────┘ └───┬────┘ └──────┬──────┘                    │
│                   │           │             │                            │
│                   ▼           ▼             ▼                            │
│             ┌─────────────────────────────────────┐                     │
│             │       topic_search_results          │                     │
│             │  (url, title, content, summary)     │                     │
│             └─────────────────────────────────────┘                     │
│                               │                                          │
│                               ▼                                          │
│                    ┌──────────────────────┐                             │
│                    │  ScriptGeneration    │                             │
│                    │  (uses summaries)    │                             │
│                    └──────────────────────┘                             │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

### 4.2 Service Components

#### TavilyClient (`backend/app/services/tavily_client.py`)
- Wrapper for Tavily Search API
- Handles authentication, rate limiting, error handling
- Returns structured search results

#### TopicResearchService (`backend/app/services/topic_research_service.py`)
- Orchestrates the research pipeline
- Creates research job, tracks status
- Calls TavilyClient → ContentExtractor → LLM Summarizer
- Stores results in topic_search_results

#### Integration Points
- `TopicDiscoveryService.discover_topics()` → calls research after topic creation
- `ScriptGenerationService` → reads topic_search_results for script context

---

## 5. API Specification

### 5.1 Tavily API Integration

**Endpoint**: `https://api.tavily.com/search`
**Method**: POST
**Authentication**: API Key in request body

**Request**:
```json
{
    "api_key": "tvly-xxxxx",
    "query": "AI regulation European Union 2025",
    "search_depth": "advanced",
    "max_results": 5,
    "include_answer": false,
    "include_raw_content": false
}
```

**Response**:
```json
{
    "query": "AI regulation European Union 2025",
    "results": [
        {
            "title": "EU AI Act: What You Need to Know",
            "url": "https://example.com/eu-ai-act",
            "content": "The European Union's AI Act...",
            "score": 0.95
        }
    ]
}
```

### 5.2 Internal Service Interface

```python
class TavilyClient:
    async def search(
        self,
        query: str,
        max_results: int = 5,
        search_depth: str = "advanced"
    ) -> list[TavilySearchResult]:
        """
        Execute Tavily search and return results.

        Args:
            query: Search query string
            max_results: Maximum results to return (1-10)
            search_depth: 'basic' or 'advanced'

        Returns:
            List of TavilySearchResult objects

        Raises:
            TavilyAPIError: If API call fails
            TavilyRateLimitError: If rate limited
        """

class TopicResearchService:
    async def research_topic(
        self,
        topic_id: int,
        force_refresh: bool = False
    ) -> TopicResearchJob:
        """
        Execute full research pipeline for a topic.

        Pipeline:
        1. Create/update research job
        2. Generate search query from topic
        3. Call Tavily API
        4. Extract full content for each result
        5. Generate LLM summary for each result
        6. Store results
        7. Update job status

        Args:
            topic_id: Topic to research
            force_refresh: Re-research even if results exist

        Returns:
            TopicResearchJob with status
        """
```

---

## 6. Implementation Details

### 6.1 TavilyClient Service

**File**: `backend/app/services/tavily_client.py`

```python
"""
Tavily Search API Client.

Provides web search capabilities for topic research.
"""

from dataclasses import dataclass
from typing import Any

import httpx
from structlog import get_logger

from app.core.config import settings
from app.core.langfuse_client import langfuse_client

logger = get_logger(__name__)

TAVILY_API_URL = "https://api.tavily.com/search"


@dataclass
class TavilySearchResult:
    """Single search result from Tavily."""
    title: str
    url: str
    content: str  # Snippet from Tavily
    score: float  # Relevance score (0-1)
    position: int  # Rank in results


class TavilyAPIError(Exception):
    """Tavily API error."""
    pass


class TavilyRateLimitError(TavilyAPIError):
    """Tavily rate limit exceeded."""
    pass


class TavilyClient:
    """
    Client for Tavily Search API.

    Handles authentication, request/response, error handling,
    and observability via Langfuse.
    """

    def __init__(self, api_key: str | None = None):
        """
        Initialize Tavily client.

        Args:
            api_key: Tavily API key (defaults to settings.TAVILY_API_KEY)
        """
        self.api_key = api_key or settings.TAVILY_API_KEY
        if not self.api_key:
            raise ValueError("TAVILY_API_KEY not configured")

    async def search(
        self,
        query: str,
        max_results: int = 5,
        search_depth: str = "advanced"
    ) -> list[TavilySearchResult]:
        """
        Execute Tavily search.

        Args:
            query: Search query
            max_results: Max results (1-10)
            search_depth: 'basic' or 'advanced'

        Returns:
            List of TavilySearchResult

        Raises:
            TavilyAPIError: On API errors
            TavilyRateLimitError: On rate limit
        """
        # Log to Langfuse
        trace = langfuse_client.create_trace(
            name="tavily_search",
            metadata={"query": query, "max_results": max_results},
            tags=["tavily", "search"]
        )

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    TAVILY_API_URL,
                    json={
                        "api_key": self.api_key,
                        "query": query,
                        "search_depth": search_depth,
                        "max_results": max_results,
                        "include_answer": False,
                        "include_raw_content": False
                    }
                )

                if response.status_code == 429:
                    raise TavilyRateLimitError("Tavily rate limit exceeded")

                if response.status_code != 200:
                    raise TavilyAPIError(
                        f"Tavily API error: {response.status_code} - {response.text}"
                    )

                data = response.json()

                results = [
                    TavilySearchResult(
                        title=r.get("title", ""),
                        url=r.get("url", ""),
                        content=r.get("content", ""),
                        score=r.get("score", 0.0),
                        position=idx + 1
                    )
                    for idx, r in enumerate(data.get("results", []))
                ]

                logger.info(
                    "tavily_search_complete",
                    query=query,
                    results_count=len(results)
                )

                return results

        except httpx.TimeoutException:
            logger.error("tavily_search_timeout", query=query)
            raise TavilyAPIError("Tavily search timed out")
```

### 6.2 TopicResearchService

**File**: `backend/app/services/topic_research_service.py`

```python
"""
Topic Research Service.

Orchestrates the topic research pipeline:
Search → Extract → Summarize → Store
"""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from structlog import get_logger

from app.core.langfuse_client import langfuse_client
from app.models import Topic, TopicResearchJob, TopicSearchResult
from app.services.config_service import ConfigService
from app.services.content_extractor import ContentExtractor
from app.services.llm_clients.ollama_client import OllamaClient
from app.services.prompt_template_service import PromptTemplateService
from app.services.tavily_client import TavilyClient, TavilyAPIError

logger = get_logger(__name__)


class TopicResearchService:
    """
    Orchestrates topic research pipeline.

    Pipeline stages:
    1. Generate search query from topic
    2. Search via Tavily API
    3. Extract full content from each URL
    4. Summarize each page with LLM
    5. Store results in database
    """

    # Job status constants
    STATUS_PENDING = "pending"
    STATUS_SEARCHING = "searching"
    STATUS_EXTRACTING = "extracting"
    STATUS_SUMMARIZING = "summarizing"
    STATUS_COMPLETED = "completed"
    STATUS_FAILED = "failed"

    def __init__(
        self,
        db: AsyncSession,
        tavily_client: TavilyClient | None = None,
        content_extractor: ContentExtractor | None = None
    ):
        """
        Initialize topic research service.

        Args:
            db: Database session
            tavily_client: Optional Tavily client (for testing)
            content_extractor: Optional content extractor (for testing)
        """
        self.db = db
        self.tavily_client = tavily_client or TavilyClient()
        self.content_extractor = content_extractor or ContentExtractor()
        self.config_service = ConfigService(db)
        self.prompt_service = PromptTemplateService(db)

    async def research_topic(
        self,
        topic_id: int,
        force_refresh: bool = False
    ) -> TopicResearchJob:
        """
        Execute full research pipeline for topic.

        Args:
            topic_id: Topic to research
            force_refresh: Re-research even if results exist

        Returns:
            TopicResearchJob with final status
        """
        # Check if research enabled
        enabled = await self.config_service.get_config_value(
            "research", "research_enabled", default=True
        )
        if not enabled:
            logger.info("research_disabled", topic_id=topic_id)
            return None

        # Get topic
        topic = await self.db.get(Topic, topic_id)
        if not topic:
            raise ValueError(f"Topic {topic_id} not found")

        # Check for existing results (unless force_refresh)
        if not force_refresh:
            existing = await self._get_existing_results(topic_id)
            if existing:
                logger.info(
                    "research_exists",
                    topic_id=topic_id,
                    results_count=len(existing)
                )
                return None

        # Create research job
        job = TopicResearchJob(
            topic_id=topic_id,
            status=self.STATUS_PENDING,
            started_at=datetime.now(UTC),
            search_queries_generated=0,
            search_results_fetched=0
        )
        self.db.add(job)
        await self.db.commit()
        await self.db.refresh(job)

        try:
            # Stage 1: Search
            job.status = self.STATUS_SEARCHING
            await self.db.commit()

            search_query = self._build_search_query(topic)
            max_results = await self.config_service.get_config_value(
                "research", "tavily_results_count", default=5
            )
            search_depth = await self.config_service.get_config_value(
                "research", "tavily_search_depth", default="advanced"
            )

            search_results = await self.tavily_client.search(
                query=search_query,
                max_results=max_results,
                search_depth=search_depth
            )

            job.search_queries_generated = 1
            job.search_results_fetched = len(search_results)
            await self.db.commit()

            # Stage 2: Extract content
            job.status = self.STATUS_EXTRACTING
            await self.db.commit()

            for result in search_results:
                await self._process_search_result(
                    topic_id=topic_id,
                    topic=topic,
                    search_query=search_query,
                    result=result
                )

            # Stage 3: Complete
            job.status = self.STATUS_COMPLETED
            job.completed_at = datetime.now(UTC)
            await self.db.commit()

            logger.info(
                "research_completed",
                topic_id=topic_id,
                job_id=job.job_id,
                results_count=len(search_results)
            )

            return job

        except TavilyAPIError as e:
            job.status = self.STATUS_FAILED
            job.error_message = str(e)
            job.completed_at = datetime.now(UTC)
            await self.db.commit()

            logger.error(
                "research_failed",
                topic_id=topic_id,
                error=str(e)
            )

            # Don't raise - research failure shouldn't block episode
            return job

        except Exception as e:
            job.status = self.STATUS_FAILED
            job.error_message = str(e)
            job.completed_at = datetime.now(UTC)
            await self.db.commit()

            logger.error(
                "research_failed_unexpected",
                topic_id=topic_id,
                error=str(e)
            )
            raise

    async def _process_search_result(
        self,
        topic_id: int,
        topic: Topic,
        search_query: str,
        result
    ) -> TopicSearchResult:
        """Process single search result: extract content and summarize."""

        # Extract full content
        content_data = await self.content_extractor.extract_content(result.url)
        full_content = content_data.get("content", "") if content_data else ""

        # Generate summary with LLM
        summary = await self._generate_summary(
            topic=topic,
            url=result.url,
            title=result.title,
            content=full_content or result.content
        )

        # Store result
        search_result = TopicSearchResult(
            topic_id=topic_id,
            search_query=search_query,
            result_title=result.title,
            result_url=result.url,
            result_snippet=result.content,
            result_content=full_content,
            result_summary=summary,
            relevance_score=int(result.score * 100),
            position=result.position
        )
        self.db.add(search_result)
        await self.db.commit()

        return search_result

    def _build_search_query(self, topic: Topic) -> str:
        """Build search query from topic."""
        # Use topic title, optionally enhanced with description
        query = topic.topic_title
        if topic.topic_description:
            # Add key terms from description (first 100 chars)
            query = f"{query} {topic.topic_description[:100]}"
        return query

    async def _generate_summary(
        self,
        topic: Topic,
        url: str,
        title: str,
        content: str
    ) -> str:
        """
        Generate LLM summary of page content for topic context.

        IMPORTANT: Uses prompt_templates table per DD-18 guidelines.
        Template name: 'topic_research_summary'
        """

        # Truncate content if too long
        max_content_length = 8000
        if len(content) > max_content_length:
            content = content[:max_content_length] + "..."

        try:
            # Load prompt from database (DD-18 compliance - NO hardcoded prompts)
            prompt = await self.prompt_service.get_prompt(
                template_name="topic_research_summary",
                variables={
                    "topic_title": topic.topic_title,
                    "topic_description": topic.topic_description or "",
                    "page_title": title,
                    "page_url": url,
                    "page_content": content
                }
            )

            # Use Ollama for summarization (cost-effective)
            client = OllamaClient(
                model_name="gemma3:12b",
                api_endpoint="http://iw-dev-01:11434"
            )

            response = await client.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=500
            )

            return response.get("content", "")

        except Exception as e:
            logger.warning(
                "summary_generation_failed",
                url=url,
                error=str(e)
            )
            # Return empty summary on failure
            return ""

    async def _get_existing_results(
        self,
        topic_id: int
    ) -> list[TopicSearchResult]:
        """Get existing search results for topic."""
        result = await self.db.execute(
            select(TopicSearchResult)
            .where(TopicSearchResult.topic_id == topic_id)
        )
        return list(result.scalars().all())

    async def get_research_for_script(
        self,
        topic_id: int
    ) -> list[dict]:
        """
        Get research results formatted for script generation.

        Returns list of dicts with:
        - url, title, summary (for script context)
        """
        results = await self._get_existing_results(topic_id)

        return [
            {
                "url": r.result_url,
                "title": r.result_title,
                "summary": r.result_summary or r.result_snippet or "",
                "relevance_score": r.relevance_score
            }
            for r in results
            if r.result_summary or r.result_snippet
        ]
```

### 6.3 Configuration Updates

**File**: `backend/app/core/config.py` - Add:

```python
# Tavily Search API (F086)
TAVILY_API_KEY: str | None = None
```

**Seed SQL**: `database/seed/017_tavily_config.sql`

```sql
-- F086: Tavily Research Configuration
-- Run after: all base seed files

-- Configuration settings
INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES
    ('research', 'research_enabled', 'true', 'boolean', 'Enable/disable topic research via web search', true),
    ('research', 'tavily_results_count', '5', 'integer', 'Number of search results to fetch per topic (1-10)', true),
    ('research', 'tavily_search_depth', 'advanced', 'string', 'Tavily search depth: basic or advanced', true)
ON CONFLICT (module, config_key) DO UPDATE SET
    config_value = EXCLUDED.config_value,
    description = EXCLUDED.description;

-- CRITICAL: Prompt template for topic research summary (DD-18 compliance)
-- All LLM prompts MUST be in prompt_templates table, NOT hardcoded
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'topic_research_summary',
    'research',
    'Summarizes web page content for topic research to use in podcast scripts',
    NULL,
    'Summarize the following web page content in 2-3 paragraphs.
Focus on information relevant to the podcast topic: "{topic_title}"

Topic Context: {topic_description}

The summary will be used to help write a podcast script, so:
- Extract key facts, statistics, and quotes
- Note any expert opinions or official statements
- Highlight recent developments or news
- Focus on information that would be interesting to podcast listeners

Web Page Title: {page_title}
URL: {page_url}

Content:
{page_content}

Provide a concise, informative summary:',
    '{"topic_title": "string", "topic_description": "string", "page_title": "string", "page_url": "string", "page_content": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO NOTHING;
```

### 6.4 Model Updates

**File**: `backend/app/models/llm_extended.py`

Add `result_summary`, `search_provider`, and `position` columns to TopicSearchResult:

```python
class TopicSearchResult(Base):
    """Web search results for topics."""

    __tablename__ = "topic_search_results"

    # Primary Key
    result_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    topic_id = Column(
        Integer, ForeignKey("topics.topic_id", ondelete="CASCADE"), nullable=False
    )

    # Search metadata
    search_query = Column(String(500), nullable=False)
    search_provider = Column(String(50), nullable=False, server_default="tavily")  # NEW

    # Result data
    result_title = Column(String(500), nullable=False)
    result_url = Column(Text, nullable=False)
    result_snippet = Column(Text, nullable=True)
    result_content = Column(Text, nullable=True)
    result_summary = Column(Text, nullable=True)  # NEW: LLM-generated summary

    # Relevance
    relevance_score = Column(Integer, nullable=True)
    position = Column(Integer, nullable=True)  # NEW: Rank in results

    # Timestamp
    fetched_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
```

---

## 7. Integration Points

### 7.1 TopicDiscoveryService Integration

**File**: `backend/app/services/topic_discovery_service.py`

Add research call after topic creation:

```python
async def discover_topics(
    self,
    podcast_id: int,
    articles: list[tuple[RSSArticle, RSSArticleClassification]],
    target_count: int = 3,
) -> list[Topic]:
    """Discover topics from classified articles using LLM."""

    # ... existing topic creation logic ...

    # NEW: Research each topic
    from app.services.topic_research_service import TopicResearchService

    research_service = TopicResearchService(self.db)

    for topic in topics:
        try:
            await research_service.research_topic(topic.topic_id)
        except Exception as e:
            # Log but don't fail - research is enhancement, not requirement
            logger.warning(
                "topic_research_failed",
                topic_id=topic.topic_id,
                error=str(e)
            )

    return topics
```

### 7.2 ScriptGenerationService Integration

The script generation service should query `topic_search_results` to include research context:

```python
# In script generation, before calling LLM:
research_service = TopicResearchService(self.db)
research_context = await research_service.get_research_for_script(topic_id)

# Include in prompt:
if research_context:
    research_text = "\n\nAdditional Research Sources:\n"
    for r in research_context:
        research_text += f"- {r['title']}: {r['summary']}\n"
    prompt += research_text
```

---

## 8. Error Handling

### 8.1 Graceful Degradation

Research failures should NOT block episode generation:

| Error | Handling |
|-------|----------|
| Tavily API error | Log, mark job failed, continue without research |
| Rate limit | Log, mark job failed, continue without research |
| Content extraction timeout | Skip that URL, continue with others |
| LLM summarization failure | Store result without summary |
| No API key configured | Skip research entirely, log warning |

### 8.2 Monitoring & Alerts

Log to Langfuse:
- Each Tavily API call (query, results count, latency)
- Each content extraction (URL, success/fail, word count)
- Each LLM summarization (topic, latency, tokens)
- Research job completion (topic_id, status, duration)

Alert conditions (via Langfuse):
- Tavily API error rate > 10%
- Average research time > 3 minutes
- Monthly query count approaching 1000

---

## 9. Testing Strategy

### 9.1 Unit Tests

**File**: `backend/tests/unit/services/test_tavily_client.py`
- Test search with mocked HTTP responses
- Test error handling (rate limit, timeout, API error)
- Test result parsing

**File**: `backend/tests/unit/services/test_topic_research_service.py`
- Test full pipeline with mocked dependencies
- Test status transitions
- Test error handling and graceful degradation
- Test config service integration

### 9.2 Integration Tests

**File**: `backend/tests/integration/services/test_topic_research_integration.py`
- Test with real database (test DB)
- Test job creation and status updates
- Test result storage
- Test duplicate prevention (force_refresh=False)

### 9.3 Test Coverage Requirements

- Unit tests: 90%+ coverage
- Integration tests: Key workflows covered
- Overall: 85%+ coverage

---

## 10. Deployment & Configuration

### 10.1 Environment Variables

```bash
# backend/.env
TAVILY_API_KEY=tvly-your-api-key-here
```

### 10.2 Migration Checklist

1. Run Alembic migration for schema changes
2. Run seed SQL for config values
3. Add TAVILY_API_KEY to environment
4. Verify Langfuse integration
5. Test with single topic

### 10.3 Rollback Procedure

1. Disable research: Set `research_enabled=false` in podforger_config
2. If needed, run Alembic downgrade
3. Remove TAVILY_API_KEY from environment

---

## 11. Future Enhancements

| Enhancement | Priority | Description |
|-------------|----------|-------------|
| Multiple search providers | P2 | Add Google, Bing as alternatives |
| Search result caching | P2 | Cache results for duplicate queries |
| User-visible sources | P1 | Display research sources in episode UI |
| Search query refinement | P3 | Use LLM to generate better queries |
| Cost tracking table | P2 | Track API costs per search |

---

## 12. Appendix

### 12.1 Tavily API Documentation

- API Docs: https://docs.tavily.com/
- Pricing: 1000 free queries/month, then $0.01/query
- Rate Limits: 100 requests/minute (free tier)

### 12.2 Related Documents

- `docs/db_datamodel.md` - Database schema
- `docs/AI_DEVELOPMENT_STRATEGY.md` - Development workflow
- `backend/app/services/content_extractor.py` - Content extraction
- `backend/app/services/topic_discovery_service.py` - Topic discovery

---

**Document Version**: 1.0
**Created**: 2025-12-09
**Owner**: PodForger Team
