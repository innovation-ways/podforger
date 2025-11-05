# Design Document: RSS Feed Retrieval & Tracking

**Document ID**: `DD-04-RSS-Feed-Retrieval-Tracking`
**Task/Issue ID**: `1.4.1, 1.4.2, 1.4.3`
**Author**: AI Agent
**Created**: 2025-10-25
**Last Updated**: 2025-10-25
**Status**: `DRAFT`

---

## Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 0.1 | 2025-10-25 | AI Agent | Initial stub created |

---

## Tasks Covered

This design document covers the following Phase 1 tasks:

| Task ID | Task Name | Complexity |
|---------|-----------|------------|
| 1.4.1 | RSS Feed Fetching | M |
| 1.4.2 | Article Content Extraction | M |
| 1.4.3 | RSS Fetch Job Tracking | S |

**Total Complexity**: Medium (M)
**Priority**: 🟡 HIGH (core content source)

---

## Brief Description

Complete RSS feed processing pipeline including:
- RSS feed parsing with feedparser
- Article deduplication logic
- Full content extraction via Trafilatura API (home server)
- Rate limiting per domain
- Fetch job tracking in rss_fetch_jobs table
- Metrics collection (new/duplicate/error counts)

---

## Dependencies

**External Dependencies**:
- DD-03 (uses task queue for async RSS fetching)
- DD-01 (needs rss_sources, rss_articles, rss_fetch_jobs models)

**Internal Dependencies**:
- `docs/db_datamodel.md` (RSS tables)
- `docs/api-design.md` (RSS endpoints)
- Trafilatura API running on home server

**Blocks**:
- DD-05 (Classification needs articles with full content)

---

## 1. Overview and Context

### 1.1 Purpose

This design document specifies the complete RSS feed processing pipeline for PodForger, covering feed fetching, article extraction, content enrichment, and deduplication. This system is the **primary content source** for the entire podcast generation workflow.

### 1.2 Scope

**In Scope**:
- RSS feed parsing using feedparser library
- Article metadata extraction and storage
- Full article content extraction via Trafilatura API
- Article deduplication logic (URL-based and content-based)
- Fetch job tracking and metrics collection
- Domain-based rate limiting
- Integration with DD-03 task queue for async processing
- Error handling and retry logic for failed fetches

**Out of Scope**:
- Article classification (covered in DD-05)
- Topic discovery (covered in DD-06)
- Podcast configuration management (covered in DD-11)
- RSS source CRUD endpoints (covered in DD-09)

### 1.3 System Context

RSS feed retrieval is the **first stage** in the content pipeline:

```
RSS Feeds → [DD-04 Fetch & Extract] → Articles DB
                                          ↓
                                    [DD-05 Classification]
                                          ↓
                                    Classified Articles
                                          ↓
                                    [DD-06 Topic Discovery]
                                          ↓
                                    [DD-07/08 Episode Generation]
```

**Key Integration Points**:
- **DD-03 Task Queue**: Enqueues "rss_fetch_all" and "rss_fetch_single" tasks
- **DD-05 Classification**: Consumes articles with full_content populated
- **Trafilatura API**: External service for full content extraction (home server)

---

## 2. Goals and Success Criteria

### 2.1 Functional Goals

| Goal | Description | Success Metric |
|------|-------------|----------------|
| **Feed Parsing** | Parse RSS/Atom feeds reliably | >99% parse success rate |
| **Content Extraction** | Extract full article text (1500+ words) | >90% successful extraction |
| **Deduplication** | Prevent duplicate articles | <0.1% duplicate rate |
| **Rate Limiting** | Respect domain fetch limits | Zero rate limit violations |
| **Job Tracking** | Record all fetch attempts | 100% job tracking coverage |

### 2.2 Non-Functional Goals

| Goal | Description | Target |
|------|-------------|--------|
| **Reliability** | Graceful handling of feed errors | >95% uptime |
| **Performance** | Process feeds without blocking | <10s per feed fetch |
| **Observability** | Track fetch metrics and errors | 100% metric coverage |
| **Scalability** | Handle 50+ feeds per podcast | Linear scaling to 100 feeds |

### 2.3 Success Criteria

**Phase 1 MVP**:
- ✅ Successfully parse 10+ RSS feeds
- ✅ Extract full content from 90%+ articles
- ✅ Zero duplicate articles in database
- ✅ <5 minute lag for 15-minute fetch schedule
- ✅ 100% fetch job tracking with metrics

**Quality Gates**:
- 80%+ test coverage for RSS module
- Zero critical security vulnerabilities
- <2s average fetch latency per article
- Graceful degradation when Trafilatura API unavailable

---

## 3. Database Schema Validation

### 3.1 Schema Review

From DD-01, the following tables support RSS feed retrieval:

#### Table: `rss_sources`

```sql
CREATE TABLE rss_sources (
    source_id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    url VARCHAR(2048) NOT NULL UNIQUE,
    description TEXT,
    fetch_frequency VARCHAR(50) NOT NULL DEFAULT 'hourly',
    last_fetched_at TIMESTAMP WITH TIME ZONE,
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_rss_sources_active ON rss_sources (is_active) WHERE is_active = true;
CREATE INDEX idx_rss_sources_last_fetched ON rss_sources (last_fetched_at);
```

**Validation**: ✅ Schema supports feed tracking and fetch scheduling.

#### Table: `rss_articles`

```sql
CREATE TABLE rss_articles (
    article_id SERIAL PRIMARY KEY,
    source_id INTEGER NOT NULL REFERENCES rss_sources(source_id) ON DELETE CASCADE,
    url VARCHAR(2048) NOT NULL UNIQUE,
    title VARCHAR(500) NOT NULL,
    summary TEXT,
    full_content TEXT,
    author VARCHAR(200),
    published_date TIMESTAMP WITH TIME ZONE,
    fetched_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    content_hash VARCHAR(64),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_rss_articles_source_id ON rss_articles (source_id);
CREATE INDEX idx_rss_articles_published_date ON rss_articles (published_date);
CREATE INDEX idx_rss_articles_fetched_date ON rss_articles (fetched_date);
CREATE UNIQUE INDEX idx_rss_articles_url ON rss_articles (url);
```

**Validation**: ✅ Schema supports article storage, deduplication (url UNIQUE), and content hash tracking.

#### Table: `rss_fetch_jobs`

```sql
CREATE TABLE rss_fetch_jobs (
    job_id SERIAL PRIMARY KEY,
    source_id INTEGER REFERENCES rss_sources(source_id) ON DELETE SET NULL,
    status VARCHAR(50) NOT NULL CHECK (status IN ('pending', 'running', 'completed', 'failed')),
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    error_message TEXT,
    articles_fetched INTEGER DEFAULT 0,
    articles_new INTEGER DEFAULT 0,
    articles_duplicate INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_rss_fetch_jobs_status ON rss_fetch_jobs (status);
CREATE INDEX idx_rss_fetch_jobs_started_at ON rss_fetch_jobs (started_at);
```

