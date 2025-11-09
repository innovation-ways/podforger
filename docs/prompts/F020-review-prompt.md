# Code Review Prompt: F020 - Complete Phase 2 API Integration

**Feature ID**: F020
**Design Document**: `docs/design/F020-API-Integration.md`
**Implementation Report**: `docs/reports/F020-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

Review F020: Complete Phase 2 API Integration

This is the **MOST CRITICAL** Phase 1 task. Your review must verify that ALL frontend pages use real backend APIs with NO mock data remaining.

---

## F020-Specific Review Focus

### 🔴 CRITICAL: API URL Alignment (Stage 2 is MOST IMPORTANT)

For F020, **Stage 2 (API Alignment) is the #1 critical review point**.

**You MUST**:
1. Extract ALL backend endpoints
2. Extract ALL frontend API calls
3. Create comprehensive comparison table
4. Flag ANY mismatches as CRITICAL

**Auto-FAIL if**:
- ❌ ANY backend URL doesn't match frontend URL
- ❌ Frontend still has mock data anywhere
- ❌ URL alignment table missing from implementation report

---

## Modified Review Stages for F020

### Stage 1: Database Changes - SKIP
**Status**: N/A (No database changes in F020)

F020 does not modify database schema. Skip this stage entirely.

---

### Stage 2: API Endpoint Alignment - **CRITICAL** 🔴🔴🔴

**This is the MOST IMPORTANT stage for F020**

#### 2.1 Extract Backend Endpoints

```bash
cd backend
rg "@router\.(get|post|put|patch|delete)" app/api/ --no-heading
```

Create table of ALL backend endpoints (expect ~40 endpoints).

---

#### 2.2 Extract Frontend API Calls

```bash
cd frontend
rg "fetch\(|axios\." --no-heading
rg "apiClient\." lib/api/ --no-heading
```

Create table of ALL frontend API calls.

---

#### 2.3 Comparison Table

**You MUST create this comprehensive table**:

| Backend URL | Frontend Call Location | Match? | Severity |
|-------------|------------------------|--------|----------|
| POST /api/v1/auth/login | lib/api/auth.ts:15 | ✅ YES | - |
| GET /api/v1/podcasts | lib/api/podcasts.ts:20 | ✅ YES | - |
| POST /api/v1/podcasts | lib/api/podcasts.ts:25 | ✅ YES | - |
| GET /api/v1/episodes | lib/api/episodes.ts:10 | ✅ YES | - |
| ... | ... | ... | ... |

**CRITICAL Issues** (FAIL review):
- ❌ ANY URL mismatch (e.g., frontend `/podcasts` vs backend `/api/v1/podcasts`)
- ❌ Backend endpoint exists but no frontend call
- ❌ Frontend call exists but no backend endpoint
- ❌ HTTP method mismatch (frontend POST, backend GET)

---

### Stage 3: TDD Compliance

Verify:
- [ ] Tests pass (100%)
- [ ] Coverage ≥ 85%
- [ ] Tests cover auth flow
- [ ] Tests cover API error handling
- [ ] Tests cover loading states

---

### Stage 4: Security Review

F020-specific security checks:
- [ ] JWT tokens stored securely (localStorage)
- [ ] Authorization header included in requests
- [ ] 401 responses redirect to login
- [ ] No API keys hardcoded
- [ ] CORS configured correctly
- [ ] No XSS vulnerabilities (React escapes by default)

---

### Stage 5: Code Quality

Verify:
- [ ] No mock data remaining in codebase
- [ ] All pages use TanStack Query or similar
- [ ] Error handling on all API calls
- [ ] Loading states on all API calls
- [ ] TypeScript compiles with no errors
- [ ] ESLint passes

---

### Stage 6: Functional Testing

**Manual verification checklist**:
- [ ] Can register new user
- [ ] Can login with credentials
- [ ] Can create podcast via wizard
- [ ] Can list podcasts
- [ ] Can generate episode
- [ ] Can play audio from episode
- [ ] Can access admin dashboard (if admin)
- [ ] Logout works
- [ ] 401 redirects to login

---

## F020 PASS/FAIL Criteria

**PASS Requirements**:
- ✅ Zero URL mismatches (Stage 2 CRITICAL)
- ✅ No mock data remaining
- ✅ All tests pass
- ✅ Coverage ≥ 85%
- ✅ Auth flow works end-to-end
- ✅ No CRITICAL or HIGH issues

**FAIL Triggers**:
- ❌ ANY URL mismatch
- ❌ Mock data still exists
- ❌ Tests failing
- ❌ Coverage < 85%
- ❌ Auth flow broken

---

## Review Report

Generate report at: `docs/reports/F020-code-review-report.md`

**Report MUST include**:
- Complete URL alignment table (30-40 rows)
- Test results (pass rate, coverage)
- Security verification results
- Functional test results
- PASS or FAIL decision

---

Start review by focusing on API URL alignment (Stage 2). This is F020's highest risk area.
