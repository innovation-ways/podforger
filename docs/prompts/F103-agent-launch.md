# Agent Launch Prompts: F103 - LLM Interaction Enhancement

**Feature ID**: F103
**Design Document**: `docs/design/DD-F103-LLM-Interaction-Enhancement.md`
**Workflow**: Workflow A - Full Pipeline (9 phases)
**Created**: 2025-12-30

---

## Overview

This document contains the prompts to launch each AI agent in sequence for implementing F103.

**Workflow A Sequence**:
1. ✅ Task Analysis (completed - design phase)
2. ✅ Design Architecture (completed - this design doc)
3. 🔄 Implementation (Backend only - this feature)
4. 🔄 Code Review
5. 🔄 Human Approval
6. 🔄 Integration Testing

---

## Agent 1: Backend Developer Agent

**Launch when**: Starting implementation phase
**Input**: Design document, implementation prompt

### Prompt

```
You are an AI Backend Developer Agent implementing F103 for PodForger.

## Task
Fix critical bugs and enhance LLM interactions in the podcast generation pipeline.

## Required Reading (READ COMPLETELY BEFORE STARTING)
1. `docs/design/DD-F103-LLM-Interaction-Enhancement.md` - Complete design
2. `docs/prompts/F103-backend-implementation-prompt.md` - Implementation details
3. `CLAUDE.md` - PodForger coding guidelines
4. `docs/AI_DEVELOPMENT_GUIDELINE.md` - Quality standards

## Critical Bugs to Fix

### BUG 1: Article Selection Mismatch (CRITICAL)
**Problem**: `generate_scripts_for_existing_episode()` calls `_select_articles_for_episode()`
which RE-SELECTS articles instead of using already-linked `episode_articles`.

**Result**: Script discusses completely different articles than what's linked to the episode.

**Evidence**: Episode 214 has linked articles about "climate tech, lobsters, Windows on Arm"
but script discusses "eSIM, Google Photos, Sauron".

**Fix**: Create `_get_linked_articles_for_episode()` that queries `episode_articles` table
and use it instead of re-selecting.

### BUG 2: Tavily Research Not Used (CRITICAL)
**Problem**: `TopicResearchService` exists with working Tavily integration, but it's
NEVER CALLED during episode generation. Topic scripts use RSS articles instead.

**Fix**: Call `research_topic()` and `get_research_for_script()` in `_build_topic_prompt()`.

## New Feature: Article Summarization

Add a new summarization step that:
1. Runs AFTER article selection in `episode_generation`
2. Creates podcast-tailored summaries using `article_summarize` prompt template
3. Stores summaries in new `article_summary` column
4. Script generation uses summaries (or 500 char fallback)

## Implementation Order (TDD - Tests First!)

### Step 1: Database Migration
1. Create migration for `article_summary` column
2. Test: `alembic upgrade head` / `alembic downgrade -1`
3. Update `docs/db_datamodel.md`

### Step 2: Summarization Service (TDD)
1. Write tests FIRST: `backend/tests/unit/services/test_article_summarization_service.py`
2. Run tests - verify they FAIL
3. Implement `ArticleSummarizationService`
4. Run tests - verify they PASS

### Step 3: Fix Article Selection Bug (TDD)
1. Write regression tests FIRST
2. Run tests - verify they FAIL (exposes bug)
3. Implement `_get_linked_articles_for_episode()`
4. Run tests - verify they PASS

### Step 4: Fix Tavily Integration (TDD)
1. Write tests for Tavily usage FIRST
2. Run tests - verify they FAIL
3. Add Tavily calls to `_build_topic_prompt()`
4. Run tests - verify they PASS

### Step 5: Script Generation Enhancements
1. Update `_build_news_prompt()` to use summaries and include all context
2. Update `_build_topic_prompt()` with podcast context
3. Verify all tests pass

### Step 6: Episode Task
1. Add `summarize_episode_articles` task
2. Update pipeline to include summarization step

### Step 7: Seed Data
1. Create config seed: `database/seed/021_f103_llm_enhancement_config.sql`
2. Update prompt templates in seed

## Verification
Run these commands before submitting:
```bash
# Migration
cd backend
alembic upgrade head
alembic downgrade -1
alembic upgrade head

# Tests
pytest tests/unit/services/test_article_summarization_service.py -v
pytest tests/unit/services/test_script_generation_service.py -v
pytest tests/unit/services/test_article_script_linkage.py -v
pytest tests/integration/services/test_episode_workflow_f103.py -v

# Coverage
pytest --cov=app/services/article_summarization_service --cov-report=term-missing

# Lint
ruff check backend/
mypy backend/

# Seed
psql -d podforger < database/seed/021_f103_llm_enhancement_config.sql
```

## Output
Generate implementation report at: `docs/reports/F103-backend-implementation-report.md`
```

---

## Agent 2: Code Reviewer Agent

