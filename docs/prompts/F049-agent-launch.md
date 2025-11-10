# Agent Launch Prompts: F049 - Usage Tracking and Quota Enforcement

**Feature ID**: F049
**Design Document**: `docs/design/DD-F049-Usage-Tracking-Quota.md`
**Created**: 2025-11-10

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing feature F049.

**Workflow**:
1. Launch **Developer Agent** → Implements feature → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement F049 Usage Tracking and Quota Enforcement following TDD (Test-Driven Development) and PodForger coding guidelines.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F049: Usage Tracking and Quota Enforcement.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F049-Usage-Tracking-Quota.md
2. Implementation Prompt: docs/prompts/F049-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Implement comprehensive usage tracking and tier-based quota enforcement for PodForger following strict Test-Driven Development (TDD):
- Write tests FIRST (RED phase)
- Write minimal code to pass (GREEN phase)
- Refactor for quality (BLUE phase)

FEATURE SUMMARY:
Track user's podcast generation usage (minutes generated per month) and enforce tier-based quota limits to prevent abuse and manage costs.

KEY DELIVERABLES:
1. Database: 2 new tables (user_tiers, usage_tracking), migration, seed data (3 tiers)
2. Services: UsageService (8 methods), QuotaService (2 methods)
3. API: 6 endpoints (usage tracking + quota enforcement)
4. Tests: 38+ tests (unit + integration)
5. Docs: db_datamodel.md, api-design.md updated
6. Report: F049-implementation-report.md

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Database:
   - Create Alembic migration (upgrade + downgrade)
   - Create user_tiers table (12 fields, 5 indexes, 4 constraints)
   - Create usage_tracking table (10 fields, 7 indexes, 3 FKs)
   - Modify users table (add tier_id, billing_cycle_day, quota_reset_date)
   - Create SQL functions (get_billing_month, get_next_billing_month)
   - Update docs/db_datamodel.md (+2 tables, update table count)
   - Create seed data (3 tiers: Free 30min, Pro 300min, Enterprise 3000min)

✅ API:
   - Create 6 endpoints:
     * GET /api/v1/usage/current
     * GET /api/v1/usage/history
     * POST /api/v1/usage/check-quota
     * POST /api/v1/usage/record
     * GET /api/v1/admin/usage/summary
     * GET /api/v1/tiers
   - Update docs/api-design.md (document all 6 endpoints)
   - Ensure URLs match design doc EXACTLY

✅ Tests:
   - Achieve 85%+ test coverage
   - All tests must pass (100% pass rate)
   - Write 38+ tests:
     * 18 unit tests (services)
     * 12 unit tests (API)
     * 5 integration tests
     * 3 quota enforcement tests

✅ Security:
   - No linting errors (ruff, mypy)
   - No security issues (bandit)
   - Authentication on all user endpoints
   - Authorization (users see only own data, admin-only endpoints protected)

✅ Performance:
   - Quota check < 100ms (p95)
   - Create index: idx_usage_user_billing_month (CRITICAL for performance)

WORKFLOW:
1. Create feature branch: git checkout -b feature/F049-usage-tracking-quota
2. Create database models (UserTier, UsageTracking) - TDD
3. Create Alembic migration (upgrade + downgrade SQL from design doc Section 2.1)
4. Test migration (upgrade, downgrade, upgrade again)
5. Create seed data (F049_usage_tiers_seed.sql from design doc Section 4.1)
6. Test seed data (run twice to verify idempotency)
7. Create Pydantic schemas (7 schemas from design doc Section 3.1)
8. Create services (UsageService, QuotaService) - TDD
9. Create API endpoints (6 endpoints from design doc Section 8.1) - TDD
10. Integrate quota check into episode generation (design doc Section 8.2)
11. Update docs (db_datamodel.md, api-design.md)
12. Verify coverage (pytest --cov >= 85%)
13. Run linting (ruff check, mypy)
14. Run security scan (bandit -r backend/app/)
15. Manual testing (test all 6 endpoints with curl)
16. Commit code with descriptive message
17. Generate implementation report (docs/reports/F049-implementation-report.md)

