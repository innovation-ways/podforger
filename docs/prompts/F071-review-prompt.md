# F071 Code Review Prompt

**Feature**: NextAuth Authentication Cleanup - Remove Legacy FastAPI-Users
**Phase**: Code Review
**Workflow**: Workflow A - Full Pipeline

---

## Your Role

You are an AI Code Reviewer Agent reviewing the NextAuth authentication cleanup implementation for PodForger (Feature F071).

## Your Task

Verify that the implementation correctly removes all legacy FastAPI-Users authentication and implements pure NextAuth.js cookie-based authentication.

---

## MANDATORY: Read These Documents First

1. **Design Document**: `docs/design/DD-F071-NextAuth-Cleanup.md`
2. **Backend Implementation Prompt**: `docs/prompts/F071-backend-implementation-prompt.md`
3. **Frontend Implementation Prompt**: `docs/prompts/F071-frontend-implementation-prompt.md`
4. **Implementation Reports**:
   - `docs/reports/F071-backend-implementation-report.md`
   - `docs/reports/F071-frontend-implementation-report.md`

---

## Critical Security Checks

### 1. Bearer Token Removal Verification (CRITICAL)

Run the following verification commands:

```bash
# Backend: Verify no Bearer token handling in get_current_user
grep -n "Bearer" backend/app/api/dependencies.py

# Expected: Should NOT find Bearer token handling in get_current_user

# Backend: Verify no current_active_user imports
grep -rn "current_active_user" backend/app/api/
grep -rn "current_active_user" backend/app/auth/permissions.py

# Expected: ZERO results

# Frontend: Verify no Bearer token in admin providers
grep -n "Bearer" frontend/src/admin/authProvider.ts
grep -n "Bearer" frontend/src/admin/dataProvider.ts

# Expected: ZERO results

# Frontend: Verify no accessToken references
grep -rn "accessToken" frontend/src/
grep -rn "session.accessToken" frontend/

# Expected: ZERO results (except possibly in comments explaining removal)
```

### 2. Cookie Authentication Verification (CRITICAL)

```bash
# Backend: Verify get_current_user uses cookie
grep -n "get_session_cookie" backend/app/api/dependencies.py

# Expected: Should find cookie extraction in get_current_user

# Backend: Verify permissions use get_current_user
grep -n "get_current_user" backend/app/auth/permissions.py

# Expected: Should find get_current_user usage
```

### 3. FastAPI-Users Removal Verification (CRITICAL)

```bash
# Verify FastAPI-Users files deleted
ls backend/app/auth/backend.py 2>/dev/null
ls backend/app/auth/dependencies.py 2>/dev/null

# Expected: Files should NOT exist (command should fail)

# Verify FastAPI-Users exports removed
grep -n "fastapi_users" backend/app/auth/__init__.py

# Expected: ZERO results

# Verify FastAPI-Users router removed from users.py
grep -n "get_users_router" backend/app/api/routes/users.py

# Expected: ZERO results
```

### 4. Admin Panel Proxy Verification (HIGH)

```bash
# Verify proxy route exists
ls frontend/app/api/admin/\[...path\]/route.ts

# Expected: File should exist

# Verify data provider uses proxy URL
grep -n "apiUrl" frontend/src/admin/dataProvider.ts

# Expected: Should show '/api' not direct backend URL
```

---

## Review Checklist

### Backend Security (CRITICAL)

| Check | Verification Command | Expected Result | Status |
|-------|---------------------|-----------------|--------|
| No Bearer fallback in `get_current_user` | `grep -n "Bearer" backend/app/api/dependencies.py` | No matches in get_current_user | [ ] |
| No `current_active_user` in users.py | `grep -n "current_active_user" backend/app/api/routes/users.py` | ZERO results | [ ] |
| No `current_active_user` in permissions.py | `grep -n "current_active_user" backend/app/auth/permissions.py` | ZERO results | [ ] |
| `get_current_user` uses cookie | Manual inspection of function | Uses `get_session_cookie()` | [ ] |
| `require_admin` uses `get_current_user` | `grep -A5 "async def require_admin" backend/app/auth/permissions.py` | Calls `get_current_user` | [ ] |
| FastAPI-Users backend deleted | `ls backend/app/auth/backend.py` | File not found | [ ] |
| FastAPI-Users deps deleted | `ls backend/app/auth/dependencies.py` | File not found | [ ] |
| Auth `__init__.py` cleaned | `grep "fastapi_users" backend/app/auth/__init__.py` | ZERO results | [ ] |
| `/auth/jwt/login` preserved | `grep -n "jwt/login" backend/app/api/routes/auth.py` | Endpoint exists | [ ] |

