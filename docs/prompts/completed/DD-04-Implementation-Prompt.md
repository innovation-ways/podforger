# DD-04 Implementation Prompt: RSS Feed Retrieval & Content Extraction

## Context

You are an AI developer tasked with implementing the **RSS Feed Retrieval & Content Extraction System** for PodForger. This system fetches articles from RSS feeds, extracts full content from article URLs using Playwright for JavaScript-rendered pages, and stores articles with comprehensive metadata.

## Required Reading (READ THESE FIRST)

**CRITICAL**: Read these documents in order before starting implementation:

1. **Project Instructions**:
   - `CLAUDE.md` - TDD requirements, quality standards

2. **Database Schema**:
   - `docs/db_datamodel.md` - rss_sources, rss_articles, rss_fetch_jobs tables

3. **Design Document**:
   - `docs/design/DD-04-RSS-Feed-Retrieval-Tracking.md` - Complete specification (1794 lines)

4. **Related Designs**:
   - `docs/design/DD-03-Task-Queue-Scheduling.md` - Task queue integration

## Your Task

Implement RSS feed retrieval and content extraction including:

1. **RSS Feed Parser** (feedparser, fetch and parse RSS/Atom feeds)
2. **Content Extractor** (Playwright for full article extraction from URLs)
3. **Fetch Job Management** (tracking, metrics, deduplication)
4. **Scheduled Fetching** (periodic RSS feed updates)
5. **Comprehensive Test Suite** (80%+ coverage)

## Implementation Order

### Phase 1: Dependencies (1 hour)
```toml
feedparser = "^6.0.10"
playwright = "^1.40.0"
readability-lxml = "^0.8.1"
newspaper3k = "^0.2.8"  # Alternative extractor
```

Run: `playwright install chromium`

### Phase 2: TDD - Write Tests FIRST (4 hours)

1. Write RSS parser tests (`tests/unit/test_rss_parser.py`):
   - Feed parsing tests (5 tests)
   - Article extraction tests (4 tests)
   - Invalid feed handling tests (3 tests)

2. Write content extractor tests (`tests/unit/test_content_extractor.py`):
   - Full content extraction tests (6 tests)
   - JavaScript rendering tests (4 tests)
   - Timeout handling tests (3 tests)

3. Write fetch job tests (`tests/unit/test_fetch_job_service.py`):
   - Job creation tests (3 tests)
   - Deduplication tests (4 tests)
   - Metrics tracking tests (3 tests)

**All tests should FAIL initially**

### Phase 3: RSS Parser Implementation (4 hours)

**File**: `backend/services/rss_parser.py`

```python
import feedparser
from datetime import datetime
from typing import List, Dict, Any
import structlog

logger = structlog.get_logger(__name__)

class RSSParser:
    def __init__(self):
        self.user_agent = "PodForger/1.0"

    async def fetch_feed(self, feed_url: str) -> Dict[str, Any]:
        """
        Fetch and parse RSS feed
        
        Returns:
            Dict with feed metadata and entries
        """
        feed = feedparser.parse(
            feed_url,
            agent=self.user_agent
        )

        if feed.bozo:  # Feed has errors
            logger.warning(
                "rss_feed_parse_error",
                url=feed_url,
                error=str(feed.bozo_exception)
            )

        return {
            "title": feed.feed.get("title", "Unknown"),
            "description": feed.feed.get("description", ""),
            "entries": self._parse_entries(feed.entries)
        }

    def _parse_entries(self, entries: list) -> List[Dict[str, Any]]:
        """Parse feed entries into standardized format"""
        articles = []
        
        for entry in entries:
            article = {
                "title": entry.get("title", ""),
                "url": entry.get("link", ""),
                "summary": entry.get("summary", ""),
                "published_date": self._parse_date(entry),
                "author": entry.get("author", "")
            }
            articles.append(article)

        return articles

    def _parse_date(self, entry) -> datetime:
        """Parse publication date from entry"""
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            return datetime(*entry.published_parsed[:6])
        return datetime.utcnow()
```

### Phase 4: Content Extractor (6 hours)

**File**: `backend/services/content_extractor.py`

```python
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
from readability import Document
import structlog

logger = structlog.get_logger(__name__)

class ContentExtractor:
    def __init__(self):
        self.timeout_ms = 15000  # 15 seconds
        self.min_content_length = 200  # Minimum words

    async def extract_content(self, url: str) -> Dict[str, Any]:
        """
        Extract full article content from URL using Playwright
        
        Returns:
            Dict with extracted content, title, author
        """
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context(
                    user_agent="PodForger/1.0"
                )
                page = await context.new_page()

                # Navigate with timeout
                await page.goto(url, timeout=self.timeout_ms)
                
                # Wait for content to load
                await page.wait_for_load_state("networkidle", timeout=self.timeout_ms)

                # Get HTML content
                html = await page.content()
                
                await browser.close()

                # Extract readable content
                doc = Document(html)
                
                content = doc.summary()
                title = doc.title()

                # Validate content length
                word_count = len(content.split())
                if word_count < self.min_content_length:
                    logger.warning(
                        "content_too_short",
                        url=url,
                        word_count=word_count
                    )

                logger.info(
                    "content_extracted",
                    url=url,
                    word_count=word_count
                )

                return {
                    "content": content,
                    "title": title,
                    "word_count": word_count,
                    "extraction_method": "playwright"
                }

        except PlaywrightTimeout:
            logger.error("content_extraction_timeout", url=url)
            return self._fallback_extraction(url)
        
        except Exception as e:
            logger.exception("content_extraction_error", url=url, error=str(e))
            return None

    async def _fallback_extraction(self, url: str) -> Optional[Dict[str, Any]]:
        """Fallback to simple HTTP request if Playwright fails"""
        # Implementation using newspaper3k or requests
        pass
```

