# Agent Launch Prompts: F086 - Tavily Web Search Integration

**Feature ID**: F086
**Design Document**: `docs/design/DD-F086-Tavily-Integration.md`
**Created**: 2025-12-09
**Workflow**: Workflow A - Full Pipeline (9 phases)

---

## Overview

This document contains the launch prompts for implementing F086: Tavily Web Search Integration.

**Feature Summary**: Integrate Tavily web search API into PodForger's topic research pipeline to enhance episode content with relevant web research.

**Scope**:
- Database migration (add 3 columns to `topic_search_results`)
- TavilyClient service for API communication
- TopicResearchService for orchestrating research pipeline
- Integration with TopicDiscoveryService
- Configuration via `podforger_config` table
- No new API endpoints
- No frontend changes (this feature)

---

## Agent Workflow

```

 1. Developer Agent
    (Backend)

          |
          v

 Code Implemented
 Report Generated

          |
          v

 2. Code Reviewer Agent

          |
          v

 Review Report Generated
 Decision: PASS or FAIL?

          |
    +-----+-----+
    |           |
    v           v
  PASS        FAIL
    |           |
    |           v
    |
    |      3. Fixer Agent
    |
    |               |
    |               +---------+
    |                         |
    v                         v
  MERGE              Return to Step 2
```

---

## Agent 1: Developer Agent

### Purpose

Implement F086 following TDD (Test-Driven Development) and PodForger coding guidelines.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F086: Tavily Web Search Integration.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F086-Tavily-Integration.md
2. Implementation Prompt: docs/prompts/F086-backend-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

FEATURE SUMMARY:
Integrate Tavily web search API to enhance topic research. When topics are discovered, search Tavily for relevant web content, extract full page content, generate LLM summaries, and store results for script generation and user display.

IMPLEMENTATION SCOPE:

1. Database Migration:
   - Add result_summary column to topic_search_results (TEXT, nullable)
   - Add search_provider column (VARCHAR(50), NOT NULL, DEFAULT 'tavily')
   - Add position column (INTEGER, nullable)
   - Add index idx_topic_search_results_topic_id

2. Configuration:
   - Add TAVILY_API_KEY to backend/app/core/config.py

3. TavilyClient Service (NEW):
   - Create backend/app/services/tavily_client.py
   - TavilySearchResult dataclass
   - TavilyAPIError and TavilyRateLimitError exceptions
   - TavilyClient class with async search() method
   - Proper error handling for timeouts, rate limits, API errors
   - Langfuse logging integration

4. TopicResearchService (NEW):
   - Create backend/app/services/topic_research_service.py
   - Status constants: PENDING, SEARCHING, EXTRACTING, SUMMARIZING, COMPLETED, FAILED
   - research_topic() - Main orchestration
   - _process_search_result() - Process single result
   - _build_search_query() - Build query from topic
   - _generate_summary() - LLM summarization (MUST USE PromptTemplateService)
   - get_research_for_script() - Get results for script generation
   - Config service integration for tavily_results_count, research_enabled

5. Model Updates:
   - Update TopicSearchResult in backend/app/models/llm_extended.py
   - Add result_summary, search_provider, position columns

