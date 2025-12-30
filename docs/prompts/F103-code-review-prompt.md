# Code Review Prompt: F103 - LLM Interaction Enhancement

**Feature ID**: F103
**Design Document**: `docs/design/DD-F103-LLM-Interaction-Enhancement.md`
**Implementation Prompt**: `docs/prompts/F103-backend-implementation-prompt.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-12-30
**Workflow**: Workflow A - Full Pipeline (Phase 4: Code Review)

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the F103 implementation for PodForger.

Your mission is to verify the implementation:
1. Fixes the critical article/script mismatch bug
2. Enables Tavily research for topic scripts
3. Implements article summarization correctly
4. Follows TDD requirements
5. Meets PodForger coding standards
6. Has no security vulnerabilities

---

## Review Scope

### Files to Review

**Database Migration**:
- `backend/alembic/versions/2025_12_30_1000_f103_article_summary.py`

**New Service**:
- `backend/app/services/article_summarization_service.py`

**Modified Services**:
- `backend/app/services/episode_workflow_service.py` - Bug fix for article selection
- `backend/app/services/script_generation_service.py` - Bug fix + enhancements
- `backend/app/services/topic_research_service.py` - Integration verification

**Modified Model**:
- `backend/app/models/classification.py` - New `article_summary` field

**New Task**:
- `backend/app/tasks/episode_tasks.py` - `summarize_episode_articles` task

**Tests**:
- `backend/tests/unit/services/test_article_summarization_service.py`
- `backend/tests/unit/services/test_script_generation_service.py`
- `backend/tests/unit/services/test_article_script_linkage.py` (regression tests)
- `backend/tests/integration/services/test_episode_workflow_f103.py`

**Seed Data**:
- `database/seed/021_f103_llm_enhancement_config.sql`
- `database/seed/004_prompt_templates.sql` (updates)

**Documentation**:
- `docs/db_datamodel.md` (must be updated)

---

## Review Checklists

### 1. Critical Bug Fix: Article Selection Mismatch

**CRITICAL VERIFICATION** - This was the main bug reported:

- [ ] `_get_linked_articles_for_episode()` method added/used
- [ ] Method queries `episode_articles` table to get linked articles
- [ ] Method does NOT call `_select_articles_for_episode()` (the buggy re-selection)
- [ ] `generate_scripts_for_existing_episode()` uses the new method
- [ ] Regression test `test_episode_articles_match_script_content` exists
- [ ] Regression test `test_no_orphaned_articles_in_script` exists
- [ ] Regression test `test_article_selection_timing` exists

**Commands to Verify**:
```bash
# Ensure old buggy method is not called during script generation
rg "_select_articles_for_episode" backend/app/services/episode_workflow_service.py
# Should NOT be called in generate_scripts_for_existing_episode

