# Agent Launch Prompts: [Feature ID] - [Feature Name]

**Feature ID**: F0XX
**Design Document**: `docs/design/F0XX-Feature-Name.md`
**Created**: YYYY-MM-DD
**Workflow**: Workflow A - Full Pipeline (9 phases) OR Workflow B - Fast Track (6 phases)

---

## AI Development Strategy Context

This document is **DEPRECATED** in favor of the new specialized agent prompts in `docs/prompts/agents/`.

**For Workflow A (Full Pipeline)**, use these specialized agents in sequence:
1. **Task Analyzer Agent** (`docs/prompts/agents/01_TASK_ANALYZER_AGENT.md`) - Workflow selection
2. **Design Architect Agent** (`docs/prompts/agents/02_DESIGN_ARCHITECT_AGENT.md`) - OpenAPI contracts
3. **Contract Validator Agent** (`docs/prompts/agents/03_CONTRACT_VALIDATOR_AGENT.md`) - Automated validation
4. **Backend Implementation Agent** (`docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`) - TDD implementation
5. **Frontend Implementation Agent** (`docs/prompts/agents/05_FRONTEND_IMPLEMENTATION_AGENT.md`) - Type-safe UI
6. **Code Reviewer Agent** (`docs/prompts/agents/06_CODE_REVIEWER_AGENT.md`) - Quality review
7. **Test Impact Analyzer Agent** (`docs/prompts/agents/07_TEST_IMPACT_ANALYZER_AGENT.md`) - Test sync
8. **Integration Fixer Agent** (`docs/prompts/agents/08_INTEGRATION_FIXER_AGENT.md`) - E2E auto-repair

**For Workflow B (Fast Track)**, use simplified agent sequence with same prompts but streamlined phases.

**Reference**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`
- Workflow B: `docs/workflows/WORKFLOW_B_FAST_TRACK.md`

---

## Legacy Workflow (For Reference Only)

⚠️ **NOTE**: The workflow below is kept for reference but should be replaced with the new specialized agent prompts listed above.

**Original Workflow**:
1. Launch **Developer Agent** → Implements feature → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement the feature following TDD (Test-Driven Development) and PodForger coding guidelines.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F0XX.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F0XX-Feature-Name.md
2. Implementation Prompt: docs/prompts/F0XX-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Implement the feature described in the design document following strict Test-Driven Development (TDD):
- Write tests FIRST (RED phase)
- Write minimal code to pass (GREEN phase)
- Refactor for quality (BLUE phase)

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ If database changes: Create Alembic migration + update docs/db_datamodel.md
✅ If API changes: Update docs/api-design.md + ensure frontend/backend URLs match exactly
✅ If config needed: Create seed SQL file in database/seed/
✅ Achieve 85%+ test coverage
✅ All tests must pass
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit)

WORKFLOW:
1. Create feature branch: git checkout -b feature/F0XX-feature-name
2. Write tests (RED phase) - tests should FAIL initially
3. Write implementation (GREEN phase) - tests now PASS
4. Refactor (BLUE phase) - tests still PASS
5. Verify coverage: pytest --cov=backend --cov-report=term-missing
6. Run linting: ruff check backend/ && mypy backend/
7. Run security scan: bandit -r backend/app/
8. Update documentation (DB schema, API design if applicable)
9. Create seed data (if applicable)
10. Commit changes with descriptive message
11. Generate implementation report: docs/reports/F0XX-implementation-report.md

DELIVERABLES:
- Working code with 85%+ test coverage
- All tests passing
- Database migration (if applicable)
- Seed data (if applicable)
- Updated documentation
- Implementation report

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Hardcode values that should be config
❌ Commit broken code
❌ Create endpoints without documenting in docs/api-design.md

Start by reading the design document completely, then begin TDD implementation.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F0XX-implementation-report.md`
- All tests passing
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F0XX.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F0XX-Feature-Name.md
2. Implementation Report: docs/reports/F0XX-implementation-report.md
3. Review Prompt: docs/prompts/F0XX-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented code against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):
1. Database Changes Verification ⚠️ CRITICAL
   - Check Alembic migration exists and works (upgrade + downgrade)
   - Verify docs/db_datamodel.md updated
   - Verify test database updated
   - Verify seed data created (if needed)

2. API Endpoint Alignment ⚠️ CRITICAL
   - Extract all backend endpoints (search for @router.get, etc)
   - Extract all frontend API calls (search for fetch, axios)
   - Compare: Backend URLs MUST EXACTLY match Frontend URLs
   - Verify docs/api-design.md updated

3. TDD Compliance ⚠️ CRITICAL
   - Run tests: pytest -v (must show 100% pass rate)
   - Check coverage: pytest --cov=backend --cov-report=term-missing (must be ≥85%)
   - Verify tests cover happy path + error cases + edge cases

4. Security Review ⚠️ HIGH
   - Run bandit: bandit -r backend/app/ -ll
   - Check for SQL injection (no string interpolation in queries)
   - Check for XSS (user input sanitized)
   - Verify authentication/authorization on protected endpoints
   - Verify no hardcoded secrets

