# F112 Code Review Prompt

**Feature**: Parallel Article Summarization with Global Rate Limiter Registry
**Design Document**: `docs/design/DD-F112-Parallel-Article-Summarization.md`
**Implementation Prompt**: `docs/prompts/F112-backend-implementation-prompt.md`

---

## Instructions for AI Code Reviewer Agent

You are reviewing the implementation of F112: Parallel Article Summarization with Global Rate Limiter Registry. This feature optimizes article summarization by running LLM calls in parallel while ensuring rate limits are respected across concurrent episode generations.

**Your task**: Review the implementation against the design document and PodForger standards, then produce a PASS/FAIL decision with detailed findings.

---

## 1. Files to Review

### 1.1 New Files (Must Exist)

| File | Purpose |
|------|---------|
| `backend/app/services/llm_clients/rate_limiter_registry.py` | Global rate limiter registry |
| `backend/tests/unit/services/llm_clients/test_rate_limiter_registry.py` | Unit tests for registry |
| `database/seed/023_f112_article_summarization_config.sql` | LLM config seed data |

### 1.2 Modified Files

| File | Expected Changes |
|------|------------------|
| `backend/app/services/llm_clients/openai_compatible_client.py` | Use shared rate limiter from registry |
| `backend/app/services/article_summarization_service.py` | Parallel execution + LLM config selector |
| `backend/app/services/llm_clients/__init__.py` | Export registry functions (optional) |

---

## 2. Review Checklists

### 2.1 TDD Compliance ⚠️ CRITICAL

```markdown
[ ] 1. Tests Written Before Implementation
    - Check git commit order or comprehensive test coverage
    - Tests should cover happy path, edge cases, error handling

[ ] 2. Test Coverage
    - Run: pytest --cov=app/services/llm_clients --cov=app/services/article_summarization_service --cov-report=term-missing
    - New code coverage ≥ 90%
    - All public functions tested

[ ] 3. Test Quality
    - Tests use AAA pattern (Arrange, Act, Assert)
    - Tests are isolated (don't depend on each other)
    - Tests have descriptive names
    - Async tests properly marked with @pytest.mark.asyncio

[ ] 4. All Tests Pass
    - pytest tests/unit/services/llm_clients/test_rate_limiter_registry.py -v
    - pytest tests/unit/services/test_article_summarization_service.py -v
    - No skipped tests without justification
```

**Auto-Fail if**:
- ❌ Test coverage < 90% for new code
- ❌ Any tests failing
- ❌ Critical code paths untested (e.g., concurrent access, error handling)

---

### 2.2 Rate Limiter Registry Review ⚠️ CRITICAL

```markdown
[ ] 1. Thread Safety
    - Uses threading.Lock or asyncio.Lock for registry access
    - No race conditions in get_rate_limiter()
    - Safe for concurrent episode generation

[ ] 2. Singleton Pattern Correctness
    - Same provider always returns same limiter instance
    - Different providers return different limiter instances
    - Reset functionality clears all limiters

[ ] 3. RPM Mismatch Handling
    - Logs warning when same provider requested with different RPM
    - Returns existing limiter (first RPM wins)
    - Does NOT create new limiter with different RPM

[ ] 4. Stats/Monitoring
    - get_limiter_stats() returns useful information
    - Includes RPM and available tokens per provider

[ ] 5. Proper Exports
    - Functions exported from module
    - Can be imported as: from app.services.llm_clients.rate_limiter_registry import get_rate_limiter
```

**Auto-Fail if**:
- ❌ No thread safety mechanism
- ❌ Race condition in concurrent access
- ❌ Multiple limiters created for same provider

---

### 2.3 OpenAICompatibleClient Integration Review ⚠️ HIGH

```markdown
[ ] 1. Uses Shared Rate Limiter
    - Imports get_rate_limiter from registry
    - Replaces: self.rate_limiter = RateLimiter(rpm=rate_limit_rpm)
    - With: self.rate_limiter = get_rate_limiter(provider_name, rpm)

[ ] 2. Provider Name Used as Key
    - provider_name parameter passed to get_rate_limiter
    - Different providers (cerebras, groq) get different limiters

[ ] 3. No Breaking Changes
    - Existing functionality preserved
    - All existing tests still pass
    - API unchanged (transparent to callers)

[ ] 4. Logging Preserved
    - Initialization logging still works
    - Rate limit logging still works
```

**Auto-Fail if**:
- ❌ Still creates per-instance RateLimiter
- ❌ Existing tests fail
- ❌ Breaking API change

---

### 2.4 ArticleSummarizationService Review ⚠️ CRITICAL

```markdown
[ ] 1. Parallel Execution Implementation
    - Uses asyncio.gather() or equivalent
    - Uses asyncio.Semaphore for max_concurrent control
    - All articles processed in parallel (not sequential)

[ ] 2. Error Handling
    - Uses return_exceptions=True in asyncio.gather
    - Individual failures don't block other articles
    - Errors logged with article context
    - Returns error_count in result dict

[ ] 3. LLM Config Selector Integration
    - Uses LLMConfigSelector when no client provided
    - Passes usage_context="article_summarization"
    - Falls back to Ollama if no config found (backwards compat)

[ ] 4. Rate Limiting Works
    - Rate limiter naturally gates parallel requests
    - No burst of requests that exceeds provider limit

[ ] 5. Database Operations
    - Commits after all summaries processed
    - No N+1 queries
    - Proper async/await for DB operations

[ ] 6. Logging
    - Logs parallel_summarization_started with article count
    - Logs parallel_summarization_completed with counts and duration
    - Individual article errors logged
```

**Auto-Fail if**:
- ❌ Still sequential execution (for loop with await)
- ❌ Partial failures block other articles
- ❌ No semaphore for concurrency control
- ❌ No error handling for individual failures

