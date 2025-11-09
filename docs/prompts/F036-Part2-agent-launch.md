# Agent Launch Prompts: F036-Part2 - RSS Feed Generation Service & API Endpoints

**Feature ID**: F036-Part2
**Design Document**: `docs/design/F036-Part2-RSS-Generation-API.md`
**Created**: 2025-11-09

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing feature F036-Part2.

**Workflow**:
1. Launch **Developer Agent** → Implements feature → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement the RSS Feed Generation Service & API Endpoints following TDD (Test-Driven Development) and PodForger coding guidelines.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F036-Part2.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F036-Part2-RSS-Generation-API.md
2. Implementation Prompt: docs/prompts/F036-Part2-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. API Design Reference: docs/api-design.md
6. Part 1 Design: docs/design/F036-Part1-Database-RSS-Metadata.md

YOUR MISSION:
Implement the RSS Feed Generation Service & API Endpoints described in the design document following strict Test-Driven Development (TDD):
- Write tests FIRST (RED phase)
- Write minimal code to pass (GREEN phase)
- Refactor for quality (BLUE phase)

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Create RSSFeedGenerationService (RSS 2.0 XML generation)
✅ Create 4 API endpoints (1 public, 3 authenticated)
✅ Update docs/api-design.md (add all 4 endpoints with examples)
✅ XML escaping for all user input (use ElementTree)
✅ ETag-based conditional GET (304 Not Modified)
✅ Feed validation against RSS 2.0 and Apple Podcasts requirements
✅ Authorization checks on authenticated endpoints
✅ Achieve 85%+ test coverage (53+ tests total)
✅ All tests must pass (100% pass rate)
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit)

WORKFLOW:
1. Create feature branch: git checkout -b feature/F036-part2-rss-generation-api
2. Write service tests (RED phase) - tests should FAIL initially
3. Create RSSFeedGenerationService (GREEN phase) - tests now PASS
4. Write API endpoint tests (RED phase) - tests should FAIL
5. Create API endpoints (GREEN phase) - tests now PASS
6. Write integration tests
7. Refactor (BLUE phase) - tests still PASS
8. Verify coverage: pytest --cov=backend --cov-report=term-missing (must be ≥85%)
9. Run linting: ruff check backend/ && mypy backend/
10. Run security scan: bandit -r backend/app/
11. Update docs/api-design.md (add 4 new endpoints)
12. Manual testing (RSS feed validation, ETag caching)
13. Commit changes with descriptive message
14. Generate implementation report: docs/reports/F036-Part2-implementation-report.md

DELIVERABLES:
- Working code with 85%+ test coverage (53+ tests)
- All tests passing (100% pass rate)
- 4 API endpoints working correctly
- Valid RSS 2.0 XML with iTunes namespace
- ETag caching working (304 responses)
- Updated docs/api-design.md
- Implementation report

API ENDPOINTS TO CREATE:
1. GET /api/v1/public/podcasts/{podcast_id}/feed
   - Public (no authentication)
   - Returns RSS 2.0 XML
   - Supports ETag conditional GET
   - Content-Type: application/rss+xml

2. GET /api/v1/podcasts/{podcast_id}/rss-config
   - Authenticated (requires JWT)
   - Authorized (podcast owner only)
   - Returns RSSConfigResponse

3. PATCH /api/v1/podcasts/{podcast_id}/rss-config
   - Authenticated (requires JWT)
   - Authorized (podcast owner only)
   - Accepts RSSConfigUpdate
   - Returns RSSConfigResponse

4. POST /api/v1/podcasts/{podcast_id}/rss-config/validate
   - Authenticated (requires JWT)
   - Authorized (podcast owner only)
   - Returns FeedValidationResponse