**Validation**: ✅ Schema supports fetch job tracking and metrics collection.

### 3.2 Schema Sufficiency

**No schema changes required** - DD-01 database design fully supports RSS feed retrieval requirements.

---

## 4. Test-First Design (TDD)

### 4.1 Core Test Categories

| Category | Focus | Coverage Target |
|----------|-------|-----------------|
| **Feed Parsing** | feedparser integration | 90%+ |
| **Content Extraction** | Trafilatura API calls | 85%+ |
| **Deduplication** | URL and content hash logic | 100% |
| **Rate Limiting** | Domain throttling | 95%+ |
| **Job Tracking** | Metrics collection | 100% |
| **Error Handling** | Malformed feeds, network errors | 90%+ |

### 4.2 Test Examples

#### Test: RSS Feed Parsing

```python
import pytest
from datetime import datetime
from backend.services.rss_service import RSSFeedService
from backend.models import RSSSource, RSSArticle

@pytest.mark.asyncio
async def test_parse_rss_feed_techcrunch(db_session, mock_httpx_client):
    """Test parsing TechCrunch RSS feed"""
    # Arrange
    source = RSSSource(
        name="TechCrunch",
        url="https://techcrunch.com/feed/",
        fetch_frequency="hourly"
    )
    db_session.add(source)
    await db_session.commit()
    await db_session.refresh(source)

    # Mock RSS feed XML response
    feed_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0">
      <channel>
        <title>TechCrunch</title>
        <item>
          <title>AI Breakthrough in Healthcare</title>
          <link>https://techcrunch.com/2025/10/25/ai-healthcare/</link>
          <description>New AI model predicts diseases...</description>
          <pubDate>Fri, 25 Oct 2025 10:00:00 GMT</pubDate>
          <author>John Doe</author>
        </item>
      </channel>
    </rss>"""

    mock_httpx_client.get.return_value = MockResponse(200, feed_xml)

    # Act
    service = RSSFeedService(db_session, http_client=mock_httpx_client)
    result = await service.fetch_feed(source.source_id)

    # Assert
    assert result["status"] == "completed"
    assert result["articles_new"] == 1
    assert result["articles_duplicate"] == 0

    # Verify article stored in database
    articles = await db_session.execute(
        select(RSSArticle).where(RSSArticle.source_id == source.source_id)
    )
    article = articles.scalar_one()
    assert article.title == "AI Breakthrough in Healthcare"
    assert article.url == "https://techcrunch.com/2025/10/25/ai-healthcare/"
    assert article.author == "John Doe"
    assert article.summary is not None

@pytest.mark.asyncio
async def test_parse_invalid_feed_returns_error(db_session, mock_httpx_client):
    """Test handling of malformed RSS feed"""
    # Arrange
    source = RSSSource(name="Bad Feed", url="https://example.com/bad-feed/")
    db_session.add(source)
    await db_session.commit()

    mock_httpx_client.get.return_value = MockResponse(200, "<invalid>xml</broken>")

    # Act
    service = RSSFeedService(db_session, http_client=mock_httpx_client)
    result = await service.fetch_feed(source.source_id)

    # Assert
    assert result["status"] == "failed"
    assert "parse error" in result["error_message"].lower()
    assert result["articles_new"] == 0
```

#### Test: Article Deduplication

```python
@pytest.mark.asyncio
async def test_duplicate_article_url_not_stored(db_session):
    """Test that articles with duplicate URLs are not stored"""
    # Arrange
    source = RSSSource(name="Test", url="https://example.com/feed/")
    db_session.add(source)
    await db_session.commit()

    # Create existing article
    existing_article = RSSArticle(
        source_id=source.source_id,
        url="https://example.com/article-1",
        title="Original Article",
        summary="Original content"
    )
    db_session.add(existing_article)
    await db_session.commit()

    # Act - Try to add duplicate URL
    service = RSSFeedService(db_session)
    result = await service.store_article(
        source_id=source.source_id,
        url="https://example.com/article-1",  # Same URL
        title="Duplicate Article",
        summary="Different content"
    )

    # Assert
    assert result["is_duplicate"] is True
    assert result["duplicate_reason"] == "url"

    # Verify only one article exists
    count = await db_session.scalar(
        select(func.count()).select_from(RSSArticle)
        .where(RSSArticle.url == "https://example.com/article-1")
    )
    assert count == 1

@pytest.mark.asyncio
async def test_duplicate_content_hash_not_stored(db_session):
    """Test content-based deduplication using SHA-256 hash"""
    # Arrange
    source = RSSSource(name="Test", url="https://example.com/feed/")
    db_session.add(source)
    await db_session.commit()

    content = "This is the article content that will be hashed."
    content_hash = hashlib.sha256(content.encode()).hexdigest()

    # Create existing article with content hash
    existing_article = RSSArticle(
        source_id=source.source_id,
        url="https://example.com/article-1",
        title="Original Article",
        full_content=content,
        content_hash=content_hash
    )
    db_session.add(existing_article)
    await db_session.commit()

    # Act - Try to add article with same content but different URL
    result = await service.store_article(
        source_id=source.source_id,
        url="https://example.com/different-url",  # Different URL
        title="Reposted Article",
        full_content=content,  # Same content
        content_hash=content_hash
    )

    # Assert
    assert result["is_duplicate"] is True
    assert result["duplicate_reason"] == "content_hash"
```

#### Test: Content Extraction

```python
@pytest.mark.asyncio
async def test_extract_full_content_via_trafilatura(db_session, mock_httpx_client):
    """Test full article content extraction using Trafilatura API"""
    # Arrange
    article = RSSArticle(
        source_id=1,
        url="https://techcrunch.com/2025/10/25/ai-healthcare/",
        title="AI Breakthrough",
        summary="Short summary from RSS..."
    )
    db_session.add(article)
    await db_session.commit()

    # Mock Trafilatura API response
    full_content = "This is the full article content extracted by Trafilatura. " * 100  # 1500+ words
    mock_httpx_client.post.return_value = MockResponse(200, {
        "content": full_content,
        "title": "AI Breakthrough in Healthcare",
        "author": "Jane Smith",
        "date": "2025-10-25"
    })

    # Act
    service = RSSFeedService(db_session, http_client=mock_httpx_client)
    await service.extract_full_content(article.article_id)

    # Assert
    await db_session.refresh(article)
    assert article.full_content is not None
    assert len(article.full_content) > 1000  # At least 1000 characters
    assert article.content_hash is not None  # SHA-256 hash computed

    # Verify Trafilatura API called correctly
    mock_httpx_client.post.assert_called_once()
    call_args = mock_httpx_client.post.call_args
    assert call_args[0][0] == "http://homeserver.local:8080/extract"
    assert call_args[1]["json"]["url"] == article.url
```

#### Test: Rate Limiting

