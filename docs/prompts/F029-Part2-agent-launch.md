# Agent Launch Prompts: F029-Part2 - Direct Share Links (Public Episode API & Player Metadata)

**Feature ID**: F029-Part2
**Design Document**: `docs/design/F029-Part2-Public-API-Metadata.md`
**Created**: 2025-11-09

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing F029-Part2.

**Workflow**:
1. Launch **Developer Agent** → Implements feature → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement the public API endpoints and metadata generation for shared episodes following TDD.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F029-Part2: Direct Share Links (Public Episode API & Player Metadata).

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F029-Part2-Public-API-Metadata.md
2. Implementation Prompt: docs/prompts/F029-Part2-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Part 1 Design Document: docs/design/F029-Part1-Share-Links-Database.md (dependency)

YOUR MISSION:
Implement the public API endpoints and metadata generation for shared episodes following strict Test-Driven Development (TDD):
- Write tests FIRST (RED phase)
- Write minimal code to pass (GREEN phase)
- Refactor for quality (BLUE phase)

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Verify Part 1 complete: share_token field exists, ShareLinkService available
✅ Create OpenGraphService: 4 methods (generate_og_tags, generate_twitter_card_tags, _escape_html_entities, _truncate_description)
✅ Create 3 public API endpoints: GET /api/v1/public/episodes/share/{share_token}, GET .../metadata, GET .../audio
✅ Update docs/api-design.md: Document all 3 public endpoints
✅ Configure CORS for iframe embedding
✅ Achieve 85%+ test coverage (23+ tests: 8 unit + 15 integration)
✅ All tests must pass
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit, HTML entity escaping)

KEY VALIDATIONS:
- Public endpoints have NO authentication (no Depends(get_current_user))
- Share tokens validated as UUID4 format
- HTML entities escaped in metadata (XSS prevention)
- Disabled shares (share_enabled=FALSE) return 404
- View count increments on episode access (NOT on metadata access)
- Audio streaming supports range requests (HTTP 206 Partial Content)

WORKFLOW:
1. Verify Part 1 complete: alembic current, check ShareLinkService exists
2. Create feature branch: git checkout -b feature/F029-Part2-public-api-metadata
3. Create Pydantic schemas (backend/app/schemas/public_episode_sharing.py): PublicEpisodeResponse, ShareMetadataResponse
4. Write unit tests (RED phase): backend/tests/unit/services/test_opengraph_service.py (8+ tests)
5. Write OpenGraphService (GREEN phase): backend/app/services/opengraph_service.py (4 methods)
6. Write integration tests (RED phase): backend/tests/integration/api/test_public_episode_sharing_api.py (15+ tests)
7. Add public API endpoints (GREEN phase): backend/app/api/v1/public/episodes.py (3 endpoints)
8. Configure CORS (backend/app/core/cors.py): Allow iframe embedding for public endpoints
9. Refactor (BLUE phase): Improve structure, add logging, add docstrings
10. Verify coverage: pytest --cov=app/services/opengraph_service --cov=app/api/v1/public --cov-report=term-missing (≥85%)
11. Run linting: ruff check backend/ && mypy backend/
12. Run security scan: bandit -r backend/app/services/opengraph_service.py backend/app/api/v1/public/
13. Update documentation: docs/api-design.md (add 3 new public endpoints)
14. Commit changes with descriptive message
15. Generate implementation report: docs/reports/F029-Part2-implementation-report.md

DELIVERABLES:
- Working code with 85%+ test coverage (23+ tests)
- All tests passing
- Updated documentation (api-design.md)
- CORS configured
- Implementation report

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Skip HTML entity escaping (XSS vulnerability)
❌ Require authentication for public endpoints
❌ Commit broken code
❌ Create endpoints without documenting in docs/api-design.md
❌ Increment view count for metadata requests

Start by verifying Part 1 is complete, then begin TDD implementation.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F029-Part2-implementation-report.md`
- All tests passing (23+ tests)
- 85%+ coverage
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F029-Part2: Direct Share Links (Public Episode API & Player Metadata).

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F029-Part2-Public-API-Metadata.md
2. Implementation Report: docs/reports/F029-Part2-implementation-report.md
3. Review Prompt: docs/prompts/F029-Part2-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Part 1 Design Document: docs/design/F029-Part1-Share-Links-Database.md (dependency)

YOUR MISSION:
Review the implemented code against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):
1. Part 1 Dependency Verification ⚠️ CRITICAL
   - Verify Part 1 migration applied: alembic current
   - Verify episodes table has share_token, share_enabled, share_view_count fields
   - Verify ShareLinkService exists with required methods
   - Verify no new database migrations in Part 2

2. API Endpoint Alignment ⚠️ CRITICAL
   - Verify 3 public endpoints exist: GET /api/v1/public/episodes/share/{share_token}, GET .../metadata, GET .../audio
   - Verify all endpoints are PUBLIC (no Depends(get_current_user))
   - Verify docs/api-design.md updated with all 3 endpoints
   - Verify request/response schemas match design doc
   - Verify CORS configured for iframe embedding

3. TDD Compliance ⚠️ CRITICAL
   - Run tests: pytest tests/unit/services/test_opengraph_service.py tests/integration/api/test_public_episode_sharing_api.py -v
   - Verify 100% pass rate (expected 23+ tests: 8 unit + 15 integration)
   - Check coverage: pytest --cov=app/services/opengraph_service --cov=app/api/v1/public --cov-report=term-missing
   - Verify coverage ≥ 85%
   - Verify tests cover happy path, error cases, edge cases

4. Security Review ⚠️ HIGH
   - Run bandit: bandit -r backend/app/services/opengraph_service.py backend/app/api/v1/public/ -ll
   - Verify HTML entities escaped in metadata (XSS prevention)
   - Verify share token validated as UUID4 format
   - Verify disabled shares (share_enabled=FALSE) return 404
   - Verify public endpoints do NOT require authentication
   - Verify no SQL injection (all queries via ShareLinkService ORM)
   - Verify metadata requests do NOT increment view count

5. Code Quality Review 📊 MEDIUM
   - Run linting: ruff check backend/app/services/opengraph_service.py backend/app/api/v1/public/
   - Run type check: mypy backend/app/services/opengraph_service.py backend/app/api/v1/public/
   - Verify docstrings present (Google-style)
   - Verify code structure (small functions, no duplication)
   - Verify logging uses structlog

6. Performance Review 📊 MEDIUM
   - Verify no N+1 queries (episode fetched with podcast and casters in single query)
   - Verify atomic update for view count (via ShareLinkService.track_share_view)
   - Verify metadata requests do NOT increment view count
   - Verify audio streaming supports range requests (HTTP 206 Partial Content)
   - Verify cache headers set (Cache-Control: public, max-age=3600)

SEVERITY LEVELS:
🔴 CRITICAL: Missing Part 1 dependency, missing endpoints, missing tests, XSS vulnerability, public endpoints require auth → MUST FIX
🟠 HIGH: Missing test coverage, security issues, missing CORS, missing validation → SHOULD FIX
🟡 MEDIUM: Code style, missing docstrings, edge cases → CAN DEFER
⚪ LOW: Suggestions only → NICE TO HAVE

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLES:
Generate code review report at: docs/reports/F029-Part2-code-review-report.md

The report must include:
- Review summary (all 6 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Verification commands used
- Test coverage percentage
- Next steps (merge if PASS, fix if FAIL)

Start by verifying Part 1 is complete, then proceed with systematic review.
```