TDD EXAMPLE:
# RED Phase - Write test first
def test_get_current_usage_calculates_correctly():
    user = create_test_user(tier_id=1)  # Free tier: 30 min
    create_usage(user.user_id, 15.5)
    create_usage(user.user_id, 10.0)

    result = usage_service.get_current_usage(user.user_id)

    assert result["usedMinutes"] == 25.5  # Test FAILS - service doesn't exist

# GREEN Phase - Minimal implementation
class UsageService:
    async def get_current_usage(self, user_id: int):
        return {"usedMinutes": 25.5}  # Test PASSES

# REFACTOR Phase - Real implementation
class UsageService:
    async def get_current_usage(self, user_id: int):
        # Real DB query, calculation logic
        # Test still PASSES

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Hardcode values that should be config
❌ Commit broken code
❌ Create endpoints without documenting in docs/api-design.md
❌ Use string interpolation in SQL (SQL injection risk)

DELIVERABLES:
- Working code with 85%+ test coverage
- All tests passing
- Database migration + seed data
- Updated documentation
- Implementation report (docs/reports/F049-implementation-report.md)

Start by reading the design document completely, then begin TDD implementation following the workflow above.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F049-implementation-report.md`
- All tests passing (85%+ coverage)
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F049: Usage Tracking and Quota Enforcement.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F049-Usage-Tracking-Quota.md
2. Implementation Report: docs/reports/F049-implementation-report.md
3. Review Prompt: docs/prompts/F049-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented code against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):

1. Database Changes Verification ⚠️ CRITICAL
   Commands:
   - Check migration exists: ls backend/alembic/versions/*f049*.py
   - Test upgrade: cd backend && alembic upgrade head
   - Test downgrade: alembic downgrade -1
   - Verify tables: psql -d podforger -c "\d user_tiers usage_tracking"
   - Verify indexes: psql -d podforger -c "\di" | grep idx_usage
   - Test seed data: psql -d podforger < database/seed/F049_usage_tiers_seed.sql
   - Verify docs: git diff docs/db_datamodel.md

   Critical Checks:
   - [ ] Migration creates user_tiers (12 fields)
   - [ ] Migration creates usage_tracking (10 fields)
   - [ ] Migration adds tier_id to users table
   - [ ] All 9 indexes created (especially idx_usage_user_billing_month)
   - [ ] SQL functions created (get_billing_month, get_next_billing_month)
   - [ ] Downgrade function complete (not just pass)
   - [ ] Seed data creates 3 tiers (Free, Pro, Enterprise)
   - [ ] docs/db_datamodel.md updated (+2 tables)

2. API Endpoint Alignment ⚠️ CRITICAL
   Commands:
   - Find endpoints: cd backend && rg "@router\.(get|post)" app/api/v1/usage.py app/api/v1/tiers.py
   - Count endpoints: Should be 6 total (5 in usage.py, 1 in tiers.py)
   - Verify docs: git diff docs/api-design.md

   Critical Checks:
   - [ ] All 6 endpoints exist with correct URLs
   - [ ] GET /api/v1/usage/current
   - [ ] GET /api/v1/usage/history
   - [ ] POST /api/v1/usage/check-quota
   - [ ] POST /api/v1/usage/record
   - [ ] GET /api/v1/admin/usage/summary
   - [ ] GET /api/v1/tiers
   - [ ] docs/api-design.md documents all 6 endpoints
   - [ ] Request/response schemas match design doc

3. TDD Compliance ⚠️ CRITICAL
   Commands:
   - Run tests: cd backend && pytest -v
   - Check coverage: pytest --cov=backend --cov-report=term-missing --cov-report=html
   - View coverage: pytest --cov=backend --cov-report=term | grep "TOTAL"

   Critical Checks:
   - [ ] All tests pass (100% pass rate)
   - [ ] Test coverage >= 85% (REQUIRED)
   - [ ] usage_service.py coverage >= 85%
   - [ ] quota_service.py coverage >= 85%
   - [ ] usage.py (API) coverage >= 85%
   - [ ] At least 30 test cases exist
   - [ ] Tests cover: happy path, error cases, edge cases, authentication

4. Security Review ⚠️ HIGH
   Commands:
   - Run Bandit: cd backend && bandit -r app/services/usage_service.py app/api/v1/usage.py -ll
   - Check SQL injection: rg "f\".*SELECT" app/services/usage_service.py (should find NONE)
   - Check auth: rg "Depends\(get_current_user\)" app/api/v1/usage.py
   - Check authorization: rg "current_user.role" app/api/v1/usage.py

   Critical Checks:
   - [ ] Bandit scan: No CRITICAL or HIGH issues
   - [ ] No SQL injection (no f-strings in queries)
   - [ ] Authentication on all protected endpoints
   - [ ] Authorization enforced (users see only own data, admin-only endpoints)
   - [ ] No hardcoded secrets

5. Code Quality Review 📊 MEDIUM
   Commands:
   - Run linting: cd backend && ruff check app/services/usage_service.py app/api/v1/usage.py
   - Run type checking: mypy app/services/usage_service.py app/api/v1/usage.py

   Checks:
   - [ ] Ruff check passes (no errors)
   - [ ] MyPy check passes (no errors)
   - [ ] Type hints present on all functions
   - [ ] Docstrings present (Google style)
   - [ ] Functions < 80 lines

6. Performance Review 📊 MEDIUM
   Commands:
   - Check indexes: psql -d podforger -c "\d usage_tracking" | grep idx
   - Test query: psql -d podforger -c "EXPLAIN ANALYZE SELECT SUM(duration_minutes) FROM usage_tracking WHERE user_id=123 AND billing_month='2025-11-01';"

   Checks:
   - [ ] idx_usage_user_billing_month index exists (CRITICAL for < 100ms quota check)
   - [ ] Query uses Index Scan (not Seq Scan)
   - [ ] Query execution < 50ms
   - [ ] Pagination implemented for usage history

SEVERITY LEVELS:
🔴 CRITICAL: Security, data loss, missing migration, API mismatch, test coverage < 85% → MUST FIX
🟠 HIGH: Missing docs, seed data, auth bypass, performance issues → SHOULD FIX
🟡 MEDIUM: Code style, edge cases, optimization → CAN DEFER
⚪ LOW: Suggestions only → NICE TO HAVE

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues + Test coverage >= 85% + All tests passing
❌ FAIL: Any CRITICAL or unresolved HIGH issues OR Test coverage < 85% OR Tests failing

DELIVERABLES:
Generate code review report at: docs/reports/F049-code-review-report.md

The report must include:
- Executive summary (PASS/FAIL decision)
- Review summary (all 6 stages with results)
- Issues found (categorized by severity)
- Issue details (description, location, fix recommendation)
- Test coverage percentage (overall + per-file)
- Verification commands used
- Security scan results
- Performance analysis
- Next steps (merge if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review through all 6 stages.
```