```python
@pytest.mark.asyncio
async def test_rate_limiting_enforced_per_domain(db_session, mock_httpx_client):
    """Test that rate limiting prevents excessive requests to same domain"""
    # Arrange
    sources = [
        RSSSource(name=f"Source {i}", url=f"https://example.com/feed{i}/")
        for i in range(5)
    ]
    for source in sources:
        db_session.add(source)
    await db_session.commit()

    # Act
    service = RSSFeedService(db_session, http_client=mock_httpx_client)
    service.rate_limiter.set_limit("example.com", max_requests=2, window_seconds=60)

    results = []
    for source in sources:
        result = await service.fetch_feed(source.source_id)
        results.append(result)

    # Assert
    successful = [r for r in results if r["status"] == "completed"]
    rate_limited = [r for r in results if r["status"] == "rate_limited"]

    assert len(successful) == 2  # Only 2 requests allowed
    assert len(rate_limited) == 3  # Remaining 3 blocked
```

#### Test: Fetch Job Tracking

```python
@pytest.mark.asyncio
async def test_fetch_job_metrics_recorded(db_session, mock_httpx_client):
    """Test that fetch job metrics are accurately recorded"""
    # Arrange
    source = RSSSource(name="Test", url="https://example.com/feed/")
    db_session.add(source)
    await db_session.commit()

    # Mock feed with 3 new articles and 2 duplicates
    feed_xml = create_mock_feed_xml(articles=5)
    mock_httpx_client.get.return_value = MockResponse(200, feed_xml)

    # Pre-create 2 duplicate articles
    for i in range(2):
        article = RSSArticle(
            source_id=source.source_id,
            url=f"https://example.com/article-{i}",
            title=f"Existing Article {i}"
        )
        db_session.add(article)
    await db_session.commit()

    # Act
    service = RSSFeedService(db_session, http_client=mock_httpx_client)
    await service.fetch_feed(source.source_id)

    # Assert - Verify fetch job recorded
    job = await db_session.scalar(
        select(RSSFetchJob)
        .where(RSSFetchJob.source_id == source.source_id)
        .order_by(RSSFetchJob.created_at.desc())
    )

    assert job is not None
    assert job.status == "completed"
    assert job.articles_fetched == 5
    assert job.articles_new == 3
    assert job.articles_duplicate == 2
    assert job.completed_at is not None
    assert job.error_message is None
```

### 4.3 Test Fixtures

```python
# tests/conftest.py

import pytest
from httpx import AsyncClient, Response

class MockResponse:
    def __init__(self, status_code: int, content):
        self.status_code = status_code
        self._content = content

    @property
    def text(self):
        if isinstance(self._content, str):
            return self._content
        return ""

    def json(self):
        if isinstance(self._content, dict):
            return self._content
        raise ValueError("Not JSON")

@pytest.fixture
def mock_httpx_client(mocker):
    """Mock httpx.AsyncClient for HTTP requests"""
    client = mocker.MagicMock(spec=AsyncClient)
    return client

@pytest.fixture
def sample_rss_feed_xml():
    """Sample RSS 2.0 feed XML"""
    return """<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0">
      <channel>
        <title>Test Feed</title>
        <link>https://example.com</link>
        <description>Test RSS Feed</description>
        <item>
          <title>Test Article</title>
          <link>https://example.com/article-1</link>
          <description>Test description</description>
          <pubDate>Fri, 25 Oct 2025 10:00:00 GMT</pubDate>
        </item>
      </channel>
    </rss>"""

@pytest.fixture
def sample_atom_feed_xml():
    """Sample Atom 1.0 feed XML"""
    return """<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <title>Test Atom Feed</title>
      <link href="https://example.com"/>
      <entry>
        <title>Test Article</title>
        <link href="https://example.com/article-1"/>
        <summary>Test summary</summary>
        <published>2025-10-25T10:00:00Z</published>
      </entry>
    </feed>"""
```

---

## 5. Detailed Implementation Design

### 5.1 Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     RSS Feed Processing Pipeline                 │
└─────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
                    ┌────────────────────────┐
                    │  APScheduler (DD-03)   │
                    │  Cron: */15 * * * *    │
                    └────────────────────────┘
                                 │
                                 ▼
                    ┌────────────────────────┐
                    │  Enqueue rss_fetch_all │
                    │  Task (Task Queue)     │
                    └────────────────────────┘
                                 │
                                 ▼
                    ┌────────────────────────┐
                    │  Worker: Dequeue Task  │
                    └────────────────────────┘
                                 │
                                 ▼
                    ┌────────────────────────┐
                    │  RSSFeedService        │
                    │  fetch_all_feeds()     │
                    └────────────────────────┘
                                 │
                ┌────────────────┴────────────────┐
                │                                  │
                ▼                                  ▼
   ┌─────────────────────┐           ┌─────────────────────┐
   │  For each feed:     │           │  Rate Limiter       │
   │  fetch_feed()       │◄──────────┤  Check domain limit │
   └─────────────────────┘           └─────────────────────┘
                │
                ▼
   ┌─────────────────────┐
   │  feedparser.parse() │
   │  (RSS/Atom)         │
   └─────────────────────┘
                │
                ▼
   ┌─────────────────────┐
   │  For each item:     │
   │  check_duplicate()  │
   └─────────────────────┘
                │
         ┌──────┴──────┐
         │              │
    Duplicate?         New?
         │              │
         ▼              ▼
   [Skip, count]  ┌────────────────────┐
                  │  Store article     │
                  │  (metadata only)   │
                  └────────────────────┘
                            │
                            ▼
               ┌────────────────────────┐
               │  Enqueue content       │
               │  extraction task       │
               └────────────────────────┘
                            │
                            ▼
               ┌────────────────────────┐
               │  Worker: Extract       │
               │  via Trafilatura API   │
               └────────────────────────┘
                            │
                            ▼
               ┌────────────────────────┐
               │  Update article with   │
               │  full_content + hash   │
               └────────────────────────┘
                            │
                            ▼
               ┌────────────────────────┐
               │  Record fetch job      │
               │  metrics (DB)          │
               └────────────────────────┘
```

### 5.2 Core Components

#### 5.2.1 RSSFeedService

**File**: `backend/services/rss_service.py`

```python
import hashlib
import httpx
import feedparser
import structlog
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from urllib.parse import urlparse

from backend.models import RSSSource, RSSArticle, RSSFetchJob
from backend.services.rate_limiter import RateLimiter
from backend.services.task_queue_service import TaskQueueService

logger = structlog.get_logger(__name__)


