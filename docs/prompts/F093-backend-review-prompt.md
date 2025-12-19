# Code Review Prompt: F093 - Episode Segment Enhancement (Backend)

**Feature ID**: F093
**Design Document**: `docs/design/DD-F093-Episode-Segment-Enhancement.md`
**Implementation Report**: `docs/reports/F093-backend-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-12-19
**Workflow**: Workflow A - Phase 4 (Code Review)

---

## AI Development Strategy Context

This prompt follows the AI Development Strategy. For detailed agent behavior, reference:
- **Code Reviewer Agent**: `docs/prompts/agents/06_CODE_REVIEWER_AGENT.md`

**Key Review Areas**:
- Contract compliance verification
- OWASP Top 10 security checklist
- Performance review (N+1 queries, indexes)
- Test coverage enforcement (85%+)

---

## Mission

You are an **AI Code Reviewer Agent** reviewing the backend implementation of F093.

**Read These Documents Completely**:
1. Design Document: `docs/design/DD-F093-Episode-Segment-Enhancement.md`
2. Implementation Report: `docs/reports/F093-backend-implementation-report.md`
3. AI Development Guideline: `docs/AI_DEVELOPMENT_GUIDELINE.md`

---

## Review Stages

### Stage 1: Seed Data Verification (CRITICAL)

**Verify Seed File**:

```bash
# Check seed file exists
ls -la database/seed/018_research_config.sql

# Verify content
cat database/seed/018_research_config.sql

# Test application
psql -d podforger -f database/seed/018_research_config.sql

# Verify data
psql -d podforger -c "SELECT * FROM podforger_config WHERE module='research';"
```

**Checklist**:
- [ ] Seed file exists at `database/seed/018_research_config.sql`
- [ ] Uses `ON CONFLICT DO UPDATE` for idempotency
- [ ] Config key is `research_min_relevance`
- [ ] Default value is `75`
- [ ] Value type is `integer`
- [ ] `docs/db_datamodel.md` updated with new config

**Critical Issues (FAIL if found)**:
- Seed file missing
- Not idempotent (fails on re-run)
- Wrong config key or value

---

### Stage 2: Utility Function Verification (HIGH)

**Verify Domain Extraction**:

```bash
# Check utility file exists
grep -A30 "extract_domain_from_url" backend/app/core/utils.py
```

**Checklist**:
- [ ] Function exists in `backend/app/core/utils.py`
- [ ] Handles `www.` prefix removal
- [ ] Handles subdomain removal (e.g., `blog.example.com` -> `example.com`)
- [ ] Handles two-part TLDs (e.g., `.co.uk`)
- [ ] Has proper error handling (returns original URL on failure)
- [ ] Has comprehensive docstring with examples

**Test Edge Cases**:
- [ ] `https://www.example.com/path` -> `example.com`
- [ ] `https://blog.example.com/path` -> `example.com`
- [ ] `https://www.bbc.co.uk/news` -> `bbc.co.uk`
- [ ] `https://techcrunch.com/article` -> `techcrunch.com`
- [ ] Invalid URL returns original input

---

### Stage 3: Schema Verification (CRITICAL)

**Verify Pydantic Schemas**:

```bash
# Check new schemas in episode.py
grep -A15 "TopicInfoResponse" backend/app/schemas/episode.py
grep -A15 "TopicReferenceResponse" backend/app/schemas/episode.py
grep -A15 "NewsArticleResponse" backend/app/schemas/episode.py
grep -A20 "EpisodeSegmentEnhancedResponse" backend/app/schemas/episode.py
```

**Checklist**:
- [ ] `TopicInfoResponse` schema exists with correct fields
- [ ] `TopicReferenceResponse` schema exists with `source` field for domain
- [ ] `NewsArticleResponse` schema exists with `article_order` field
- [ ] `EpisodeSegmentEnhancedResponse` extends base segment response
- [ ] All schemas have `from_attributes = True` for ORM compatibility
- [ ] Optional fields properly typed

**Field Verification**:

| Schema | Required Fields | Optional Fields |
|--------|----------------|-----------------|
| TopicInfoResponse | topic_id, topic_title | topic_description |
| TopicReferenceResponse | result_id, title, source, url, fetched_date | summary, relevance_score |
| NewsArticleResponse | article_id, title, source, url, article_order | author, published_date, summary |
| EpisodeSegmentEnhancedResponse | (inherits base) | topic_info, references, news_articles |

---

### Stage 4: Service Implementation Verification (CRITICAL)

**Verify Helper Methods**:

```bash
# Check helper methods
grep -A25 "_get_topic_info" backend/app/services/episode_service.py
grep -A40 "_get_topic_references" backend/app/services/episode_service.py
grep -A30 "_get_news_articles" backend/app/services/episode_service.py
```

