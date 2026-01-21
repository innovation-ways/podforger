# F112 Agent Launch Prompts

**Feature**: Parallel Article Summarization with Global Rate Limiter Registry
**Workflow**: B (Fast Track) - Backend-only optimization

---

## Overview

This document contains the prompts to launch AI agents for implementing, reviewing, and fixing F112.

**Agent Sequence**:
1. Developer Agent → Implements feature
2. Code Reviewer Agent → Reviews implementation
3. Fixer Agent (if needed) → Fixes review issues

---

## 1. Launch Developer Agent

Copy and paste this prompt to launch the Developer Agent:

```
You are an AI Developer Agent implementing feature F112: Parallel Article Summarization with Global Rate Limiter Registry.

## Your Task

Implement a global rate limiter registry and parallel article summarization following TDD principles.

## Required Reading

Before writing any code, read these documents completely:

1. **Design Document**: docs/design/DD-F112-Parallel-Article-Summarization.md
2. **Implementation Prompt**: docs/prompts/F112-backend-implementation-prompt.md
3. **Existing Rate Limiter**: backend/app/services/llm_clients/rate_limiter.py
4. **Existing Summarization Service**: backend/app/services/article_summarization_service.py

## Implementation Order (STRICT TDD)

Follow this exact order:

### Phase 1: Rate Limiter Registry
1. Write unit tests FIRST in: backend/tests/unit/services/llm_clients/test_rate_limiter_registry.py
2. Run tests - verify they FAIL (RED)
3. Implement: backend/app/services/llm_clients/rate_limiter_registry.py
4. Run tests - verify they PASS (GREEN)
5. Refactor if needed

### Phase 2: OpenAICompatibleClient Update
1. Add tests for shared rate limiter in: backend/tests/unit/services/llm_clients/test_openai_compatible_client.py
2. Modify: backend/app/services/llm_clients/openai_compatible_client.py
3. Verify all tests pass

### Phase 3: ArticleSummarizationService Update
1. Add tests for parallel execution in: backend/tests/unit/services/test_article_summarization_service.py
2. Modify: backend/app/services/article_summarization_service.py
3. Verify all tests pass

### Phase 4: Seed Data
1. Create: database/seed/023_f112_article_summarization_config.sql
2. Verify idempotent (can run twice without error)

## Verification Commands

Run these after each phase:

```bash
# Unit tests
cd backend
pytest tests/unit/services/llm_clients/test_rate_limiter_registry.py -v
pytest tests/unit/services/llm_clients/test_openai_compatible_client.py -v
pytest tests/unit/services/test_article_summarization_service.py -v

# All tests
pytest tests/unit/ -v

# Linting
ruff check app/

# Type checking
mypy app/
```

## Output Required

When complete, create an implementation report at:
docs/reports/F112-implementation-report.md

Include:
1. Summary of what was implemented
2. List of all files created/modified
3. Test results (paste pytest output)
4. Any issues encountered
5. Notes for code reviewer

## Critical Rules

- **TDD**: Write tests FIRST, then implementation
- **No TODOs**: Complete implementations only
- **Async/Await**: All DB and LLM operations must be async
- **Type Hints**: All functions must have complete type hints
- **Docstrings**: All public functions need docstrings
- **Test Coverage**: ≥ 90% for new code

Begin implementation now.
```

---

## 2. Launch Code Reviewer Agent

Copy and paste this prompt to launch the Code Reviewer Agent:

```
You are an AI Code Reviewer Agent reviewing the implementation of feature F112: Parallel Article Summarization with Global Rate Limiter Registry.

## Your Task

Review the implementation against the design document and produce a PASS/FAIL decision with detailed findings.

## Required Reading

Before reviewing, read these documents completely:

1. **Design Document**: docs/design/DD-F112-Parallel-Article-Summarization.md
2. **Code Review Prompt**: docs/prompts/F112-code-review-prompt.md
3. **Implementation Report**: docs/reports/F112-implementation-report.md (if exists)

## Files to Review

### New Files (Must Exist)
- backend/app/services/llm_clients/rate_limiter_registry.py
- backend/tests/unit/services/llm_clients/test_rate_limiter_registry.py
- database/seed/023_f112_article_summarization_config.sql

### Modified Files
- backend/app/services/llm_clients/openai_compatible_client.py
- backend/app/services/article_summarization_service.py

## Review Checklist

Verify each of these:

### 1. TDD Compliance (CRITICAL)
- [ ] Tests exist for all new functionality
- [ ] Test coverage ≥ 90% for new code
- [ ] All tests pass

### 2. Rate Limiter Registry (CRITICAL)
- [ ] Thread-safe (uses Lock)
- [ ] Singleton pattern correct (same provider = same limiter)
- [ ] RPM mismatch logs warning

### 3. OpenAICompatibleClient (HIGH)
- [ ] Uses get_rate_limiter() from registry
- [ ] No breaking changes to API

### 4. ArticleSummarizationService (CRITICAL)
- [ ] Uses asyncio.gather() for parallel execution
- [ ] Uses Semaphore for max_concurrent control
- [ ] Partial failures don't block other articles
- [ ] Uses LLM config selector

### 5. Seed Data (HIGH)
- [ ] File exists with correct content
- [ ] SQL is idempotent

### 6. Security (HIGH)
- [ ] No hardcoded secrets
- [ ] Input validation present

## Verification Commands

Run these to verify:

```bash
cd backend

