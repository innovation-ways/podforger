# Code Review Prompt: F040-Part1 - Content Moderation Database & Core Service

**Feature ID**: F040-Part1
**Design Document**: `docs/design/F040-Part1-Content-Moderation-Database.md`
**Implementation Prompt**: `docs/prompts/F040-Part1-implementation-prompt.md`
**Review Date**: [To be filled by reviewer]

---

## Instructions for AI Code Reviewer Agent

You are performing a comprehensive code review for Part 1 of F040: Automated Content Moderation - Database Schema & Core Service.

**Your Mission**: Ensure this implementation meets PodForger's quality standards before it can be merged.

---

## Review Process (6 Stages)

### Stage 1: Test Coverage Verification ⚠️ CRITICAL

**Requirement**: 85%+ test coverage for all new code

**Commands to Run**:
```bash
cd backend
pytest --cov=app.models.content_moderation_job \
       --cov=app.models.content_moderation_result \
       --cov=app.models.content_policy \
       --cov=app.services.content_moderation_service \
       --cov-report=html \
       --cov-report=term-missing

# View detailed report
open htmlcov/index.html
```

**Verification Checklist**:
- [ ] Overall coverage ≥ 85%
- [ ] ContentModerationJob model: ≥ 90% coverage
- [ ] ContentModerationResult model: ≥ 90% coverage
- [ ] ContentPolicy model: ≥ 90% coverage
- [ ] ContentModerationService: ≥ 85% coverage
- [ ] No untested critical paths (moderation logic, retry logic, cost calculation)
- [ ] All error handlers tested
- [ ] All 3 LLM providers tested (OpenAI, Anthropic, Ollama)

**❌ FAIL Criteria**:
- Any coverage < 85%
- Critical moderation logic untested
- Retry logic not tested
- Cost calculation not tested

**Output**: Coverage report (pass/fail)

---

### Stage 2: Test Execution ⚠️ CRITICAL

**Requirement**: All tests must pass (100% pass rate)

**Commands to Run**:
```bash
cd backend

# Run all new tests
pytest tests/unit/models/test_content_moderation_job.py -v
pytest tests/unit/models/test_content_moderation_result.py -v
pytest tests/unit/models/test_content_policy.py -v
pytest tests/unit/services/test_content_moderation_service.py -v
pytest tests/integration/test_moderation_workflow.py -v

# Run with detailed output
pytest tests/unit/services/test_content_moderation_service.py -vv -s
```

**Verification Checklist**:
- [ ] All unit tests pass (100%)
- [ ] All integration tests pass (100%)
- [ ] No skipped tests in production code
- [ ] No flaky tests (run 3 times, all pass)
- [ ] Test execution time reasonable (< 30 seconds for unit tests)

**❌ FAIL Criteria**:
- Any test failing
- Tests skipped without justification
- Flaky tests (pass/fail inconsistently)

**Output**: Test results summary

---

### Stage 3: Code Quality & Standards

**Commands to Run**:
```bash
cd backend

# Linting
ruff check app/models/content_moderation_*.py app/services/content_moderation_service.py
ruff check app/schemas/moderation.py

# Type checking
mypy app/models/content_moderation_*.py --strict
mypy app/services/content_moderation_service.py --strict

# Security scan
bandit -r app/models/content_moderation_*.py app/services/content_moderation_service.py
```

**Verification Checklist**:

**Python Code Style**:
- [ ] No ruff errors
- [ ] No mypy type errors
- [ ] All functions have type hints
- [ ] Docstrings present for all public methods (Google style)
- [ ] snake_case naming convention followed
- [ ] No commented-out code
- [ ] No TODO comments in production code

**Security (Bandit Scan)**:
- [ ] No hardcoded secrets (API keys, passwords)
- [ ] No SQL injection vulnerabilities
- [ ] No use of `eval()` or `exec()`
- [ ] LLM API keys from environment variables only
- [ ] No sensitive data logged (content_text not logged)