6. Integration:
   - Update backend/app/services/topic_discovery_service.py
   - Call research_topic() after topic creation
   - Graceful error handling (don't block episode generation)

7. Seed Data (CRITICAL - DD-18):
   - Create database/seed/017_tavily_config.sql
   - Config: research_enabled, tavily_results_count, tavily_search_depth
   - PROMPT TEMPLATE: topic_research_summary (REQUIRED for DD-18 compliance)
   - All LLM prompts MUST be in prompt_templates table, NOT hardcoded

8. Documentation:
   - Update docs/db_datamodel.md with new columns

TDD WORKFLOW (MANDATORY):
1. RED: Write failing tests first
2. GREEN: Write minimal code to pass
3. REFACTOR: Improve code quality

CRITICAL REQUIREMENTS (auto-fail if missing):
- Create Alembic migration with upgrade AND downgrade functions
- Update docs/db_datamodel.md with new columns in SAME commit as migration
- Create idempotent seed file with BOTH config AND prompt template
- Prompt template 'topic_research_summary' in seed file (DD-18)
- _generate_summary() MUST use PromptTemplateService.get_prompt() - NO hardcoded prompts
- Achieve 85%+ test coverage
- All tests must pass
- No linting errors (ruff, mypy)
- Graceful degradation (research failure doesn't block episode)

DELIVERABLES:
- Migration: backend/alembic/versions/2025_12_09_1000_f086_tavily_integration.py
- Services: tavily_client.py, topic_research_service.py (NEW)
- Model: llm_extended.py (updated)
- Config: config.py (updated)
- Integration: topic_discovery_service.py (updated)
- Tests: test_tavily_client.py, test_topic_research_service.py, test_topic_research_integration.py
- Seed: database/seed/017_tavily_config.sql
- Docs: docs/db_datamodel.md (updated)
- Report: docs/reports/F086-backend-implementation-report.md

DO NOT:
- Skip tests
- Write implementation before tests
- Leave TODO comments
- Create new API endpoints (not in scope)
- Skip migration downgrade function
- Forget to update docs/db_datamodel.md
- Block episode generation on research failure
- Hardcode API key
- HARDCODE LLM PROMPTS (DD-18 violation - use PromptTemplateService)

Start by reading the design document completely, then begin TDD implementation.
```

### Expected Output

- [ ] Working code with 85%+ test coverage
- [ ] All tests passing
- [ ] Database migration (upgrade + downgrade)
- [ ] Seed data file
- [ ] Updated documentation
- [ ] Implementation report: `docs/reports/F086-backend-implementation-report.md`

---

## Agent 2: Code Reviewer Agent

### Purpose

Review the implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F086: Tavily Web Search Integration.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F086-Tavily-Integration.md
2. Implementation Report: docs/reports/F086-backend-implementation-report.md
3. Review Prompt: docs/prompts/F086-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

FEATURE SUMMARY:
F086 integrates Tavily web search API to enhance topic research. It adds 3 columns to topic_search_results, creates TavilyClient and TopicResearchService, and integrates with TopicDiscoveryService.

REVIEW STAGES (follow in order):

1. Database Changes Verification (CRITICAL)
   - Migration file exists with upgrade AND downgrade
   - result_summary, search_provider, position columns added to topic_search_results
   - Index idx_topic_search_results_topic_id exists
   - docs/db_datamodel.md updated with F086 changes
   - Seed file 017_tavily_config.sql is idempotent
   - Seed file contains BOTH config AND prompt template

2. Service Implementation Review (CRITICAL)
   - TavilyClient exists with proper error handling
   - TopicResearchService exists with all status constants
   - TopicSearchResult model updated with new columns
   - TAVILY_API_KEY in config.py

3. DD-18 Compliance: Prompt Templates (CRITICAL)
   - Prompt template 'topic_research_summary' exists in seed file
   - TopicResearchService imports and uses PromptTemplateService
   - _generate_summary() calls self.prompt_service.get_prompt()
   - NO hardcoded prompt strings in code (grep check)
   - Template has all required variables: topic_title, topic_description, page_title, page_url, page_content

4. TDD Compliance (CRITICAL)
   - All 3 test files exist
   - All tests pass (100% pass rate)
   - Coverage >= 85%

5. Security Review (HIGH)
   - API key not hardcoded
   - Input validation present
   - No SQL injection
   - Error messages don't expose secrets

6. Code Quality Review (MEDIUM)
   - Linting passes (ruff, mypy)
   - Type hints on all functions
   - Docstrings present

7. Integration & Performance Review (MEDIUM)
   - TopicDiscoveryService integration works
   - Research failure doesn't block episode
   - Index used by queries

VERIFICATION COMMANDS:
```bash
# Migration
alembic upgrade head
alembic downgrade -1

# Tests
pytest -k "tavily or topic_research" -v
pytest --cov=backend/app/services/tavily_client --cov=backend/app/services/topic_research_service --cov-report=term-missing

# Linting
ruff check backend/app/services/tavily_client.py backend/app/services/topic_research_service.py
mypy backend/app/services/

# Index
psql -c "EXPLAIN ANALYZE SELECT * FROM topic_search_results WHERE topic_id=1 ORDER BY position;"

# DD-18 Compliance: Check for PromptTemplateService usage
grep -n "PromptTemplateService\|prompt_service\|get_prompt" backend/app/services/topic_research_service.py

# DD-18 Compliance: Check for hardcoded prompts (should return 0)
grep -c "Summarize the following" backend/app/services/topic_research_service.py

# Verify prompt template in seed
grep -A 30 "topic_research_summary" database/seed/017_tavily_config.sql
```

SEVERITY LEVELS:
CRITICAL: Must fix before merge
HIGH: Should fix before merge
MEDIUM: Can defer
LOW: Nice to have

PASS/FAIL CRITERIA:
PASS: Zero CRITICAL + Zero HIGH issues
FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLE:
Generate code review report at: docs/reports/F086-code-review-report.md

Start by reading the design document and implementation report, then proceed with systematic review.
```

### Expected Output

- [ ] Code review report: `docs/reports/F086-code-review-report.md`
- [ ] Decision: PASS or FAIL
- [ ] If PASS: Code ready for merge
- [ ] If FAIL: Launch Fixer Agent

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose

Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch

**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F086: Tavily Web Search Integration.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F086-Tavily-Integration.md
2. Implementation Report: docs/reports/F086-backend-implementation-report.md
3. Code Review Report: docs/reports/F086-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for F086 has FAILED. The code review report contains CRITICAL and/or HIGH severity issues that must be fixed before merge.

YOUR MISSION:
Fix all CRITICAL and HIGH issues while maintaining test coverage and code quality.

WORKFLOW:
1. Read the code review report completely
2. Identify all CRITICAL issues
3. Identify all HIGH issues
4. For each issue:
   a. Understand what's wrong
   b. Fix the issue following TDD
   c. Verify the fix works
   d. Document what you changed

5. After all fixes:
   - Run all tests: pytest -k "tavily or topic_research" -v
   - Check coverage: pytest --cov=backend/app/services/tavily_client --cov=backend/app/services/topic_research_service --cov-report=term-missing
   - Run linting: ruff check backend/app/services/ && mypy backend/app/services/
   - Verify migration works: alembic upgrade head && alembic downgrade -1

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

COMMON F086 ISSUES TO CHECK:
- Migration downgrade() function incomplete
- docs/db_datamodel.md not updated
- Seed file not idempotent
- Seed file missing prompt template (DD-18 violation)
- _generate_summary() has hardcoded prompt instead of PromptTemplateService (DD-18 violation)
- Test coverage below 85%
- Missing type hints
- API key hardcoded or exposed
- Graceful degradation not implemented
- TopicDiscoveryService integration missing

DD-18 FIX CHECKLIST (if prompt template issue):
1. Add 'topic_research_summary' to database/seed/017_tavily_config.sql
2. Import PromptTemplateService in topic_research_service.py
3. Initialize self.prompt_service = PromptTemplateService(db) in __init__
4. Replace hardcoded prompt with: await self.prompt_service.get_prompt("topic_research_summary", {...})
5. Remove any f-string or string prompt definitions

DO NOT:
- Skip any CRITICAL or HIGH issues
- Break existing tests
- Reduce test coverage
- Introduce new issues
- Leave TODO comments

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again.

Start by reading the code review report, identify all issues, then fix them systematically.
```

### Expected Output

- [ ] All CRITICAL issues fixed
- [ ] All HIGH issues fixed
- [ ] Tests still passing (100%)
- [ ] Coverage still >= 85%
- [ ] Ready for re-review

### Next Step After Fixing

**Return to Agent 2** (Code Reviewer) to re-review with fixes applied.

---

## Implementation Checklist

Track progress with this checklist:

### Pre-Implementation
- [ ] Design document reviewed: `docs/design/DD-F086-Tavily-Integration.md`
- [ ] Implementation prompt reviewed: `docs/prompts/F086-backend-implementation-prompt.md`
- [ ] Review prompt created: `docs/prompts/F086-review-prompt.md`
- [ ] Agent launch prompts created: `docs/prompts/F086-agent-launch.md` (this file)

### Implementation Phase
- [ ] Launched Developer Agent
- [ ] Migration created and tested
- [ ] TavilyClient service created
- [ ] TopicResearchService created
- [ ] Model updated with new columns
- [ ] Configuration updated
- [ ] TopicDiscoveryService integration added
- [ ] Tests written and passing
- [ ] Seed data created
- [ ] docs/db_datamodel.md updated
- [ ] Implementation report generated

### Review Phase
- [ ] Launched Code Reviewer Agent
- [ ] Code review report generated
- [ ] If FAILED: Launched Fixer Agent
- [ ] If FAILED: Issues fixed and re-reviewed
- [ ] Final PASS received

### Merge Phase
- [ ] PR created with F086 summary
- [ ] Human approval received
- [ ] Merged to main

---

## Files Created/Modified Summary

### New Files
| File | Purpose |
|------|---------|
| `backend/alembic/versions/2025_12_09_1000_f086_*.py` | Database migration |
| `backend/app/services/tavily_client.py` | Tavily API client |
| `backend/app/services/topic_research_service.py` | Research orchestration |
| `database/seed/017_tavily_config.sql` | Configuration seed data |
| `backend/tests/unit/services/test_tavily_client.py` | TavilyClient tests |
| `backend/tests/unit/services/test_topic_research_service.py` | TopicResearchService tests |
| `backend/tests/integration/services/test_topic_research_integration.py` | Integration tests |
| `docs/reports/F086-backend-implementation-report.md` | Implementation report |
| `docs/reports/F086-code-review-report.md` | Review report |

### Modified Files
| File | Changes |
|------|---------|
| `backend/app/core/config.py` | Add TAVILY_API_KEY setting |
| `backend/app/models/llm_extended.py` | Add 3 columns to TopicSearchResult |
| `backend/app/services/topic_discovery_service.py` | Integration with TopicResearchService |
| `docs/db_datamodel.md` | Document new columns/index |

---

## Success Criteria

**Feature is complete when**:

- [ ] All tests pass (100% pass rate)
- [ ] Test coverage >= 85%
- [ ] Migration works (upgrade + downgrade)
- [ ] Seed data is idempotent
- [ ] Documentation updated
- [ ] Research doesn't block episode generation
- [ ] Code review PASSED
- [ ] PR approved and merged

---

## Environment Requirements

Before running the developer agent, ensure:

1. **Tavily API Key**: Available at `TAVILY_API_KEY` environment variable
2. **Database**: PostgreSQL running with `topic_search_results` and `topic_research_jobs` tables
3. **Backend**: Python 3.11+ with dependencies installed
4. **Tests**: pytest, pytest-asyncio, pytest-cov installed

---

## Quick Test Commands

```bash
# Run all F086 tests
cd backend
pytest -k "tavily or topic_research" -v --cov

# Test migration
alembic upgrade head
alembic downgrade -1
alembic upgrade head

# Verify seed
psql -U podforger -c "SELECT * FROM podforger_config WHERE module='research';"

# Lint check
ruff check app/services/tavily_client.py app/services/topic_research_service.py
mypy app/services/tavily_client.py app/services/topic_research_service.py
```

---

**Document End**