class RSSFeedService:
    """Service for fetching and processing RSS feeds"""

    def __init__(
        self,
        session: AsyncSession,
        http_client: Optional[httpx.AsyncClient] = None,
        trafilatura_url: str = "http://homeserver.local:8080/extract"
    ):
        self.session = session
        self.http_client = http_client or httpx.AsyncClient(timeout=30.0)
        self.trafilatura_url = trafilatura_url
        self.rate_limiter = RateLimiter()

    async def fetch_all_feeds(self) -> Dict[str, Any]:
        """Fetch all active RSS feeds"""
        # Get all active sources
        query = select(RSSSource).where(RSSSource.is_active == True)
        result = await self.session.execute(query)
        sources = result.scalars().all()

        logger.info("fetching_all_feeds", source_count=len(sources))

        results = {
            "total_sources": len(sources),
            "successful": 0,
            "failed": 0,
            "rate_limited": 0,
            "total_articles_new": 0,
            "total_articles_duplicate": 0
        }

        # Process each source
        for source in sources:
            try:
                feed_result = await self.fetch_feed(source.source_id)
                
                if feed_result["status"] == "completed":
                    results["successful"] += 1
                    results["total_articles_new"] += feed_result.get("articles_new", 0)
                    results["total_articles_duplicate"] += feed_result.get("articles_duplicate", 0)
                elif feed_result["status"] == "rate_limited":
                    results["rate_limited"] += 1
                else:
                    results["failed"] += 1

            except Exception as e:
                logger.exception("fetch_feed_error", source_id=source.source_id, error=str(e))
                results["failed"] += 1

        logger.info("fetch_all_complete", **results)
        return results

    async def fetch_feed(self, source_id: int) -> Dict[str, Any]:
        """Fetch and process a single RSS feed"""
        # Get source
        source = await self.session.get(RSSSource, source_id)
        if not source:
            return {"status": "failed", "error_message": "Source not found"}

        # Create fetch job
        job = RSSFetchJob(source_id=source_id, status="running", started_at=datetime.utcnow())
        self.session.add(job)
        await self.session.commit()
        await self.session.refresh(job)

        try:
            # Check rate limiting
            domain = urlparse(source.url).netloc
            if not await self.rate_limiter.check_limit(domain):
                job.status = "failed"
                job.error_message = "Rate limit exceeded"
                job.completed_at = datetime.utcnow()
                await self.session.commit()
                logger.warning("rate_limit_exceeded", source_id=source_id, domain=domain)
                return {"status": "rate_limited", "domain": domain}

            # Fetch feed content
            response = await self.http_client.get(source.url)
            response.raise_for_status()

            # Parse feed
            feed = feedparser.parse(response.text)
            if feed.bozo:  # feedparser error flag
                raise ValueError(f"Feed parse error: {feed.bozo_exception}")

            logger.info("feed_parsed", source_id=source_id, entries=len(feed.entries))

            # Process entries
            articles_new = 0
            articles_duplicate = 0

            for entry in feed.entries:
                try:
                    # Extract article metadata
                    article_data = self._extract_article_data(entry, source_id)
                    
                    # Check for duplicates and store
                    result = await self.store_article(**article_data)
                    
                    if result["is_duplicate"]:
                        articles_duplicate += 1
                    else:
                        articles_new += 1
                        
                        # Enqueue content extraction task
                        await self._enqueue_content_extraction(result["article_id"])

                except Exception as e:
                    logger.exception("article_process_error", entry_link=entry.get("link"), error=str(e))
                    continue

            # Update fetch job metrics
            job.status = "completed"
            job.completed_at = datetime.utcnow()
            job.articles_fetched = len(feed.entries)
            job.articles_new = articles_new
            job.articles_duplicate = articles_duplicate

            # Update source last_fetched_at
            source.last_fetched_at = datetime.utcnow()

            await self.session.commit()

            logger.info(
                "feed_fetch_complete",
                source_id=source_id,
                articles_new=articles_new,
                articles_duplicate=articles_duplicate
            )

            return {
                "status": "completed",
                "source_id": source_id,
                "articles_fetched": len(feed.entries),
                "articles_new": articles_new,
                "articles_duplicate": articles_duplicate
            }

        except Exception as e:
            # Record failure
            job.status = "failed"
            job.error_message = str(e)
            job.completed_at = datetime.utcnow()
            await self.session.commit()

            logger.exception("feed_fetch_failed", source_id=source_id, error=str(e))

            return {
                "status": "failed",
                "source_id": source_id,
                "error_message": str(e)
            }

    def _extract_article_data(self, entry: Dict, source_id: int) -> Dict[str, Any]:
        """Extract article data from feedparser entry"""
        # Handle RSS and Atom formats
        url = entry.get("link") or entry.get("id")
        title = entry.get("title", "Untitled")
        summary = entry.get("summary") or entry.get("description")
        author = entry.get("author")

        # Parse published date
        published_date = None
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            import time
            published_date = datetime.fromtimestamp(time.mktime(entry.published_parsed))
        elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
            import time
            published_date = datetime.fromtimestamp(time.mktime(entry.updated_parsed))

        return {
            "source_id": source_id,
            "url": url,
            "title": title,
            "summary": summary,
            "author": author,
            "published_date": published_date
        }

    async def store_article(
        self,
        source_id: int,
        url: str,
        title: str,
        summary: Optional[str] = None,
        author: Optional[str] = None,
        published_date: Optional[datetime] = None,
        full_content: Optional[str] = None,
        content_hash: Optional[str] = None
    ) -> Dict[str, Any]:
        """Store article with deduplication check"""
        # Check URL deduplication
        existing = await self.session.scalar(
            select(RSSArticle).where(RSSArticle.url == url)
        )
        if existing:
            logger.debug("duplicate_article_url", url=url)
            return {"is_duplicate": True, "duplicate_reason": "url", "article_id": existing.article_id}

        # Check content hash deduplication (if provided)
        if content_hash:
            existing = await self.session.scalar(
                select(RSSArticle).where(RSSArticle.content_hash == content_hash)
            )
            if existing:
                logger.debug("duplicate_article_content", url=url, hash=content_hash)
                return {"is_duplicate": True, "duplicate_reason": "content_hash", "article_id": existing.article_id}

        # Store new article
        article = RSSArticle(
            source_id=source_id,
            url=url,
            title=title,
            summary=summary,
            author=author,
            published_date=published_date,
            full_content=full_content,
            content_hash=content_hash
        )
        self.session.add(article)
        await self.session.commit()
        await self.session.refresh(article)

        logger.info("article_stored", article_id=article.article_id, url=url)
        return {"is_duplicate": False, "article_id": article.article_id}

    async def _enqueue_content_extraction(self, article_id: int) -> None:
        """Enqueue task for full content extraction"""
        queue_service = TaskQueueService(self.session)
        await queue_service.enqueue(
            task_type="extract_article_content",
            payload={"article_id": article_id},
            priority=5  # Medium priority
        )

    async def extract_full_content(self, article_id: int) -> Dict[str, Any]:
        """Extract full article content via Trafilatura API"""
        article = await self.session.get(RSSArticle, article_id)
        if not article:
            return {"status": "failed", "error": "Article not found"}

        if article.full_content:
            logger.debug("content_already_extracted", article_id=article_id)
            return {"status": "skipped", "reason": "already_extracted"}

        try:
            # Call Trafilatura API
            response = await self.http_client.post(
                self.trafilatura_url,
                json={"url": article.url},
                timeout=30.0
            )
            response.raise_for_status()

            data = response.json()
            full_content = data.get("content")

            if not full_content or len(full_content) < 100:
                logger.warning("content_extraction_failed", article_id=article_id, length=len(full_content or ""))
                return {"status": "failed", "error": "Insufficient content extracted"}

            # Compute content hash (SHA-256)
            content_hash = hashlib.sha256(full_content.encode()).hexdigest()

            # Update article
            article.full_content = full_content
            article.content_hash = content_hash
            await self.session.commit()

            logger.info("content_extracted", article_id=article_id, length=len(full_content), hash=content_hash)

            return {
                "status": "completed",
                "article_id": article_id,
                "content_length": len(full_content),
                "content_hash": content_hash
            }

        except Exception as e:
            logger.exception("content_extraction_error", article_id=article_id, error=str(e))
            return {"status": "failed", "error": str(e)}
