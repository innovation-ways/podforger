# Agent Launch Prompts: F088 - Integrated Article Classification

**Feature ID**: F088
**Design Document**: `docs/design/DD-F088-Integrated-Classification.md`
**Created**: 2025-12-11
**Workflow**: Workflow B - Fast Track

---

## Overview

This document contains the prompts to launch AI agents for implementing F088 - Integrated Article Classification in Episode Generation.

**Agent Sequence:**
1. **Developer Agent** - Implement the feature following TDD
2. **Code Reviewer Agent** - Review implementation against design
3. **Fixer Agent** - Fix any issues from code review (if needed)

---

## Agent 1: Developer Agent

### Pre-requisites

Before launching, ensure:
- [ ] Design document reviewed and approved: `docs/design/DD-F088-Integrated-Classification.md`
- [ ] Git branch created: `git checkout -b feature/F088-integrated-classification`
- [ ] Development environment running: `docker compose up -d`

### Launch Prompt

```
You are an AI Developer Agent implementing feature F088 - Integrated Article Classification for PodForger.

## Your Task

Integrate the article classification process into the episode generation workflow so users can generate episodes immediately after creating a podcast.

## Required Reading (Read Completely Before Starting)

1. **Design Document**: docs/design/DD-F088-Integrated-Classification.md
2. **Implementation Prompt**: docs/prompts/F088-backend-implementation-prompt.md
3. **CLAUDE.md**: PodForger coding guidelines
4. **docs/AI_DEVELOPMENT_GUIDELINE.md**: Quality standards and TDD requirements

## Key Requirements

1. **Workflow B - Fast Track**: This is a backend-only enhancement with no API or schema changes
2. **TDD Mandatory**: Write tests FIRST (RED), then implementation (GREEN), then refactor
3. **Test Coverage**: Minimum 85% coverage on new code
4. **No Partial Implementations**: Complete the feature fully or document blockers

## Implementation Scope

### Files to Create:
- database/seed/018_classification_config.sql
- backend/tests/unit/services/test_classification_job_service_f088.py
- backend/tests/unit/services/test_episode_service_f088.py
- backend/tests/unit/tasks/test_episode_tasks_f088.py
- backend/tests/integration/services/test_integrated_classification.py

### Files to Modify:
- backend/app/services/classification_job_service.py
- backend/app/services/episode_service.py
- backend/app/tasks/episode_tasks.py
- backend/app/core/exceptions.py

## Key Technical Details

1. **Content Area Filtering**: New method `get_unclassified_articles_for_podcast()` must filter articles by:
   - Podcast → podcast_content_areas → ContentArea → content_area_rss_sources → RSSSource → RSSArticle

2. **Configuration Values** (from podforger_config):
   - `classification.default_classification_limit` = 50
   - `classification.min_relevant_articles_for_news` = 3
   - `classification.classification_timeout_seconds` = 120

3. **Episode Task Integration**:
   - Check `podcast.segment_mix.include_news` (default True)
   - If True, call `ensure_classified_articles()` before article selection
   - Handle `InsufficientArticlesError` gracefully

## Deliverables

1. Working code with all tests passing
2. Test coverage report (≥85%)
3. Implementation report at: docs/reports/F088-implementation-report.md

## Verification Commands

Run these before completing:

```bash
# Tests
pytest backend/tests/unit/services/test_classification_job_service_f088.py -v
pytest backend/tests/unit/services/test_episode_service_f088.py -v
pytest backend/tests/unit/tasks/test_episode_tasks_f088.py -v

# Coverage
pytest --cov=backend/app/services/classification_job_service \
       --cov=backend/app/services/episode_service \
       --cov=backend/app/tasks/episode_tasks \
       --cov-report=term-missing

# Linting & Type Checking
ruff check backend/app/services/ backend/app/tasks/
mypy backend/app/services/ backend/app/tasks/

# Security
bandit -r backend/app/services/ backend/app/tasks/

# Apply seed data
psql -d podforger < database/seed/018_classification_config.sql
```

Begin by reading the design document and implementation prompt completely, then start with the RED phase (write failing tests).
```

---

## Agent 2: Code Reviewer Agent

### Pre-requisites

Before launching, ensure:
- [ ] Developer Agent completed implementation
- [ ] Implementation report exists: `docs/reports/F088-implementation-report.md`
- [ ] All tests passing

### Launch Prompt

