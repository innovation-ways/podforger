# Agent Launch Prompts: F034-Part2 - Backend API Endpoints & Middleware

**Feature ID**: F034-Part2
**Design Document**: `docs/design/F034-Part2-API-Endpoints-Middleware.md`
**Created**: 2025-11-09

---

## Overview

Launch AI agents for implementing F034-Part2: Backend API Endpoints & Middleware.

**Prerequisites**: F034-Part1 must be complete (SearchService implemented).

---

## Agent 1: Developer Agent

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing F034-Part2: Backend API Endpoints & Middleware.

READ THESE DOCUMENTS:
1. docs/design/F034-Part2-API-Endpoints-Middleware.md
2. docs/prompts/F034-Part2-implementation-prompt.md
3. CLAUDE.md
4. docs/AI_DEVELOPMENT_GUIDELINE.md

PREREQUISITES CHECK:
□ F034-Part1 complete (run: pytest tests/unit/services/test_search_service.py -v)
□ SearchService exists (run: python -c "from app.services.search_service import SearchService")

MISSION:
Implement 3 REST API endpoints exposing SearchService with rate limiting, caching, highlighting, and search history.

CRITICAL REQUIREMENTS:
✅ Create migration: search_history table
✅ Implement 3 endpoints:
   - GET /api/v1/search (main search with caching)
   - GET /api/v1/search/suggestions (autocomplete)
   - GET /api/v1/search/history (user history, auth required)
✅ Implement SearchHighlightingService (wrap matches in <mark> tags)
✅ Add Redis caching (5min search, 10min suggestions)
✅ Add search history logging (async, non-blocking)
✅ Add rate limiting (60/min unauth, 300/min auth)
✅ Write 35+ tests (25 unit, 10 integration)
✅ Achieve 85%+ coverage
✅ Update docs/api-design.md
✅ Update docs/db_datamodel.md

DELIVERABLES:
1. Migration: *_f034_part2_add_search_history.py
2. API router: app/api/v1/search.py
3. Highlighting service: app/services/search_highlighting_service.py
4. SearchHistory model: app/models/search_history.py
5. Tests: tests/unit/api/test_search_api.py (25+ tests)
6. Tests: tests/integration/test_search_api_integration.py (10+ tests)
7. Updated docs: docs/api-design.md, docs/db_datamodel.md
8. Report: docs/reports/F034-Part2-implementation-report.md

WORKFLOW:
1. Create branch: feature/F034-part2-api-endpoints-middleware
2. Create migration (upgrade + downgrade)
3. Write tests (RED)
4. Implement endpoints (GREEN)
5. Add caching, highlighting, history logging (REFACTOR)
6. Run tests: pytest -v (all must pass)
7. Check coverage: pytest --cov (≥85%)
8. Update documentation
9. Commit
10. Generate report

VERIFICATION:
□ Migration works (alembic upgrade head && downgrade -1)
□ All 3 endpoints respond (curl tests)
□ Caching works (cached:true on 2nd request)
□ Highlighting works (<mark> in results)
□ History logged (check search_history table)
□ Rate limiting works (429 after limit)
□ 35+ tests pass
□ 85%+ coverage
□ Docs updated

Start by reading the design document, then begin TDD implementation.
```

---

## Agent 2: Code Reviewer Agent

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing F034-Part2: Backend API Endpoints & Middleware.

READ THESE DOCUMENTS:
1. docs/design/F034-Part2-API-Endpoints-Middleware.md
2. docs/reports/F034-Part2-implementation-report.md
3. docs/prompts/F034-Part2-review-prompt.md
4. docs/AI_DEVELOPMENT_GUIDELINE.md

MISSION:
Review API endpoints implementation, generate PASS/FAIL report.

REVIEW STAGES:
1. Database Changes ⚠️ CRITICAL
   - Verify migration: ls backend/alembic/versions/ | grep f034_part2
   - Test migration: alembic upgrade head && downgrade -1
   - Check table: psql -c "\d search_history"
   - Verify docs: git diff docs/db_datamodel.md

2. API Endpoints ⚠️ CRITICAL
   - Check router: cat backend/app/api/v1/search.py
   - Test endpoints: curl tests for all 3 endpoints
   - Verify docs: git diff docs/api-design.md

3. TDD Compliance ⚠️ CRITICAL
   - Run tests: pytest tests/unit/api/test_search_api.py -v
   - Check coverage: pytest --cov=app.api.v1.search (≥85%)
   - Count tests: pytest --collect-only (≥35 tests)

4. Feature Verification ⚠️ HIGH
   - Test caching: Check cached:true on 2nd request
   - Test highlighting: Check <mark> tags in results
   - Test history: Check search_history table after search
   - Test rate limiting: Make 61 requests, expect 429

5. Security Review ⚠️ HIGH
   - Test XSS: curl with <script> in query
   - Test validation: Invalid limit/offset should return 400
   - Check auth: /history requires authentication
   - Run: bandit -r backend/app/api/v1/search.py -ll

6. Performance Review 📊 MEDIUM
   - Measure response time: curl -w time_total
   - Check < 200ms for search, < 50ms for suggestions

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or HIGH issues

DELIVERABLES:
docs/reports/F034-Part2-code-review-report.md with:
- Review summary
- Issues by severity
- PASS/FAIL decision
- Test coverage %
- Next steps (ready for Part 3 if PASS)

Start systematic review now.
```

---

## Agent 3: Fixer Agent (If FAILED)

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent fixing F034-Part2 review issues.

READ THESE DOCUMENTS:
1. docs/design/F034-Part2-API-Endpoints-Middleware.md
2. docs/reports/F034-Part2-implementation-report.md
3. docs/reports/F034-Part2-code-review-report.md (FAILED)

SITUATION:
Code review FAILED. Fix all CRITICAL and HIGH issues.

COMMON ISSUES:
□ Migration fails → Fix SQL syntax
□ Endpoint missing → Implement missing endpoint
□ Tests failing → Fix implementation
□ Coverage < 85% → Add more tests
□ Caching not working → Fix Redis integration
□ XSS vulnerability → Add input sanitization
□ Rate limiting missing → Apply rate limit decorator
□ Docs not updated → Update api-design.md, db_datamodel.md

WORKFLOW:
1. List all CRITICAL issues from report
2. List all HIGH issues from report
3. Fix each issue one by one
4. Run tests after each fix
5. Verify all fixes work
6. Commit fixes
7. Request re-review (return to Agent 2)

DO NOT:
❌ Skip any issues
❌ Break existing tests
❌ Reduce coverage

Start fixing now.
```

---

## Workflow Summary

```
Developer Agent → Implementation Complete
                ↓
       Code Reviewer Agent
                ↓
           PASS or FAIL?
          /           \
      PASS            FAIL
        |               |
READY FOR      Fixer Agent → Re-review
F034-PART3
```

---

## Checklist

- [ ] Design document created ✅
- [ ] Implementation prompt created ✅
- [ ] Review prompt created ✅
- [ ] Agent launch created ✅ (this file)
- [ ] Developer Agent launched
- [ ] Implementation complete
- [ ] Code review complete
- [ ] PASSED (ready for Part 3)

---

**Document End**