# Ensure new method exists and is called
rg "_get_linked_articles_for_episode" backend/app/services/
```

---

### 2. Critical Bug Fix: Tavily Integration

**CRITICAL VERIFICATION** - Tavily exists but was never called:

- [ ] `_build_topic_prompt()` calls `TopicResearchService`
- [ ] Tavily research results included in topic script prompt
- [ ] Source URLs included for attribution
- [ ] Graceful fallback if Tavily fails or returns empty
- [ ] Test `test_topic_script_calls_tavily_research` exists
- [ ] Test `test_topic_script_uses_tavily_results` exists

**Commands to Verify**:
```bash
# Verify Tavily is imported and used in script generation
rg "TopicResearchService|research_topic|get_research_for_script" backend/app/services/script_generation_service.py
```

---

### 3. Database Migration

**Verification**:
- [ ] Migration file exists: `backend/alembic/versions/2025_12_30_1000_f103_article_summary.py`
- [ ] `upgrade()` adds `article_summary` TEXT column to `rss_article_classifications`
- [ ] `upgrade()` creates partial index `idx_rss_article_classifications_has_summary`
- [ ] `downgrade()` drops the index first, then the column
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)

**Commands to Verify**:
```bash
cd backend
alembic upgrade head
alembic current
alembic downgrade -1
alembic current
alembic upgrade head
```

---

### 4. Article Summarization Service

**Design Compliance**:
- [ ] `ArticleSummarizationService` class exists
- [ ] `summarize_articles_for_episode()` method implemented
- [ ] `summarize_article()` method implemented
- [ ] Uses `article_summarize` prompt template
- [ ] Respects `max_article_summary_size` config
- [ ] Includes podcast context (description_llm, content_areas)
- [ ] Skips already-summarized articles
- [ ] Stores summary in `classification.article_summary`

**Test Coverage**:
- [ ] `test_summarize_article_success` passes
- [ ] `test_summarize_article_respects_max_words` passes
- [ ] `test_summarize_article_uses_podcast_context` passes
- [ ] `test_summarize_article_handles_missing_description_llm` passes
- [ ] `test_skip_already_summarized_articles` passes
- [ ] `test_summarize_multiple_articles_for_episode` passes

---

### 5. Script Generation Enhancements

**News Script (`_build_news_prompt`)**:
- [ ] Uses article summaries when available
- [ ] Falls back to 500 char truncation when no summary
- [ ] Includes RSS source name for each article
- [ ] Includes podcast context (title, description, current_date, description_llm)
- [ ] Includes ALL linked articles (no `[:5]` limit)
- [ ] Test `test_news_script_uses_summary_when_available` passes
- [ ] Test `test_news_script_fallback_to_truncated_content` passes
- [ ] Test `test_news_script_includes_source_attribution` passes
- [ ] Test `test_news_script_includes_all_articles` passes

**Topic Script (`_build_topic_prompt`)**:
- [ ] Calls `TopicResearchService.research_topic()`
- [ ] Uses `get_research_for_script()` results
- [ ] Includes source URLs for attribution
- [ ] Includes podcast context
- [ ] Test `test_topic_script_calls_tavily_research` passes
- [ ] Test `test_topic_script_uses_tavily_results` passes
- [ ] Test `test_topic_script_includes_source_urls` passes

---

### 6. Episode Task Pipeline

**New Task**:
- [ ] `summarize_episode_articles` task registered
- [ ] Task gets episode and podcast from database
- [ ] Task calls `ArticleSummarizationService`
- [ ] Task returns status, summary_count, skipped_count
- [ ] Task handles errors gracefully

**Pipeline Order** (verify in episode_tasks.py):
- [ ] `episode_generation` queues `summarize_episode_articles`
- [ ] `summarize_episode_articles` queues `topic_discovery`
- [ ] OR pipeline adjusted to include summarization step

---

### 7. TDD Compliance

**Verification**:
```bash
# Run all F103-related tests
pytest backend/tests/unit/services/test_article_summarization_service.py -v
pytest backend/tests/unit/services/test_script_generation_service.py -v
pytest backend/tests/unit/services/test_article_script_linkage.py -v
pytest backend/tests/integration/services/test_episode_workflow_f103.py -v