RSS FEED REQUIREMENTS:
- Valid RSS 2.0 XML
- iTunes namespace: http://www.itunes.com/dtds/podcast-1.0.dtd
- All iTunes metadata from podcast_rss_config
- Episodes sorted by publication date (newest first)
- XML special characters escaped (<, >, &, ", ')
- ETag generated from content hash
- Cache-Control: public, max-age=3600

TEST FILES TO CREATE (53+ tests total):
1. backend/tests/unit/services/test_rss_feed_generation_service.py (25+ tests)
   - RSS XML generation, iTunes fields, episodes, XML escaping, validation, ETag
2. backend/tests/unit/api/test_rss_api.py (20+ tests)
   - All 4 endpoints, authentication, authorization, ETag caching, error cases
3. backend/tests/integration/test_rss_feed_integration.py (8+ tests)
   - End-to-end feed generation, feed validation, XML parsing

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Use string concatenation for XML (XSS vulnerability)
❌ Skip authorization checks on authenticated endpoints
❌ Commit broken code
❌ Skip docs/api-design.md update
❌ Forget XML escaping (security issue)

Start by reading the design document completely, then begin TDD implementation.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F036-Part2-implementation-report.md`
- All tests passing (53+ tests, 85%+ coverage)
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F036-Part2.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F036-Part2-RSS-Generation-API.md
2. Implementation Report: docs/reports/F036-Part2-implementation-report.md
3. Review Prompt: docs/prompts/F036-Part2-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. API Design Reference: docs/api-design.md

YOUR MISSION:
Review the implemented code against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):
1. Database Changes Verification ⚠️ CRITICAL
   - N/A for Part 2 (no database changes)

2. API Endpoint Alignment ⚠️ CRITICAL
   - Verify 4 endpoints exist and work
   - Test public feed endpoint (should return RSS XML)
   - Test authenticated endpoints (should require auth)
   - Validate RSS feed XML with xmllint
   - Test ETag conditional GET (should return 304)
   - Verify docs/api-design.md updated

3. TDD Compliance ⚠️ CRITICAL
   - Run tests: pytest -v (must show 100% pass rate)
   - Check coverage: pytest --cov (must be ≥85%)
   - Verify 53+ tests exist (25 service + 20 API + 8 integration)
   - Verify tests cover XML escaping, ETag, authorization

4. Security Review ⚠️ HIGH
   - Run bandit: bandit -r backend/app/ -ll
   - Check XML injection prevention (use ElementTree, not string concat)
   - Verify authorization checks on authenticated endpoints
   - Verify XML special characters escaped
   - Verify test exists for XML escaping

5. Code Quality Review 📊 MEDIUM
   - Run linting: ruff check backend/ && mypy backend/
   - Check code structure (Service/API/Schema separation)
   - Verify docstrings present

6. Performance Review 📊 MEDIUM
   - Check for N+1 queries (should use joinedload)
   - Verify ETag caching implemented
   - Check feed generation time (< 500ms)

SEVERITY LEVELS:
🔴 CRITICAL: Security (XML injection, no auth), missing endpoints, broken tests → MUST FIX
🟠 HIGH: Missing docs, no ETag caching, performance issues → SHOULD FIX
🟡 MEDIUM: Code style, minor improvements → CAN DEFER
⚪ LOW: Suggestions only → NICE TO HAVE

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLES:
Generate code review report at: docs/reports/F036-Part2-code-review-report.md

The report must include:
- Review summary (all 6 stages)
- Issues found (categorized by severity: CRITICAL, HIGH, MEDIUM, LOW)
- PASS/FAIL decision with justification
- Verification commands used
- Test coverage percentage (must be ≥85%)
- RSS feed validation results (xmllint)
- ETag caching verification (304 response)
- Next steps (merge if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review.
```

### Expected Output
- File created: `docs/reports/F036-Part2-code-review-report.md`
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
You are an AI Fixer Agent resolving code review issues for feature F036-Part2.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F036-Part2-RSS-Generation-API.md
2. Implementation Report: docs/reports/F036-Part2-implementation-report.md
3. Code Review Report: docs/reports/F036-Part2-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for feature F036-Part2 has FAILED. The code review report contains a list of CRITICAL and HIGH severity issues that MUST be fixed before the code can be merged.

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
   - Check coverage: pytest --cov (must be ≥85%)
   - Run linting: ruff check backend/ && mypy backend/
   - Run security scan: bandit -r backend/app/
   - Validate RSS XML: curl ... | xmllint --format -
   - Test ETag caching: curl -I -H "If-None-Match: ..." (should return 304)
   - Verify all checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

COMMON CRITICAL FIXES:
- Missing API endpoint → Implement endpoint
- XML injection vulnerability → Use ElementTree (not string concat)
- No XML escaping test → Add test for special characters
- Missing authorization check → Add verify_podcast_ownership
- docs/api-design.md not updated → Add endpoint documentation
- Test coverage < 85% → Add missing tests
- Invalid RSS XML → Fix XML generation, validate with xmllint

COMMON HIGH FIXES:
- ETag not implemented → Add ETag generation and conditional GET
- N+1 queries → Use joinedload to optimize
- Missing error handling tests → Add test cases
- No Cache-Control headers → Add caching headers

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
│ - Service created        │
│ - 4 API endpoints        │
│ - 53+ tests (85%+ cov)   │
│ - docs updated           │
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

- [ ] Step 1: Design document created (`docs/design/F036-Part2-RSS-Generation-API.md`)
- [ ] Step 2: Implementation prompt created (`docs/prompts/F036-Part2-implementation-prompt.md`)
- [ ] Step 3: Review prompt created (`docs/prompts/F036-Part2-review-prompt.md`)
- [ ] Step 4: Agent launch prompts created (`docs/prompts/F036-Part2-agent-launch.md` - this file)
- [ ] Step 5: Launched Developer Agent
- [ ] Step 6: Implementation completed
- [ ] Step 7: Implementation report generated (`docs/reports/F036-Part2-implementation-report.md`)
- [ ] Step 8: Launched Code Reviewer Agent
- [ ] Step 9: Code review report generated (`docs/reports/F036-Part2-code-review-report.md`)
- [ ] Step 10a: If PASSED - Ready for merge ✅
- [ ] Step 10b: If FAILED - Launched Fixer Agent
- [ ] Step 11: Issues fixed, re-review completed
- [ ] Step 12: Final PASS, ready for merge ✅
- [ ] Step 13: Proceed to Part 3 (F036-Part3: Frontend RSS UI)

---

## Notes

**Important Reminders**:
1. Always read design document COMPLETELY before starting
2. Follow TDD strictly (tests before code)
3. Check all critical verification points:
   - 4 API endpoints working (1 public, 3 authenticated)
   - RSS feed validates with xmllint
   - ETag conditional GET returns 304
   - docs/api-design.md updated (all 4 endpoints)
   - 53+ tests with 85%+ coverage
   - XML special characters escaped
   - Authorization checks on authenticated endpoints
4. Achieve 85%+ test coverage
5. Fix all CRITICAL and HIGH issues before merging

**Success Criteria**:
✅ All tests passing (53+ tests, 100% pass rate)
✅ Coverage ≥ 85%
✅ No CRITICAL or HIGH review issues
✅ 4 API endpoints working correctly
✅ Valid RSS 2.0 XML
✅ ETag caching working
✅ docs/api-design.md updated
✅ Code review report shows PASS

**Part 2 Deliverables**:
- `backend/app/services/rss_feed_generation_service.py`
- `backend/app/api/v1/rss_feeds.py`
- `backend/app/schemas/rss_feed.py`
- 53+ tests (3 test files)
- Updated `docs/api-design.md`

**Next Phase**: F036-Part3 (Frontend RSS UI)

---

**Document End**