**Checklist - _get_topic_info**:
- [ ] Queries `topics` table by `topic_id`
- [ ] Returns `TopicInfoResponse` or `None`
- [ ] Uses async/await

**Checklist - _get_topic_references**:
- [ ] Queries `topic_search_results` table
- [ ] Filters by `topic_id`
- [ ] Filters by `relevance_score >= min_relevance`
- [ ] Orders by `relevance_score DESC`
- [ ] Extracts summary from JSON `result_summary` field
- [ ] Uses `extract_domain_from_url` for `source` field
- [ ] Returns empty list (not None) when no results

**Checklist - _get_news_articles**:
- [ ] Joins `episode_articles` with `rss_articles`
- [ ] Filters by `episode_id`
- [ ] Orders by `article_order`
- [ ] Uses `extract_domain_from_url` for `source` field
- [ ] Falls back to `description` when `summary` is null
- [ ] Returns empty list (not None) when no articles

**Verify Episode Detail Enhancement**:

```bash
# Check get_episode_detail integration
grep -A50 "get_episode_detail" backend/app/services/episode_service.py | head -60
```

**Checklist**:
- [ ] Reads `research_min_relevance` from config service
- [ ] Enhances topic segments with `topic_info` and `references`
- [ ] Enhances news segments with `news_articles`
- [ ] Non-topic segments have null `topic_info`
- [ ] Uses default value (75) if config not found

---

### Stage 5: Public Episode Service Verification (HIGH)

**Verify Public Endpoint**:

```bash
# Check public episode service
grep -A30 "get_episode_detail\|get_public_episode" backend/app/services/public_podcast_service.py
```

**Checklist**:
- [ ] Public episode detail also includes enhanced segment data
- [ ] Same logic as private endpoint
- [ ] Properly handles segment enhancement for public episodes

---

### Stage 6: Performance Review (HIGH)

**Check for N+1 Queries**:

```bash
# Look for loops that query database
grep -n "for.*in.*segments" backend/app/services/episode_service.py
grep -n "await.*db.execute" backend/app/services/episode_service.py
```

**Checklist**:
- [ ] No N+1 queries (avoid db query per segment in loop)
- [ ] Topic references fetched efficiently (single query per topic)
- [ ] News articles fetched once per episode (not per segment)
- [ ] Uses existing indexes on `topic_search_results.topic_id`

**Query Optimization**:
- Consider batch-loading all topic info for segments
- Consider batch-loading all references for all topic IDs
- News articles only need one query per episode

---

### Stage 7: TDD Compliance Verification (CRITICAL)

**Run Tests**:

```bash
# Run unit tests
pytest backend/tests/unit/services/test_episode_service_f093.py -v

# Run integration tests
pytest backend/tests/integration/api/test_episode_detail_f093.py -v

# Check coverage
pytest --cov=backend --cov-report=term-missing
```

**Checklist**:
- [ ] Unit test file exists
- [ ] Integration test file exists
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage >= 85%
- [ ] Tests cover:
  - [ ] Domain extraction edge cases
  - [ ] Topic info retrieval
  - [ ] References filtering by relevance
  - [ ] Empty references when none meet threshold
  - [ ] News articles retrieval
  - [ ] JSON summary extraction
  - [ ] Config value usage

---

### Stage 8: Security Review (HIGH)

**Run Security Scan**:

```bash
bandit -r backend/app/core/utils.py -ll
bandit -r backend/app/services/episode_service.py -ll
```

**Checklist**:
- [ ] No CRITICAL issues
- [ ] No HIGH issues
- [ ] JSON parsing uses try/except for safety
- [ ] URL parsing uses try/except for safety
- [ ] Uses parameterized queries (SQLAlchemy ORM)
- [ ] No SQL injection vulnerabilities
- [ ] External URLs not executed or redirected to

---

### Stage 9: Code Quality Review (MEDIUM)

**Run Linting**:

```bash
ruff check backend/app/core/utils.py
ruff check backend/app/schemas/episode.py
ruff check backend/app/services/episode_service.py
mypy backend/app/core/utils.py
mypy backend/app/schemas/episode.py
mypy backend/app/services/episode_service.py
```

**Checklist**:
- [ ] No linting errors
- [ ] No type errors
- [ ] Docstrings present on all functions
- [ ] Code follows project conventions
- [ ] Imports properly organized

---

## PASS/FAIL Criteria

**Decision Criteria**:
- **PASS**: Zero CRITICAL issues + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

---

## Output: Code Review Report

Generate report at: `docs/reports/F093-backend-code-review-report.md`

**Report Must Include**:
- Review summary (all stages)
- Issues found (categorized by severity)
- PASS/FAIL decision
- Test coverage percentage
- Verification commands used
- Recommendations

---

**Review Prompt End**
