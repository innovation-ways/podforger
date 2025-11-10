# Agent Launch Prompt: F056 - Recent Episodes Module

**Feature ID**: F056
**Created**: 2025-11-10
**Target**: AI Orchestrator Agent or Human Coordinator

---

## Mission

This document provides **copy-paste prompts** to launch AI agents in the correct sequence to implement F056: Recent Episodes Module.

**Workflow**: Design → Backend (Implement → Review → Fix) → Frontend (Implement → Review → Fix) → Integration Test

---

## Prerequisites

Before launching agents, verify these documents exist:

```bash
# Design Documents
ls docs/design/F056-Recent-Episodes-Backend.md
ls docs/design/F056-Recent-Episodes-Frontend.md

# Implementation Prompts
ls docs/prompts/F056-backend-implementation-prompt.md
ls docs/prompts/F056-frontend-implementation-prompt.md

# Review Prompts
ls docs/prompts/F056-backend-review-prompt.md
ls docs/prompts/F056-frontend-review-prompt.md
```

All files should exist. If any are missing, **STOP** and create them first.

---

## Agent Launch Sequence

### Phase 1: Backend Implementation (3-step loop)

#### Step 1.1: Launch Backend Developer Agent

**Copy-Paste Prompt**:

```
You are an AI Developer Agent. Your task is to implement F056: Recent Episodes Module (Backend).

Read and follow ALL instructions in: docs/prompts/F056-backend-implementation-prompt.md

CRITICAL REQUIREMENTS:
1. Follow TDD (RED-GREEN-REFACTOR) strictly
2. Create Alembic migration for episode_status_mappings table
3. Create seed data file (database/seed/F056_seed.sql) with 11 status mappings
4. Implement 3 new API endpoints:
   - GET /api/v1/episodes/recent
   - GET /api/v1/episodes
   - GET /api/v1/podcasts/count
5. Use single query with JOINs (NO N+1 queries)
6. Achieve ≥85% test coverage
7. Update docs/db_datamodel.md (table count 42→43)
8. Update docs/api-design.md (3 new endpoints)
9. Generate implementation report at: docs/reports/F056-backend-implementation-report.md

When complete:
- Commit all changes to git
- Mark task as DONE in implementation report
- Report any blockers or deviations

BEGIN IMPLEMENTATION NOW.
```

**Expected Output**:
- Implementation report at `docs/reports/F056-backend-implementation-report.md`
- Git commits with all changes
- Agent status: DONE or BLOCKED

**If BLOCKED**: Resolve blockers manually before proceeding.

---

#### Step 1.2: Launch Backend Code Review Agent

**Copy-Paste Prompt**:

```
You are an AI Code Reviewer Agent. Your task is to review the backend implementation of F056: Recent Episodes Module.

Read and follow ALL instructions in: docs/prompts/F056-backend-review-prompt.md

CRITICAL REVIEW STAGES:
1. Database Changes Verification (CRITICAL)
   - Migration file exists and works
   - Seed data file exists and is idempotent
   - docs/db_datamodel.md updated (table count 42→43)

2. API Endpoint Alignment (CRITICAL)
   - All 3 endpoints exist and authenticated
   - docs/api-design.md updated

3. TDD Compliance (CRITICAL)
   - All tests pass
   - Coverage ≥85%
   - No N+1 queries

4. Security (HIGH)
   - Bandit scan clean
   - No SQL injection
   - Authorization checks present

5. Code Quality (MEDIUM)
   - Linting passes
   - MyPy passes
   - Docstrings present

6. Performance (MEDIUM)
   - Query optimization
   - Indexes used

Generate code review report at: docs/reports/F056-backend-code-review-report.md

DECISION: State clearly ✅ PASS or ❌ FAIL with justification.

BEGIN REVIEW NOW.
```

**Expected Output**:
- Code review report at `docs/reports/F056-backend-code-review-report.md`
- Decision: PASS or FAIL
- List of issues by severity

**If PASS**: Proceed to Frontend (Step 2.1)
**If FAIL**: Proceed to Backend Fixer (Step 1.3)

---

#### Step 1.3: Launch Backend Fixer Agent (if review FAILED)

**Copy-Paste Prompt**:

```
You are an AI Fixer Agent. Your task is to fix issues found in the backend code review for F056.

Read the code review report at: docs/reports/F056-backend-code-review-report.md

CRITICAL INSTRUCTIONS:
1. Address ALL CRITICAL issues (must fix)
2. Address ALL HIGH issues (should fix)
3. Consider MEDIUM issues (fix if easy, defer if complex)
4. Follow TDD when making fixes
5. Run all tests after fixes
6. Update implementation report with fixes made

ISSUES TO FIX:
[Copy CRITICAL and HIGH issues from review report]

When complete:
- Commit fixes to git
- Update docs/reports/F056-backend-implementation-report.md (add "Fixes Applied" section)
- Report status: FIXED or STILL-BLOCKED

After fixes, the Backend Code Review Agent will re-review automatically.

BEGIN FIXING NOW.
```

