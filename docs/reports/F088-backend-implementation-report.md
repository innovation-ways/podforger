# F088 Backend Implementation Report

## Feature: Integrated Article Classification for Episode Generation

**Date:** 2025-12-11
**Status:** Complete
**Workflow:** B (Fast Track) - Backend-only enhancement, no API/schema changes

---

## Executive Summary

Successfully implemented F088: Integrated Article Classification that allows users to generate episodes immediately after creating a podcast. The classification process now runs automatically as part of the episode generation workflow, filtering articles by the podcast's content areas.

---

## Implementation Overview

### Files Created

| File | Purpose |
|------|---------|
| `database/seed/018_classification_config.sql` | Configuration values for classification system |
| `tests/unit/services/test_classification_job_service_f088.py` | Unit tests for ClassificationJobService enhancements |
| `tests/unit/services/test_episode_service_f088.py` | Unit tests for EpisodeService enhancements |
| `tests/unit/tasks/test_episode_tasks_f088.py` | Unit tests for episode_tasks integration |
| `tests/integration/services/test_integrated_classification.py` | Integration tests for F088 workflow |

### Files Modified

| File | Changes |
|------|---------|
| `app/core/exceptions.py` | Added `InsufficientArticlesError` exception class |
| `app/services/classification_job_service.py` | Added 4 new F088 methods for content area filtering |
| `app/services/episode_service.py` | Added 2 new F088 methods for classification integration |
| `app/tasks/episode_tasks.py` | Added classification stage to `generate_episode_content_task` |

---

## Technical Details

### 1. Configuration Seed (`018_classification_config.sql`)

Added 5 configuration values to `podforger_config` table:

```sql
- classification.default_classification_limit = 50
- classification.min_relevant_articles_for_news = 3
- classification.classification_timeout_seconds = 120
- classification.auto_classify_before_generation = true
- classification.max_article_age_days = 7
```

### 2. New Exception Class (`InsufficientArticlesError`)

Custom exception for handling insufficient articles during classification:

```python
class InsufficientArticlesError(Exception):
    def __init__(
        self,
        message: str,
        required_count: int,
        available_count: int,
        podcast_id: int | None = None,
    ):
        ...

    def to_dict(self) -> dict:
        # Returns structured error information
```

### 3. ClassificationJobService Enhancements

Added 4 new methods for F088:

| Method | Purpose |
|--------|---------|
| `get_unclassified_articles_for_podcast()` | Filters articles by podcast's content areas |
| `get_relevant_article_count()` | Counts classified relevant articles |
| `ensure_minimum_relevant_articles()` | Boolean check for minimum threshold |
| `classify_unclassified_for_podcast()` | Main entry point for integrated classification |

**Content Area Filtering Query:**
```
Podcast → PodcastContentArea → ContentArea → ContentAreaRSSSource → RSSSource → RSSArticle
```

### 4. EpisodeService Enhancements

Added 2 new methods:

| Method | Purpose |
|--------|---------|
| `get_llm_config_for_classification()` | Gets LLM config with `article_classification` usage context |
| `ensure_classified_articles()` | Main integration point for classification workflow |

### 5. Episode Task Integration

Modified `generate_episode_content_task`:

**Before (4 stages):**
1. Transition to generating_content
2. Select and associate articles
3. Transition to generating_topics
4. Queue topic discovery task

**After (5 stages):**
1. Transition to generating_content
2. **Ensure classified articles (F088)** ← NEW
3. Select and associate articles
4. Transition to generating_topics
5. Queue topic discovery task

Added specific error handling for `InsufficientArticlesError` with:
- Warning-level email alert
- Episode transition to failed state
- Structured error response with `error_type: "INSUFFICIENT_ARTICLES"`

---

## Test Results

### Unit Tests

| Test File | Tests | Status |
|-----------|-------|--------|
| `test_classification_job_service_f088.py` | 18 | ✅ PASS |
| `test_episode_service_f088.py` | 11 | ✅ PASS |
| `test_episode_tasks_f088.py` | 6 | ✅ PASS |
| **Total** | **35** | **✅ ALL PASS** |

### Integration Tests

Created 7 integration tests in `test_integrated_classification.py`:
- Content area filtering
- Article exclusion for classified items
- Relevant article counting
- Minimum article threshold validation
- LLM config retrieval

*Note: Integration tests require running database with migrations.*

### Code Quality

| Check | Status |
|-------|--------|
| Ruff linting | ✅ PASS (F088 code) |
| MyPy typing | ✅ PASS (F088 code) |
| Pre-existing issues | Unchanged |

---

## Key Design Decisions

### 1. Content Area Filtering vs. Global Classification

**Decision:** Filter articles by podcast's content areas during classification.

**Rationale:**
- More efficient: Only classify relevant articles
- Better relevance: Articles match podcast's focus
- Scalable: Each podcast gets its own classification context

### 2. Configuration-Driven Parameters

**Decision:** All thresholds configurable via `podforger_config` table.

**Rationale:**
- Runtime adjustability without deployments
- Per-environment configuration
- Easy tuning based on LLM performance

### 3. Graceful Degradation

**Decision:** Continue episode generation even if classification is skipped.

**Scenarios:**
- News disabled in segment_mix → Skip classification
- No content areas → Skip classification
- No LLM config → Log warning, continue
- Insufficient articles → Fail with specific error

### 4. Observability Integration

**Decision:** Wrap classification in `track_stage` for observability.

**Benefits:**
- Timing metrics for classification step
- Stage-level logging with episode context
- Integration with existing observability framework

---

## Migration Notes

### Database Seeds

The `018_classification_config.sql` seed file should be applied to add configuration values. It uses `ON CONFLICT` for idempotency.

### No Schema Changes

This feature is backend-only with no database schema modifications required.

### Backward Compatibility

- Existing episodes unaffected
- Classification runs only for new episode generation
- Skipped gracefully if configuration not present

---

## Testing Verification Commands

```bash
# Run all F088 unit tests
pytest tests/unit/services/test_classification_job_service_f088.py \
       tests/unit/services/test_episode_service_f088.py \
       tests/unit/tasks/test_episode_tasks_f088.py -v

# Run F088 integration tests (requires database)
pytest tests/integration/services/test_integrated_classification.py -v

# Check linting
ruff check app/services/classification_job_service.py \
           app/services/episode_service.py \
           app/tasks/episode_tasks.py \
           app/core/exceptions.py
```

---

## Remaining Work

1. **Integration Test Execution:** Run integration tests with live database
2. **End-to-End Validation:** Test complete episode generation flow
3. **LLM Config Seed:** Ensure `article_classification` LLM config exists in production

---

## Summary

F088 Integrated Article Classification has been successfully implemented following TDD methodology. The feature enables immediate episode generation after podcast creation by automatically classifying articles based on content areas. All unit tests pass, code quality checks pass for new code, and the implementation follows existing patterns.
