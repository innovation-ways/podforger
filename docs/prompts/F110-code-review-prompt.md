# Code Review Prompt: F110 - OpenAI-Compatible LLM Client

**Feature ID**: F110
**Design Document**: `docs/design/DD-F110-OpenAI-Compatible-LLM-Client.md`
**Implementation Report**: `docs/reports/F110-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2026-01-19
**Workflow**: Workflow A - Phase 4 (Code Review)

---

## AI Development Strategy Context

This review follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow A - Phase 4 Code Review
- **Agent**: Code Reviewer Agent
- **Focus Areas**: Security, Rate Limiting, Error Handling, TDD Compliance

**Reference Documents**:
- Design Document: `docs/design/DD-F110-OpenAI-Compatible-LLM-Client.md`
- Code Reviewer Agent: `docs/prompts/agents/06_CODE_REVIEWER_AGENT.md`
- AI Development Guideline: `docs/AI_DEVELOPMENT_GUIDELINE.md`

---

## Mission

You are an **AI Code Reviewer Agent** reviewing the implementation of F110 - OpenAI-Compatible LLM Client.

**Your Goal**: Thoroughly review the implementation against the design document and generate a code review report with **PASS or FAIL** decision.

---

## Required Reading

Read these documents before reviewing:

1. **Design Document**: `docs/design/DD-F110-OpenAI-Compatible-LLM-Client.md`
2. **Implementation Report**: `docs/reports/F110-implementation-report.md`
3. **AI Development Guideline**: `docs/AI_DEVELOPMENT_GUIDELINE.md`
4. **CLAUDE.md**: PodForger coding guidelines

---

## Review Stages

### Stage 1: Files Created/Modified Verification

**Expected Files Created**:
- [ ] `backend/app/services/llm_clients/openai_compatible_client.py`
- [ ] `backend/app/services/llm_clients/rate_limiter.py`
- [ ] `database/seed/022_f110_openai_compatible_providers.sql`
- [ ] `backend/tests/unit/services/llm_clients/test_openai_compatible_client.py`
- [ ] `backend/tests/unit/services/llm_clients/test_rate_limiter.py`

**Expected Files Modified**:
- [ ] `backend/app/services/llm_clients/__init__.py`
- [ ] `backend/app/services/llm_client_factory.py`
- [ ] `backend/app/models/llm.py`
- [ ] `backend/.env.example`

**Verification Commands**:
```bash
# Check files exist
ls -la backend/app/services/llm_clients/openai_compatible_client.py
ls -la backend/app/services/llm_clients/rate_limiter.py
ls -la database/seed/022_f110_openai_compatible_providers.sql

# Check tests exist
ls -la backend/tests/unit/services/llm_clients/test_openai_compatible_client.py
ls -la backend/tests/unit/services/llm_clients/test_rate_limiter.py
```

---

### Stage 2: TDD Compliance Verification

**Verification Commands**:
```bash
# Run all tests
cd backend
pytest tests/unit/services/llm_clients/test_openai_compatible_client.py -v
pytest tests/unit/services/llm_clients/test_rate_limiter.py -v

# Run with coverage
pytest tests/unit/services/llm_clients/ --cov=app/services/llm_clients --cov-report=term-missing
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage >= 85% for `openai_compatible_client.py`
- [ ] Test coverage >= 85% for `rate_limiter.py`
- [ ] Tests use mocked API responses (not real API calls)
- [ ] Tests cover happy path scenarios
- [ ] Tests cover error scenarios (429, 500, timeout)
- [ ] Tests cover edge cases (rate limiter exhaustion, max retries)

**Critical Test Cases Required**:
- [ ] `test_chat_completion_success` - Successful completion with mocked response
- [ ] `test_rate_limiter_blocks_when_exhausted` - Rate limiter behavior
- [ ] `test_exponential_backoff_on_rate_limit` - 429 handling
- [ ] `test_json_response_format_requested` - JSON mode
- [ ] `test_health_check_success` - Health check
- [ ] `test_health_check_failure` - Health check error handling

