# Code Review Prompt: F088 - Integrated Article Classification

**Feature ID**: F088
**Design Document**: `docs/design/DD-F088-Integrated-Classification.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-12-11
**Workflow**: Workflow B - Phase 4 (Code Review - Focused)

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of **F088 - Integrated Article Classification in Episode Generation** for PodForger.

Your goal is to ensure the implementation:
1. Follows the design document specifications
2. Adheres to TDD practices
3. Meets security and performance requirements
4. Has adequate test coverage (≥85%)
5. Follows PodForger coding guidelines

---

## Required Reading

**Review these documents before starting:**

1. **Design Document**: `docs/design/DD-F088-Integrated-Classification.md`
2. **Implementation Report**: `docs/reports/F088-implementation-report.md`
3. **CLAUDE.md** - PodForger coding guidelines
4. **docs/AI_DEVELOPMENT_GUIDELINE.md** - Quality standards

---

## Files to Review

### Modified Files

| File | Expected Changes |
|------|------------------|
| `backend/app/services/classification_job_service.py` | New `get_unclassified_articles_for_podcast()` method, modified `get_unclassified_articles()` |
| `backend/app/services/episode_service.py` | New `ensure_classified_articles()` method and helpers |
| `backend/app/tasks/episode_tasks.py` | Classification integration in `generate_episode_content_task` |
| `backend/app/core/exceptions.py` | New `InsufficientArticlesError` exception |

### New Files

| File | Purpose |
|------|---------|
| `database/seed/018_classification_config.sql` | Configuration seed data |
| `backend/tests/unit/services/test_classification_job_service_f088.py` | Unit tests for ClassificationJobService |
| `backend/tests/unit/services/test_episode_service_f088.py` | Unit tests for EpisodeService |
| `backend/tests/unit/tasks/test_episode_tasks_f088.py` | Unit tests for episode tasks |
| `backend/tests/integration/services/test_integrated_classification.py` | Integration tests |

---

## Review Checklist

### 1. Design Document Compliance ⚠️ CRITICAL

**Verify Implementation Matches Design:**

- [ ] `get_unclassified_articles_for_podcast()` filters by podcast's content areas
- [ ] Query joins through: `RSSArticle → RSSSource → ContentAreaRSSSource → PodcastContentArea`
- [ ] Config values read from `podforger_config` table
- [ ] Default classification limit is 50 (configurable)
- [ ] Minimum relevant articles threshold is 3 (configurable)
- [ ] Classification timeout is 120 seconds (configurable)
- [ ] Episode generation triggers classification when `include_news == true`
- [ ] Episode generation skips classification when `include_news == false`
- [ ] `InsufficientArticlesError` raised when < 3 relevant articles

**Verification Command:**
```bash
# Check implementation matches design
rg "get_unclassified_articles_for_podcast" backend/app/services/
rg "ensure_classified_articles" backend/app/services/
rg "InsufficientArticlesError" backend/app/
```

---

### 2. TDD Compliance ⚠️ CRITICAL

**Verify Tests Were Written First:**

- [ ] Unit tests exist for `get_unclassified_articles_for_podcast()`
- [ ] Unit tests exist for `ensure_classified_articles()`
- [ ] Unit tests exist for modified `generate_episode_content_task`
- [ ] Tests cover happy path scenarios
- [ ] Tests cover error scenarios
- [ ] Tests cover edge cases (empty results, timeout, etc.)

**Test Categories Required:**

| Category | Test Cases Required |
|----------|---------------------|
| Content Area Filtering | Articles filtered by podcast's content areas |
| Config Integration | Limit read from config, default fallback |
| Classification Triggering | Triggered when news enabled, skipped when disabled |
| Insufficient Articles | Error raised when < min articles |
| Timeout Handling | Graceful handling of classification timeout |
| No Unclassified Articles | Success when enough existing articles |

**Verification Command:**
```bash
# Run all F088 tests
pytest backend/tests/unit/services/test_classification_job_service_f088.py -v
pytest backend/tests/unit/services/test_episode_service_f088.py -v
pytest backend/tests/unit/tasks/test_episode_tasks_f088.py -v

# Check test coverage
pytest --cov=backend/app/services/classification_job_service \
       --cov=backend/app/services/episode_service \
       --cov=backend/app/tasks/episode_tasks \
       --cov-report=term-missing