### Expected Output
- File created: `docs/reports/F029-Part2-code-review-report.md`
- Decision: PASS or FAIL
- If PASS: Code ready for merge, Part 3 can begin
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F029-Part2: Direct Share Links (Public Episode API & Player Metadata).

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F029-Part2-Public-API-Metadata.md
2. Implementation Report: docs/reports/F029-Part2-implementation-report.md
3. Code Review Report: docs/reports/F029-Part2-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for feature F029-Part2 has FAILED. The code review report contains a list of CRITICAL and HIGH severity issues that MUST be fixed before the code can be merged.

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
   - Run all tests: pytest tests/unit/services/test_opengraph_service.py tests/integration/api/test_public_episode_sharing_api.py -v
   - Verify 100% pass rate
   - Check coverage: pytest --cov=app/services/opengraph_service --cov=app/api/v1/public --cov-report=term-missing
   - Verify coverage ≥ 85%
   - Run linting: ruff check backend/ && mypy backend/
   - Run security scan: bandit -r backend/app/services/opengraph_service.py backend/app/api/v1/public/
   - Verify all checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

CRITICAL FIXES EXAMPLES (will be in code review report):
- Part 1 dependency missing (share_token field doesn't exist)
- Missing OpenGraphService or methods
- Missing public API endpoints
- Missing docs/api-design.md update
- Public endpoints require authentication (should be public)
- Missing HTML entity escaping (XSS vulnerability)
- Test coverage < 85%
- Missing tests for error cases
- Missing CORS configuration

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
│ - OpenGraphService       │
│ - 3 public API endpoints │
│ - CORS configured        │
│ - 23+ tests (85%+ cov)   │
│ - Docs updated           │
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
  Part 3 Begins      (Re-review)
```

---

## Checklist for F029-Part2 Implementation

Use this checklist to track progress:

- [ ] Step 1: Design document created (`docs/design/F029-Part2-Public-API-Metadata.md`)
- [ ] Step 2: Implementation prompt created (`docs/prompts/F029-Part2-implementation-prompt.md`)
- [ ] Step 3: Review prompt created (`docs/prompts/F029-Part2-review-prompt.md`)
- [ ] Step 4: Agent launch prompts created (`docs/prompts/F029-Part2-agent-launch.md` - this file)
- [ ] Step 5: Launched Developer Agent
- [ ] Step 6: Implementation completed
- [ ] Step 7: Implementation report generated (`docs/reports/F029-Part2-implementation-report.md`)
- [ ] Step 8: Launched Code Reviewer Agent
- [ ] Step 9: Code review report generated (`docs/reports/F029-Part2-code-review-report.md`)
- [ ] Step 10a: If PASSED - Ready for merge ✅ → Proceed to Part 3
- [ ] Step 10b: If FAILED - Launched Fixer Agent
- [ ] Step 11: Issues fixed, re-review completed
- [ ] Step 12: Final PASS, ready for merge ✅ → Proceed to Part 3

---

## Notes

**Important Reminders**:
1. Always verify Part 1 is complete BEFORE starting Part 2
2. Follow TDD strictly (tests before code - 23+ tests expected)
3. Check all critical verification points:
   - Public endpoints (no authentication)
   - OpenGraphService (metadata generation)
   - HTML entity escaping (XSS prevention)
   - CORS configuration (iframe embedding)
   - docs/api-design.md update
4. Achieve 85%+ test coverage
5. Fix all CRITICAL and HIGH issues before merging

**Success Criteria**:
✅ All tests passing (23+ tests)
✅ Coverage ≥ 85%
✅ No CRITICAL or HIGH review issues
✅ All documentation updated
✅ CORS configured
✅ HTML entities escaped
✅ Code review report shows PASS

**Part 3 Dependencies**:
- Part 3 (Frontend Share UI & Player) depends on Part 2 completion
- Part 3 will consume the public API endpoints created in Part 2
- Part 3 will use the metadata for social media rich previews

---

**Document End**
