# Agent Launch Prompts: F110 - OpenAI-Compatible LLM Client

**Feature ID**: F110
**Design Document**: `docs/design/DD-F110-OpenAI-Compatible-LLM-Client.md`
**Created**: 2026-01-19
**Workflow**: Workflow A - Full Pipeline

---

## AI Development Strategy Context

This feature follows **Workflow A** (Full Pipeline) as it involves:
- New integration with external LLM providers (Cerebras, Groq)
- Multiple new service classes
- Seed data configuration

**Reference**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`
- Specialized Agents: `docs/prompts/agents/`

---

## Execution Workflow

```
Phase 1: Design & Contracts     ✅ COMPLETE (this design doc)
Phase 2: Contract Validation    ⏭️ SKIP (no OpenAPI contracts needed)
Phase 3: Implementation         → Use Developer Agent below
Phase 4: Code Review            → Use Code Reviewer Agent below
Phase 5: Test Impact Analysis   → Use Test Impact Analyzer if needed
Phase 6: Integration Validation → Run automated checks
Phase 7: E2E Testing            → Manual verification with API keys
Phase 8: Human Approval         → PR review and merge
```

---

## Agent 1: Developer Agent

### Purpose
Implement the OpenAI-compatible LLM client with rate limiting, backoff, and Langfuse integration.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F110 - OpenAI-Compatible LLM Client.

READ THESE DOCUMENTS COMPLETELY BEFORE STARTING:
1. Design Document: docs/design/DD-F110-OpenAI-Compatible-LLM-Client.md
2. Implementation Prompt: docs/prompts/F110-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Existing LLM Client: backend/app/services/llm_clients/openai_client.py

YOUR MISSION:
Implement a generic OpenAI-compatible LLM client that works with Cerebras, Groq, and any OpenAI-compatible API provider.

KEY FEATURES TO IMPLEMENT:
1. OpenAICompatibleClient class using AsyncOpenAI SDK with custom base_url
2. RateLimiter class with token bucket algorithm
3. Exponential backoff on 429 rate limit errors
4. Langfuse integration for observability
5. Health check endpoint
6. LLMProvider enum update
7. LLM client factory integration
8. Seed data for Cerebras and Groq configurations

FILES TO CREATE:
- backend/app/services/llm_clients/openai_compatible_client.py
- backend/app/services/llm_clients/rate_limiter.py
- database/seed/022_f110_openai_compatible_providers.sql
- backend/tests/unit/services/llm_clients/test_openai_compatible_client.py
- backend/tests/unit/services/llm_clients/test_rate_limiter.py

FILES TO MODIFY:
- backend/app/services/llm_clients/__init__.py
- backend/app/services/llm_client_factory.py
- backend/app/models/llm.py
- backend/.env.example

TDD WORKFLOW (MANDATORY):
1. Write failing tests first (RED phase)
   - Test with mocked HTTP responses (no real API calls)
   - Cover rate limiting, backoff, JSON mode, health check
2. Write minimal implementation (GREEN phase)
3. Refactor for quality (BLUE phase)

CRITICAL REQUIREMENTS:
✅ All tests must pass
✅ Test coverage >= 85%
✅ API keys from environment variables (never hardcoded)
✅ Seed data must be idempotent (ON CONFLICT)
✅ Configurations default to is_active = false
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit)

VERIFICATION COMMANDS:
pytest backend/tests/unit/services/llm_clients/ -v
pytest --cov=backend/app/services/llm_clients --cov-report=term-missing
ruff check backend/app/services/llm_clients/
mypy backend/app/services/llm_clients/
bandit -r backend/app/services/llm_clients/

DO NOT:
❌ Make real API calls in tests
❌ Hardcode API keys or base URLs
❌ Skip rate limiting implementation
❌ Ignore 429 errors without backoff
❌ Log API keys or sensitive data
❌ Leave TODO comments

DELIVERABLES:
- Working code with all files listed above
- All tests passing with >= 85% coverage
- Seed data file
- Implementation report: docs/reports/F110-implementation-report.md

Start by reading the design document completely, then begin TDD implementation with the rate limiter tests first.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F110-implementation-report.md`
- All tests passing with >= 85% coverage
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F110 - OpenAI-Compatible LLM Client.

READ THESE DOCUMENTS COMPLETELY BEFORE REVIEWING:
1. Design Document: docs/design/DD-F110-OpenAI-Compatible-LLM-Client.md
2. Implementation Report: docs/reports/F110-implementation-report.md
3. Review Prompt: docs/prompts/F110-code-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented code against the design document and generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):

1. FILES VERIFICATION
   - Check all expected files exist
   - Verify files modified correctly

2. TDD COMPLIANCE ⚠️ CRITICAL
   - Run: pytest backend/tests/unit/services/llm_clients/ -v
   - Run: pytest --cov=backend/app/services/llm_clients --cov-report=term-missing
   - Tests must pass with >= 85% coverage
   - Tests must use mocked responses (no real API calls)