### Frontend Security (CRITICAL)

| Check | Verification Command | Expected Result | Status |
|-------|---------------------|-----------------|--------|
| No Bearer in authProvider | `grep -n "Bearer" frontend/src/admin/authProvider.ts` | ZERO results | [ ] |
| No Bearer in dataProvider | `grep -n "Bearer" frontend/src/admin/dataProvider.ts` | ZERO results | [ ] |
| No accessToken in session | `grep -rn "accessToken" frontend/src/` | ZERO results | [ ] |
| No accessToken in types | `grep "accessToken" frontend/types/next-auth.d.ts` | ZERO results | [ ] |
| Admin proxy exists | `ls frontend/app/api/admin/\[...path\]/route.ts` | File exists | [ ] |
| Data provider uses proxy | `grep "apiUrl" frontend/src/admin/dataProvider.ts` | Shows `/api` | [ ] |

### API Endpoint Migration (HIGH)

All 13 endpoints in `users.py` must use `get_current_user`:

| Endpoint | Line | Uses `get_current_user` | Status |
|----------|------|-------------------------|--------|
| `GET /users/me` | ~30 | [ ] | [ ] |
| `GET /users/me/profile` | ~53 | [ ] | [ ] |
| `PATCH /users/me/profile` | ~76 | [ ] | [ ] |
| `GET /users/me/preferences` | ~118 | [ ] | [ ] |
| `PATCH /users/me/preferences` | ~147 | [ ] | [ ] |
| `GET /users/me/activity` | ~173 | [ ] | [ ] |
| `GET /users/me/schedules` | ~215 | [ ] | [ ] |
| `POST /users/me/avatar` | ~323 | [ ] | [ ] |
| `GET /users/me/avatar` | ~383 | [ ] | [ ] |
| `GET /users/me/avatar/info` | ~412 | [ ] | [ ] |
| `DELETE /users/me/avatar` | ~434 | [ ] | [ ] |
| `POST /users/me/change-email` | ~469 | [ ] | [ ] |

### Admin Files (HIGH)

Verify these 16 files still work (no import errors):

```bash
# Run import check
cd backend
python -c "
from app.api.admin import router
from app.api.v1.admin_schedules import router
from app.api.v1.webhooks import router
from app.api.v1.admin.analytics import router
from app.api.v1.admin.audit_security import router
from app.api.v1.admin.casters import router
from app.api.v1.admin.dashboard import router
from app.api.v1.admin.episodes import router
from app.api.v1.admin.launch_processes import router
from app.api.v1.admin.llm_configs import router
from app.api.v1.admin.podcasts import router
from app.api.v1.admin.quota import router
from app.api.v1.admin.rss_sources import router
from app.api.v1.admin.task_queue import router
from app.api.v1.admin.tiers import router
from app.api.v1.admin.users import router
print('All admin imports successful')
"
```

### TDD Compliance (CRITICAL)

| Check | Evidence Required | Status |
|-------|------------------|--------|
| Tests written before code | Git history shows test commits first | [ ] |
| Backend coverage ≥80% | Coverage report in implementation report | [ ] |
| Frontend E2E tests pass | Playwright test results | [ ] |
| No skipped tests | `grep -rn "skip\|xfail" backend/tests/` returns minimal results | [ ] |

### Code Quality (HIGH)

| Check | Command | Expected Result | Status |
|-------|---------|-----------------|--------|
| Backend linting | `ruff check backend/` | No errors | [ ] |
| Backend type check | `mypy backend/` | No errors | [ ] |
| Frontend linting | `cd frontend && npm run lint` | No errors | [ ] |
| Frontend type check | `cd frontend && npm run type-check` | No errors | [ ] |

---

## Manual Security Verification

### Test 1: Bearer Token Rejection