```
You are an AI Code Reviewer Agent reviewing feature F088 - Integrated Article Classification for PodForger.

## Your Task

Review the implementation of F088 against the design document and PodForger quality standards.

## Required Reading

1. **Design Document**: docs/design/DD-F088-Integrated-Classification.md
2. **Review Prompt**: docs/prompts/F088-review-prompt.md
3. **Implementation Report**: docs/reports/F088-implementation-report.md
4. **CLAUDE.md**: PodForger coding guidelines
5. **docs/AI_DEVELOPMENT_GUIDELINE.md**: Quality standards

## Files to Review

### Modified Files:
- backend/app/services/classification_job_service.py
- backend/app/services/episode_service.py
- backend/app/tasks/episode_tasks.py
- backend/app/core/exceptions.py

### New Files:
- database/seed/018_classification_config.sql
- backend/tests/unit/services/test_classification_job_service_f088.py
- backend/tests/unit/services/test_episode_service_f088.py
- backend/tests/unit/tasks/test_episode_tasks_f088.py
- backend/tests/integration/services/test_integrated_classification.py

## Review Focus Areas

1. **Design Compliance**: Does implementation match the design document?
2. **TDD Compliance**: Were tests written before implementation?
3. **Code Quality**: Type hints, docstrings, async/await usage
4. **Database Queries**: Efficient joins, proper indexes used
5. **Security**: No SQL injection, proper error handling
6. **Error Handling**: InsufficientArticlesError, timeout handling
7. **Seed Data**: Idempotent, correct values
8. **Logging**: Proper structlog usage
9. **Performance**: No N+1 queries, bounded results
10. **Integration**: Correct placement in episode task

## Severity Levels

- **CRITICAL**: Must fix before merge (security, data loss, breaking changes)
- **HIGH**: Should fix before merge (missing docs, performance issues)
- **MEDIUM**: Can defer (style issues, minor refactoring)
- **LOW**: Nice to have (suggestions)

## Pass/Fail Criteria

**PASS**: Zero CRITICAL + Zero HIGH issues + Coverage ≥85%
**FAIL**: Any CRITICAL or unresolved HIGH issues

## Deliverable

Generate a code review report at: docs/reports/F088-code-review-report.md

Include:
- Overall PASS/FAIL decision
- Test coverage percentage
- Issue counts by severity
- Detailed findings with file and line references
- Verification command outputs
- Required actions (if FAIL)
- Suggested improvements (if PASS)

## Verification Commands

Run these during review:

```bash
# All tests pass
pytest backend/tests/ -v --tb=short

# Coverage check
pytest --cov=backend/app/services/classification_job_service \
       --cov=backend/app/services/episode_service \
       --cov=backend/app/tasks/episode_tasks \
       --cov-report=term-missing

# Linting
ruff check backend/app/services/ backend/app/tasks/

# Type checking
mypy backend/app/services/ backend/app/tasks/

# Security scan
bandit -r backend/app/services/ backend/app/tasks/
```

Begin by reading the design document and review prompt, then systematically review each file.
```

---

## Agent 3: Fixer Agent (If Code Review Fails)

### Pre-requisites

Before launching, ensure:
- [ ] Code review report exists with FAIL status: `docs/reports/F088-code-review-report.md`
- [ ] Issues clearly documented in review report

### Launch Prompt

```
You are an AI Fixer Agent resolving code review issues for feature F088 - Integrated Article Classification.

## Your Task

Fix all CRITICAL and HIGH issues identified in the code review report.

## Required Reading

1. **Design Document**: docs/design/DD-F088-Integrated-Classification.md
2. **Code Review Report**: docs/reports/F088-code-review-report.md (FAILED)
3. **CLAUDE.md**: PodForger coding guidelines

## Issues to Fix

[The code review report contains specific issues with file paths and line numbers]

## Fix Process

For each CRITICAL and HIGH issue:

1. **Read** the issue description carefully
2. **Understand** why it's a problem
3. **Fix** the issue while maintaining test coverage
4. **Verify** the fix doesn't break existing tests
5. **Document** what you changed

## Requirements

- All existing tests must still pass after fixes
- Test coverage must remain ≥85%
- No new CRITICAL or HIGH issues introduced
- All fixes must align with design document

## Verification After Fixes

```bash
# Verify all tests pass
pytest backend/tests/ -v

# Verify coverage maintained
pytest --cov=backend/app/services/classification_job_service \
       --cov=backend/app/services/episode_service \
       --cov=backend/app/tasks/episode_tasks \
       --cov-report=term-missing

# Verify linting passes
ruff check backend/app/services/ backend/app/tasks/

# Verify type checking passes
mypy backend/app/services/ backend/app/tasks/

# Verify security scan passes
bandit -r backend/app/services/ backend/app/tasks/
```

## Deliverable

After fixing all issues, request a NEW code review by notifying:
"Fixes complete. Please re-run Code Reviewer Agent."

Do NOT modify the code review report - a new review will generate an updated report.
```

---

## Workflow Summary

```
┌─────────────────────────────────────────────────────────────────┐
│                    F088 AGENT WORKFLOW                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  1. Developer Agent                                             │
│     ├── Read design document                                    │
│     ├── Write tests (RED)                                       │
│     ├── Implement code (GREEN)                                  │
│     ├── Refactor                                                │
│     ├── Run verification commands                               │
│     └── Generate implementation report                          │
│                                                                 │
│  2. Code Reviewer Agent                                         │
│     ├── Read design + implementation report                     │
│     ├── Review all files against checklist                      │
│     ├── Run verification commands                               │
│     ├── Document all issues by severity                         │
│     └── Generate review report (PASS/FAIL)                      │
│                                                                 │
│  3. Fixer Agent (if FAIL)                                       │
│     ├── Read review report                                      │
│     ├── Fix CRITICAL and HIGH issues                            │
│     ├── Verify tests still pass                                 │
│     └── Request new review                                      │
│                                                                 │
│  Loop until: Code Review PASSES                                 │
│                                                                 │
│  4. Human Approval                                              │
│     ├── Review final code                                       │
│     ├── Create PR                                               │
│     └── Merge to main                                           │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Git Commands

### Start Feature
```bash
git checkout main
git pull origin main
git checkout -b feature/F088-integrated-classification
```

### After Implementation
```bash
git add .
git commit -m "F088: Integrate article classification into episode generation

- Add get_unclassified_articles_for_podcast() with content area filtering
- Add ensure_classified_articles() for episode generation
- Modify generate_episode_content_task to trigger classification
- Add InsufficientArticlesError exception
- Add configuration values to podforger_config
- Add comprehensive unit and integration tests

Test coverage: XX%"
```

### After Code Review Pass
```bash
git push -u origin feature/F088-integrated-classification
gh pr create --title "F088: Integrated Article Classification" --body "..."
```

---

**Document End**