3. SECURITY REVIEW ⚠️ CRITICAL
   - Run: bandit -r backend/app/services/llm_clients/ -ll
   - Check: No hardcoded API keys
   - Check: No sensitive data in logs
   - Check: Base URLs use HTTPS

4. RATE LIMITING REVIEW
   - Token bucket algorithm implemented correctly
   - Thread-safe with asyncio.Lock
   - Exponential backoff with jitter
   - Max retries configurable

5. LANGFUSE INTEGRATION REVIEW
   - Langfuse client optional (works without)
   - Traces created with provider metadata
   - Errors recorded correctly

6. LLM PROVIDER INTEGRATION
   - Run: rg "OPENAI_COMPATIBLE" backend/app/models/llm.py
   - LLMProvider enum updated
   - LLM client factory handles openai_compatible

7. SEED DATA REVIEW
   - File exists: database/seed/022_f110_openai_compatible_providers.sql
   - Uses ON CONFLICT (idempotent)
   - Configurations for all usage contexts
   - Default is_active = false

8. CODE QUALITY
   - Run: ruff check backend/app/services/llm_clients/
   - Run: mypy backend/app/services/llm_clients/
   - Type hints on all functions
   - Google-style docstrings

PASS CRITERIA:
- Zero CRITICAL issues
- Zero unresolved HIGH issues
- All tests pass
- Coverage >= 85%
- Security scan clean

DELIVERABLE:
Generate code review report: docs/reports/F110-code-review-report.md

Include:
- Review results by stage
- Issues found (CRITICAL/HIGH/MEDIUM/LOW)
- Final PASS/FAIL decision
- Recommendations
```

### Expected Output
- File created: `docs/reports/F110-code-review-report.md`
- PASS or FAIL decision with justification
- List of issues found (if any)

---

## Agent 3: Fixer Agent (If Review Fails)

### Purpose
Fix issues identified in code review report.

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F110 - OpenAI-Compatible LLM Client.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F110-OpenAI-Compatible-LLM-Client.md
2. Code Review Report (FAILED): docs/reports/F110-code-review-report.md
3. Implementation Report: docs/reports/F110-implementation-report.md

The code review FAILED. Your mission is to:

1. Read the review report and identify all CRITICAL and HIGH issues
2. Fix each issue while maintaining test coverage >= 85%
3. Re-run tests to ensure all pass
4. Re-run security scan to ensure clean
5. Document fixes made

FOR EACH ISSUE:
- Identify the issue from the review report
- Locate the code that needs fixing
- Apply the fix
- Run tests to verify fix doesn't break anything
- Document what was changed

VERIFICATION AFTER FIXES:
pytest backend/tests/unit/services/llm_clients/ -v
pytest --cov=backend/app/services/llm_clients --cov-report=term-missing
ruff check backend/app/services/llm_clients/
mypy backend/app/services/llm_clients/
bandit -r backend/app/services/llm_clients/

After fixing all issues, update the implementation report with:
- Issues fixed
- Fixes applied
- Verification results

Then request a NEW code review (return to Agent 2).
```

### Expected Output
- All CRITICAL and HIGH issues fixed
- Tests still passing
- Ready for re-review

---

## Integration Testing (After Code Review Passes)

### Manual Integration Test with Cerebras

```bash
# Set environment variable
export CEREBRAS_API_KEY=your_actual_key

# Enable Cerebras configs in database
psql -d podforger -c "UPDATE llm_configurations SET is_active = true WHERE provider = 'openai_compatible' AND model_config->>'provider_name' = 'cerebras';"

# Test classification
python -c "
import asyncio
from app.services.llm_clients.openai_compatible_client import OpenAICompatibleClient

async def test():
    client = OpenAICompatibleClient(
        model_name='llama3.1-8b',
        api_key_env_var='CEREBRAS_API_KEY',
        base_url='https://api.cerebras.ai/v1',
        rate_limit_rpm=25,
        provider_name='cerebras'
    )
    result = await client.chat_completion([
        {'role': 'user', 'content': 'Classify this: AI news article about GPT-5'}
    ])
    print(result)

asyncio.run(test())
"
```

### Rollback Test

```bash
# Disable Cerebras, enable Ollama
psql -d podforger -c "UPDATE llm_configurations SET is_active = false WHERE provider = 'openai_compatible';"
psql -d podforger -c "UPDATE llm_configurations SET is_active = true WHERE provider = 'ollama';"

# Verify system still works with Ollama
# Run episode classification tests
```

---

## Final Checklist Before PR

- [ ] All tests passing
- [ ] Test coverage >= 85%
- [ ] No linting errors
- [ ] No security issues
- [ ] Seed data created and idempotent
- [ ] Implementation report complete
- [ ] Code review PASSED
- [ ] Manual integration test passed (if API key available)
- [ ] Rollback test passed

---

**Document End**