**Critical Issues (FAIL if any)**:
- Tests failing
- Coverage < 85%
- Tests making real API calls
- Missing error handling tests

---

### Stage 3: Security Review

**Verification Commands**:
```bash
# Run security scan
cd backend
bandit -r app/services/llm_clients/ -ll

# Check for hardcoded secrets
rg -i "(api_key|secret|password)\s*=" app/services/llm_clients/
```

**Checklist**:
- [ ] API keys read from environment variables (not hardcoded)
- [ ] No secrets logged in any log statements
- [ ] Base URL validates HTTPS protocol
- [ ] Input validation on all parameters
- [ ] Error messages don't expose API keys
- [ ] No high/critical bandit findings

**Security Issues to Check**:
```python
# BAD - Hardcoded API key
api_key = "sk-abcdef123456"

# GOOD - From environment
api_key = os.getenv("CEREBRAS_API_KEY")

# BAD - Logging API key
logger.info(f"Using API key: {api_key}")

# GOOD - No sensitive data in logs
logger.info("Using provider", provider=provider_name)
```

**Critical Issues (FAIL if any)**:
- Hardcoded API keys
- API keys in log messages
- HTTP (not HTTPS) base URLs allowed
- Bandit high/critical findings

---

### Stage 4: Rate Limiting Implementation Review

**Checklist for RateLimiter Class**:
- [ ] Token bucket algorithm correctly implemented
- [ ] Thread-safe with asyncio.Lock
- [ ] Refill logic correct (tokens/minute)
- [ ] Timeout handling works
- [ ] `available_tokens()` method exists

**Checklist for OpenAICompatibleClient**:
- [ ] Rate limiter initialized with correct RPM
- [ ] `acquire()` called before each request
- [ ] Exponential backoff on 429 errors
- [ ] Max retries configurable
- [ ] Jitter added to backoff (prevents thundering herd)

**Code Review Points**:
```python
# REQUIRED: Token bucket refill calculation
tokens_to_add = (elapsed / 60.0) * self.rpm

# REQUIRED: Exponential backoff with jitter
wait_time = (self.backoff_base ** attempt) + random.uniform(0, 1)

# REQUIRED: Lock for thread safety
async with self._lock:
    self._refill()
    if self.tokens >= 1:
        self.tokens -= 1
        return True
```

---

### Stage 5: Langfuse Integration Review

**Checklist**:
- [ ] Langfuse client is optional (works without it)
- [ ] Trace created with provider metadata
- [ ] Generation created with input messages
- [ ] Generation ended with output and usage
- [ ] Errors recorded in Langfuse

**Code Pattern Expected**:
```python
if self.langfuse:
    trace = self.langfuse.trace(
        name=f"llm-{self.provider_name}",
        metadata={...}
    )
    generation = trace.generation(...)
    try:
        result = await self._make_request(...)
        generation.end(output=result["content"], usage={...})
    except Exception as e:
        generation.end(status_message=str(e), level="ERROR")
        raise
```

---

### Stage 6: LLM Provider Integration Review

**Verify LLMProvider Enum Updated**:
```bash
rg "OPENAI_COMPATIBLE" backend/app/models/llm.py
```
- [ ] `OPENAI_COMPATIBLE = "openai_compatible"` added to enum

**Verify LLM Client Factory Updated**:
```bash
rg "openai_compatible" backend/app/services/llm_client_factory.py
```
- [ ] Factory handles `openai_compatible` provider
- [ ] Extracts `base_url` from model_config
- [ ] Extracts `rate_limit_rpm` from model_config
- [ ] Extracts `provider_name` from model_config

---

### Stage 7: Seed Data Review

**Verification Commands**:
```bash
# Check seed file exists
cat database/seed/022_f110_openai_compatible_providers.sql

# Verify idempotency (ON CONFLICT)
rg "ON CONFLICT" database/seed/022_f110_openai_compatible_providers.sql
```