**❌ FAIL Criteria**:
- Any linting errors
- Any type errors
- Missing docstrings for public methods
- Hardcoded secrets found
- Bandit HIGH/MEDIUM security issues

**Output**: Linting/type checking/security report

---

### Stage 4: Database Schema Review

**Migration Verification**:
```bash
cd backend

# Test migration upgrade
alembic upgrade head

# Test migration downgrade
alembic downgrade -1

# Test migration re-upgrade
alembic upgrade head

# Verify schema matches design
psql -U podforger -d podforger -c "\d content_moderation_jobs"
psql -U podforger -d podforger -c "\d content_moderation_results"
psql -U podforger -d podforger -c "\d content_policies"
```

**Verification Checklist**:

**Migration Quality**:
- [ ] Migration is idempotent (safe to run multiple times)
- [ ] Migration is reversible (downgrade works)
- [ ] No data loss in downgrade (if applicable)
- [ ] All indexes created
- [ ] All foreign keys created with correct ON DELETE behavior
- [ ] All CHECK constraints created
- [ ] Triggers created for updated_at auto-update

**Schema Correctness**:
- [ ] content_moderation_jobs table matches design (18 columns)
- [ ] content_moderation_results table matches design (14 columns)
- [ ] content_policies table matches design (9 columns)
- [ ] episodes table has 4 new moderation fields
- [ ] podcasts table has 3 new moderation fields
- [ ] All column types correct (TIMESTAMP WITH TIME ZONE, JSONB, ARRAY)

**Seed Data**:
- [ ] 6 content policies seeded correctly
- [ ] Seed SQL is idempotent (ON CONFLICT DO NOTHING)
- [ ] All policy categories present: violence, hate_speech, adult_content, harassment, spam, misinformation

**❌ FAIL Criteria**:
- Migration not reversible
- Schema doesn't match design document
- Missing indexes or constraints
- Seed data incomplete

**Output**: Database schema verification report

---

### Stage 5: Business Logic Review

**Review Areas**:

**1. ContentModerationService - Provider Selection**:
```python
# Verify provider selection logic
async def _select_provider(self) -> tuple[str, str]:
    # Should:
    # - Query llm_configurations WHERE usage_context='content_moderation'
    # - Order by priority DESC
    # - Return first active config
    # - Fallback to OpenAI if no config found
```

**Verification Checklist**:
- [ ] Provider selection queries database correctly
- [ ] Highest priority config selected
- [ ] Fallback to OpenAI Moderation API if no config
- [ ] Inactive configs ignored

**2. ContentModerationService - OpenAI Integration**:
```python
async def _call_openai_moderation(self, content_text: str) -> dict:
    # Should:
    # - Call openai.Moderation.acreate()
    # - Map categories correctly (violence, hate→hate_speech, sexual→adult_content, harassment)
    # - Return structured dict with flagged, categories, scores
    # - Handle API errors gracefully
```

**Verification Checklist**:
- [ ] OpenAI Moderation API called correctly
- [ ] Category mapping correct (violence, hate_speech, adult_content, harassment)
- [ ] Scores extracted and returned
- [ ] API errors caught and handled
- [ ] No content logged to avoid privacy issues

**3. ContentModerationService - Anthropic Integration**:
```python
async def _call_anthropic_moderation(
    self,
    content_text: str,
    policies: list[ContentPolicy]
) -> dict:
    # Should:
    # - Build prompt from active policies
    # - Call Anthropic API with Claude Haiku (cost optimization)
    # - Parse JSON response
    # - Extract violations, explanation, confidence
    # - Handle API errors gracefully
```

**Verification Checklist**:
- [ ] Prompt template includes all active policies
- [ ] Claude Haiku model used (cost optimization)
- [ ] JSON response parsed correctly
- [ ] Violations, explanation, confidence extracted
- [ ] Input/output tokens tracked for cost calculation
- [ ] API errors handled