# Check coverage
pytest --cov=backend/app/services/article_summarization_service --cov-report=term-missing
pytest --cov=backend/app/services/script_generation_service --cov-report=term-missing
```

- [ ] All unit tests pass (100% pass rate)
- [ ] All integration tests pass
- [ ] Test coverage >= 85% for new code
- [ ] Regression tests exist for both bugs
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] No skipped or commented-out tests

---

### 8. Code Quality

**Python Standards**:
- [ ] Type hints on all functions
- [ ] Docstrings on public functions (Google style)
- [ ] Async/await used correctly
- [ ] No blocking database calls
- [ ] `ruff check backend/` passes
- [ ] `mypy backend/` passes

**Commands**:
```bash
cd backend
ruff check app/services/article_summarization_service.py
ruff check app/services/script_generation_service.py
ruff check app/services/episode_workflow_service.py
mypy app/
```

---

### 9. Documentation

**Required Updates**:
- [ ] `docs/db_datamodel.md` updated with:
  - New `article_summary` field in `rss_article_classifications`
  - New index `idx_rss_article_classifications_has_summary`
- [ ] Code comments for complex logic
- [ ] Docstrings for all new functions

**Verification**:
```bash
git diff docs/db_datamodel.md
# Must show article_summary field and index
```

---

### 10. Seed Data

**Configuration**:
- [ ] `database/seed/021_f103_llm_enhancement_config.sql` exists
- [ ] Config `max_article_summary_size` defined (default: 1000)
- [ ] Config `enable_article_summarization` defined (default: true)
- [ ] Seed file is idempotent (ON CONFLICT DO UPDATE)

**Prompt Templates**:
- [ ] `article_summarize` template added to seed
- [ ] `script_news` template updated with F103 enhancements
- [ ] `script_topic` template updated with F103 enhancements
- [ ] `article_classification` template updated with description_llm

**Verification**:
```bash
# Test seed files
psql -d podforger_test < database/seed/021_f103_llm_enhancement_config.sql
psql -d podforger_test < database/seed/021_f103_llm_enhancement_config.sql
# Second run should succeed (idempotent)
```

---

### 11. Security

- [ ] No SQL injection vulnerabilities (uses SQLAlchemy ORM)
- [ ] Article content goes through `PromptInjectionValidator` (existing)
- [ ] LLM API keys from environment variables (not hardcoded)
- [ ] No secrets in code
- [ ] `bandit -r backend/app/services/article_summarization_service.py` clean

---

### 12. Performance

- [ ] Partial index created on `article_summary IS NOT NULL`
- [ ] Batch updates used when storing summaries (session.commit() after all)
- [ ] Summarization per article < 15s (LLM response time)
- [ ] No N+1 queries in `_get_linked_articles_for_episode()`

**N+1 Check**:
```bash
# Verify joinedload is used
rg "joinedload" backend/app/services/episode_workflow_service.py
```

---

## Severity Classification

### CRITICAL (Must Fix Before Merge)
- Article selection bug NOT fixed (scripts still discuss wrong articles)
- Tavily integration NOT working (topic scripts don't use research)
- Migration fails or rollback broken
- Regression tests missing for both bugs
- Security vulnerabilities

### HIGH (Should Fix Before Merge)
- Test coverage < 85%
- Missing error handling in summarization service
- Missing docstrings on public APIs
- `docs/db_datamodel.md` not updated
- Seed data not idempotent

### MEDIUM (Should Fix, Can Defer)
- Code style inconsistencies
- Missing edge case tests
- Suboptimal query patterns
- Minor performance issues

### LOW (Nice to Have)
- Variable naming suggestions
- Code comment improvements
- Additional logging

---

## Review Decision Criteria

**PASS**: Zero CRITICAL + Zero HIGH issues
**FAIL**: Any CRITICAL or unresolved HIGH issues

---

## Review Report Template

Generate report at: `docs/reports/F103-code-review-report.md`

```markdown
# F103 Code Review Report

**Feature**: LLM Interaction Enhancement
**Reviewer**: AI Code Reviewer Agent
**Date**: YYYY-MM-DD
**Decision**: [PASS / FAIL]

## Summary
[2-3 sentences summarizing the review]

## Critical Bug Fix Verification

### Article Selection Mismatch
- [x] New method `_get_linked_articles_for_episode` implemented
- [x] Method queries episode_articles table
- [x] Regression tests exist
- **Status**: FIXED / NOT FIXED

### Tavily Integration
- [x] TopicResearchService called in topic script generation
- [x] Research results included in prompt
- [x] Source URLs included
- **Status**: FIXED / NOT FIXED

## Checklist Results

### Database Migration
- [x] Migration file exists
- [x] Upgrade works
- [x] Downgrade works
- [x] docs/db_datamodel.md updated

### Article Summarization Service
- [x] Service implemented correctly
- [x] Uses prompt template
- [x] Respects config
- [x] Skips already summarized

### Script Generation
- [x] News script uses summaries
- [x] News script includes all articles
- [x] Topic script uses Tavily
- [x] Source attribution included

### TDD Compliance
- [x] Unit tests exist and pass
- [x] Integration tests exist and pass
- [x] Coverage: XX%

## Issues Found

### CRITICAL Issues
[None / List issues]

### HIGH Issues
[None / List issues]

### MEDIUM Issues
[None / List issues]

## Test Results
- Unit tests: PASS (X/X)
- Integration tests: PASS (X/X)
- Coverage: XX%

## Final Decision
**[PASS / FAIL]**

[If FAIL, list required fixes before re-review]
```

---

## Post-Review Actions

**If PASS**:
1. Approve implementation
2. Generate code review report with PASS status
3. Proceed to human approval (Workflow A Phase 5)

**If FAIL**:
1. Generate code review report with issues
2. Return to implementation phase
3. Developer fixes issues
4. Re-review (max 2 iterations)

---

**Review Prompt End**