### Expected Output
- File created: `docs/reports/F049-code-review-report.md`
- Decision: PASS or FAIL
- If PASS: Code ready for merge ✅
- If FAIL: Launch Fixer Agent (see below) 🔧

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F049: Usage Tracking and Quota Enforcement.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F049-Usage-Tracking-Quota.md
2. Implementation Report: docs/reports/F049-implementation-report.md
3. Code Review Report: docs/reports/F049-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for feature F049 has FAILED. The code review report contains a list of CRITICAL and HIGH severity issues that MUST be fixed before the code can be merged.

YOUR MISSION:
Fix all CRITICAL and HIGH issues identified in the code review report while maintaining test coverage and code quality.

WORKFLOW:
1. Read the code review report completely
2. Identify all CRITICAL issues (🔴)
3. Identify all HIGH issues (🟠)
4. For each issue:
   a. Understand what's wrong
   b. Determine the fix (refer to design doc if needed)
   c. Fix the issue following TDD (write test if needed, then fix)
   d. Verify the fix works (run tests)
   e. Document what you changed

5. After all fixes:
   - Run all tests: pytest -v (must pass 100%)
   - Check coverage: pytest --cov=backend --cov-report=term-missing (must be >= 85%)
   - Run linting: ruff check backend/ && mypy backend/
   - Run security scan: bandit -r backend/app/
   - Test migration: alembic upgrade head && alembic downgrade -1 && alembic upgrade head
   - Verify all checklists now pass