```

#### 5.2.2 RateLimiter

**File**: `backend/services/rate_limiter.py`

```python
import time
import structlog
from typing import Dict, Optional
from collections import defaultdict
from datetime import datetime, timedelta

logger = structlog.get_logger(__name__)


class RateLimiter:
    """Domain-based rate limiting for RSS feed fetching"""

    def __init__(self):
        # domain -> list of request timestamps
        self._requests: Dict[str, list] = defaultdict(list)
        
        # Default limits: 10 requests per 60 seconds per domain
        self._limits: Dict[str, tuple] = defaultdict(lambda: (10, 60))

    def set_limit(self, domain: str, max_requests: int, window_seconds: int) -> None:
        """Set custom rate limit for a domain"""
        self._limits[domain] = (max_requests, window_seconds)
        logger.info("rate_limit_set", domain=domain, max_requests=max_requests, window=window_seconds)

    async def check_limit(self, domain: str) -> bool:
        """Check if request is allowed under rate limit"""
        now = time.time()
        max_requests, window_seconds = self._limits[domain]

        # Clean old requests outside window
        cutoff = now - window_seconds
        self._requests[domain] = [ts for ts in self._requests[domain] if ts > cutoff]

        # Check if limit exceeded
        if len(self._requests[domain]) >= max_requests:
            logger.warning(
                "rate_limit_exceeded",
                domain=domain,
                requests=len(self._requests[domain]),
                limit=max_requests,
                window=window_seconds
            )
            return False

        # Record this request
        self._requests[domain].append(now)
        return True

    def get_wait_time(self, domain: str) -> Optional[float]:
        """Get seconds to wait before next request is allowed"""
        now = time.time()
        max_requests, window_seconds = self._limits[domain]

        if len(self._requests[domain]) < max_requests:
            return 0.0

        # Calculate when oldest request will expire
        oldest = min(self._requests[domain])
        wait_time = (oldest + window_seconds) - now
        return max(0.0, wait_time)
```

#### 5.2.3 Task Executors

**File**: `backend/tasks/rss_tasks.py`

```python
import structlog
from typing import Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession

from backend.services.rss_service import RSSFeedService
from backend.database import async_session_maker

logger = structlog.get_logger(__name__)


async def execute_rss_fetch_all(payload: Dict[str, Any]) -> None:
    """Task executor: Fetch all RSS feeds"""
    async with async_session_maker() as session:
        service = RSSFeedService(session)
        result = await service.fetch_all_feeds()
        logger.info("rss_fetch_all_complete", **result)


async def execute_rss_fetch_single(payload: Dict[str, Any]) -> None:
    """Task executor: Fetch single RSS feed"""
    source_id = payload.get("source_id")
    if not source_id:
        raise ValueError("source_id required in payload")

    async with async_session_maker() as session:
        service = RSSFeedService(session)
        result = await service.fetch_feed(source_id)
        logger.info("rss_fetch_single_complete", source_id=source_id, **result)


async def execute_extract_article_content(payload: Dict[str, Any]) -> None:
    """Task executor: Extract full article content"""
    article_id = payload.get("article_id")
    if not article_id:
        raise ValueError("article_id required in payload")

    async with async_session_maker() as session:
        service = RSSFeedService(session)
        result = await service.extract_full_content(article_id)
        logger.info("content_extraction_complete", article_id=article_id, **result)
```

### 5.3 Integration with Task Queue (DD-03)

**Worker Registration** (`backend/worker.py`):

```python
from backend.tasks.rss_tasks import (
    execute_rss_fetch_all,
    execute_rss_fetch_single,
    execute_extract_article_content
)
from backend.services.task_worker import TaskWorker

def create_worker() -> TaskWorker:
    worker = TaskWorker(poll_interval=2.0)
    
    # Register RSS task executors
    worker.register_executor("rss_fetch_all", execute_rss_fetch_all)
    worker.register_executor("rss_fetch_single", execute_rss_fetch_single)
    worker.register_executor("extract_article_content", execute_extract_article_content)
    
    return worker
```

**Scheduled Task** (`backend/scheduler.py`):

```python
from apscheduler.triggers.cron import CronTrigger
from backend.services.task_scheduler import TaskScheduler

def create_scheduler() -> TaskScheduler:
    scheduler = TaskScheduler()
    
    # RSS fetch every 15 minutes
    async def schedule_rss_fetch():
        async with async_session_maker() as session:
            queue_service = TaskQueueService(session)
            await queue_service.enqueue(
                task_type="rss_fetch_all",
                payload={"scheduled": True},
                priority=3  # High priority
            )
    
    scheduler.scheduler.add_job(
        schedule_rss_fetch,
        trigger=CronTrigger(minute="*/15"),
        id="rss_fetch_all",
        name="RSS Feed Fetch",
        replace_existing=True
    )
    
    scheduler.start()
    return scheduler
```

---

## 6. Interface/API Changes

### 6.1 Internal Service APIs

No public REST API endpoints in this document - RSS source management covered in DD-09.

**Internal Service Interface**:

```python
class RSSFeedService:
    async def fetch_all_feeds() -> Dict[str, Any]
    async def fetch_feed(source_id: int) -> Dict[str, Any]
    async def store_article(...) -> Dict[str, Any]
    async def extract_full_content(article_id: int) -> Dict[str, Any]

class RateLimiter:
    async def check_limit(domain: str) -> bool
    def set_limit(domain: str, max_requests: int, window_seconds: int) -> None
    def get_wait_time(domain: str) -> Optional[float]
```

### 6.2 Task Queue Integration

**New Task Types**:
- `rss_fetch_all` - Fetch all active RSS feeds
- `rss_fetch_single` - Fetch specific RSS feed by source_id
- `extract_article_content` - Extract full content for article_id

**Task Payload Schemas**:

```python
# rss_fetch_all
{
    "scheduled": bool  # True if scheduled task, False if manual
}

# rss_fetch_single
{
    "source_id": int  # Required
}

