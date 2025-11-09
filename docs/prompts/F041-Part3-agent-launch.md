# Agent Launch Prompts: F041-Part3 - Frontend Integration & User Feedback

**Feature ID**: F041-Part3
**Design Document**: `docs/design/F041-Part3-Frontend-Integration.md`
**Created**: 2025-11-09

---

## Overview

Launch AI agents to complete recommendations feature with UI and feedback loop.

**Prerequisites**:
- F041-Part1 complete
- F041-Part2 complete

---

## Agent 1: Developer Agent

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing F041-Part3: Frontend Integration & User Feedback.

READ:
1. docs/design/F041-Part3-Frontend-Integration.md
2. docs/prompts/F041-Part3-implementation-prompt.md
3. CLAUDE.md

VERIFY PREREQUISITES:
- F041-Part1 complete (listening_events, user_subscriptions tables)
- F041-Part2 complete (recommendation_cache, podcast_features tables)

YOUR MISSION:
Complete recommendations feature with UI and feedback.

CRITICAL REQUIREMENTS:
✅ Backend:
   - 2 tables (recommendation_feedback, recommendation_analytics)
   - 2 endpoints (POST /feedback, GET /analytics)
   - 25+ tests (85%+ coverage)

✅ Frontend:
   - 5 React components (Carousel, Similar, History, Subscriptions, Feedback)
   - API client integration
   - TanStack Query state management
   - 15+ tests (12 component, 3 E2E)
   - Mobile responsive

✅ Documentation:
   - docs/db_datamodel.md: 47→49 tables
   - docs/api-design.md: +2 endpoints

TDD WORKFLOW:
1. Backend: tests → models → services → API
2. Frontend: tests → components → integration

DELIVERABLES:
- Working backend (2 tables, 2 endpoints, 25+ tests)
- Working frontend (5 components, 15+ tests)
- Mobile responsive
- E2E tests passing
- Documentation updated
- Implementation report

START: Backend first, then frontend.
```

---

## Agent 2: Code Reviewer Agent

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing F041-Part3.

READ:
1. docs/design/F041-Part3-Frontend-Integration.md
2. docs/reports/F041-Part3-implementation-report.md

REVIEW STAGES:

1. DATABASE ⚠️ CRITICAL
   - 2 tables created (feedback, analytics)
   - Migration tested
   - docs/db_datamodel.md: 47→49 tables

2. BACKEND API ⚠️ CRITICAL
   - 2 endpoints implemented
   - docs/api-design.md updated
   - 25+ tests pass (85%+ coverage)

3. FRONTEND COMPONENTS ⚠️ CRITICAL
   - 5 components implemented
   - API integration working
   - TanStack Query hooks
   - 15+ tests pass

4. E2E TESTING ⚠️ HIGH
   - 3 user flow tests pass
   - Playwright tests working

5. MOBILE RESPONSIVE 📊 HIGH
   - No horizontal scroll
   - Touch targets ≥44px
   - Works on iPhone SE (375px width)

PASS/FAIL:
✅ PASS: Zero CRITICAL + Zero HIGH
❌ FAIL: Any CRITICAL/HIGH issues

GENERATE: docs/reports/F041-Part3-code-review-report.md
```

---

## Agent 3: Fixer Agent (If FAILED)

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent for F041-Part3.

READ:
1. docs/design/F041-Part3-Frontend-Integration.md
2. docs/reports/F041-Part3-code-review-report.md (FAILED)

SITUATION: Review FAILED.

FIX ALL CRITICAL/HIGH ISSUES:
- Missing components
- Broken API integration
- Tests failing
- Mobile responsive issues

AFTER FIXING:
- Backend tests pass (25+)
- Frontend tests pass (15+)
- E2E tests pass (3+)
- Return to Reviewer

START: Fix systematically.
```

---

## Workflow

```
Developer → Implementation → Reviewer → [PASS/FAIL]
                                ↓
                              FAIL → Fixer → Reviewer
                                ↓
                              PASS → F041 COMPLETE ✅
```

---

## Checklist

- [ ] F041-Part1 complete (prerequisite)
- [ ] F041-Part2 complete (prerequisite)
- [ ] Developer Agent launched
- [ ] Backend implemented (2 tables, 2 endpoints, 25+ tests)
- [ ] Frontend implemented (5 components, 15+ tests)
- [ ] E2E tests passing
- [ ] Report generated
- [ ] Reviewer Agent launched
- [ ] Review PASSED
- [ ] **F041 COMPLETE** ✅

---

**Document End**