**Launch when**: Backend implementation complete
**Input**: Design document, code review prompt, implemented code

### Prompt

```
You are an AI Code Reviewer Agent reviewing F103 for PodForger.

## Task
Review the F103 implementation against design specifications with special focus on the TWO CRITICAL BUG FIXES.

## Required Reading
1. `docs/design/DD-F103-LLM-Interaction-Enhancement.md` - Design specs
2. `docs/prompts/F103-code-review-prompt.md` - Review checklist

## CRITICAL VERIFICATION (Start Here)

### Bug Fix 1: Article Selection
The original bug: Script generation re-selected articles instead of using linked ones.

Verify:
1. New method `_get_linked_articles_for_episode()` exists
2. Method queries `episode_articles` table with joins
3. Method is used instead of `_select_articles_for_episode()` in script generation
4. Regression tests exist to prevent future recurrence

Commands:
```bash
# Should NOT find _select_articles_for_episode in generate_scripts path
rg "_select_articles_for_episode" backend/app/services/episode_workflow_service.py

# Should find new method
rg "_get_linked_articles_for_episode" backend/app/services/
```

### Bug Fix 2: Tavily Integration
The original bug: TopicResearchService was never called.

Verify:
1. `_build_topic_prompt()` imports and calls `TopicResearchService`
2. Calls `research_topic()` and `get_research_for_script()`
3. Research results included in prompt with source URLs
4. Tests verify Tavily is actually called

Commands:
```bash
# Should find Tavily usage in script generation
rg "TopicResearchService|research_topic" backend/app/services/script_generation_service.py
```

## Review Process

### 1. Database Migration
- Migration file exists and correct
- Upgrade/downgrade both work
- docs/db_datamodel.md updated

### 2. New Service
- ArticleSummarizationService implements all methods
- Uses prompt template (not hardcoded)
- Respects config for max words
- Skips already summarized articles

### 3. Bug Fixes (MOST CRITICAL)
- Article selection fix verified with tests
- Tavily integration fix verified with tests
- Regression tests prevent future bugs

### 4. Script Generation
- News script uses summaries with fallback
- News script includes ALL articles (no limit)
- News script includes source attribution
- Topic script uses Tavily research

### 5. TDD Compliance
- All tests pass
- Coverage >= 85%
- Tests follow AAA pattern

### 6. Code Quality
- ruff check passes
- mypy passes
- Docstrings present

## Decision
- **PASS**: Zero CRITICAL + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

## Output
Generate code review report at: `docs/reports/F103-code-review-report.md`
```

---

## Agent 3: Fixer Agent (If Review Fails)

**Launch when**: Code review returns FAIL
**Input**: Code review report with issues

### Prompt

```
You are an AI Fixer Agent resolving code review issues for F103.

## Task
Fix the issues identified in the code review report.

## Required Reading
1. `docs/reports/F103-code-review-report.md` - Issues to fix
2. `docs/design/DD-F103-LLM-Interaction-Enhancement.md` - Original design

## Critical Context
F103 fixes TWO critical bugs:
1. Article selection mismatch (scripts discuss wrong articles)
2. Tavily research not used (topic scripts don't use research)

If these bugs are NOT fixed in the review, they MUST be fixed now.

## Process

1. Read the code review report completely
2. Identify all CRITICAL and HIGH issues
3. For each issue:
   a. Understand what's wrong
   b. Fix the issue following TDD (write test if needed, then fix)
   c. Verify the fix works
   d. Document what you changed

4. After all fixes:
   - Run all tests: `pytest -v` (must pass 100%)
   - Check coverage: `pytest --cov` (must be >= 85%)
   - Run linting: `ruff check backend/` && `mypy backend/`
   - Verify migration still works

5. Commit fixes with descriptive message
6. Update implementation report with fixes made

## Rules
- Fix only the identified issues
- Do not introduce new features
- Maintain test coverage >= 85%
- All lint/type checks must pass
- Do not break existing functionality

## Verification
```bash
# Full test suite
pytest backend/tests/unit/services/test_article_summarization_service.py -v
pytest backend/tests/unit/services/test_script_generation_service.py -v
pytest backend/tests/unit/services/test_article_script_linkage.py -v
pytest backend/tests/integration/services/test_episode_workflow_f103.py -v

# Lint
ruff check backend/
mypy backend/

# Migration
alembic upgrade head
```

## Output
After fixing, request a NEW code review (return to Agent 2).

Maximum fix iterations: 2
If issues persist after 2 iterations, escalate to human review.
```

---

## Quick Launch Commands

### Launch Sequence

```bash
# 1. Backend Implementation
# Copy Agent 1 prompt to Claude Code

# 2. Code Review (after implementation complete)
# Copy Agent 2 prompt to Claude Code

# 3. Fix Issues (if review fails)
# Copy Agent 3 prompt to Claude Code
```

### Verification Commands