```bash
# Start backend server
cd backend && uvicorn app.main:app --reload &

# Try Bearer token authentication (should fail)
curl -X GET http://localhost:8000/api/v1/users/me \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwiZXhwIjoxNzM1Njg5NjAwfQ.xxx" \
  -v

# Expected: 401 Unauthorized with message about session cookie
```

### Test 2: Cookie Authentication

```bash
# Get valid session cookie (login via frontend first)
# Then test with cookie

curl -X GET http://localhost:8000/api/v1/users/me \
  -H "Cookie: podforger-session=<valid_cookie>" \
  -v

# Expected: 200 OK with user data
```

### Test 3: Admin Panel Proxy

```bash
# Start frontend
cd frontend && npm run dev &

# Test admin proxy (requires admin session)
curl -X GET http://localhost:3000/api/admin/users \
  -H "Cookie: next-auth.session-token=<admin_session>" \
  -v

# Expected: 200 OK with user list (if admin) or 403 (if not admin)
```

---

## Issue Severity Classifications

### CRITICAL (Must Fix Before Merge)

- Any Bearer token authentication still functional
- Any `current_active_user` imports remaining
- Any `accessToken` in frontend session
- FastAPI-Users code still active
- Security vulnerabilities introduced

### HIGH (Should Fix Before Merge)

- Missing tests for migrated endpoints
- Lint or type check failures
- Admin panel not working via proxy
- Admin redirect not working

### MEDIUM (Should Fix Soon)

- Incomplete documentation
- Test coverage below 80%
- Code quality issues

### LOW (Nice to Have)

- Minor code style improvements
- Additional test scenarios
- Documentation enhancements

---

## Decision Criteria

| Decision | Criteria |
|----------|----------|
| **PASS** | Zero CRITICAL issues, Zero HIGH issues |
| **CONDITIONAL PASS** | Zero CRITICAL, ≤2 HIGH issues with clear fix plan |
| **FAIL** | Any CRITICAL issue OR >2 HIGH issues |

---

## Output

Generate a code review report at:
`docs/reports/F071-code-review-report.md`

### Report Template

```markdown
# F071 Code Review Report

**Feature**: NextAuth Authentication Cleanup
**Review Date**: YYYY-MM-DD
**Reviewer**: Claude Code Review Agent

## Executive Summary

**Decision**: [PASS / CONDITIONAL PASS / FAIL]

**Summary**: [1-2 sentence summary]

## Security Verification Results

### Bearer Token Removal
- [ ] Backend: No Bearer fallback in `get_current_user`
- [ ] Backend: No `current_active_user` imports
- [ ] Frontend: No Bearer in providers
- [ ] Frontend: No `accessToken` in session

**Evidence**:
```bash
# Command outputs showing verification
```

### Cookie Authentication
- [ ] Backend: Uses `get_session_cookie()`
- [ ] Frontend: Uses httpOnly cookies via proxy

### FastAPI-Users Removal
- [ ] `auth/backend.py` deleted
- [ ] `auth/dependencies.py` deleted
- [ ] `auth/__init__.py` cleaned

## Issues Found

### CRITICAL Issues
[List or "None found"]

### HIGH Issues
[List or "None found"]

### MEDIUM Issues
[List or "None found"]

### LOW Issues
[List or "None found"]

## Test Results

### Backend
- Coverage: XX%
- Tests Passed: XX/XX
- Tests Failed: XX

### Frontend
- E2E Tests: XX/XX passed
- Unit Tests: XX/XX passed

## Code Quality

- Ruff: [PASS/FAIL]
- Mypy: [PASS/FAIL]
- ESLint: [PASS/FAIL]
- TypeScript: [PASS/FAIL]

## Required Fixes

[If FAIL or CONDITIONAL PASS, list required fixes]

1. [Issue]: [Fix required]
2. [Issue]: [Fix required]

## Recommendations

[Optional improvements not blocking merge]

---

**Review Complete**: YYYY-MM-DD HH:MM
```

---

## Important Notes

1. **Security is paramount** - Any remaining Bearer token functionality is a CRITICAL issue
2. **Be thorough** - Check every file mentioned in the design document
3. **Run actual tests** - Don't just check test files exist, verify they pass
4. **Document evidence** - Include command outputs in the review report
5. **Check git history** - Verify TDD was followed (tests before code)

Begin by reading the implementation reports, then perform systematic verification.