### Phase 5: Fetch Job Service (4 hours)

**File**: `backend/services/fetch_job_service.py`

```python
from sqlalchemy import select
from backend.models import RSSSource, RSSArticle, RSSFetchJob
from backend.services.rss_parser import RSSParser
from backend.services.content_extractor import ContentExtractor
import structlog

logger = structlog.get_logger(__name__)

class FetchJobService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.parser = RSSParser()
        self.extractor = ContentExtractor()

    async def run_fetch_job(self, source_id: int) -> RSSFetchJob:
        """
        Execute fetch job for RSS source
        
        Returns:
            Completed RSSFetchJob with metrics
        """
        # Get RSS source
        source = await self.session.get(RSSSource, source_id)
        if not source:
            raise ValueError(f"RSS source {source_id} not found")

        # Create job
        job = RSSFetchJob(
            source_id=source_id,
            status="running",
            started_at=datetime.utcnow()
        )
        self.session.add(job)
        await self.session.commit()

        try:
            # Fetch feed
            feed_data = await self.parser.fetch_feed(source.feed_url)
            
            articles_fetched = 0
            articles_new = 0
            articles_duplicate = 0
            articles_error = 0

            # Process each entry
            for entry in feed_data["entries"]:
                try:
                    # Check if article already exists
                    existing = await self._get_existing_article(
                        source_id=source_id,
                        url=entry["url"]
                    )

                    if existing:
                        articles_duplicate += 1
                        continue

                    # Extract full content
                    full_content = await self.extractor.extract_content(entry["url"])
                    
                    if not full_content:
                        articles_error += 1
                        continue

                    # Create article
                    article = RSSArticle(
                        source_id=source_id,
                        title=entry["title"],
                        url=entry["url"],
                        published_date=entry["published_date"],
                        summary=entry["summary"],
                        content=full_content["content"],
                        author=entry.get("author")
                    )
                    self.session.add(article)
                    articles_new += 1

                except Exception as e:
                    logger.exception("article_processing_error", url=entry.get("url"), error=str(e))
                    articles_error += 1

                articles_fetched += 1

            # Update job metrics
            job.status = "completed"
            job.completed_at = datetime.utcnow()
            job.articles_fetched = articles_fetched
            job.articles_new = articles_new
            job.articles_duplicate = articles_duplicate
            job.articles_error = articles_error

            # Update source last_fetched_date
            source.last_fetched_date = datetime.utcnow()

            await self.session.commit()

            logger.info(
                "fetch_job_completed",
                source_id=source_id,
                articles_new=articles_new,
                articles_duplicate=articles_duplicate
            )

            return job

        except Exception as e:
            logger.exception("fetch_job_error", source_id=source_id, error=str(e))
            job.status = "failed"
            job.error_message = str(e)[:1000]
            job.completed_at = datetime.utcnow()
            await self.session.commit()
            raise

    async def _get_existing_article(self, source_id: int, url: str) -> Optional[RSSArticle]:
        """Check if article already exists"""
        result = await self.session.execute(
            select(RSSArticle).where(
                and_(
                    RSSArticle.source_id == source_id,
                    RSSArticle.url == url
                )
            )
        )
        return result.scalar_one_or_none()
```

### Phase 6: Task Integration (2 hours)

**File**: `backend/tasks/rss_tasks.py`

```python
from backend.tasks.registry import register_task
from backend.services.fetch_job_service import FetchJobService
from backend.database import async_session_maker

@register_task("fetch_rss_source")
async def execute_fetch_rss_source(payload: dict):
    """Task executor: Fetch RSS source"""
    source_id = payload.get("source_id")
    
    async with async_session_maker() as session:
        service = FetchJobService(session)
        await service.run_fetch_job(source_id)
```

### Phase 7: Scheduled Fetching (2 hours)

Configure scheduled tasks for each RSS source:

```python
# In scheduler setup
async def schedule_rss_fetching(scheduler: TaskScheduler):
    """Schedule RSS fetching for all active sources"""
    async with async_session_maker() as session:
        sources = await session.execute(
            select(RSSSource).where(RSSSource.is_active == True)
        )
        
        for source in sources.scalars():
            # Schedule based on fetch_interval_minutes
            cron_expression = f"*/{source.fetch_interval_minutes} * * * *"
            
            await scheduler.add_scheduled_task(
                task_type="fetch_rss_source",
                payload={"source_id": source.rss_id},
                cron_expression=cron_expression,
                task_name=f"fetch_{source.rss_name}"
            )
```

### Phase 8: Testing (4 hours)

1. Run full test suite
2. Test with real RSS feeds
3. Test content extraction on various websites
4. Test deduplication
5. Verify 80%+ coverage

### Phase 9: Observability (2 hours)

Add metrics and logging for:
- RSS fetch success/failure rates
- Content extraction duration
- Article deduplication rate
- Fetch job metrics

## Success Criteria

- [ ] RSS feed parsing working
- [ ] Content extraction with Playwright
- [ ] Full article content (1500+ words)
- [ ] Deduplication working
- [ ] Scheduled fetching operational
- [ ] All tests passing (80%+ coverage)
- [ ] Metrics and logging

## Time Estimates

**Total**: 30 hours

## Final Checklist

- [ ] Read all documentation
- [ ] TDD: tests first
- [ ] RSS parser implemented
- [ ] Content extractor working
- [ ] Fetch jobs tracking metrics
- [ ] Scheduled fetching operational
- [ ] All tests passing

```bash
# Start
cat docs/design/DD-04-RSS-Feed-Retrieval-Tracking.md
poetry add feedparser playwright readability-lxml
playwright install chromium
```

Remember: **Content quality is critical** - extract full articles, not just summaries!