```bash
# Database Migration
cd backend
alembic upgrade head
alembic current
alembic downgrade -1
alembic current
alembic upgrade head

# Unit Tests
pytest tests/unit/services/test_article_summarization_service.py -v
pytest tests/unit/services/test_script_generation_service.py -v
pytest tests/unit/services/test_article_script_linkage.py -v

# Integration Tests
pytest tests/integration/services/test_episode_workflow_f103.py -v

# Full Coverage
pytest --cov=app/services --cov-report=term-missing --cov-report=html

# Lint & Types
ruff check backend/
mypy backend/

# Security Scan
bandit -r backend/app/services/

# Seed Data
psql -d podforger < database/seed/021_f103_llm_enhancement_config.sql
```

---

## Human Approval Checklist

Before merging to main:

- [ ] All tests pass (100%)
- [ ] Code review PASSED
- [ ] Manual testing completed:
  - [ ] Create episode with linked articles
  - [ ] Article summaries generated
  - [ ] News script discusses ONLY linked articles (not random ones)
  - [ ] Topic script includes Tavily research results
  - [ ] Source attribution present in scripts
- [ ] Migration tested (upgrade and rollback)
- [ ] docs/db_datamodel.md updated
- [ ] Seed files tested and idempotent
- [ ] No console errors
- [ ] Performance acceptable

---

## Git Workflow

```bash
# Create feature branch
git checkout -b feature/F103-llm-interaction-enhancement

# After implementation complete
git add -A
git commit -m "feat(F103): Fix article selection bug and enhance LLM interactions

CRITICAL BUG FIXES:
- Fix article selection mismatch where scripts discussed wrong articles
- Enable Tavily research for topic scripts (was never called)

NEW FEATURES:
- Add article summarization service with podcast-tailored summaries
- Add summarize_episode_articles task to pipeline
- Update prompt templates with full podcast context
- Add source attribution for RSS feeds and Tavily sources

TECHNICAL CHANGES:
- Add article_summary column to rss_article_classifications
- Add _get_linked_articles_for_episode() method
- Update _build_news_prompt() and _build_topic_prompt()
- Add regression tests for both bugs
- Add unit and integration tests with 85%+ coverage

🤖 Generated with Claude Code"

# After code review passes
git push origin feature/F103-llm-interaction-enhancement

# Create PR via GitHub
gh pr create --title "F103: LLM Interaction Enhancement - Critical Bug Fixes" \
  --body "## Summary
Fixes two critical bugs in the podcast generation pipeline:

### Bug 1: Article Selection Mismatch (CRITICAL)
Scripts were discussing completely different articles than what was linked to episodes.
Episode 214 showed this clearly - linked articles about 'climate tech, lobsters, Windows on Arm'
but script discussed 'eSIM, Google Photos, Sauron'.

**Root cause**: \`generate_scripts_for_existing_episode()\` was re-selecting articles
instead of using already-linked \`episode_articles\`.

**Fix**: New \`_get_linked_articles_for_episode()\` method that queries linked articles.

### Bug 2: Tavily Research Not Used (CRITICAL)
Topic scripts were not using Tavily research despite the integration existing.

**Root cause**: \`TopicResearchService\` was never called during script generation.

**Fix**: Added Tavily calls to \`_build_topic_prompt()\`.

## New Features
- Article summarization service with podcast-tailored summaries
- Enhanced prompt templates with podcast context
- Source attribution for all content

## Test Plan
- [ ] Unit tests pass (regression tests for both bugs)
- [ ] Integration tests pass
- [ ] Coverage >= 85%
- [ ] Manual verification: Create episode and verify script discusses linked articles
- [ ] Manual verification: Topic script includes Tavily research

## Database Changes
- New \`article_summary\` column in \`rss_article_classifications\`
- New partial index for efficient summary lookups

See: docs/design/DD-F103-LLM-Interaction-Enhancement.md"
```

---

## Regression Test Verification

After implementation, verify these regression tests exist and pass:

### Article Selection Regression
```python
# test_article_script_linkage.py

async def test_episode_articles_match_script_content():
    """REGRESSION: Linked articles must match what's discussed in script"""
    # This test MUST pass after F103

async def test_no_orphaned_articles_in_script():
    """REGRESSION: Script cannot discuss articles not linked to episode"""
    # This test MUST pass after F103

async def test_article_selection_timing():
    """REGRESSION: Articles selected ONCE at episode_generation, not at script_generation"""
    # This test MUST pass after F103
```

### Tavily Integration Regression
```python
# test_topic_script_generation.py

async def test_topic_script_calls_tavily_research():
    """REGRESSION: Topic script generation must call Tavily"""
    # This test MUST pass after F103

async def test_topic_script_uses_tavily_results():
    """REGRESSION: Tavily results must be included in topic prompt"""
    # This test MUST pass after F103
```

---

**Document End**
