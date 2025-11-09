# Agent Launch Prompts: F041-Part2 - Recommendation Engine

**Feature ID**: F041-Part2
**Design Document**: `docs/design/F041-Part2-Recommendation-Engine.md`
**Created**: 2025-11-09

---

## Overview

Launch AI agents to implement recommendation engine (collaborative filtering, content-based filtering, hybrid algorithms).

**Prerequisite**: F041-Part1 MUST be complete.

---

## Agent 1: Developer Agent

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing F041-Part2: Recommendation Engine.

READ COMPLETELY:
1. docs/design/F041-Part2-Recommendation-Engine.md
2. docs/prompts/F041-Part2-implementation-prompt.md
3. CLAUDE.md
4. docs/AI_DEVELOPMENT_GUIDELINE.md

VERIFY PREREQUISITE:
- F041-Part1 complete (listening_events, user_subscriptions tables exist)
- psql -d podforger -c "\dt listening_events"  # Must exist

YOUR MISSION:
Implement recommendation engine with 3 algorithms and caching.

CRITICAL REQUIREMENTS:
✅ Create migration: 2 tables (recommendation_cache, podcast_features)
✅ Implement 3 algorithms:
   - Content-based filtering (cosine similarity)
   - Collaborative filtering (user-user similarity)
   - Hybrid scoring (weighted combination)
✅ Create 3 API endpoints:
   - GET /api/v1/recommendations
   - GET /api/v1/podcasts/{id}/similar
   - POST /api/v1/recommendations/refresh
✅ Background jobs (daily cache refresh, feature update)
✅ 55+ tests (40 unit, 15 integration), 85%+ coverage
✅ Update docs (db_datamodel.md: 45→47 tables, api-design.md: +3 endpoints)

TDD WORKFLOW:
1. Write algorithm tests FIRST (content-based, collaborative, hybrid)
2. Implement algorithms to pass tests
3. Write API tests
4. Implement API endpoints
5. Write caching tests
6. Implement caching layer

ALGORITHM DETAILS (see design doc Section 7.1):
- Content-based: cosine similarity on topic_keywords_vector
- Collaborative: Jaccard similarity on listened podcasts
- Hybrid: 0.4 * content + 0.4 * collaborative + 0.2 * popularity
- Cold start: popular podcasts in user's language

PERFORMANCE TARGETS:
- Cache hit: <100ms
- Cache miss: <2s
- Algorithm execution: <5s
- Cache hit rate: >90%

DELIVERABLES:
- 2 tables created (migration tested)
- 3 API endpoints working
- 3 algorithms implemented
- 55+ tests passing (85%+ coverage)
- Background jobs scheduled
- Documentation updated
- Implementation report

START: Read design doc, write algorithm tests, implement TDD.
```

---

## Agent 2: Code Reviewer Agent

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing F041-Part2: Recommendation Engine.

READ:
1. docs/design/F041-Part2-Recommendation-Engine.md
2. docs/reports/F041-Part2-implementation-report.md
3. docs/AI_DEVELOPMENT_GUIDELINE.md

REVIEW STAGES:

1. DATABASE VERIFICATION ⚠️ CRITICAL
   - Migration creates 2 tables
   - Upgrade/downgrade tested
   - docs/db_datamodel.md: 45→47 tables
   - podcast_features has GIN index on topic_keywords_vector

2. API ALIGNMENT ⚠️ CRITICAL
   - 3 endpoints implemented (GET /recommendations, GET /similar, POST /refresh)
   - docs/api-design.md updated
   - Backend URLs match design

3. ALGORITHM VERIFICATION ⚠️ CRITICAL
   - Content-based: uses cosine similarity
   - Collaborative: uses Jaccard similarity
   - Hybrid: weights 0.4/0.4/0.2
   - Cold start: handles new users

4. TDD COMPLIANCE ⚠️ CRITICAL
   - 55+ tests pass (100% rate)
   - Coverage ≥85%
   - Algorithm tests cover edge cases

5. PERFORMANCE ⚠️ HIGH
   - Cache hit rate >90%
   - Response times meet targets
   - Indexes verified with EXPLAIN

6. CODE QUALITY 📊 MEDIUM
   - ruff/mypy clean
   - Docstrings present
   - Type hints on all functions

PASS/FAIL:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or HIGH issues

GENERATE: docs/reports/F041-Part2-code-review-report.md
```

---

## Agent 3: Fixer Agent (If Review FAILED)

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent for F041-Part2: Recommendation Engine.

READ:
1. docs/design/F041-Part2-Recommendation-Engine.md
2. docs/reports/F041-Part2-code-review-report.md (FAILED)

SITUATION: Review FAILED with CRITICAL/HIGH issues.

FIX:
1. All CRITICAL issues
2. All HIGH issues

COMMON ISSUES:
- Algorithm incorrect (cosine similarity not implemented)
- Cache not working (cache hit rate <90%)
- Performance slow (>2s response time)
- Tests not covering edge cases
- Migration broken

AFTER FIXING:
- pytest -v (all pass)
- pytest --cov (≥85%)
- Return to Code Reviewer Agent

START: Fix all CRITICAL/HIGH issues systematically.
```

---

## Workflow

```
Developer → Implementation → Reviewer → [PASS/FAIL]
                                ↓
                              FAIL → Fixer → Reviewer
                                ↓
                              PASS → Proceed to Part 3
```

---

## Checklist

- [ ] F041-Part1 complete (prerequisite)
- [ ] Developer Agent launched
- [ ] Implementation complete (55+ tests, 85%+ coverage)
- [ ] Report generated
- [ ] Reviewer Agent launched
- [ ] Review report generated
- [ ] If PASS: Ready for Part 3 ✅
- [ ] If FAIL: Fixer Agent launched, re-reviewed

---

**Document End**