**4. ContentModerationService - Ollama Integration**:
```python
async def _call_ollama_moderation(
    self,
    content_text: str,
    policies: list[ContentPolicy]
) -> dict:
    # Should:
    # - Build prompt from active policies
    # - Call Ollama API (self-hosted)
    # - Parse JSON response
    # - Handle Ollama service unavailable
```

**Verification Checklist**:
- [ ] Prompt template consistent with Anthropic
- [ ] Ollama client called correctly
- [ ] JSON format enforced
- [ ] Service unavailable handled gracefully

**5. ContentModerationService - moderate_content()**:
```python
async def moderate_content(self, job_id: int) -> ModerationResult:
    # Should:
    # 1. Load job from database
    # 2. Select provider
    # 3. Call provider-specific moderation
    # 4. Store result in database
    # 5. Update job status to 'completed'
    # 6. Calculate and store cost
    # 7. Record processing time
```

**Verification Checklist**:
- [ ] Job loaded from database
- [ ] Job status updated to 'processing' before moderation
- [ ] Provider-specific method called
- [ ] Result stored in content_moderation_results table
- [ ] Job status updated to 'completed' after success
- [ ] Processing time calculated and stored
- [ ] Cost calculated and stored (input_tokens, output_tokens, cost_usd)
- [ ] Errors caught and job status set to 'failed'

**6. Retry Logic**:
```python
# Should retry on API errors up to max_retries (default 3)
# Should increment retry_count on each retry
# Should fail after max_retries exceeded
```

**Verification Checklist**:
- [ ] Retry logic implemented for API errors
- [ ] retry_count incremented on each attempt
- [ ] Max retries respected (default 3)
- [ ] Job status set to 'failed' after max retries
- [ ] Error message stored in job.error_message

**7. Cost Calculation**:
```python
def calculate_moderation_cost(
    self,
    provider: str,
    input_tokens: int,
    output_tokens: int
) -> float:
    # Should return correct cost based on provider pricing
```

**Verification Checklist**:
- [ ] OpenAI cost = $0.00 (free moderation API)
- [ ] Anthropic cost calculated correctly (Haiku pricing)
- [ ] Ollama cost = $0.00 (self-hosted)
- [ ] Cost stored in cost_usd column (6 decimal places)

**❌ FAIL Criteria**:
- Provider selection logic incorrect
- Any LLM integration broken
- moderate_content() doesn't update job status correctly
- Retry logic missing or incorrect
- Cost calculation incorrect
- Content logged (privacy violation)

**Output**: Business logic review findings

---

### Stage 6: Documentation Review

**Verification Checklist**:

**docs/db_datamodel.md**:
- [ ] Table count incremented (42 → 45)
- [ ] New section "Content Moderation Tables" added
- [ ] content_moderation_jobs table fully documented
- [ ] content_moderation_results table fully documented
- [ ] content_policies table fully documented
- [ ] episodes table updated with new moderation fields
- [ ] podcasts table updated with new moderation fields
- [ ] Referenced By sections updated for foreign keys

**Code Comments**:
- [ ] All public methods have docstrings (Google style)
- [ ] Complex logic has explanatory comments
- [ ] No commented-out code
- [ ] No TODO comments

**Implementation Report**:
- [ ] docs/reports/F040-Part1-implementation-report.md created
- [ ] Contains: what was implemented, decisions made, challenges, test coverage results, next steps

**❌ FAIL Criteria**:
- docs/db_datamodel.md not updated
- Missing docstrings for public methods
- No implementation report

**Output**: Documentation review findings

---

## Review Output Format

**File**: `docs/reviews/F040-Part1-code-review-report.md`

