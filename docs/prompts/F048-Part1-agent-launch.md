# Agent Launch Prompts: F048-Part1 - Database Schema & Tier Configuration System

**Feature ID**: F048-Part1
**Design Document**: `docs/design/F048-Part1-Database-Tier-Config.md`
**Created**: 2025-11-10

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing F048-Part1.

**Workflow**:
1. Launch **Developer Agent** → Implements database schema & service → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews migration & code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement the tier configuration database schema and service layer following TDD.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing F048-Part1: Database Schema & Tier Configuration System.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F048-Part1-Database-Tier-Config.md (ALL 11 sections)
2. Implementation Prompt: docs/prompts/F048-Part1-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Database Schema: docs/db_datamodel.md

YOUR MISSION:
Implement the foundational tier configuration system for PodForger's freemium business model.

This is PART 1 of 3 for F048. You are building the DATABASE FOUNDATION:
✅ DO: Database schema, models, services, tests
❌ DON'T: API endpoints (Part 2), UI components (Part 3)

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Create Alembic migration with upgrade() and downgrade()
✅ Seed data: 4 tiers (free, starter, pro, creator) embedded in migration
✅ Update docs/db_datamodel.md (table count: 42 → 43, add tier_configurations section)
✅ Create TierConfigService with caching (1 hour TTL)
✅ Achieve 85%+ test coverage (15+ unit tests, 5+ integration tests)
✅ All tests must pass (100% pass rate)
✅ Foreign key constraint: users.tier → tier_configurations.tier
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit)

KEY DELIVERABLES:
1. Database Migration:
   - File: backend/alembic/versions/2025_11_10_*_f048_part1_tier_configurations.py
   - Creates tier_configurations table (21 columns)
   - Adds users.tier and users.tier_override_until columns
   - Creates indexes: idx_tier_configurations_tier, idx_users_tier
   - Seeds 4 tiers with correct values (see design doc Section 4.1)
   - Idempotent seed data (ON CONFLICT DO UPDATE)
   - Complete downgrade() for rollback

2. Models:
   - backend/app/models/tier_configuration.py (TierConfiguration model)
   - backend/app/models/user.py (add tier fields)

3. Service:
   - backend/app/services/tier_config_service.py (TierConfigService)
   - Methods: get_tier_config, get_all_tiers, get_tier_features, tier_has_feature, get_tier_limits
   - In-memory caching with 1 hour TTL
   - Class-level cache shared across instances

4. Tests:
   - backend/tests/unit/test_tier_config_service.py (10+ test cases)
   - backend/tests/integration/test_tier_config_integration.py (5+ test cases)
   - backend/tests/conftest.py (add fixtures: tier_configs, free_tier, pro_tier)

5. Documentation:
   - Update docs/db_datamodel.md:
     * Table count: 42 → 43
     * Add tier_configurations section
     * Update users section with tier fields

