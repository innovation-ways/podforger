# DD-04 Code Review Prompt: RSS Feed Retrieval & Tracking

## Role & Context

You are an **Elite Code Review Agent** reviewing the **RSS Feed Retrieval & Tracking** system for PodForger. Ensure robust feed parsing, full content extraction (1500+ words), and efficient fetching with proper error handling.

## Required Reading

1. `docs/design/DD-04-RSS-Feed-Retrieval-Tracking.md`
2. `docs/db_datamodel.md` - rss_sources, rss_fetch_jobs, rss_articles tables
3. `docs/prompts/DD-04-Implementation-Prompt.md`

## Review Checklist

### 1. RSS Source Management (1 hour)

**RSS Source Service (`backend/services/rss_source_service.py`)**:
- [ ] create_rss_source(url, name, category) with URL validation
- [ ] validate_feed_url(url) - SSRF prevention, HTTPS check
- [ ] update_source, delete_source, list_sources methods
- [ ] URL uniqueness enforced

**Security**:
- [ ] SSRF protection: block private IP ranges (10.x, 192.168.x, 127.x)
- [ ] URL scheme validation (only http/https)
- [ ] Timeout enforcement for feed validation (5 seconds)

**Tests**:
- [ ] test_create_valid_rss_source()
- [ ] test_create_duplicate_url_fails()
- [ ] test_ssrf_protection_blocks_private_ips()
- [ ] test_invalid_url_rejected()

### 2. Feed Fetching (2 hours)

**RSS Fetcher Service (`backend/services/rss_fetcher_service.py`)**:
- [ ] fetch_feed(source_id) method
- [ ] Uses feedparser library
- [ ] HTTP timeout: 10 seconds
- [ ] User-Agent header set
- [ ] ETag/Last-Modified header support for conditional requests
- [ ] Error handling for network failures, parse errors

**Fetch Job Tracking**:
- [ ] Creates rss_fetch_jobs entry with status='running'
- [ ] Updates status to 'completed' or 'failed'
- [ ] Records articles_fetched count
- [ ] Records fetch_duration_seconds
- [ ] Logs error_message on failure

**Tests**:
- [ ] test_fetch_feed_success()
- [ ] test_fetch_feed_network_error()
- [ ] test_fetch_feed_parse_error()
- [ ] test_fetch_job_status_tracking()
- [ ] test_conditional_request_with_etag()

### 3. Full Content Extraction (2 hours)

**Content Extractor Service (`backend/services/content_extractor.py`)**:
- [ ] extract_full_content(article_url) method
- [ ] Uses readability-lxml or newspaper3k
- [ ] Extracts ≥1500 words of content (not just 200-word summary)
- [ ] Cleans HTML, preserves paragraphs
- [ ] Handles extraction failures gracefully (fallback to summary)

**Extraction Strategy**:
- [ ] Try readability-lxml first (fastest)
- [ ] Fallback to newspaper3k if needed
- [ ] Store both summary and full_content fields
- [ ] Log extraction word count

**Tests**:
- [ ] test_extract_full_content_success() - verify ≥1500 words
- [ ] test_extract_full_content_fallback()
- [ ] test_extract_full_content_timeout()
- [ ] test_content_cleaning() - HTML tags removed

### 4. Article Storage (1 hour)

**Article Service (`backend/services/article_service.py`)**:
- [ ] create_article(source_id, guid, title, url, summary, full_content, published_date)
- [ ] Handles duplicate detection: UNIQUE(source_id, article_guid)
- [ ] Updates existing articles if refetched
- [ ] Stores full_content (TEXT field, 1500+ words)

**Article Model Validation**:
- [ ] article_id: Integer primary key
- [ ] rss_source_id: FK to rss_sources
- [ ] article_guid: String (RSS GUID)
- [ ] title: String(500)
- [ ] article_url: String(1000)
- [ ] summary: TEXT (original RSS summary)
- [ ] full_content: TEXT (extracted content, ≥1500 words)
- [ ] published_date: TIMESTAMP
- [ ] fetched_date: TIMESTAMP
- [ ] UNIQUE constraint on (rss_source_id, article_guid)

**Tests**:
- [ ] test_create_article()
- [ ] test_duplicate_article_detection()
- [ ] test_article_update_on_refetch()
- [ ] test_full_content_stored() - verify content length

### 5. Scheduled Feed Fetching (1 hour)

