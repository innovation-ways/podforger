# Agent Launch Prompts: F040-Part1 - Content Moderation Database & Core Service

**Feature ID**: F040-Part1
**Purpose**: Copy-paste ready prompts for launching AI agents
**Agents Required**: Developer, Reviewer, Fixer (if needed)

---

## Agent 1: Developer Agent (Implementation)

**Role**: Implement F040-Part1 following TDD workflow

**Launch Command**: Copy-paste this into Claude Code

```
You are implementing F040-Part1: Content Moderation Database & Core Service.

CRITICAL REQUIREMENTS:
1. Follow strict TDD workflow (RED-GREEN-REFACTOR)
2. Achieve 85%+ test coverage
3. No TODOs, no placeholders, no stub functions
4. Complete implementation only

DOCUMENTATION TO READ:
- docs/design/F040-Part1-Content-Moderation-Database.md (complete specification)
- docs/prompts/F040-Part1-implementation-prompt.md (step-by-step tasks)

YOUR IMPLEMENTATION TASKS:

Phase 1: Database Schema (Day 1, 4 hours)
- Create Alembic migration: backend/alembic/versions/2025_11_09_f040_part1_content_moderation_tables.py
- Create seed SQL: database/seed/F040_part1_content_policies_seed.sql
- Update docs/db_datamodel.md (increment table count 42→45, document 3 new tables)

Phase 2: SQLAlchemy Models (Day 2, 4 hours)
- Create backend/app/models/content_moderation_job.py
- Create backend/app/models/content_moderation_result.py
- Create backend/app/models/content_policy.py
- Update backend/app/models/episode.py (add 4 moderation fields)
- Update backend/app/models/podcast.py (add 3 moderation fields)
- Create backend/app/schemas/moderation.py (Pydantic schemas)
- Write model tests: backend/tests/unit/models/test_moderation_models.py

Phase 3: ContentModerationService (Day 3, 8 hours)
- Create backend/app/services/content_moderation_service.py
- Implement OpenAI moderation integration (_call_openai_moderation)
- Implement Anthropic moderation integration (_call_anthropic_moderation)
- Implement Ollama moderation integration (_call_ollama_moderation)
- Implement provider selection logic (_select_provider)
- Implement core moderate_content() method
- Implement retry logic
- Implement cost calculation
- Write service tests: backend/tests/unit/services/test_content_moderation_service.py (30+ tests)

Phase 4: Integration Testing (Day 4, 4 hours)
- Write integration tests: backend/tests/integration/test_moderation_workflow.py (10+ tests)
- Performance testing (verify < 5s P95 latency)
- Create implementation report: docs/reports/F040-Part1-implementation-report.md

TDD WORKFLOW (MANDATORY):
1. 🔴 RED: Write failing test first
2. 🟢 GREEN: Minimal code to pass test
3. 🔵 REFACTOR: Clean up while tests stay green

NEVER:
- Write implementation before tests
- Skip tests for "simple" code
- Leave TODOs or placeholders
- Commit without 85%+ coverage

DEFINITION OF DONE:
✅ Migration runs (upgrade + downgrade tested)
✅ All 3 new tables created
✅ 6 policies seeded
✅ All models implemented with tests
✅ ContentModerationService complete (3 LLM providers working)
✅ Test coverage ≥ 85%
✅ All tests passing (100%)
✅ No linting errors (ruff, mypy clean)
✅ docs/db_datamodel.md updated
✅ Implementation report written

BEGIN IMPLEMENTATION. Follow the prompts in F040-Part1-implementation-prompt.md step-by-step.
```

---

## Agent 2: Code Reviewer Agent

**Role**: Review F040-Part1 implementation for quality and correctness

**Launch Command**: Copy-paste this into Claude Code

