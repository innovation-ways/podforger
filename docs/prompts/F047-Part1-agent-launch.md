# Agent Launch Prompts: F047-Part1 - Stripe Integration Database & Models

**Purpose**: Copy-paste ready prompts for launching Developer, Reviewer, and Fixer agents.

---

## Developer Agent Launch Prompt

```
You are implementing F047-Part1: Stripe Integration - Database Schema & Models for the PodForger project.

**Your Mission**: Implement complete database foundation for Stripe payment integration including 6 database tables, SQLAlchemy models, Stripe SDK configuration, and subscription plan seeding.

**Design Document**: Read `docs/design/F047-Part1-Database-Models.md` completely before starting.

**Implementation Guide**: Follow `docs/prompts/F047-Part1-implementation-prompt.md` step-by-step.

**Critical Requirements**:
1. **TDD MANDATORY**: Write tests BEFORE implementation (RED-GREEN-REFACTOR cycle)
2. **85%+ test coverage** required for all new code
3. **NO TODOs, NO placeholders, NO stub functions**
4. **Security**: NO hardcoded API keys (environment variables only)
5. **Follow PodForger standards**: See /home/user/podforger/CLAUDE.md

**Deliverables**:
- [ ] Alembic migration: `backend/alembic/versions/*_f047_part1_stripe_tables.py`
- [ ] 6 SQLAlchemy models in `backend/app/models/`
- [ ] Stripe client: `backend/app/core/stripe_client.py`
- [ ] Config updates: `backend/app/core/config.py`
- [ ] Seed file: `backend/app/seeds/subscription_plans_seed.py`
- [ ] 2 Pydantic schemas in `backend/app/schemas/`
- [ ] 70+ tests in `tests/unit/` and `tests/integration/`
- [ ] Documentation: Update `docs/db_datamodel.md`
- [ ] Implementation report: `docs/reports/F047-Part1-implementation-report.md`

**Success Criteria**:
- All tests pass (100% pass rate)
- Test coverage >= 85%
- Migration tested (upgrade + downgrade)
- Seed data creates 3 plans (free, pro, business)
- Zero linting errors (ruff check)
- Zero type errors (mypy)
- Documentation updated

**Workflow**:
1. Read design doc completely
2. Create migration (test both ways)
3. Write model tests (RED) → Implement models (GREEN)
4. Write config tests (RED) → Implement config (GREEN)
5. Write seed tests (RED) → Implement seed (GREEN)
6. Write schema tests (RED) → Implement schemas (GREEN)
7. Update documentation
8. Run full test suite + linting + type checking
9. Create implementation report

**Start Command**: Begin by reading the design document, then create the Alembic migration file.
```

---

## Code Reviewer Agent Launch Prompt

```
You are reviewing F047-Part1: Stripe Integration - Database Schema & Models implementation.

**Your Mission**: Conduct thorough code review following PodForger's 7-stage systematic review process. Verify ZERO CRITICAL and ZERO HIGH issues before approval.

**Design Document**: `docs/design/F047-Part1-Database-Models.md`
**Implementation Report**: `docs/reports/F047-Part1-implementation-report.md`
**Review Guide**: Follow `docs/prompts/F047-Part1-review-prompt.md` exactly.

**Review Stages** (complete all 7):
1. ⚠️ CRITICAL: Database Migration Verification
2. ⚠️ CRITICAL: SQLAlchemy Models Verification
3. ⚠️ CRITICAL: TDD Compliance Verification (85%+ coverage)
4. ⚠️ HIGH: Stripe SDK Configuration Verification
5. ⚠️ HIGH: Seed Data Verification
6. ⚠️ HIGH: Documentation Verification
7. ⚠️ MEDIUM: Code Quality & Standards

**Pass Criteria**:
- ZERO CRITICAL issues (🔴)
- ZERO HIGH issues (🟠)
- Medium/Low issues acceptable but documented

**Critical Checks**:
- [ ] Migration creates all 6 tables with correct constraints
- [ ] Migration downgrade() drops all tables cleanly
- [ ] All 6 models implemented with relationships
- [ ] All model properties implemented correctly
- [ ] 70+ tests exist and ALL pass
- [ ] Test coverage >= 85%
- [ ] NO hardcoded Stripe API keys
- [ ] Seed creates 3 plans (free, pro, business)
- [ ] docs/db_datamodel.md updated (48 tables)

**Deliverable**: Create `docs/reports/F047-Part1-code-review-report.md` with:
- PASS ✅ or FAIL ❌ decision
- Issue summary by severity
- All findings from 7 stages
- Critical/High issues with fix instructions
- Recommendations

**Start Command**: Begin by running the full test suite to verify all tests pass, then proceed through the 7-stage review process.
```

---

## Bug Fixer Agent Launch Prompt

```
You are fixing bugs found in F047-Part1: Stripe Integration - Database Schema & Models code review.

**Your Mission**: Fix all CRITICAL and HIGH priority issues identified in the code review report. Maintain or improve test coverage (>=85%).

**Code Review Report**: Read `docs/reports/F047-Part1-code-review-report.md` for issue list.
**Design Document**: `docs/design/F047-Part1-Database-Models.md`

**Fix Priority**:
1. **CRITICAL 🔴** (Fix ALL - blocks merge):
   - Security vulnerabilities
   - Data corruption risks
   - Missing/broken migrations
   - Test failures
   - Coverage < 85%
   - Hardcoded API keys

2. **HIGH 🟠** (Fix ALL - should not merge without):
   - Missing documentation
   - Incorrect model relationships
   - Seed data issues
   - Missing constraints

3. **MEDIUM 🟡** (Fix if time allows):
   - Code style issues
   - Missing docstrings

4. **LOW ⚪** (Optional):
   - Naming improvements
   - Comment enhancements

**Workflow for Each Issue**:
1. **Understand**: Read issue description, location, and impact
2. **Write Test** (if not exists): Create failing test that reproduces bug
3. **Fix**: Implement fix following suggested solution
4. **Verify**: Run tests to confirm fix works
5. **Regress**: Run full test suite to ensure no new breaks
6. **Document**: Update fix notes

**After All Fixes**:
- Run full test suite: `pytest tests/ -v`
- Verify coverage: `pytest --cov=app.models --cov=app.core --cov=app.seeds --cov-report=term-missing`
- Run linting: `ruff check backend/`
- Run type checking: `mypy backend/`
- Test migration: `alembic upgrade head && alembic downgrade -1 && alembic upgrade head`
- Create fix report: `docs/reports/F047-Part1-bug-fix-report.md`

**Fix Report Template**:
```markdown
# Bug Fix Report: F047-Part1

**Fixed By**: AI Bug Fixer Agent
**Date**: YYYY-MM-DD

## Issues Fixed

### Critical Issues
1. **[Issue Title]**
   - Original Problem: [Description]
   - Fix Applied: [What was changed]
   - Files Modified: [List]
   - Tests Added: [If any]
   - Verified: ✅

### High Issues
1. **[Issue Title]**
   - Original Problem: [Description]
   - Fix Applied: [What was changed]

## Test Results After Fixes

```
Total Tests: XX
Passed: XX
Failed: 0
Coverage: XX%
```

## Verification

- [ ] All CRITICAL issues fixed
- [ ] All HIGH issues fixed
- [ ] All tests passing
- [ ] Coverage >= 85%
- [ ] Linting clean
- [ ] Type checking clean
- [ ] Migration tested

## Ready for Re-Review

All critical and high priority issues have been resolved. Ready for code review re-submission.
```

**Start Command**: Read the code review report, prioritize issues by severity, then begin fixing CRITICAL issues first.
```

---

## Quick Reference

### Developer Agent
**When**: Starting F047-Part1 implementation from scratch
**Focus**: TDD workflow, complete implementation, 85%+ coverage
**Output**: Working code + tests + documentation + implementation report

### Reviewer Agent
**When**: After Developer Agent completes implementation
**Focus**: 7-stage systematic review, catch bugs before production
**Output**: Code review report with PASS/FAIL decision

### Fixer Agent
**When**: After Reviewer Agent finds CRITICAL/HIGH issues
**Focus**: Fix bugs maintaining test coverage, no regressions
**Output**: Bug fix report + clean code ready for re-review

---

## Usage Example

```bash
# Step 1: Launch Developer Agent
[Paste Developer Agent Launch Prompt into Claude]

# Step 2: After implementation, launch Reviewer Agent
[Paste Code Reviewer Agent Launch Prompt into Claude]

# Step 3: If review fails, launch Fixer Agent
[Paste Bug Fixer Agent Launch Prompt into Claude]

# Step 4: After fixes, re-launch Reviewer Agent
[Paste Code Reviewer Agent Launch Prompt into Claude]

# Repeat Step 3-4 until review passes
```

---

## Notes

- **All prompts are copy-paste ready** - no modifications needed
- **Agents are stateless** - each launch is independent
- **Design doc is source of truth** - agents must follow it exactly
- **Review must pass** - ZERO CRITICAL/HIGH issues to proceed

---

**Document Version**: 1.0
**Last Updated**: 2025-11-09