6. Commit fixes with descriptive message:
   git add .
   git commit -m "Fix F049 code review issues

   Resolved CRITICAL issues:
   - [List critical issues fixed]

   Resolved HIGH issues:
   - [List high issues fixed]

   All tests passing: 100%
   Test coverage: XX%
   Linting: Clean
   Security scan: Clean"

7. Update implementation report with fixes made:
   - Add "Code Review Fixes" section
   - List all issues fixed
   - Document any implementation changes

COMMON CRITICAL ISSUES AND FIXES:

Issue: Migration downgrade() is empty
Fix: Implement complete downgrade() function in reverse order of upgrade()

Issue: Missing index idx_usage_user_billing_month
Fix: Add CREATE INDEX statement to migration upgrade()

Issue: Test coverage < 85%
Fix: Add missing test cases for uncovered lines (run pytest --cov-report=term-missing to find them)

Issue: SQL injection risk (f-string in query)
Fix: Use SQLAlchemy ORM or parameterized queries

Issue: Missing authentication on endpoint
Fix: Add Depends(get_current_user) to endpoint parameters

Issue: Missing authorization check
Fix: Add if current_user.user_id != user_id and current_user.role != "admin": raise HTTPException(403)

Issue: API endpoint not documented
Fix: Add endpoint documentation to docs/api-design.md (copy from design doc Section 3.3)

Issue: db_datamodel.md not updated
Fix: Add table documentation (copy from design doc Section 2.3)

EXAMPLE FIX WORKFLOW:

CRITICAL Issue: "Missing index idx_usage_user_billing_month"

1. Understand: This index is CRITICAL for quota check performance (< 100ms target)
2. Fix: Edit migration file, add to upgrade():
   CREATE INDEX idx_usage_user_billing_month ON usage_tracking(user_id, billing_month);
3. Add to downgrade():
   DROP INDEX IF EXISTS idx_usage_user_billing_month;
4. Test: alembic upgrade head && psql -d podforger -c "\di" | grep idx_usage_user_billing_month
5. Verify: Should see index listed
6. Document: Added index for performance

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests while fixing
❌ Reduce test coverage (must stay >= 85%)
❌ Introduce new issues
❌ Leave TODO comments
❌ Commit without testing

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again (return to Agent 2).

Use this prompt:
"You are an AI Code Reviewer Agent. Review feature F049 after fixes have been applied. Previous review FAILED - verify all CRITICAL and HIGH issues are now resolved. Follow the review process in docs/prompts/F049-review-prompt.md"

Start by carefully reviewing all CRITICAL and HIGH issues in the code review report, then fix them one by one with TDD discipline.
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests still passing (100%)
- Coverage still >= 85%
- Implementation report updated with fixes
- Ready for re-review

### Next Step After Fixing
**Return to Agent 2** (Code Reviewer) to re-review the code with fixes applied.

Re-run the Code Reviewer Agent prompt with this addition:
```
NOTE: This is a RE-REVIEW after fixes. Previous review FAILED.
Verify all CRITICAL and HIGH issues from previous report are now resolved.
```

---

## Workflow Summary

```
┌────────────────────────────────┐
│ 1. Launch Developer Agent      │
│    Implements F049             │
└──────────┬─────────────────────┘
           │
           ▼
┌────────────────────────────────┐
│ Code Implemented               │
│ Report: F049-implementation-   │
│         report.md              │
└──────────┬─────────────────────┘
           │
           ▼
┌────────────────────────────────┐
│ 2. Launch Code Reviewer Agent  │
│    Reviews Implementation      │
└──────────┬─────────────────────┘
           │
           ▼
┌────────────────────────────────┐
│ Review Report Generated        │
│ Report: F049-code-review-      │
│         report.md              │
│ Decision: PASS or FAIL?        │
└──────────┬─────────────────────┘
           │
    ┌──────┴──────┐
    │             │
    ▼             ▼
  PASS          FAIL
    │             │
    │             ▼
    │      ┌────────────────────────────────┐
    │      │ 3. Launch Fixer Agent          │
    │      │    Fixes CRITICAL + HIGH Issues│
    │      └──────────┬─────────────────────┘
    │                 │
    │                 ▼
    │           Fix Issues
    │                 │
    │                 └──────────┐
    │                            │
    ▼                            ▼
  MERGE              Return to Step 2
                     (Re-review)
```