**Checklist**:
- [ ] Seed file exists at correct location
- [ ] Uses `ON CONFLICT DO UPDATE` (idempotent)
- [ ] Cerebras configurations for all usage contexts
- [ ] Groq configurations as fallback (priority 20)
- [ ] Configurations default to `is_active = false`
- [ ] `model_config` JSONB includes `base_url`, `rate_limit_rpm`, `provider_name`

**Expected Usage Contexts**:
- [ ] classification
- [ ] script_generation
- [ ] topic_generation
- [ ] content_extraction
- [ ] default

---

### Stage 8: Code Quality Review

**Verification Commands**:
```bash
# Linting
cd backend
ruff check app/services/llm_clients/

# Type checking
mypy app/services/llm_clients/
```

**Checklist**:
- [ ] No linting errors (ruff clean)
- [ ] No type errors (mypy clean)
- [ ] Type hints on all function parameters
- [ ] Type hints on all return values
- [ ] Docstrings on all public functions (Google style)
- [ ] Follows PodForger naming conventions

**Code Quality Patterns**:
```python
# GOOD - Full type hints
async def chat_completion(
    self,
    messages: list[dict[str, str]],
    temperature: float = 0.3,
    max_tokens: int = 2500,
    response_format: str = "json",
) -> dict[str, Any]:

# GOOD - Google-style docstring
"""
Call chat completion API with rate limiting and backoff.

Args:
    messages: List of message dicts with 'role' and 'content'
    temperature: Sampling temperature (0.0 to 1.0)

Returns:
    Dict with 'content', 'tokens_input', 'tokens_output'

Raises:
    RateLimitExceededError: If rate limit exceeded after max retries
"""
```

---

### Stage 9: Environment Variables Review

**Verification**:
```bash
# Check .env.example updated
rg "CEREBRAS_API_KEY" backend/.env.example
rg "GROQ_API_KEY" backend/.env.example
```

**Checklist**:
- [ ] `CEREBRAS_API_KEY` added to `.env.example`
- [ ] `GROQ_API_KEY` added to `.env.example`
- [ ] Comments explain what each variable is for

---

## Review Severity Levels

### CRITICAL (Must Fix - FAIL Review)
- Tests failing
- Test coverage < 85%
- Hardcoded API keys
- Security vulnerabilities
- Rate limiter not working

### HIGH (Should Fix - FAIL if unresolved)
- Missing error handling
- Missing Langfuse integration
- Seed data not idempotent
- Missing docstrings

### MEDIUM (Should Fix - Can Defer)
- Minor code style issues
- Missing edge case tests
- Documentation clarity

### LOW (Nice to Have)
- Naming improvements
- Code organization suggestions

---

## Review Report Template

Generate a report at `docs/reports/F110-code-review-report.md` with:

```markdown
# F110 Code Review Report

**Feature**: OpenAI-Compatible LLM Client
**Review Date**: YYYY-MM-DD
**Reviewer**: AI Code Reviewer Agent
**Decision**: PASS / FAIL

## Summary
[Brief summary of findings]

## Review Results by Stage

### Stage 1: Files Verification
- Status: PASS/FAIL
- Findings: [List findings]

### Stage 2: TDD Compliance
- Status: PASS/FAIL
- Test Coverage: XX%
- Findings: [List findings]

[... continue for all stages ...]

## Issues Found

### Critical Issues
- [ ] [Issue description] - Status: Fixed/Open

### High Issues
- [ ] [Issue description] - Status: Fixed/Open

### Medium Issues
- [ ] [Issue description] - Status: Fixed/Open

## Final Decision

**PASS** - All critical and high issues resolved
OR
**FAIL** - [Reason for failure]

## Recommendations
[Any recommendations for improvement]
```

---

## Pass/Fail Criteria

**PASS Requirements**:
- Zero CRITICAL issues
- Zero unresolved HIGH issues
- All tests pass
- Test coverage >= 85%
- Security scan clean

**FAIL Triggers**:
- Any CRITICAL issue
- Unresolved HIGH issues
- Tests failing
- Coverage < 85%
- Security vulnerabilities

---

**Prompt End**