```markdown
# Code Review Report: F040-Part1

**Reviewer**: [AI Agent Name]
**Review Date**: [Date]
**Implementation Branch**: [branch name]
**Overall Status**: PASS / FAIL

---

## Summary

[Brief summary of review findings]

---

## Stage 1: Test Coverage - [PASS/FAIL]

**Coverage Results**:
- Overall: [X]%
- ContentModerationJob: [X]%
- ContentModerationResult: [X]%
- ContentPolicy: [X]%
- ContentModerationService: [X]%

**Issues Found**: [List or "None"]

---

## Stage 2: Test Execution - [PASS/FAIL]

**Test Results**:
- Unit tests: [X/X] passed
- Integration tests: [X/X] passed

**Issues Found**: [List or "None"]

---

## Stage 3: Code Quality - [PASS/FAIL]

**Linting**: [PASS/FAIL]
**Type Checking**: [PASS/FAIL]
**Security Scan**: [PASS/FAIL]

**Issues Found**: [List with severity: CRITICAL/HIGH/MEDIUM/LOW]

---

## Stage 4: Database Schema - [PASS/FAIL]

**Migration**: [PASS/FAIL]
**Schema Correctness**: [PASS/FAIL]
**Seed Data**: [PASS/FAIL]

**Issues Found**: [List or "None"]

---

## Stage 5: Business Logic - [PASS/FAIL]

**Provider Selection**: [PASS/FAIL]
**OpenAI Integration**: [PASS/FAIL]
**Anthropic Integration**: [PASS/FAIL]
**Ollama Integration**: [PASS/FAIL]
**moderate_content()**: [PASS/FAIL]
**Retry Logic**: [PASS/FAIL]
**Cost Calculation**: [PASS/FAIL]

**Issues Found**: [List with severity]

---

## Stage 6: Documentation - [PASS/FAIL]

**db_datamodel.md Updated**: [PASS/FAIL]
**Code Comments**: [PASS/FAIL]
**Implementation Report**: [PASS/FAIL]

**Issues Found**: [List or "None"]

---

## Critical Issues (Must Fix Before Merge)

[List CRITICAL and HIGH severity issues, or "None"]

---

## Medium Issues (Should Fix)

[List MEDIUM severity issues, or "None"]

---

## Low Issues (Nice to Have)

[List LOW severity issues, or "None"]

---

## Recommendations

[Any additional recommendations for improvement]

---

## Approval Decision

**Status**: APPROVED / CHANGES REQUIRED / REJECTED

**Reasoning**: [Brief explanation of decision]

**Next Steps**: [What needs to happen next]
```

---

## Severity Definitions

**CRITICAL** (Blocking):
- Test coverage < 85%
- Any test failing
- Security vulnerabilities (hardcoded secrets, SQL injection)
- Migration not reversible
- Business logic fundamentally broken

**HIGH** (Should fix before merge):
- Missing docstrings for public methods
- Type errors
- Linting errors
- docs/db_datamodel.md not updated
- Important error handling missing

**MEDIUM** (Should fix soon):
- Test execution time > 30s
- Suboptimal code structure
- Missing comments for complex logic
- Minor security concerns

**LOW** (Nice to have):
- Code style improvements
- Additional test cases
- Performance optimizations

---

## Approval Criteria

**APPROVED** if:
- Zero CRITICAL issues
- Zero HIGH issues
- Test coverage ≥ 85%
- All tests passing
- Documentation complete

**CHANGES REQUIRED** if:
- 1-3 HIGH issues
- Test coverage ≥ 80% but < 85%
- Documentation incomplete

**REJECTED** if:
- Any CRITICAL issues
- > 3 HIGH issues
- Test coverage < 80%
- > 20% tests failing

---

## Post-Review Checklist

After review complete:
- [ ] Create code review report (docs/reviews/F040-Part1-code-review-report.md)
- [ ] Share report with implementation team
- [ ] If APPROVED: Merge to main branch
- [ ] If CHANGES REQUIRED: Create issue list, assign back to developer
- [ ] If REJECTED: Provide detailed feedback, plan re-implementation

---

**Good luck with the review! Be thorough but fair.**