# extract_article_content
{
    "article_id": int  # Required
}
```

---

## 7. Data Structure Changes

### 7.1 No Database Changes Required

DD-01 schema fully supports RSS feed retrieval - no migrations needed.

### 7.2 Configuration Settings

**File**: `backend/config.py`

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # RSS Configuration
    RSS_FETCH_TIMEOUT: int = 30  # seconds
    RSS_RATE_LIMIT_MAX_REQUESTS: int = 10
    RSS_RATE_LIMIT_WINDOW_SECONDS: int = 60
    
    # Trafilatura API
    TRAFILATURA_API_URL: str = "http://homeserver.local:8080/extract"
    TRAFILATURA_TIMEOUT: int = 30  # seconds
    
    # Content Extraction
    MIN_ARTICLE_LENGTH: int = 100  # characters
    
    class Config:
        env_file = ".env"
```

**Environment Variables** (`.env`):

```bash
# RSS Feed Configuration
RSS_FETCH_TIMEOUT=30
RSS_RATE_LIMIT_MAX_REQUESTS=10
RSS_RATE_LIMIT_WINDOW_SECONDS=60

# Trafilatura API (home server)
TRAFILATURA_API_URL=http://homeserver.local:8080/extract
TRAFILATURA_TIMEOUT=30

# Content Extraction
MIN_ARTICLE_LENGTH=100
```

---

## 8. Observability & Monitoring

### 8.1 Structured Logging

**Log Events** (structlog):

```python
# Feed processing
logger.info("fetching_all_feeds", source_count=10)
logger.info("feed_parsed", source_id=1, entries=25)
logger.info("feed_fetch_complete", source_id=1, articles_new=10, articles_duplicate=15)

# Deduplication
logger.debug("duplicate_article_url", url="https://example.com/article")
logger.debug("duplicate_article_content", url="https://example.com/article", hash="abc123...")

# Content extraction
logger.info("content_extracted", article_id=123, length=5000, hash="def456...")
logger.warning("content_extraction_failed", article_id=123, length=50)

# Rate limiting
logger.warning("rate_limit_exceeded", domain="example.com", requests=10, limit=10, window=60)

# Errors
logger.exception("feed_fetch_failed", source_id=1, error="Connection timeout")
logger.exception("article_process_error", entry_link="https://...", error="...")
```

### 8.2 Metrics Collection

**Prometheus Metrics**:

```python
from prometheus_client import Counter, Histogram, Gauge

# Feed fetching
rss_feeds_fetched_total = Counter(
    "rss_feeds_fetched_total",
    "Total RSS feeds fetched",
    ["status"]  # completed, failed, rate_limited
)

rss_feed_fetch_duration_seconds = Histogram(
    "rss_feed_fetch_duration_seconds",
    "RSS feed fetch duration",
    ["source_id"]
)

# Article processing
rss_articles_processed_total = Counter(
    "rss_articles_processed_total",
    "Total articles processed",
    ["disposition"]  # new, duplicate_url, duplicate_content
)

rss_articles_pending_extraction = Gauge(
    "rss_articles_pending_extraction",
    "Articles awaiting content extraction"
)

# Content extraction
rss_content_extraction_duration_seconds = Histogram(
    "rss_content_extraction_duration_seconds",
    "Content extraction duration"
)

rss_content_extraction_total = Counter(
    "rss_content_extraction_total",
    "Total content extractions",
    ["status"]  # completed, failed, skipped
)

# Rate limiting
rss_rate_limits_hit_total = Counter(
    "rss_rate_limits_hit_total",
    "Rate limits hit by domain",
    ["domain"]
)
```

### 8.3 Database Metrics (via rss_fetch_jobs)

Query examples for monitoring dashboards:

```sql
-- Feed fetch success rate (last 24 hours)
SELECT 
    status,
    COUNT(*) as count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) as percentage
FROM rss_fetch_jobs
WHERE created_at > NOW() - INTERVAL '24 hours'
GROUP BY status;

-- Average articles per fetch (last 7 days)
SELECT 
    DATE(created_at) as date,
    AVG(articles_fetched) as avg_fetched,
    AVG(articles_new) as avg_new,
    AVG(articles_duplicate) as avg_duplicate
FROM rss_fetch_jobs
WHERE status = 'completed'
  AND created_at > NOW() - INTERVAL '7 days'
GROUP BY DATE(created_at)
ORDER BY date DESC;

-- Slowest feeds (by fetch duration)
SELECT 
    rs.name,
    rs.url,
    AVG(EXTRACT(EPOCH FROM (completed_at - started_at))) as avg_duration_seconds,
    COUNT(*) as fetch_count
FROM rss_fetch_jobs rfj
JOIN rss_sources rs ON rfj.source_id = rs.source_id
WHERE rfj.status = 'completed'
  AND rfj.created_at > NOW() - INTERVAL '7 days'
GROUP BY rs.source_id, rs.name, rs.url
ORDER BY avg_duration_seconds DESC
LIMIT 10;

-- Error rate by source
SELECT 
    rs.name,
    COUNT(CASE WHEN rfj.status = 'failed' THEN 1 END) as failed_count,
    COUNT(*) as total_count,
    ROUND(COUNT(CASE WHEN rfj.status = 'failed' THEN 1 END) * 100.0 / COUNT(*), 2) as error_rate
FROM rss_fetch_jobs rfj
JOIN rss_sources rs ON rfj.source_id = rs.source_id
WHERE rfj.created_at > NOW() - INTERVAL '7 days'
GROUP BY rs.source_id, rs.name
HAVING COUNT(*) > 0
ORDER BY error_rate DESC;
```

---

## 9. AI Development Considerations

### 9.1 AI Agent Workflow

**TDD Implementation Sequence**:

1. **Phase 1: Feed Parsing Tests**
   ```bash
   # Write tests first
   tests/unit/services/test_rss_service.py::test_parse_rss_feed_techcrunch
   tests/unit/services/test_rss_service.py::test_parse_atom_feed
   tests/unit/services/test_rss_service.py::test_parse_invalid_feed_returns_error
   
   # Implement RSSFeedService.fetch_feed()
   # Run tests: pytest -v tests/unit/services/test_rss_service.py
   # Verify: All feed parsing tests pass
   ```

2. **Phase 2: Deduplication Tests**
   ```bash
   # Write tests
   tests/unit/services/test_rss_service.py::test_duplicate_article_url_not_stored
   tests/unit/services/test_rss_service.py::test_duplicate_content_hash_not_stored
   
   # Implement RSSFeedService.store_article()
   # Run tests: pytest -v tests/unit/services/test_rss_service.py
   # Verify: Deduplication working correctly
   ```

3. **Phase 3: Content Extraction Tests**
   ```bash
   # Write tests
   tests/unit/services/test_rss_service.py::test_extract_full_content_via_trafilatura
   tests/unit/services/test_rss_service.py::test_content_extraction_fallback
   
   # Implement RSSFeedService.extract_full_content()
   # Run tests: pytest -v tests/unit/services/test_rss_service.py
   # Verify: Content extraction working
   ```