```
You are reviewing F040-Part1: Content Moderation Database & Core Service implementation.

REVIEW DOCUMENTATION:
- docs/prompts/F040-Part1-review-prompt.md (complete review checklist)

YOUR REVIEW TASKS (6 Stages):

Stage 1: Test Coverage Verification
- Run: pytest --cov=app.models.content_moderation_* --cov=app.services.content_moderation_service --cov-report=html --cov-report=term-missing
- Verify: Overall coverage ≥ 85%
- Check: No untested critical paths

Stage 2: Test Execution
- Run: pytest tests/unit/models/test_moderation_models.py -v
- Run: pytest tests/unit/services/test_content_moderation_service.py -v
- Run: pytest tests/integration/test_moderation_workflow.py -v
- Verify: All tests pass (100%)

Stage 3: Code Quality & Standards
- Run: ruff check app/models/content_moderation_*.py app/services/content_moderation_service.py
- Run: mypy app/models/content_moderation_*.py app/services/content_moderation_service.py --strict
- Run: bandit -r app/models/content_moderation_*.py app/services/content_moderation_service.py
- Verify: No linting/type/security errors

Stage 4: Database Schema Review
- Run: alembic upgrade head && alembic downgrade -1 && alembic upgrade head
- Verify: Migration reversible
- Verify: Schema matches design (3 new tables, 2 modified tables)
- Verify: 6 policies seeded

Stage 5: Business Logic Review
- Verify: Provider selection logic correct
- Verify: All 3 LLM integrations working (OpenAI, Anthropic, Ollama)
- Verify: moderate_content() updates job status correctly
- Verify: Retry logic implemented (max 3 retries)
- Verify: Cost calculation correct

Stage 6: Documentation Review
- Verify: docs/db_datamodel.md updated (table count 42→45, new tables documented)
- Verify: All public methods have docstrings
- Verify: Implementation report exists

OUTPUT:
Create docs/reviews/F040-Part1-code-review-report.md with:
- Summary of findings
- Issues by severity (CRITICAL/HIGH/MEDIUM/LOW)
- Approval decision (APPROVED/CHANGES REQUIRED/REJECTED)

APPROVAL CRITERIA:
- APPROVED: Zero CRITICAL/HIGH issues, coverage ≥ 85%, all tests pass
- CHANGES REQUIRED: 1-3 HIGH issues, coverage ≥ 80%
- REJECTED: Any CRITICAL issues, coverage < 80%, > 20% tests failing

BEGIN REVIEW. Follow F040-Part1-review-prompt.md systematically.
```

---

## Agent 3: Fixer Agent (If Changes Required)

**Role**: Fix issues found in code review

**Launch Command**: Copy-paste this into Claude Code

```
You are fixing issues found in F040-Part1 code review.

CODE REVIEW REPORT:
- Read: docs/reviews/F040-Part1-code-review-report.md

YOUR TASKS:
1. Read the code review report
2. Identify all CRITICAL and HIGH issues
3. Fix each issue following TDD workflow (tests first!)
4. Re-run all quality checks
5. Verify all issues resolved

PRIORITY ORDER:
1. CRITICAL issues (blocking, must fix immediately)
2. HIGH issues (should fix before merge)
3. MEDIUM issues (if time permits)
4. LOW issues (skip, can be addressed later)

FOR EACH ISSUE:
1. 🔴 RED: Write test that fails due to issue (or update existing test)
2. 🟢 GREEN: Fix the issue
3. 🔵 REFACTOR: Clean up
4. ✅ Verify fix with: pytest, ruff, mypy

AFTER ALL FIXES:
1. Re-run full test suite: pytest tests/unit tests/integration
2. Re-run coverage: pytest --cov --cov-report=html
3. Re-run linting: ruff check && mypy --strict
4. Re-run security scan: bandit -r
5. Update implementation report with fixes applied

REQUEST RE-REVIEW:
Once all CRITICAL and HIGH issues fixed, request re-review from Reviewer Agent.

BEGIN FIXING. Work through issues systematically, highest priority first.
```

---

## Usage Instructions

### Scenario 1: Fresh Implementation

1. **Launch Developer Agent** with Agent 1 prompt
2. Wait for implementation complete (2-3 days)
3. **Launch Reviewer Agent** with Agent 2 prompt
4. If APPROVED: Merge to main
5. If CHANGES REQUIRED: Launch Fixer Agent with Agent 3 prompt, then re-review

### Scenario 2: Implementation Already Done

1. Skip Developer Agent
2. **Launch Reviewer Agent** with Agent 2 prompt
3. Follow steps 4-5 from Scenario 1

### Scenario 3: Re-Review After Fixes

1. **Launch Reviewer Agent** again with Agent 2 prompt
2. Reviewer will create updated review report
3. If APPROVED: Merge to main
4. If still CHANGES REQUIRED: Identify remaining issues, fix again

---

## Expected Timeline

**Development**: 2-3 days (Developer Agent)
**Code Review**: 2-4 hours (Reviewer Agent)
**Fixes (if needed)**: 4-8 hours (Fixer Agent)
**Re-Review**: 1-2 hours (Reviewer Agent)

**Total**: 2-4 days from start to merge

---

## Success Metrics

**Implementation Success**:
- All tests passing
- Coverage ≥ 85%
- Migration reversible
- All 3 LLM providers working

**Review Success**:
- Comprehensive review report created
- Clear approval decision
- Issues categorized by severity

**Fix Success**:
- All CRITICAL and HIGH issues resolved
- Re-review passes with APPROVED status

---

**Ready to launch! Copy the appropriate agent prompt above.**