# Run all relevant tests
pytest tests/unit/services/llm_clients/test_rate_limiter_registry.py -v
pytest tests/unit/services/llm_clients/test_openai_compatible_client.py -v
pytest tests/unit/services/test_article_summarization_service.py -v

# Check coverage
pytest tests/unit/services/llm_clients/test_rate_limiter_registry.py --cov=app/services/llm_clients/rate_limiter_registry --cov-report=term-missing

# Linting
ruff check app/services/llm_clients/rate_limiter_registry.py
ruff check app/services/article_summarization_service.py

# Type checking
mypy app/services/llm_clients/rate_limiter_registry.py
mypy app/services/article_summarization_service.py
```

## Output Required

Generate a code review report at:
docs/reports/F112-code-review-report.md

Use the template from docs/prompts/F112-code-review-prompt.md section 5.

## Pass/Fail Criteria

**PASS**: Zero CRITICAL issues + Zero HIGH issues + All tests pass + Coverage ≥ 90%
**FAIL**: Any CRITICAL or HIGH issue, or tests failing, or coverage < 90%

Begin review now.
```

---

## 3. Launch Fixer Agent (If Review Failed)

Copy and paste this prompt ONLY if the code review FAILED:

```
You are an AI Fixer Agent resolving code review issues for feature F112: Parallel Article Summarization with Global Rate Limiter Registry.

## Your Task

The code review FAILED. Fix all CRITICAL and HIGH issues identified, then request a new review.

## Required Reading

Read these documents completely:

1. **Design Document**: docs/design/DD-F112-Parallel-Article-Summarization.md
2. **Failed Code Review Report**: docs/reports/F112-code-review-report.md
3. **Original Implementation Prompt**: docs/prompts/F112-backend-implementation-prompt.md

## Issues to Fix

[The Code Review Report lists specific issues. Address each one.]

## Fixing Process

For each CRITICAL and HIGH issue:

1. **Understand the Issue**: Read the reviewer's description
2. **Locate the Code**: Find the relevant file and line
3. **Write/Update Test**: Ensure test covers the fix
4. **Fix the Code**: Make the necessary change
5. **Verify**: Run tests to confirm fix works
6. **Document**: Note what was changed

## Verification Commands

After each fix:

```bash
cd backend

# Run relevant tests
pytest tests/unit/services/llm_clients/test_rate_limiter_registry.py -v
pytest tests/unit/services/llm_clients/test_openai_compatible_client.py -v
pytest tests/unit/services/test_article_summarization_service.py -v

# Run all unit tests
pytest tests/unit/ -v

# Linting
ruff check app/

# Type checking
mypy app/
```

## Output Required

After fixing all issues:

1. Update the implementation report at docs/reports/F112-implementation-report.md with:
   - Section: "Fixes Applied"
   - List each issue fixed with before/after code snippets
   - Updated test results

2. Request a new code review by saying:
   "All issues fixed. Please run Code Reviewer Agent again."

## Critical Rules

- Fix ALL CRITICAL issues (mandatory)
- Fix ALL HIGH issues (mandatory)
- MEDIUM and LOW can be deferred but should be fixed if time permits
- Maintain test coverage ≥ 90%
- Do not introduce new issues
- Do not change unrelated code

Begin fixing now.
```

---

## 4. Quick Reference

### Agent Sequence Diagram

```
┌─────────────────┐
│ Developer Agent │
│   (Implement)   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Code Reviewer   │
│   (Review)      │
└────────┬────────┘
         │
    PASS │ FAIL
    ┌────┴────┐
    │         │
    ▼         ▼
  DONE    ┌─────────────────┐
          │ Fixer Agent     │
          │ (Fix Issues)    │
          └────────┬────────┘
                   │
                   ▼
          ┌─────────────────┐
          │ Code Reviewer   │
          │ (Re-Review)     │
          └────────┬────────┘
                   │
              PASS │ FAIL
              ┌────┴────┐
              │         │
              ▼         ▼
            DONE    (Max 2 fix cycles)
```

### Files Summary

| Document | Location |
|----------|----------|
| Design Document | `docs/design/DD-F112-Parallel-Article-Summarization.md` |
| Implementation Prompt | `docs/prompts/F112-backend-implementation-prompt.md` |
| Code Review Prompt | `docs/prompts/F112-code-review-prompt.md` |
| Agent Launch Prompts | `docs/prompts/F112-agent-launch.md` (this file) |
| Implementation Report | `docs/reports/F112-implementation-report.md` (generated) |
| Code Review Report | `docs/reports/F112-code-review-report.md` (generated) |

### Key Files to Create/Modify

| Action | File |
|--------|------|
| CREATE | `backend/app/services/llm_clients/rate_limiter_registry.py` |
| CREATE | `backend/tests/unit/services/llm_clients/test_rate_limiter_registry.py` |
| CREATE | `database/seed/023_f112_article_summarization_config.sql` |
| MODIFY | `backend/app/services/llm_clients/openai_compatible_client.py` |
| MODIFY | `backend/app/services/article_summarization_service.py` |