4. **Phase 4: Rate Limiting Tests**
   ```bash
   # Write tests
   tests/unit/services/test_rate_limiter.py::test_rate_limiting_enforced_per_domain
   tests/unit/services/test_rate_limiter.py::test_rate_limit_resets_after_window
   
   # Implement RateLimiter class
   # Run tests: pytest -v tests/unit/services/test_rate_limiter.py
   # Verify: Rate limiting working
   ```

5. **Phase 5: Task Integration Tests**
   ```bash
   # Write tests
   tests/integration/test_rss_tasks.py::test_rss_fetch_all_task_execution
   tests/integration/test_rss_tasks.py::test_extract_content_task_execution
   
   # Implement task executors and worker registration
   # Run tests: pytest -v tests/integration/test_rss_tasks.py
   # Verify: Task queue integration working
   ```

### 9.2 AI Validation Checklist

Before marking implementation complete:

- [ ] All TDD tests written and passing (80%+ coverage)
- [ ] feedparser correctly parses RSS 2.0 and Atom 1.0 feeds
- [ ] URL deduplication prevents duplicate storage
- [ ] Content hash deduplication detects republished articles
- [ ] Trafilatura API integration extracts full content (1500+ words)
- [ ] Rate limiter respects domain limits
- [ ] Fetch job metrics accurately recorded in database
- [ ] Task queue integration working (rss_fetch_all, extract_content tasks)
- [ ] Scheduled task runs every 15 minutes via APScheduler
- [ ] Error handling gracefully handles malformed feeds and network errors
- [ ] Structured logging captures all key events
- [ ] Prometheus metrics exported correctly

### 9.3 Common Pitfalls

**Pitfall 1: Ignoring Atom Format**
- feedparser supports both RSS and Atom - test both formats
- Atom uses different field names (id vs link, summary vs description)

**Pitfall 2: Not Handling Timezone-Aware Dates**
- Always use `datetime.utcnow()` and `TIMESTAMP WITH TIME ZONE`
- feedparser returns time tuples - convert to timezone-aware datetimes

**Pitfall 3: Content Extraction Failures**
- Trafilatura API may fail for paywalled or JavaScript-heavy sites
- Gracefully degrade - store articles even if content extraction fails
- Retry content extraction via task queue

**Pitfall 4: Rate Limiting Too Aggressive**
- Default 10 req/60s may be too strict for some domains
- Allow per-domain configuration via database or config
- Implement exponential backoff for failed fetches

---

## 10. Dependencies and Impact

### 10.1 External Dependencies

**Python Libraries**:
```python
# requirements.txt
feedparser==6.0.10        # RSS/Atom parsing
httpx==0.25.0             # Async HTTP client
structlog==23.2.0         # Structured logging
prometheus-client==0.19.0 # Metrics
```

**External Services**:
- **Trafilatura API** (home server) - Full article content extraction
  - URL: http://homeserver.local:8080/extract
  - Fallback: Store articles without full_content if API unavailable

### 10.2 Internal Dependencies

**Depends On**:
- DD-01: Database models (rss_sources, rss_articles, rss_fetch_jobs)
- DD-03: Task queue (TaskQueueService, TaskWorker, TaskScheduler)

**Blocks**:
- DD-05: Article Classification System (requires articles with full_content)
- DD-06: Episode State & Article Selection (requires classified articles)

### 10.3 Impact Analysis

**Database Impact**:
- `rss_articles` table growth: ~100-500 articles/day per podcast
- `rss_fetch_jobs` table growth: ~96 jobs/day (every 15 min)
- Indexes on url, published_date, fetched_date ensure query performance

**Performance Impact**:
- RSS fetch: ~2-5s per feed (network latency)
- Content extraction: ~3-10s per article (Trafilatura API)
- Database writes: Minimal (single article insert, bulk reads)

**Operational Impact**:
- New scheduled task: RSS fetch every 15 minutes
- Worker process must run continuously
- Trafilatura API dependency (graceful degradation required)

---

## 11. Risk Assessment

### 11.1 Technical Risks

| Risk | Severity | Probability | Mitigation |
|------|----------|-------------|------------|
| **Trafilatura API Down** | Medium | Low | Store articles without full_content, retry later |
| **Feed Parse Errors** | Low | Medium | Graceful error handling, log and skip malformed entries |
| **Rate Limiting Issues** | Medium | Medium | Per-domain limits, exponential backoff, monitoring |
| **Duplicate Detection Gaps** | Medium | Low | Dual deduplication (URL + content hash) |
| **Database Growth** | Low | High | Retention policy, archive old articles after 90 days |

### 11.2 Security Risks

| Risk | Severity | Mitigation |
|------|----------|------------|
| **SSRF via Malicious Feed URLs** | High | URL validation, allowlist domains, no internal IPs |
| **XXE in Feed Parsing** | Medium | feedparser handles XML safely by default |
| **Content Injection** | Medium | Sanitize article content before storage and display |
| **DoS via Large Feeds** | Medium | Feed size limits (max 1000 items), timeout enforcement |

**Security Controls**:
```python
from urllib.parse import urlparse

def validate_feed_url(url: str) -> bool:
    """Validate RSS feed URL for security"""
    parsed = urlparse(url)
    
    # Only allow http/https
    if parsed.scheme not in ("http", "https"):
        return False
    
    # Block internal IPs (SSRF prevention)
    import ipaddress
    try:
        ip = ipaddress.ip_address(parsed.hostname)
        if ip.is_private or ip.is_loopback:
            return False
    except ValueError:
        pass  # Hostname is domain name, not IP
    
    return True
```

### 11.3 Operational Risks

| Risk | Severity | Mitigation |
|------|----------|------------|
| **Feed URL Changes** | Medium | Monitor fetch failures, alert on consecutive errors |
| **Content Extraction Failures** | Low | Fallback to RSS summary, retry mechanism |
| **Worker Process Crashes** | Medium | Systemd auto-restart, health checks, alerting |
| **Storage Exhaustion** | Low | Retention policy, monitoring, archival strategy |

---

## 12. Testing Plan

### 12.1 Unit Tests (80%+ Coverage)

**File**: `tests/unit/services/test_rss_service.py`

Test categories:
- Feed parsing (RSS 2.0, Atom 1.0, malformed feeds)
- Article deduplication (URL, content hash)
- Content extraction (success, failure, timeout)
- Error handling (network errors, parse errors)

**File**: `tests/unit/services/test_rate_limiter.py`

Test categories:
- Rate limit enforcement
- Window expiration
- Per-domain limits
- Wait time calculation

### 12.2 Integration Tests

**File**: `tests/integration/test_rss_tasks.py`

Test scenarios:
- End-to-end RSS fetch task execution
- Content extraction task execution
- Task queue integration
- Database persistence

**File**: `tests/integration/test_rss_workflow.py`

