# Agent Launch Prompts: F020 - Complete Phase 2 API Integration

**Feature ID**: F020
**Design Document**: `docs/design/F020-API-Integration.md`
**Created**: 2025-11-09

---

## Overview

F020 is the **MOST CRITICAL** Phase 1 task. It connects the existing frontend (88 components, 27 pages) to the fully functional backend (197 endpoints). All other features depend on this.

**Critical Risk**: Frontend/Backend URL misalignment

**Workflow**:
1. Launch Developer Agent → Implements API integration → URL alignment table CRITICAL
2. Launch Code Reviewer Agent → Reviews with focus on URL alignment
3. If FAIL: Launch Fixer Agent → Fix issues → Re-review

---

## Agent 1: Developer Agent

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing F020: Complete Phase 2 API Integration.

READ THESE DOCUMENTS:
1. Design Document: docs/design/F020-API-Integration.md
2. Implementation Prompt: docs/prompts/F020-implementation-prompt.md
3. CLAUDE.md
4. docs/AI_DEVELOPMENT_GUIDELINE.md

F020 MISSION:
Connect frontend (27 pages with mock data) to backend (197 real API endpoints). Replace ALL mock data with real API calls.

🔴 CRITICAL REQUIREMENT - DO THIS FIRST:
Before writing ANY code, create API URL alignment verification table.

Step 1: Extract backend endpoints
```bash
cd backend
rg "@router\.(get|post|put|patch|delete)" app/api/ --no-heading > /tmp/backend-urls.txt
```

Step 2: Extract frontend API calls
```bash
cd frontend
rg "fetch\(|axios\." --no-heading > /tmp/frontend-urls.txt
```

Step 3: Create comparison table in implementation report
| Backend URL | Frontend URL | Match? | Fix Required |
Document EVERY endpoint.

Step 4: Fix any mismatches BEFORE implementing

F020 CRITICAL CHECKS:
✅ NO database changes (backend already complete)
✅ NO backend API changes (use existing 197 endpoints)
✅ ONLY frontend code changes
✅ API URL alignment table MUST be created
✅ All 27 pages must use real APIs
✅ JWT auth flow must work
✅ Test coverage ≥ 85%

IMPLEMENTATION ORDER:
1. Verify URL alignment (create table)
2. Create API client infrastructure
3. Create auth provider
4. Replace mock data page by page (27 pages)
5. Test auth flow end-to-end
6. Verify no mock data remains
7. Generate implementation report

FORBIDDEN:
❌ Modify backend code (except CORS if needed)
❌ Create database migrations
❌ Skip URL verification
❌ Leave mock data anywhere
❌ Hardcode API URLs

DELIVERABLES:
- API URL alignment table (30-40 rows)
- Frontend API client (lib/api/)
- Auth provider (lib/auth/)
- All 27 pages using real APIs
- Tests (85%+ coverage)
- Implementation report

Start by creating the URL alignment table BEFORE any coding.
```

---

## Agent 2: Code Reviewer Agent

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing F020: Complete Phase 2 API Integration.

READ THESE DOCUMENTS:
1. Design Document: docs/design/F020-API-Integration.md
2. Implementation Report: docs/reports/F020-implementation-report.md
3. Review Prompt: docs/prompts/F020-review-prompt.md
4. docs/AI_DEVELOPMENT_GUIDELINE.md

F020 REVIEW MISSION:
Verify that frontend is fully connected to backend with ZERO URL mismatches.

🔴 CRITICAL FOCUS - Stage 2: API URL Alignment
This is F020's highest risk area. You MUST:

1. Extract ALL backend endpoints:
```bash
cd backend
rg "@router\.(get|post|put|patch|delete)" app/api/ --no-heading
```

2. Extract ALL frontend API calls:
```bash
cd frontend
rg "fetch\(|axios\." --no-heading
rg "apiClient\." lib/api/ --no-heading
```

3. Create comprehensive comparison table (expect 30-40 rows):
| Backend URL | Frontend URL | Match? | Severity |

4. Flag ANY mismatches as CRITICAL

AUTO-FAIL IF:
❌ ANY URL mismatch found
❌ Mock data still exists anywhere
❌ URL alignment table missing from implementation report
❌ Auth flow broken
❌ Tests failing
❌ Coverage < 85%

REVIEW STAGES:
1. Database Changes: SKIP (N/A for F020)
2. API Alignment: 🔴🔴🔴 CRITICAL - Focus here
3. TDD Compliance: Verify tests + coverage
4. Security: JWT auth, 401 handling
5. Code Quality: No mock data, error handling
6. Functional: Manual test auth flow

PASS CRITERIA:
✅ Zero URL mismatches
✅ No mock data remaining
✅ All tests pass
✅ Coverage ≥ 85%
✅ Auth flow works
✅ No CRITICAL/HIGH issues

DELIVERABLE:
Code review report: docs/reports/F020-code-review-report.md

The report MUST include:
- Complete URL alignment table (all endpoints verified)
- Test results
- Functional test results
- PASS or FAIL decision

Start by thoroughly verifying API URL alignment.
```

---

## Agent 3: Fixer Agent (if review FAILED)

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving F020 code review issues.

READ THESE DOCUMENTS:
1. Design Document: docs/design/F020-API-Integration.md
2. Implementation Report: docs/reports/F020-implementation-report.md
3. Code Review Report: docs/reports/F020-code-review-report.md (FAILED)

SITUATION:
F020 code review FAILED. You must fix all CRITICAL and HIGH issues.

F020 MOST LIKELY FAILURES:
1. URL mismatches (frontend /podcasts vs backend /api/v1/podcasts)
2. Mock data still exists somewhere
3. Auth flow broken
4. Tests failing
5. Coverage < 85%

FIX WORKFLOW:
1. Read code review report - identify all CRITICAL/HIGH issues
2. For URL mismatches:
   - Update frontend to match backend URLs exactly
   - Verify by re-extracting and comparing
3. For mock data:
   - Search: `rg "MOCK|mock|TODO" frontend/`
   - Replace with real API calls
4. For auth issues:
   - Test JWT flow manually
   - Fix token storage/retrieval
5. Re-run tests
6. Verify coverage ≥ 85%
7. Update implementation report with fixes

AFTER FIXING:
Request re-review (return to Agent 2).

Start by carefully reviewing all CRITICAL issues from code review report.
```

---

## F020 Checklist

- [ ] Design document created
- [ ] Implementation prompt created
- [ ] Review prompt created
- [ ] Agent launch prompts created (this file)
- [ ] Launched Developer Agent
- [ ] URL alignment table created (CRITICAL)
- [ ] Implementation completed
- [ ] Implementation report generated
- [ ] Launched Code Reviewer Agent
- [ ] Code review report generated
- [ ] Review result: [ ] PASS [ ] FAIL
- [ ] If FAIL: Launched Fixer Agent
- [ ] Re-review completed
- [ ] Final PASS
- [ ] Ready for merge ✅

---

## Success Criteria

F020 is successful when:
✅ All 27 pages use real backend APIs
✅ Zero URL mismatches (verified via table)
✅ No mock data remaining
✅ Auth flow works end-to-end
✅ Tests pass with 85%+ coverage
✅ Code review PASSED

---

**Document End**