---

## Checklist for Feature Implementation

Use this checklist to track progress:

### Phase 1: Documentation
- [ ] Step 1: Design document created (`docs/design/DD-F049-Usage-Tracking-Quota.md`) ✅
- [ ] Step 2: Implementation prompt created (`docs/prompts/F049-implementation-prompt.md`) ✅
- [ ] Step 3: Review prompt created (`docs/prompts/F049-review-prompt.md`) ✅
- [ ] Step 4: Agent launch prompts created (`docs/prompts/F049-agent-launch.md` - this file) ✅

### Phase 2: Implementation
- [ ] Step 5: Launched Developer Agent
- [ ] Step 6: Implementation completed
- [ ] Step 7: Implementation report generated (`docs/reports/F049-implementation-report.md`)
  - [ ] All files created/modified documented
  - [ ] Database changes documented
  - [ ] API endpoints documented
  - [ ] Test coverage documented (>= 85%)
  - [ ] Any blockers documented

### Phase 3: Review
- [ ] Step 8: Launched Code Reviewer Agent
- [ ] Step 9: Code review report generated (`docs/reports/F049-code-review-report.md`)
  - [ ] All 6 review stages completed
  - [ ] Issues categorized by severity
  - [ ] PASS/FAIL decision made

### Phase 4: Resolution (if FAIL)
- [ ] Step 10a: If PASSED - Ready for merge ✅
- [ ] Step 10b: If FAILED - Launched Fixer Agent
  - [ ] All CRITICAL issues fixed
  - [ ] All HIGH issues fixed
  - [ ] Tests still passing (100%)
  - [ ] Coverage still >= 85%
- [ ] Step 11: Issues fixed, re-review completed
- [ ] Step 12: Final PASS, ready for merge ✅

### Phase 5: Deployment
- [ ] Step 13: PR created and reviewed by human
- [ ] Step 14: Merged to main branch
- [ ] Step 15: Deployed to staging
- [ ] Step 16: Smoke tests passed in staging
- [ ] Step 17: Deployed to production
- [ ] Step 18: Production monitoring (quota check latency, DB query times, quota exceeded rate)

---

## Quick Reference

### Key Files Created
1. `docs/design/DD-F049-Usage-Tracking-Quota.md` (Design doc - 2659 lines)
2. `docs/prompts/F049-implementation-prompt.md` (Implementation instructions)
3. `docs/prompts/F049-review-prompt.md` (Review instructions)
4. `docs/prompts/F049-agent-launch.md` (This file - agent prompts)

### Key Deliverables Expected
1. Database: 2 tables, migration, seed data (3 tiers)
2. Services: UsageService (8 methods), QuotaService (2 methods)
3. API: 6 endpoints
4. Tests: 38+ tests (85%+ coverage)
5. Docs: db_datamodel.md, api-design.md updated
6. Reports: implementation-report.md, code-review-report.md

### Critical Success Factors
✅ Database migration works (upgrade + downgrade)
✅ All 9 indexes created (especially idx_usage_user_billing_month)
✅ Seed data creates 3 tiers (Free, Pro, Enterprise)
✅ 6 API endpoints with exact URLs matching design doc
✅ Test coverage >= 85%
✅ All tests passing (100%)
✅ No security issues (bandit clean)
✅ Performance: quota check < 100ms

---

## Notes

**Important Reminders**:
1. Always read design document COMPLETELY before starting
2. Follow TDD strictly (tests before code, RED-GREEN-REFACTOR)
3. Check all critical verification points (DB migration, API alignment, seed data)
4. Achieve 85%+ test coverage
5. Fix all CRITICAL and HIGH issues before merging
6. Document everything in implementation report

**Success Criteria**:
✅ All tests passing
✅ Coverage >= 85%
✅ No CRITICAL or HIGH review issues
✅ All documentation updated
✅ Code review report shows PASS

**Estimated Timeline**:
- Developer Agent: 4-6 hours (implementation)
- Code Reviewer Agent: 1-2 hours (review)
- Fixer Agent (if needed): 1-2 hours (fixes)
- Total: ~6-10 hours

---

**Document End**