```

**Coverage Requirement:**
- [ ] Overall test coverage ≥ 85%
- [ ] New code coverage ≥ 90%
- [ ] No critical paths untested

---

### 3. Code Quality ⚠️ HIGH

**Python Standards:**

- [ ] All functions have type hints
- [ ] All public functions have docstrings (Google style)
- [ ] Async/await used correctly
- [ ] No blocking I/O operations
- [ ] Proper error handling with specific exceptions
- [ ] Structured logging with structlog

**Example Correct Pattern:**
```python
async def get_unclassified_articles_for_podcast(
    self,
    podcast_id: int,
    limit: int | None = None
) -> list[int]:
    """
    Get article IDs that haven't been classified for this podcast.

    Args:
        podcast_id: Podcast ID
        limit: Maximum articles to return

    Returns:
        List of article IDs
    """
    # Implementation
```

**Verification Command:**
```bash
# Linting
ruff check backend/app/services/classification_job_service.py
ruff check backend/app/services/episode_service.py
ruff check backend/app/tasks/episode_tasks.py

# Type checking
mypy backend/app/services/classification_job_service.py
mypy backend/app/services/episode_service.py
mypy backend/app/tasks/episode_tasks.py
```

---

### 4. Database Query Review ⚠️ HIGH

**Verify Query Efficiency:**

- [ ] Content area filtering query uses proper joins (not subqueries)
- [ ] Query uses `NOT EXISTS` for exclusion (more efficient than `NOT IN`)
- [ ] Query has `ORDER BY published_date DESC` for freshness
- [ ] Query has `LIMIT` to prevent unbounded results
- [ ] Query uses existing indexes

**Expected Query Pattern:**
```python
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
            not_(exists(...))
        )
    )
    .order_by(RSSArticle.published_date.desc())
    .limit(limit)
)
```

**Index Usage Verification:**
- Query should use: `idx_podcast_content_areas_podcast_id`
- Query should use: `idx_rss_articles_source_id`
- Query should use: `idx_rss_article_classifications_article_podcast`

---

### 5. Security Review ⚠️ HIGH

**Security Checklist:**

- [ ] All queries use SQLAlchemy ORM (parameterized)
- [ ] No SQL string interpolation
- [ ] No hardcoded secrets or API keys
- [ ] Input validation for podcast_id (should be int)
- [ ] Config values validated by ConfigService
- [ ] Proper authorization maintained (existing episode generation auth)

**Verification Command:**
```bash
# Security scan
bandit -r backend/app/services/classification_job_service.py
bandit -r backend/app/services/episode_service.py
bandit -r backend/app/tasks/episode_tasks.py

# Check for SQL injection patterns
rg "f\"SELECT|f\"INSERT|f\"UPDATE|f\"DELETE" backend/app/
```

**Auto-Fail Criteria:**
- ❌ Any SQL string interpolation
- ❌ Hardcoded credentials
- ❌ Missing input validation

---

### 6. Error Handling Review ⚠️ HIGH

**Error Handling Requirements:**

- [ ] `InsufficientArticlesError` properly defined
- [ ] `InsufficientArticlesError` caught in episode task
- [ ] Episode transitions to FAILED state on error
- [ ] Alert sent on insufficient articles
- [ ] Timeout handled gracefully (doesn't crash)
- [ ] Partial classification results handled

**Expected Error Flow:**
```
InsufficientArticlesError raised
    → Episode state → FAILED
    → Email alert sent
    → Return {"status": "error", "message": "..."}
```

**Verification:**
- [ ] Check exception is caught
- [ ] Check state transition to FAILED
- [ ] Check alert is triggered

---

### 7. Seed Data Review ⚠️ MEDIUM

**Verify Seed File:**

- [ ] File exists at `database/seed/018_classification_config.sql`
- [ ] Uses `ON CONFLICT` for idempotency
- [ ] All three config values present:
  - `default_classification_limit` = 50
  - `min_relevant_articles_for_news` = 3
  - `classification_timeout_seconds` = 120
- [ ] Config values have correct `value_type` (integer)
- [ ] Descriptions are clear and helpful

**Verification Command:**
```bash
# Check seed file
cat database/seed/018_classification_config.sql