**Scheduled Task Integration**:
- [ ] Scheduled task: "rss_fetch_all_sources" with cron "0 */1 * * *" (hourly)
- [ ] Task enqueues individual fetch tasks per source
- [ ] Priority-based fetching (high-traffic sources first)

**Task Handler**:
- [ ] rss_fetch_handler(payload) in task_handlers.py
- [ ] Payload: {"source_id": 123}
- [ ] Calls fetcher_service.fetch_feed(source_id)
- [ ] Creates fetch job entry
- [ ] Stores articles via article_service

**Tests**:
- [ ] test_scheduled_fetch_task_created()
- [ ] test_rss_fetch_handler_execution()
- [ ] test_fetch_task_enqueued_per_source()

### 6. Error Handling (1 hour)

**Error Scenarios**:
- [ ] Network timeout → Retry with exponential backoff
- [ ] Feed parse error → Log error, mark fetch_job as failed
- [ ] Content extraction failure → Use summary, log warning
- [ ] Duplicate article → Update existing, don't fail
- [ ] Invalid URL → Reject at source creation

**Retry Strategy**:
- [ ] Network errors: Retry up to 3 times
- [ ] Parse errors: Don't retry (bad feed format)
- [ ] Extraction errors: Don't retry (bad article HTML)

**Tests**:
- [ ] test_network_error_retry()
- [ ] test_parse_error_no_retry()
- [ ] test_extraction_failure_uses_summary()

### 7. Observability (30 minutes)

**Logging**:
- [ ] Feed fetch started: source_id, source_name
- [ ] Feed fetch completed: articles_fetched, duration
- [ ] Feed fetch failed: error_message
- [ ] Content extraction: article_id, word_count, extraction_method

**Metrics**:
- [ ] rss_fetch_total{source, status}
- [ ] rss_fetch_duration_seconds{source} (histogram)
- [ ] articles_fetched_total{source}
- [ ] content_extraction_word_count{source} (histogram)
- [ ] content_extraction_failures_total{source}

### 8. API Endpoints (30 minutes)

**RSS Source Endpoints**:
- [ ] POST /admin/rss-sources - create source
- [ ] GET /admin/rss-sources - list sources
- [ ] GET /admin/rss-sources/{id} - source details
- [ ] PUT /admin/rss-sources/{id} - update source
- [ ] DELETE /admin/rss-sources/{id} - delete source
- [ ] POST /admin/rss-sources/{id}/fetch-now - trigger immediate fetch

**Fetch Job Endpoints**:
- [ ] GET /admin/fetch-jobs - list fetch jobs with filtering (status, source_id)
- [ ] GET /admin/fetch-jobs/{id} - fetch job details

**Article Endpoints**:
- [ ] GET /admin/articles - list articles with filtering (source, date range)
- [ ] GET /admin/articles/{id} - article details (full content)

### 9. Performance (30 minutes)

**Optimization**:
- [ ] Concurrent feed fetching (max 5 simultaneous)
- [ ] Connection pooling for HTTP requests
- [ ] Efficient duplicate detection (index on guid)
- [ ] Batch article insertion if fetching many

**Database Indexes**:
- [ ] Index on rss_articles(rss_source_id, published_date)
- [ ] UNIQUE index on rss_articles(rss_source_id, article_guid)
- [ ] Index on rss_fetch_jobs(status, created_at)

### 10. Test Coverage (1 hour)

**Test Files**:
- [ ] tests/unit/test_rss_fetcher.py - 12 tests
- [ ] tests/unit/test_content_extractor.py - 8 tests
- [ ] tests/unit/test_article_service.py - 10 tests
- [ ] tests/integration/test_rss_api.py - 8 tests

**Coverage**: ≥80%

## Review Process

```bash
# Tests
pytest tests/unit/test_rss_fetcher.py tests/unit/test_content_extractor.py -v
pytest --cov=backend/services/rss_fetcher --cov=backend/services/content_extractor --cov-report=term-missing

# Functional test
# 1. Create RSS source with real feed URL
# 2. Trigger fetch
# 3. Verify articles created with full_content ≥1500 words
```

## Success Criteria

1. ✅ Feed fetching robust with error handling
2. ✅ Full content extraction ≥1500 words per article
3. ✅ SSRF protection implemented
4. ✅ Duplicate detection working
5. ✅ Test coverage ≥80%
6. ✅ Scheduled fetching integrated

**Time**: 4.5-5.5 hours