**Expected Output**:
- Git commits with fixes
- Updated implementation report
- Agent status: FIXED or STILL-BLOCKED

**After FIXED**: Return to Step 1.2 (Code Review Agent re-reviews)

**Loop**: Repeat Steps 1.2 → 1.3 until review PASSES (max 3 iterations)

---

### Phase 2: Frontend Implementation (3-step loop)

#### Step 2.1: Launch Frontend Developer Agent

**Copy-Paste Prompt**:

```
You are an AI Developer Agent. Your task is to implement F056: Recent Episodes Module (Frontend).

Read and follow ALL instructions in: docs/prompts/F056-frontend-implementation-prompt.md

CRITICAL REQUIREMENTS:
1. Follow TDD (RED-GREEN-REFACTOR) strictly
2. Replace useMockDashboardData with useDashboardData hook
3. Implement API integration for 3 endpoints:
   - GET /api/v1/episodes/recent
   - GET /api/v1/episodes
   - GET /api/v1/podcasts/count
4. Use React Query with proper caching (30s episodes, 5min podcast count)
5. Enhance EpisodeRow with podcast info and description
6. Update NoEpisodesEmptyState with smart button logic (hasPodcasts)
7. Create EpisodeDetailSlideOver component (shadcn/ui Sheet)
8. Create EpisodeFilters component
9. Create AllEpisodesPage at /dashboard/episodes
10. Define TypeScript types for all data structures
11. Achieve ≥80% test coverage (49+ tests)
12. Generate implementation report at: docs/reports/F056-frontend-implementation-report.md

When complete:
- Commit all changes to git
- Mark task as DONE in implementation report
- Report any blockers or deviations

BEGIN IMPLEMENTATION NOW.
```

**Expected Output**:
- Implementation report at `docs/reports/F056-frontend-implementation-report.md`
- Git commits with all changes
- Agent status: DONE or BLOCKED

**If BLOCKED**: Resolve blockers manually before proceeding.

---

#### Step 2.2: Launch Frontend Code Review Agent

**Copy-Paste Prompt**:

```
You are an AI Code Reviewer Agent. Your task is to review the frontend implementation of F056: Recent Episodes Module.

Read and follow ALL instructions in: docs/prompts/F056-frontend-review-prompt.md

CRITICAL REVIEW STAGES:
1. Component Implementation (CRITICAL)
   - All 6 components exist (modified + new)
   - useDashboardData and useEpisodesData hooks created
   - Mock data NOT used

2. API Integration (CRITICAL)
   - All 3 API endpoints used correctly
   - Response schemas match backend
   - React Query configured properly

3. TDD Compliance (CRITICAL)
   - All tests pass
   - Coverage ≥80%
   - Component tests and hook tests present

4. Security (HIGH)
   - npm audit clean
   - No XSS vulnerabilities
   - Authorization checks present

5. TypeScript & Linting (HIGH)
   - tsc --noEmit passes
   - npm run lint passes
   - No implicit any

6. Accessibility (MEDIUM)
   - ARIA labels present
   - Keyboard navigation works
   - Color contrast meets WCAG AA

7. Code Quality (MEDIUM)
   - Component structure clean
   - Naming conventions followed

8. Performance (MEDIUM)
   - React Query optimization
   - No unnecessary re-renders

Generate code review report at: docs/reports/F056-frontend-code-review-report.md

DECISION: State clearly ✅ PASS or ❌ FAIL with justification.

BEGIN REVIEW NOW.
```

**Expected Output**:
- Code review report at `docs/reports/F056-frontend-code-review-report.md`
- Decision: PASS or FAIL
- List of issues by severity

**If PASS**: Proceed to Integration Testing (Step 3)
**If FAIL**: Proceed to Frontend Fixer (Step 2.3)

---

#### Step 2.3: Launch Frontend Fixer Agent (if review FAILED)

**Copy-Paste Prompt**:

```
You are an AI Fixer Agent. Your task is to fix issues found in the frontend code review for F056.

Read the code review report at: docs/reports/F056-frontend-code-review-report.md

CRITICAL INSTRUCTIONS:
1. Address ALL CRITICAL issues (must fix)
2. Address ALL HIGH issues (should fix)
3. Consider MEDIUM issues (fix if easy, defer if complex)
4. Follow TDD when making fixes
5. Run all tests after fixes
6. Update implementation report with fixes made

ISSUES TO FIX:
[Copy CRITICAL and HIGH issues from review report]

When complete:
- Commit fixes to git
- Update docs/reports/F056-frontend-implementation-report.md (add "Fixes Applied" section)
- Report status: FIXED or STILL-BLOCKED

After fixes, the Frontend Code Review Agent will re-review automatically.

BEGIN FIXING NOW.
```

**Expected Output**:
- Git commits with fixes
- Updated implementation report
- Agent status: FIXED or STILL-BLOCKED

**After FIXED**: Return to Step 2.2 (Code Review Agent re-reviews)

**Loop**: Repeat Steps 2.2 → 2.3 until review PASSES (max 3 iterations)

---

### Phase 3: Integration Testing

#### Step 3.1: Manual Integration Test

**Human Verification Checklist**:

```bash
# 1. Start backend
cd backend
alembic upgrade head  # Apply migrations
psql -d podforger < database/seed/F056_seed.sql  # Load seed data
uvicorn app.main:app --reload

# 2. Start frontend
cd frontend
npm run dev

# 3. Test in browser
# Navigate to: http://localhost:3000/dashboard

# Verify:
- [ ] Recent Episodes section shows real data (not mock)
- [ ] Episode cards show podcast title, logo, episode info
- [ ] Episode cards show description (truncated to 2 lines)
- [ ] Status badge displays with color and icon
- [ ] Clicking status badge opens slide-over panel
- [ ] Empty state shows "Generate Episode" if user has podcasts
- [ ] Empty state shows "Create First Podcast" if no podcasts
- [ ] "View All" link navigates to /dashboard/episodes
- [ ] /dashboard/episodes page displays all episodes
- [ ] Filters work (podcast, date range, status)
- [ ] Pagination works
- [ ] Loading states display correctly
- [ ] Error states display user-friendly messages
```

**If ANY verification fails**: Create issue and loop back to appropriate Fixer Agent

---

### Phase 4: Documentation Update

#### Step 4.1: Update Project Roadmap

**Manual Task**:

```bash
# Edit docs/project_roadmap.md
# Mark F056 as completed with checkmark ✅

# Example:
- [x] F056: Recent Episodes Module (Dashboard) - COMPLETE
  - Backend: 3 new API endpoints, episode_status_mappings table
  - Frontend: Enhanced episode cards, filtering, pagination
  - Completed: 2025-11-10
```

---

## Summary

### Documents Generated During Implementation

1. `docs/reports/F056-backend-implementation-report.md`
2. `docs/reports/F056-backend-code-review-report.md`
3. `docs/reports/F056-frontend-implementation-report.md`
4. `docs/reports/F056-frontend-code-review-report.md`

### Git Commits Expected

- Backend implementation commit
- Backend fixes commit(s) (if needed)
- Frontend implementation commit
- Frontend fixes commit(s) (if needed)

### Verification Commands

```bash
# Backend tests
cd backend
pytest --cov=app --cov-report=term-missing
# Expected: ≥85% coverage, all tests pass

# Frontend tests
cd frontend
npm run test:coverage
# Expected: ≥80% coverage, all tests pass

# Type checking
cd frontend
npx tsc --noEmit
# Expected: 0 errors

# Linting
cd frontend
npm run lint
# Expected: 0 errors

cd backend
ruff check app/
mypy app/
# Expected: 0 errors
```

---

## Troubleshooting

### Common Issues

**Issue**: Backend Developer Agent can't find Alembic
**Fix**: Ensure virtual environment activated: `source backend/venv/bin/activate`

**Issue**: Frontend tests fail with "Cannot find module '@tanstack/react-query'"
**Fix**: Run `cd frontend && npm install`

**Issue**: Code review fails with "Migration not idempotent"
**Fix**: Fixer Agent must add `IF NOT EXISTS` clauses to migration

**Issue**: Integration test shows mock data still
**Fix**: Verify RecentEpisodesSection uses `useDashboardData` not `useMockDashboardData`

---

## Success Criteria

Feature F056 is **COMPLETE** when:

✅ Both backend and frontend code reviews PASS
✅ All integration tests pass manually
✅ Coverage: Backend ≥85%, Frontend ≥80%
✅ All tests pass: `pytest` and `npm run test`
✅ No linting errors: `ruff`, `mypy`, `npm run lint`, `tsc --noEmit`
✅ Security scans clean: `bandit`, `npm audit`
✅ Documentation updated: `db_datamodel.md`, `api-design.md`, `project_roadmap.md`
✅ Git history clean with descriptive commits

---

**Agent Launch Prompt End**