# Test idempotency
psql -d podforger < database/seed/018_classification_config.sql
psql -d podforger < database/seed/018_classification_config.sql  # Run twice
```

---

### 8. Logging and Observability ⚠️ MEDIUM

**Logging Requirements:**

- [ ] Log when classification starts
- [ ] Log article count retrieved
- [ ] Log classification results (classified, relevant, failed)
- [ ] Log timeout warnings
- [ ] Log insufficient articles errors
- [ ] Use structlog with context (podcast_id, episode_id)

**Expected Log Points:**
```python
logger.info("unclassified_articles_for_podcast_retrieved", podcast_id=..., article_count=...)
logger.info("classification_completed_for_episode_generation", podcast_id=..., articles_classified=...)
logger.warning("classification_timeout_reached", podcast_id=..., timeout_seconds=...)
logger.error("insufficient_articles_for_episode", episode_id=..., error=...)
```

---

### 9. Performance Review ⚠️ MEDIUM

**Performance Requirements:**

- [ ] Classification query < 100ms (verify with EXPLAIN)
- [ ] Timeout mechanism prevents infinite waits
- [ ] No N+1 queries
- [ ] Proper use of `limit` to bound results

**Performance Red Flags:**
- ❌ Loop that fetches articles individually
- ❌ Missing LIMIT clause
- ❌ Unbounded classification (no timeout)

---

### 10. Integration Points Review ⚠️ MEDIUM

**Verify Integration:**

- [ ] `ensure_classified_articles` called from correct location in task
- [ ] Called BEFORE `select_and_associate_articles`
- [ ] Only called when `has_news_segment == True`
- [ ] Default to `True` when `segment_mix` is None
- [ ] Results logged but don't block workflow

---

## Severity Levels

### CRITICAL 🔴 (Must Fix Before Merge)

- Missing TDD (tests written after implementation)
- Test coverage < 85%
- SQL injection vulnerability
- Missing error handling
- Implementation doesn't match design
- Breaking changes to existing functionality

### HIGH 🟠 (Should Fix Before Merge)

- Missing documentation (docstrings)
- Missing logging at key points
- Suboptimal query performance
- Missing seed data
- Incomplete error handling

### MEDIUM 🟡 (Should Fix, Can Defer)

- Code style issues
- Missing edge case tests
- Verbose logging
- Minor refactoring opportunities

### LOW ⚪ (Nice to Have)

- Variable naming suggestions
- Comment improvements
- Alternative approaches

---

## Review Decision

### PASS Criteria

- [ ] Zero CRITICAL issues
- [ ] Zero HIGH issues (or all approved with documentation)
- [ ] Test coverage ≥ 85%
- [ ] All linting checks pass
- [ ] All tests pass

### FAIL Criteria

- ❌ Any CRITICAL issue present
- ❌ Any unresolved HIGH issue
- ❌ Test coverage < 85%
- ❌ Tests failing

---

## Review Report Template

Generate a review report at: `docs/reports/F088-code-review-report.md`

```markdown
# Code Review Report: F088 - Integrated Article Classification

**Review Date**: YYYY-MM-DD
**Reviewer**: AI Code Reviewer Agent
**Implementation Report**: docs/reports/F088-implementation-report.md

---

## Summary

**Overall Decision**: PASS / FAIL

**Test Coverage**: XX%

**Issues Found**:
- CRITICAL: X
- HIGH: X
- MEDIUM: X
- LOW: X

---

## Detailed Findings

### CRITICAL Issues
[List each issue with file, line, description, and fix required]

### HIGH Issues
[List each issue]

### MEDIUM Issues
[List each issue]

### LOW Issues
[List each issue]

---

## Verification Results

### Test Results
```
[Paste pytest output]
```

### Linting Results
```
[Paste ruff output]
```

### Type Check Results
```
[Paste mypy output]
```

### Security Scan Results
```
[Paste bandit output]
```

---

## Checklist Completion

- [ ] Design compliance verified
- [ ] TDD compliance verified
- [ ] Code quality verified
- [ ] Database queries verified
- [ ] Security verified
- [ ] Error handling verified
- [ ] Seed data verified
- [ ] Logging verified
- [ ] Performance verified
- [ ] Integration verified

---

## Recommendation

[PASS with conditions / FAIL with fixes required]

### Required Actions (if FAIL)
1. [Action 1]
2. [Action 2]

### Suggested Improvements (if PASS)
1. [Improvement 1]
2. [Improvement 2]
```

---

**Prompt End**