Test scenarios:
- Complete workflow: fetch → parse → store → extract → classify (with DD-05)
- Scheduled task execution
- Error recovery and retry

### 12.3 Manual Testing

**Checklist**:
- [ ] Add real RSS feed (TechCrunch, Ars Technica)
- [ ] Trigger manual fetch via task queue
- [ ] Verify articles stored in database
- [ ] Verify full content extracted via Trafilatura
- [ ] Check fetch job metrics in database
- [ ] Test rate limiting with rapid manual fetches
- [ ] Test graceful degradation when Trafilatura API down
- [ ] Verify scheduled task runs every 15 minutes

---

## 13. Alternatives Considered

### 13.1 Feed Parsing Libraries

| Alternative | Pros | Cons | Decision |
|-------------|------|------|----------|
| **feedparser** ✅ | Battle-tested, handles RSS/Atom, lenient parsing | Synchronous only | **SELECTED** - Most reliable |
| **atoma** | Async support, strict parsing | Less forgiving of malformed feeds | Rejected - Too strict |
| **Custom XML parsing** | Full control | High complexity, security risks | Rejected - Reinventing wheel |

### 13.2 Content Extraction

| Alternative | Pros | Cons | Decision |
|-------------|------|------|----------|
| **Trafilatura API** ✅ | High accuracy, self-hosted | External dependency | **SELECTED** - Best quality |
| **newspaper3k** | Python library, no external service | Lower accuracy, maintenance issues | Rejected - Quality concerns |
| **BeautifulSoup** | Simple, widely used | Requires custom parsing logic per site | Rejected - Too manual |
| **RSS summary only** | No extraction needed | Limited content (200 words max) | Rejected - Insufficient for LLM |

### 13.3 Rate Limiting Strategy

| Alternative | Pros | Cons | Decision |
|-------------|------|------|----------|
| **In-memory dict** ✅ | Simple, no dependencies | Lost on restart | **SELECTED** - MVP sufficient |
| **Redis** | Persistent, distributed | Additional infrastructure | Rejected - Overkill for Phase 1 |
| **Database** | Persistent, queryable | Query overhead per request | Rejected - Performance impact |

---

## 14. Living Documentation Updates

### 14.1 Files to Update After Implementation

1. **`README.md`**
   - Add RSS feed configuration instructions
   - Document Trafilatura API setup (home server)

2. **`docs/api-design.md`**
   - No changes (RSS endpoints in DD-09)

3. **`docs/db_datamodel.md`**
   - No changes (schema already defined in DD-01)

4. **`docs/deployment.md`** (create if not exists)
   - Document Trafilatura API deployment
   - Worker process deployment (systemd service)
   - Scheduler process deployment

5. **`.env.example`**
   - Add RSS and Trafilatura configuration variables

---

## 15. Implementation Checklist

### 15.1 Development Tasks

**Phase 1: Core RSS Service (6-8 hours)**
- [ ] Write unit tests for feed parsing (RSS, Atom, errors)
- [ ] Implement `RSSFeedService.fetch_feed()`
- [ ] Implement `RSSFeedService._extract_article_data()`
- [ ] Write unit tests for deduplication (URL, content hash)
- [ ] Implement `RSSFeedService.store_article()` with deduplication
- [ ] Run unit tests, verify 80%+ coverage

**Phase 2: Content Extraction (4-6 hours)**
- [ ] Write unit tests for Trafilatura API integration
- [ ] Implement `RSSFeedService.extract_full_content()`
- [ ] Implement content hash computation (SHA-256)
- [ ] Write tests for extraction failure handling
- [ ] Run unit tests, verify graceful degradation

**Phase 3: Rate Limiting (2-3 hours)**
- [ ] Write unit tests for `RateLimiter`
- [ ] Implement `RateLimiter.check_limit()`
- [ ] Implement `RateLimiter.set_limit()`
- [ ] Implement `RateLimiter.get_wait_time()`
- [ ] Run unit tests, verify rate limiting works

**Phase 4: Task Queue Integration (3-4 hours)**
- [ ] Write task executors (`execute_rss_fetch_all`, `execute_extract_article_content`)
- [ ] Register executors with TaskWorker
- [ ] Write integration tests for task execution
- [ ] Implement scheduled task (APScheduler every 15 min)
- [ ] Run integration tests

**Phase 5: Observability (2-3 hours)**
- [ ] Add structured logging to all service methods
- [ ] Implement Prometheus metrics
- [ ] Write SQL queries for monitoring dashboards
- [ ] Test metrics export and logging

**Phase 6: Security & Validation (2-3 hours)**
- [ ] Implement URL validation (SSRF prevention)
- [ ] Add feed size limits (max 1000 items)
- [ ] Add timeout enforcement
- [ ] Security review

**Phase 7: Integration & E2E Testing (3-4 hours)**
- [ ] End-to-end test with real RSS feed
- [ ] Test with Trafilatura API (home server)
- [ ] Test rate limiting with multiple domains
- [ ] Test scheduled task execution
- [ ] Verify database metrics

**Total Estimated Time**: 22-31 hours

### 15.2 Deployment Tasks

- [ ] Deploy Trafilatura API on home server
- [ ] Configure Trafilatura API URL in .env
- [ ] Deploy worker process (systemd service)
- [ ] Deploy scheduler process (systemd service)
- [ ] Configure Prometheus metrics endpoint
- [ ] Set up monitoring dashboards (Grafana)
- [ ] Configure alerts for fetch failures

---

## 16. Document Review and Approval

### 16.1 Review Checklist

- [x] All 16 sections completed
- [x] TDD tests comprehensively specified
- [x] Database schema validated (no changes needed)
- [x] Integration with DD-03 task queue designed
- [x] Security risks identified and mitigated
- [x] Observability (logging, metrics) specified
- [x] Error handling and edge cases covered
- [x] Implementation checklist with time estimates

### 16.2 AI Agent Validation

**Validation Questions**:
1. ✅ Can feedparser handle both RSS 2.0 and Atom 1.0 feeds?
2. ✅ Does deduplication cover both URL and content hash?
3. ✅ Is Trafilatura API integration tested with mocks?
4. ✅ Are rate limits enforced per domain?
5. ✅ Is fetch job tracking comprehensive (metrics)?
6. ✅ Are task queue tasks properly defined?
7. ✅ Is scheduled task configured (every 15 min)?
8. ✅ Are security risks (SSRF, XXE) mitigated?

### 16.3 Approval Status

**Document Status**: ✅ **COMPLETE - READY FOR IMPLEMENTATION**

**Next Steps**:
1. Begin TDD implementation following checklist
2. Prioritize Phase 1 (Core RSS Service) for MVP
3. Deploy Trafilatura API on home server in parallel
4. Proceed to DD-05 (Article Classification) after DD-04 implementation

---

**Document Version**: 1.0  
**Last Updated**: 2025-10-25  
**Total Lines**: ~1850