---

### 2.5 Seed Data Review ⚠️ HIGH

```markdown
[ ] 1. File Exists
    - database/seed/023_f112_article_summarization_config.sql exists
    - Has descriptive header comment

[ ] 2. Idempotent SQL
    - Uses ON CONFLICT ... DO UPDATE or similar
    - Can run multiple times without errors
    - Can run multiple times without duplicates

[ ] 3. Correct Configuration
    - usage_context = 'article_summarization'
    - provider_name = 'openai_compatible'
    - additional_parameters includes base_url, rate_limit_rpm, provider_name
    - is_active = true

[ ] 4. Valid JSON in additional_parameters
    - JSON is valid and parseable
    - All required fields present
```

**Auto-Fail if**:
- ❌ Seed file missing
- ❌ Not idempotent (fails on second run)
- ❌ Invalid JSON in additional_parameters

---

### 2.6 Security Review ⚠️ HIGH

```markdown
[ ] 1. No Hardcoded Secrets
    - API keys from environment variables only
    - No secrets in seed data
    - No secrets in code

[ ] 2. Input Validation
    - provider_name validated (non-empty string)
    - rpm validated (positive integer)
    - max_concurrent validated (positive integer)

[ ] 3. Resource Limits
    - Semaphore prevents unbounded concurrency
    - Rate limiter prevents API abuse
    - No memory leaks from accumulated tasks
```

---

### 2.7 Code Quality Review 📊 MEDIUM

```markdown
[ ] 1. Type Hints
    - All functions have complete type hints
    - Return types specified
    - No Any without justification

[ ] 2. Docstrings
    - All public functions have docstrings
    - Args and Returns documented
    - Examples provided for complex functions

[ ] 3. Linting
    - ruff check passes
    - No unused imports
    - No unused variables

[ ] 4. Type Checking
    - mypy passes (or errors documented)
    - No type: ignore without justification

[ ] 5. Structured Logging
    - Uses structlog
    - Key-value pairs (not string formatting)
    - Appropriate log levels
```

---

## 3. Performance Verification

```markdown
[ ] 1. Parallel Execution Verified
    - With 5 articles and mock LLM (0.1s delay each):
      - Sequential would take: 0.5s
      - Parallel should take: ~0.1-0.2s
    - Test or manual verification confirms parallel execution

[ ] 2. Rate Limiter Effectiveness
    - With RPM=25 and 30 rapid requests:
      - Requests are throttled (not all complete instantly)
      - No 429 errors from provider
    - Can be verified with test or logs
```

---

## 4. Severity Classification

### CRITICAL 🔴 (Must Fix)
- No thread safety in registry
- Sequential execution instead of parallel
- Test coverage < 90%
- Partial failures block other articles
- Rate limiter not shared (per-instance)

### HIGH 🟠 (Should Fix)
- Seed data not idempotent
- Missing error logging
- No fallback for missing LLM config
- Missing type hints on public functions

### MEDIUM 🟡 (Can Defer)
- Suboptimal logging messages
- Missing docstring examples
- Minor code style issues

### LOW ⚪ (Nice to Have)
- Variable naming suggestions
- Additional test cases
- Documentation improvements

---

## 5. Review Output Template

Generate your review in `docs/reports/F112-code-review-report.md` using this structure:

```markdown
# F112 Code Review Report

**Feature**: Parallel Article Summarization with Global Rate Limiter Registry
**Reviewer**: AI Code Reviewer Agent
**Date**: YYYY-MM-DD
**Decision**: PASS / FAIL

---

## Executive Summary

[2-3 sentence summary of review findings]

---

## Checklist Results

### TDD Compliance
- [ ] Tests written before implementation: [PASS/FAIL]
- [ ] Test coverage ≥ 90%: [PASS/FAIL] (actual: X%)
- [ ] All tests pass: [PASS/FAIL]

### Rate Limiter Registry
- [ ] Thread safety: [PASS/FAIL]
- [ ] Singleton correctness: [PASS/FAIL]
- [ ] RPM mismatch handling: [PASS/FAIL]

### OpenAICompatibleClient
- [ ] Uses shared limiter: [PASS/FAIL]
- [ ] No breaking changes: [PASS/FAIL]

### ArticleSummarizationService
- [ ] Parallel execution: [PASS/FAIL]
- [ ] Error handling: [PASS/FAIL]
- [ ] LLM config integration: [PASS/FAIL]

### Seed Data
- [ ] File exists: [PASS/FAIL]
- [ ] Idempotent: [PASS/FAIL]

### Security
- [ ] No hardcoded secrets: [PASS/FAIL]
- [ ] Input validation: [PASS/FAIL]

---

## Issues Found

### CRITICAL 🔴
[List any critical issues - must be 0 for PASS]

### HIGH 🟠
[List any high issues - must be 0 for PASS]

### MEDIUM 🟡
[List any medium issues - can be deferred]

### LOW ⚪
[List any low issues - nice to have]

---

## Test Results

```
[Paste pytest output here]
```

---

## Recommendations

[Any recommendations for improvement]

---

## Final Decision

**PASS** / **FAIL**

Reason: [Explanation]
```

---

## 6. Pass/Fail Criteria

**PASS Requirements**:
- ✅ ZERO CRITICAL issues
- ✅ ZERO HIGH issues (or all approved for deferral)
- ✅ All tests pass
- ✅ Test coverage ≥ 90% for new code
- ✅ No security vulnerabilities

**FAIL Triggers**:
- ❌ Any CRITICAL issue
- ❌ Any unapproved HIGH issue
- ❌ Tests failing
- ❌ Test coverage < 90%
- ❌ Security vulnerability found