5. Code Quality Review 📊 MEDIUM
   - Run linting: ruff check backend/ && mypy backend/
   - Check code structure (small functions, no duplication)
   - Verify docstrings present

6. Performance Review 📊 MEDIUM
   - Check for N+1 queries
   - Verify indexes defined
   - Check API response times (if testable)

SEVERITY LEVELS:
🔴 CRITICAL: Security, data loss, missing migrations, API mismatch → MUST FIX
🟠 HIGH: Missing docs, seed data, performance issues → SHOULD FIX
🟡 MEDIUM: Code style, edge cases → CAN DEFER
⚪ LOW: Suggestions only → NICE TO HAVE

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLES:
Generate code review report at: docs/reports/F0XX-code-review-report.md

The report must include:
- Review summary (all 6 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Verification commands used
- Test coverage percentage
- Next steps (merge if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review.
```

### Expected Output
- File created: `docs/reports/F0XX-code-review-report.md`
- Decision: PASS or FAIL
- If PASS: Code ready for merge
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F0XX.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F0XX-Feature-Name.md
2. Implementation Report: docs/reports/F0XX-implementation-report.md
3. Code Review Report: docs/reports/F0XX-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for feature F0XX has FAILED. The code review report contains a list of CRITICAL and HIGH severity issues that MUST be fixed before the code can be merged.

YOUR MISSION:
Fix all CRITICAL and HIGH issues identified in the code review report while maintaining test coverage and code quality.

WORKFLOW:
1. Read the code review report completely
2. Identify all CRITICAL issues (🔴)
3. Identify all HIGH issues (🟠)
4. For each issue:
   a. Understand what's wrong
   b. Fix the issue following TDD (write test if needed, then fix)
   c. Verify the fix works
   d. Document what you changed

5. After all fixes:
   - Run all tests: pytest -v (must pass 100%)
   - Check coverage: pytest --cov=backend --cov-report=term-missing (must be ≥85%)
   - Run linting: ruff check backend/ && mypy backend/
   - Run security scan: bandit -r backend/app/
   - Verify all checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

CRITICAL FIXES REQUIRED:
[List CRITICAL issues from code review report]

HIGH FIXES REQUIRED:
[List HIGH issues from code review report]

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests while fixing
❌ Reduce test coverage
❌ Introduce new issues
❌ Leave TODO comments

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again (return to Agent 2).

Start by carefully reviewing all CRITICAL and HIGH issues, then fix them one by one.
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests still passing (100%)
- Coverage still ≥85%
- Ready for re-review

### Next Step After Fixing
**Return to Agent 2** (Code Reviewer) to re-review the code with fixes applied.

---

## Workflow Summary

```
┌──────────────────────────┐
│ 1. Launch Developer      │
│    Agent                 │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Code Implemented         │
│ Report Generated         │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ 2. Launch Code Reviewer  │
│    Agent                 │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Review Report Generated  │
│ Decision: PASS or FAIL?  │
└─────────┬────────────────┘
          │
    ┌─────┴─────┐
    │           │
    ▼           ▼
  PASS        FAIL
    │           │
    │           ▼
    │     ┌──────────────────────────┐
    │     │ 3. Launch Fixer Agent    │
    │     └─────────┬────────────────┘
    │               │
    │               ▼
    │         Fix Issues
    │               │
    │               └──────────┐
    │                          │
    ▼                          ▼
  MERGE              Return to Step 2
                     (Re-review)
```

---

## Checklist for Feature Implementation

Use this checklist to track progress:

- [ ] Step 1: Design document created (`docs/design/F0XX-Feature-Name.md`)
- [ ] Step 2: Implementation prompt created (`docs/prompts/F0XX-implementation-prompt.md`)
- [ ] Step 3: Review prompt created (`docs/prompts/F0XX-review-prompt.md`)
- [ ] Step 4: Agent launch prompts created (`docs/prompts/F0XX-agent-launch.md` - this file)
- [ ] Step 5: Launched Developer Agent
- [ ] Step 6: Implementation completed
- [ ] Step 7: Implementation report generated (`docs/reports/F0XX-implementation-report.md`)
- [ ] Step 8: Launched Code Reviewer Agent
- [ ] Step 9: Code review report generated (`docs/reports/F0XX-code-review-report.md`)
- [ ] Step 10a: If PASSED - Ready for merge ✅
- [ ] Step 10b: If FAILED - Launched Fixer Agent
- [ ] Step 11: Issues fixed, re-review completed
- [ ] Step 12: Final PASS, ready for merge ✅

---

## Notes

**Important Reminders**:
1. Always read design document COMPLETELY before starting
2. Follow TDD strictly (tests before code)
3. Check all critical verification points (DB migration, API alignment, seed data)
4. Achieve 85%+ test coverage
5. Fix all CRITICAL and HIGH issues before merging

**Success Criteria**:
✅ All tests passing
✅ Coverage ≥ 85%
✅ No CRITICAL or HIGH review issues
✅ All documentation updated
✅ Code review report shows PASS

---

**Document End**