TDD WORKFLOW (MANDATORY):
1. Create feature branch: git checkout -b feature/F048-part1-tier-config
2. Write tests FIRST (RED phase):
   - Create test files
   - Write test cases from design doc Section 5.1, 5.2
   - Run tests: pytest -v (should FAIL - code doesn't exist yet)
3. Create migration (GREEN phase):
   - alembic revision -m "F048-Part1: Add tier configuration system"
   - Copy SQL from design doc Section 2.1
   - Test: alembic upgrade head (should succeed)
   - Test: alembic downgrade -1 (should succeed)
4. Create models & service (GREEN phase):
   - Copy implementations from design doc Section 8.1
   - Run tests: pytest -v (should PASS)
5. Refactor (BLUE phase):
   - Add caching, error handling, docstrings
   - Run tests: pytest -v (still PASS)
6. Verify coverage: pytest --cov=backend --cov-report=term-missing (must be ≥85%)
7. Run linting: ruff check backend/ && mypy backend/
8. Run security scan: bandit -r backend/app/services/ backend/app/models/
9. Update docs/db_datamodel.md (copy from design doc Section 2.3)
10. Commit changes:
    git add .
    git commit -m "Implement F048-Part1: Database Schema & Tier Configuration System"
11. Generate implementation report: docs/reports/F048-Part1-implementation-report.md

VERIFICATION CHECKLIST:
Before considering implementation complete, verify:
✅ Migration: alembic upgrade head (works)
✅ Migration: alembic downgrade -1 (works)
✅ Seed Data: SELECT COUNT(*) FROM tier_configurations; (returns 4)
✅ Foreign Key: INSERT INTO users (email, tier) VALUES ('test', 'invalid'); (fails with FK error)
✅ Tests: pytest backend/tests/ -k "tier" -v (100% pass)
✅ Coverage: pytest --cov (≥85%)
✅ Docs: git diff docs/db_datamodel.md (shows tier_configurations section added)

FORBIDDEN (DO NOT DO):
❌ Skip tests or write implementation first
❌ Create API endpoints (that's Part 2)
❌ Create UI components (that's Part 3)
❌ Leave TODO comments in code
❌ Hardcode tier values (must come from database)
❌ Forget to update docs/db_datamodel.md
❌ Create separate seed file (embed in migration for Part 1)

Start by reading the complete design document, then begin TDD implementation with tests first.
```

### Expected Output
- Migration created and tested (upgrade + downgrade work)
- TierConfiguration model with 21 fields
- TierConfigService with 5 methods + caching
- 20+ tests with 85%+ coverage
- docs/db_datamodel.md updated
- File created: `docs/reports/F048-Part1-implementation-report.md`
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the database migration, models, service, and tests against design document and quality standards.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing F048-Part1: Database Schema & Tier Configuration System.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F048-Part1-Database-Tier-Config.md
2. Implementation Report: docs/reports/F048-Part1-implementation-report.md
3. Review Prompt: docs/prompts/F048-Part1-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the tier configuration database schema and service implementation. Generate comprehensive code review report with PASS or FAIL decision.

This is PART 1 of 3 (database foundation). Focus on:
✅ Database migration correctness
✅ Seed data integrity
✅ Service implementation quality
✅ Test coverage and quality

REVIEW STAGES (follow in order):

Stage 1: Database Changes Verification ⚠️ CRITICAL (Primary Focus)
1.1 Alembic Migration:
    - Run: ls backend/alembic/versions/*f048_part1*.py
    - Verify migration file exists
    - Check upgrade() creates tier_configurations table (21 columns)
    - Check upgrade() adds users.tier and users.tier_override_until
    - Check upgrade() seeds 4 tiers with correct values
    - Check downgrade() is complete (not empty)

1.2 Migration Testing:
    - Run: alembic upgrade head (must succeed)
    - Run: psql -c "SELECT tier FROM tier_configurations ORDER BY sort_order;"
    - Expected: free, starter, pro, creator
    - Run: alembic downgrade -1 (must succeed)
    - Run: psql -c "\dt tier_configurations" (should not exist after rollback)
    - Run: alembic upgrade head (re-apply for tests)

1.3 Foreign Key Constraint:
    - Run: psql -c "INSERT INTO users (email, hashed_password, tier) VALUES ('test@fk', 'hash', 'invalid');"
    - Expected: FK constraint violation error
    - Verify constraint name: fk_users_tier

1.4 Seed Data Verification:
    - Run: psql -c "SELECT tier, monthly_minutes_quota, price_monthly_cents, can_publish_publicly FROM tier_configurations ORDER BY sort_order;"
    - Expected:
      free    | 30   | 0    | f
      starter | 150  | 1500 | f
      pro     | 500  | 3900 | t
      creator | 2000 | 9900 | t

1.5 Documentation Update:
    - Run: git diff docs/db_datamodel.md
    - Verify table count updated (42 → 43)
    - Verify tier_configurations section added
    - Verify users section updated with tier fields

Stage 2: API Endpoint Alignment
SKIPPED for Part 1 (no API endpoints)

Stage 3: TDD Compliance ⚠️ CRITICAL
3.1 Test Existence:
    - Run: find backend/tests -name "*tier*config*.py"
    - Expected: test_tier_config_service.py, test_tier_config_integration.py
    - Run: pytest --collect-only | grep "test_.*tier"
    - Expected: 15+ test cases

3.2 Test Execution:
    - Run: pytest backend/tests/ -k "tier" -v
    - Expected: 100% pass rate, zero failures

3.3 Test Coverage:
    - Run: pytest --cov=backend/app/services/tier_config_service --cov=backend/app/models/tier_configuration --cov-report=term-missing
    - Expected: ≥85% coverage

Stage 4: Security Review ⚠️ HIGH
4.1 SQL Injection:
    - Run: rg 'f"SELECT.*FROM' backend/app/services/tier_config_service.py
    - Expected: No matches (no string interpolation)
    - Verify SQLAlchemy ORM used

4.2 Security Scan:
    - Run: bandit -r backend/app/services/tier_config_service.py backend/app/models/tier_configuration.py
    - Expected: No HIGH or CRITICAL issues

Stage 5: Code Quality Review 📊 MEDIUM
5.1 Linting:
    - Run: ruff check backend/app/services/tier_config_service.py backend/app/models/tier_configuration.py
    - Run: mypy backend/app/services/tier_config_service.py backend/app/models/tier_configuration.py
    - Expected: No errors

5.2 Model Implementation:
    - Verify TierConfiguration has all 21 fields
    - Verify User model has tier and tier_override_until fields

5.3 Service Implementation:
    - Verify TierConfigService has all methods:
      * get_tier_config()
      * get_all_tiers()
      * get_tier_features()
      * tier_has_feature()
      * get_tier_limits()
    - Verify caching implemented (class-level dict)
    - Verify async/await used

Stage 6: Performance Review 📊 MEDIUM
6.1 Caching:
    - Verify cache implemented with 1 hour TTL
    - Verify clear_cache() method exists

6.2 Indexes:
    - Run: psql -c "\d tier_configurations" | grep "Indexes"
    - Expected: idx_tier_configurations_tier
    - Run: psql -c "\d users" | grep "idx_users_tier"
    - Expected: idx_users_tier

SEVERITY LEVELS:
🔴 CRITICAL: Migration fails, seed data wrong, FK missing, tests fail → MUST FIX
🟠 HIGH: Docs not updated, coverage <85%, missing tests → SHOULD FIX
🟡 MEDIUM: Code style, missing docstrings → CAN DEFER
⚪ LOW: Suggestions only → NICE TO HAVE

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL issues + Zero HIGH issues + Coverage ≥85%
❌ FAIL: Any CRITICAL issue OR coverage <85% OR tests failing

DELIVERABLES:
Generate code review report at: docs/reports/F048-Part1-code-review-report.md

The report must include:
- Stage 1 (Database): PASS/FAIL with all findings
- Stage 3 (TDD): PASS/FAIL with coverage percentage
- Stage 4 (Security): PASS/FAIL with scan results
- Stage 5 (Code Quality): PASS/FAIL with linting results
- Stage 6 (Performance): PASS/FAIL with caching verification
- Final decision: PASS or FAIL
- If PASS: Approve for Part 2
- If FAIL: List all critical issues to fix

Start by reading the design document and implementation report, then systematically review each stage.
```

### Expected Output
- File created: `docs/reports/F048-Part1-code-review-report.md`
- Decision: PASS or FAIL
- If PASS: F048-Part1 complete, ready for Part 2
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for F048-Part1.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F048-Part1-Database-Tier-Config.md
2. Implementation Report: docs/reports/F048-Part1-implementation-report.md
3. Code Review Report: docs/reports/F048-Part1-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for F048-Part1 has FAILED. The code review report contains CRITICAL and/or HIGH severity issues that MUST be fixed.

YOUR MISSION:
Fix all CRITICAL and HIGH issues identified in the code review report while maintaining test coverage and code quality.

COMMON ISSUES AND FIXES:

Issue: Migration doesn't work
Fix:
- Review migration SQL syntax
- Test: alembic upgrade head
- Ensure foreign key created after seed data
- Ensure idempotent seed (ON CONFLICT DO UPDATE)

Issue: Seed data incorrect
Fix:
- Compare actual vs expected values (design doc Section 4.1)
- Update INSERT VALUES to match exactly
- Test: SELECT * FROM tier_configurations;

Issue: Foreign key missing
Fix:
- Add: ALTER TABLE users ADD CONSTRAINT fk_users_tier FOREIGN KEY (tier) REFERENCES tier_configurations(tier);
- Test: Try inserting invalid tier (should fail)

Issue: Tests failing
Fix:
- Run: pytest -v -s (see detailed errors)
- Fix test database schema
- Ensure tier_configurations seeded in test DB
- Update conftest.py fixtures

Issue: Coverage <85%
Fix:
- Run: pytest --cov --cov-report=html
- Open: htmlcov/index.html
- Add tests for uncovered lines
- Focus on error handling, edge cases

Issue: Documentation not updated
Fix:
- Open: docs/db_datamodel.md
- Update table count in header
- Add tier_configurations section (copy from design doc Section 2.3)
- Update users section with new fields

WORKFLOW:
1. Read code review report completely
2. List all CRITICAL issues (priority 1)
3. List all HIGH issues (priority 2)
4. For each issue:
   a. Understand the problem
   b. Apply fix from design doc or common fixes above
   c. Test the fix
   d. Verify tests still pass
5. Re-run ALL verification commands from review
6. Update implementation report with fixes applied
7. Signal ready for re-review

VERIFICATION AFTER FIXES:
✅ alembic upgrade head (works)
✅ alembic downgrade -1 (works)
✅ SELECT COUNT(*) FROM tier_configurations; (returns 4)
✅ Foreign key blocks invalid tier
✅ pytest -v (100% pass)
✅ pytest --cov (≥85%)
✅ git diff docs/db_datamodel.md (shows updates)
✅ ruff check && mypy (clean)
✅ bandit scan (clean)

After all fixes applied and verified, update implementation report and signal ready for re-review.
```

### Expected Output
- All CRITICAL and HIGH issues fixed
- Implementation report updated with fixes
- Ready for re-review (return to Agent 2)

---

## Workflow Summary

```
┌─────────────────────────────────────┐
│ Agent 1: Developer                  │
│ - Implement database schema         │
│ - Create TierConfigService          │
│ - Write 20+ tests (TDD)             │
│ - Generate implementation report    │
└─────────────────┬───────────────────┘
                  │
                  ▼
┌─────────────────────────────────────┐
│ Agent 2: Code Reviewer              │
│ - Review migration (Stage 1)        │
│ - Review tests (Stage 3)            │
│ - Review security (Stage 4)         │
│ - Generate review report: PASS/FAIL │
└─────────────────┬───────────────────┘
                  │
        ┌─────────┴─────────┐
        │                   │
        ▼                   ▼
    ┌────────┐         ┌────────┐
    │  PASS  │         │  FAIL  │
    └───┬────┘         └───┬────┘
        │                   │
        │                   ▼
        │         ┌─────────────────────────┐
        │         │ Agent 3: Fixer          │
        │         │ - Fix critical issues   │
        │         │ - Update report         │
        │         └─────────┬───────────────┘
        │                   │
        │                   │ (Return to Agent 2)
        │                   │
        ▼                   ▼
    ┌─────────────────────────────────────┐
    │ F048-Part1 COMPLETE                 │
    │ Ready for Part 2: Backend Gating    │
    └─────────────────────────────────────┘
```

---

**Document End**
